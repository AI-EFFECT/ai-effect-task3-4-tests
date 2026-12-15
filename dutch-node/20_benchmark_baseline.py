"""Benchmark: 1 warm-up + 5 jobs, 10 min limit each.

Extra options are passed on, e.g. --repeat 3.
"""
import runpy
import sys
from pathlib import Path

CORE = Path(__file__).resolve().with_name("_measure_dutch.py")
sys.argv = [str(CORE), 'benchmark', '--warmup', '1', '--repeat', '5', '--timeout', '600', *sys.argv[1:]]
runpy.run_path(str(CORE), run_name="__main__")
