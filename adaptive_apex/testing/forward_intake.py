"""The forward intake — the tester's telemetry, in the decay monitor's form.

THE GAP, NAMED (R3; addendum 301 cut 1, built as item 14 S2, 2026-09-18).
The tester appends period, trade and state rows to `data/tester/` every
cycle. The decay monitor — the ONLY thing that routes a fade to its cause
(R-CL-12: first dial crossed names the cause) — reads
`data/forward/telemetry.jsonl`, which held ONE placeholder row. Nothing
converted one into the other, so the router had attributed one placeholder
in its life while 2,070 real period rows sat unread beside it. What the
system did in the gap's absence: learned nothing from any forward result.

THE MECHANISM. One intake row per admitted strategy per data day, derived
from the three tester stores, in the schema `decay_monitor.INTAKE_FIELDS`
demands — every field present, `null` where unmeasured, NEVER a stand-in
number and never a stand-in boolean:

  observed_cost_bps           mean over filled paper trades of explicit +
                              implicit shortfall (the same sum
                              `t2_live_run._paper_fills_bps` uses, so the
                              two agree); None with no fills
  observed_delay_bars         mean execution_delay_bars over filled trades
  observed_parameter_drift_steps  0.0 BY CONSTRUCTION — T0 froze the
                              params and the paper twin never re-fits; a
                              measured zero, stated as such
  observed_regime_lag_bars    None — no live regime-lag telemetry exists
  observed_drawdown           max peak-to-trough drawdown of the paper
                              equity path (t1_state), the quantity the
                              bad-luck dial is compared to
  regime_edge_faded           None (UNMEASURED) with its basis on the row:
                              the only producer would be the forward edge
                              map (v21 edge C4), unestimable below its floor
                              today. F50 / CL-1242 (2026-12-25): this field
                              was written False with the basis "False = no
                              evidence", and the router read that False as
                              an observed "not faded", so every fallen score
                              was attributed to decay by default (R4 (c): a
                              declared gap explains the absence of a
                              measurement, never its value)
  running_score_fell          DERIVED from declared scores by the same
                              rule `family_fade.member_trends` applies
                              (latest 5-period mean below the earliest by
                              more than the a-priori fall); a strategy
                              with fewer than 10 scored periods has NO
                              row emitted — a False there would be a
                              claim, and the router's decay arm reads it

A declared absence (13A `{"not_applicable": ...}`) or a pre-13A ambiguous
zero is EXCLUDED from every derivation and counted in the report; it is
never read as a score of zero, a fee of zero or a drawdown of zero.

Idempotent by `telemetry_id` = "T1|<strategy>|<period_end>", checked
against the intake file itself, so the monitor's own idempotence (keyed on
the same id in `processed.jsonl`) holds across cycles. Only each
strategy's LATEST period is emitted per sync: the history stays in the
tester's store where it already is, and a 2,000-row backlog is not
manufactured on first run.

DETERMINISM: no clock; every date rides on the rows. No randomness.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research.family_fade import member_trends
from adaptive_apex.research.forward_feedback import F28Profile
from adaptive_apex.research.held_book import latest_declared_scores
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append
from adaptive_apex.testing.leg_keys import belongs, is_leg  # F16 / CL-1058

SOURCE = "tester.T1"
KIND = "REAL"
MIN_SCORED_PERIODS_FOR_TREND = 10   # = 2 * member_trends' window (a priori)


def _num(v) -> Optional[float]:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v)


def max_drawdown(equity: Sequence[float]) -> Optional[float]:
    """Peak-to-trough fraction over an equity path; None below 2 points.

    F290 / CL-1235: a zero or negative equity point is the WORST outcome a
    path can have and is read as one. Only a MISSING value is dropped: a
    non-number, a bool, NaN or an infinity. The reading opens at the first
    positive point (a drawdown is a fraction of a positive peak, and points
    before one have no base) and runs over every numeric point after it, so
    a path to zero reads 1.0 and a path through negative equity reads above
    1.0, never capped: a loss beyond the capital must not read as a smaller
    one. A path with no positive point at all reads None (unmeasured), never
    0.0. The shipped reader kept only `e > 0` and so read [100, 0, 100] as
    0.0 and a total loss as a partial one (research/R-CL1235-...).
    """
    pts = [float(e) for e in equity
           if _num(e) is not None and math.isfinite(float(e))]
    if len(pts) < 2:
        return None
    first = next((i for i, e in enumerate(pts) if e > 0), None)
    if first is None:
        return None
    peak, worst = pts[first], 0.0
    for e in pts[first:]:
        peak = max(peak, e)
        worst = max(worst, (peak - e) / peak)
    return worst


def _partial_excess(trades: Sequence[Mapping], flat_side: float) -> float:
    """Mean over the costed orders of what a fixed per-order fee costs each
    ABOVE its full-size share, in bps of the order (F102, CL-348). The same
    orders `_cost_and_delay` averages: rows with fills and a numeric cost."""
    from adaptive_apex.testing.framework_deployment import partial_flat_excess_bps
    xs: List[float] = []
    for t in trades:
        if not t.get("fills"):
            continue
        sf = t.get("shortfall") or {}
        if not any(_num(sf.get(k)) is not None for k in ("explicit", "implicit")):
            continue
        q = float(sum(float(f.get("qty", 1.0)) for f in t["fills"]))
        xs.append(partial_flat_excess_bps(float(flat_side), q))
    return sum(xs) / len(xs) if xs else 0.0


def _deployed_flat_side(repo) -> Dict[str, float]:
    """sid -> the deployed size's flat per-order term, per side, in bps of the
    deployed unit (`dial_at_deployed.flat_round_trip_bps` / 2) — the term
    `_partial_excess` scales by order size (F102, CL-348)."""
    p = Path(repo) / "data" / "tester" / "t2_status.json"
    try:
        st = json.loads(p.read_text(encoding="utf-8")).get("status") or {}
    except (OSError, ValueError):
        return {}
    out: Dict[str, float] = {}
    for sid, row in st.items():
        d = ((row or {}).get("deployment") or {}).get("dial_at_deployed") or {}
        if d.get("flat_round_trip_bps") is not None:
            out[sid] = float(d["flat_round_trip_bps"]) / 2.0
    return out


def _cost_and_delay(trades: Sequence[Mapping]) -> Tuple[Optional[float],
                                                         Optional[float], int]:
    costs: List[float] = []
    delays: List[float] = []
    for t in trades:
        if not t.get("fills"):
            continue
        # DEFECT FOUND BY THE FIRST DRY RUN, KEPT AS A NOTE: venue fee +
        # explicit double-counted the paper charge (explicit IS the fee in
        # the pessimistic paper route: 5.51 + 5.51). The sum is the one
        # `t2_live_run._paper_fills_bps` uses — explicit + implicit, numbers
        # only; a declared absence contributes nothing, never zero.
        sf = t.get("shortfall") or {}
        parts = [x for x in (_num(sf.get("explicit")), _num(sf.get("implicit")))
                 if x is not None]
        if parts:
            costs.append(sum(parts))
        d = _num(t.get("execution_delay_bars"))
        if d is not None:
            delays.append(d)
    cost = sum(costs) / len(costs) if costs else None
    delay = sum(delays) / len(delays) if delays else None
    return cost, delay, len(costs)


def derive_intake_rows(*, period_rows: Sequence[Mapping],
                       trade_rows: Sequence[Mapping],
                       state_rows: Sequence[Mapping],
                       existing_ids: set,
                       restatement_bps: Optional[Mapping[str, float]] = None,
                       framework_from: Optional[str] = None,
                       restatement_flat_side: Optional[Mapping[str, float]] = None
                       ) -> Tuple[List[dict], dict]:
    """The rows to append, and the report of what was not emitted and why."""
    trends = member_trends(period_rows)
    scores = latest_declared_scores(period_rows)
    latest_end: Dict[str, str] = {}
    for r in period_rows:
        if r.get("shape") != "period":
            continue
        sid = r["strategy_id"]
        end = str(r.get("period_end", ""))
        if end > latest_end.get(sid, ""):
            latest_end[sid] = end
    out: List[dict] = []
    report = {"emitted": 0, "already_present": 0, "deferred": {},
              "declared_absences_excluded": 0}
    # F57 / CL-813 (R-F57-1 option (H), PROVISIONAL): only each leg's current
    # scoring series' trades and snapshots are read; filtered once, here.
    from adaptive_apex.testing.series_seam import on_current
    trade_rows = [r for r in on_current(trade_rows)
                  if r.get("shape") != "series_rebase"]
    state_rows = on_current(state_rows)
    for sid, end in sorted(latest_end.items()):
        tid = f"T1|{sid}|{end}"
        if tid in existing_ids:
            report["already_present"] += 1
            continue
        tr = trends.get(sid)
        if tr is None or tr.fell is None:
            why = (tr.excluded_reason if tr is not None else "no trend computed")
            report["deferred"][sid] = f"running_score_fell underivable: {why}"
            if scores.get(sid, (None, ""))[0] is None:
                report["declared_absences_excluded"] += 1
            continue
        # F16 / CL-1058: a multi-leg strategy's fills are written under its
        # leg keys (`t1_paper_run._step(strategy_id=key)`), so they are its own.
        trades = [t for t in trade_rows
                  if belongs(str(t.get("strategy_id", "")), sid)
                  and str(t.get("decided_on", "")) <= end]
        cost, delay, n_fills = _cost_and_delay(trades)
        # F02 (2026-10-12, CL-65 decision 3, addendum 665): T-R7's cost
        # channel is judged ALL-IN at the deployed size — each fill restated
        # by the deployed size's per-side flat and impact terms
        # (`testing/framework_deployment.restate`'s rule). Applied to a row
        # dated on or after the framework took effect; an earlier row keeps
        # the basis in force then. No deployment for the strategy = the cost
        # is UNMEASURED for this row, never the unrestated paper rate.
        restated_basis = None
        if (cost is not None and framework_from is not None
                and end >= framework_from):
            add = (restatement_bps or {}).get(sid)
            if add is None:
                cost = None
                restated_basis = ("UNMEASURED: no deployed-size cost for this "
                                  "strategy (decision 3 judges all-in at the "
                                  "deployed size)")
            else:
                cost = cost + float(add)
                restated_basis = (f"paper rate + {float(add):.4f}bps per fill, "
                                  "the deployed size's flat and impact share "
                                  "(addendum 665, decision 3)")
                # F102 (CL-348): a partial order of an averaged strategy pays
                # the flat fee in full, so in bps of its own size it pays
                # flat/q (`framework_deployment.partial_flat_excess_bps`). The
                # mean of the per-order excess is added; every 0/1 order's
                # excess is exactly zero, so nothing moves for them.
                flat = (restatement_flat_side or {}).get(sid)
                excess = _partial_excess(trades, flat) if flat is not None else 0.0
                if excess:
                    cost = cost + excess
                    restated_basis += (f"; + {excess:.4f}bps mean partial-order "
                                       "flat excess (F102, CL-348)")
        # F16 / CL-1058: rows are the strategy's by the one leg grammar
        # (`leg_keys`); this matched `sid|` only, never the written `sid::inst`.
        # A multi-leg strategy's drawdown is read on R-CL-26's combined path
        # (`forward_exposure.bar_path`), never an interleave of raw leg
        # equities; a bare-keyed strategy's rows are read exactly as before.
        own = [r for r in state_rows
               if belongs(str(r.get("strategy_id", "")), sid)
               and str(r.get("last_date", "")) <= end]
        if any(is_leg(str(r.get("strategy_id", ""))) for r in own):
            from adaptive_apex.testing.forward_exposure import bar_path
            eq = [e for _, e in bar_path(own, sid)]
        else:
            eq = [r["equity"] for r in own]
        dd = max_drawdown(eq)
        out.append({
            "telemetry_id": tid, "kind": KIND, "date": end,
            "strategy_id": sid,
            "observed_cost_bps": cost,
            "observed_delay_bars": delay,
            "observed_parameter_drift_steps": 0.0,
            "observed_regime_lag_bars": None,
            "observed_drawdown": dd,
            "regime_edge_faded": None,
            "running_score_fell": bool(tr.fell),
            "source": SOURCE,
            "basis": {
                "cost": (restated_basis or (
                         f"mean explicit + implicit shortfall over {n_fills} "
                         "filled paper trade(s), the sum "
                         "t2_live_run._paper_fills_bps uses"
                         if cost is not None else "no filled paper trades")),
                "parameter_drift": ("0.0 by construction: T0 froze the "
                                    "params; the paper twin never re-fits"),
                "regime_lag": "no live regime-lag telemetry exists",
                "drawdown": (f"max peak-to-trough over {len(eq)} paper "
                             "equity points" if dd is not None
                             else f"{len(eq)} equity point(s) < 2"),
                "regime_edge_faded": ("UNMEASURED (None): the forward edge "
                                      "map is the only producer and is "
                                      "unestimable below its floor; the "
                                      "regime alternative is not excluded "
                                      "(CL-1242)"),
                "running_score_fell": (f"member_trends: early {tr.earlier:.4f} "
                                       f"-> late {tr.latest:.4f}"),
            },
        })
        report["emitted"] += 1
    return out, report


def _jsonl(path) -> List[dict]:
    p = Path(path)
    if not p.exists():
        return []
    rows = []
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    return rows


def _deployed_restatement(repo: Path) -> Tuple[Dict[str, float], Optional[str]]:
    """Per strategy, the per-fill restatement the T2 station wrote this cycle
    (data/tester/t2_status.json `deployment.dial_at_deployed`), and the first
    day any capital-framework version took effect (None if none ever has)."""
    from adaptive_apex.testing.capital_framework import (
        CapitalFrameworkMisuse, _load_versions)
    try:
        first = min(str(v["effective_from"]) for v in _load_versions())
    except CapitalFrameworkMisuse:     # a blank framework restates nothing
        first = None
    p = repo / "data" / "tester" / "t2_status.json"
    out: Dict[str, float] = {}
    try:
        st = json.loads(p.read_text(encoding="utf-8")).get("status") or {}
    except (OSError, ValueError):
        st = {}
    for sid, row in st.items():
        d = ((row or {}).get("deployment") or {}).get("dial_at_deployed") or {}
        if d.get("per_fill_restatement_bps") is not None:
            out[sid] = float(d["per_fill_restatement_bps"])
    return out, first


def sync(repo, *, intake_path=None) -> dict:
    """Append this cycle's rows to the intake file. Returns the report."""
    repo = Path(repo)
    intake = Path(intake_path or repo / "data" / "forward" / "telemetry.jsonl")
    tel = _jsonl(repo / "data" / "tester" / "telemetry.jsonl")
    periods = [r for r in tel if r.get("shape") == "period"]
    # F57 / CL-813: the re-base markers travel with the trades, so a leg
    # re-based before its new series trades still retires the old trades.
    trades = [r for r in tel if r.get("shape") in ("trade", "series_rebase")]
    state = _jsonl(repo / "data" / "tester" / "t1_state.jsonl")
    existing = {r.get("telemetry_id") for r in _jsonl(intake)}
    restate, framework_from = _deployed_restatement(repo)
    rows, report = derive_intake_rows(period_rows=periods, trade_rows=trades,
                                      state_rows=state, existing_ids=existing,
                                      restatement_bps=restate,
                                      framework_from=framework_from,
                                      restatement_flat_side=_deployed_flat_side(repo))
    if rows:
        intake.parent.mkdir(parents=True, exist_ok=True)
        with open_append(intake, "a", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                fh.flush()  # F98 / CL-336: one write call per record
    report["intake_path"] = str(intake)
    return report


def profiles_from_passes(pass_rows: Sequence[Mapping]) -> Tuple[Dict[str, F28Profile], dict]:
    """F28 profiles from the creation loop's pass rows — the `f28` block the
    creation loop persists at judgement (item 14 S2; addendum 301 cut 4
    found NO profile was ever recorded). A row without the block yields no
    profile, and the monitor holds that strategy's telemetry with the
    reason; it never invents a dial."""
    profiles: Dict[str, F28Profile] = {}
    missing: List[str] = []
    for r in pass_rows:
        sid = r.get("strategy_id")
        f = r.get("f28")
        if not isinstance(f, Mapping):
            missing.append(str(sid))
            continue
        profiles[str(sid)] = F28Profile(
            cost_dial_bps=_num(f.get("cost_dial_bps")),
            delay_dial_bars=_num(f.get("delay_dial_bars")),
            parameter_dial_steps=_num(f.get("parameter_dial_steps")),
            regime_lag_dial_bars=_num(f.get("regime_lag_dial_bars")),
            bad_luck_dial_drawdown=_num(f.get("bad_luck_dial_drawdown")))
    return profiles, {"with_profile": len(profiles),
                      "without_f28_block": missing}
