# T34-NL-HTD01: Dutch node, HTD-01 Delivery, reliability and scalability

**Question:** How fast and reliably does the Dutch workflow deliver, what does it use, and how does it behave with 3 and 5 at once?
**Test Case ID** T34-NL-HTD01 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-01.test-description.json` (HTD-O 0.2), `HTD-01.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Dutch node T3.4 HTD-01: Delivery, reliability and scalability |
| **Narrative** | The Dutch node offers three services: grid synthesis, a Grid2Op benchmark and human-AI interaction testing (HAI). Users call each one on its control API. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Synthesize a grid; run a Grid2Op benchmark; run an HAI session (2 slots). |
| **OuI** | ss1: Dutch node services |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory), human-machine (HAI) |
| **PoI** | **PoI1** Characterize the delivery time, time per step and resource use (CPU, memory) of the Dutch workflow. **PoI2** Verify that the Dutch workflow completes reliably and each workflow gets only its own, correct outputs. **PoI3** Characterize how the Dutch workflow behaves under 3 and 5 concurrent requests compared with a single run. |
| **SuT** | ss1: Dutch node services, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Grid specification and benchmark scenario, ss5: Deployment host, ss6: Human participant (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). **FuT7** Take part in a session and post results (ss6). |
| **Test criteria** | **TCR1a** (PoI1) Delivery time per workflow. **TCR1b** (PoI1) Time per step. **TCR1c** (PoI1) CPU and peak memory per workflow. **TCR2a** (PoI2) Share of workflows that complete. **TCR2b** (PoI2) Share of completed workflows whose outputs pass all integrity checks (each workflow gets only its own outputs). **TCR3a** (PoI3) Time per workflow at 3 and 5 concurrent, compared with a single run. **TCR3b** (PoI3) Accepted, rejected and failed requests at 3 and 5 concurrent. **TCR3c** (PoI3) Peak memory at 3 and 5 concurrent. |
| **Target metrics** | **TM1** Workflow time (median, p95) [s]. **TM2** Step time [s]. **TM3** CPU [%]. **TM4** Peak memory [MiB]. **TM5** Success rate [%]. **TM6** Integrity pass rate [%]. **TM7** Rejection rate at capacity [%]. **TM8** Ratio of median time at 5 concurrent to a single run [1]. |
| **Variability attributes** | **VA1** Concurrency level, controllable: {1, 3, 5} concurrent requests. **VA2** Workflow input, controllable: one fixed input per node (see TS-SC). **VA3** Host resources available to containers, controllable: 8 CPU / 20 GB. **VA5** Orchestrator configuration, controllable: held fixed: 3 workers, 5 s status poll, 30 s first-reply timeout. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) characterization: 2 warm-ups then 10 timed runs (German: 1 + 5); median and p95; resources every 2 s. **QA2** (TM5) 100 % of workflows complete *(assumed)*. **QA3** (TM6) 100 % of completed workflows pass all integrity checks *(stated, T3.4 KPI)*. **QA4** (TM7) characterization: 3 rounds per concurrency level. **QA5** (TM8) <= 2 at 5 concurrent (proposed in the T3.4 plan, not yet agreed) *(assumed)*. |

```mermaid
---
title: "TC-GSC: T34-NL-HTD01"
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

HTD-01 answers one question: How fast and reliably does the Dutch workflow deliver, what does it use, and how does it behave with 3 and 5 at once? TS01.01 Baseline: single jobs (synthesizer, benchmark) qualifies TCR1a, TCR1b, TCR1c, TCR2a. TS01.02 Scale: 3 and 5 at once qualifies TCR3a, TCR3b, TCR3c. The workflow is called directly on the services' control APIs. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS01.01 Baseline: single jobs (synthesizer, benchmark) | TS01.02 Scale: 3 and 5 at once |
|---|---|---|---|
| PoI1 | TCR1a Delivery time per workflow | Q |  |
| PoI1 | TCR1b Time per step | Q |  |
| PoI1 | TCR1c CPU and peak memory per workflow | Q |  |
| PoI2 | TCR2a Share of workflows that complete | Q |  |
| PoI2 | TCR2b Share of completed workflows whose outputs pass all integrity checks (each workflow gets only its own outputs) |  |  |
| PoI3 | TCR3a Time per workflow at 3 and 5 concurrent, compared with a single run |  | Q |
| PoI3 | TCR3b Accepted, rejected and failed requests at 3 and 5 concurrent |  | Q |
| PoI3 | TCR3c Peak memory at 3 and 5 concurrent |  | Q |

## 3. Test Specifications and Experiment Specifications

### T34-NL-HTD01.TS01.01: Baseline: single jobs (synthesizer, benchmark)
- **Covers:** TCR1a, TCR1b, TCR1c, TCR2a
- **Specific test system:** ss1 = synthetic-data, benchmark-runner, HAI stack (paulban/ai-effect-wp3 22fbb6e, unchanged; one job at a time); ss3 = scripted requester: numbered scripts 10-39 (_measure_dutch.py, hai/_hai_t34.py), direct, no orchestrator; ss4 = 30-node grid spec (Dutch test_pipeline.py); l2rpn_case14_sandbox, 200 steps; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB; ss6 = human participant (simulated by posted results; HAI not run)
- **Test design:** synthesizer 2 warm-ups + 10; benchmark 1 warm-up + 5 with a 10 min limit
- **Experiment Specification(s), one script each:**
  - `10_synth_baseline.py` → evidence `dutch-synth-20261214-013801-x1-r10.csv`
  - `20_benchmark_baseline.py` → evidence `no file: jobs never finish (NL-DEF-01)`

### T34-NL-HTD01.TS01.02: Scale: 3 and 5 at once
- **Covers:** TCR3a, TCR3b, TCR3c
- **Specific test system:** ss1 = synthetic-data, benchmark-runner, HAI stack (paulban/ai-effect-wp3 22fbb6e, unchanged; one job at a time); ss3 = scripted requester: numbered scripts 10-39 (_measure_dutch.py, hai/_hai_t34.py), direct, no orchestrator; ss4 = 30-node grid spec (Dutch test_pipeline.py); l2rpn_case14_sandbox, 200 steps; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB; ss6 = human participant (simulated by posted results; HAI not run)
- **Test design:** 3 and 5 jobs at once, 3 rounds; counts 'at capacity' rejections
- **Experiment Specification(s), one script each:**
  - `11_synth_x3.py` → evidence `dutch-synth-20261214-013810-x3-r3.csv`
  - `12_synth_x5.py` → evidence `dutch-synth-20261214-013812-x5-r3.csv`
  - `21_benchmark_x3.py` → evidence `-`
  - `22_benchmark_x5.py` → evidence `-`

## 4. Results (post test)

| Test | Result |
|---|---|
| 01.01 synthesizer | 10/10 completed, median 0.65 s, p95 0.72 s, about 165 MiB |
| 01.01 benchmark | blocked: jobs never finish (NL-DEF-01) |
| 01.02 synthesizer 3 at once | 3/9 completed, 6 rejected at capacity (NL-T34-01) |
| 01.02 synthesizer 5 at once | 3/15 completed, 12 rejected at capacity |
| 01.02 benchmark | not run (blocked) |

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
