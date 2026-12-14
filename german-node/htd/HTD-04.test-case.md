# T34-DE-HTD04: German node, HTD-04 Stability over time

**Question:** Does the German workflow give the same performance from day to day?
**Test Case ID** T34-DE-HTD04 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-04.test-description.json` (HTD-O 0.2), `HTD-04.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | German node T3.4 HTD-04: Stability over time |
| **Narrative** | The German node's pipeline turns a year of monthly grid models (San Severo overvoltage case) into chronics, OpenDSS files and a grid model. Users run it through the WP3 orchestrator. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Process 12 monthly grid models into chronics, OpenDSS files, a grid file and a manifest. |
| **OuI** | ss1: German data-processing pipeline |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory) |
| **PoI** | **PoI1** Verify that the German workflow's baseline performance is stable between days. |
| **SuT** | ss1: German data-processing pipeline, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Grid dataset (monthly grid models + base grid), ss5: Deployment host (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). |
| **Test criteria** | **TCR5** (PoI1) Spread of the baseline median time between days. |
| **Target metrics** | **TM1** Baseline median spread between days [%]. |
| **Variability attributes** | **VA7** Day of run, uncontrollable: two different days. **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) baseline medians on two different days within 20 % *(stated, T3.4 KPI)*. |

```mermaid
---
title: "TC-GSC: T34-DE-HTD04"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: German data-processing pipeline (OuI)"]]
  ss4(["ss4: Grid dataset (monthly grid models + base grid)"]) -- "data: grid dataset (monthly grid models + base grid)" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
```

## 2. Qualification Strategy

HTD-04 answers one question: Does the German workflow give the same performance from day to day? TS04.01 Second-day baseline qualifies TCR5. The workflow is run through the WP3 orchestrator. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS04.01 Second-day baseline |
|---|---|---|
| PoI1 | TCR5 Spread of the baseline median time between days | Q |

## 3. Test Specifications and Experiment Specifications

### T34-DE-HTD04.TS04.01: Second-day baseline
- **Covers:** TCR5
- **Specific test system:** ss1 = data_processing_pipeline1:ProcessData (3c32701, TEST-ONLY concurrent handler + JSON manifest); ss2 = WP3 orchestrator: 3 workers, 5 s poll, per-step parameters, node_name, unique task ids; ss3 = scripted requester: numbered scripts 10-99 (_de_t34.py); ss4 = San Severo overvoltage dataset: 12 monthly grid models + base grid (read-only mount); ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** the 01.01 baseline repeated on another day; compare medians
- **Experiment Specification(s), one script each:**
  - `50_second_day_baseline.py` → evidence `evidence/<time>-baseline`
  - `99_report.py` → evidence `evidence/T34-REPORT.md`

## 4. Results (post test)

| Test | Result |
|---|---|
| 04.01 | PASS: 123.6 s (13 Dec) vs 122.7 s (14 Dec), 0.7 % apart |
| excluded run | 14 Dec 12:32, median 187.3 s: runs 1-4 slowed by a parallel image build; kept in evidence, not used |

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
