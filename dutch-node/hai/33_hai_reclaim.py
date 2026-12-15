"""HAI: abandon a session with a 60 s budget; is its slot freed after 180 s?

Extra options are passed on, e.g. --wait 300.
"""
import runpy
import sys
from pathlib import Path

CORE = Path(__file__).resolve().with_name("_hai_t34.py")
sys.argv = [str(CORE), 'reclaim', '--budget', '60', '--wait', '180', *sys.argv[1:]]
runpy.run_path(str(CORE), run_name="__main__")
