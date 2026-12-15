# T34-DK-HTD03: Danish node, HTD-03 Availability and recovery

**Question:** Does the Danish workflow stay available, and does it come back after a restart?
**Test Case ID** T34-DK-HTD03 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-03.test-description.json` (HTD-O 0.2), `HTD-03.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Danish node T3.4 HTD-03: Availability and recovery |
| **Narrative** | The Danish node designs district-heating lab setups: it builds a run configuration (from JSON or free text via a local LLM), generates feasible heat-network topologies and draws them. Users run it through the WP3 orchestrator. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Build a run configuration, generate heat-network topologies, draw each as SVG. |
| **OuI** | ss1: Danish topology design workflow |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory) |
| **PoI** | **PoI1** Verify that the Danish workflow stays available over a monitoring window. **PoI2** Verify that the Danish workflow recovers after a restart and the first workflow after it completes. |
| **SuT** | ss1: Danish topology design workflow, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Run configuration (supplies, loads, options), ss5: Deployment host (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). |
| **Test criteria** | **TCR4a** (PoI1) Availability over a monitoring window. **TCR4b** (PoI2) Time to healthy after a restart. **TCR4c** (PoI2) First workflow after a restart completes, and its time. |
| **Target metrics** | **TM1** Availability [%]. **TM2** Time to healthy [s]. **TM3** Cold-run time [s]. **TM4** First-run success [%]. |
| **Variability attributes** | **VA6** Restart of node services, controllable: one restart event. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) >= 99 % *(stated, T3.4 KPI)*. **QA2** (TM2) healthy within 60 s of the restart *(assumed)*. **QA3** (TM4) first workflow after the restart completes *(assumed)*. |

```mermaid
---
title: "TC-GSC: T34-DK-HTD03"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: Danish topology design workflow (OuI)"]]
  ss4(["ss4: Run configuration (supplies, loads, options)"]) -- "data: run configuration (supplies, loads, options)" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
```

## 2. Qualification Strategy

HTD-03 answers one question: Does the Danish workflow stay available, and does it come back after a restart? TS03.01 Uptime qualifies TCR4a. TS03.02 Recovery after restart qualifies TCR4b, TCR4c. The workflow is run through the WP3 orchestrator. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS03.01 Uptime | TS03.02 Recovery after restart |
|---|---|---|---|
| PoI1 | TCR4a Availability over a monitoring window | Q |  |
| PoI2 | TCR4b Time to healthy after a restart |  | Q |
| PoI2 | TCR4c First workflow after a restart completes, and its time |  | Q |

## 3. Test Specifications and Experiment Specifications

### T34-DK-HTD03.TS03.01: Uptime
- **Covers:** TCR4a
- **Specific test system:** ss1 = config assistant, topology generator, draw topology + Ollama (ai-effect-wp3 main b12cf2f, unchanged); ss2 = WP3 orchestrator: 3 workers, 5 s poll, unique task ids; ss3 = scripted requester: numbered scripts 10-99 (_dk_t34.py); ss4 = run configuration: CHP 310-D supplying dumploads 716-D and 330-D (inline JSON); ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** health of the 3 services and the orchestrator every 30 s for 30 min
- **Experiment Specification(s), one script each:**
  - `40_uptime.py` → evidence `evidence/20261214-115415-uptime`

### T34-DK-HTD03.TS03.02: Recovery after restart
- **Covers:** TCR4b, TCR4c
- **Specific test system:** ss1 = config assistant, topology generator, draw topology + Ollama (ai-effect-wp3 main b12cf2f, unchanged); ss2 = WP3 orchestrator: 3 workers, 5 s poll, unique task ids; ss3 = scripted requester: numbered scripts 10-99 (_dk_t34.py); ss4 = run configuration: CHP 310-D supplying dumploads 716-D and 330-D (inline JSON); ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** restart the 3 services, time to healthy, then a cold and a warm run
- **Experiment Specification(s), one script each:**
  - `30_recovery.py` → evidence `evidence/20261214-115353-recovery`

## 4. Results (post test)

| Test | Result |
|---|---|
| 03.01 uptime | 60 checks over 30 min: services 100 %, orchestrator 100 % |
| 03.02 recovery | healthy 2.6 s after restart; cold run 5.52 s; warm 5.72 s |

## 5. Notes, findings and open items
- The JSON configuration route skips Ollama; the free-text route (--prompt) is available but was not measured.
- The Experiment Mapping and Test Plan Generator modules shown in the studio on 14 Dec are not in the repository yet and are out of scope.
- DK-T34-01: the workflow itself takes well under a second per step; about 5 s of the 5.7 s delivery time is the orchestrator's 5 s status poll. With 5 at once, 2 workflows wait for a free worker (3 workers), giving about 11 s.
- Open: Test the LLM route with a set of different prompts.
- Open: Test the Experiment Design Workflow modules once they are in the repository.
