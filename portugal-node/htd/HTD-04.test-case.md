# T34-PT-HTD04: Portuguese node, HTD-04 Stability over time

**Question:** Does the Portuguese workflow give the same performance from day to day?
**Test Case ID** T34-PT-HTD04 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-04.test-description.json` (HTD-O 0.2), `HTD-04.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Portuguese node T3.4 HTD-04: Stability over time |
| **Narrative** | The Portuguese node's TEF pipeline trains a model on energy measurements, generates synthetic data, engineers features and benchmarks them. Users run it through the WP3 orchestrator. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Train a model, generate synthetic data, engineer features, benchmark (FetchData excluded). |
| **OuI** | ss1: Portuguese TEF pipeline |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory) |
| **PoI** | **PoI1** Verify that the Portuguese workflow's baseline performance is stable between days. |
| **SuT** | ss1: Portuguese TEF pipeline, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Measurement data source, ss5: Deployment host (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). |
| **Test criteria** | **TCR5** (PoI1) Spread of the baseline median time between days. |
| **Target metrics** | **TM1** Baseline median spread between days [%]. |
| **Variability attributes** | **VA7** Day of run, uncontrollable: two different days. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) baseline medians on two different days within 20 % *(stated, T3.4 KPI)*. |

```mermaid
---
title: "TC-GSC: T34-PT-HTD04"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: Portuguese TEF pipeline (OuI)"]]
  ss4(["ss4: Measurement data source"]) -- "data: measurement data source" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
```

## 2. Qualification Strategy

HTD-04 answers one question: Does the Portuguese workflow give the same performance from day to day? TS04.01 Second-day baseline qualifies TCR5. The workflow is run through the WP3 orchestrator. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS04.01 Second-day baseline |
|---|---|---|
| PoI1 | TCR5 Spread of the baseline median time between days | Q |

## 3. Test Specifications and Experiment Specifications

### T34-PT-HTD04.TS04.01: Second-day baseline
- **Covers:** TCR5
- **Specific test system:** ss1 = TEF delivery 613d884 from INESC TEC, images unchanged: transforms, model training, synthetic data, knowledge store, benchmark (data provision not used); ss2 = WP3 orchestrator: 3 workers, 5 s poll, sends node_name and unique task ids; ss3 = scripted requester: numbered scripts 00-99 (_pt_t34.py); ss4 = synthetic cumulative load sample: 32 days at 15 min (3072 readings), fed to to_model_training through a PipelineConfig override; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** the 01.01 baseline repeated on another day, same script and settings; compare medians
- **Experiment Specification(s), one script each:**
  - `50_second_day_baseline.py` → evidence `evidence/20261215-112359-baseline`
  - `99_report.py` → evidence `evidence/T34-REPORT.md`

## 4. Results (post test)

| Test | Result |
|---|---|
| 04.01 | PASS: median 5.85 s (14 Dec 21:14) vs 6.13 s (15 Dec 11:24), 4.8 % apart (target within 20 %); day 2: 10/10 completed, integrity 100 %, p95 6.57 s, training 5.09 s |

## 5. Notes, findings and open items
- FetchData is left out: it needs INESC TEC credentials. A clearly labelled synthetic sample stands in for its output, so all other steps run on realistic input.
- The services read their own section of the PipelineConfig bundle by node_name, so the orchestrator must send node_name (PT-INT-01).
- PT-INT-01: without node_name the services cannot find their own settings; to_model_training fails with 'No data input provided'. With node_name all runs pass.
- PT-T34-01: model training takes about 5 s of the 5.85 s workflow; it lines up with the orchestrator's 5 s status poll, so the real training time may be shorter.
- Open: FetchData with credentials or a test account.
