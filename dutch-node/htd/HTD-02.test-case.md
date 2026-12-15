# T34-NL-HTD02: Dutch node, HTD-02 AI-specific service: human-AI interaction testing (HAI)

**Question:** How fast do HAI sessions start, does the 2-slot capacity hold, and how long do stuck sessions block slots?
**Test Case ID** T34-NL-HTD02 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-02.test-description.json` (HTD-O 0.2), `HTD-02.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Dutch node T3.4 HTD-02: AI-specific service: human-AI interaction testing (HAI) |
| **Narrative** | The Dutch node offers three services: grid synthesis, a Grid2Op benchmark and human-AI interaction testing (HAI). Users call each one on its control API. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Synthesize a grid; run a Grid2Op benchmark; run an HAI session (2 slots). |
| **OuI** | ss1: Dutch node services |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory), human-machine (HAI) |
| **PoI** | **PoI1** Characterize HAI session start time and link opening time. **PoI2** Verify that HAI serves 2 sessions at once and refuses a third clearly. **PoI3** Characterize how long an abandoned session blocks its slot. |
| **SuT** | ss1: Dutch node services, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Grid specification and benchmark scenario, ss5: Deployment host, ss6: Human participant (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). **FuT7** Take part in a session and post results (ss6). |
| **Test criteria** | **TCRA1** (PoI1) Session start and link opening time. **TCRA2** (PoI2) 2 sessions start, a third is refused. **TCRA3** (PoI3) Time until an abandoned session's slot is free. |
| **Target metrics** | **TM1** Session start time [s]. **TM2** Sessions started of 3 requested [count]. **TM3** Slot reclaim time [s]. |
| **Variability attributes** | **VA2** Workflow input, controllable: one fixed input per node (see TS-SC). **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) characterization: 1 warm-up + 5 sessions. **QA2** (TM2) exactly 2 of 3 start; the third is refused with a clear message *(stated, T3.4 KPI)*. **QA3** (TM3) characterization: 60 s session budget, observed for 180 s. |

```mermaid
---
title: "TC-GSC: T34-NL-HTD02"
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

HTD-02 answers one question: How fast do HAI sessions start, does the 2-slot capacity hold, and how long do stuck sessions block slots? TS02.01 Session lifecycle would qualify TCRA1 but is deferred (blocked: NL-HAI-01, simulator image does not build). TS02.02 Slot capacity would qualify TCRA2 but is deferred (blocked: NL-HAI-01). TS02.03 Abandoned-session reclaim would qualify TCRA3 but is deferred (blocked: NL-HAI-01). The workflow is called directly on the services' control APIs. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS02.01 Session lifecycle | TS02.02 Slot capacity | TS02.03 Abandoned-session reclaim |
|---|---|---|---|---|
| PoI1 | TCRA1 Session start and link opening time | Q (deferred) |  |  |
| PoI2 | TCRA2 2 sessions start, a third is refused |  | Q (deferred) |  |
| PoI3 | TCRA3 Time until an abandoned session's slot is free |  |  | Q (deferred) |

## 3. Test Specifications and Experiment Specifications

### T34-NL-HTD02.TS02.01: Session lifecycle
- **Covers:** TCRA1 (deferred: blocked: NL-HAI-01, simulator image does not build)
- **Specific test system:** ss1 = synthetic-data, benchmark-runner, HAI stack (paulban/ai-effect-wp3 22fbb6e, unchanged; one job at a time); ss3 = scripted requester: numbered scripts 10-39 (_measure_dutch.py, hai/_hai_t34.py), direct, no orchestrator; ss4 = 30-node grid spec (Dutch test_pipeline.py); l2rpn_case14_sandbox, 200 steps; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB; ss6 = human participant (simulated by posted results; HAI not run)
- **Test design:** start, open both links, post results, complete
- **Experiment Specification(s), one script each:**
  - `hai/31_hai_baseline.py` → evidence `not run (blocked)`

### T34-NL-HTD02.TS02.02: Slot capacity
- **Covers:** TCRA2 (deferred: blocked: NL-HAI-01)
- **Specific test system:** ss1 = synthetic-data, benchmark-runner, HAI stack (paulban/ai-effect-wp3 22fbb6e, unchanged; one job at a time); ss3 = scripted requester: numbered scripts 10-39 (_measure_dutch.py, hai/_hai_t34.py), direct, no orchestrator; ss4 = 30-node grid spec (Dutch test_pipeline.py); l2rpn_case14_sandbox, 200 steps; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB; ss6 = human participant (simulated by posted results; HAI not run)
- **Test design:** 3 starts at once against 2 slots
- **Experiment Specification(s), one script each:**
  - `hai/32_hai_capacity_x3.py` → evidence `not run (blocked)`

### T34-NL-HTD02.TS02.03: Abandoned-session reclaim
- **Covers:** TCRA3 (deferred: blocked: NL-HAI-01)
- **Specific test system:** ss1 = synthetic-data, benchmark-runner, HAI stack (paulban/ai-effect-wp3 22fbb6e, unchanged; one job at a time); ss3 = scripted requester: numbered scripts 10-39 (_measure_dutch.py, hai/_hai_t34.py), direct, no orchestrator; ss4 = 30-node grid spec (Dutch test_pipeline.py); l2rpn_case14_sandbox, 200 steps; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB; ss6 = human participant (simulated by posted results; HAI not run)
- **Test design:** abandon a session with a 60 s budget
- **Experiment Specification(s), one script each:**
  - `hai/33_hai_reclaim.py` → evidence `not run (blocked)`

## 4. Results (post test)

| Test | Result |
|---|---|
| 02.01-02.03 | blocked: simulator image does not build (NL-HAI-01); rerun after the fix |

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
