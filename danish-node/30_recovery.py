"""Restart the 3 services, time to healthy, then a cold and a warm run."""
import runpy
import sys
from pathlib import Path

CORE = Path(__file__).resolve().with_name("_dk_t34.py")
sys.argv = [str(CORE), 'recovery', *sys.argv[1:]]
runpy.run_path(str(CORE), run_name="__main__")
