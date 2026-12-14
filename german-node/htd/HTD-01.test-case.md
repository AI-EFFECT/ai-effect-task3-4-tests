# T34-DE-HTD01: German node, HTD-01 Delivery, reliability and scalability

**Question:** How fast and reliably does the German workflow deliver, what does it use, and how does it behave with 3 and 5 at once?
**Test Case ID** T34-DE-HTD01 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-01.test-description.json` (HTD-O 0.2), `HTD-01.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | German node T3.4 HTD-01: Delivery, reliability and scalability |
| **Narrative** | The German node's pipeline turns a year of monthly grid models (San Severo overvoltage case) into chronics, OpenDSS files and a grid model. Users run it through the WP3 orchestrator. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Process 12 monthly grid models into chronics, OpenDSS files, a grid file and a manifest. |
| **OuI** | ss1: German data-processing pipeline |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory) |
| **PoI** | **PoI1** Characterize the delivery time, time per step and resource use (CPU, memory) of the German workflow. **PoI2** Verify that the German workflow completes reliably and each workflow gets only its own, correct outputs. **PoI3** Characterize how the German workflow behaves under 3 and 5 concurrent requests compared with a single run. |
| **SuT** | ss1: German data-processing pipeline, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Grid dataset (monthly grid models + base grid), ss5: Deployment host (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). |
| **Test criteria** | **TCR1a** (PoI1) Delivery time per workflow. **TCR1b** (PoI1) Time per step. **TCR1c** (PoI1) CPU and peak memory per workflow. **TCR2a** (PoI2) Share of workflows that complete. **TCR2b** (PoI2) Share of completed workflows whose outputs pass all integrity checks (each workflow gets only its own outputs). **TCR3a** (PoI3) Time per workflow at 3 and 5 concurrent, compared with a single run. **TCR3b** (PoI3) Accepted, rejected and failed requests at 3 and 5 concurrent. **TCR3c** (PoI3) Peak memory at 3 and 5 concurrent. |
| **Target metrics** | **TM1** Workflow time (median, p95) [s]. **TM2** Step time [s]. **TM3** CPU [%]. **TM4** Peak memory [MiB]. **TM5** Success rate [%]. **TM6** Integrity pass rate [%]. **TM7** Rejection rate at capacity [%]. **TM8** Ratio of median time at 5 concurrent to a single run [1]. |
| **Variability attributes** | **VA1** Concurrency level, controllable: {1, 3, 5} concurrent requests. **VA2** Workflow input, controllable: one fixed input per node (see TS-SC). **VA3** Host resources available to containers, controllable: 8 CPU / 20 GB. **VA5** Orchestrator configuration, controllable: held fixed: 3 workers, 5 s status poll, 30 s first-reply timeout. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) characterization: 2 warm-ups then 10 timed runs (German: 1 + 5); median and p95; resources every 2 s. **QA2** (TM5) 100 % of workflows complete *(assumed)*. **QA3** (TM6) 100 % of completed workflows pass all integrity checks *(stated, T3.4 KPI)*. **QA4** (TM7) characterization: 3 rounds per concurrency level. **QA5** (TM8) <= 2 at 5 concurrent (proposed in the T3.4 plan, not yet agreed) *(assumed)*. |

```mermaid
---
title: "TC-GSC: T34-DE-HTD01"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: German data-processing pipeline (OuI)"]]
  ss4(["ss4: Grid dataset (monthly grid models + base grid)"]) -- "data: grid dataset (monthly grid models + base grid)" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
```

## 2. Qualification Strategy

HTD-01 answers one question: How fast and reliably does the German workflow deliver, what does it use, and how does it behave with 3 and 5 at once? TS01.01 Baseline: single runs qualifies TCR1a, TCR1b, TCR1c, TCR2a, TCR2b. TS01.02 Scale: 3 and 5 at once qualifies TCR3a, TCR3b, TCR3c. The workflow is run through the WP3 orchestrator. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS01.01 Baseline: single runs | TS01.02 Scale: 3 and 5 at once |
|---|---|---|---|
| PoI1 | TCR1a Delivery time per workflow | Q |  |
| PoI1 | TCR1b Time per step | Q |  |
| PoI1 | TCR1c CPU and peak memory per workflow | Q |  |
| PoI2 | TCR2a Share of workflows that complete | Q |  |
| PoI2 | TCR2b Share of completed workflows whose outputs pass all integrity checks (each workflow gets only its own outputs) | Q |  |
| PoI3 | TCR3a Time per workflow at 3 and 5 concurrent, compared with a single run |  | Q |
| PoI3 | TCR3b Accepted, rejected and failed requests at 3 and 5 concurrent |  | Q |
| PoI3 | TCR3c Peak memory at 3 and 5 concurrent |  | Q |

## 3. Test Specifications and Experiment Specifications

### T34-DE-HTD01.TS01.01: Baseline: single runs
- **Covers:** TCR1a, TCR1b, TCR1c, TCR2a, TCR2b
- **Specific test system:** ss1 = data_processing_pipeline1:ProcessData (3c32701, TEST-ONLY concurrent handler + JSON manifest); ss2 = WP3 orchestrator: 3 workers, 5 s poll, per-step parameters, node_name, unique task ids; ss3 = scripted requester: numbered scripts 10-99 (_de_t34.py); ss4 = San Severo overvoltage dataset: 12 monthly grid models + base grid (read-only mount); ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** 1 warm-up + 5 timed runs, one at a time, through the orchestrator
- **Experiment Specification(s), one script each:**
  - `10_baseline.py` → evidence `evidence/<time>-baseline`

### T34-DE-HTD01.TS01.02: Scale: 3 and 5 at once
- **Covers:** TCR3a, TCR3b, TCR3c
- **Specific test system:** ss1 = data_processing_pipeline1:ProcessData (3c32701, TEST-ONLY concurrent handler + JSON manifest); ss2 = WP3 orchestrator: 3 workers, 5 s poll, per-step parameters, node_name, unique task ids; ss3 = scripted requester: numbered scripts 10-99 (_de_t34.py); ss4 = San Severo overvoltage dataset: 12 monthly grid models + base grid (read-only mount); ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** 3 and 5 workflows at once, 3 rounds each; restart the service between levels
- **Experiment Specification(s), one script each:**
  - `20_concurrency_x3.py` → evidence `evidence/<time>-concurrency-x3`
  - `21_concurrency_x5.py` → evidence `evidence/<time>-concurrency-x5`

## 4. Results (post test)

| Test | Result |
|---|---|
| 01.01 baseline | 5/5 completed, median 123.6 s, p95 140.7 s, peak 2950 MiB; integrity 0 % (DE-DEF-01 only) |
| 01.02 3 at once | 9/9 completed, median 372.8 s, peak 8195 MiB |
| 01.02 5 at once | 15/15 completed, median 339.2 s, p95 567.7 s, peak 9229 MiB (orchestrator runs 3 at a time); 5-at-once / single = 2.7, above the proposed 2 |

## 5. Notes, findings and open items
- The delivered sequential handler exceeds the orchestrator's 30 s first-reply limit (DE-DEF-03), so the test runs a TEST-ONLY build with a concurrent handler and a JSON manifest (DE-GAP-02). The patched files are in setup/german/patched/.
- Input data are confidential (Enel); never committed, deleted from the test host after testing.
- DE-DEF-01: grid file written with pandas 3 cannot be reloaded; integrity 0 % on the 3 grid checks, all other checks pass. Fix: pin pandas < 3.
- DE-DEF-02: empty error message when the month count is not 12.
- DE-DEF-03: the delivered handler is sequential: it replies only when the pipeline finishes (about 2 min), so every run through the orchestrator fails at the 30 s limit and the output is orphaned. For T3.4 we switched it to a concurrent handler ourselves (TEST-ONLY, setup/german/patched/); all German results use that build.
- DE-GAP-01: parameters cannot be passed without the orchestrator's per-step parameters (solved by week3/parameters).
- DE-GAP-02: output format=directory is not an allowed DataReference format.
- DE-GAP-03: no SERVICE_API_KEY in compose. DE-GAP-04: main branch does not build.
- Open: Rerun with the delivered service once DE-DEF-03 is fixed (currently a TEST-ONLY build).
