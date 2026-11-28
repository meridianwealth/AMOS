"""The fabric's learning act — daily flags, boundary re-rulings (item 14
S2, 2026-09-18; audit edges P1, P2, P3, P5).

Called EVERY tick by `scripts/run_prospecting.py`. What it does each tick
and what it does only at a phase boundary is fixed here, so no runner can
apply a boundary re-ruling mid-phase:

EVERY TICK
  P5  decay flags — R-CL-26: an instrument whose strategy carries an OPEN
      decay lesson (the forward-feedback router's decay route, unresolved)
      is flagged; the (family x bucket) odds are re-folded with that
      member's weight at zero, so it pools nothing until cleared. The
      bucket CUT itself is not touched mid-phase (P-R33: membership is
      recomputed at boundaries); the flags ride a sidecar and the odds.

AT A BOUNDARY ONLY (phase_calendar.is_boundary; a first-ever tick is not one)
  P1  the return router — every strategy with a hand_off row and a
      MATURED paper record becomes a `MaturedOutcome` (contribution =
      mean paper daily net return over the maturation window; membership
      = its hand_off patch at weight 1); `route()` refuses one with no
      hand_off row and the refusal is COUNTED; `apply_at_boundary` shrinks
      the credits and they are appended to `router_credits.jsonl`.
      Maturation = 63 distinct paper periods AND >= 30 filled trades (the
      g3 seam's horizon and T-R3's floor), chosen a priori, UNRULED: the
      spec's "max(triple-penance horizon, family MinTRL forward count)"
      has no store carrying either leg, so both legs are set to the
      maturation date and the basis says so.
  P2  bucket vindication — from the simplicity-gate verdicts the creation
      loop records (`data/loop_state/simplicity_verdicts.jsonl`); an
      open-batch verdict is refused by the mechanism and the refusal is
      recorded, not skipped.
  P3  passing vindication — one step per phase on the stamp-class
      weights (`stamp_weights.json`, initialised at 1.0 per class the
      table carries), against the exploration slice's shadow arm; below
      N_FLOOR the ruled comparison DEFERS and the weights hold, recorded.
  P5' the bucket cut recomputed with the decayed set (P-R33's boundary
      act) from the presence store, and saved.

Nothing here alters a targeting table, an index or a verdict directly:
the credits, rates, weights and flags are records the allocator and the
spawner read on their own terms.

DETERMINISM: no clock; `on` and the previous tick date are threaded.
No randomness.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.prospecting import bucket_admission as ba
from adaptive_apex.prospecting.fabric_ledger import FabricEvent, FabricLedger
from adaptive_apex.prospecting.phase_calendar import (
    PHASE_BASIS, is_boundary, phase_of)
from adaptive_apex.prospecting.presence import fold_odds, load_records
from adaptive_apex.prospecting.return_router import (
    MaturedOutcome, ReturnRouter, RouterMisuse, bucket_vindication,
    passing_vindication_step)
from adaptive_apex.research.forward_feedback import ROUTE_DECAY
from adaptive_apex.testing.g3_resolution import (
    HORIZON_PERIODS, paper_daily_returns)
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

MATURED_FILLS = 30
MATURITY_BASIS = (f"matured = {HORIZON_PERIODS} distinct paper periods AND "
                  f">= {MATURED_FILLS} filled trades (the g3 seam's horizon "
                  "and T-R3's floor), chosen a priori, UNRULED; both "
                  "maturation legs set to the maturation date because no "
                  "store carries the triple-penance horizon or the family "
                  "MinTRL forward count")


def _jsonl(path) -> List[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def _num(v) -> Optional[float]:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v)


# ------------------------------------------------------------- P5 (daily)

def decayed_instruments(lessons: Sequence[Mapping],
                        registry: Sequence[Mapping]) -> Dict[str, List[str]]:
    """instrument -> open decay lesson ids. A lesson counts when its route
    is the router's decay route and it is not resolved."""
    inst_of = {r["strategy_id"]: r.get("instrument") for r in registry}
    out: Dict[str, List[str]] = {}
    for l in lessons:
        if l.get("resolved") or str(l.get("response_route", "")) != ROUTE_DECAY:
            continue
        inst = inst_of.get(l.get("strategy_id"))
        if inst:
            out.setdefault(str(inst), []).append(str(l.get("lesson_id")))
    return out


def refold_odds(records, cut, decayed: Mapping[str, list]) -> dict:
    """(family x bucket) odds with decayed members' weights at zero."""
    weights = dict(cut.membership_weight)
    for inst in decayed:
        if inst in weights:
            weights[inst] = 0.0
    bucket_of = {(r.family, r.instrument): cut.bucket_of[r.instrument]
                 for r in records if r.instrument in cut.bucket_of}
    odds = fold_odds(records, bucket_of=bucket_of, membership_weight=weights)
    return {"cut_version": cut.version, "cell_count": len(odds),
            "decay_zeroed": sorted(i for i in decayed if i in cut.bucket_of),
            "odds": {f"{k[0]}|{k[1]}": {
                "a": o.a, "b": o.b, "mean": round(o.a / (o.a + o.b), 4),
                "n_records": o.n_records, "basis": o.basis}
                for k, o in odds.items()}}


# ------------------------------------------------------------ P1 (boundary)

def matured_outcomes(*, telemetry: Sequence[Mapping], state: Sequence[Mapping],
                     handoffs: Mapping[str, str]) -> Tuple[List[MaturedOutcome], dict]:
    """One outcome per handed-off strategy whose paper record has matured."""
    fills: Dict[str, int] = {}
    ends: Dict[str, set] = {}
    for r in telemetry:
        sid = str(r.get("strategy_id"))
        if r.get("shape") == "trade" and r.get("fills"):
            # F102 (CL-348, 2026-10-22): FULL-UNIT fills — each fill's `qty`
            # of the deployed unit, 1.0 on every 0/1 fill, so a 0/1 count is
            # the count it always was. An averaged strategy's partial orders
            # are steps of one position; counted one each they reach 30 in
            # 49% of zero-edge worlds a year against 7% for the same paths'
            # round-trip equivalents (scripts/mc_f102_averaged_trading.py E4).
            fills[sid] = fills.get(sid, 0) + sum(
                float(f.get("qty", 1.0)) for f in r["fills"])
        elif r.get("shape") == "period":
            ends.setdefault(sid, set()).add(str(r.get("period_end")))
    out: List[MaturedOutcome] = []
    rep = {"matured": 0, "immature": 0, "immature_sample": {}}
    for sid, patch in sorted(handoffs.items()):
        n_periods, n_fills = len(ends.get(sid, ())), fills.get(sid, 0)
        rets = paper_daily_returns(state, sid)
        if n_periods < HORIZON_PERIODS or n_fills < MATURED_FILLS or len(rets) < HORIZON_PERIODS:
            rep["immature"] += 1
            if len(rep["immature_sample"]) < 5:
                rep["immature_sample"][sid] = (
                    f"{n_periods} periods, {n_fills:g} fills, {len(rets)} "
                    f"returns vs {HORIZON_PERIODS}/{MATURED_FILLS}")
            continue
        window = rets[:HORIZON_PERIODS]
        matured_on = window[-1][0]
        out.append(MaturedOutcome(
            strategy_id=sid,
            contribution=sum(x for _, x in window) / len(window),
            matured_on=matured_on,
            triple_penance_horizon_end=matured_on,
            min_trl_forward_end=matured_on,
            membership={patch: 1.0}))
        rep["matured"] += 1
    return out, rep


def route_and_apply(outcomes: Sequence[MaturedOutcome], entries, *,
                    boundary_on: str) -> Tuple[dict, dict]:
    router = ReturnRouter()
    rep = {"routed": 0, "refused": {}}
    for o in outcomes:
        try:
            router.route(o, entries)
            rep["routed"] += 1
        except RouterMisuse as exc:
            rep["refused"][o.strategy_id] = str(exc)[:160]
    credits = router.apply_at_boundary(boundary_on=boundary_on) if router.pending() else {}
    return rep, {p: {"raw": c.raw, "shrunk": c.shrunk,
                     "n_outcomes": c.n_outcomes, "basis": c.basis}
                 for p, c in credits.items()}


# ------------------------------------------------------------ P3 (boundary)

def stamp_classes(table_rows: Sequence[Mapping]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for r in table_rows:
        st = r.get("stamps") or {}
        key = f"{st.get('liquidity_tier', '?')}|{st.get('spread_tier', '?')}"
        out[key] = out.get(key, 0) + 1
    return out


def step_weights(weights: dict, *, classes: Mapping[str, int],
                 slice_report: Optional[Mapping]) -> Tuple[dict, dict]:
    """One P-R40 step per class, or a recorded deferral."""
    for c in classes:
        weights.setdefault(c, {"weight": 1.0, "initial": 1.0,
                               "phases_below_shadow": 0})
    arm = (slice_report or {}).get("arms") or {}
    table_yield = _num(arm.get("table_yield"))
    shadow_yield = _num(arm.get("shadow_yield"))
    n = _num(arm.get("table_attempts")) or 0
    floor = _num((slice_report or {}).get("n_floor")) or 384
    rep = {"stepped": 0, "deferred": None}
    if table_yield is None or shadow_yield is None or n < floor:
        rep["deferred"] = (f"exploration slice: table arm {n:.0f} attempts "
                           f"< N_FLOOR {floor:.0f} or yields unmeasured — the "
                           "ruled comparison DEFERS; weights hold")
        return weights, rep
    for c, w in weights.items():
        r = passing_vindication_step(
            current_weight=w["weight"], initial_weight=w["initial"],
            row_class_yield=table_yield, shadow_yield=shadow_yield,
            phases_below_shadow=w["phases_below_shadow"])
        w["phases_below_shadow"] = (w["phases_below_shadow"] + 1
                                    if table_yield < shadow_yield else 0)
        w["weight"] = r["weight"]
        w["drop_attention_level"] = r["drop_attention_level"]
        w["basis"] = r["basis"]
        rep["stepped"] += 1
    return weights, rep


# ------------------------------------------------------------------ the act

def run(repo, *, on: str, previous_on: Optional[str], ledger_path,
        table_rows: Sequence[Mapping]) -> dict:
    repo = Path(repo)
    out_dir = repo / "data" / "prospecting"
    rep: dict = {"on": on, "phase": phase_of(on),
                 "boundary": is_boundary(on, previous_on),
                 "previous_on": previous_on, "phase_basis": PHASE_BASIS}

    # ---- every tick: decay flags + odds refold (P5)
    lessons = _jsonl(repo / "data" / "forward" / "lessons.jsonl")
    # CL-395: a ruled-void id is not evidence (addendum 665 section 1): its
    # lessons flag no instrument and zero no odds; named in the flags file.
    from adaptive_apex.testing.forward_registry import read as _read_registry
    _view = _read_registry(repo)
    registry = _view.live
    decayed = decayed_instruments(lessons, registry)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(out_dir / "decay_flags.json", json.dumps(
        {"on": on, "flags": decayed, "void_excluded": _view.void_record(),
         "basis": "R-CL-26: open lessons on the router's decay route, "
                  "joined to the instrument through the tester registry; "
                  "cleared when the lesson resolves"}, indent=1, sort_keys=True), encoding="utf-8")
    rep["decay_flags"] = len(decayed)
    cut_path = out_dir / "bucket_cut_v1.json"
    try:
        records = load_records(out_dir / "presence_records.json")
        cut = ba.load(cut_path)
        odds = refold_odds(records, cut, decayed)
        odds["refolded_on"] = on
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(out_dir / "bucket_odds_v1.json", json.dumps(odds, indent=1, sort_keys=True), encoding="utf-8")
        rep["odds"] = {"cells": odds["cell_count"],
                       "decay_zeroed": odds["decay_zeroed"]}
    except Exception as exc:
        rep["odds"] = {"error": f"{type(exc).__name__}: {exc}"[:200]}
        records, cut = (), None

    if not rep["boundary"]:
        rep["boundary_acts"] = "none: not a phase boundary (recorded only)"
        return rep

    # ---- boundary: router credits (P1)
    entries = FabricLedger.read_all(ledger_path)
    handoffs = {e.strategy_id: e.patch_id for e in entries
                if e.event is FabricEvent.LOOK and e.stage == "hand_off"
                and e.strategy_id and e.patch_id}
    tel = _jsonl(repo / "data" / "tester" / "telemetry.jsonl")
    state = _jsonl(repo / "data" / "tester" / "t1_state.jsonl")
    outcomes, m_rep = matured_outcomes(telemetry=tel, state=state,
                                       handoffs=handoffs)
    r_rep, credits = route_and_apply(outcomes, entries, boundary_on=on)
    with open_append(out_dir / "router_credits.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"boundary_on": on, "credits": credits,
                             "routed": r_rep, "maturity": m_rep,
                             "basis": MATURITY_BASIS},
                            ensure_ascii=False) + "\n")
    rep["router"] = {"handoffs": len(handoffs), **m_rep, **r_rep,
                     "patches_credited": len(credits)}

    # ---- boundary: bucket vindication (P2)
    verdicts = _jsonl(repo / "data" / "loop_state" / "simplicity_verdicts.jsonl")
    try:
        vind = bucket_vindication(verdicts, boundary_on=on)
        rep["bucket_vindication"] = {k: dict(v) for k, v in vind.items()} \
            if vind else {"note": "no gate outcomes on record"}
    except Exception as exc:
        rep["bucket_vindication"] = {"refused": f"{type(exc).__name__}: {exc}"[:200]}

    # ---- boundary: passing vindication step (P3)
    wpath = out_dir / "stamp_weights.json"
    weights = json.loads(wpath.read_text(encoding="utf-8")) if wpath.exists() else {}
    slice_path = out_dir / "exploration_slice.json"
    slice_report = (json.loads(slice_path.read_text(encoding="utf-8"))
                    if slice_path.exists() else None)
    weights, w_rep = step_weights(weights, classes=stamp_classes(table_rows),
                                  slice_report=slice_report)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(wpath, json.dumps({"stepped_on": on, "weights": weights,
                                 "report": w_rep}, indent=1, sort_keys=True), encoding="utf-8")
    rep["stamp_weights"] = w_rep

    # ---- boundary: the cut recomputed with the decayed set (P-R33)
    if cut is not None and records:
        try:
            new_cut = ba.cut_buckets(records, version=f"ebkt-{on}", cut_on=on,
                                     decayed=set(decayed))
            ba.save(new_cut, cut_path)
            rep["bucket_cut"] = {"version": new_cut.version,
                                 "instruments": len(new_cut.bucket_of),
                                 "uncomparable": len(new_cut.uncomparable)}
        except Exception as exc:
            rep["bucket_cut"] = {"error": f"{type(exc).__name__}: {exc}"[:200]}
    return rep
