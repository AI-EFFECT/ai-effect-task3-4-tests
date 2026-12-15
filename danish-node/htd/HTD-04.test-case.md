# T34-DK-HTD04: Danish node, HTD-04 Stability over time

**Question:** Does the Danish workflow give the same performance from day to day?
**Test Case ID** T34-DK-HTD04 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-04.test-description.json` (HTD-O 0.2), `HTD-04.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Danish node T3.4 HTD-04: Stability over time |
| **Narrative** | The Danish node designs district-heating lab setups: it builds a run configuration (from JSON or free text via a local LLM), generates feasible heat-network topologies and draws them. Users run it through the WP3 orchestrator. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Build a run configuration, generate heat-network topologies, draw each as SVG. |
| **OuI** | ss1: Danish topology design workflow |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory) |
| **PoI** | **PoI1** Verify that the Danish workflow's baseline performance is stable between days. |
| **SuT** | ss1: Danish topology design workflow, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Run configuration (supplies, loads, options), ss5: Deployment host (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). |
| **Test criteria** | **TCR5** (PoI1) Spread of the baseline median time between days. |
| **Target metrics** | **TM1** Baseline median spread between days [%]. |
| **Variability attributes** | **VA7** Day of run, uncontrollable: two different days. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) baseline medians on two different days within 20 % *(stated, T3.4 KPI)*. |

```mermaid
---
title: "TC-GSC: T34-DK-HTD04"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: Danish topology design workflow (OuI)"]]
  ss4(["ss4: Run configuration (supplies, loads, options)"]) -- "data: run configuration (supplies, loads, options)" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
```

## 2. Qualification Strategy

HTD-04 answers one question: Does the Danish workflow give the same performance from day to day? TS04.01 Second-day baseline qualifies TCR5. The workflow is run through the WP3 orchestrator. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS04.01 Second-day baseline |
|---|---|---|
| PoI1 | TCR5 Spread of the baseline median time between days | Q |

## 3. Test Specifications and Experiment Specifications

### T34-DK-HTD04.TS04.01: Second-day baseline
- **Covers:** TCR5
- **Specific test system:** ss1 = config assistant, topology generator, draw topology + Ollama (ai-effect-wp3 main b12cf2f, unchanged); ss2 = WP3 orchestrator: 3 workers, 5 s poll, unique task ids; ss3 = scripted requester: numbered scripts 10-99 (_dk_t34.py); ss4 = run configuration: CHP 310-D supplying dumploads 716-D and 330-D (inline JSON); ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** the 01.01 baseline repeated on another day, same script and settings; compare medians
- **Experiment Specification(s), one script each:**
  - `50_second_day_baseline.py` → evidence `evidence/20261215-000627-baseline`
  - `99_report.py` → evidence `evidence/T34-REPORT.md`

## 4. Results (post test)

| Test | Result |
|---|---|
| 04.01 | PASS: median 5.67 s (14 Dec 11:50) vs 5.37 s (15 Dec 00:06), 5.6 % apart (target within 20 %); day 2: 10/10 completed, integrity 100 %, p95 5.78 s |
| note | day 2 peak memory 239 MiB vs 452 MiB: Ollama was restarted and its model not loaded (the JSON route does not use it) |

## 5. Notes, findings and open items
- The JSON configuration route skips Ollama; the free-text route (--prompt) is available but was not measured.
- The Experiment Mapping and Test Plan Generator modules shown in the studio on 14 Dec are not in the repository yet and are out of scope.
- DK-T34-01: the workflow itself takes well under a second per step; about 5 s of the 5.7 s delivery time is the orchestrator's 5 s status poll. With 5 at once, 2 workflows wait for a free worker (3 workers), giving about 11 s.
- Open: Test the LLM route with a set of different prompts.
- Open: Test the Experiment Design Workflow modules once they are in the repository.
