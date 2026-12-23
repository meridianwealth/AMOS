"""Run pytest with adaptive_apex.governance.backup replaced by research/data/R-CL1638/backup.py.new (pre-landing proof)."""
import importlib.util, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import adaptive_apex.governance as g
from importlib.machinery import SourceFileLoader
spec = importlib.util.spec_from_loader("adaptive_apex.governance.backup", SourceFileLoader("adaptive_apex.governance.backup", str(pathlib.Path(__file__).parent / "backup.py.new")))
mod = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mod; spec.loader.exec_module(mod); g.backup = mod
import pytest
sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", *sys.argv[1:]]))
