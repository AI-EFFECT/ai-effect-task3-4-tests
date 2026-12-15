"""
Danish node T3.4: BuildRunConfig -> GenerateTopology -> RenderTopologies through the WP3 orchestrator.

Code: ai-effect-wp3 main b12cf2f (use-cases/denmark-node), unchanged. Orchestrator: the
week3/parameters copy with the unique task id fix and node_name.
Plain Python 3.10+, no extra packages; needs the docker CLI.

  python _dk_t34.py baseline    [--warmup 2 --repeat 10]
  python _dk_t34.py concurrency --parallel 3 [--repeat 3]
  python _dk_t34.py recovery                     restart the 3 services, time to healthy, cold + warm run
  python _dk_t34.py uptime --minutes 30 --interval 30
  python _dk_t34.py report
  add --prompt to any run test to send free text (goes through Ollama) instead of the JSON config.

Integrity per run: all 3 tasks completed; topology file has networks and topology_count matches;
every network contains the requested supply and loads; render file has one SVG per network and
every SVG exists, is non-empty and starts with <svg. Evidence: evidence/<timestamp>-<test>/.
"""
from __future__ import annotations

import argparse
import base64
import csv
import json
import math
import os
import re
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
UC = Path(os.environ.get("DK_USE_CASE", HERE.parent / "ai-effect-wp3-main" / "use-cases" / "denmark-node"))  # denmark-node folder with export/
ORCH = os.environ.get("ORCHESTRATOR_URL", "http://127.0.0.1:18000")
ORCH_API = "orchestrator-api-1"
SERVICES = {"config_assistant1": ("dk-config-assistant", 18101), "topology_generator1": ("dk-topology-generator", 18102),
            "draw_topology1": ("dk-draw-topology", 18103)}
CONTAINERS = ["dk-config-assistant", "dk-topology-generator", "dk-draw-topology", "dk-ollama"]
EVID = HERE / "evidence"
DONE = ("complete", "completed", "failed")
CONFIG = {"run_name": "chp_dumploads", "supplies": ["310-D::CHP"], "loads": ["716-D::Dumpload", "330-D::Heat dumpload"],
          "allow_hx": True, "allow_bypass": False, "max_extra_pipes": 1, "load_topology": "any"}
PROMPT = "Use the CHP at 310-D as supply, feed the dumpload at 716-D and the heat dumpload at 330-D."


def docker(*a, timeout=120):
    try:
        return subprocess.run(["docker", *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(a, 124, "", "timeout")


def http(method, url, body=None, headers=None, timeout=30):
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None,
                                 headers or {"Content-Type": "application/json"}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {"http_error": e.code, "body": e.read().decode("utf-8", "replace")[:300]}
    except Exception as e:  # noqa: BLE001
        return 0, {"error": str(e)}


def headers():
    k = os.environ.get("ORCHESTRATOR_API_KEY", "").strip() or docker("exec", ORCH_API, "printenv", "ORCHESTRATOR_API_KEY").stdout.strip()
    h = {"Content-Type": "application/json"}
    if k:
        h["Authorization"] = f"Bearer {k}"
    return h


H = {}


def orch(method, path, body=None):
    return http(method, ORCH + path, body, H)[1]


def healthy_all():
    return all(http("GET", f"http://localhost:{p}/health", timeout=5)[0] == 200 for _, p in SERVICES.values())


def ts(v):
    # Python 3.10 cannot parse a trailing "Z"
    return datetime.fromisoformat(v.replace("Z", "+00:00"))  # noqa: FURB162


class Evidence:
    def __init__(self, test):
        self.path = EVID / f"{datetime.now():%Y%m%d-%H%M%S}-{test}"
        self.path.mkdir(parents=True, exist_ok=True)

    def json(self, name, data):
        (self.path / name).write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def csv(self, name, rows):
        if rows:
            fields = list(dict.fromkeys(k for r in rows for k in r))
            with open(self.path / name, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=fields)
                w.writeheader()
                w.writerows(rows)


def to_mib(v):
    m = re.match(r"([\d.]+)\s*([KMGT]?i?B)", v)
    scale = {"B": 1 / 1048576, "KiB": 1 / 1024, "kB": 1 / 1024, "MiB": 1, "MB": 1, "GiB": 1024, "GB": 1024}
    return float(m.group(1)) * scale.get(m.group(2), 1) if m else 0.0


class Sampler(threading.Thread):
    """docker stats every 2 s for the 4 Danish containers; keeps per-container and summed peaks."""
    def __init__(self, path):
        super().__init__(daemon=True)
        self.path, self.stop, self.total_cpu, self.total_mem, self.peak = path, threading.Event(), [], [], {}
        path.write_text("time\tcontainer\tcpu_pct\tmem_mib\n", encoding="utf-8")

    def run(self):
        while not self.stop.is_set():
            r = docker("stats", "--no-stream", "--format", "{{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}", *CONTAINERS, timeout=30)
            if r.returncode == 0:
                tc = tm = 0.0
                now = datetime.now().isoformat(timespec="seconds")
                with open(self.path, "a", encoding="utf-8") as f:
                    for line in r.stdout.strip().splitlines():
                        name, cpu, mem = line.split("\t")
                        c, m = float(cpu.rstrip("%") or 0), to_mib(mem.split("/")[0].strip())
                        tc, tm = tc + c, tm + m
                        p = self.peak.setdefault(name, [0.0, 0.0])
                        p[0], p[1] = max(p[0], c), max(p[1], m)
                        f.write(f"{now}\t{name}\t{c:.1f}\t{m:.1f}\n")
                self.total_cpu.append(tc)
                self.total_mem.append(tm)
            self.stop.wait(2)

    def summary(self):
        return {"total_cpu_peak_pct": round(max(self.total_cpu, default=0), 1),
                "total_cpu_mean_pct": round(statistics.mean(self.total_cpu), 1) if self.total_cpu else 0,
                "total_mem_peak_mib": round(max(self.total_mem, default=0), 1),
                "per_container_peak": {k: {"cpu_pct": round(v[0], 1), "mem_mib": round(v[1], 1)} for k, v in self.peak.items()}}


def container_state():
    out = []
    for c in CONTAINERS:
        out.append(c + " " + docker("inspect", c, "--format", "OOMKilled={{.State.OOMKilled}} Restarts={{.RestartCount}} Status={{.State.Status}}").stdout.strip())
    return "; ".join(out)


def definition(prompt):
    bp = json.loads((UC / "export" / "blueprint.json").read_text(encoding="utf-8"))
    di = json.loads((UC / "export" / "dockerinfo.json").read_text(encoding="utf-8"))
    payload = PROMPT if prompt else CONFIG
    inputs = [{"protocol": "inline", "uri": base64.b64encode(json.dumps(payload).encode()).decode(), "format": "json"}]
    return bp, di, inputs


def cat(container, path):
    r = docker("exec", container, "cat", path, timeout=60)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None


def integrity(tasks):
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": str(detail)[:200]})
    by = {t["node_key"].split(":")[0]: t for t in tasks}
    check("all_tasks_completed", len(tasks) == 3 and all(t.get("status") in ("complete", "completed") for t in tasks),
          [(t["node_key"], t.get("status")) for t in tasks])
    topo_ref = ((by.get("topology_generator1") or {}).get("output_refs") or [{}])[0]
    draw_ref = ((by.get("draw_topology1") or {}).get("output_refs") or [{}])[0]
    topo = cat("dk-topology-generator", topo_ref.get("uri", "")) if topo_ref.get("uri") else None
    nets = (topo or {}).get("networks") or []
    check("topology_has_networks", len(nets) >= 1, f"{len(nets)} networks")
    check("topology_count_matches", topo is not None and topo.get("topology_count") == len(nets), (topo or {}).get("topology_count"))
    blob = [json.dumps(n) for n in nets]
    want = ["310-D", "716-D", "330-D"]
    check("networks_contain_requested_terminals", nets and all(all(w in b for w in want) for b in blob),
          f"terminals {want} in every network")
    draw = cat("dk-draw-topology", draw_ref.get("uri", "")) if draw_ref.get("uri") else None
    drawings = (draw or {}).get("drawings") or []
    check("one_drawing_per_network", draw is not None and draw.get("drawing_count") == len(nets) == len(drawings),
          f"{len(drawings)} drawings for {len(nets)} networks")
    bad = 0
    for d in drawings:
        r = docker("exec", "dk-draw-topology", "sh", "-c", f"head -c 200 '{d.get('uri', '')}'", timeout=30)
        bad += not (r.returncode == 0 and "<svg" in r.stdout)
    check("svg_files_valid", drawings and bad == 0, f"{len(drawings) - bad}/{len(drawings)} valid")
    return checks


def run_one(bp, di, inputs, timeout):
    t0 = time.monotonic()
    sub = orch("POST", "/workflows", {"blueprint": bp, "dockerinfo": di, "inputs": inputs})
    wf = sub.get("workflow_id") if isinstance(sub, dict) else None
    if not wf:
        return {"status": "submit failed", "error": str(sub)[:300], "tasks": [], "checks": []}
    w = {}
    while time.monotonic() - t0 < timeout:
        time.sleep(0.5)
        w = orch("GET", f"/workflows/{wf}")
        if w.get("status") in DONE:
            break
    tasks = orch("GET", f"/workflows/{wf}/tasks").get("tasks", [])
    status = w.get("status", "timeout")
    total, steps = None, {}
    if tasks and all(t.get("updated_at") for t in tasks):
        total = round((max(ts(t["updated_at"]) for t in tasks) - min(ts(t["created_at"]) for t in tasks)).total_seconds(), 2)
        for t in tasks:
            steps[t["node_key"].split(":")[1]] = round((ts(t["updated_at"]) - ts(t["created_at"])).total_seconds(), 2)
    checks = integrity(tasks) if status in ("complete", "completed") else []
    return {"workflow_id": wf, "status": status, "error": w.get("error"), "total_s": total, "steps_s": steps,
            "client_s": round(time.monotonic() - t0, 2), "tasks": tasks, "checks": checks}


def stats(vals):
    vals = sorted(v for v in vals if isinstance(v, (int, float)))
    if not vals:
        return None
    return {"n": len(vals), "median": round(statistics.median(vals), 2), "mean": round(statistics.mean(vals), 2),
            "min": vals[0], "p95": vals[min(len(vals) - 1, math.ceil(0.95 * len(vals)) - 1)], "max": vals[-1]}


def run_rounds(ev, parallel, warmup, repeat, prompt=False, timeout=900):
    global H
    H = headers()
    bp, di, inputs = definition(prompt)
    sampler = Sampler(ev.path / "resources.tsv")
    sampler.start()
    rows, checks_all, raw = [], [], []
    for rnd in range(1, warmup + repeat + 1):
        kind = "warmup" if rnd <= warmup else "measured"
        if not healthy_all():
            print(f"round {rnd}: a Danish service is not healthy ({container_state()}); stopping this test here.")
            break
        out = [None] * parallel

        def go(i, out=out):
            out[i] = run_one(bp, di, inputs, timeout)
        th = [threading.Thread(target=go, args=(i,)) for i in range(parallel)]
        [t.start() for t in th]
        [t.join() for t in th]
        line = []
        for r in out:
            ok = bool(r["checks"]) and all(c["ok"] for c in r["checks"])
            failed = sorted(c["check"] for c in r["checks"] if not c["ok"])
            rows.append({"round": rnd, "kind": kind, "workflow_id": r.get("workflow_id"), "status": r["status"],
                         "total_s": r.get("total_s"), "client_s": r.get("client_s"), "integrity_ok": ok,
                         "failed_checks": ";".join(failed), "error": (r.get("error") or "")[:200],
                         **{f"step_{k}_s": v for k, v in (r.get("steps_s") or {}).items()}})
            checks_all += [dict(c, workflow_id=r.get("workflow_id"), round=rnd, kind=kind) for c in r["checks"]]
            line.append(f"{r['status']} {r.get('total_s')}s integrity {'OK' if ok else 'FAIL ' + ','.join(failed)}")
        raw.append({"round": rnd, "kind": kind, "results": out})
        print(f"round {rnd}/{warmup + repeat} [{kind}] x{parallel}: " + "; ".join(line))
    sampler.stop.set()
    sampler.join(timeout=10)
    ev.csv("results.csv", rows)
    ev.csv("integrity.csv", checks_all)
    ev.json("workflows.json", raw)
    m = [r for r in rows if r["kind"] == "measured"]
    ok = [r for r in m if r["status"] in ("complete", "completed")]
    step_names = sorted({k for r in ok for k in r if k.startswith("step_")})
    mem = docker("info", "--format", "{{.MemTotal}}").stdout.strip()
    s = {"generated": datetime.now().isoformat(timespec="seconds"), "parallel": parallel, "warmup": warmup, "repeat": repeat,
         "input": "prompt (Ollama)" if prompt else "JSON config", "code": "ai-effect-wp3 main b12cf2f, denmark-node unchanged",
         "workflows": len(m), "completed": len(ok), "success_rate_pct": round(100 * len(ok) / len(m), 1) if m else None,
         "integrity_ok": sum(r["integrity_ok"] for r in ok),
         "integrity_rate_pct": round(100 * sum(r["integrity_ok"] for r in ok) / len(ok), 1) if ok else None,
         "failed_checks": sorted({c for r in ok for c in r["failed_checks"].split(";") if c}),
         "errors": sorted({r["error"] for r in m if r["error"]})[:5],
         "total_s": stats([r["total_s"] for r in ok]), "steps_s": {k[5:-2]: stats([r.get(k) for r in ok]) for k in step_names},
         "resources": sampler.summary(), "containers_after": container_state(),
         "docker_cpus": docker("info", "--format", "{{.NCPU}}").stdout.strip(),
         "docker_mem_gib": round(int(mem) / 1024 ** 3, 1) if mem.isdigit() else None, "host": sys.platform}
    ev.json("summary.json", s)
    t = s["total_s"] or {}
    print(f"\nSUMMARY: {parallel} at once, {repeat} round(s), {warmup} warm-up, input {s['input']}")
    print(f"  success:   {s['completed']}/{s['workflows']} ({s['success_rate_pct']}%)" + (f"  errors: {s['errors']}" if s["errors"] else ""))
    print(f"  integrity: {s['integrity_ok']}/{s['completed']} ({s['integrity_rate_pct']}%)" + (f"  failed: {', '.join(s['failed_checks'])}" if s["failed_checks"] else ""))
    if t:
        print(f"  time per workflow: median {t['median']}s, mean {t['mean']}s, min {t['min']}s, p95 {t['p95']}s, max {t['max']}s")
    for k, v in s["steps_s"].items():
        if v:
            print(f"    {k}: median {v['median']}s, p95 {v['p95']}s")
    r = s["resources"]
    print(f"  4 containers together: peak CPU {r['total_cpu_peak_pct']}%, peak memory {r['total_mem_peak_mib']} MiB")
    print(f"  setup: Docker {s['docker_cpus']} CPUs / {s['docker_mem_gib']} GiB, {s['host']}")
    print(f"evidence: {ev.path}")
    return s


def cmd_baseline(a):
    run_rounds(Evidence("baseline" + ("-prompt" if a.prompt else "")), 1, a.warmup, a.repeat, a.prompt)


def cmd_concurrency(a):
    run_rounds(Evidence(f"concurrency-x{a.parallel}" + ("-prompt" if a.prompt else "")), a.parallel, 0, a.repeat, a.prompt)


def cmd_recovery(a):
    ev = Evidence("recovery")
    t0 = time.monotonic()
    docker("restart", *[c for c, _ in SERVICES.values()], timeout=300)
    ready = None
    while time.monotonic() - t0 < 300:
        if healthy_all():
            ready = round(time.monotonic() - t0, 1)
            break
        time.sleep(0.5)
    print(f"3 services healthy again after {ready} s")
    run_rounds(ev, 1, 0, 2, a.prompt)
    rows = []
    results = ev.path / "results.csv"
    if results.exists():  # not written when the services never became healthy
        with open(results, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    rec = {"time_to_healthy_s": ready, "cold_run_s": rows[0]["total_s"] if rows else None,
           "warm_run_s": rows[1]["total_s"] if len(rows) > 1 else None, "cold_status": rows[0]["status"] if rows else None}
    ev.json("recovery.json", rec)
    print(f"\nRECOVERY: healthy after {ready} s; cold run {rec['cold_run_s']} s ({rec['cold_status']}); warm run {rec['warm_run_s']} s")


def cmd_uptime(a):
    ev = Evidence("uptime")
    p = ev.path / "uptime.tsv"
    p.write_text("time\tservices\torchestrator\n", encoding="utf-8")
    n = up_s = up_o = 0
    end = time.monotonic() + a.minutes * 60
    try:
        while time.monotonic() < end:
            n += 1
            s, o = healthy_all(), http("GET", ORCH + "/health", timeout=5)[0] == 200
            up_s, up_o = up_s + s, up_o + o
            with open(p, "a", encoding="utf-8") as f:
                f.write(f"{datetime.now().isoformat(timespec='seconds')}\t{int(s)}\t{int(o)}\n")
            if n % 10 == 0:
                print(f"  {n} checks: services {100 * up_s / n:.1f}%, orchestrator {100 * up_o / n:.1f}%")
            time.sleep(a.interval)
    except KeyboardInterrupt:
        print("stopped early")
    res = {"checks": n, "interval_s": a.interval, "availability_pct": {"services": round(100 * up_s / n, 2) if n else None,
                                                                         "orchestrator": round(100 * up_o / n, 2) if n else None}}
    ev.json("summary.json", res)
    print(f"\nAVAILABILITY over {n} checks: {res['availability_pct']}\nevidence: {ev.path}")


def cmd_report(a):
    lines = ["# Danish node T3.4 results", "",
             ("Code: ai-effect-wp3 main b12cf2f, use-cases/denmark-node unchanged "
              "(config assistant, topology generator, draw topology, Ollama). Through the WP3 orchestrator."), "",
             f"Generated {datetime.now():%Y-%m-%d %H:%M}", "", "| Test | When | Result |", "|---|---|---|"]
    meds = []
    for d in sorted(EVID.glob("2*")):
        f = d / "summary.json"
        if not f.exists():
            continue
        s = json.loads(f.read_text(encoding="utf-8"))
        test = d.name.split("-", 2)[-1]
        if "availability_pct" in s:
            res = f"{s['checks']} checks: {s['availability_pct']}"
        else:
            t = s.get("total_s") or {}
            rec = json.loads((d / "recovery.json").read_text()) if (d / "recovery.json").exists() else None
            res = (f"{s['completed']}/{s['workflows']} ok, integrity {s['integrity_rate_pct']}%, median {t.get('median')}s, "
                   f"p95 {t.get('p95')}s, peak mem (4 containers) {s['resources']['total_mem_peak_mib']} MiB"
                   + (f"; failed checks: {', '.join(s['failed_checks'])}" if s.get("failed_checks") else "")
                   + (f"; errors: {s['errors']}" if s.get("errors") else "")
                   + (f"; recovery: healthy {rec['time_to_healthy_s']}s, cold {rec['cold_run_s']}s" if rec else ""))
            if test == "baseline" and t:
                meds.append(t["median"])
        lines.append(f"| {test} | {d.name[:15]} | {res} |")
    drift = f"{round(100 * (max(meds) - min(meds)) / min(meds), 1)}% spread over {len(meds)} baselines (target within 20%)" \
        if len(meds) >= 2 else "needs baselines on at least two days"
    lines += ["", f"Stability: {drift}"]
    out = EVID / "T34-REPORT.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines) + f"\n\nwritten {out}")


def main():
    ap = argparse.ArgumentParser(description="Danish node T3.4")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("baseline", "concurrency", "recovery", "uptime", "report"):
        p = sub.add_parser(name)
        p.add_argument("--prompt", action="store_true", help="send free text through Ollama instead of the JSON config")
        if name == "baseline":
            p.add_argument("--warmup", type=int, default=2)
            p.add_argument("--repeat", type=int, default=10)
        if name == "concurrency":
            p.add_argument("--parallel", type=int, required=True)
            p.add_argument("--repeat", type=int, default=3)
        if name == "uptime":
            p.add_argument("--minutes", type=int, default=30)
            p.add_argument("--interval", type=int, default=30)
    a = ap.parse_args()
    EVID.mkdir(exist_ok=True)
    globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    main()
