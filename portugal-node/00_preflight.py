"""Check the services, the orchestrator (must send node_name) and the delivery export."""
import runpy
import sys
from pathlib import Path

CORE = Path(__file__).resolve().with_name("_pt_t34.py")
sys.argv = [str(CORE), 'preflight', *sys.argv[1:]]
runpy.run_path(str(CORE), run_name="__main__")
