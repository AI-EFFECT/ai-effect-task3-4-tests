"""Baseline: 2 warm-up + 10 workflows, one at a time.

Extra options are passed on, e.g. --repeat 3.
"""
import runpy
import sys
from pathlib import Path

CORE = Path(__file__).resolve().with_name("_dk_t34.py")
sys.argv = [str(CORE), 'baseline', '--warmup', '2', '--repeat', '10', *sys.argv[1:]]
runpy.run_path(str(CORE), run_name="__main__")
