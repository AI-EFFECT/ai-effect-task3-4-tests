# Dutch node T3.4

**Code tested:** paulban/ai-effect-wp3 commit 22fbb6e (synthesizer, benchmark, HAI), unchanged. No orchestrator: each service's control API is called directly.

Tests paulban/ai-effect-wp3 at 22fbb6e (unchanged), calling each service directly on its control API.

1. Set `$env:NL_USE_CASES = "<fork checkout>\use-cases"` and run `../setup/dutch/start_services.ps1` (T3.4-only port override 18411, 18412).
2. Synthesizer: `10_synth_baseline.py`, `11_synth_x3.py`, `12_synth_x5.py`.
3. Recovery and uptime: `30_recovery.ps1`, `40_uptime.ps1`.
4. Benchmark: `20_benchmark_baseline.py`, `21_benchmark_x3.py`, `22_benchmark_x5.py` (blocked: NL-DEF-01).
5. HAI (`hai/`, start with `../setup/dutch/start_hai.ps1`): `31_hai_baseline.py`, `32_hai_capacity_x3.py`, `33_hai_reclaim.py`, `34_hai_recovery.py`, `35_hai_uptime.py`, `39_hai_report.py` (blocked: NL-HAI-01, simulator image does not build).

`_measure_dutch.py`, `hai/_hai_t34.py`: shared code. `htd/`: one HTD per question: HTD-01 delivery and scale (10, 20, 21), HTD-02 AI-specific route, HTD-03 availability and recovery (30, 40), HTD-04 over time (50). Each as .test-case.md (read), .test-description.json (HTD-O) and .configurations.jsonld (SCM-O). `RESULTS.md`: results per HTD.
