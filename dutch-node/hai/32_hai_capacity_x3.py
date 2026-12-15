"""HAI: 3 session starts at once against 2 slots.

Extra options are passed on, e.g. --repeat 3.
"""
import runpy
import sys
from pathlib import Path

CORE = Path(__file__).resolve().with_name("_hai_t34.py")
sys.argv = [str(CORE), 'capacity', '--parallel', '3', '--repeat', '3', *sys.argv[1:]]
runpy.run_path(str(CORE), run_name="__main__")
