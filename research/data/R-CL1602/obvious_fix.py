"""R-CL1602: the obvious broad rule (admit any non-.py path outside the code roots), run against the CL-1602 twins. Read-only."""
import os, sys
sys.path.insert(0, os.getcwd())
import pytest, sys
from adaptive_apex.governance import ask_readiness as AR
def broad(root):
    def admit(gate, sha, path):
        return None if path.endswith(".py") or path.startswith(AR._CODE_ROOTS) else "broad"
    return admit
AR.admission_reader = broad
sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", "tests/test_cl1602_g1_admits_inert_files.py", "-k", "cl1602 and green_twin"]))
