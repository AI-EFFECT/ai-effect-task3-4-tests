# German node T3.4

**Code tested:** data-provision-service commit 3c32701, with the TEST-ONLY concurrent handler (`../setup/german/patched/`, DE-DEF-03). Orchestrator: ai-effect-wp3 `week3/parameters` work (commit to be added once pushed).

Setup is in `../setup/` (orchestrator, `german/setup_data.ps1`, `german/docker-compose.yml`, the TEST-ONLY patch). Copy `../setup/german/t34-settings.example.json` to `t34-settings.json` here.

Then run in order: `10_baseline.py`, `20_concurrency_x3.py`, `21_concurrency_x5.py`, `30_recovery.py`, `40_uptime.py`, `50_second_day_baseline.py` (another day), `99_report.py`. Restart dpp-t34 between tests.

- `_de_t34.py`: shared code (was `de_t34.py`). Uses `t33_validator/11_validate_outputs.py` (copied from T3.3).
- `htd/`: one HTD per question: HTD-01 delivery and scale (10, 20, 21), HTD-03 availability and recovery (30, 40), HTD-04 over time (50). Each as .test-case.md (read), .test-description.json (HTD-O) and .configurations.jsonld (SCM-O). `RESULTS.md`: results per HTD.
