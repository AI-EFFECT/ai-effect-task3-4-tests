"""Concurrency: 3 workflows at once, 3 rounds."""
import runpy
import sys
from pathlib import Path

CORE = Path(__file__).resolve().with_name("_pt_t34.py")
sys.argv = [str(CORE), 'concurrency', '--parallel', '3', *sys.argv[1:]]
runpy.run_path(str(CORE), run_name="__main__")
