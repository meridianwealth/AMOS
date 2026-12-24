"""CL-1360: run the built boundary over every stored gate run (read only) and the live Stage-1 reading."""
import glob, json, os, sys
sys.path.insert(0, os.getcwd())
from adaptive_apex.governance.effective_sample import missing_effective_sample
from adaptive_apex.scenarios.gate_artifact import GATE_BASIS_KEYS
from adaptive_apex.health import milestone_score as M
root = sys.argv[1]
for g in ("artifacts/gate/m14_gate_run_*.json", "data/gate/m14_gate_run_*.json"):
    for p in sorted(glob.glob(os.path.join(root, g))):
        gate = json.load(open(p, encoding="utf-8")).get("gate") or {}
        print(os.path.relpath(p, root).replace("\\", "/"), missing_effective_sample(gate, basis_keys=GATE_BASIS_KEYS) or "PASSES")
r = M.read_stage1_gate(root, "2026-12-24", "precision and value-weighted recall gates passed")
print("stage1 reading:", r.state, r.reason, r.as_of, r.detail[:120])
