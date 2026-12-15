# ai-effect-task3-4-tests

AI-EFFECT WP3 Task 3.4: performance and reliability tests of the node workflows on the WP3 platform. T3.3 functional tests are in ai-effect-task3-3-tests.

## Where to begin

Each node folder has the same layout:

1. `README.md`: what is tested, the route, and the run order.
2. Numbered scripts (`10_` to `99_`): run them in order, one at a time.
3. `RESULTS.md`: the results per HTD, with findings.
4. `htd/`: the Holistic Test Descriptions (`.test-case.md` to read, plus the HTD-O and SCM-O files).

Shared files at the top: `setup/README.md` (step-by-step setup for the orchestrator and each node), `GUIDE.md` (laptop setup, evidence rules, troubleshooting) and `SUMMARY.md` (all results on one page).

Clone the repository, choose one node and follow its section in `setup/README.md`, then its `README.md`. The nodes are independent: run one at a time and do not mix settings or scripts between nodes.

```
Set-Location C:\T34
git clone https://github.com/AI-EFFECT/ai-effect-task3-4-tests.git
```

The German, Danish and Portuguese tests run through the WP3 orchestrator on `ai-effect-wp3` branch `feat/orchestrator-updates` (commit `0e12608`). `setup/README.md` section 1 shows how to get and start it.

## Nodes

One folder per node. Each `<node>/` folder holds that node's test scripts, its own Holistic Test Description (`htd/`) and a results summary (`RESULTS.md`).
Scripts are numbered in run order, like the T3.3 suite: `10_` baseline, `20_` concurrency, `30_` recovery, `40_` uptime, `50_` second-day baseline, `99_` report. Files starting with `_` are the shared code the numbered scripts call.
Every node uses the same HTD questions, criteria, metrics and thresholds, so the nodes are judged the same way.

| Node | Folder | Test route | Status |
|---|---|---|---|
| German | `german-node/` | through the WP3 orchestrator (TEST-ONLY concurrent build) | done, all KPIs measured; stability passes (0.7 %) |
| Danish | `danish-node/` | through the WP3 orchestrator (ai-effect-wp3 main b12cf2f) | done; stability passes (5.6 %) |
| Portuguese | `portugal-node/` | through the WP3 orchestrator, without FetchData (synthetic sample) | done; stability passes (4.8 %) |
| Dutch | `dutch-node/` | direct to each service's control API | synthesizer done (stability not met, NL-T34-02); benchmark and HAI blocked |

## Code tested

| Part | Code and commit | Changes for T3.4 |
|---|---|---|
| German | data-provision-service 3c32701 | TEST-ONLY concurrent handler (`setup/german/patched/`, DE-DEF-03) |
| Danish | ai-effect-wp3 main b12cf2f, `use-cases/denmark-node` | none |
| Dutch | paulban/ai-effect-wp3 22fbb6e (synthesizer, benchmark, HAI) | none |
| Portuguese | TEF delivery 613d884 from INESC TEC (images; source branch add_interoperability) | none; FetchData not used |

## Shared T3.4 KPIs
Delivery time and time per step; success rate; output integrity (100 %); CPU and memory; scalability (1, 3, 5 at once); availability (>= 99 %); recovery after restart; stability over days (within 20 %).

## HTDs (per node, one per question, as in the T3.4 plan)
| HTD | Question | Scripts |
|---|---|---|
| HTD-01 | How fast and reliably does it deliver, what does it use, and how does it behave with 3 and 5 at once? | 10 baseline (TS 01.01), 20/21 concurrency (TS 01.02) |
| HTD-02 | The AI-specific route: Danish LLM prompt, Portuguese training, Dutch HAI (not applicable to the German pipeline) | 11 (DK), pipeline step times (PT), hai/31-35 (NL) |
| HTD-03 | Does it stay available and recover after a restart? | 40 uptime (TS 03.01), 30 recovery (TS 03.02) |
| HTD-04 | Is it stable from day to day? | 50 second-day baseline (TS 04.01) |

Each HTD is three files: `HTD-0X.test-case.md` (read this), `HTD-0X.test-description.json` (HTD-O schema 0.2; checked with `htdo.description to-rdf` and `htdo.validate`, rules H01-H19: 0 violations, 0 warnings for every HTD) and `HTD-0X.configurations.jsonld` (SCM-O TC-GSC, TS-SC, E-SC; parses as JSON-LD). Each Experiment Specification names its script and evidence folder.

Written retrospectively following the ERIGrid Holistic Test Description procedure, in the HTD-O format, and validated with the HTD-O validator (0 violations, 0 warnings).

## Reused from T3.3
- `german-node/t33_validator/11_validate_outputs.py`: the T3.3 output validator, used unchanged for the German integrity checks.
