"""CL-1523: run A13's gate (scripts/mc_cl1459_ask_carrier.py, unchanged) with the SHIPPED governance_interval
(HEAD cc2fb968, research/cl1523/_gi_head_cc2fb968.py) on today's ledger, to separate the ledger moving from the build."""
import importlib.util, runpy, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
import adaptive_apex.health as H
spec = importlib.util.spec_from_file_location("adaptive_apex.health.governance_interval", ROOT / "research/cl1523/_gi_head_cc2fb968.py")
OLD = importlib.util.module_from_spec(spec); sys.modules[spec.name] = OLD; spec.loader.exec_module(OLD); H.governance_interval = OLD
sys.argv = ["mc_cl1459_ask_carrier.py"]
runpy.run_path(str(ROOT / "scripts/mc_cl1459_ask_carrier.py"), run_name="__main__")
