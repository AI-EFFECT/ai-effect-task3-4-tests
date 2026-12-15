# T34-NL-HTD04: Dutch node, HTD-04 Stability over time

**Question:** Does the Dutch workflow give the same performance from day to day?
**Test Case ID** T34-NL-HTD04 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-04.test-description.json` (HTD-O 0.2), `HTD-04.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Dutch node T3.4 HTD-04: Stability over time |
| **Narrative** | The Dutch node offers three services: grid synthesis, a Grid2Op benchmark and human-AI interaction testing (HAI). Users call each one on its control API. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Synthesize a grid; run a Grid2Op benchmark; run an HAI session (2 slots). |
| **OuI** | ss1: Dutch node services |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory), human-machine (HAI) |
| **PoI** | **PoI1** Verify that the Dutch workflow's baseline performance is stable between days. |
| **SuT** | ss1: Dutch node services, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Grid specification and benchmark scenario, ss5: Deployment host, ss6: Human participant (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). **FuT7** Take part in a session and post results (ss6). |
| **Test criteria** | **TCR5** (PoI1) Spread of the baseline median time between days. |
| **Target metrics** | **TM1** Baseline median spread between days [%]. |
| **Variability attributes** | **VA7** Day of run, uncontrollable: two different days. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) baseline medians on two different days within 20 % *(stated, T3.4 KPI)*. |

```mermaid
---
title: "TC-GSC: T34-NL-HTD04"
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

HTD-04 answers one question: Does the Dutch workflow give the same performance from day to day? TS04.01 Second-day baseline (synthesizer) qualifies TCR5. The workflow is called directly on the services' control APIs. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS04.01 Second-day baseline (synthesizer) |
|---|---|---|
| PoI1 | TCR5 Spread of the baseline median time between days | Q |

## 3. Test Specifications and Experiment Specifications

### T34-NL-HTD04.TS04.01: Second-day baseline (synthesizer)
- **Covers:** TCR5
- **Specific test system:** ss1 = synthetic-data, benchmark-runner, HAI stack (paulban/ai-effect-wp3 22fbb6e, unchanged; one job at a time); ss3 = scripted requester: numbered scripts 10-39 (_measure_dutch.py, hai/_hai_t34.py), direct, no orchestrator; ss4 = 30-node grid spec (Dutch test_pipeline.py); l2rpn_case14_sandbox, 200 steps; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB; ss6 = human participant (simulated by posted results; HAI not run)
- **Test design:** the 01.01 synthesizer baseline repeated on another day, same script and settings; compare medians
- **Experiment Specification(s), one script each:**
  - `10_synth_baseline.py` → evidence `dutch-synth-20261215-001303-x1-r10.csv`

## 4. Results (post test)

| Test | Result |
|---|---|
| 04.01 | not met: median 0.65 s (14 Dec 01:38) vs 0.31 s (15 Dec 00:13), faster on day 2; 10/10 completed both days, 0 rejected |
| note | the script checks job status every 0.25 s: day 1 jobs needed 2 checks (0.61-0.72 s), day 2 jobs 1 check (0.28-0.33 s). The job did get faster, but by an unknown amount under 0.5 s; a 20 % test of a sub-second job needs finer timing (NL-T34-02) |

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
