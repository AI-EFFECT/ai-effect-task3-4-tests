# T34-DE-HTD03: German node, HTD-03 Availability and recovery

**Question:** Does the German workflow stay available, and does it come back after a restart?
**Test Case ID** T34-DE-HTD03 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-03.test-description.json` (HTD-O 0.2), `HTD-03.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | German node T3.4 HTD-03: Availability and recovery |
| **Narrative** | The German node's pipeline turns a year of monthly grid models (San Severo overvoltage case) into chronics, OpenDSS files and a grid model. Users run it through the WP3 orchestrator. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Process 12 monthly grid models into chronics, OpenDSS files, a grid file and a manifest. |
| **OuI** | ss1: German data-processing pipeline |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory) |
| **PoI** | **PoI1** Verify that the German workflow stays available over a monitoring window. **PoI2** Verify that the German workflow recovers after a restart and the first workflow after it completes. |
| **SuT** | ss1: German data-processing pipeline, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Grid dataset (monthly grid models + base grid), ss5: Deployment host (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). |
| **Test criteria** | **TCR4a** (PoI1) Availability over a monitoring window. **TCR4b** (PoI2) Time to healthy after a restart. **TCR4c** (PoI2) First workflow after a restart completes, and its time. |
| **Target metrics** | **TM1** Availability [%]. **TM2** Time to healthy [s]. **TM3** Cold-run time [s]. **TM4** First-run success [%]. |
| **Variability attributes** | **VA6** Restart of node services, controllable: one restart event. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) >= 99 % *(stated, T3.4 KPI)*. **QA2** (TM2) healthy within 60 s of the restart *(assumed)*. **QA3** (TM4) first workflow after the restart completes *(assumed)*. |

```mermaid
---
title: "TC-GSC: T34-DE-HTD03"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: German data-processing pipeline (OuI)"]]
  ss4(["ss4: Grid dataset (monthly grid models + base grid)"]) -- "data: grid dataset (monthly grid models + base grid)" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
```

## 2. Qualification Strategy

HTD-03 answers one question: Does the German workflow stay available, and does it come back after a restart? TS03.01 Uptime qualifies TCR4a. TS03.02 Recovery after restart qualifies TCR4b, TCR4c. The workflow is run through the WP3 orchestrator. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS03.01 Uptime | TS03.02 Recovery after restart |
|---|---|---|---|
| PoI1 | TCR4a Availability over a monitoring window | Q |  |
| PoI2 | TCR4b Time to healthy after a restart |  | Q |
| PoI2 | TCR4c First workflow after a restart completes, and its time |  | Q |

## 3. Test Specifications and Experiment Specifications

### T34-DE-HTD03.TS03.01: Uptime
- **Covers:** TCR4a
- **Specific test system:** ss1 = data_processing_pipeline1:ProcessData (3c32701, TEST-ONLY concurrent handler + JSON manifest); ss2 = WP3 orchestrator: 3 workers, 5 s poll, per-step parameters, node_name, unique task ids; ss3 = scripted requester: numbered scripts 10-99 (_de_t34.py); ss4 = San Severo overvoltage dataset: 12 monthly grid models + base grid (read-only mount); ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** health of service and orchestrator every 30 s for 30 min
- **Experiment Specification(s), one script each:**
  - `40_uptime.py` → evidence `evidence/<time>-uptime`

### T34-DE-HTD03.TS03.02: Recovery after restart
- **Covers:** TCR4b, TCR4c
- **Specific test system:** ss1 = data_processing_pipeline1:ProcessData (3c32701, TEST-ONLY concurrent handler + JSON manifest); ss2 = WP3 orchestrator: 3 workers, 5 s poll, per-step parameters, node_name, unique task ids; ss3 = scripted requester: numbered scripts 10-99 (_de_t34.py); ss4 = San Severo overvoltage dataset: 12 monthly grid models + base grid (read-only mount); ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** restart the service, time to healthy, then a cold and a warm run
- **Experiment Specification(s), one script each:**
  - `30_recovery.py` → evidence `evidence/<time>-recovery`

## 4. Results (post test)

| Test | Result |
|---|---|
| 03.01 uptime | 60 checks over 30 min: service 100 %, orchestrator 100 % |
| 03.02 recovery | healthy 2.7 s after restart; cold run 123.2 s; 2/2 completed |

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
