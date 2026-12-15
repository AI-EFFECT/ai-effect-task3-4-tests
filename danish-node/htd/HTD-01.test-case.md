# T34-DK-HTD01: Danish node, HTD-01 Delivery, reliability and scalability

**Question:** How fast and reliably does the Danish workflow deliver, what does it use, and how does it behave with 3 and 5 at once?
**Test Case ID** T34-DK-HTD01 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-01.test-description.json` (HTD-O 0.2), `HTD-01.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Danish node T3.4 HTD-01: Delivery, reliability and scalability |
| **Narrative** | The Danish node designs district-heating lab setups: it builds a run configuration (from JSON or free text via a local LLM), generates feasible heat-network topologies and draws them. Users run it through the WP3 orchestrator. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Build a run configuration, generate heat-network topologies, draw each as SVG. |
| **OuI** | ss1: Danish topology design workflow |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory) |
| **PoI** | **PoI1** Characterize the delivery time, time per step and resource use (CPU, memory) of the Danish workflow. **PoI2** Verify that the Danish workflow completes reliably and each workflow gets only its own, correct outputs. **PoI3** Characterize how the Danish workflow behaves under 3 and 5 concurrent requests compared with a single run. |
| **SuT** | ss1: Danish topology design workflow, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Run configuration (supplies, loads, options), ss5: Deployment host (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). |
| **Test criteria** | **TCR1a** (PoI1) Delivery time per workflow. **TCR1b** (PoI1) Time per step. **TCR1c** (PoI1) CPU and peak memory per workflow. **TCR2a** (PoI2) Share of workflows that complete. **TCR2b** (PoI2) Share of completed workflows whose outputs pass all integrity checks (each workflow gets only its own outputs). **TCR3a** (PoI3) Time per workflow at 3 and 5 concurrent, compared with a single run. **TCR3b** (PoI3) Accepted, rejected and failed requests at 3 and 5 concurrent. **TCR3c** (PoI3) Peak memory at 3 and 5 concurrent. |
| **Target metrics** | **TM1** Workflow time (median, p95) [s]. **TM2** Step time [s]. **TM3** CPU [%]. **TM4** Peak memory [MiB]. **TM5** Success rate [%]. **TM6** Integrity pass rate [%]. **TM7** Rejection rate at capacity [%]. **TM8** Ratio of median time at 5 concurrent to a single run [1]. |
| **Variability attributes** | **VA1** Concurrency level, controllable: {1, 3, 5} concurrent requests. **VA2** Workflow input, controllable: one fixed input per node (see TS-SC). **VA3** Host resources available to containers, controllable: 8 CPU / 20 GB. **VA5** Orchestrator configuration, controllable: held fixed: 3 workers, 5 s status poll, 30 s first-reply timeout. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) characterization: 2 warm-ups then 10 timed runs (German: 1 + 5); median and p95; resources every 2 s. **QA2** (TM5) 100 % of workflows complete *(assumed)*. **QA3** (TM6) 100 % of completed workflows pass all integrity checks *(stated, T3.4 KPI)*. **QA4** (TM7) characterization: 3 rounds per concurrency level. **QA5** (TM8) <= 2 at 5 concurrent (proposed in the T3.4 plan, not yet agreed) *(assumed)*. |

```mermaid
---
title: "TC-GSC: T34-DK-HTD01"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: Danish topology design workflow (OuI)"]]
  ss4(["ss4: Run configuration (supplies, loads, options)"]) -- "data: run configuration (supplies, loads, options)" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
```

## 2. Qualification Strategy

HTD-01 answers one question: How fast and reliably does the Danish workflow deliver, what does it use, and how does it behave with 3 and 5 at once? TS01.01 Baseline: single runs qualifies TCR1a, TCR1b, TCR1c, TCR2a, TCR2b. TS01.02 Scale: 3 and 5 at once qualifies TCR3a, TCR3b, TCR3c. The workflow is run through the WP3 orchestrator. Each Experiment Specification runs one numbered script and leaves one evidence folder.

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

### T34-DK-HTD01.TS01.01: Baseline: single runs
- **Covers:** TCR1a, TCR1b, TCR1c, TCR2a, TCR2b
- **Specific test system:** ss1 = config assistant, topology generator, draw topology + Ollama (ai-effect-wp3 main b12cf2f, unchanged); ss2 = WP3 orchestrator: 3 workers, 5 s poll, unique task ids; ss3 = scripted requester: numbered scripts 10-99 (_dk_t34.py); ss4 = run configuration: CHP 310-D supplying dumploads 716-D and 330-D (inline JSON); ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** 2 warm-ups + 10 timed runs, one at a time, JSON configuration
- **Experiment Specification(s), one script each:**
  - `10_baseline.py` → evidence `evidence/20261214-115053-baseline`

### T34-DK-HTD01.TS01.02: Scale: 3 and 5 at once
- **Covers:** TCR3a, TCR3b, TCR3c
- **Specific test system:** ss1 = config assistant, topology generator, draw topology + Ollama (ai-effect-wp3 main b12cf2f, unchanged); ss2 = WP3 orchestrator: 3 workers, 5 s poll, unique task ids; ss3 = scripted requester: numbered scripts 10-99 (_dk_t34.py); ss4 = run configuration: CHP 310-D supplying dumploads 716-D and 330-D (inline JSON); ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** 3 and 5 workflows at once, 3 rounds each
- **Experiment Specification(s), one script each:**
  - `20_concurrency_x3.py` → evidence `evidence/20261214-115237-concurrency-x3`
  - `21_concurrency_x5.py` → evidence `evidence/20261214-115305-concurrency-x5`

## 4. Results (post test)

| Test | Result |
|---|---|
| 01.01 baseline | 10/10 completed, integrity 100 %, median 5.67 s, p95 10.81 s, peak 452 MiB (4 containers) |
| 01.02 3 at once | 9/9 completed, integrity 100 %, median 5.78 s |
| 01.02 5 at once | 15/15 completed, integrity 100 %, median 10.72 s; 5-at-once / single = 1.9, within the proposed 2 |
| note | about 5 s of each run is the orchestrator's 5 s status poll; the Danish steps take well under a second |

## 5. Notes, findings and open items
- The JSON configuration route skips Ollama; the free-text route (--prompt) is available but was not measured.
- The Experiment Mapping and Test Plan Generator modules shown in the studio on 14 Dec are not in the repository yet and are out of scope.
- DK-T34-01: the workflow itself takes well under a second per step; about 5 s of the 5.7 s delivery time is the orchestrator's 5 s status poll. With 5 at once, 2 workflows wait for a free worker (3 workers), giving about 11 s.
- Open: Test the LLM route with a set of different prompts.
- Open: Test the Experiment Design Workflow modules once they are in the repository.
