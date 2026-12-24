"""F308-ENGINE-ORACLES (CL-1322, CL-1324): ONE place for the engine's output oracles.

THE GAP (research/R-F308-engine-oracles.md). The backtest engine
(`scripts/run_specifications.py` `single_returns`) and the paper engine
(`adaptive_apex/testing/t1_paper.py` `step_paper`) were tested by unit tests
and planted gates, but nothing held their OUTPUTS: no pinned output failed on
change (CL-1322), and no metamorphic relation was run through either engine
(CL-1324). This module carries the fixture, the family classification and the
relations; `tests/test_f308_engine_golden.py` and
`tests/test_f308_engine_metamorphic.py` use them, and their plants call the
same functions, so a plant proves the oracle a real test runs.

THE FIXTURE. `tests/fixtures/f308_engine_series.csv` holds two daily close
series (seeded GBM, seeds 20261224 and 777, 700 bars), written once with
`repr` floats so they read back bit-exactly. It is a committed input, never
regenerated from a seed at test time: `random.gauss` is not promised stable
across Python versions.

THE CLASSIFICATION (measured 2026-12-24, research/data/R-F308/metamorphic_measure.txt,
on the fixture's GBM and on data/BTCUSDT_1d_full.csv): every SINGLE family is
in exactly one class, and `test_every_family_is_classified` fails on a family
added without one, so a new rule must be placed before it ships.

  CLOSE_ONLY  reads only the closes, no date, no external series: all four
              relations below must hold, and the family must TRADE on the
              fixture (a relation that holds on a flat signal proves nothing).
  CALENDAR    reads the bar's date (weekday, month, option expiry): a date
              shift legitimately changes it; price scaling must still hold.
  AUX         joins an external dated series from `data/aux` (or a vrp/volume
              store): a test never runs it, because it would read a live store.
  QUIET       does not trade on the close-only fixture (it needs OHLC the
              fixture does not carry, or more bars than its 700):
              the relations are recorded as UNEXERCISED here, not as held.

THE RELATIONS (Goldberg 1991, ACM CSUR 23(1), proof of Theorem 7: "Scaling by
a power of two is harmless, since it changes only the exponent, not the
significand"; graded A in the note):
  M1 every close x2.0  -> returns BIT-identical (exact, no tolerance)
  M2 every close x3.0  -> returns equal within 1e-12 (not exact; tolerance
                          chosen a priori: three orders above the ~1e-15
                          rounding of a log of a ratio, far below any figure
                          a verdict reads)
  M3 every date +7 days (weekday kept) -> returns bit-identical
  M4 two instruments together -> the per-bar mean of each alone (1e-12)
  P1 paper engine, closes x2.0 -> equity path and trades identical
  P2 paper engine, stepped one bar at a time (the live loop) -> the same
     equity path, trades and final state as one step over every bar
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import math
import pathlib
import random
import tempfile
from typing import Callable, Dict, List, Optional, Sequence, Tuple

REPO = pathlib.Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests" / "fixtures" / "f308_engine_series.csv"
GOLDEN = REPO / "tests" / "fixtures" / "f308_engine_golden.json"
REGEN = "py -3.14 tests/test_f308_engine_golden.py --regen"

#: chosen a priori, see the module docstring (M2, M4)
TOL = 1e-12
#: the cost a round turn is charged in the backtest oracles (40 bps a round
#: trip): chosen a priori, any positive figure exercises the turn charge
COST = 0.004
#: the paper engine's side cost in the oracles, chosen a priori (positive,
#: as step_paper requires)
COST_SIDE = 0.002
#: admission bar of the paper oracles: index into the fixture series
ADMIT_AT = 600

CLOSE_ONLY = (
    "abnormal_drop", "abnormal_fall_fx", "abnormal_rise_fx", "bollinger_squeeze",
    "breakout", "dead_cat", "divergence", "hull_ma", "ma_cross",
    "ma_crossover", "macd", "martingale_dca", "rsi2_trend", "rsi_reversion",
    "stoch_rsi", "stretch_reversion", "ts_momentum", "vcp",
)
CALENDAR = ("opex_week", "seasonality", "intraday_momentum")
AUX = ("aux_extreme", "aux_trend", "lead_lag", "low_vol_rank", "volume_spike", "vrp_timing")
#: abnormal_day_momentum and nr7_close need OHLC the fixture lacks; log_corridor
#: trades on BTC's 2,958 bars but is flat on the fixture's 700 (measured 2026-12-24)
QUIET = ("abnormal_day_momentum", "log_corridor", "nr7_close")

#: the paper oracles' families: chosen a priori as the families the live
#: paper book steps most, kept to three so the bar-by-bar run stays cheap
PAPER_FAMILIES = ("breakout", "macd", "rsi_reversion")


# ------------------------------------------------------------------ fixture
def _gbm(seed: int, n: int, start: str = "2022-01-03") -> List[Tuple[str, float]]:
    r = random.Random(seed)
    px, d0, out = 100.0, dt.date.fromisoformat(start), []
    for i in range(n):
        px *= math.exp(r.gauss(0.0003, 0.02))
        out.append(((d0 + dt.timedelta(days=i)).isoformat(), px))
    return out


def write_fixture(path: pathlib.Path = FIXTURE) -> None:
    """Written ONCE (and only by `--regen`); never at test time."""
    a, b = _gbm(20261224, 700), _gbm(777, 700)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "A", "B"])
        for (d, x), (_, y) in zip(a, b):
            w.writerow([d, repr(x), repr(y)])


def series() -> Dict[str, List[Tuple[str, float]]]:
    rows = list(csv.DictReader(open(FIXTURE, encoding="utf-8")))
    return {k: [(r["date"], float(r[k])) for r in rows] for k in ("A", "B")}


# ------------------------------------------------------------------ engines
def rs():
    import scripts.run_specifications as m
    return m


def returns(family: str, per: Dict[str, Sequence], cost: float = COST) -> List[float]:
    m = rs()
    return m.single_returns(per, family, m.GRIDS[family][1], cost)


def scaled(s, k: float):
    return [(d, c * k) for d, c in s]


def shifted(s, days: int = 7):
    return [((dt.date.fromisoformat(d) + dt.timedelta(days=days)).isoformat(), c) for d, c in s]


def digest(xs: Sequence[float]) -> str:
    """Exact: every float by its hex form, so one ulp moves the digest."""
    return hashlib.sha256(",".join(float(x).hex() for x in xs).encode()).hexdigest()[:16]


# ---------------------------------------------------------------- relations
def relations(family: str, s=None, b=None, *, run: Callable = returns) -> Dict[str, object]:
    """Each relation's reading for one family: True (held), False (BROKEN),
    plus `trades`, the bars the base run is not flat on (its power)."""
    fx = series()
    s = s if s is not None else fx["A"]
    b = b if b is not None else fx["B"]
    base = run(family, {"A": s})
    out: Dict[str, object] = {"trades": sum(1 for x in base if x != 0.0)}
    out["M1"] = run(family, {"A": scaled(s, 2.0)}) == base
    x3 = run(family, {"A": scaled(s, 3.0)})
    out["M2"] = len(x3) == len(base) and all(abs(p - q) <= TOL for p, q in zip(x3, base))
    out["M3"] = run(family, {"A": shifted(s)}) == base
    both, alone_b = run(family, {"A": s, "B": b}), run(family, {"B": b})
    out["M4"] = len(both) == len(base) and all(
        abs(p - (q + r) / 2) <= TOL for p, q, r in zip(both, base, alone_b))
    return out


def paper_run(family: str, s, *, incremental: bool, step: Optional[Callable] = None) -> dict:
    """The paper engine over `s` in a temp dir: the concatenated bar equity
    path, the trade rows (without ids or stamps) and the final state."""
    if step is None:
        from adaptive_apex.testing.t1_paper import step_paper as step
    m = rs()
    with tempfile.TemporaryDirectory() as t:
        st, te = pathlib.Path(t) / "state.jsonl", pathlib.Path(t) / "tel.jsonl"
        kw = dict(strategy_id="S-F308", family=family, instrument="F308.US",
                  params=m.GRIDS[family][1], cost_side=COST_SIDE,
                  start_after=s[ADMIT_AT][0])
        if incremental:
            for k in range(ADMIT_AT + 1, len(s) + 1):
                step(st, te, series=s[:k], **kw)
        else:
            step(st, te, series=s, **kw)
        rows = [json.loads(l) for l in st.read_text(encoding="utf-8").splitlines() if l.strip()]
        tel = ([json.loads(l) for l in te.read_text(encoding="utf-8").splitlines() if l.strip()]
               if te.exists() else [])
    per_step = ("bar_equity", "bars_this_step", "trades_this_step")
    volatile = ("recorded_at", "telemetry_id", "step_id")
    return {"path": [list(x) for r in rows for x in (r.get("bar_equity") or [])],
            "trades": [{k: v for k, v in r.items() if k not in volatile}
                       for r in tel if r.get("shape") == "trade"],
            "final": {k: v for k, v in (rows[-1] if rows else {}).items() if k not in per_step}}


def paper_relations(family: str, s=None, *, step: Optional[Callable] = None) -> Dict[str, bool]:
    s = s if s is not None else series()["A"]
    base = paper_run(family, s, incremental=False, step=step)
    x2 = paper_run(family, scaled(s, 2.0), incremental=False, step=step)
    inc = paper_run(family, s, incremental=True, step=step)
    eq = lambda r: ([p[1] for p in r["path"]], len(r["trades"]))
    return {"P1": eq(base) == eq(x2),
            "P2": (base["path"], base["trades"], base["final"]) == (inc["path"], inc["trades"], inc["final"]),
            "trades": len(base["trades"])}


# ------------------------------------------------------------------- golden
def golden_reading() -> dict:
    """What the golden file pins: per CLOSE_ONLY family, the backtest
    returns' length, non-flat bars and exact digest; per paper family, the
    final equity (as hex), the trade count and the path digest."""
    fx = series()
    out = {"backtest": {}, "paper": {}}
    for f in CLOSE_ONLY:
        r = returns(f, {"A": fx["A"]})
        out["backtest"][f] = {"n": len(r), "trades": sum(1 for x in r if x != 0.0), "digest": digest(r)}
    for f in PAPER_FAMILIES:
        p = paper_run(f, fx["A"], incremental=False)
        out["paper"][f] = {"equity": float(p["final"].get("equity", 1.0)).hex(),
                           "trades": len(p["trades"]),
                           "path_digest": digest([x[1] for x in p["path"]])}
    return out


def golden_diff(pinned: dict, now: dict) -> List[str]:
    """One line per pinned output that moved, naming the family, the field
    and both values; [] when nothing moved."""
    out = []
    for engine in ("backtest", "paper"):
        a, b = pinned.get(engine, {}), now.get(engine, {})
        for f in sorted(set(a) | set(b)):
            if f not in b:
                out.append(f"{engine}/{f}: pinned but no longer produced")
            elif f not in a:
                out.append(f"{engine}/{f}: produced but not pinned")
            else:
                for k in sorted(set(a[f]) | set(b[f])):
                    if a[f].get(k) != b[f].get(k):
                        out.append(f"{engine}/{f}.{k}: pinned {a[f].get(k)!r}, now {b[f].get(k)!r}")
    return out
