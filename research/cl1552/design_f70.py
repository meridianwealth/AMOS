"""CL-1552 design runs (SEEN seeds only, nothing scored): scripts/mc_f70_data_acts.py with
LOCATED_STEP on, round 5d WIDE vs NARROW; per seed the invariants' ok map. argv: variant seed..."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "research" / "cl1552"))
from adaptive_apex.series import split_adjust as sa  # noqa: E402
from adaptive_apex.data_vendors import market_data as md  # noqa: E402
import narrow  # noqa: E402
md.NON_US_ADJUSTED_DEFAULT = False      # gate 3's own pin (3d1b48df)
sa.LOCATED_STEP = True
narrow.use(sys.argv[1])
import mc_f70_data_acts as f70  # noqa: E402
for s in sys.argv[2:]:
    r = f70.run(int(s))
    print(sys.argv[1], s, json.dumps(r["ok"]), flush=True)
