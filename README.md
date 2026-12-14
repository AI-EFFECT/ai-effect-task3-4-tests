# ai-effect-task3-4-tests

AI-EFFECT WP3 Task 3.4: performance and reliability tests of the node workflows on the WP3 platform. T3.3 functional tests are in ai-effect-task3-3-tests.

Start here: `SUMMARY.md` (all results on one page), `GUIDE.md` (setup, how to run, troubleshooting). Everything that starts the systems under test is in `setup/`.

One folder per node. Each `<node>/` folder holds that node's test scripts, its own Holistic Test Description (`htd/`) and a results summary (`RESULTS.md`).
Scripts are numbered in run order, like the T3.3 suite: `10_` baseline, `20_` concurrency, `30_` recovery, `40_` uptime, `50_` second-day baseline, `99_` report. Files starting with `_` are the shared code the numbered scripts call.
Every node uses the same HTD questions, criteria, metrics and thresholds, so the nodes are judged the same way.

| Node | Folder | Test route | Status |
|---|---|---|---|
| German | `german-node/` | through the WP3 orchestrator (TEST-ONLY concurrent build) | done, all KPIs measured; stability passes (0.7 %) |
| Danish | `danish-node/` | through the WP3 orchestrator (ai-effect-wp3 main b12cf2f) | done; stability not measured |
| Portuguese | `portugal-node/` | through the WP3 orchestrator, without FetchData | Windows run on the evening of 14 Dec; scripts, HTDs and results added then |
| Dutch | `dutch-node/` | direct to each service's control API | synthesizer done; benchmark and HAI blocked |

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

## Not in git
- Evidence folders (results.csv, resources.tsv, workflows.json): kept on the test hosts.
- The German input data (confidential, Enel) and any credentials.
- The orchestrator changes used (week3/parameters, node_name, unique task id): in `ai-effect-wp3`, uncommitted, pending approval.

## Reused from T3.3
- `german-node/t33_validator/11_validate_outputs.py`: the T3.3 output validator, used unchanged for the German integrity checks.
