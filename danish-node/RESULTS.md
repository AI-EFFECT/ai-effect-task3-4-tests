# Danish node: T3.4 results

**Code tested:** ai-effect-wp3 main commit b12cf2f, `use-cases/denmark-node`, unchanged. Orchestrator: ai-effect-wp3 `week3/parameters` work (commit to be added once pushed).

Windows laptop (Docker Desktop on WSL2, 8 CPU / 20 GB). One HTD per question (as in the T3.4 plan). Each Experiment Specification runs one numbered script and leaves one evidence folder; evidence stays on the test host, not in git.

## HTD-01: Delivery, reliability and scalability  (`htd/HTD-01.test-case.md`)

| Test | Result |
|---|---|
| 01.01 baseline | 10/10 completed, integrity 100 %, median 5.67 s, p95 10.81 s, peak 452 MiB (4 containers) |
| 01.02 3 at once | 9/9 completed, integrity 100 %, median 5.78 s |
| 01.02 5 at once | 15/15 completed, integrity 100 %, median 10.72 s; 5-at-once / single = 1.9, within the proposed 2 |
| note | about 5 s of each run is the orchestrator's 5 s status poll; the Danish steps take well under a second |

## HTD-02: AI-specific route: LLM prompt  (`htd/HTD-02.test-case.md`)

| Test | Result |
|---|---|
| 02.01 prompt route | 5/5 completed, integrity 100 % (the LLM picked CHP 310-D and loads 716-D, 330-D every time), median 10.74 s, p95 11.09 s, peak 1402 MiB (Ollama model loaded) |
| compared with JSON | median 10.74 s vs 5.67 s: about one extra orchestrator poll cycle (5 s); the LLM step itself takes under that, the 5 s poll hides the exact figure |
| limits | one prompt, 5 repetitions; how often the LLM guesses settings needs a set of different prompts |

## HTD-03: Availability and recovery  (`htd/HTD-03.test-case.md`)

| Test | Result |
|---|---|
| 03.01 uptime | 60 checks over 30 min: services 100 %, orchestrator 100 % |
| 03.02 recovery | healthy 2.6 s after restart; cold run 5.52 s; warm 5.72 s |

## HTD-04: Stability over time  (`htd/HTD-04.test-case.md`)

| Test | Result |
|---|---|
| 04.01 | PASS: median 5.67 s (14 Dec 11:50) vs 5.37 s (15 Dec 00:06), 5.6 % apart (target within 20 %); day 2: 10/10 completed, integrity 100 %, p95 5.78 s |
| note | day 2 peak memory 239 MiB vs 452 MiB: Ollama was restarted and its model not loaded (the JSON route does not use it) |

## Findings

- DK-T34-01: the workflow itself takes well under a second per step; about 5 s of the 5.7 s delivery time is the orchestrator's 5 s status poll. With 5 at once, 2 workflows wait for a free worker (3 workers), giving about 11 s.
