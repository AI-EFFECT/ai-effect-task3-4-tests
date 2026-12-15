# Portuguese node: T3.4 results

**Code tested:** TEF delivery 613d884 from INESC TEC (images unchanged; source branch add_interoperability). Orchestrator: ai-effect-wp3 `week3/parameters` work (commit to be added once pushed).

Windows laptop (Docker Desktop on WSL2, 8 CPU / 20 GB). TEF delivery 613d884, without FetchData (no credentials): a labelled synthetic load sample stands in for its output. One HTD per question (as in the T3.4 plan). Each Experiment Specification runs one numbered script and leaves one evidence folder; evidence stays on the test host, not in git.

## HTD-01: Delivery, reliability and scalability  (`htd/HTD-01.test-case.md`)

| Test | Result |
|---|---|
| 01.01 baseline | 10/10 completed, integrity 100 %, median 5.85 s, p95 6.13 s; training 5.08 s, pipeline_config 0.43 s, every other step 0.1 s or less |
| 01.01 resources | peak CPU 74.5 % (model training); peak memory 495 MiB (knowledge store), 283 MiB (model training) |
| 01.02 3 at once | 9/9 completed, integrity 100 %, median 5.94 s, p95 6.36 s |
| 01.02 5 at once | 15/15 completed, integrity 100 %, median 6.81 s, p95 11.31 s; 5-at-once / single = 1.16, within the proposed 2 |

## HTD-02: AI-specific step: model training  (`htd/HTD-02.test-case.md`)

| Test | Result |
|---|---|
| 02.01 training time | median 5.08 s alone, 5.11 s at 3 at once, 5.6 s at 5 at once; CPU peak 74.5 % alone, 181 % at 3 at once |
| note | the step time lines up with the orchestrator's 5 s status poll (PT-T34-01), so the real training time may be shorter |
| 02.02 larger data | not run: needs real or larger data (FetchData credentials) |

## HTD-03: Availability and recovery  (`htd/HTD-03.test-case.md`)

| Test | Result |
|---|---|
| 03.01 uptime | 45 checks over 30 min (14 Dec 21:22-21:52): every service 100 %, orchestrator 100 % |
| 03.02 recovery | all healthy 19.4 s after restart (model training 10.6 s, knowledge store 19.4 s); cold run 5.71 s; warm 5.96 s |

## HTD-04: Stability over time  (`htd/HTD-04.test-case.md`)

| Test | Result |
|---|---|
| 04.01 | PASS: median 5.85 s (14 Dec 21:14) vs 6.13 s (15 Dec 11:24), 4.8 % apart (target within 20 %); day 2: 10/10 completed, integrity 100 %, p95 6.57 s, training 5.09 s |

## Not tested

- FetchData: no INESC TEC credentials. Total times exclude the call to INESC's data servers.

## Findings

- PT-INT-01: without node_name the services cannot find their own settings; to_model_training fails with "No data input provided". With node_name all runs pass.
- PT-T34-01: model training takes about 5 s of the 5.85 s workflow; it lines up with the orchestrator's 5 s status poll, so the real training time may be shorter.
