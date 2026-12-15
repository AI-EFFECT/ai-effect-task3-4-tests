# Portuguese node T3.4

**Code tested:** TEF delivery 613d884 from INESC TEC (images unchanged; source branch add_interoperability). Orchestrator: ai-effect-wp3 `week3/parameters` work (commit to be added once pushed).

Tests the TEF full use case (delivery 613d884, images unchanged) through the WP3 orchestrator. FetchData is left out (no INESC credentials): a clearly synthetic load sample (32 days of 15-minute smart-meter readings) is fed to `to_model_training` through a PipelineConfig override. The orchestrator must send `node_name` (the services use it to pick their own config section); `00_preflight.py` checks this.

1. Load the delivery images once: `../setup/portuguese/load_images.ps1` (see `../setup/README.md`).
2. Start the services and the orchestrator: `../setup/portuguese/start_services.ps1`.
3. Copy `../setup/portuguese/t34-settings.example.json` to `t34-settings.json` here and set `delivery_dir`.
4. Run in order: `00_preflight.py`, `10_baseline.py`, `20_concurrency_x3.py`, `21_concurrency_x5.py`, `30_recovery.py`, `40_uptime.py`, `50_second_day_baseline.py` (another day), `99_report.py`.

Every workflow's outputs are fetched and checked straight after it completes (output integrity). `_pt_t34.py`: shared code. `htd/`: one HTD per question: HTD-01 delivery and scale (10, 20, 21), HTD-02 AI-specific route (training and generation step times, from 10), HTD-03 availability and recovery (30, 40), HTD-04 over time (50). `RESULTS.md`: results per HTD.
