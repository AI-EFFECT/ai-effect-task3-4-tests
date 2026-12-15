# Setup

Step-by-step setup for each node on a Windows laptop. Run every command in PowerShell. The node folders hold only the tests, HTDs and results; everything needed to start the systems under test is here.

Replace anything in `<angle brackets>` with your own value before running a line.

## 0. Once per laptop

1. Install Docker Desktop (WSL2), Python 3.10 or newer, and git.
2. Give Docker 8 CPUs and 20 GB. Create `%UserProfile%\.wslconfig` with:
   ```
   [wsl2]
   memory=20GB
   processors=8
   ```
   Then run `wsl --shutdown`, restart Docker Desktop, and check:
   ```powershell
   docker info --format "{{.NCPU}} CPUs, {{.MemTotal}}"
   ```
3. Keep the laptop awake during runs (set back to your usual values afterwards):
   ```powershell
   powercfg /change standby-timeout-ac 0
   powercfg /change standby-timeout-dc 0
   ```
4. Get this repo:
   ```powershell
   git clone https://github.com/AI-EFFECT/ai-effect-task3-4-tests.git C:\T34\ai-effect-task3-4-tests
   $t34 = "C:\T34\ai-effect-task3-4-tests"
   ```
5. Before each node, stop every other node's containers, so only that node and the orchestrator run:
   ```powershell
   docker ps --format "{{.Names}}"
   docker stop <names>
   ```

## 1. Orchestrator (German, Danish, Portuguese)

The tests use the ai-effect-wp3 orchestrator from the `week3/parameters` work (per-step parameters, node_name, unique task ids). The branch and commit will be named here once it is pushed.

1. Get the orchestrator code:
   ```powershell
   git clone https://github.com/AI-EFFECT/ai-effect-wp3.git C:\T34\ai-effect-wp3
   cd C:\T34\ai-effect-wp3
   git checkout <orchestrator branch or commit>
   ```
2. Tell the setup scripts where it is (set this in every new PowerShell window):
   ```powershell
   $env:WP3_ORCHESTRATOR = "C:\T34\ai-effect-wp3\orchestrator"
   ```
3. Start it. For the German node, start `dpp-t34` first (section 2, step 3); the Danish script calls this itself.
   ```powershell
   & "$t34\setup\start_orchestrator.ps1"
   ```
   The first time, it creates `.env` in the orchestrator folder with a random Redis password and API key (never commit it). Then it builds and starts the containers, joins the `ai-effect-services` network, and waits for the health check.
4. Check it is up. It must print `orchestrator healthy`, and these must be running: `orchestrator-api-1`, `orchestrator-worker-1`, `-2`, `-3` and `orchestrator-redis-1`:
   ```powershell
   docker ps --format "table {{.Names}}\t{{.Status}}"
   Invoke-WebRequest -UseBasicParsing http://127.0.0.1:18000/health | Select-Object StatusCode
   ```
   `StatusCode 200` means it is ready.
5. Stop it when finished:
   ```powershell
   docker compose -f "$env:WP3_ORCHESTRATOR\docker-compose.yml" down
   ```

If the health check never answers, see the logs: `docker logs orchestrator-api-1 --tail 50`.

## 2. German node

Needs access to the private data-provision-service repository and to the confidential San Severo data (Enel). Never commit or share the data.

1. Unpack the data into `$HOME\T33\data`:
   ```powershell
   & "$t34\setup\german\setup_data.ps1" -Zip "<path to the San Severo data zip>"
   ```
   It must print `monthly models: 12 (need 12)` and the grid file name.
2. Get the service at 3c32701 and apply the TEST-ONLY build (see `german/patched/README.md`):
   ```powershell
   git clone https://github.com/AI-EFFECT/data-provision-service.git C:\T34\data-provision-service
   cd C:\T34\data-provision-service
   git checkout -b t34-concurrent 3c32701
   Copy-Item "$t34\setup\german\patched\handler.py" services\data_processing_pipeline\ -Force
   ```
   Then make the two changes to `services\data_processing_pipeline\service.py` described in `german/patched/README.md`.
3. Build and start the service (`dpp-t34`, port 18097):
   ```powershell
   $env:DE_SERVICE_SRC = "C:\T34\data-provision-service"
   $env:DE_DATA = "$HOME\T33\data"
   docker compose -f "$t34\setup\german\docker-compose.yml" up -d --build
   ```
4. Start the orchestrator and connect the service to it:
   ```powershell
   & "$t34\setup\start_orchestrator.ps1"
   ```
   It must print `orchestrator healthy`.
5. Create the settings file and set `dps_copy` to `C:/T34/ai-effect-task3-4-tests/setup/german`:
   ```powershell
   Copy-Item "$t34\setup\german\t34-settings.example.json" "$t34\german-node\t34-settings.json"
   notepad "$t34\german-node\t34-settings.json"
   ```
6. Run the tests in order, one at a time (`german-node/README.md`). Restart `dpp-t34` between tests (`docker restart dpp-t34`):
   ```powershell
   cd "$t34\german-node"
   python 10_baseline.py
   python 20_concurrency_x3.py
   python 21_concurrency_x5.py
   python 30_recovery.py
   python 40_uptime.py
   python 50_second_day_baseline.py   # on a later day than 10_baseline
   python 99_report.py
   ```
7. Afterwards, stop the containers and delete the data:
   ```powershell
   docker stop dpp-t34
   Remove-Item "$HOME\T33\data" -Recurse -Force
   ```

## 3. Danish node

1. Get ai-effect-wp3 at b12cf2f and generate the export (needs bash: Git Bash or WSL):
   ```powershell
   git clone https://github.com/AI-EFFECT/ai-effect-wp3.git C:\T34\dk-wp3
   cd C:\T34\dk-wp3
   git checkout b12cf2f
   bash use-cases/denmark-node/generate-export.sh
   ```
2. Start the orchestrator and the Danish services (pulls the Ollama model the first time):
   ```powershell
   $env:DK_USE_CASE = "C:\T34\dk-wp3\use-cases\denmark-node"
   & "$t34\setup\danish\start_services.ps1"
   ```
   Ports 18101, 18102 and 18103 must report healthy.
3. Run the tests in order:
   ```powershell
   cd "$t34\danish-node"
   python 10_baseline.py
   python 11_baseline_prompt.py      # optional: the Ollama route
   python 20_concurrency_x3.py
   python 21_concurrency_x5.py
   python 30_recovery.py
   python 40_uptime.py
   python 50_second_day_baseline.py  # on a later day than 10_baseline
   python 99_report.py
   ```

## 4. Dutch node

Called directly on each service's control API (no orchestrator).

1. Get the Dutch node fork (paulban/ai-effect-wp3) at 22fbb6e with its submodules:
   ```powershell
   git clone --recursive https://github.com/paulban/ai-effect-wp3.git C:\T34\nl-wp3
   cd C:\T34\nl-wp3
   git checkout 22fbb6e
   git submodule update --init --recursive
   ```
2. Start the synthesizer and benchmark with the T3.4 port override (18411, 18412):
   ```powershell
   $env:NL_USE_CASES = "C:\T34\nl-wp3\use-cases"
   & "$t34\setup\dutch\start_services.ps1"
   ```
3. Run the tests in order:
   ```powershell
   cd "$t34\dutch-node"
   python 10_synth_baseline.py
   python 11_synth_x3.py
   python 12_synth_x5.py
   .\30_recovery.ps1
   .\40_uptime.ps1
   python 20_benchmark_baseline.py   # blocked: NL-DEF-01
   ```
4. HAI (blocked: NL-HAI-01, the simulator image does not build):
   ```powershell
   $env:NL_HAI_REPO = "C:\T34\nl-wp3"
   & "$t34\setup\dutch\start_hai.ps1"
   cd "$t34\dutch-node\hai"
   python 31_hai_baseline.py
   ```

## 5. Portuguese node

Uses the TEF delivery 613d884 from INESC TEC (six images, about 2.3 GB). FetchData is not tested: it needs INESC credentials.

1. Unpack the delivery, check its checksums and load the images (once):
   ```powershell
   & "$t34\setup\portuguese\load_images.ps1" -Zip "<path to tef-delivery-613d884.zip>" -Dest C:\T34
   ```
   Every file must say `ok`.
2. Start the six services (`pt-*`, ports 18311-18316 on 127.0.0.1) and the orchestrator:
   ```powershell
   $env:WP3_ORCHESTRATOR = "<orchestrator folder>"
   & "$t34\setup\portuguese\start_services.ps1"
   ```
   Ports 18312-18316 must report healthy. 18311 (data provision) reports its sources as disabled without credentials; that is expected.
3. Create the settings file and set `delivery_dir` to `C:/T34/tef-delivery-613d884`:
   ```powershell
   Copy-Item "$t34\setup\portuguese\t34-settings.example.json" "$t34\portugal-node\t34-settings.json"
   notepad "$t34\portugal-node\t34-settings.json"
   ```
4. Run the tests in order:
   ```powershell
   cd "$t34\portugal-node"
   python 00_preflight.py            # must end with RESULT: PASS
   python 10_baseline.py
   python 20_concurrency_x3.py
   python 21_concurrency_x5.py
   python 30_recovery.py
   python 40_uptime.py
   python 50_second_day_baseline.py  # on a later day than 10_baseline
   python 99_report.py
   ```
5. Afterwards: `docker stop pt-data-provision pt-knowledge-store pt-model-training pt-synthetic-data pt-transforms pt-benchmark`.

## Files

| File | What it does |
|---|---|
| `start_orchestrator.ps1` | Starts the WP3 orchestrator from `$env:WP3_ORCHESTRATOR`, creates `.env`, connects `dpp-t34` to `ai-effect-services`. |
| `german/setup_data.ps1` | Unpacks the confidential data zip into `$HOME\T33\data`. |
| `german/docker-compose.yml` | Builds and starts `dpp-t34` from `$env:DE_SERVICE_SRC`, data mounted read-only. |
| `german/patched/` | The TEST-ONLY `handler.py` and a README describing the two changes to `service.py` (not published: data-provision-service is private). |
| `german/export-pipeline/` | The German workflow export (blueprint, dockerinfo) sent to the orchestrator. |
| `german/t34-settings.example.json` | Template for `german-node/t34-settings.json`. |
| `danish/start_services.ps1` | Starts the orchestrator and the Danish services from `$env:DK_USE_CASE`, pulls the Ollama model. |
| `dutch/start_services.ps1`, `dutch/ports-*.yml` | Start the Dutch synthesizer and benchmark from `$env:NL_USE_CASES` with the port override. |
| `portuguese/load_images.ps1` | Unpacks the TEF delivery, checks it against VERSIONS.txt and loads the six images. |
| `portuguese/start_services.ps1` | Starts the six `pt-*` services (credentials only from the session) and the orchestrator. |
| `portuguese/t34-settings.example.json` | Template for `portugal-node/t34-settings.json`. |
| `dutch/start_hai.ps1` | Builds the simulator and starts the HAI stack from `$env:NL_HAI_REPO`. |
