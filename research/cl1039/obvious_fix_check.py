"""Break test (F101 / CL-1039): the obvious fix, netting each step multiplicatively ((1+r)(1-f)-1) instead of
additively, measured against the REAL engine at rate + flat on the test's own store. Read only; temp folders."""
import sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tests"))
import test_cl1039_sizer_flat_exact as T
from adaptive_apex.testing import paper_rate as PR
from adaptive_apex.testing.evidence_sizing import fixed_fee_series
from adaptive_apex.testing.telemetry_store import read_shape

class MP:
    def setattr(self, obj, name, val): setattr(obj, name, val)

saved = PR.side_rate_on
try:
    T._registry_model(MP())
    with tempfile.TemporaryDirectory() as d:
        tp = pathlib.Path(d)
        s, t = T._run(tp, "store", T.RATE)
        trades = read_shape(t, "trade")
        path = PR.restated_bar_path(T._rows(s), trades, "S-1039", judge_day=T.JUDGE)
        fees = fixed_fee_series([x for x, _ in path], [r["decided_on"] for r in trades], flat_per_side=T.FLAT)
        rets = T._rets(path)
        mult = [(1 + r) * (1 - f) - 1 for r, f in zip(rets, fees)]
        add = [r - f for r, f in zip(rets, fees)]
        ref = T._rets(T._engine_path(tp, "ref", T.RATE + T.FLAT))
        exact = T._rets(PR.restated_bar_path(T._rows(s), trades, "S-1039", judge_day=T.JUDGE, flat_per_side=T.FLAT))
        for name, got in (("additive (HEAD)", add), ("multiplicative per step (the obvious fix)", mult), ("replay (the build)", exact)):
            print(f"{name}: max error {max(abs(a - b) for a, b in zip(got, ref)) * 1e4:.4f} bps a step")
finally:
    PR.side_rate_on = saved
