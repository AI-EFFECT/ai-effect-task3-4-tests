"""Summary table of every result so far, with the stability spread."""
import runpy
import sys
from pathlib import Path

CORE = Path(__file__).resolve().with_name("_de_t34.py")
sys.argv = [str(CORE), 'report', *sys.argv[1:]]
runpy.run_path(str(CORE), run_name="__main__")
