# T34-PT-HTD01: Portuguese node, HTD-01 Delivery, reliability and scalability

**Question:** How fast and reliably does the Portuguese workflow deliver, what does it use, and how does it behave with 3 and 5 at once?
**Test Case ID** T34-PT-HTD01 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-01.test-description.json` (HTD-O 0.2), `HTD-01.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Portuguese node T3.4 HTD-01: Delivery, reliability and scalability |
| **Narrative** | The Portuguese node's TEF pipeline trains a model on energy measurements, generates synthetic data, engineers features and benchmarks them. Users run it through the WP3 orchestrator. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Train a model, generate synthetic data, engineer features, benchmark (FetchData excluded). |
| **OuI** | ss1: Portuguese TEF pipeline |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory) |
| **PoI** | **PoI1** Characterize the delivery time, time per step and resource use (CPU, memory) of the Portuguese workflow. **PoI2** Verify that the Portuguese workflow completes reliably and each workflow gets only its own, correct outputs. **PoI3** Characterize how the Portuguese workflow behaves under 3 and 5 concurrent requests compared with a single run. |
| **SuT** | ss1: Portuguese TEF pipeline, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Measurement data source, ss5: Deployment host (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). |
| **Test criteria** | **TCR1a** (PoI1) Delivery time per workflow. **TCR1b** (PoI1) Time per step. **TCR1c** (PoI1) CPU and peak memory per workflow. **TCR2a** (PoI2) Share of workflows that complete. **TCR2b** (PoI2) Share of completed workflows whose outputs pass all integrity checks (each workflow gets only its own outputs). **TCR3a** (PoI3) Time per workflow at 3 and 5 concurrent, compared with a single run. **TCR3b** (PoI3) Accepted, rejected and failed requests at 3 and 5 concurrent. **TCR3c** (PoI3) Peak memory at 3 and 5 concurrent. |
| **Target metrics** | **TM1** Workflow time (median, p95) [s]. **TM2** Step time [s]. **TM3** CPU [%]. **TM4** Peak memory [MiB]. **TM5** Success rate [%]. **TM6** Integrity pass rate [%]. **TM7** Rejection rate at capacity [%]. **TM8** Ratio of median time at 5 concurrent to a single run [1]. |
| **Variability attributes** | **VA1** Concurrency level, controllable: {1, 3, 5} concurrent requests. **VA2** Workflow input, controllable: one fixed input per node (see TS-SC). **VA3** Host resources available to containers, controllable: 8 CPU / 20 GB. **VA5** Orchestrator configuration, controllable: held fixed: 3 workers, 5 s status poll, 30 s first-reply timeout. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) characterization: 2 warm-ups then 10 timed runs (German: 1 + 5); median and p95; resources every 2 s. **QA2** (TM5) 100 % of workflows complete *(assumed)*. **QA3** (TM6) 100 % of completed workflows pass all integrity checks *(stated, T3.4 KPI)*. **QA4** (TM7) characterization: 3 rounds per concurrency level. **QA5** (TM8) <= 2 at 5 concurrent (proposed in the T3.4 plan, not yet agreed) *(assumed)*. |

```mermaid
---
title: "TC-GSC: T34-PT-HTD01"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: Portuguese TEF pipeline (OuI)"]]
  ss4(["ss4: Measurement data source"]) -- "data: measurement data source" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
```

## 2. Qualification Strategy

HTD-01 answers one question: How fast and reliably does the Portuguese workflow deliver, what does it use, and how does it behave with 3 and 5 at once? TS01.01 Baseline: single runs qualifies TCR1a, TCR1b, TCR1c, TCR2a, TCR2b. TS01.02 Scale: 3 and 5 at once qualifies TCR3a, TCR3b, TCR3c. The workflow is run through the WP3 orchestrator. Each Experiment Specification runs one numbered script and leaves one evidence folder.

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

### T34-PT-HTD01.TS01.01: Baseline: single runs
- **Covers:** TCR1a, TCR1b, TCR1c, TCR2a, TCR2b
- **Specific test system:** ss1 = TEF delivery 613d884 from INESC TEC, images unchanged: transforms, model training, synthetic data, knowledge store, benchmark (data provision not used); ss2 = WP3 orchestrator: 3 workers, 5 s poll, sends node_name and unique task ids; ss3 = scripted requester: numbered scripts 00-99 (_pt_t34.py); ss4 = synthetic cumulative load sample: 32 days at 15 min (3072 readings), fed to to_model_training through a PipelineConfig override; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** 2 warm-ups + 10 timed runs, one at a time, without FetchData (synthetic load sample)
- **Experiment Specification(s), one script each:**
  - `10_baseline.py` → evidence `evidence/20261214-211424-baseline`

### T34-PT-HTD01.TS01.02: Scale: 3 and 5 at once
- **Covers:** TCR3a, TCR3b, TCR3c
- **Specific test system:** ss1 = TEF delivery 613d884 from INESC TEC, images unchanged: transforms, model training, synthetic data, knowledge store, benchmark (data provision not used); ss2 = WP3 orchestrator: 3 workers, 5 s poll, sends node_name and unique task ids; ss3 = scripted requester: numbered scripts 00-99 (_pt_t34.py); ss4 = synthetic cumulative load sample: 32 days at 15 min (3072 readings), fed to to_model_training through a PipelineConfig override; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** 3 and 5 workflows at once, 3 rounds each
- **Experiment Specification(s), one script each:**
  - `20_concurrency_x3.py` → evidence `evidence/20261214-211839-concurrency-x3`
  - `21_concurrency_x5.py` → evidence `evidence/20261214-211943-concurrency-x5`

## 4. Results (post test)

| Test | Result |
|---|---|
| 01.01 baseline | 10/10 completed, integrity 100 %, median 5.85 s, p95 6.13 s; steps: training 5.08 s, pipeline_config 0.43 s, every other step 0.1 s or less |
| 01.01 resources | peak CPU 74.5 % (model training); peak memory 495 MiB (knowledge store), 283 MiB (model training) |
| 01.02 3 at once | 9/9 completed, integrity 100 %, median 5.94 s, p95 6.36 s; training CPU peak 181 % |
| 01.02 5 at once | 15/15 completed, integrity 100 %, median 6.81 s, p95 11.31 s; 5-at-once / single = 1.16, within the proposed 2; peak memory 501 MiB (knowledge store), 310 MiB (training) |
| FetchData | not tested: no credentials |

## 5. Notes, findings and open items
- FetchData is left out: it needs INESC TEC credentials. A clearly labelled synthetic sample stands in for its output, so all other steps run on realistic input.
- The services read their own section of the PipelineConfig bundle by node_name, so the orchestrator must send node_name (PT-INT-01).
- PT-INT-01: without node_name the services cannot find their own settings; to_model_training fails with 'No data input provided'. With node_name all runs pass.
- PT-T34-01: model training takes about 5 s of the 5.85 s workflow; it lines up with the orchestrator's 5 s status poll, so the real training time may be shorter.
- Open: FetchData with credentials or a test account.
