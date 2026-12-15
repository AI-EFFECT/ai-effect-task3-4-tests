# German node: T3.4 results

**Code tested:** data-provision-service commit 3c32701, with the TEST-ONLY concurrent handler (`../setup/german/patched/`, DE-DEF-03). Orchestrator: ai-effect-wp3 `week3/parameters` work (commit to be added once pushed).

Windows laptop (Docker Desktop on WSL2, 8 CPU / 20 GB). One HTD per question (as in the T3.4 plan). Each Experiment Specification runs one numbered script and leaves one evidence folder; evidence stays on the test host, not in git.

**Build tested:** TEST-ONLY concurrent build. The delivered sequential handler fails every run through the orchestrator (DE-DEF-03), so we replaced the handler ourselves for testing (`setup/german/patched/`).

## HTD-01: Delivery, reliability and scalability  (`htd/HTD-01.test-case.md`)

| Test | Result |
|---|---|
| 01.01 baseline | 5/5 completed, median 123.6 s, p95 140.7 s, peak 2950 MiB; integrity 0 % (DE-DEF-01 only) |
| 01.02 3 at once | 9/9 completed, median 372.8 s, peak 8195 MiB |
| 01.02 5 at once | 15/15 completed, median 339.2 s, p95 567.7 s, peak 9229 MiB (orchestrator runs 3 at a time); 5-at-once / single = 2.7, above the proposed 2 |

## HTD-02: AI-specific route

Not applicable: the German pipeline has no AI step (the T3.4 plan lists an AI-specific test for the Danish, Portuguese and Dutch nodes only).

## HTD-03: Availability and recovery  (`htd/HTD-03.test-case.md`)

| Test | Result |
|---|---|
| 03.01 uptime | 60 checks over 30 min: service 100 %, orchestrator 100 % |
| 03.02 recovery | healthy 2.7 s after restart; cold run 123.2 s; 2/2 completed |

## HTD-04: Stability over time  (`htd/HTD-04.test-case.md`)

| Test | Result |
|---|---|
| 04.01 | PASS: 123.6 s (13 Dec) vs 122.7 s (14 Dec), 0.7 % apart |
| excluded run | 14 Dec 12:32, median 187.3 s: runs 1-4 slowed by a parallel image build; kept in evidence, not used |

## Findings

- DE-DEF-01: grid file written with pandas 3 cannot be reloaded; integrity 0 % on the 3 grid checks, all other checks pass. Fix: pin pandas < 3.
- DE-DEF-02: empty error message when the month count is not 12.
- DE-DEF-03: the delivered handler is sequential: it replies only when the pipeline finishes (about 2 min), so every run through the orchestrator fails at the 30 s limit and the output is orphaned. For T3.4 we switched it to a concurrent handler ourselves (TEST-ONLY, setup/german/patched/); all German results use that build.
- DE-GAP-01: parameters cannot be passed without the orchestrator's per-step parameters (solved by week3/parameters).
- DE-GAP-02: output format=directory is not an allowed DataReference format.
- DE-GAP-03: no SERVICE_API_KEY in compose. DE-GAP-04: main branch does not build.
