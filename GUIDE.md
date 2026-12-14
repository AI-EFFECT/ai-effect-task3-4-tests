# T3.4 test guide

## 1. Set up the Windows laptop (once)
- Docker Desktop with WSL2. Give Docker 8 CPUs and 20 GB: in `%UserProfile%\.wslconfig` put `[wsl2]`, `memory=20GB`, `processors=8`, then `wsl --shutdown` and restart Docker. Check: `docker info --format "{{.NCPU}} CPUs, {{.MemTotal}}"`.
- Python 3.10 or newer, and git.
- Keep the laptop plugged in and awake during runs: `powercfg /change standby-timeout-ac 0` and `powercfg /change standby-timeout-dc 0` (set back afterwards).

## 2. Code under test
| Node | Repository and version |
|---|---|
| Orchestrator | ai-effect-wp3, week3/parameters copy with node_name and the unique task id fix |
| German | data-provision-service 3c32701 + TEST-ONLY patch in `setup/german/patched/` |
| Danish | ai-effect-wp3 main b12cf2f, `use-cases/denmark-node` (run its `generate-export.sh`) |
| Dutch | paulban/ai-effect-wp3 22fbb6e (`git clone --recursive`, then `git submodule update --init --recursive`) |
| Portuguese | delivery tef-delivery-613d884 |

## 3. Run a node
1. Stop every other node's containers: `docker ps`, then `docker stop <names>`. Only that node and the orchestrator should run.
2. Start: the scripts in `setup/` (see `setup/README.md`).
3. Run the numbered scripts one at a time, in order (see the node README). Restart the node's containers between tests where the README says so.
4. `50_second_day_baseline` must run on a later day than `10_baseline`.
5. Paste or save `99_report` output; update `RESULTS.md` and the HTD.

## 4. Evidence
Each test writes a timestamped folder under `evidence/` (results.csv, resources.tsv, summary.json, workflows.json). Evidence is not committed (see `.gitignore`); zip it and keep it with the project files.

## 5. Troubleshooting
| Problem | What to do |
|---|---|
| `docker` cannot connect (`dockerDesktopLinuxEngine`) | start Docker Desktop, wait a minute |
| Ctrl+C does not stop a script | `Get-Process python \| Stop-Process -Force` from another window |
| A test was interrupted | restart the node's containers before the next test |
| `failed 0.0s` on every run | input data or export missing; check the node README |
| Times much slower than usual | something else is running (an image build, another node); stop it and repeat |
| Laptop slept | Docker stops; start it again and repeat the interrupted test |

## 6. Rules
- Never commit test data (the German data is confidential) or credentials.
- Do not change partner code; TEST-ONLY patches live in this repo and are labelled in the HTD.
- A test that cannot run is marked deferred or blocked in its HTD, with the reason.
