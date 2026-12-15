"""HAI: start a session, open both links, post results, check it completes (1 warm-up + 5).

Extra options are passed on, e.g. --repeat 3.
"""
import runpy
import sys
from pathlib import Path

CORE = Path(__file__).resolve().with_name("_hai_t34.py")
sys.argv = [str(CORE), 'baseline', '--warmup', '1', '--repeat', '5', *sys.argv[1:]]
runpy.run_path(str(CORE), run_name="__main__")
