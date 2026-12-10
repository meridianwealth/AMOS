"""THE REGIME-SIZING SHADOW RECORD: what the ruled-out candidates WOULD have done (F11 / CL-04).

RULED (R-CL04-1, Hussain, 2026-11-16, ledger note under addendum 1222): option A, meaning NO
regime-sizing multipliers yet (1.0 / 1.0 / 1.0). *"the candidates shadow-recorded beside each
held strategy's forward paper P&L, as CL-719's lateness check requires; re-asked after 2
dislocation episodes or when E1-E4 report."*

THE GAP, NAMED BEFORE THE BUILD (R3). Option A leaves the question open on forward evidence,
and nothing recorded that evidence. CL-719 found that late labels cannot be caught on
history alone, so a scheme must be checked against its OWN forward paper P&L before any
wiring. Without this module the re-ask could only be answered by another backtest, which is
the evidence the ruling declined to act on. Its trigger (2 dislocation episodes) was counted
nowhere.

WHAT THIS DOES.
- `measure(root, on)`: run once per tester cycle, in SHADOW.
  - For each live registry strategy with a T1 paper record, and each forward bar not yet
    recorded, it appends one row to `STORE_REL`. The row holds:
    - the paper's own daily return: the T1 equity ratio, net of the paper's own costs;
    - the regime label as of the previous bar, with that call's own `as_of_bar` and phase,
      so lateness is readable;
    - the two frozen candidates' multipliers, and the shadow returns they imply.
  - Nothing reads this store to decide.
- `dislocation_episodes(calls)`: the re-ask trigger. It counts maximal runs of consecutive
  live DISLOCATION calls.
- `lateness_summary(rows)`: CL-719's check, per strategy and for the book. It gives:
  - cumulative paper return against each shadow, and each one's max drawdown;
  - the shadow-minus-paper return over the `REBOUND_BARS` bars after each DISLOCATION
    episode ends.

THE CANDIDATES, FROZEN AT THE RULING (research/R-CL04-regime-sizing-multipliers.md 13.1):
- **C1_TIERS** (1.0 / 0.755 / 0.547): DERIVED FROM DATA. These are the pooled median daily
  vols of the held book's instruments on estimation-half bars per state (1.48 / 1.96 /
  2.71 %), as a ratio to calm; section 10 of the note, and the record
  `artifacts/mc_cl04_regime_sizing/run_20261116.json`.
- **Inverse vol, cap 1:**
  - `EWMA_LAMBDA` 0.94: PRIMARY SOURCE, RiskMetrics.
  - The cap of 1: the ruling's "normal in calm", plus Moreira & Muir 2017.
  - σ* is the instrument's median EWMA vol through the strategy's first T1 bar, so it never
    looks forward.
- **`REBOUND_BARS` 20:** E3's pre-registered window (note 13.4), after Daniel & Moskowitz
  2016.

STATED APPROXIMATION. The shadow scales the NET paper return, so it also scales the paper's
own entry and exit cost. On top of that, a change of multiplier on a bar the paper was held
into pays |Δm| × the class side cost. That is correct to first order, and every row says
so in `basis`.

WHAT IT NEVER DOES. It never sizes a position, never writes a T1 or live store, and never
reads the wall clock. `on` is the cycle's day.
"""
from __future__ import annotations

import json
import math
import os
import statistics
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

STORE_REL = "data/tester/regime_sizing_shadow.jsonl"
CALLS_REL = "data/loop_state/cross_asset_regime_calls.jsonl"
T1_REL = "data/tester/t1_state.jsonl"
REG_REL = "data/tester/registry.jsonl"

ON, OFF, DIS = "RISK_ON_TREND", "RISK_OFF_TREND", "HIGH_VOLATILITY_DISLOCATION"
C1_TIERS = {ON: 1.0, OFF: 0.755, DIS: 0.547}
EWMA_LAMBDA = 0.94
REBOUND_BARS = 20
RULING = "R-CL04-1"
BASIS = ("shadow = m(prev bar) x the T1 paper's own net daily return, plus |dm| x class side "
         "cost on a bar held into; scales the paper's own costs too (first-order)")


# ------------------------------------------------------------------ reads ----

def _rows(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    from adaptive_apex.governance import jsonl_rows
    return jsonl_rows.rows(path, strict=False)


def labels(calls: Iterable[Mapping]) -> Dict[str, Tuple[str, str]]:
    """{as_of_bar: (state, phase)}: the newest recorded call per bar (the record's order)."""
    out: Dict[str, Tuple[str, str]] = {}
    for c in calls:
        if c.get("as_of_bar") and c.get("declared_regime"):
            out[str(c["as_of_bar"])] = (str(c["declared_regime"]), str(c.get("phase") or ""))
    return dict(sorted(out.items()))


def label_asof(lab: Mapping[str, Tuple[str, str]], keys: Sequence[str], day: str):
    """The newest label dated at or before `day`: (as_of_bar, state, phase) or None."""
    import bisect
    i = bisect.bisect_right(keys, day) - 1
    if i < 0:
        return None
    k = keys[i]
    return (k,) + tuple(lab[k])


def dislocation_episodes(calls: Iterable[Mapping]) -> List[Tuple[str, str]]:
    """Maximal runs of consecutive LIVE calls declaring DISLOCATION: [(first, last)]."""
    live = labels([c for c in calls if c.get("phase") == "live"])
    out, start, prev = [], None, None
    for d, (s, _) in live.items():
        if s == DIS:
            start = start or d
            prev = d
        elif start:
            out.append((start, prev))
            start = None
    if start:
        out.append((start, prev))
    return out


def paper_returns(t1_rows: Iterable[Mapping], sid: str) -> List[Tuple[str, float, bool]]:
    """[(bar, net paper return, held into the bar)] from the T1 record, oldest first.
    Held-into is the previous step row's `held`."""
    eq: Dict[str, float] = {}
    held_into: Dict[str, bool] = {}
    prev_held = False
    for r in t1_rows:
        if r.get("strategy_id") != sid:
            continue
        for d, e in r.get("bar_equity") or []:
            eq[str(d)] = float(e)
            held_into.setdefault(str(d), prev_held)
        prev_held = bool(r.get("held"))
    days = sorted(eq)
    return [(d, eq[d] / eq[p] - 1.0 if eq[p] else 0.0, held_into.get(d, False))
            for p, d in zip(days, days[1:])]


def ewma_vols(series: Sequence[Tuple[str, float]], lam: float = EWMA_LAMBDA) -> Dict[str, float]:
    out, var, prev = {}, None, None
    for d, px in series:
        if prev:
            r = px / prev - 1.0
            var = r * r if var is None else lam * var + (1 - lam) * r * r
        if var is not None:
            out[str(d)] = math.sqrt(var)
        prev = px
    return out


def inv_vol_multiplier(vols: Mapping[str, float], first_bar: str, day: str) -> Optional[float]:
    """min(1, sigma*/sigma(day)), with sigma* the median vol through `first_bar`."""
    base = [v for d, v in vols.items() if d <= first_bar]
    v = vols.get(day)
    if not base or not v:
        return None
    return min(1.0, statistics.median(base) / v)


# ------------------------------------------------------------------- rows ----

def shadow_rows(sid: str, paper: Sequence[Tuple[str, float, bool]], lab, keys, vols,
                cost_side: float, done: set) -> List[dict]:
    out = []
    first = paper[0][0] if paper else None
    prev_c1 = prev_iv = None
    prev_day = None
    for day, ret, held in paper:
        if prev_day is None:
            prev_day = day
            continue
        la = label_asof(lab, keys, prev_day)
        m_c1 = C1_TIERS.get(la[1], 1.0) if la else 1.0
        m_iv = inv_vol_multiplier(vols, first, prev_day) if vols else None
        m_iv_eff = 1.0 if m_iv is None else m_iv
        c_c1 = abs(m_c1 - prev_c1) * cost_side if (held and prev_c1 is not None) else 0.0
        c_iv = abs(m_iv_eff - prev_iv) * cost_side if (held and prev_iv is not None) else 0.0
        if (sid, day) not in done:
            out.append({"strategy_id": sid, "bar": day, "paper_ret": ret, "held_into": held,
                        "label_bar": la[0] if la else None, "label": la[1] if la else None,
                        "label_phase": la[2] if la else None,
                        "m_c1": m_c1, "shadow_ret_c1": m_c1 * ret - c_c1,
                        "m_invvol": m_iv, "shadow_ret_invvol": m_iv_eff * ret - c_iv,
                        "ruling": RULING, "basis": BASIS})
        prev_c1, prev_iv, prev_day = m_c1, m_iv_eff, day
    return out


def measure(root: str, on: str, *, series_for=None, cost_for=None, write: bool = True,
            ds_bs: bool = True, frozen: Optional[Mapping] = None) -> dict:
    """One pass. Returns a summary for the tester cycle's row."""
    from adaptive_apex.governance.locked_append import append_line
    calls = _rows(os.path.join(root, CALLS_REL))
    lab = labels(calls)
    keys = list(lab)
    t1 = _rows(os.path.join(root, T1_REL))
    store = os.path.join(root, STORE_REL)
    done = {(r.get("strategy_id"), r.get("bar")) for r in _rows(store)}
    from adaptive_apex.testing.forward_registry import read as read_registry
    view = read_registry(root, path=os.path.join(root, REG_REL))
    summary: dict = {"on": on, "written": 0, "strategies": 0, "no_series": [],
                     "episodes": dislocation_episodes(calls)}
    new_rows: List[dict] = []
    for s in view.live:
        sid = s["strategy_id"]
        paper = [p for p in paper_returns(t1, sid) if p[0] <= on]
        if len(paper) < 2:
            continue
        summary["strategies"] += 1
        try:
            series = (series_for or _series_for)(root, s["instrument"])
        except Exception as exc:  # noqa: BLE001 — the candidate is recorded as unmeasured
            series = []
            summary["no_series"].append(f"{sid}: {type(exc).__name__}")
        cost = (cost_for or _cost_for)(s["instrument"])
        rows = shadow_rows(sid, paper, lab, keys, ewma_vols(series), cost, done)
        new_rows.extend(rows)
        for r in rows:
            if write:
                append_line(store, json.dumps(r, sort_keys=True))
            summary["written"] += 1
    summary["episode_count"] = len(summary["episodes"])
    late = lateness_summary(_rows(store) if write else new_rows, summary["episodes"])
    summary["book"] = late["book"]
    summary["rebound"] = late["rebound"]
    # ~~summary["reask_due"] = summary["episode_count"] >= 2~~ (2026-12-02, F11 / CL-04, A1:
    # it counted episodes from BEFORE the ruling too, and once a re-ask was answered it would
    # stay due for ever. It now counts from the ruling: `reask_state`.)
    due, since = reask_state(summary["episodes"])
    summary["reask_ruling"] = REASK_RULING
    summary["reask_since"] = since
    summary["reask_episodes"] = [list(e) for e in due]
    summary["reask_due"] = len(due) >= REASK_EPISODES
    if ds_bs:
        # F11 / CL-04 (R-CL04-1 re-ask, RULED 2026-12-10): D-S and B-S, by the regime
        # predictor, into their own store. A failure is recorded, never raised: it must
        # not cost the C1 / inverse-vol rows above.
        try:
            summary["ds_bs"] = measure_ds_bs(root, on, t1=t1, view=view, series_for=series_for,
                                             cost_for=cost_for, frozen=frozen, write=write)
        except Exception as exc:  # noqa: BLE001
            summary["ds_bs"] = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    return summary


# ------------------------------------------- D-S and B-S, by the regime predictor ----
#
# RULED (R-CL04-1 re-ask, Hussain "yes", 2026-12-10, relayed by amos-assistant; the
# recommendation is research/R-CL04-regime-sizing-multipliers.md section 19): sizing stays
# CONSTANT 1.0 / 1.0 / 1.0, and the two schemes step 4 could not decide go to the shadow
# record as the forward test. NOTHING HERE SIZES ANYTHING.
#
# - **B-S** (the estimator alone): m = t_s, the world-S tier of the single-asset causal
#   state s (`research/R-CL04-step1-break.py` `tiers_from`, world "S").
# - **D-S** (the predictor's composition): in a stressed state m = t_s + (1 - t_s) F_s(p),
#   F_s the empirical CDF of the monitor's MODEL fragility within s on the fit window; in
#   calm, and on any answer that is not MODEL, m = t_s (calm's tier is 1). The monitor's
#   RANK moves size, never its level.
#
# Every number is the gate's, frozen by `scripts/freeze_cl04_ds_bs.py` into
# `DS_BS_FROZEN` (tiers, CDFs and the decay monitor's parameter set fitted through
# 2019-12-31): DERIVED FROM DATA, the held book's 13 strategies in world S, record
# `artifacts/mc_cl1370_predictor_sizing/run_20261210.json`. The call itself is
# `regime_forecast.RegimePredictor` (FilteredLabelDetector + the frozen ExitMonitor,
# haircut 1.0: the raw rank is what D-S was scored on).
#
# STATED DIFFERENCE FROM THE GATE. `rho_proxy` is a cross-sectional covariate, so it is
# computed over the strategies this record holds (the registry's live ones), not over the
# gate's held book; the row says so in `basis`.

DS_BS_STORE_REL = "data/tester/regime_sizing_shadow_ds_bs.jsonl"
DS_BS_FROZEN = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "artifacts", "cl04_ds_bs_frozen", "frozen_20261210.json")
DS_BS_RULING = "R-CL04-1 re-ask, RULED 2026-12-10"
DS_BS_BASIS = ("m decided on the previous bar's predictor call on the strategy's own series; "
               "shadow = m x the T1 paper's net daily return - |dm| x class side cost on a bar "
               "held into; rho_proxy over this record's live strategies, not the gate's book")


def load_frozen(path: Optional[str] = None) -> dict:
    with open(path or DS_BS_FROZEN, encoding="utf-8") as fh:
        return json.load(fh)


def frozen_predictor(frozen: Mapping):
    """The regime predictor D-S and B-S are read from: the causal single-asset detector and the
    world-S decay monitor as frozen. No forecaster: neither scheme reads a distribution."""
    from adaptive_apex.runtime import regime_exit as RX
    from adaptive_apex.runtime import regime_forecast as RF
    from adaptive_apex.runtime.parameter_store import ParameterSet, ParameterStore
    ps = dict(frozen["monitor_set"])
    ps["stated_gaps"] = tuple(ps.get("stated_gaps") or ())
    store = ParameterStore()
    store.register(ParameterSet(**ps))
    return RF.RegimePredictor(detector=RF.FilteredLabelDetector(),
                              monitor=RX.ExitMonitor(store), haircut=1.0)


def bs_multiplier(state: Optional[str], frozen: Mapping) -> float:
    return float(frozen["tiers"].get(state, 1.0)) if state else 1.0


def ds_multiplier(state: Optional[str], p: Optional[float], basis: str, frozen: Mapping) -> float:
    import bisect
    t = bs_multiplier(state, frozen)
    if not state or state == frozen["calm"] or t >= 1.0:
        return 1.0
    cdf = frozen["cdf"].get(state)
    if basis != "MODEL" or p is None or not cdf:
        return t
    return t + (1.0 - t) * bisect.bisect_right(cdf, p) / len(cdf)


def predictor_signals(series_by_unit: Mapping[str, Sequence[Tuple[str, float]]],
                      wanted: Mapping[str, Iterable[str]], predictor) -> Dict[str, Dict[str, tuple]]:
    """{unit: {day: (state, fragility_raw, basis)}} for each wanted day, each the predictor's
    call on the unit's own series THROUGH that day (the window ends there: causal)."""
    from adaptive_apex.runtime import regime_estimator as RE
    from adaptive_apex.runtime import regime_exit as RX
    cov = RX.single_asset_covariates({u: list(s) for u, s in series_by_unit.items() if s})
    out: Dict[str, Dict[str, tuple]] = {}
    for u, series in series_by_unit.items():
        want = set(wanted.get(u) or ())
        window = [{"ts": d, "close": px} for d, px in series]
        lab = RE.filtered_labels(window) if want else {}
        seq = [d for d, _ in series if d in lab]
        at = {d: i for i, d in enumerate(seq)}
        got = {}
        for k, (d, _) in enumerate(series):
            if d not in want:
                continue
            i = at.get(d)
            prior = (cov.get((u, seq[i - RX.HORIZON_BARS]))
                     if i is not None and i >= RX.HORIZON_BARS else None)
            p = predictor.predict(computed_at=d, window=window[:k + 1], row=cov.get((u, d)),
                                  prior=prior)
            got[d] = (p.state, p.fragility_raw, p.fragility_basis)
        out[u] = got
    return out


def ds_bs_rows(sid: str, paper: Sequence[Tuple[str, float, bool]], sig: Mapping[str, tuple],
               frozen: Mapping, cost_side: float, done: set, version: str) -> List[dict]:
    out, prev_bs, prev_ds, prev_day = [], None, None, None
    keys = sorted(sig)
    for day, ret, held in paper:
        if prev_day is None:
            prev_day = day
            continue
        import bisect
        i = bisect.bisect_right(keys, prev_day) - 1
        sbar = keys[i] if i >= 0 else None
        state, p, basis = sig[sbar] if sbar else (None, None, "ABSENT")
        m_bs, m_ds = bs_multiplier(state, frozen), ds_multiplier(state, p, basis, frozen)
        c_bs = abs(m_bs - prev_bs) * cost_side if (held and prev_bs is not None) else 0.0
        c_ds = abs(m_ds - prev_ds) * cost_side if (held and prev_ds is not None) else 0.0
        if (sid, day) not in done:
            out.append({"strategy_id": sid, "bar": day, "paper_ret": ret, "held_into": held,
                        "s_label_bar": sbar, "s_label": state, "s_fragility": p,
                        "s_basis": basis, "m_bs": m_bs, "shadow_ret_bs": m_bs * ret - c_bs,
                        "m_ds": m_ds, "shadow_ret_ds": m_ds * ret - c_ds,
                        "predictor": version, "ruling": DS_BS_RULING, "basis": DS_BS_BASIS})
        prev_bs, prev_ds, prev_day = m_bs, m_ds, day
    return out


def measure_ds_bs(root: str, on: str, *, t1=None, view=None, series_for=None, cost_for=None,
                  frozen: Optional[Mapping] = None, write: bool = True) -> dict:
    """One D-S / B-S pass over the live strategies' T1 paper, into `DS_BS_STORE_REL`."""
    from adaptive_apex.governance.locked_append import append_line
    from adaptive_apex.runtime.regime_forecast import PREDICTOR_VERSION
    frozen = load_frozen() if frozen is None else frozen
    if t1 is None:
        t1 = _rows(os.path.join(root, T1_REL))
    if view is None:
        from adaptive_apex.testing.forward_registry import read as read_registry
        view = read_registry(root, path=os.path.join(root, REG_REL))
    store = os.path.join(root, DS_BS_STORE_REL)
    done = {(r.get("strategy_id"), r.get("bar")) for r in _rows(store)}
    summary: dict = {"on": on, "written": 0, "strategies": 0, "no_series": [],
                     "frozen": os.path.basename(DS_BS_FROZEN), "ruling": DS_BS_RULING}
    papers, series_by, costs = {}, {}, {}
    for s in view.live:
        sid = s["strategy_id"]
        paper = [p for p in paper_returns(t1, sid) if p[0] <= on]
        if len(paper) < 2:
            continue
        try:
            series = [(d, px) for d, px in (series_for or _series_for)(root, s["instrument"])
                      if d <= on]
        except Exception as exc:  # noqa: BLE001 — recorded as unmeasured, by name
            summary["no_series"].append(f"{sid}: {type(exc).__name__}")
            continue
        papers[sid], series_by[sid] = paper, series
        costs[sid] = (cost_for or _cost_for)(s["instrument"])
    # Only the calls a PENDING row reads: its own previous bar's, and the one before that
    # (the |dm| cost compares against the previous multiplier). A paper day reads the newest
    # series bar at or before it.
    import bisect
    wanted: Dict[str, set] = {}
    for sid, paper in papers.items():
        days = [d for d, _ in series_by[sid]]
        need = set()
        for j in range(1, len(paper)):
            if (sid, paper[j][0]) in done:
                continue
            for k in (j - 1, j - 2):
                if k >= 0:
                    i = bisect.bisect_right(days, paper[k][0]) - 1
                    if i >= 0:
                        need.add(days[i])
        wanted[sid] = need
    sigs = predictor_signals(series_by, wanted, frozen_predictor(frozen))
    for sid, paper in papers.items():
        summary["strategies"] += 1
        rows = ds_bs_rows(sid, paper, sigs.get(sid, {}), frozen, costs[sid], done,
                          PREDICTOR_VERSION)
        for r in rows:
            if write:
                append_line(store, json.dumps(r, sort_keys=True))
            summary["written"] += 1
    summary["book"] = ds_bs_summary(_rows(store))
    return summary


def ds_bs_summary(rows: Sequence[Mapping]) -> dict:
    """Cumulative return and max drawdown of the equal-weight book: paper, B-S and D-S."""
    days: Dict[str, Dict[str, List[float]]] = {}
    for r in rows:
        d = days.setdefault(r["bar"], {"paper": [], "bs": [], "ds": []})
        d["paper"].append(r["paper_ret"])
        d["bs"].append(r["shadow_ret_bs"])
        d["ds"].append(r["shadow_ret_ds"])
    order = sorted(days)
    return {k: _path([statistics.mean(days[d][k]) for d in order]) for k in ("paper", "bs", "ds")}


#: F11 / CL-04 (2026-12-02, session A1). The ruling whose re-ask this record counts toward, and
#: the date it was given or last re-ruled. R1, basis: PRIMARY SOURCE CITED. R-CL04-1, Hussain,
#: 2026-11-16, ledger note under addendum 1222: "re-asked after 2 dislocation episodes". The 2 is
#: his number. The date is moved ONLY by a later ruling of R-CL04-1, cited beside it, so an
#: answered re-ask stops being due.
REASK_RULING = "R-CL04-1"
REASK_SINCE = "2026-11-16"
REASK_EPISODES = 2


def reask_state(episodes, *, since: str = REASK_SINCE):
    """The DISLOCATION episodes that BEGAN after the ruling, and the ruling date. The re-ask is
    due when there are `REASK_EPISODES` of them. `rules.reask_due` raises it."""
    return [tuple(e) for e in episodes if str(e[0]) > since], since


def _series_for(root: str, instrument: str):
    from adaptive_apex.series import adjusted_source
    from adaptive_apex.testing.t0_parity import research_symbol
    sym = research_symbol(instrument)[0].replace("/", "-").replace(".", "_")
    src = adjusted_source.resolve(sym, os.path.join(root, "data", "cache"))
    return [(str(d), float(px)) for d, px in src.rows]


def _cost_for(instrument: str) -> float:
    from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS, asset_class_of
    cls = asset_class_of(instrument) or "equity"
    return SIDE_COST_BY_CLASS.get(cls, SIDE_COST_BY_CLASS["equity"])


# ------------------------------------------------------------ the check ----

def _path(rets: Sequence[float]) -> Tuple[float, float]:
    eq, peak, mdd = 1.0, 1.0, 0.0
    for r in rets:
        eq *= 1 + r
        peak = max(peak, eq)
        mdd = max(mdd, (peak - eq) / peak)
    return eq - 1.0, -mdd


def lateness_summary(rows: Sequence[Mapping], episodes: Sequence[Tuple[str, str]] = ()) -> dict:
    """CL-719's forward check, per strategy and for the equal-weight book."""
    by: Dict[str, List[Mapping]] = {}
    for r in sorted(rows, key=lambda r: (r["strategy_id"], r["bar"])):
        by.setdefault(r["strategy_id"], []).append(r)
    out: dict = {"strategies": {}, "book": {}, "rebound": []}
    for sid, rs in by.items():
        out["strategies"][sid] = {k: _path([r[f] for r in rs]) for k, f in
                                  (("paper", "paper_ret"), ("c1", "shadow_ret_c1"),
                                   ("invvol", "shadow_ret_invvol"))}
        out["strategies"][sid]["bars"] = len(rs)
    days: Dict[str, Dict[str, List[float]]] = {}
    for rs in by.values():
        for r in rs:
            d = days.setdefault(r["bar"], {"paper": [], "c1": [], "invvol": []})
            d["paper"].append(r["paper_ret"])
            d["c1"].append(r["shadow_ret_c1"])
            d["invvol"].append(r["shadow_ret_invvol"])
    order = sorted(days)
    for k in ("paper", "c1", "invvol"):
        out["book"][k] = _path([statistics.mean(days[d][k]) for d in order])
    for first, last in episodes:
        after = [d for d in order if d > last][:REBOUND_BARS]
        if after:
            out["rebound"].append({"episode": [first, last], "bars": len(after),
                                   "c1_minus_paper": sum(statistics.mean(days[d]["c1"]) -
                                                         statistics.mean(days[d]["paper"])
                                                         for d in after)})
    return out
