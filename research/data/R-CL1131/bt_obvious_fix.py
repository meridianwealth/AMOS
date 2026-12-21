"""Break test F67#1, the obvious fix (3.6 as written: the corrected form added to the book's candidate)
shown wrong on the five live legs, read from the literals the build's test carries. In process only."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
import scripts.run_specifications as rs
from adaptive_apex.research import family_scope as fs
from adaptive_apex.testing import averaged_position as ap
from tests.test_cl1131_rule_forms import LIVE_LEGS
before = {r["strategy_id"]: ap.forward_params(dict(r), versions={}) for r in LIVE_LEGS}
for fam, key, form in (("stoch_rsi", "entry", "cross_up"), ("breakout", "tie", "strict")):
    g, c = rs.GRIDS[fam]
    rs.GRIDS[fam] = ([{**m, key: form} for m in g], {**c, key: form})
    fs._PRISTINE.pop(fam, None)
after = {r["strategy_id"]: ap.forward_params(dict(r), versions={}) for r in LIVE_LEGS}
moved = [s for s in before if before[s] != after[s]]
print("legs moved by editing the book in place:", len(moved), "of", len(before), moved)
