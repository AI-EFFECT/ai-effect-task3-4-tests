# T34-PT-HTD02: Portuguese node, HTD-02 AI-specific step: model training

**Question:** How long does model training take, and how does it grow with more data?
**Test Case ID** T34-PT-HTD02 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-02.test-description.json` (HTD-O 0.2), `HTD-02.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Portuguese node T3.4 HTD-02: AI-specific step: model training |
| **Narrative** | The Portuguese node's TEF pipeline trains a model on energy measurements, generates synthetic data, engineers features and benchmarks them. Users run it through the WP3 orchestrator. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Train a model, generate synthetic data, engineer features, benchmark (FetchData excluded). |
| **OuI** | ss1: Portuguese TEF pipeline |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory) |
| **PoI** | **PoI1** Characterize the model training time on the test sample. **PoI2** Characterize how training time grows with larger input data. |
| **SuT** | ss1: Portuguese TEF pipeline, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Measurement data source, ss5: Deployment host (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). |
| **Test criteria** | **TCRA1** (PoI1) Training step time on the 32-day sample. **TCRA2** (PoI2) Training step time against input size. |
| **Target metrics** | **TM1** Training step time [s]. |
| **Variability attributes** | **VA2** Workflow input, controllable: one fixed input per node (see TS-SC). **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) characterization: taken from the 01.01 and 01.02 step times; larger data: 3 sizes, 3 runs each. |

```mermaid
---
title: "TC-GSC: T34-PT-HTD02"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: Portuguese TEF pipeline (OuI)"]]
  ss4(["ss4: Measurement data source"]) -- "data: measurement data source" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
```

## 2. Qualification Strategy

HTD-02 answers one question: How long does model training take, and how does it grow with more data? TS02.01 Training time on the test sample qualifies TCRA1. TS02.02 Training time with larger data would qualify TCRA2 but is deferred (needs real or larger data (FetchData credentials)). The workflow is run through the WP3 orchestrator. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS02.01 Training time on the test sample | TS02.02 Training time with larger data |
|---|---|---|---|
| PoI1 | TCRA1 Training step time on the 32-day sample | Q |  |
| PoI2 | TCRA2 Training step time against input size |  | Q (deferred) |

## 3. Test Specifications and Experiment Specifications

### T34-PT-HTD02.TS02.01: Training time on the test sample
- **Covers:** TCRA1
- **Specific test system:** ss1 = TEF delivery 613d884 from INESC TEC, images unchanged: transforms, model training, synthetic data, knowledge store, benchmark (data provision not used); ss2 = WP3 orchestrator: 3 workers, 5 s poll, sends node_name and unique task ids; ss3 = scripted requester: numbered scripts 00-99 (_pt_t34.py); ss4 = synthetic cumulative load sample: 32 days at 15 min (3072 readings), fed to to_model_training through a PipelineConfig override; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** model_training step time from the 01.01 baseline and 01.02 concurrency runs
- **Experiment Specification(s), one script each:**
  - `10_baseline.py` → evidence `evidence/20261214-211424-baseline`

### T34-PT-HTD02.TS02.02: Training time with larger data
- **Covers:** TCRA2 (deferred: needs real or larger data (FetchData credentials))
- **Specific test system:** ss1 = TEF delivery 613d884 from INESC TEC, images unchanged: transforms, model training, synthetic data, knowledge store, benchmark (data provision not used); ss2 = WP3 orchestrator: 3 workers, 5 s poll, sends node_name and unique task ids; ss3 = scripted requester: numbered scripts 00-99 (_pt_t34.py); ss4 = synthetic cumulative load sample: 32 days at 15 min (3072 readings), fed to to_model_training through a PipelineConfig override; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** repeat with larger inputs
- **Experiment Specification(s), one script each:**
  - `not written yet` → evidence `-`

## 4. Results (post test)

| Test | Result |
|---|---|
| 02.01 | training step median 5.08 s alone, 5.11 s at 3 at once, 5.6 s at 5 at once; CPU peak 74.5 % alone, 181 % at 3 at once |
| note | the step time lines up with the orchestrator's 5 s status poll (PT-T34-01), so the real training time may be shorter |
| 02.02 | not run (deferred) |

## 5. Notes, findings and open items
- FetchData is left out: it needs INESC TEC credentials. A clearly labelled synthetic sample stands in for its output, so all other steps run on realistic input.
- The services read their own section of the PipelineConfig bundle by node_name, so the orchestrator must send node_name (PT-INT-01).
- PT-INT-01: without node_name the services cannot find their own settings; to_model_training fails with 'No data input provided'. With node_name all runs pass.
- PT-T34-01: model training takes about 5 s of the 5.85 s workflow; it lines up with the orchestrator's 5 s status poll, so the real training time may be shorter.
- Open: FetchData with credentials or a test account.
