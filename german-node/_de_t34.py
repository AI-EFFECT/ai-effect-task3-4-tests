"""
German node T3.4: data processing pipeline through the WP3 orchestrator.

Runs against the TEST-ONLY patched copy (data-provision-service 3c32701, local branch
t34-concurrent, container dpp-t34) because the delivered service cannot run through the
orchestrator (DE-DEF-03: 30 s reply limit; DE-GAP-02: format=directory). The two patches
are the fixes recommended to the German team; nothing else in the pipeline changed.
Plain Python 3.10+, no extra packages; needs the docker CLI. Settings: t34-settings.json.

  python _de_t34.py preflight
  python _de_t34.py baseline    [--warmup 1 --repeat 5]      (about 2-3 min per run)
  python _de_t34.py concurrency --parallel 3 [--repeat 1]    (needs ~3 GB Docker memory per run)
  python _de_t34.py recovery                                 restart, time to healthy, cold + warm run
  python _de_t34.py uptime --minutes 60
  python _de_t34.py report

The data paths are sent as per-step parameters (needs the week3 orchestrator with
parameter support). Each completed run's outputs are checked inside the container with
the same validator as T3.3 script 11 (grid file loads, power flow, chronics shapes, gaps,
OpenDSS files) plus the json manifest. Outputs are deleted after checking (about 400 MB
each) unless --keep-outputs is given. Evidence: evidence/<timestamp>-<test>/.
"""
from __future__ import annotations

import argparse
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
DONE = ("complete", "completed", "failed")


def load_settings():
    p = HERE / "t34-settings.json"
    if not p.exists():
        sys.exit("Copy t34-settings.example.json to t34-settings.json first.")
    s = json.loads(p.read_text(encoding="utf-8"))
    s["dps_copy"] = Path(os.path.expanduser(s["dps_copy"]))
    s["evidence_dir"] = (HERE / s["evidence_dir"]).resolve()
    return s


S = load_settings()
NODE_KEY = "data_processing_pipeline1:ProcessData"


def docker(*a, timeout=120, stdin=None):
    try:
        return subprocess.run(["docker", *a], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, input=stdin, check=False)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(a, 124, "", "timeout")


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


def orch_headers():
    k = os.environ.get("ORCHESTRATOR_API_KEY", "").strip() or \
        docker("exec", S["orchestrator_api_container"], "printenv", "ORCHESTRATOR_API_KEY").stdout.strip()
    h = {"Content-Type": "application/json"}
    if k:
        h["Authorization"] = f"Bearer {k}"
    return h


HEADERS = {}


def orch(method, path, body=None):
    return http(method, S["orchestrator_url"].rstrip("/") + path, body, HEADERS)[1]


def healthy():
    return http("GET", S["service_url"].rstrip("/") + "/health", timeout=5)[0] == 200


class Evidence:
    def __init__(self, test):
        self.path = S["evidence_dir"] / f"{datetime.now():%Y%m%d-%H%M%S}-{test}"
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
    def __init__(self, path):
        super().__init__(daemon=True)
        self.path, self.stop, self.cpu, self.mem = path, threading.Event(), [], []
        path.write_text("time\tcpu_pct\tmem_mib\n", encoding="utf-8")

    def run(self):
        while not self.stop.is_set():
            r = docker("stats", "--no-stream", "--format", "{{.CPUPerc}}\t{{.MemUsage}}", S["service_container"], timeout=30)
            if r.returncode == 0 and "\t" in r.stdout:
                cpu, mem = r.stdout.strip().split("\t", 1)
                c, m = float(cpu.rstrip("%") or 0), to_mib(mem.split("/")[0].strip())
                self.cpu.append(c)
                self.mem.append(m)
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(f"{datetime.now().isoformat(timespec='seconds')}\t{c:.1f}\t{m:.1f}\n")
            self.stop.wait(2)

    def summary(self):
        return {"cpu_peak_pct": max(self.cpu, default=0), "cpu_mean_pct": round(statistics.mean(self.cpu), 1) if self.cpu else 0,
                "mem_peak_mib": round(max(self.mem, default=0), 1)}


def oom_state():
    return docker("inspect", S["service_container"], "--format",
                  "OOMKilled={{.State.OOMKilled}} Restarts={{.RestartCount}} Status={{.State.Status}}").stdout.strip()


def workflow_definition():
    export = S["dps_copy"] / "export-pipeline"
    bp = json.loads((export / "blueprint.json").read_text(encoding="utf-8"))
    di = json.loads((export / "dockerinfo.json").read_text(encoding="utf-8"))
    for e in di["docker_info_list"]:
        e["ip_address"] = S["service_host"]
    params = {NODE_KEY: {"monthly_models_dir": S["monthly_models_dir"], "pp_model_path": S["grid_model_path"],
                         "use_case": S["use_case"]}}
    return bp, di, params


def validator_code():
    """The T3.3 script 11 validator, unchanged, plus a manifest check."""
    src = (HERE / "t33_validator" / "11_validate_outputs.py").read_text(encoding="utf-8")
    m = re.search(r'VALIDATOR = r"""(.*?)"""', src, re.DOTALL)
    if not m:
        sys.exit("Could not find the validator in german-node/t33_validator/11_validate_outputs.py")
    return m.group(1)


VALIDATOR = None


def integrity(wf_id):
    out_dir, base = f"/shared/{wf_id}", f"/data/{S['grid_model_path']}"
    extra = r'''
try:
    man = json.load(open(os.path.join(out_dir, "manifest.json")))
    listed = set(man.get("files", []))
    on_disk = {os.path.relpath(os.path.join(r, f), out_dir) for r, _, fs in os.walk(out_dir) for f in fs} - {"manifest.json"}
    check("manifest_lists_all_outputs", listed >= on_disk and len(listed) >= 15, f"{len(listed)} listed, {len(on_disk)} on disk")
except Exception as exc:
    check("manifest_lists_all_outputs", False, f"{type(exc).__name__}: {exc}")
print(json.dumps({"checks": checks, "base_counts": base_counts, "pandas": pd.__version__, "pandapower": pp.__version__}))
'''
    code = f"import sys\nsys.argv = ['v', {out_dir!r}, {base!r}]\n" + VALIDATOR.rsplit("print(json.dumps(", 1)[0] + extra
    r = docker("exec", "-i", S["service_container"], "python", "-", timeout=900, stdin=code)
    lines = r.stdout.strip().splitlines()
    if r.returncode != 0 or not lines:
        return [{"check": "validator_ran", "ok": False, "detail": (r.stderr or "")[-300:]}]
    return json.loads(lines[-1])["checks"]


def ts(v):
    # Python 3.10 cannot parse a trailing "Z"
    return datetime.fromisoformat(v.replace("Z", "+00:00"))  # noqa: FURB162


def run_one(bp, di, params, timeout, keep):
    t0 = time.monotonic()
    sub = orch("POST", "/workflows", {"blueprint": bp, "dockerinfo": di, "inputs": [], "parameters": params})
    wf = sub.get("workflow_id") if isinstance(sub, dict) else None
    if not wf:
        return {"status": "submit failed", "error": str(sub)[:300], "tasks": [], "checks": []}
    w = {}
    while time.monotonic() - t0 < timeout:
        time.sleep(2)
        w = orch("GET", f"/workflows/{wf}")
        if w.get("status") in DONE:
            break
    tasks = orch("GET", f"/workflows/{wf}/tasks").get("tasks", [])
    status = w.get("status", "timeout")
    total = None
    if tasks and all(t.get("updated_at") for t in tasks):
        total = round((max(ts(t["updated_at"]) for t in tasks) - min(ts(t["created_at"]) for t in tasks)).total_seconds(), 1)
    out_ref = ((tasks[0].get("output_refs") or [{}])[0]) if tasks else {}
    checks = integrity(wf) if status in ("complete", "completed") else []
    if not keep:
        docker("exec", S["service_container"], "rm", "-rf", f"/shared/{wf}", timeout=120)
    return {"workflow_id": wf, "status": status, "error": w.get("error"), "total_s": total,
            "client_s": round(time.monotonic() - t0, 1), "output_ref": out_ref, "tasks": tasks, "checks": checks}


def stats(vals):
    vals = sorted(v for v in vals if isinstance(v, (int, float)))
    if not vals:
        return None
    p95 = vals[min(len(vals) - 1, math.ceil(0.95 * len(vals)) - 1)]
    return {"n": len(vals), "median": round(statistics.median(vals), 1), "mean": round(statistics.mean(vals), 1),
            "min": vals[0], "p95": p95, "max": vals[-1]}


def run_rounds(ev, parallel, warmup, repeat, keep=False, timeout=1800):
    global HEADERS, VALIDATOR
    HEADERS, VALIDATOR = orch_headers(), validator_code()
    bp, di, params = workflow_definition()
    sampler = Sampler(ev.path / "resources.tsv")
    sampler.start()
    rows, checks_all, raw = [], [], []
    for rnd in range(1, warmup + repeat + 1):
        kind = "warmup" if rnd <= warmup else "measured"
        state = oom_state()
        if "Status=running" not in state or not healthy():
            print(f"round {rnd}: service container is not running/healthy ({state}); stopping this test here.")
            rows.append({"round": rnd, "kind": kind, "status": "not run: container down", "error": state})
            break
        out = [None] * parallel

        def go(i, out=out):
            out[i] = run_one(bp, di, params, timeout, keep)
        th = [threading.Thread(target=go, args=(i,)) for i in range(parallel)]
        [t.start() for t in th]
        [t.join() for t in th]
        line = []
        for r in out:
            ok = bool(r["checks"]) and all(c["ok"] for c in r["checks"])
            failed = sorted(c["check"] for c in r["checks"] if not c["ok"])
            rows.append({"round": rnd, "kind": kind, "workflow_id": r.get("workflow_id"), "status": r["status"],
                         "total_s": r.get("total_s"), "client_s": r.get("client_s"), "integrity_ok": ok,
                         "failed_checks": ";".join(failed), "output_format": (r.get("output_ref") or {}).get("format"),
                         "error": (r.get("error") or "")[:200]})
            checks_all += [dict(c, workflow_id=r.get("workflow_id"), round=rnd, kind=kind) for c in r["checks"]]
            line.append(f"{r['status']} {r.get('total_s')}s integrity {'OK' if ok else 'FAIL ' + ','.join(failed)}")
        raw.append({"round": rnd, "kind": kind, "results": out, "container": oom_state()})
        print(f"round {rnd}/{warmup + repeat} [{kind}] x{parallel}: " + "; ".join(line) + f"   [{oom_state()}]")
    sampler.stop.set()
    sampler.join(timeout=10)
    ev.csv("results.csv", rows)
    ev.csv("integrity.csv", checks_all)
    ev.json("workflows.json", raw)
    m = [r for r in rows if r["kind"] == "measured"]
    m = [r for r in m if not str(r["status"]).startswith("not run")] + [r for r in m if str(r["status"]).startswith("not run")][:0]
    ok = [r for r in m if r["status"] in ("complete", "completed")]
    mem = docker("info", "--format", "{{.MemTotal}}").stdout.strip()
    s = {"generated": datetime.now().isoformat(timespec="seconds"), "parallel": parallel, "warmup": warmup, "repeat": repeat,
         "build": "TEST-ONLY patched copy (branch t34-concurrent): concurrent handler + json manifest",
         "workflows": len(m), "completed": len(ok), "success_rate_pct": round(100 * len(ok) / len(m), 1) if m else None,
         "integrity_ok": sum(r["integrity_ok"] for r in ok),
         "integrity_rate_pct": round(100 * sum(r["integrity_ok"] for r in ok) / len(ok), 1) if ok else None,
         "failed_checks": sorted({c for r in ok for c in r["failed_checks"].split(";") if c}),
         "errors": sorted({r["error"] for r in m if r["error"]})[:5],
         "total_s": stats([r["total_s"] for r in ok]), "resources": sampler.summary(), "container_after": oom_state(),
         "docker_cpus": docker("info", "--format", "{{.NCPU}}").stdout.strip(),
         "docker_mem_gib": round(int(mem) / 1024 ** 3, 1) if mem.isdigit() else None, "host": sys.platform}
    ev.json("summary.json", s)
    t = s["total_s"] or {}
    print(f"\nSUMMARY: {parallel} at once, {repeat} round(s), {warmup} warm-up ({s['build']})")
    print(f"  success:   {s['completed']}/{s['workflows']} ({s['success_rate_pct']}%)" + (f"  errors: {s['errors']}" if s["errors"] else ""))
    print(f"  integrity: {s['integrity_ok']}/{s['completed']} ({s['integrity_rate_pct']}%)" + (f"  failed: {', '.join(s['failed_checks'])}" if s["failed_checks"] else ""))
    if t:
        print(f"  time per workflow: median {t['median']}s, mean {t['mean']}s, min {t['min']}s, p95 {t['p95']}s, max {t['max']}s")
    r = s["resources"]
    print(f"  container: peak CPU {r['cpu_peak_pct']}%, mean {r['cpu_mean_pct']}%, peak memory {r['mem_peak_mib']} MiB; {s['container_after']}")
    print(f"  setup: Docker {s['docker_cpus']} CPUs / {s['docker_mem_gib']} GiB, {s['host']}")
    print(f"evidence: {ev.path}")
    return s


def cmd_preflight(a):
    ev = Evidence("preflight")
    branch = subprocess.run(["git", "-C", str(S["dps_copy"]), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True, check=False).stdout.strip()
    base = subprocess.run(["git", "-C", str(S["dps_copy"]), "merge-base", "HEAD", "3c32701"], capture_output=True, text=True, check=False).stdout.strip()[:7]
    changed = subprocess.run(["git", "-C", str(S["dps_copy"]), "status", "--short"], capture_output=True, text=True, check=False).stdout.split("\n")
    patched = [l.strip() for l in changed if l.strip()]
    h = healthy()
    image = docker("inspect", S["service_container"], "--format", "{{.Config.Image}} {{.State.Status}}").stdout.strip()
    pandas = docker("exec", S["service_container"], "python", "-c", "import pandas;print(pandas.__version__)").stdout.strip()
    seen = docker("exec", S["service_container"], "sh", "-c", f"ls /data/{S['monthly_models_dir']}/*.json 2>/dev/null | wc -l").stdout.strip()
    months = int(seen) if seen.isdigit() else 0  # counted INSIDE the container, as the service sees it
    oh = http("GET", S["orchestrator_url"] + "/health")[0] == 200
    params = docker("exec", "orchestrator-api-1", "sh", "-c", "grep -l 'parameters' /app/src/api/models.py").stdout.strip()
    mem = docker("info", "--format", "{{.MemTotal}}").stdout.strip()
    mem_gib = round(int(mem) / 1024 ** 3, 1) if mem.isdigit() else None
    info = {"copy": str(S["dps_copy"]), "branch": branch, "base_commit": base, "patched_files": patched, "service_healthy": h,
            "image": image, "pandas": pandas, "monthly_models": months, "orchestrator_healthy": oh,
            "orchestrator_parameters": bool(params), "docker_mem_gib": mem_gib}
    for k, v in info.items():
        print(f"  {k}: {v}")
    ev.json("preflight.json", info)
    ok = h and oh and bool(params) and months == 12 and base == "3c32701"
    if mem_gib and mem_gib < 3.5:
        print("  note: under 3.5 GiB Docker memory; one run needs about 2.8 GiB")
    print(f"\nRESULT: {'PASS' if ok else 'BLOCKED'}  (evidence: {ev.path})")


def cmd_baseline(a):
    run_rounds(Evidence("baseline"), 1, a.warmup, a.repeat, a.keep_outputs)


def cmd_concurrency(a):
    run_rounds(Evidence(f"concurrency-x{a.parallel}"), a.parallel, 0, a.repeat, a.keep_outputs)


def cmd_recovery(a):
    ev = Evidence("recovery")
    t0 = time.monotonic()
    docker("restart", S["service_container"], timeout=300)
    ready = None
    while time.monotonic() - t0 < 300:
        if healthy():
            ready = round(time.monotonic() - t0, 1)
            break
        time.sleep(0.5)
    print(f"service healthy again after {ready} s")
    run_rounds(ev, 1, 0, 2, a.keep_outputs)
    with open(ev.path / "results.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    rec = {"time_to_healthy_s": ready, "cold_run_s": rows[0]["total_s"] if rows else None,
           "warm_run_s": rows[1]["total_s"] if len(rows) > 1 else None, "cold_status": rows[0]["status"] if rows else None}
    ev.json("recovery.json", rec)
    print(f"\nRECOVERY: healthy after {ready} s; cold run {rec['cold_run_s']} s ({rec['cold_status']}); warm run {rec['warm_run_s']} s")


def cmd_uptime(a):
    ev = Evidence("uptime")
    p = ev.path / "uptime.tsv"
    p.write_text("time\tservice\torchestrator\n", encoding="utf-8")
    n, up_s, up_o, end = 0, 0, 0, time.monotonic() + a.minutes * 60
    try:
        while time.monotonic() < end:
            n += 1
            s, o = healthy(), http("GET", S["orchestrator_url"] + "/health", timeout=5)[0] == 200
            up_s, up_o = up_s + s, up_o + o
            with open(p, "a", encoding="utf-8") as f:
                f.write(f"{datetime.now().isoformat(timespec='seconds')}\t{int(s)}\t{int(o)}\n")
            if n % 10 == 0:
                print(f"  {n} checks: service {100 * up_s / n:.1f}%, orchestrator {100 * up_o / n:.1f}%")
            time.sleep(a.interval)
    except KeyboardInterrupt:
        print("stopped early")
    res = {"checks": n, "interval_s": a.interval, "availability_pct": {"service": round(100 * up_s / n, 2) if n else None,
                                                                         "orchestrator": round(100 * up_o / n, 2) if n else None}}
    ev.json("summary.json", res)
    print(f"\nAVAILABILITY over {n} checks: {res['availability_pct']}\nevidence: {ev.path}")


def cmd_report(a):
    lines = ["# German node T3.4 results (TEST-ONLY patched build)", "",
             ("Build: data-provision-service 3c32701, local branch t34-concurrent, with two test patches "
             "(concurrent handler; json manifest instead of format=directory). The delivered service cannot run "
             "through the orchestrator (DE-DEF-03, DE-GAP-02)."), "", f"Generated {datetime.now():%Y-%m-%d %H:%M}", "",
             "| Test | When | Result |", "|---|---|---|"]
    base_meds = []
    for d in sorted(S["evidence_dir"].glob("2*")):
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
                   f"p95 {t.get('p95')}s, peak mem {s['resources']['mem_peak_mib']} MiB"
                   + (f"; failed checks: {', '.join(s['failed_checks'])}" if s.get("failed_checks") else "")
                   + (f"; errors: {s['errors']}" if s.get("errors") else "")
                   + (f"; recovery: healthy {rec['time_to_healthy_s']}s, cold {rec['cold_run_s']}s" if rec else ""))
            if test == "baseline" and t:
                base_meds.append(t["median"])
        lines.append(f"| {test} | {d.name[:15]} | {res} |")
    drift = f"{round(100 * (max(base_meds) - min(base_meds)) / min(base_meds), 1)}% spread over {len(base_meds)} baselines (target within 20%)" \
        if len(base_meds) >= 2 else "needs baselines on at least two days"
    lines += ["", f"Stability: {drift}"]
    out = S["evidence_dir"] / "T34-REPORT.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines) + f"\n\nwritten {out}")


def main():
    ap = argparse.ArgumentParser(description="German node T3.4")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("preflight", "baseline", "concurrency", "recovery", "uptime", "report"):
        p = sub.add_parser(name)
        p.add_argument("--keep-outputs", action="store_true")
        if name == "baseline":
            p.add_argument("--warmup", type=int, default=1)
            p.add_argument("--repeat", type=int, default=5)
        if name == "concurrency":
            p.add_argument("--parallel", type=int, required=True)
            p.add_argument("--repeat", type=int, default=1)
        if name == "uptime":
            p.add_argument("--minutes", type=int, default=60)
            p.add_argument("--interval", type=int, default=60)
    a = ap.parse_args()
    globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    main()
