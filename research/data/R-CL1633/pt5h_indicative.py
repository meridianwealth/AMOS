"""R-CL1633 dated note 2026-12-23: the gate's model re-run ONCE at PT5H (18000 s), INDICATIVE, not scored.
The gate (bc22c154) was pre-registered at PT3H; this changes only LIMIT and reports what the plants reach."""
import sys
from pathlib import Path
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R / "scripts")); sys.path.insert(0, str(R))
import mc_cl1633_step_budget as G
G.LIMIT = 18000.0
r = G.run_seed(1633, 500)
for k, v in r["per_scenario"].items():
    print(k, "amber_rate", round(v["amber_rate"], 4), "paths_with_A_cut", v["paths_with_A_cut"], "tail_lost_A", v["tail_lost_A"])
print("lead_S2", r["lead_S2"], "lead_S3", r["lead_S3"])
