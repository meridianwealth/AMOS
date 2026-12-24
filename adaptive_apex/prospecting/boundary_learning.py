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
      *(Dated correction, 2026-12-11, F283 / CL-1134, CL-1401, PROVISIONAL
      R-CL1134-1: the proxy above no longer routes anything. Maturation is the
      design's max(triple-penance horizon, family MinTRL forward count), both
      legs RECORDED per strategy by `maturation_legs` (written whole to
      `maturation_legs.json` each boundary), the window fixed at hand-off and
      credited intention-to-treat; a strategy with a leg unrecorded gives no
      credit and its row says which leg and why (Q13). `matured_outcomes`
      still runs, as a SHADOW reported on the router row under
      `proxy_shadow`: it gates nothing and its outcomes are never routed.)*
      *(Dated correction, 2026-12-24, F283 / CL-1651, R-CL1651-1 RULED by
      Hussain, ledger addendum 2037: what routes is now D1. Each handed-off
      strategy credits from the first boundary two calendar months after its
      first paper period, at n_eff/(n_eff+q) x the mean of all its paper
      returns, RE-STATED at every boundary. The router row is marked
      `restated` and supersedes the group's earlier rows. The recorded-leg
      maturity (W0) is a SHADOW under `maturity.w0_shadow` and routes
      nothing.)*
  P2  bucket vindication — from the simplicity-gate verdicts the creation
      loop records (`data/loop_state/simplicity_verdicts.jsonl`); an
      open-batch verdict is refused by the mechanism and the refusal is
      recorded, not skipped. CL-1412: a verdict carries its batch id and
      its closure is read HERE from the KC4 pool (the writer hard-coded
      `batch_closed: False`, so every row would have been refused); the
      result is persisted on the boundary's `router_credits.jsonl` row.
  P3  passing vindication — one step per phase on the stamp-class
      weights (`stamp_weights.json`, initialised at 1.0 per class the
      table carries), against the exploration slice's shadow arm; below
      N_FLOOR the ruled comparison DEFERS and the weights hold, recorded.
      CL-1412: the arms are MEASURED here for the phase that ended
      (`vindication_arms.measure`, written into `exploration_slice.json`,
      which no code wrote), and each class's direction is comparator d's
      (PROVISIONAL R-CL1412-1).
  P3' the exploration slice re-derived for the next phase (F330 /
      CL-1435): `exploration_slice.build_slice`, after P3 read the frozen
      slice of the phase that ended; the arms are kept; a refusal is
      recorded and the file stands.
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
from adaptive_apex.prospecting import maturation_legs as _ml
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
                        registry: Sequence[Mapping],
                        resolutions: Sequence[Mapping] = ()
                        ) -> Dict[str, List[str]]:
    """instrument -> open decay lesson ids. A lesson counts when its route
    is the router's decay route and it is not resolved.

    F17 / CL-1211: "resolved" is read where the estate writes it. A lesson
    row is written `resolved: False` and never updated; it closes by a
    RESOLUTION event row in the same ledger or a row in
    `data/forward/lesson_resolutions.jsonl` (`resolutions` here), folded by
    `lesson_resolution.fold_closures`, the rule `forward_judge` reads. Before
    this, a flag raised once could never clear. The route filter is
    unchanged: a T-R14 score-fell lesson is NOT decay (CL-162)."""
    from adaptive_apex.testing.lesson_resolution import fold_closures
    inst_of = {r["strategy_id"]: r.get("instrument") for r in registry}
    out: Dict[str, List[str]] = {}
    for l in fold_closures(lessons, resolutions).values():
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


def recorded_outcomes(repo, *, handoffs: Mapping[str, str],
                      state: Sequence[Mapping], on: str
                      ) -> Tuple[List[MaturedOutcome], dict, Dict[str, dict]]:
    """F283 / CL-1134, CL-1401 (PROVISIONAL R-CL1134-1): one `MaturedOutcome`
    per handed-off strategy whose RECORDED legs have both passed, built with
    the legs' own end dates so `MaturedOutcome`'s guard is real. The report
    counts every state and samples the reasons; an UNRECORDED leg is named,
    never read as zero (Q13)."""
    from adaptive_apex.testing.forward_registry import read as _read_registry
    from adaptive_apex.testing.reentry import creation_rows_at
    repo = Path(repo)
    ls = repo / "data" / "loop_state"
    passes = creation_rows_at(repo)
    judged = [r for f in ("bg_passes.jsonl", "bg_failures.jsonl")
              for r in _jsonl(ls / f) if isinstance(r.get("performance"), Mapping)]
    live = {str(r.get("strategy_id")) for r in _read_registry(repo).live}
    by_sid: Dict[str, List[Mapping]] = {}       # one pass over the paper store
    for r in state:
        by_sid.setdefault(str(r.get("strategy_id")), []).append(r)
    rows, rep = _ml.record(handoffs=handoffs, pass_rows=passes, judged_rows=judged,
                           returns_of=lambda sid: (paper_daily_returns(by_sid[sid], sid)
                                                   if sid in by_sid else []),
                           live_ids=live, on=on)
    # F283 / CL-1651 (R-CL1651-1 RULED, addendum 2037): what routes is the
    # D1 read, a re-stated snapshot opened two calendar months after the
    # first paper period. The W0 legs' maturity above is a SHADOW, counted
    # under `w0_shadow` and routing nothing.
    out: List[MaturedOutcome] = []
    sample: Dict[str, str] = {}
    for sid, r in rows.items():
        d1 = r["d1"]
        if d1["state"] == _ml.D1_OPEN:
            out.append(MaturedOutcome(
                strategy_id=sid, contribution=d1["credit"], matured_on=on,
                triple_penance_horizon_end=r.get("triple_penance_end", ""),
                min_trl_forward_end=r.get("min_trl_forward_end", ""),
                membership={r["patch"]: 1.0}, restated=True,
                opens_on=d1["opens_on"]))
        elif d1["state"] != _ml.NO_PAPER and len(sample) < 5:
            sample[sid] = d1.get("reason", "")
    c, d = rep["counts"], rep["d1_counts"]
    return out, {"credited": d.get(_ml.D1_OPEN, 0), "not_yet_open": d.get(_ml.D1_NOT_YET, 0),
                 "no_paper_record": d.get(_ml.NO_PAPER, 0), "d1_counts": d,
                 "d1_basis": rep["d1_basis"], "not_yet_sample": sample,
                 "w0_shadow": {"matured": c.get(_ml.MATURED, 0),
                               "immature": c.get(_ml.IMMATURE, 0),
                               "unrecorded": c.get(_ml.UNRECORDED, 0),
                               "counts": c}}, rows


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
    # CL-1458 (S3-3): the group's record names its members (each one's whole
    # contribution and its membership strength), so a learner can train on
    # the group level and the stock level (`stock_credits`) apart.
    # CL-1651: a re-stated (D1) row says so, so a reader never sums it with
    # the group's earlier rows.
    return rep, {p: {"raw": c.raw, "shrunk": c.shrunk,
                     "n_outcomes": c.n_outcomes, "basis": c.basis,
                     "members": [dict(m) for m in c.members],
                     **({"restated": True} if c.restated else {})}
                 for p, c in credits.items()}


# ------------------------------------------------------------ P3 (boundary)

def stamp_classes(table_rows: Sequence[Mapping]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for r in table_rows:
        st = r.get("stamps") or {}
        key = f"{st.get('liquidity_tier', '?')}|{st.get('spread_tier', '?')}"
        out[key] = out.get(key, 0) + 1
    return out


def rederive_slice(repo: Path, out_dir: Path, on: str) -> dict:
    """The boundary's slice re-derivation (F330 / CL-1435): the ratified
    `exploration_slice.build_slice` over the live inputs, its working on the
    record; a refusal (an input missing, no stamped visit) is recorded and
    leaves the file as it was, never a guessed figure."""
    from adaptive_apex.prospecting.exploration_slice import build_slice
    repo, out_dir = Path(repo), Path(out_dir)
    try:
        got = build_slice(
            table_path=out_dir / "targeting_table.json",
            universe_yaml_path=repo / "config" / "instrument_universe.yaml",
            bg_progress_path=repo / "data" / "loop_state" / "bg_progress.jsonl",
            out_path=out_dir / "exploration_slice.json", as_of=on)
    except Exception as exc:                            # noqa: BLE001
        return {"refused": f"{type(exc).__name__}: {exc}"[:300]}
    return {"as_of": got["as_of"], "slice_fraction": got["slice_fraction"],
            "measured": got["measured"], "consumer": got["consumer"]}


def step_weights(weights: dict, *, classes: Mapping[str, int],
                 slice_report: Optional[Mapping]) -> Tuple[dict, dict]:
    """One P-R40 step per class, or a recorded deferral."""
    for c in classes:
        weights.setdefault(c, {"weight": 1.0, "initial": 1.0,
                               "phases_below_shadow": 0})
    arm = (slice_report or {}).get("arms") or {}
    if isinstance(arm.get("by_class"), Mapping) and isinstance(
            arm.get("shadow"), Mapping):
        return _step_by_class(weights, arm=arm, slice_report=slice_report)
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


#: F331 / CL-1412, PROVISIONAL R-CL1412-1: a class's direction is decided by
#: comparator d (ruled for the shadow challenge, ledger note 13089836) over
#: the two arms' pass counts, both sides' priors centred on the arms' pooled
#: rate; below the bar either way the class HOLDS (no step). The raw-yield
#: sign the step used before stepped on any difference, however few passes.
VINDICATION_BASIS = (
    "R-CL1412-1, PROVISIONAL: class direction by comparator d "
    "(focus_allocator.d_probability, bar D_PROB, prior N0 D_PRIOR_ATTEMPTS "
    "centred on the two arms' pooled rate, floor D_CLASS_RATE_FLOOR — the "
    "ruled constants of 13089836); undecided -> hold, no step")


def _step_by_class(weights: dict, *, arm: Mapping,
                   slice_report: Optional[Mapping]) -> Tuple[dict, dict]:
    """One P-R40 step per class from MEASURED arms (CL-1412): the pooled
    table arm must reach N_FLOOR (the ratified slice's refusal, unchanged);
    then each class against the shadow arm by comparator d."""
    from adaptive_apex.prospecting.focus_allocator import (
        D_PROB, d_probability)
    floor = _num((slice_report or {}).get("n_floor")) or 384
    table, shadow = arm.get("table") or {}, arm["shadow"]
    n_table = int(table.get("attempts") or 0)
    s_p, s_n = int(shadow.get("passes") or 0), int(shadow.get("attempts") or 0)
    rep: dict = {"stepped": 0, "held": 0, "deferred": None,
                 "arms_phase": arm.get("phase"), "basis": VINDICATION_BASIS,
                 "classes": {}}
    if n_table < floor or s_n < 1:
        rep["deferred"] = (
            f"exploration slice: table arm {n_table} answered attempts "
            f"(N_FLOOR {floor:.0f}), shadow arm {s_n} — MEASURED "
            f"({arm.get('phase')}); the ruled comparison DEFERS; weights hold")
        return weights, rep
    pooled = ((int(table.get("passes") or 0) + s_p) / (n_table + s_n))
    by_class = arm["by_class"]
    for c, w in weights.items():
        m = by_class.get(c) or {}
        k_p, k_n = int(m.get("passes") or 0), int(m.get("attempts") or 0)
        if k_n < 1:
            rep["classes"][c] = "no table attempt in the phase: holds"
            rep["held"] += 1
            continue
        p_below = d_probability(s_p, s_n, pooled, k_p, k_n, pooled)
        p_above = d_probability(k_p, k_n, pooled, s_p, s_n, pooled)
        line = (f"{k_p}/{k_n} vs shadow {s_p}/{s_n}: P(shadow > class) "
                f"{p_below:.3f}, P(class > shadow) {p_above:.3f}, bar {D_PROB}")
        if p_below < D_PROB and p_above < D_PROB:
            rep["classes"][c] = line + ": undecided, holds"
            rep["held"] += 1
            continue
        k_yield, s_yield = k_p / k_n, s_p / s_n
        if p_below >= D_PROB:      # the step's sign must follow d's call
            k_yield = min(k_yield, s_yield - 1e-12)
        else:
            k_yield = max(k_yield, s_yield + 1e-12)
        r = passing_vindication_step(
            current_weight=w["weight"], initial_weight=w["initial"],
            row_class_yield=k_yield, shadow_yield=s_yield,
            phases_below_shadow=w["phases_below_shadow"])
        w["phases_below_shadow"] = (w["phases_below_shadow"] + 1
                                    if p_below >= D_PROB else 0)
        w["weight"] = r["weight"]
        w["drop_attention_level"] = r["drop_attention_level"]
        w["basis"] = r["basis"] + "; " + line
        rep["classes"][c] = line + (": BELOW" if p_below >= D_PROB else ": ABOVE")
        rep["stepped"] += 1
    return weights, rep


def _closed_verdicts(repo: Path, verdicts: Sequence[Mapping]
                     ) -> Tuple[List[dict], dict]:
    """P-R39's timing clause, resolved at the boundary (CL-1412): a verdict's
    batch is CLOSED when the KC4 pool holds its answer (the held-out batch
    `batch_id` is resolved). The creation loop cannot know that when it
    writes the verdict, so it records the batch and not a closure. An open
    or unplaceable batch is refused, named and counted — it never enters the
    rate."""
    from adaptive_apex.research.trial_registry import read as _read_pool
    try:
        resolved = {t.trial_id for t in _read_pool(
            repo / "data" / "trials" / "kc4_pool.jsonl") if t.is_resolved}
    except Exception as exc:                            # noqa: BLE001
        return [], {"pool_unreadable": f"{type(exc).__name__}: {exc}"[:160]}
    closed, refused = [], {}
    for v in verdicts:
        b = v.get("batch_id")
        if not b:
            refused[str(v.get("strategy_id"))] = (
                "no batch_id: written before CL-1412 with batch_closed "
                f"{v.get('batch_closed')!r}, closure cannot be read")
        elif b not in resolved:
            refused[str(v.get("strategy_id"))] = (
                f"{b} is OPEN in the KC4 pool: P-R39 reads no current "
                "held-out result")
        else:
            closed.append({**v, "batch_closed": True,
                           "matured_on": v.get("matured_on") or v.get("on", "")})
    return closed, {"closed": len(closed), "refused": refused}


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
    # F17 / CL-1211: the second closing store, so a resolved lesson clears
    resolutions = _jsonl(repo / "data" / "forward" / "lesson_resolutions.jsonl")
    decayed = decayed_instruments(lessons, registry, resolutions)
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

    # ---- every tick: the cutover comparison of the last CLOSED phase (F336 /
    # CL-1416 G3). It reads until the phase settles, so it runs on the ticks
    # after a boundary too; it writes the table's flip only on a FINAL CUTOVER
    # (the pre-registration's own act), once, and never undoes a rollback.
    try:
        from adaptive_apex.prospecting import cutover_comparison as _cc
        rep["cutover"] = _cc.tick(repo, on=on,
                                  table_path=out_dir / "targeting_table.json")
    except Exception as exc:                                # noqa: BLE001
        rep["cutover"] = {"error": f"{type(exc).__name__}: {exc}"[:200]}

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
    # F283 / CL-1134, CL-1401 (PROVISIONAL R-CL1134-1): the 63/30 proxy is a
    # SHADOW only; what routes is the recorded-leg maturity.
    _, proxy_rep = matured_outcomes(telemetry=tel, state=state, handoffs=handoffs)
    outcomes, m_rep, leg_rows = recorded_outcomes(repo, handoffs=handoffs,
                                                  state=state, on=on)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(out_dir / "maturation_legs.json", json.dumps(
        {"on": on, "basis": _ml.BASIS, "counts": m_rep["w0_shadow"]["counts"],
         "d1_basis": m_rep["d1_basis"], "d1_counts": m_rep["d1_counts"],
         "strategies": leg_rows}, indent=1, sort_keys=True), encoding="utf-8")
    r_rep, credits = route_and_apply(outcomes, entries, boundary_on=on)
    m_rep = {**m_rep, "proxy_shadow": proxy_rep}
    rep["router"] = {"handoffs": len(handoffs), **m_rep, **r_rep,
                     "patches_credited": len(credits)}

    # ---- boundary: bucket vindication (P2). CL-1412: closure is read here
    # from the pool, an open batch is refused per row, and the result is
    # PERSISTED on the boundary's router row (it was printed only).
    vpath = repo / "data" / "loop_state" / "simplicity_verdicts.jsonl"
    verdicts = _jsonl(vpath)
    closed, closure = _closed_verdicts(repo, verdicts)
    try:
        vind = bucket_vindication(closed, boundary_on=on)
        rep["bucket_vindication"] = {k: dict(v) for k, v in vind.items()} \
            if vind else {"note": (
                "no closed-batch simplicity verdict: " + (
                    f"{len(verdicts)} verdict(s), {len(closure.get('refused', {}))} "
                    "refused as open or unplaceable" if verdicts else
                    "the store holds none — the creation loop spawns singles "
                    "first (R-CL-27) and writes a verdict only for a judged "
                    "multi with member series"))}
    except Exception as exc:
        rep["bucket_vindication"] = {"refused": f"{type(exc).__name__}: {exc}"[:200]}
    rep["bucket_vindication_closure"] = closure
    with open_append(out_dir / "router_credits.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"boundary_on": on, "credits": credits,
                             # Hussain 2026-12-11: the stock's own record beside
                             # the group's (`credits`), never split between them
                             "stock_credits": _ml.stock_credits(leg_rows),
                             "credit_basis": _ml.CREDIT_SPLIT_BASIS,
                             "routed": r_rep, "maturity": m_rep,
                             "basis": _ml.BASIS,
                             "bucket_vindication": rep["bucket_vindication"],
                             "bucket_vindication_closure": closure},
                            ensure_ascii=False) + "\n")

    # ---- boundary: passing vindication step (P3)
    wpath = out_dir / "stamp_weights.json"
    weights = json.loads(wpath.read_text(encoding="utf-8")) if wpath.exists() else {}
    slice_path = out_dir / "exploration_slice.json"
    # CL-1412: the arms the step reads, MEASURED for the phase that just
    # ended and written into the slice report (no code wrote them before).
    if previous_on:
        from adaptive_apex.prospecting import vindication_arms as _va
        from adaptive_apex.prospecting.phase_calendar import phase_started_on
        try:
            _va.write_arms(slice_path, _va.measure(
                repo=repo, phase_start=phase_started_on(previous_on),
                phase_end=previous_on, ledger_entries=entries,
                table_rows=table_rows), on=on)
        except Exception as exc:                        # noqa: BLE001
            rep["arms_error"] = f"{type(exc).__name__}: {exc}"[:200]
    slice_report = (json.loads(slice_path.read_text(encoding="utf-8"))
                    if slice_path.exists() else None)
    weights, w_rep = step_weights(weights, classes=stamp_classes(table_rows),
                                  slice_report=slice_report)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(wpath, json.dumps({"stepped_on": on, "weights": weights,
                                 "report": w_rep}, indent=1, sort_keys=True), encoding="utf-8")
    rep["stamp_weights"] = w_rep

    # ---- boundary: the exploration slice re-derived for the NEXT phase
    # (F330 / CL-1435). The ratified formula says "frozen within a phase,
    # re-derived at each boundary", and nothing called it: the file read
    # 2026-09-04 for good. Run AFTER the step above read the frozen slice of
    # the phase that ended; keeps the arms CL-1412 wrote (A13, agreed).
    rep["exploration_slice"] = rederive_slice(repo, out_dir, on)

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
