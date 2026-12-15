# Danish node T3.4

**Code tested:** ai-effect-wp3 main commit b12cf2f, `use-cases/denmark-node`, unchanged. Orchestrator: ai-effect-wp3 `week3/parameters` work (commit to be added once pushed).

Tests ai-effect-wp3 main b12cf2f (`use-cases/denmark-node`, unchanged) through the WP3 orchestrator.

1. In an ai-effect-wp3 checkout at b12cf2f, run `use-cases/denmark-node/generate-export.sh` (export/ is gitignored).
2. Set `$env:DK_USE_CASE = "<checkout>\use-cases\denmark-node"` and `$env:WP3_ORCHESTRATOR = "<ai-effect-wp3>\orchestrator"`, then run `../setup/danish/start_services.ps1`.
3. Run in order: `10_baseline.py`, `11_baseline_prompt.py` (optional, Ollama route), `20_concurrency_x3.py`, `21_concurrency_x5.py`, `30_recovery.py`, `40_uptime.py`, `50_second_day_baseline.py` (another day), `99_report.py`.

`_dk_t34.py`: shared code. `htd/`: one HTD per question: HTD-01 delivery and scale (10, 20, 21), HTD-02 AI-specific route, HTD-03 availability and recovery (30, 40), HTD-04 over time (50). Each as .test-case.md (read), .test-description.json (HTD-O) and .configurations.jsonld (SCM-O). `RESULTS.md`: results per HTD.
