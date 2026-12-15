"""
Portuguese node T3.4: measure the TEF full use case (delivery 613d884) on the WP3 orchestrator.

One script, several subcommands, called by the numbered scripts (plain Python 3.10+,
no extra packages; needs the docker CLI on PATH). Settings come from t34-settings.json.

  python _pt_t34.py preflight                       services, orchestrator, node_name support
  python _pt_t34.py baseline   [--warmup 2 --repeat 10]
  python _pt_t34.py concurrency --parallel 3 [--repeat 3]
  python _pt_t34.py concurrency --parallel 5 [--repeat 3]
  python _pt_t34.py recovery                        restart services, time to healthy, cold then warm run
  python _pt_t34.py uptime --minutes 720            health of every service once a minute
  python _pt_t34.py report                          one summary of every result so far

Add --fetch to run the real workflow with FetchData (needs the INESC TEC credentials set on
pt-data-provision). Without --fetch, FetchData is left out and a clearly synthetic "load"
sample is fed to to_model_training through a PipelineConfig override.

Every workflow's outputs are fetched straight after it completes and checked (output
integrity). Each check also confirms the output belongs to *this* workflow, so a clash
between workflows running at the same time would be caught.
Evidence goes into evidence/<timestamp>-<test>/ : results.csv, workflows.json,
resources.tsv, integrity.csv, summary.json.
"""
from __future__ import annotations

import argparse
import base64
import csv
import json
import math
import os
import random
import re
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLE_IN_CONTAINER = "/tmp/pt-sample-load.json"
DONE = ("complete", "completed", "failed")


# ── settings ──────────────────────────────────────────────────────────────────
def load_settings() -> dict:
    path = HERE / "t34-settings.json"
    if not path.exists():
        sys.exit("Copy setup/portuguese/t34-settings.example.json to portugal-node/t34-settings.json and set delivery_dir.")
    s = json.loads(path.read_text(encoding="utf-8"))
    s["delivery_dir"] = (HERE / s["delivery_dir"]).resolve() if not Path(s["delivery_dir"]).is_absolute() else Path(s["delivery_dir"])
    s["evidence_dir"] = (HERE / s["evidence_dir"]).resolve()
    return s


S = load_settings()
INTERNAL_TO_HOST = {v["internal"]: f"localhost:{v['host_port']}" for v in S["services"].values()}


def docker(*a, timeout=120) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["docker", *a], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(a, 124, "", "timeout")


def orch_headers() -> dict:
    k = os.environ.get("ORCHESTRATOR_API_KEY", "").strip()
    if not k:
        k = docker("exec", S["orchestrator_api_container"], "printenv", "ORCHESTRATOR_API_KEY").stdout.strip()
    h = {"Content-Type": "application/json"}
    if k:
        h["Authorization"] = f"Bearer {k}"
    return h


HEADERS = None


def http(method, url, body=None, headers=None, timeout=30):
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None,
                                 headers or {"Content-Type": "application/json"}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            try:
                return r.status, json.loads(raw)
            except json.JSONDecodeError:
                return r.status, raw.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, {"http_error": e.code, "body": e.read().decode("utf-8", "replace")[:500]}
    except Exception as e:  # noqa: BLE001
        return 0, {"error": str(e)}


def orch(method, path, body=None):
    return http(method, S["orchestrator_url"].rstrip("/") + path, body, HEADERS)[1]


def healthy(name) -> bool:
    return http("GET", f"http://localhost:{S['services'][name]['host_port']}/health", timeout=5)[0] == 200


# ── evidence ──────────────────────────────────────────────────────────────────
class Evidence:
    def __init__(self, test: str):
        self.path = S["evidence_dir"] / f"{datetime.now():%Y%m%d-%H%M%S}-{test}"
        self.path.mkdir(parents=True, exist_ok=True)
        self.test = test

    def json(self, name, data):
        (self.path / name).write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def csv(self, name, rows):
        if not rows:
            return
        fields = list(dict.fromkeys(k for r in rows for k in r))
        with open(self.path / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)


class Sampler(threading.Thread):
    """docker stats for pt-* and orchestrator containers every 2 s."""

    def __init__(self, path: Path):
        super().__init__(daemon=True)
        self.path, self.stop, self.cpu, self.mem = path, threading.Event(), {}, {}
        path.write_text("time\tcontainer\tcpu_pct\tmem_mib\n", encoding="utf-8")

    def run(self):
        while not self.stop.is_set():
            r = docker("stats", "--no-stream", "--format", "{{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}", timeout=30)
            now = datetime.now().isoformat(timespec="seconds")
            with open(self.path, "a", encoding="utf-8") as f:
                for line in r.stdout.splitlines():
                    parts = line.split("\t")
                    if len(parts) < 3 or not parts[0].startswith(("pt-", "orchestrator")):
                        continue
                    name, cpu, mem = parts
                    try:
                        c = float(cpu.rstrip("%"))
                    except ValueError:
                        c = 0.0
                    m = to_mib(mem.split("/")[0].strip())
                    self.cpu.setdefault(name, []).append(c)
                    self.mem.setdefault(name, []).append(m)
                    f.write(f"{now}\t{name}\t{c:.1f}\t{m:.1f}\n")
            self.stop.wait(2)

    def summary(self):
        return {n: {"cpu_peak_pct": round(max(v), 1), "cpu_mean_pct": round(statistics.mean(v), 1),
                    "mem_peak_mib": round(max(self.mem[n]), 1)} for n, v in self.cpu.items() if v}


def to_mib(v: str) -> float:
    m = re.match(r"([\d.]+)\s*([KMGT]?i?B)", v)
    if not m:
        return 0.0
    scale = {"B": 1 / 1048576, "KiB": 1 / 1024, "kB": 1 / 1024, "KB": 1 / 1024, "MiB": 1, "MB": 1,
             "GiB": 1024, "GB": 1024, "TiB": 1048576, "TB": 1048576}
    return float(m.group(1)) * scale.get(m.group(2), 1)


# ── workflow definition ───────────────────────────────────────────────────────
def make_sample():
    """32 days of a cumulative smart-meter counter (Wh), 15-minute readings. Clearly synthetic."""
    random.seed(33)
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) - timedelta(days=2)
    t, counter, rows = end - timedelta(days=32), 1_000_000.0, []
    while t < end:
        h = t.hour + t.minute / 60
        base = 120 + 180 * math.exp(-((h - 8) ** 2) / 4) + 320 * math.exp(-((h - 20) ** 2) / 6)
        base *= 1.2 if t.weekday() >= 5 else 1.0
        counter += max(0.0, base * 0.25 * random.uniform(0.7, 1.3))
        rows.append({"measurementDatetimeValue": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "energyActiveImportValue-Wh": round(counter, 1), "deviceSystemIDValue": "101"})
        t += timedelta(minutes=15)
    local = S["evidence_dir"] / "sample-load-SYNTHETIC.json"
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text(json.dumps({"data": rows, "meta": {"timestamp_column": "measurementDatetimeValue",
                                                         "note": "SYNTHETIC sample, no INESC credentials"}}))
    r = docker("cp", str(local), f"pt-transforms:{SAMPLE_IN_CONTAINER}")
    if r.returncode != 0:
        sys.exit(f"docker cp to pt-transforms failed: {r.stderr.strip()}")
    return len(rows)


def workflow_definition(fetch: bool):
    export = S["delivery_dir"] / "export" / "full_use_case_pipeline-export.zip"
    if not export.exists():
        sys.exit(f"Not found: {export}. Set delivery_dir in t34-settings.json.")
    with zipfile.ZipFile(export) as z:
        bp = json.loads(z.read("blueprint.json"))
        di = json.loads(z.read("dockerinfo.json"))
    for e in di["docker_info_list"]:
        e["ip_address"] = S["delivered_hosts"].get(e["ip_address"], e["ip_address"])
    override = {"source": S.get("source", "load")}
    if not fetch:
        bp["nodes"] = [n for n in bp["nodes"] if n["container_name"] != "data_provision"]
        for n in bp["nodes"]:
            for op in n["operation_signature_list"]:
                op["connected_to"] = [c for c in op.get("connected_to", []) if c["container_name"] != "data_provision"]
        di["docker_info_list"] = [e for e in di["docker_info_list"] if e["container_name"] != "data_provision"]
        bp["name"] += " (without FetchData, synthetic sample)"
        override["to_model_training"] = {"data": {"protocol": "file", "uri": SAMPLE_IN_CONTAINER, "format": "json"}}
    inputs = [{"protocol": "inline", "uri": base64.b64encode(json.dumps(override).encode()).decode(), "format": "json"}]
    return bp, di, inputs


# ── timing and integrity ──────────────────────────────────────────────────────
def ts(v):
    return datetime.fromisoformat(v.replace("Z", "+00:00"))


def orch_total(tasks):
    ends = [ts(t["updated_at"]) for t in tasks if t.get("updated_at")]
    return round((max(ends) - min(ts(t["created_at"]) for t in tasks)).total_seconds(), 2) if ends else None


def step_times(tasks):
    """Seconds per step from finish times (includes any wait for a free worker)."""
    done = sorted((t for t in tasks if t.get("updated_at")), key=lambda t: ts(t["updated_at"]))
    if not done:
        return {}
    prev, out = min(ts(t["created_at"]) for t in tasks), {}
    for t in done:
        u = ts(t["updated_at"])
        out[t["node_key"].split(":")[0]] = round((u - prev).total_seconds(), 2)
        prev = u
    return out


def fetch_output(ref):
    if not ref:
        return None
    if ref.get("protocol") == "inline":
        return json.loads(base64.b64decode(ref["uri"]))
    url = ref["uri"]
    for internal, host in INTERNAL_TO_HOST.items():
        url = url.replace(f"//{internal}/", f"//{host}/")
    code, body = http("GET", url, timeout=60)
    return body if code == 200 else {"_fetch_error": code, "_body": str(body)[:200]}


def records(payload):
    if isinstance(payload, dict):
        d = payload.get("data")
        if isinstance(d, list):
            return d
    if isinstance(payload, list):
        return payload
    return []


def integrity(wf_id, tasks):
    """Fetch every step's output and check it; returns a list of check rows."""
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", wf_id)
    outs = {t["node_key"].split(":")[0]: fetch_output((t.get("output_refs") or [None])[0]) for t in tasks}
    rows = []

    def check(name, ok, detail=""):
        rows.append({"workflow_id": wf_id, "check": name, "ok": bool(ok), "detail": str(detail)[:200]})

    cfg = outs.get("pipeline_config") or {}
    check("config_has_all_sections", all(k in cfg for k in ("to_model_training", "model_training", "benchmark")),
          sorted(cfg)[:10])
    check("config_model_name_is_this_workflow", safe in json.dumps(cfg.get("model_training", {})),
          cfg.get("model_training", {}).get("model_name"))

    tm = records(outs.get("to_model_training"))
    cols = set(tm[0]) if tm else set()
    check("prepared_data_rows", len(tm) > 24, f"{len(tm)} rows")
    check("prepared_data_columns", {"timestamp", "consumption"} <= cols, sorted(cols))

    mt = outs.get("model_training")
    check("model_trained_for_this_workflow", safe in json.dumps(mt), str(mt)[:120])

    gen = outs.get("data_generation")
    gen_rows = records(gen)
    check("synthetic_rows", len(gen_rows) > 0, f"{len(gen_rows)} rows")
    check("synthetic_from_this_workflows_model", safe in json.dumps(gen.get("meta", {}) if isinstance(gen, dict) else gen),
          (gen.get("meta") if isinstance(gen, dict) else ""))

    fe_in = records(outs.get("to_feature_engineering"))
    fe = records(outs.get("feature_engineering"))
    check("features_rows", len(fe) > 0 and len(fe) == len(fe_in), f"{len(fe)} rows, input {len(fe_in)}")
    check("features_added", fe and fe_in and len(fe[0]) > len(fe_in[0]),
          f"{len(fe[0]) if fe else 0} columns, input {len(fe_in[0]) if fe_in else 0}")

    bm = outs.get("benchmark")
    nums = re.findall(r'":\s*-?\d+\.?\d*', json.dumps(bm)) if bm else []
    check("benchmark_has_results", bool(bm) and not (isinstance(bm, dict) and "_fetch_error" in bm) and len(nums) > 0,
          str(bm)[:120])
    for name, payload in outs.items():
        if isinstance(payload, dict) and "_fetch_error" in payload:
            check(f"output_fetch_{name}", False, payload)
    return rows


# ── running workflows ─────────────────────────────────────────────────────────
def run_one(bp, di, inputs, timeout):
    t0 = time.monotonic()
    sub = orch("POST", "/workflows", {"blueprint": bp, "dockerinfo": di, "inputs": inputs})
    wf = sub.get("workflow_id") if isinstance(sub, dict) else None
    if not wf:
        return {"status": "submit failed", "error": str(sub)[:300], "tasks": []}
    w = {}
    while time.monotonic() - t0 < timeout:
        time.sleep(0.5)
        w = orch("GET", f"/workflows/{wf}")
        if w.get("status") in DONE:
            break
    tasks = orch("GET", f"/workflows/{wf}/tasks").get("tasks", [])
    status = w.get("status", "timeout")
    checks = integrity(wf, tasks) if status in ("complete", "completed") else []
    return {"workflow_id": wf, "status": status, "error": w.get("error"), "tasks": tasks,
            "client_s": round(time.monotonic() - t0, 2), "checks": checks}


def run_rounds(ev: Evidence, parallel, warmup, repeat, fetch, timeout=1800):
    global HEADERS
    HEADERS = orch_headers()
    n = None if fetch else make_sample()
    bp, di, inputs = workflow_definition(fetch)
    sampler = Sampler(ev.path / "resources.tsv")
    sampler.start()
    rows, all_wf, all_checks = [], [], []
    for rnd in range(1, warmup + repeat + 1):
        kind = "warmup" if rnd <= warmup else "measured"
        out = [None] * parallel

        def worker(i):
            out[i] = run_one(bp, di, inputs, timeout)
        th = [threading.Thread(target=worker, args=(i,)) for i in range(parallel)]
        [t.start() for t in th]
        [t.join() for t in th]
        line = []
        for r in out:
            st = step_times(r["tasks"])
            ok_checks = all(c["ok"] for c in r.get("checks", [])) if r.get("checks") else False
            rows.append({"round": rnd, "kind": kind, "workflow_id": r.get("workflow_id"), "status": r["status"],
                         "total_s": orch_total(r["tasks"]) if r["tasks"] else None, "client_s": r.get("client_s"),
                         "integrity_ok": ok_checks, "error": (r.get("error") or "")[:200],
                         **{f"step_{k}_s": v for k, v in st.items()}})
            all_checks += [dict(c, round=rnd, kind=kind) for c in r.get("checks", [])]
            line.append(f"{r['status']} {rows[-1]['total_s']}s integrity {'OK' if ok_checks else 'FAIL'}")
        all_wf.append({"round": rnd, "kind": kind, "results": out})
        print(f"round {rnd}/{warmup + repeat} [{kind}] x{parallel}: " + "; ".join(line))
    sampler.stop.set()
    sampler.join(timeout=10)
    ev.csv("results.csv", rows)
    ev.csv("integrity.csv", all_checks)
    ev.json("workflows.json", all_wf)
    summary = summarise(rows, all_checks, sampler.summary(), parallel, warmup, repeat, fetch, n)
    ev.json("summary.json", summary)
    print_summary(summary)
    print(f"\nevidence: {ev.path}")
    return summary


def stats(vals):
    vals = sorted(v for v in vals if isinstance(v, (int, float)))
    if not vals:
        return None
    p95 = vals[min(len(vals) - 1, math.ceil(0.95 * len(vals)) - 1)]
    return {"n": len(vals), "median": round(statistics.median(vals), 2), "mean": round(statistics.mean(vals), 2),
            "min": vals[0], "p95": p95, "max": vals[-1]}


def summarise(rows, checks, res, parallel, warmup, repeat, fetch, sample_rows):
    m = [r for r in rows if r["kind"] == "measured"]
    ok = [r for r in m if r["status"] in ("complete", "completed")]
    mc = [c for c in checks if c["kind"] == "measured"]
    failed_checks = sorted({c["check"] for c in mc if not c["ok"]})
    steps = sorted({k for r in ok for k in r if k.startswith("step_")})
    return {"generated": datetime.now().isoformat(timespec="seconds"), "parallel": parallel, "warmup": warmup,
            "repeat": repeat, "mode": "with FetchData" if fetch else f"no FetchData, synthetic sample ({sample_rows} readings)",
            "workflows": len(m), "completed": len(ok), "success_rate_pct": round(100 * len(ok) / len(m), 1) if m else None,
            "integrity_ok": sum(1 for r in ok if r["integrity_ok"]),
            "integrity_rate_pct": round(100 * sum(1 for r in ok if r["integrity_ok"]) / len(ok), 1) if ok else None,
            "failed_checks": failed_checks, "total_s": stats([r["total_s"] for r in ok]),
            "steps_s": {s[5:-2]: stats([r.get(s) for r in ok]) for s in steps}, "resources": res,
            "orchestrator_workers": len([l for l in docker("ps", "--format", "{{.Names}}").stdout.split() if "orchestrator-worker" in l]),
            "docker_cpus": docker("info", "--format", "{{.NCPU}}").stdout.strip(),
            "docker_mem_gib": round(int(docker("info", "--format", "{{.MemTotal}}").stdout.strip() or 0) / 1024 ** 3, 1),
            "host": sys.platform}


def print_summary(s):
    print(f"\nSUMMARY: {s['parallel']} at once, {s['repeat']} round(s), {s['warmup']} warm-up, {s['mode']}")
    print(f"  success:   {s['completed']}/{s['workflows']} ({s['success_rate_pct']}%)")
    print(f"  integrity: {s['integrity_ok']}/{s['completed']} ({s['integrity_rate_pct']}%)"
          + (f"  failed checks: {', '.join(s['failed_checks'])}" if s["failed_checks"] else ""))
    t = s["total_s"]
    if t:
        print(f"  total per workflow: median {t['median']}s, mean {t['mean']}s, min {t['min']}s, p95 {t['p95']}s, max {t['max']}s")
    tr = s["steps_s"].get("model_training")
    if tr:
        print(f"  training step:      median {tr['median']}s, p95 {tr['p95']}s, max {tr['max']}s")
    top = sorted(s["resources"].items(), key=lambda kv: -kv[1]["cpu_peak_pct"])[:3]
    print("  peak CPU: " + ", ".join(f"{k} {v['cpu_peak_pct']}% (mem {v['mem_peak_mib']} MiB)" for k, v in top))
    print(f"  setup: {s['orchestrator_workers']} orchestrator workers, Docker {s['docker_cpus']} CPUs / {s['docker_mem_gib']} GiB, {s['host']}")


# ── subcommands ───────────────────────────────────────────────────────────────
def cmd_preflight(a):
    ev = Evidence("preflight")
    rows, ok = [], True
    for name in S["services"]:
        state = docker("inspect", name, "--format", "{{.State.Status}} {{.Config.Image}}").stdout.strip() or "missing"
        h = healthy(name)
        needed = a.fetch or name != "pt-data-provision"
        rows.append({"service": name, "state": state, "healthy": h, "needed": needed})
        print(f"  {name:20} {'healthy' if h else 'NOT healthy':12} {state}{'' if needed else '  (not needed without --fetch)'}")
        ok &= h or not needed
    if a.fetch:
        code, body = http("GET", f"http://localhost:{S['services']['pt-data-provision']['host_port']}/health")
        disabled = "disabled" in json.dumps(body)
        print(f"  data provision sources: {body}")
        ok &= not disabled
    oh = http("GET", S["orchestrator_url"] + "/health")[0] == 200
    wd = docker("inspect", "orchestrator-worker-1", "--format", '{{index .Config.Labels "com.docker.compose.project.working_dir"}}').stdout.strip()
    nn = docker("exec", "orchestrator-worker-1", "sh", "-c", "grep -rl node_name /app --include=*.py | head -1").stdout.strip()
    print(f"  orchestrator: {'healthy' if oh else 'NOT healthy'}; built from {wd or '?'}; sends node_name: {'yes' if nn else 'NO'}")
    ok &= oh and bool(nn)
    export = S["delivery_dir"] / "export" / "full_use_case_pipeline-export.zip"
    print(f"  delivery export: {'found' if export.exists() else 'MISSING'} ({export})")
    ok &= export.exists()
    ev.json("preflight.json", {"services": rows, "orchestrator_healthy": oh, "orchestrator_dir": wd,
                               "node_name": bool(nn), "export": str(export), "fetch": a.fetch})
    print(f"\nRESULT: {'PASS' if ok else 'BLOCKED'}  (evidence: {ev.path})")


def cmd_baseline(a):
    run_rounds(Evidence("baseline" + ("-fetch" if a.fetch else "")), 1, a.warmup, a.repeat, a.fetch)


def cmd_concurrency(a):
    run_rounds(Evidence(f"concurrency-x{a.parallel}" + ("-fetch" if a.fetch else "")), a.parallel, a.warmup, a.repeat, a.fetch)


def cmd_recovery(a):
    """Restart every needed service at once, time until each is healthy, then a cold and a warm run."""
    global HEADERS
    ev = Evidence("recovery" + ("-fetch" if a.fetch else ""))
    names = [n for n in S["services"] if a.fetch or n != "pt-data-provision"]
    t0 = time.monotonic()
    r = docker("restart", *names, timeout=300)
    print(f"restarted {len(names)} services in {time.monotonic() - t0:.1f}s (rc {r.returncode})")
    ready = {}
    while len(ready) < len(names) and time.monotonic() - t0 < 600:
        for n in names:
            if n not in ready and healthy(n):
                ready[n] = round(time.monotonic() - t0, 1)
        time.sleep(0.5)
    for n in names:
        print(f"  {n:20} healthy after {ready.get(n, 'NOT within 600')} s")
    print("cold run (first after restart), then warm run:")
    summary = run_rounds(ev, 1, 0, 2, a.fetch)
    rows = list(csv.DictReader(open(ev.path / "results.csv", encoding="utf-8")))
    rec = {"time_to_healthy_s": ready, "all_healthy_s": max(ready.values()) if len(ready) == len(names) else None,
           "cold_run_s": rows[0].get("total_s") if rows else None, "warm_run_s": rows[1].get("total_s") if len(rows) > 1 else None,
           "cold_run_status": rows[0].get("status") if rows else None}
    ev.json("recovery.json", rec)
    print(f"\nRECOVERY: all healthy after {rec['all_healthy_s']} s; cold run {rec['cold_run_s']} s ({rec['cold_run_status']}); warm run {rec['warm_run_s']} s")


def cmd_uptime(a):
    ev = Evidence("uptime")
    names = [n for n in S["services"] if a.fetch or n != "pt-data-provision"]
    path = ev.path / "uptime.tsv"
    path.write_text("time\t" + "\t".join(names + ["orchestrator"]) + "\n", encoding="utf-8")
    up = {n: 0 for n in names + ["orchestrator"]}
    end, checks = time.monotonic() + a.minutes * 60, 0
    print(f"checking every {a.interval}s for {a.minutes} min (Ctrl+C stops early; results are kept)")
    try:
        while time.monotonic() < end:
            checks += 1
            row = {n: healthy(n) for n in names}
            row["orchestrator"] = http("GET", S["orchestrator_url"] + "/health", timeout=5)[0] == 200
            for n, v in row.items():
                up[n] += v
            with open(path, "a", encoding="utf-8") as f:
                f.write(datetime.now().isoformat(timespec="seconds") + "\t" + "\t".join("1" if row[n] else "0" for n in up) + "\n")
            if checks % 10 == 0:
                print(f"  {checks} checks: " + ", ".join(f"{n} {100 * up[n] / checks:.1f}%" for n in up))
            time.sleep(a.interval)
    except KeyboardInterrupt:
        print("stopped early")
    res = {n: round(100 * v / checks, 2) for n, v in up.items()} if checks else {}
    ev.json("summary.json", {"checks": checks, "interval_s": a.interval, "availability_pct": res,
                             "minutes": round(checks * a.interval / 60, 1)})
    print(f"\nAVAILABILITY over {checks} checks: " + ", ".join(f"{n} {v}%" for n, v in res.items()))
    print(f"evidence: {ev.path}")


def cmd_report(a):
    rows = []
    for d in sorted(S["evidence_dir"].glob("*-*")):
        f = d / "summary.json"
        if not f.exists():
            continue
        s = json.loads(f.read_text(encoding="utf-8"))
        test = d.name.split("-", 2)[-1]
        if "availability_pct" in s:
            rows.append({"test": test, "when": d.name[:15], "result": ", ".join(f"{k} {v}%" for k, v in s["availability_pct"].items())})
            continue
        t = s.get("total_s") or {}
        rec = json.loads((d / "recovery.json").read_text()) if (d / "recovery.json").exists() else None
        rows.append({"test": test, "when": d.name[:15], "mode": s.get("mode"),
                     "result": f"{s['completed']}/{s['workflows']} ok, integrity {s['integrity_rate_pct']}%, "
                               f"median {t.get('median')}s, p95 {t.get('p95')}s"
                               + (f"; recovery: healthy {rec['all_healthy_s']}s, cold {rec['cold_run_s']}s" if rec else "")
                               + (f"; failed checks: {', '.join(s['failed_checks'])}" if s.get("failed_checks") else "")})
    base = [json.loads((d / "summary.json").read_text()) for d in sorted(S["evidence_dir"].glob("*-baseline*")) if (d / "summary.json").exists()]
    drift = None
    if len(base) >= 2 and all(b.get("total_s") for b in base):
        meds = [b["total_s"]["median"] for b in base]
        drift = round(100 * (max(meds) - min(meds)) / min(meds), 1)
    lines = ["# Portuguese node T3.4 results", "", f"Generated {datetime.now():%Y-%m-%d %H:%M}", "",
             "| Test | When | Result |", "|---|---|---|"] + [f"| {r['test']} | {r['when']} | {r['result']} |" for r in rows]
    lines += ["", f"Stability (baseline medians across runs): " + (f"{drift}% spread over {len(base)} baselines (target within 20%)" if drift is not None else "needs baselines on at least two days")]
    out = S["evidence_dir"] / "T34-REPORT.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nwritten {out}")


def main():
    ap = argparse.ArgumentParser(description="Portuguese node T3.4")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("preflight", "baseline", "concurrency", "recovery", "uptime", "report"):
        p = sub.add_parser(name)
        p.add_argument("--fetch", action="store_true", help="real workflow with FetchData (needs credentials)")
        if name == "baseline":
            p.add_argument("--warmup", type=int, default=2)
            p.add_argument("--repeat", type=int, default=10)
        if name == "concurrency":
            p.add_argument("--parallel", type=int, required=True)
            p.add_argument("--warmup", type=int, default=0)
            p.add_argument("--repeat", type=int, default=3)
        if name == "uptime":
            p.add_argument("--minutes", type=int, default=60)
            p.add_argument("--interval", type=int, default=60)
    a = ap.parse_args()
    {"preflight": cmd_preflight, "baseline": cmd_baseline, "concurrency": cmd_concurrency,
     "recovery": cmd_recovery, "uptime": cmd_uptime, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
