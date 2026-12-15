# T34-DK-HTD02: Danish node, HTD-02 AI-specific route: LLM prompt

**Question:** How much time does the LLM prompt route add, and how often does it guess settings?
**Test Case ID** T34-DK-HTD02 · **Author** Viren Chavan · **Project** AI-EFFECT WP3, Task 3.4 · **Version** 2.0 (post test, retrospective) · **Date** 2026-12-14
ERIGrid HTD, one HTD per question as in the T3.4 plan. Machine-readable: `HTD-02.test-description.json` (HTD-O 0.2), `HTD-02.configurations.jsonld` (SCM-O).

## 1. Test Case

| Field | Value |
|---|---|
| **Name** | Danish node T3.4 HTD-02: AI-specific route: LLM prompt |
| **Narrative** | The Danish node designs district-heating lab setups: it builds a run configuration (from JSON or free text via a local LLM), generates feasible heat-network topologies and draws them. Users run it through the WP3 orchestrator. |
| **FuI** | **FuI1** WP3 control API: execute, status, output (ai-effect-wp3 onboarding guide). **FuI2** Build a run configuration, generate heat-network topologies, draw each as SVG. |
| **OuI** | ss1: Danish topology design workflow |
| **DuI** | ICT (HTTP control APIs), data, compute (CPU, memory) |
| **PoI** | **PoI1** Characterize the time the Ollama prompt route adds compared with a JSON configuration. **PoI2** Characterize how often the config assistant guesses settings that were not in the prompt. |
| **SuT** | ss1: Danish topology design workflow, ss2: Platform orchestrator, ss3: Workflow requester, ss4: Run configuration (supplies, loads, options), ss5: Deployment host (figure below) |
| **FuT** | FuI1, FuI2 (ss1). **FuT3** Orchestrate workflows (ss2). **FuT4** Submit work and poll for results (ss3). **FuT5** Supply input data (ss4). **FuT6** Provide compute and memory (ss5). |
| **Test criteria** | **TCRA1** (PoI1) Time added by the prompt route. **TCRA2** (PoI2) Share of prompts converted to the intended run configuration. |
| **Target metrics** | **TM1** Added time (prompt minus JSON median) [s]. **TM2** Correct extraction rate [%]. |
| **Variability attributes** | **VA2** Workflow input, controllable: one fixed input per node (see TS-SC). **VA8** Background load on the host, uncontrollable: minimised by stopping other nodes' containers. |
| **Quality attributes** | **QA1** (TM1) characterization: 1 warm-up + 5 prompt runs against the 01.01 JSON baseline. **QA2** (TM2) characterization: a set of prompts with known intended settings. |

```mermaid
---
title: "TC-GSC: T34-DK-HTD02"
---
flowchart LR
  ss3(["ss3: Workflow requester"]) -- "ICT: submit workflow / poll status (HTTP)" --> ss2["ss2: Platform orchestrator"]
  ss2 -- "ICT: control API execute / status / output" --> ss1[["ss1: Danish topology design workflow (OuI)"]]
  ss4(["ss4: Run configuration (supplies, loads, options)"]) -- "data: run configuration (supplies, loads, options)" --> ss1
  ss5["ss5: Deployment host"] -- "compute: CPU, memory" --> ss1
  ss5 -- "compute: CPU, memory" --> ss2
```

## 2. Qualification Strategy

HTD-02 answers one question: How much time does the LLM prompt route add, and how often does it guess settings? TS02.01 Prompt route baseline qualifies TCRA1, TCRA2. The workflow is run through the WP3 orchestrator. Each Experiment Specification runs one numbered script and leaves one evidence folder.

| PoI | Criterion | TS02.01 Prompt route baseline |
|---|---|---|
| PoI1 | TCRA1 Time added by the prompt route | Q |
| PoI2 | TCRA2 Share of prompts converted to the intended run configuration | Q |

## 3. Test Specifications and Experiment Specifications

### T34-DK-HTD02.TS02.01: Prompt route baseline
- **Covers:** TCRA1, TCRA2
- **Specific test system:** ss1 = config assistant, topology generator, draw topology + Ollama (ai-effect-wp3 main b12cf2f, unchanged); ss2 = WP3 orchestrator: 3 workers, 5 s poll, unique task ids; ss3 = scripted requester: numbered scripts 10-99 (_dk_t34.py); ss4 = run configuration: CHP 310-D supplying dumploads 716-D and 330-D (inline JSON); ss5 = Windows laptop, Docker Desktop on WSL2, 8 CPU / 20 GB
- **Test design:** 1 warm-up + 5 runs with one free-text prompt through Ollama (qwen2.5:1.5b), same output checks as the JSON runs
- **Experiment Specification(s), one script each:**
  - `11_baseline_prompt.py` → evidence `evidence/20261214-135404-baseline-prompt`

## 4. Results (post test)

| Test | Result |
|---|---|
| 02.01 prompt route | 5/5 completed, integrity 100 % (the LLM picked CHP 310-D and loads 716-D, 330-D every time), median 10.74 s, p95 11.09 s, peak 1402 MiB (Ollama model loaded) |
| compared with JSON | median 10.74 s vs 5.67 s: about one extra orchestrator poll cycle (5 s); the LLM step itself takes under that, the 5 s poll hides the exact figure |
| limits | one prompt, 5 repetitions; how often the LLM guesses settings needs a set of different prompts |

## 5. Notes, findings and open items
- The JSON configuration route skips Ollama; the free-text route (--prompt) is available but was not measured.
- The Experiment Mapping and Test Plan Generator modules shown in the studio on 14 Dec are not in the repository yet and are out of scope.
- DK-T34-01: the workflow itself takes well under a second per step; about 5 s of the 5.7 s delivery time is the orchestrator's 5 s status poll. With 5 at once, 2 workflows wait for a free worker (3 workers), giving about 11 s.
- Open: Test the LLM route with a set of different prompts.
- Open: Test the Experiment Design Workflow modules once they are in the repository.
