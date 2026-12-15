# T34-NL-HTD03: Dutch node, HTD-03 Availability and recovery

**Question:** Does the Dutch workflow stay available, and does it come back after a restart?
**Test Case ID** T34-NL-HTD03 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-03.test-description.json` (HTD-O 0.2), `HTD-03.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Dutch node T3.4 HTD-03: Availability and recovery |
| **Narrative** | The Dutch node offers three services: grid synthesis, a Grid2Op benchmark and human-AI interaction testing (HAI). Users call each one on its control API. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Synthesize a grid; run a Grid2Op benchmark; run an HAI session (2 slots). |
| **OuI** | ss1: Dutch node services |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory), human-machine (HAI) |
| **PoI** | **PoI1** Verify that the Dutch workflow stays available over a monitoring window. **PoI2** Verify that the Dutch workflow recovers after a restart and the first workflow after it completes. |
| **SuT** | ss1: Dutch node services, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Grid specification and benchmark scenario, ss5: Deployment host, ss6: Human participant (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). **FuT7** Take part in a session and post results (ss6). |
| **Test criteria** | **TCR4a** (PoI1) Availability over a monitoring window. **TCR4b** (PoI2) Time to healthy after a restart. **TCR4c** (PoI2) First workflow after a restart completes, and its time. |
| **Target metrics** | **TM1** Availability [%]. **TM2** Time to healthy [s]. **TM3** Cold-run time [s]. **TM4** First-run success [%]. |
| **Variability attributes** | **VA6** Restart of node services, controllable: one restart event. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) >= 99 % *(stated, T3.4 KPI)*. **QA2** (TM2) healthy within 60 s of the restart *(assumed)*. **QA3** (TM4) first workflow after the restart completes *(assumed)*. |

```mermaid
---
title: "TC-GSC: T34-NL-HTD03"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: Dutch node services (OuI)"]]
  ss3 -- "ICT: direct control API" --> ss1
  ss4(["ss4: Grid specification and benchmark scenario"]) -- "data: grid specification and benchmark scenario" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
  ss6(["ss6: Human participant"]) -- "human-machine: session links, results" --> ss1
```

## 2. Qualification Strategy

HTD-03 answers one question: Does the Dutch workflow stay available, and does it come back after a restart? TS03.01 Uptime qualifies TCR4a. TS03.02 Recovery after restart (synthesizer) qualifies TCR4b, TCR4c. The workflow is called directly on the services' control APIs. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS03.01 Uptime | TS03.02 Recovery after restart (synthesizer) |
|---|---|---|---|
| PoI1 | TCR4a Availability over a monitoring window | Q |  |
| PoI2 | TCR4b Time to healthy after a restart |  | Q |
| PoI2 | TCR4c First workflow after a restart completes, and its time |  | Q |

## 3. Test Specifications and Experiment Specifications

### T34-NL-HTD03.TS03.01: Uptime
- **Covers:** TCR4a
- **Specific test system:** ss1 = synthetic-data, benchmark-runner, HAI stack (paulban/ai-effect-wp3 22fbb6e, unchanged; one job at a time); ss3 = scripted requester: numbered scripts 10-39 (_measure_dutch.py, hai/_hai_t34.py), direct, no orchestrator; ss4 = 30-node grid spec (Dutch test_pipeline.py); l2rpn_case14_sandbox, 200 steps; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB; ss6 = human participant (simulated by posted results; HAI not run)
- **Test design:** health of synthesizer and benchmark every 30 s for 30 min
- **Experiment Specification(s), one script each:**
  - `40_uptime.ps1` → evidence `console output`

### T34-NL-HTD03.TS03.02: Recovery after restart (synthesizer)
- **Covers:** TCR4b, TCR4c
- **Specific test system:** ss1 = synthetic-data, benchmark-runner, HAI stack (paulban/ai-effect-wp3 22fbb6e, unchanged; one job at a time); ss3 = scripted requester: numbered scripts 10-39 (_measure_dutch.py, hai/_hai_t34.py), direct, no orchestrator; ss4 = 30-node grid spec (Dutch test_pipeline.py); l2rpn_case14_sandbox, 200 steps; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB; ss6 = human participant (simulated by posted results; HAI not run)
- **Test design:** restart synthetic-data, time to healthy, then 2 jobs
- **Experiment Specification(s), one script each:**
  - `30_recovery.ps1` → evidence `dutch-synth-20261214-135912-x1-r2.csv`

## 4. Results (post test)

| Test | Result |
|---|---|
| 03.02 recovery | synthesizer healthy 3.5 s after restart; first job 0.92 s, second 0.33 s; 2/2 completed |
| 03.01 uptime | 60 checks over 30 min (14 Dec 14:00-14:30): synthesizer 100 %, benchmark 100 % |
| note | benchmark health is up, but its jobs do not finish (NL-DEF-01) |

## 5. Notes, findings and open items
- Called directly on each service's control API (no orchestrator), with a T3.4-only port override (18411, 18412).
- HAI: paulban/ai-effect-wp3 22fbb6e with InteractiveAI feat/wp3-simulator-config-api, 14 Dec 2026; rerun after the fix.
- NL-T34-02: the measuring script checks job status every 0.25 s, coarser than the sub-second synthesizer job; the day-to-day comparison (0.65 s vs 0.31 s) is limited by this.
- NL-T34-01: synthesizer and benchmark take one job at a time by design (MAX_CONCURRENT_JOBS=1); extra requests are rejected 'at capacity'.
- NL-DEF-01: benchmark jobs never finish: grid2op exits (sys.exit) when pyarrow is missing and the service does not catch it, so jobs stay 'running'. Fix: add pyarrow; catch BaseException in _run_job.
- NL-HAI-01: HAI simulator image does not build (Debian bullseye base, packages removed). Fix: python:3.9-slim-bookworm.
- NL-HAI-02 (code reading, not verified): HAI session timeout is never enforced, so an abandoned session may hold a slot for up to 24 h.
- Open: Rerun benchmark and HAI once fixed.
- Open: Agree a representative grid size and benchmark scenario with the Dutch team.
- Open: Repeat the stability test with finer timing (NL-T34-02).
