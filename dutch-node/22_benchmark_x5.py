"""Benchmark: 5 jobs at once, 3 rounds.

Extra options are passed on, e.g. --repeat 3.
"""
import runpy
import sys
from pathlib import Path

CORE = Path(__file__).resolve().with_name("_measure_dutch.py")
sys.argv = [str(CORE), 'benchmark', '--parallel', '5', '--repeat', '3', '--timeout', '600', *sys.argv[1:]]
runpy.run_path(str(CORE), run_name="__main__")
