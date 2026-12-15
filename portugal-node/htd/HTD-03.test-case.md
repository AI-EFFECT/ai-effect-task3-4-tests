# T34-PT-HTD03: Portuguese node, HTD-03 Availability and recovery

**Question:** Does the Portuguese workflow stay available, and does it come back after a restart?
**Test Case ID** T34-PT-HTD03 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-03.test-description.json` (HTD-O 0.2), `HTD-03.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Portuguese node T3.4 HTD-03: Availability and recovery |
| **Narrative** | The Portuguese node's TEF pipeline trains a model on energy measurements, generates synthetic data, engineers features and benchmarks them. Users run it through the WP3 orchestrator. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Train a model, generate synthetic data, engineer features, benchmark (FetchData excluded). |
| **OuI** | ss1: Portuguese TEF pipeline |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory) |
| **PoI** | **PoI1** Verify that the Portuguese workflow stays available over a monitoring window. **PoI2** Verify that the Portuguese workflow recovers after a restart and the first workflow after it completes. |
| **SuT** | ss1: Portuguese TEF pipeline, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Measurement data source, ss5: Deployment host (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). |
| **Test criteria** | **TCR4a** (PoI1) Availability over a monitoring window. **TCR4b** (PoI2) Time to healthy after a restart. **TCR4c** (PoI2) First workflow after a restart completes, and its time. |
| **Target metrics** | **TM1** Availability [%]. **TM2** Time to healthy [s]. **TM3** Cold-run time [s]. **TM4** First-run success [%]. |
| **Variability attributes** | **VA6** Restart of node services, controllable: one restart event. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) >= 99 % *(stated, T3.4 KPI)*. **QA2** (TM2) healthy within 60 s of the restart *(assumed)*. **QA3** (TM4) first workflow after the restart completes *(assumed)*. |

```mermaid
---
title: "TC-GSC: T34-PT-HTD03"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: Portuguese TEF pipeline (OuI)"]]
  ss4(["ss4: Measurement data source"]) -- "data: measurement data source" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
```

## 2. Qualification Strategy

HTD-03 answers one question: Does the Portuguese workflow stay available, and does it come back after a restart? TS03.01 Uptime qualifies TCR4a. TS03.02 Recovery after restart qualifies TCR4b, TCR4c. The workflow is run through the WP3 orchestrator. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS03.01 Uptime | TS03.02 Recovery after restart |
|---|---|---|---|
| PoI1 | TCR4a Availability over a monitoring window | Q |  |
| PoI2 | TCR4b Time to healthy after a restart |  | Q |
| PoI2 | TCR4c First workflow after a restart completes, and its time |  | Q |

## 3. Test Specifications and Experiment Specifications

### T34-PT-HTD03.TS03.01: Uptime
- **Covers:** TCR4a
- **Specific test system:** ss1 = TEF delivery 613d884 from INESC TEC, images unchanged: transforms, model training, synthetic data, knowledge store, benchmark (data provision not used); ss2 = WP3 orchestrator: 3 workers, 5 s poll, sends node_name and unique task ids; ss3 = scripted requester: numbered scripts 00-99 (_pt_t34.py); ss4 = synthetic cumulative load sample: 32 days at 15 min (3072 readings), fed to to_model_training through a PipelineConfig override; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** health of the 5 services used and the orchestrator every 30 s for 30 min
- **Experiment Specification(s), one script each:**
  - `40_uptime.py` → evidence `evidence/20261214-212204-uptime`

### T34-PT-HTD03.TS03.02: Recovery after restart
- **Covers:** TCR4b, TCR4c
- **Specific test system:** ss1 = TEF delivery 613d884 from INESC TEC, images unchanged: transforms, model training, synthetic data, knowledge store, benchmark (data provision not used); ss2 = WP3 orchestrator: 3 workers, 5 s poll, sends node_name and unique task ids; ss3 = scripted requester: numbered scripts 00-99 (_pt_t34.py); ss4 = synthetic cumulative load sample: 32 days at 15 min (3072 readings), fed to to_model_training through a PipelineConfig override; ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** restart the 5 services, time to healthy, then a cold and a warm run
- **Experiment Specification(s), one script each:**
  - `30_recovery.py` → evidence `evidence/20261214-212103-recovery`

## 4. Results (post test)

| Test | Result |
|---|---|
| 03.01 uptime | 45 checks over 30 min (14 Dec 21:22-21:52, each round about 40 s): every service 100 %, orchestrator 100 % |
| 03.02 recovery | all healthy 19.4 s after restart (model training 10.6 s, knowledge store 19.4 s); cold run 5.71 s; warm 5.96 s; 2/2 completed |

## 5. Notes, findings and open items
- FetchData is left out: it needs INESC TEC credentials. A clearly labelled synthetic sample stands in for its output, so all other steps run on realistic input.
- The services read their own section of the PipelineConfig bundle by node_name, so the orchestrator must send node_name (PT-INT-01).
- PT-INT-01: without node_name the services cannot find their own settings; to_model_training fails with 'No data input provided'. With node_name all runs pass.
- PT-T34-01: model training takes about 5 s of the 5.85 s workflow; it lines up with the orchestrator's 5 s status poll, so the real training time may be shorter.
- Open: FetchData with credentials or a test account.
