"""CL-1360 simulation leg: the boundary's whole decision table, enumerated (not sampled).
nominal_n in {absent, None, 147} x effective_n in 9 states x basis in {both, design_effect absent, icc None}."""
import itertools, os, sys
sys.path.insert(0, os.getcwd())
from adaptive_apex.governance.effective_sample import missing_effective_sample
from adaptive_apex.scenarios.gate_artifact import GATE_BASIS_KEYS
A = object()
NOM = {"absent": A, "None": None, "147": 147}
EFF = {"absent": A, "None": None, "nan": float("nan"), "inf": float("inf"), "-1.0": -1.0,
       "True": True, "'66.8'": "66.8", "0.0": 0.0, "66.82": 66.81818181818181}
BAS = {"both": {"design_effect": 2.2, "icc_criterion": 0.4}, "deff absent": {"icc_criterion": 0.4},
       "icc None": {"design_effect": 2.2, "icc_criterion": None}}
acc = rej = 0
for (nk, nv), (ek, ev), (bk, bv) in itertools.product(NOM.items(), EFF.items(), BAS.items()):
    rec = dict(bv)
    if nv is not A: rec["nominal_n"] = nv
    if ev is not A: rec["effective_n"] = ev
    p = missing_effective_sample(rec, basis_keys=GATE_BASIS_KEYS)
    acc += not p; rej += bool(p)
    print(f"nominal={nk:6} effective={ek:7} basis={bk:11} -> {'REJECT ' + '; '.join(p) if p else 'accept'}")
print(f"cells {acc + rej}: accept {acc}, reject {rej}")
# the expectation, stated a priori: accept iff no count stated, or (finite non-negative real effective AND both basis finite)
