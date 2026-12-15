"""
Dutch node HAI (human-AI interaction testing) T3.4, measured directly through the node's session proxy.

Code: paulban/ai-effect-wp3 at 22fbb6e (use-cases/dutch-node-hai-testing), unchanged; simulator
image built from AI-EFFECT/InteractiveAI branch feat/wp3-simulator-config-api. The CAB platform is
not started, so no participant uses the simulator: the test drives the session lifecycle and posts
stand-in results to the same collect endpoints the browser and survey use.

  python _hai_t34.py baseline [--warmup 1 --repeat 5]   start -> links open -> results posted -> complete
  python _hai_t34.py capacity --parallel 3              N starts at once against 2 slots, then complete them
  python _hai_t34.py reclaim [--budget 60 --wait 180]   abandon a session with a short budget: is the slot freed?
  python _hai_t34.py recovery                           restart the control service with a session open
  python _hai_t34.py uptime --minutes 30 --interval 30
  python _hai_t34.py report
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
import urllib.parse
import urllib.request
from datetime import datetime
from http.cookiejar import CookieJar
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = os.environ.get("HAI_BASE", "http://localhost:8443")
SVC = BASE + "/svc/hai"
CONTAINERS = ["hai-testing-service", "hai-session-proxy", "hai-redis", "hai-slot-1-simulator", "hai-slot-1-survey",
              "hai-slot-2-simulator", "hai-slot-2-survey"]
EVID = HERE / "evidence"


def docker(*a, timeout=120):
    try:
        return subprocess.run(["docker", *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(a, 124, "", "timeout")


KEY = os.environ.get("SERVICE_API_KEY", "").strip() or docker("exec", "hai-testing-service", "printenv", "SERVICE_API_KEY").stdout.strip()


def http(method, url, body=None, auth=True, timeout=180, opener=None):
    h = {"Content-Type": "application/json"}
    if auth and KEY:
        h["Authorization"] = f"Bearer {KEY}"
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None, h, method=method)
    try:
        with (opener or urllib.request.build_opener()).open(req, timeout=timeout) as r:
            raw = r.read()
            try:
                return r.status, json.loads(raw or b"{}")
            except json.JSONDecodeError:
                return r.status, {"text": raw[:200].decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        return e.code, {"http_error": e.code, "body": e.read().decode("utf-8", "replace")[:300]}
    except Exception as e:  # noqa: BLE001
        return 0, {"error": str(e)}


def healthy():
    return http("GET", SVC + "/health", auth=False, timeout=5)[0] == 200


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
    def __init__(self, path):
        super().__init__(daemon=True)
        self.path, self.stop, self.mem, self.peak = path, threading.Event(), [], {}
        path.write_text("time\tcontainer\tcpu_pct\tmem_mib\n", encoding="utf-8")

    def run(self):
        while not self.stop.is_set():
            r = docker("stats", "--no-stream", "--format", "{{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}", *CONTAINERS, timeout=30)
            if r.returncode == 0:
                tm, now = 0.0, datetime.now().isoformat(timespec="seconds")
                with open(self.path, "a", encoding="utf-8") as f:
                    for line in r.stdout.strip().splitlines():
                        name, cpu, mem = line.split("\t")
                        c, m = float(cpu.rstrip("%") or 0), to_mib(mem.split("/")[0].strip())
                        tm += m
                        p = self.peak.setdefault(name, [0.0, 0.0])
                        p[0], p[1] = max(p[0], c), max(p[1], m)
                        f.write(f"{now}\t{name}\t{c:.1f}\t{m:.1f}\n")
                self.mem.append(tm)
            self.stop.wait(2)

    def summary(self):
        return {"total_mem_peak_mib": round(max(self.mem, default=0), 1),
                "per_container_peak": {k: {"cpu_pct": round(v[0], 1), "mem_mib": round(v[1], 1)} for k, v in self.peak.items()}}


def start(tag, budget=None):
    sid = f"t34-{tag}-{int(time.time() * 1000)}"
    spec = {"session_timeout_seconds": budget} if budget else {}
    inputs = [{"protocol": "inline", "uri": base64.b64encode(json.dumps(spec).encode()).decode(), "format": "json"}] if spec else []
    t0 = time.monotonic()
    code, r = http("POST", SVC + "/control/execute", {"method": "StartHumanAISession", "workflow_id": sid, "task_id": sid, "inputs": inputs})
    start_s = round(time.monotonic() - t0, 2)
    links = {}
    if r.get("status") == "pending" and (r.get("output") or {}).get("uri"):
        links = json.loads(base64.b64decode(r["output"]["uri"]))
    return {"session_id": sid, "http": code, "start_status": r.get("status") or f"http {code}", "start_s": start_s,
            "start_error": (r.get("error") or r.get("body") or "")[:200], "links": links}


def open_link(url):
    """Open a participant link like a browser: token exchanged for a cookie, redirect followed."""
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    t0 = time.monotonic()
    req = urllib.request.Request(url, method="GET")
    try:
        with opener.open(req, timeout=120) as r:
            body = r.read(400).decode("utf-8", "replace")
            return r.status, round(time.monotonic() - t0, 2), body[:80].replace("\n", " ")
    except urllib.error.HTTPError as e:
        return e.code, round(time.monotonic() - t0, 2), ""
    except Exception as e:  # noqa: BLE001
        return 0, round(time.monotonic() - t0, 2), str(e)[:80]


def token_of(url):
    return urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("t", [""])[0]


def finish(s):
    """Post stand-in trace and survey results, then wait for the session to report complete."""
    tok, sid = token_of(s["links"].get("gui_url", "")), s["session_id"]
    t0 = time.monotonic()
    marker = f"t34-marker-{sid}"
    c1, _ = http("POST", BASE + "/wp3/collect/session-trace", {"session_id": sid, "session_token": tok, "trace": [{"t34": marker}]}, auth=False)
    c2, _ = http("POST", BASE + "/wp3/collect/survey-outcome", {"session_id": sid, "session_token": tok, "answers": {"t34": marker}}, auth=False)
    status = None
    while time.monotonic() - t0 < 120:
        status = http("GET", f"{SVC}/control/status/{sid}")[1].get("status")
        if status in ("complete", "completed", "failed"):
            break
        time.sleep(0.5)
    complete_s = round(time.monotonic() - t0, 2)
    out = http("GET", f"{SVC}/control/output/{sid}")[1]
    uri = (out.get("output") or out).get("uri", "") if isinstance(out, dict) else ""
    data_ok = False
    if uri.startswith("http"):
        code, data = http("GET", uri)
        data_ok = code == 200 and json.dumps(data).count(marker) >= 2
    bad = http("POST", BASE + "/wp3/collect/survey-outcome", {"session_id": sid, "session_token": tok[:-4] + "xxxx", "answers": {}}, auth=False)[0]
    return {"trace_http": c1, "survey_http": c2, "final_status": status, "complete_s": complete_s,
            "result_has_both": data_ok, "forged_token_http": bad}


def lifecycle(tag):
    s = start(tag)
    row = {k: v for k, v in s.items() if k != "links"}
    if s["start_status"] != "pending":
        row.update(final_status="not started")
        return row, []
    g = open_link(s["links"]["gui_url"])
    v = open_link(s["links"]["survey_url"])
    row.update(gui_http=g[0], gui_open_s=g[1], survey_http=v[0], survey_open_s=v[1])
    row.update(finish(s))
    checks = [("session_started", True), ("gui_link_opens", g[0] == 200), ("survey_link_opens", v[0] == 200),
              ("results_accepted", row["trace_http"] == 200 and row["survey_http"] == 200),
              ("session_completes", row["final_status"] in ("complete", "completed")),
              ("result_holds_both_parts", row["result_has_both"]), ("forged_token_rejected", row["forged_token_http"] in (401, 404))]
    row["failed_checks"] = ";".join(n for n, ok in checks if not ok)
    row["integrity_ok"] = all(ok for _, ok in checks)
    return row, checks


def stats(vals):
    vals = sorted(v for v in vals if isinstance(v, (int, float)))
    if not vals:
        return None
    return {"n": len(vals), "median": round(statistics.median(vals), 2), "min": vals[0],
            "p95": vals[min(len(vals) - 1, math.ceil(0.95 * len(vals)) - 1)], "max": vals[-1]}


def summarise(ev, rows, sampler, name):
    sampler.stop.set()
    sampler.join(timeout=10)
    ev.csv("results.csv", rows)
    m = [r for r in rows if r.get("kind", "measured") == "measured"]
    started = [r for r in m if r["start_status"] == "pending"]
    done = [r for r in started if r.get("final_status") in ("complete", "completed")]
    s = {"generated": datetime.now().isoformat(timespec="seconds"), "test": name, "sessions": len(m), "started": len(started),
         "rejected_no_slot": sum("slots are in use" in (r.get("start_error") or "") for r in m), "completed": len(done),
         "integrity_ok": sum(bool(r.get("integrity_ok")) for r in done),
         "failed_checks": sorted({c for r in m for c in (r.get("failed_checks") or "").split(";") if c}),
         "start_s": stats([r["start_s"] for r in started]), "gui_open_s": stats([r.get("gui_open_s") for r in started]),
         "complete_s": stats([r.get("complete_s") for r in done]), "resources": sampler.summary(),
         "errors": sorted({r["start_error"] for r in m if r.get("start_error")})[:5]}
    ev.json("summary.json", s)
    print(f"\nSUMMARY {name}: started {s['started']}/{s['sessions']}, rejected (no free slot) {s['rejected_no_slot']}, "
          f"completed {s['completed']}, all checks OK {s['integrity_ok']}" + (f"  failed: {', '.join(s['failed_checks'])}" if s["failed_checks"] else ""))
    for k in ("start_s", "gui_open_s", "complete_s"):
        if s[k]:
            print(f"  {k[:-2]}: median {s[k]['median']}s, p95 {s[k]['p95']}s, max {s[k]['max']}s")
    if s["errors"]:
        print(f"  errors: {s['errors']}")
    print(f"  memory, all HAI containers: peak {s['resources']['total_mem_peak_mib']} MiB")
    print(f"evidence: {ev.path}")
    return s


def cmd_baseline(a):
    ev, rows = Evidence("baseline"), []
    sm = Sampler(ev.path / "resources.tsv")
    sm.start()
    for rnd in range(1, a.warmup + a.repeat + 1):
        kind = "warmup" if rnd <= a.warmup else "measured"
        row, _ = lifecycle(f"r{rnd}")
        row.update(round=rnd, kind=kind)
        rows.append(row)
        print(f"round {rnd}/{a.warmup + a.repeat} [{kind}]: start {row['start_status']} {row['start_s']}s, "
              f"gui {row.get('gui_http')}, survey {row.get('survey_http')}, {row.get('final_status')} {row.get('complete_s')}s"
              + (f", failed: {row['failed_checks']}" if row.get("failed_checks") else "") + (f", error: {row['start_error']}" if row.get("start_error") else ""))
    summarise(ev, rows, sm, "baseline")


def cmd_capacity(a):
    ev, rows = Evidence(f"capacity-x{a.parallel}"), []
    sm = Sampler(ev.path / "resources.tsv")
    sm.start()
    for rnd in range(1, a.repeat + 1):
        out = [None] * a.parallel
        th = [threading.Thread(target=lambda i=i, out=out, rnd=rnd: out.__setitem__(i, start(f"c{rnd}j{i}"))) for i in range(a.parallel)]
        [t.start() for t in th]
        [t.join() for t in th]
        for s in out:
            row = {k: v for k, v in s.items() if k != "links"}
            row.update(round=rnd, kind="measured")
            if s["start_status"] == "pending":
                row.update(finish(s))
            rows.append(row)
        print(f"round {rnd} x{a.parallel}: " + "; ".join(
            f"{r['start_status']}{' (no free slot)' if 'slots are in use' in (r.get('start_error') or '') else ''} {r['start_s']}s"
            + (f" -> {r.get('final_status')}" if r['start_status'] == 'pending' else '') for r in rows[-a.parallel:]))
    summarise(ev, rows, sm, f"capacity-x{a.parallel}")


def cmd_reclaim(a):
    ev = Evidence("reclaim")
    s = start("abandon", budget=a.budget)
    print(f"abandoned session {s['session_id']}: start {s['start_status']}, budget {a.budget}s; waiting {a.wait}s without posting results")
    time.sleep(a.wait)
    st = http("GET", f"{SVC}/control/status/{s['session_id']}")[1]
    probe = [start("probe1"), start("probe2")]
    freed = sum(p["start_status"] == "pending" for p in probe)
    res = {"budget_s": a.budget, "waited_s": a.wait, "abandoned_status_after_wait": st.get("status"), "abandoned_error": st.get("error"),
           "new_sessions_started_of_2": freed, "probe_errors": [p["start_error"] for p in probe if p["start_error"]]}
    for p in probe:
        if p["start_status"] == "pending":
            finish(p)
    ev.json("reclaim.json", res)
    ok = st.get("status") == "failed" and freed == 2
    print(f"\nRECLAIM: abandoned session is '{st.get('status')}' after {a.wait}s (budget {a.budget}s); "
          f"{freed}/2 new sessions could start -> {'slot reclaimed' if ok else 'slot NOT reclaimed'}\nevidence: {ev.path}")
    print("note: if not reclaimed, the slot stays reserved until the 24 h reservation backstop or a service restart.")


def cmd_recovery(a):
    ev = Evidence("recovery")
    s = start("before-restart")
    t0 = time.monotonic()
    docker("restart", "hai-testing-service", timeout=300)
    ready = None
    while time.monotonic() - t0 < 300:
        if healthy():
            ready = round(time.monotonic() - t0, 1)
            break
        time.sleep(0.5)
    st = http("GET", f"{SVC}/control/status/{s['session_id']}")[1].get("status")
    after = finish(s) if s["start_status"] == "pending" else {}
    row, _ = lifecycle("after-restart")
    res = {"time_to_healthy_s": ready, "open_session_status_after_restart": st, "open_session_completed": after.get("final_status"),
           "fresh_session": {k: row.get(k) for k in ("start_status", "start_s", "final_status", "failed_checks")}}
    ev.json("recovery.json", res)
    print(f"\nRECOVERY: healthy after {ready}s; session open across the restart is '{st}' and then {after.get('final_status')}; "
          f"new session {row.get('start_status')} -> {row.get('final_status')}\nevidence: {ev.path}")


def cmd_uptime(a):
    ev = Evidence("uptime")
    n = up = up_p = 0
    end = time.monotonic() + a.minutes * 60
    with open(ev.path / "uptime.tsv", "w", encoding="utf-8") as f:
        f.write("time\tservice\tproxy\n")
        while time.monotonic() < end:
            n += 1
            s, p = healthy(), http("GET", BASE + "/healthz", auth=False, timeout=5)[0] == 200
            up, up_p = up + s, up_p + p
            f.write(f"{datetime.now().isoformat(timespec='seconds')}\t{int(s)}\t{int(p)}\n")
            f.flush()
            if n % 10 == 0:
                print(f"  {n} checks: service {100 * up / n:.1f}%, proxy {100 * up_p / n:.1f}%")
            time.sleep(a.interval)
    res = {"checks": n, "availability_pct": {"service": round(100 * up / n, 2), "proxy": round(100 * up_p / n, 2)}}
    ev.json("summary.json", res)
    print(f"\nAVAILABILITY over {n} checks: {res['availability_pct']}\nevidence: {ev.path}")


def cmd_report(a):
    lines = ["# Dutch node HAI T3.4 results", "",
             ("Code: paulban/ai-effect-wp3 22fbb6e (dutch-node-hai-testing), simulator from "
              "InteractiveAI feat/wp3-simulator-config-api. CAB platform not running; results posted as stand-ins."), "",
             "| Test | Result |", "|---|---|"]
    for d in sorted(EVID.glob("2*")):
        test = d.name.split("-", 2)[-1]
        for fname in ("summary.json", "reclaim.json", "recovery.json"):
            f = d / fname
            if f.exists():
                lines.append(f"| {test} ({d.name[:15]}) | {json.dumps(json.loads(f.read_text(encoding='utf-8')), default=str)[:400]} |")
    out = EVID / "T34-REPORT.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines) + f"\n\nwritten {out}")


def main():
    ap = argparse.ArgumentParser(description="Dutch HAI T3.4")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("baseline"); p.add_argument("--warmup", type=int, default=1); p.add_argument("--repeat", type=int, default=5)
    p = sub.add_parser("capacity"); p.add_argument("--parallel", type=int, required=True); p.add_argument("--repeat", type=int, default=1)
    p = sub.add_parser("reclaim"); p.add_argument("--budget", type=int, default=60); p.add_argument("--wait", type=int, default=180)
    sub.add_parser("recovery")
    p = sub.add_parser("uptime"); p.add_argument("--minutes", type=int, default=30); p.add_argument("--interval", type=int, default=30)
    sub.add_parser("report")
    a = ap.parse_args()
    EVID.mkdir(exist_ok=True)
    if a.cmd != "report" and not healthy():
        sys.exit(f"{SVC}/health is not answering. Is the HAI stack up (setup/dutch/start_hai.ps1)?")
    globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    main()
