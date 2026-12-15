"""T3.4: measure one Dutch service directly (not through the orchestrator).

The orchestrator route is blocked for the Dutch node (non-standard format labels on
HTTP DataReferences), so each service is called on its own control API:
  POST /control/execute -> "running" + task id, then poll /control/status/{id}.

Usage:
  python3 _measure_dutch.py synth     --warmup 2 --repeat 10
  python3 _measure_dutch.py benchmark --warmup 2 --repeat 10
  python3 _measure_dutch.py synth     --parallel 3 --repeat 3
Concurrency note: each service accepts MAX_CONCURRENT_JOBS (default 1) jobs at a
time and rejects the rest with "at capacity"; rejections are counted, not hidden.
"""
import argparse
import base64
import csv
import json
import math
import statistics
import subprocess
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICES = {
    "synth": {"url": "http://localhost:18411", "container": "synthetic-data", "method": "ConfigureAndSynthesize",
              # small grid from the Dutch team's own test_pipeline.py
              "payload": {"level_specs": [{"n": 10, "avg_k": 2.5, "diam": 4, "dist_type": "dgln", "max_k": 8},
                                          {"n": 20, "avg_k": 2.0, "diam": 6, "dist_type": "dgln", "max_k": 6}],
                          "connection_specs": {"(0, 1)": {"type": "k-stars", "c": 0.174, "gamma": 4.15}},
                          "seed": 42, "loading_level": "M", "ref_sys_id": 1}},
    "benchmark": {"url": "http://localhost:18412", "container": "benchmark-runner", "method": "RunBenchmark",
                  # default built-in agent; scenario as agreed for T3.4 until the Dutch team confirms
                  "payload": {"benchmark": {"env_name": "l2rpn_case14_sandbox", "time_series_ids": [0], "max_steps": 200}}},
}

ap = argparse.ArgumentParser()
ap.add_argument("service", choices=SERVICES)
ap.add_argument("--warmup", type=int, default=0)
ap.add_argument("--repeat", type=int, default=1)
ap.add_argument("--parallel", type=int, default=1)
ap.add_argument("--timeout", type=int, default=1800)
args = ap.parse_args()
svc = SERVICES[args.service]


def service_key():
    """The container's SERVICE_API_KEY, if one was set when it started (empty means open)."""
    import os
    k = os.environ.get("DUTCH_SERVICE_API_KEY", "").strip()
    if not k:
        k = subprocess.run(["docker", "exec", svc["container"], "printenv", "SERVICE_API_KEY"],
                           capture_output=True, text=True, check=False).stdout.strip()
    return k


KEY = service_key()


def http(method, url, body=None, timeout=60):
    headers = {"Content-Type": "application/json"}
    if KEY:
        headers["Authorization"] = f"Bearer {KEY}"
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None,
                                 headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:300]}
    except Exception as e:  # noqa: BLE001
        return 0, {"error": str(e)}


def one_job(tag, out):
    ref = {"protocol": "inline", "uri": base64.b64encode(json.dumps(svc["payload"]).encode()).decode(), "format": "json"}
    task_id = f"t34-{args.service}-{tag}-{int(time.time()*1000)}"
    t0 = time.monotonic()
    code, resp = http("POST", svc["url"] + "/control/execute",
                      {"method": svc["method"], "workflow_id": f"t34-{tag}", "task_id": task_id, "inputs": [ref]})
    accept_s = round(time.monotonic() - t0, 3)
    status, error = resp.get("status") or (f"http {code}" if code != 200 else None), resp.get("error")
    tid = resp.get("task_id") or task_id
    if status == "running":
        while time.monotonic() - t0 < args.timeout:
            time.sleep(0.25)
            _, st = http("GET", f"{svc['url']}/control/status/{tid}")
            status, error = st.get("status"), st.get("error")
            if status in ("complete", "completed", "failed"):
                break
        else:
            status = "timeout"
    rejected = bool(error and "capacity" in str(error).lower())
    out.append({"tag": tag, "task_id": tid, "http": code, "status": status, "rejected_at_capacity": rejected,
                "accept_s": accept_s, "total_s": round(time.monotonic() - t0, 2), "error": (error or "")[:200]})


class Sampler(threading.Thread):
    def __init__(self, path, name):
        super().__init__(daemon=True)
        self.path, self.name, self.stop, self.peak_cpu, self.peak_mem = path, name, threading.Event(), 0.0, ""
        path.write_text("time\tcpu\tmem\n")

    def run(self):
        while not self.stop.is_set():
            r = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.CPUPerc}}\t{{.MemUsage}}", self.name],
                               capture_output=True, text=True, check=False)
            if r.returncode == 0 and r.stdout.strip():
                cpu, mem = r.stdout.strip().split("\t", 1)
                with open(self.path, "a") as f:
                    f.write(f"{datetime.now().isoformat(timespec='seconds')}\t{cpu}\t{mem}\n")
                try:
                    c = float(cpu.rstrip("%"))
                    if c >= self.peak_cpu:
                        self.peak_cpu, self.peak_mem = c, mem
                except ValueError:
                    pass
            self.stop.wait(2)


print(f"service key: {'found in container' if KEY else 'none (service is open)'}")
code, health = http("GET", svc["url"] + "/health", timeout=10)
if code != 200:
    raise SystemExit(f"{svc['url']}/health returned {code}: {health}. Is the {svc['container']} container up with the ports file?")

label = f"dutch-{args.service}-{datetime.now():%Y%m%d-%H%M%S}-x{args.parallel}-r{args.repeat}"
sampler = Sampler(HERE / f"{label}-resources.tsv", svc["container"])
sampler.start()
rows = []
for rnd in range(1, args.warmup + args.repeat + 1):
    kind = "warmup" if rnd <= args.warmup else "measured"
    out = []
    threads = [threading.Thread(target=one_job, args=(f"r{rnd}j{i}", out)) for i in range(args.parallel)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    for o in out:
        rows.append({"round": rnd, "kind": kind, **o})
    print(f"round {rnd} [{kind}] x{args.parallel}: " + "; ".join(
        f"{o['status']}{' (rejected: at capacity)' if o['rejected_at_capacity'] else ''} {o['total_s']}s" for o in out))
sampler.stop.set()
sampler.join(timeout=10)

with open(HERE / f"{label}.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

m = [r for r in rows if r["kind"] == "measured"]
ok = sorted(r["total_s"] for r in m if r["status"] in ("complete", "completed"))
rej = sum(r["rejected_at_capacity"] for r in m)
other = len(m) - len(ok) - rej
print(f"\nSUMMARY {args.service}: {args.parallel} at once, {args.repeat} measured round(s), {args.warmup} warm-up")
print(f"  completed {len(ok)}/{len(m)}, rejected at capacity {rej}, other failures {other}")
if ok:
    p95 = ok[min(len(ok) - 1, math.ceil(0.95 * len(ok)) - 1)]
    print(f"  time per job: median {statistics.median(ok):.1f}s, mean {statistics.mean(ok):.1f}s, min {ok[0]:.1f}s, p95 {p95:.1f}s, max {ok[-1]:.1f}s")
print(f"  peak CPU {sampler.peak_cpu:.0f}% (memory then: {sampler.peak_mem})")
print(f"\nsaved {label}.csv and {label}-resources.tsv in {HERE}")
