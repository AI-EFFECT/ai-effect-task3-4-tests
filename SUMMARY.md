# T3.4 summary: all nodes

Windows laptop, Docker Desktop on WSL2 (8 CPU / 20 GB). Details per node in `<node>/RESULTS.md` and `<node>/htd/`.

## Code tested

| Part | Code and commit | Changes for T3.4 |
|---|---|---|
| WP3 orchestrator | ai-effect-wp3, `week3/parameters` work: per-step parameters, node_name, run-unique task ids (branch and commit to be added once pushed) | used for German, Danish and Portuguese |
| German | data-provision-service 3c32701 | TEST-ONLY concurrent handler (`setup/german/patched/`, DE-DEF-03) |
| Danish | ai-effect-wp3 main b12cf2f, `use-cases/denmark-node` | none |
| Dutch | paulban/ai-effect-wp3 22fbb6e (synthesizer, benchmark, HAI) | none |
| Portuguese | TEF delivery 613d884 from INESC TEC (images; source branch add_interoperability) | none; FetchData not used |

## Results

| KPI (target) | German | Danish | Portuguese | Dutch synthesizer |
|---|---|---|---|---|
| Delivery time, single run (median) | 123.6 s | 5.67 s (about 5 s is orchestrator polling) | 5.85 s (training about 5 s) | 0.65 s |
| Success rate (100 %) | 5/5 | 10/10 | 10/10 | 10/10 |
| Output integrity (100 %) | 0 % (DE-DEF-01 only) | 100 % | 100 % | not checked |
| 3 at once | 9/9, 372.8 s | 9/9, 5.78 s | 9/9, 5.94 s | 3/9 (6 rejected at capacity, by design) |
| 5 at once (proposed: ≤ 2× single) | 15/15, 339.2 s (2.7×) | 15/15, 10.72 s (1.9×) | 15/15, 6.81 s (1.16×) | 3/15 (12 rejected, by design) |
| Peak memory (single run) | 2.95 GB | 452 MiB (1.4 GB with LLM) | 495 MiB largest service (knowledge store) | 165 MiB |
| Availability (≥ 99 %) | 100 % | 100 % | 100 % | 100 % |
| Recovery after restart | healthy 2.7 s | healthy 2.6 s | healthy 19.4 s | healthy 3.5 s |
| Stability over days (within 20 %) | 0.7 %, pass | 5.6 %, pass | 4.8 %, pass | not met: 0.65 s vs 0.31 s (0.25 s timing step, NL-T34-02) |
| AI-specific test | not applicable | LLM route: 5/5 correct, +5 s | training 5.08 s (at the 5 s poll floor) | HAI: blocked |

## Not tested, and why

| Node | Not tested | Why |
|---|---|---|
| Dutch | benchmark | NL-DEF-01: jobs never finish (missing pyarrow) |
| Dutch | HAI | NL-HAI-01: simulator image does not build |
| Portuguese | FetchData | no INESC TEC credentials |
| Danish | Experiment Mapping, Test Plan Generator | not in the repository yet |

## Findings

| ID | Node | Finding | Fix |
|---|---|---|---|
| DE-DEF-01 | German | grid file written with pandas 3 cannot be reloaded | pin pandas < 3 |
| DE-DEF-02 | German | empty error when month count is not 12 | clear error message |
| DE-DEF-03 | German | delivered sequential handler fails every orchestrator run (30 s limit); output orphaned | concurrent handler; we used our own TEST-ONLY concurrent build for all German results |
| DE-GAP-01..04 | German | parameters, format=directory, no API key in compose, main does not build | see HTD |
| DK-T34-01 | Danish | most of the delivery time is the orchestrator's 5 s status poll | orchestrator polling (WP3) |
| PT-INT-01 | Portuguese | services need node_name to read their settings | added to the orchestrator (pending approval) |
| PT-T34-01 | Portuguese | training step time lines up with the orchestrator's 5 s status poll | orchestrator polling (WP3) |
| NL-T34-01 | Dutch | one job at a time by design; extra requests rejected | design choice (configurable) |
| NL-T34-02 | Dutch | measuring script checks status every 0.25 s, too coarse for a sub-second job's stability test | poll faster or time inside the service |
| NL-DEF-01 | Dutch | benchmark jobs never finish (grid2op exits without pyarrow) | add pyarrow; catch BaseException |
| NL-HAI-01 | Dutch | HAI simulator image does not build | base image bookworm |
| NL-HAI-02 | Dutch | HAI session timeout never enforced (code reading) | call the timeout sweep |
