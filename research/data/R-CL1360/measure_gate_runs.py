"""CL-1360: every stored gate run's gate block, read only. Prints nominal_n, effective_n, design_effect, icc_criterion, passed."""
import glob, json, os, sys
roots = sys.argv[1:]
for root in roots:
    for g in ("artifacts/gate/m14_gate_run_*.json", "data/gate/m14_gate_run_*.json"):
        for p in sorted(glob.glob(os.path.join(root, g))):
            gate = json.load(open(p, encoding="utf-8")).get("gate") or {}
            print(os.path.relpath(p, root).replace("\\", "/"), {k: gate.get(k, "<ABSENT>") for k in
                  ("nominal_n", "effective_n", "design_effect", "icc_criterion", "passed")})
