# Setup

Everything needed to start the systems under test. The node folders hold only the tests, HTDs and results.

| File | What it does |
|---|---|
| `start_orchestrator.ps1` | Starts the WP3 orchestrator (set `$env:WP3_ORCHESTRATOR` to `<ai-effect-wp3>\orchestrator`); makes `.env` with random values; connects to `ai-effect-services`. |
| `german/setup_data.ps1` | Unpacks the confidential San Severo data zip into `$HOME\T33\data` (never commit it; delete after testing). |
| `german/docker-compose.yml` | Builds and starts the German service `dpp-t34` (port 18097) from a patched checkout (`$env:DE_SERVICE_SRC`). |
| `german/patched/` | The TEST-ONLY handler.py, and a README describing the two changes to service.py (data-provision-service 3c32701 is private, so service.py is not published). |
| `german/export-pipeline/` | The German workflow export (blueprint, dockerinfo) sent to the orchestrator. |
| `german/t34-settings.example.json` | Copy to `german-node/t34-settings.json`; set `dps_copy` to this repo's `setup/german`. |
| `danish/start_services.ps1` | Starts the orchestrator and the Danish services (`$env:DK_USE_CASE`), pulls the Ollama model. |
| `dutch/start_services.ps1` | Starts the Dutch synthesizer and benchmark with the T3.4-only port override (`$env:NL_USE_CASES`). |
| `dutch/ports-*.yml` | The port override files (18411, 18412). |
| `dutch/start_hai.ps1` | Builds the HAI simulator and starts the HAI stack (`$env:NL_HAI_REPO`). Currently fails: NL-HAI-01. |

Order per node: start the orchestrator (German, Danish, Portuguese), start the node, then run the node's numbered tests. Stop every other node's containers first.
