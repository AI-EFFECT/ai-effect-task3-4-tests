"""
11 - Validate the outputs of the last ProcessData run (script 10).

Runs inside the service container, with the container's own pandas and pandapower:
  - the written grid file (ppnet/*_incl_max_values.json) loads again (DE-DEF-01)
  - its buses, lines, loads and generators match the base grid
  - an AC power flow on it converges
  - the five Grid2Op chronics files have matching rows, no gaps, and one column
    per load (load_p, load_q) or per generator (prod_p, prod_q, prod_v)
  - the time series cover at least a full year at 5-minute steps
  - every OpenDSS file is non-empty

Part of the AI-EFFECT Task 3.3 German node test package. Read README.md first.
Preserve the timestamped evidence folder, including failed or blocked results.
"""
from __future__ import annotations

import argparse
import json

from _support import Blocked, assert_baseline, container_python, load_last_run, run_test, write_csv

parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
parser.add_argument("--workflow-id", help="Validate this workflow instead of the last script 10 run.")
args = parser.parse_args()

VALIDATOR = r"""
import glob, json, os, sys, traceback
import pandas as pd, pandapower as pp
out_dir, base_path = sys.argv[1], sys.argv[2]
checks = []
def check(name, ok, detail=""):
    checks.append({"check": name, "ok": bool(ok), "detail": str(detail)[:400]})

base = pp.from_json(base_path)
counts = lambda n: {"bus": len(n.bus), "line": len(n.line), "load": len(n.load), "sgen": len(n.sgen), "trafo": len(n.trafo)}
base_counts = counts(base)

grids = glob.glob(os.path.join(out_dir, "ppnet", "*_incl_max_values.json"))
check("grid_file_written", len(grids) == 1, grids)
net = None
if grids:
    try:
        net = pp.from_json(grids[0])
        check("grid_file_loads", True, os.path.basename(grids[0]))
    except Exception as exc:
        check("grid_file_loads", False, f"{type(exc).__name__}: {exc}")
if net is not None:
    check("grid_matches_base", counts(net) == base_counts, {"written": counts(net), "base": base_counts})
    try:
        pp.runpp(net)
        check("power_flow_converges", net.converged,
              f"vm_pu {net.res_bus.vm_pu.min():.4f} to {net.res_bus.vm_pu.max():.4f}")
    except Exception as exc:
        check("power_flow_converges", False, f"{type(exc).__name__}: {exc}")
else:
    check("grid_matches_base", False, "skipped: written grid file could not be loaded")
    check("power_flow_converges", False, "skipped: written grid file could not be loaded")

frames = {}
for name in ["load_p", "load_q", "prod_p", "prod_q", "prod_v"]:
    path = os.path.join(out_dir, "chronics", "0000", f"{name}.csv.bz2")
    try:
        frames[name] = pd.read_csv(path, sep=";")
    except Exception as exc:
        check(f"chronics_{name}_readable", False, f"{type(exc).__name__}: {exc}")
shapes = {k: list(v.shape) for k, v in frames.items()}
check("chronics_all_readable", len(frames) == 5, shapes)
if len(frames) == 5:
    rows = {v.shape[0] for v in frames.values()}
    check("chronics_same_rows", len(rows) == 1, shapes)
    check("chronics_no_gaps", all(int(v.isna().sum().sum()) == 0 for v in frames.values()),
          {k: int(v.isna().sum().sum()) for k, v in frames.items()})
    check("chronics_one_column_per_load", frames["load_p"].shape[1] == base_counts["load"] == frames["load_q"].shape[1],
          f"load_p {frames['load_p'].shape[1]}, load_q {frames['load_q'].shape[1]}, base loads {base_counts['load']}")
    check("chronics_one_column_per_generator",
          all(frames[k].shape[1] == base_counts["sgen"] for k in ["prod_p", "prod_q", "prod_v"]),
          f"prod {[frames[k].shape[1] for k in ['prod_p','prod_q','prod_v']]}, base sgens {base_counts['sgen']}")
    check("chronics_cover_full_year", min(rows) >= 365 * 288, f"{min(rows)} rows (365 days x 288 = {365*288})")
    check("load_p_range_info", True,
          f"load_p MW {frames['load_p'].values.min():.3f} to {frames['load_p'].values.max():.3f}")

dss = sorted(glob.glob(os.path.join(out_dir, "dss", "*.dss")))
empty = [os.path.basename(p) for p in dss if os.path.getsize(p) == 0]
check("dss_files_non_empty", len(dss) >= 7 and not empty, {"files": len(dss), "empty": empty})

csv_path = os.path.join(out_dir, "csv", "load_timeseries5min.csv")
try:
    csv_rows = sum(1 for _ in open(csv_path)) - 1
    chronics_rows = frames["load_p"].shape[0] if "load_p" in frames else None
    check("timeseries_rows_match_chronics", csv_rows == chronics_rows, f"csv {csv_rows}, chronics {chronics_rows}")
except Exception as exc:
    check("timeseries_rows_match_chronics", False, f"{type(exc).__name__}: {exc}")

print(json.dumps({"checks": checks, "base_counts": base_counts, "pandas": pd.__version__,
                  "pandapower": pp.__version__}))
"""


def body(settings, evidence):
    assert_baseline(settings)
    workflow_id = args.workflow_id or load_last_run(settings)["workflow_id"]
    out_dir = f"/shared/{workflow_id}"
    base = f"/data/{settings['GridModelPath']}"
    print(f"Validating {out_dir} against base grid {base} (takes about a minute)...")

    code = f"import sys\nsys.argv = ['validator', {out_dir!r}, {base!r}]\n" + VALIDATOR
    evidence.save_text("validator.py", code)
    completed = container_python(settings, code, timeout=900)
    evidence.save_text("validator-stdout.txt", completed.stdout)
    evidence.save_text("validator-stderr.txt", completed.stderr)
    lines = completed.stdout.strip().splitlines()
    if completed.returncode != 0 or not lines:
        raise Blocked(f"The validator did not run inside the container: {completed.stderr.strip()[-400:]}")
    result = json.loads(lines[-1])
    checks = result["checks"]
    write_csv(evidence.path / "checks.csv", checks)
    evidence.save_json("validation.json", {"workflow_id": workflow_id, **result})

    print(f"Container pandas {result['pandas']}, pandapower {result['pandapower']}")
    for row in checks:
        print(f"  {'OK  ' if row['ok'] else 'FAIL'} {row['check']}: {row['detail']}")

    failed = [row["check"] for row in checks if not row["ok"]]
    if not failed:
        return "PASS", f"All {len(checks)} output checks passed for {workflow_id}."
    grid_only = set(failed) <= {"grid_file_loads", "grid_matches_base", "power_flow_converges"}
    if "grid_file_loads" in failed and grid_only:
        return "DEFECT CONFIRMED", (f"DE-DEF-01: ProcessData reported complete but the written grid file cannot be "
                                    f"loaded with pandas {result['pandas']}. All other output checks passed.")
    return "FAIL", f"{len(failed)} output check(s) failed: {', '.join(failed)}."


if __name__ == "__main__":
    run_test("de-11-validate-outputs", body)
