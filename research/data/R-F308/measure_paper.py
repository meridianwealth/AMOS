"""F308 / CL-1324 own measurement on the PAPER engine (t1_paper.step_paper).
  P1 scale x2: equity path and trade count identical
  P2 incremental == batch: stepping bar by bar (the live loop) leaves the same
     final state row as one step over all bars (what a test or replay does)
Read-only against the estate; writes only under a temp dir."""
import json, pathlib, sys, tempfile
REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "research" / "data" / "R-F308"))
import scripts.run_specifications as rs  # noqa
from adaptive_apex.testing.t1_paper import step_paper  # noqa
from measure_metamorphic_lib import gbm  # noqa

FAMS = ["breakout", "ma_cross", "ma_crossover", "macd", "rsi_reversion", "ts_momentum",
        "stretch_reversion", "hull_ma", "bollinger_squeeze", "dead_cat", "martingale_dca"]

def last_state(p):
    rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return rows[-1] if rows else None

def go(fam, s, d, incremental):
    st, te = d / "s.jsonl", d / "t.jsonl"
    kw = dict(strategy_id="S", family=fam, instrument="AAA.US", params=rs.GRIDS[fam][1],
              cost_side=0.002, start_after=s[400][0])
    if incremental:
        for k in range(401, len(s) + 1):
            step_paper(st, te, series=s[:k], **kw)
    else:
        step_paper(st, te, series=s, **kw)
    tel = [json.loads(l) for l in te.read_text(encoding="utf-8").splitlines() if l.strip()] if te.exists() else []
    rows = [json.loads(l) for l in st.read_text(encoding="utf-8").splitlines() if l.strip()]
    path = [tuple(x) for r in rows for x in (r.get("bar_equity") or [])]
    trades = [{k: v for k, v in r.items() if k not in ("recorded_at", "telemetry_id", "step_id")} for r in tel if r.get("shape") == "trade"]
    return last_state(st), len(trades), path, trades

s = gbm(20261224, n=700)
for fam in FAMS:
    out = {}
    for tag, ser, inc in (("base", s, False), ("x2", [(d, c * 2.0) for d, c in s], False), ("inc", s, True)):
        with tempfile.TemporaryDirectory() as t:
            out[tag] = go(fam, ser, pathlib.Path(t), inc)
    b, x2, inc = out["base"], out["x2"], out["inc"]
    eq = lambda r: (r or {}).get("equity")
    PER_STEP = ("bar_equity", "bars_this_step", "trades_this_step")
    strip = lambda r: {k: v for k, v in (r or {}).items() if k not in PER_STEP}
    print(f"{fam:20s} trades={b[1]} eq={eq(b[0])} P1={'ok' if (eq(b[0]), b[1]) == (eq(x2[0]), x2[1]) else 'BREAK'} "
          f"P2={'ok' if (strip(b[0]) == strip(inc[0]) and b[2] == inc[2] and b[3] == inc[3]) else 'BREAK'} path={len(b[2])}"
          + ("" if strip(b[0]) == strip(inc[0]) else f"  diffkeys={sorted(k for k in set(strip(b[0]))|set(strip(inc[0])) if strip(b[0]).get(k)!=strip(inc[0]).get(k))}"))
