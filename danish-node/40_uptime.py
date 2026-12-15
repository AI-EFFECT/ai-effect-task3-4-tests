"""Availability: health checks every 30 s for 30 min.

Extra options are passed on, e.g. --minutes 60.
"""
import runpy
import sys
from pathlib import Path

CORE = Path(__file__).resolve().with_name("_dk_t34.py")
sys.argv = [str(CORE), 'uptime', '--minutes', '30', '--interval', '30', *sys.argv[1:]]
runpy.run_path(str(CORE), run_name="__main__")
