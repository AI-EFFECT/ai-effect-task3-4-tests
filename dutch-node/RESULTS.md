# Dutch node: T3.4 results

**Code tested:** paulban/ai-effect-wp3 commit 22fbb6e (synthesizer, benchmark, HAI), unchanged. No orchestrator: each service's control API is called directly.

Windows laptop (Docker Desktop on WSL2, 8 CPU / 20 GB). One HTD per question (as in the T3.4 plan). Each Experiment Specification runs one numbered script and leaves one evidence folder; evidence stays on the test host, not in git.

## HTD-01: Delivery, reliability and scalability  (`htd/HTD-01.test-case.md`)

| Test | Result |
|---|---|
| 01.01 synthesizer | 10/10 completed, median 0.65 s, p95 0.72 s, about 165 MiB |
| 01.01 benchmark | blocked: jobs never finish (NL-DEF-01) |
| 01.02 synthesizer 3 at once | 3/9 completed, 6 rejected at capacity (NL-T34-01) |
| 01.02 synthesizer 5 at once | 3/15 completed, 12 rejected at capacity |
| 01.02 benchmark | not run (blocked) |

## HTD-02: AI-specific service: human-AI interaction testing (HAI)  (`htd/HTD-02.test-case.md`)

| Test | Result |
|---|---|
| 02.01-02.03 | blocked: simulator image does not build (NL-HAI-01); rerun after the fix |

## HTD-03: Availability and recovery  (`htd/HTD-03.test-case.md`)

| Test | Result |
|---|---|
| 03.02 recovery | synthesizer healthy 3.5 s after restart; first job 0.92 s, second 0.33 s; 2/2 completed |
| 03.01 uptime | 60 checks over 30 min (14 Dec 14:00-14:30): synthesizer 100 %, benchmark 100 % |
| note | benchmark health is up, but its jobs do not finish (NL-DEF-01) |

## HTD-04: Stability over time  (`htd/HTD-04.test-case.md`)

| Test | Result |
|---|---|
| 04.01 | not met: median 0.65 s (14 Dec 01:38) vs 0.31 s (15 Dec 00:13), faster on day 2; 10/10 completed both days, 0 rejected |
| note | the script checks job status every 0.25 s: day 1 jobs needed 2 checks (0.61-0.72 s), day 2 jobs 1 check (0.28-0.33 s). The job did get faster, but by an unknown amount under 0.5 s; a 20 % test of a sub-second job needs finer timing (NL-T34-02) |

## Findings

- NL-T34-02: the measuring script checks job status every 0.25 s, coarser than the sub-second synthesizer job; the day-to-day comparison (0.65 s vs 0.31 s) is limited by this.
- NL-T34-01: synthesizer and benchmark take one job at a time by design (MAX_CONCURRENT_JOBS=1); extra requests are rejected 'at capacity'.
- NL-DEF-01: benchmark jobs never finish: grid2op exits (sys.exit) when pyarrow is missing and the service does not catch it, so jobs stay 'running'. Fix: add pyarrow; catch BaseException in _run_job.
- NL-HAI-01: HAI simulator image does not build (Debian bullseye base, packages removed). Fix: python:3.9-slim-bookworm.
- NL-HAI-02 (code reading, not verified): HAI session timeout is never enforced, so an abandoned session may hold a slot for up to 24 h.
