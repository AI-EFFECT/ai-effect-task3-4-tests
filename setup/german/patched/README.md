# German TEST-ONLY build

All German T3.4 results use this build. It is data-provision-service at commit 3c32701 with two files changed. The pipeline itself (`opendss_env`, `process_data`) is not changed.

## handler.py

Replaced with an import of the shared AI-EFFECT concurrent handler (`common.concurrent` from ai-effect-wp3 `use-cases/common`). This file is included here.

## services/data_processing_pipeline/service.py

data-provision-service is a private repository, so this file is not published here. Two changes were made to `execute_ProcessData`:

1. **Reply at once (DE-DEF-03).** The inputs are checked, the task is registered with `task_manager`, and the pipeline runs with `run_in_background`. The service replies "running" straight away, and the orchestrator polls `/control/status/{task_id}`. The delivered version replies only when the pipeline finishes (about 2 min), so every run hits the orchestrator's 30 s limit.
2. **JSON manifest output (DE-GAP-02).** The output is a `json` DataReference listing the produced files, in place of `format=directory`, which the orchestrator does not accept.

Input paths and `process_data` arguments are the same as in 3c32701.

To rebuild: check out data-provision-service at 3c32701 (access needed), copy in `handler.py`, apply the two changes above to `service.py`, then set `$env:DE_SERVICE_SRC` to that checkout and run `setup/german/docker-compose.yml`.
