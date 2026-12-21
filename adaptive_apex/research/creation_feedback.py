"""The creation loop's learning edges, as functions the standing loop calls
(item 14 S2, 2026-09-18; audit edges C1, C3, C4, C5, C8, C9, C10, C11,
C12, C13 of `scripts/mc_learning_wire_audit.py`).

WHAT THIS MODULE IS. Every ruled feedback edge in the creation spec
(v21 `edges:` rows; v24 R-CL-28/29/30) had its mechanism built and
UNCALLED by `scripts/loop_background.py`. This module is the seam between
the two: it loads what the edges need from the stores ONCE per process,
calls the ruled mechanism, and hands the loop a record to carry — never
a decision. Hussain's rule for these wires: BUILD AND WIRE
UNCONDITIONALLY; "could anything have come in?" is the nightly checker's
question, not the wire's.

THE ONE RULE EVERY FUNCTION HERE OBEYS (v21 line 19): forward feedback
changes budgets, priors and the held book — never a stored recipe, and
never a gate. Nothing returned here reaches a verdict. Where the spec
says "re-rule", the re-ruling is COMPUTED and RECORDED with its basis;
applying it is a governance act (v21 line 23: every phase-level
re-ruling is logged as a trial), which this module does not take.

Thresholds introduced here are a priori, labelled UNRULED on the record
they appear on, and gate nothing:
  MIN_OBS_REGIME_CELL = 30   (C4: the CLT rule of thumb, MIN_TRADES' basis)
  TIER_MIN_FORWARD    = 30   (C5: v21 names it "unmeasured, ruling";
                              RULED 2026-10-13, addendum 702: 30 TRIES per tier)
  TIER_SHRINKAGE      = 0.5  (C5: "shrunk toward the opening prior")

DETERMINISM: no clock anywhere; dates are threaded. No randomness except
the simplicity gate's seeded bootstrap, seeded by the caller's constant.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research.data_gate import evaluate
from adaptive_apex.research.edge_map import EdgeMapMisuse, estimate
from adaptive_apex.research.family_fade import whole_family_fade
from adaptive_apex.research.forward_feedback import (
    ForwardFeedbackRefused, RunningScoreLedger)
from adaptive_apex.research.simplicity_gate import (
    SimplicityGateMisuse, SimplicityVerdict, run_simplicity_gate)
from adaptive_apex.research.spawn_priors import (
    SpawnPriorMisuse, family_bar_prior)
from adaptive_apex.research.tier_budget import (
    TierBudgetMisuse, opening_split, re_rule)
from adaptive_apex.testing.g3_resolution import (
    paper_daily_returns, shortfalls_by_family)
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

MIN_OBS_REGIME_CELL = 30
MIN_OBS_BASIS = ("30 per regime cell, chosen a priori (the CLT rule of thumb, "
                 "the same basis as MIN_TRADES), UNRULED; v21 lists the "
                 "floor among its unmeasured numbers")
TIER_MIN_FORWARD = 30
#: R-CL14-FLOOR, RULED by Hussain 2026-10-13 (ledger addendum 702, "yes";
#: research/R-CL14-TIER-FLOOR.md): the floor counts TRIES per tier, never
#: survivors - a tier with tries and no survivors has measured a low rate.
#: The old basis read "30 forward strategies ... chosen a priori, UNRULED",
#: which named the wrong unit: `tier_counts` always counted attempts.
TIER_MIN_BASIS = ("30 TRIES (pilot or judged attempts) per tier before "
                  "re-ruling, RULED by Hussain 2026-10-13 as R-CL14-FLOOR "
                  "(ledger addendum 702); the re-ruling is RECORDED, never "
                  "applied by this loop")
TIER_SHRINKAGE = 0.5
TIER_SHRINK_BASIS = ("0.5 toward the opening prior, chosen a priori, UNRULED "
                     "(v21: 'SHRUNK toward the opening prior')")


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


# ----------------------------------------------------------------- C3 fade

def family_fade_report(repo) -> dict:
    """Running scores grouped by family; whole-family fade reported per
    family (report only — the route to convention re-validation is the
    forward-feedback router's, not this loop's).

    `L12 CR-FORWARD-EXPOSURE` (2026-10-07, CL-63): `member_trends` now reads
    one row per PERIOD and refuses to read a fade from a member whose
    engine is faulted now; that count is reported beside the absences, so
    a family that "did not trade" because its engines were down is visible
    as such rather than as a quiet family."""
    repo = Path(repo)
    periods = [r for r in _jsonl(repo / "data/tester/telemetry.jsonl")
               if r.get("shape") == "period"]
    # CL-395: a ruled-void id is not evidence (addendum 665 section 1); its
    # periods teach no family fade — `whole_family_fade` skips an unmapped id
    from adaptive_apex.testing.forward_registry import live_rows
    family_of = {r["strategy_id"]: r.get("family", "?")
                 for r in live_rows(repo)}
    fades = whole_family_fade(periods, family_of)
    return {fam: {"whole_family_fade": f.whole_family_fade,
                  "scored": f.scored, "fell": f.fell,
                  "excluded_absent": f.excluded_absent,
                  "excluded_ambiguous_zero": f.excluded_ambiguous_zero,
                  "excluded_engine_fault": f.excluded_engine_fault,
                  "basis": f.basis}
            for fam, f in sorted(fades.items())}


# -------------------------------------------------------- C4 regime weights

def marked(label) -> tuple:
    """(label, 'FILTERED'). DEFECT FOUND BY THE FIRST PROBE, KEPT AS A NOTE:
    `runtime.regime_estimator.filtered_labels` already returns its values
    MARKED — ('LOW_VOLATILITY_RANGE', 'FILTERED') — and a blind re-marking
    nested the tuple, which the edge map and the data gate both refuse by
    name. A marked label passes through; a bare one is marked."""
    if isinstance(label, tuple) and len(label) == 2 and label[1] == "FILTERED":
        return label
    return (str(label), "FILTERED")


def regime_returns_from(labels: Mapping[str, object],
                        dated: Sequence[Tuple[str, float]]) -> dict:
    """{(label, 'FILTERED'): [returns]} — the map's required key form,
    from the loop's {date: label} and its dated returns."""
    out: Dict[tuple, List[float]] = {}
    for d, r in dated:
        lab = labels.get(d)
        if lab is None:
            continue
        out.setdefault(marked(lab), []).append(float(r))
    return out


def regime_weights(regime_returns: Mapping, *, window_kind: str) -> dict:
    """F20.regime_weight_values — recorded, not acted on (v21 line 54)."""
    if not regime_returns:
        return {"window_kind": window_kind, "weights": {}, "cells": {},
                "note": "no labelled returns"}
    try:
        est = estimate(regime_returns=regime_returns, window_kind=window_kind,
                       minimum_observations=MIN_OBS_REGIME_CELL,
                       minimum_observations_provenance=MIN_OBS_BASIS)
    except EdgeMapMisuse as exc:
        return {"window_kind": window_kind, "weights": {}, "cells": {},
                "note": f"refused: {exc}"[:200]}
    return {"window_kind": window_kind, "weights": dict(est.weights),
            "cells": {c.label: {"observations": c.observations,
                                "edge_probability": c.edge_probability,
                                "reason": c.reason} for c in est.cells},
            "basis": MIN_OBS_BASIS, "use": "F20: recorded, not acted on"}


def forward_regime_weights(repo, *, label_fn, series_fn) -> dict:
    """Per admitted strategy: the edge map re-estimated from FORWARD data
    only — paper daily returns (t1_state) joined to the filtered labels of
    the instrument's own series. `label_fn(series)` and
    `series_fn(instrument)` are the loop's own, threaded in so this module
    owns no vendor access."""
    repo = Path(repo)
    state = _jsonl(repo / "data/tester/t1_state.jsonl")
    out = {}
    # CL-395: a ruled-void id's paper returns re-estimate no edge map
    from adaptive_apex.testing.forward_registry import live_rows
    for s in live_rows(repo):
        sid, inst = s["strategy_id"], s.get("instrument")
        rets = paper_daily_returns(state, sid)
        if not rets:
            out[sid] = {"window_kind": "forward", "weights": {},
                        "note": "no paper returns yet"}
            continue
        try:
            series = series_fn(inst)
            labels = label_fn(series) if series else {}
        except Exception as exc:                 # a missing series is a fact
            out[sid] = {"window_kind": "forward", "weights": {},
                        "note": f"labels unavailable: {type(exc).__name__}: {exc}"[:160]}
            continue
        out[sid] = regime_weights(regime_returns_from(labels, rets),
                                  window_kind="forward")
        out[sid]["paper_returns"] = len(rets)
        joined = sum(1 for d, _ in rets if d in labels)
        if not joined and labels:
            last = max(labels)
            out[sid]["note"] = (f"no paper date joins a label: labels end "
                                f"{last}, paper returns run {rets[0][0]}.."
                                f"{rets[-1][0]} — the adjusted-close cache "
                                "the labels are fitted on lags the paper "
                                "twin (a data-route gap, filed)")
    return out


# ------------------------------------------------------------ C5 tier budget

ATTEMPT_PREFIXES = ("pilot:", "judged:")


def tier_counts(progress_rows: Sequence[Mapping]) -> Tuple[dict, dict, int]:
    """spawned / survived per tier from progress rows that CARRY a tier
    (rows written before the field existed are counted as untiered, never
    guessed)."""
    spawned = {t: 0 for t in opening_split()}
    survived = {t: 0 for t in opening_split()}
    untiered = 0
    from adaptive_apex.research.cost_relook import is_relook_row
    for r in progress_rows:
        tier = r.get("tier")
        outcome = str(r.get("outcome", ""))
        if not outcome.startswith(ATTEMPT_PREFIXES):
            continue
        if is_relook_row(r):
            # F10 / CL-802 (pins 7, 8): a relook re-asks a parked cell's SAME
            # window; it is not a second spawn of the tier
            continue
        if tier not in spawned:
            untiered += 1
            continue
        spawned[tier] += 1
        if "FINAL PASS" in outcome:
            survived[tier] += 1
    return spawned, survived, untiered


def tier_rerule(progress_rows: Sequence[Mapping]) -> dict:
    """The re-ruling as v21 R-CL-14 defines it — from survival counts alone,
    shrunk to the prior, refused whole when any tier is below the floor.
    RECORDED; the split the loop runs on is unchanged."""
    spawned, survived, untiered = tier_counts(progress_rows)
    rec = {"opening_split": opening_split(), "spawned": spawned,
           "survived": survived, "rows_without_tier": untiered,
           "floor": TIER_MIN_FORWARD, "floor_basis": TIER_MIN_BASIS}
    try:
        rr = re_rule(spawned=spawned, survived=survived,
                     minimum_forward_count=TIER_MIN_FORWARD,
                     minimum_forward_count_provenance=TIER_MIN_BASIS,
                     shrinkage_weight=TIER_SHRINKAGE,
                     shrinkage_weight_provenance=TIER_SHRINK_BASIS)
        rec["re_ruled_split"] = dict(rr.split)
        rec["survival_rates"] = dict(rr.survival_rates)
        rec["basis"] = rr.basis
        rec["applied"] = False
        rec["note"] = ("computed and recorded; applying a split is a "
                       "governance act logged as a KC4 trial (v21 line 23) "
                       "and item 9's ground")
    except TierBudgetMisuse as exc:
        rec["refused"] = str(exc)[:300]
    return rec


# ------------------------------------------------------- C8 pilot minimums

def min_trades_for(family: str, g3_record_rows: Sequence[Mapping], *,
                   base: int, base_basis: str) -> Tuple[int, str]:
    """The pilot's minimum trade count for a family, with a provenance that
    NAMES the retention evidence (g3 resolutions) bearing on it. The number
    does not move here: v21 line 24 rules every threshold BEFORE the batch
    that uses it, and a threshold that moved on the sweep's own results
    would be an adaptive trial. This wire feeds the ruling; it is not one."""
    by = shortfalls_by_family(g3_record_rows)
    ev = by.get(family)
    if not ev or not ev["n_scored"]:
        note = (f"retention evidence for {family}: none scored yet "
                f"({(ev or {}).get('n_unscored', 0)} unscored resolution(s))")
    else:
        note = (f"retention evidence for {family}: mean predicted-minus-"
                f"actual {ev['mean_shortfall']:+.4f} over {ev['n_scored']} "
                "scored resolution(s) — recorded for the g3/pilot-sizing "
                "ruling, not applied")
    return base, f"{base_basis}; {note}"


# ---------------------------------------------------------- C11 / C12 gate

def simplicity_for_row(*, strategy_id: str, instrument, pool_path, on: str,
                       seed: int, m_returns=None, single_returns_by_member=None,
                       bh_returns_by_member=None, bucket_id: str = "",
                       membership_version: str = "",
                       verdict_store=None) -> dict:
    """R-CL-28 on the judged row. A scalar instrument is the ruled state of
    this loop (R-CL-27: singles spawn first) and is DECLARED, not judged;
    a multi without its member series names the gap; a multi with them is
    judged and the verdict (with R-CL-29's decomposition) is recorded for
    the fabric's bucket vindication (P-R39)."""
    if not isinstance(instrument, (list, tuple)):
        return {"not_applicable": ("scalar instrument: R-CL-28 governs a "
                                   "multi-instrument M; this loop spawns "
                                   "singles first (R-CL-27) and has no "
                                   "multi lane yet — gap filed")}
    if not (m_returns and single_returns_by_member and bh_returns_by_member):
        return {"not_applicable": ("multi-instrument strategy but the member "
                                   "single and BH series were not supplied "
                                   "— the loop keeps no per-member singles; "
                                   "gap filed")}
    try:
        v: SimplicityVerdict = run_simplicity_gate(
            strategy_id=strategy_id, bucket_id=bucket_id,
            membership_version=membership_version, m_returns=m_returns,
            single_returns_by_member=single_returns_by_member,
            bh_returns_by_member=bh_returns_by_member,
            registry_path=pool_path, on=on, seed=seed)
    except SimplicityGateMisuse as exc:
        return {"refused": str(exc)[:200]}
    rec = {"admitted": v.admitted, "retired_reason": v.retired_reason,
           "net_exposure": {"passive": v.passive,
                            "diversification": v.diversification,
                            "selection": v.selection,
                            "credit_rule": "router credits selection only (R-CL-29)"},
           "basis": v.basis, "bucket_id": bucket_id,
           "membership_version": membership_version,
           # F331 / CL-1412: the row names its held-out batch (the timing
           # judge's `BG-<strategy id>`, judgement_record.PREFIX) and claims
           # no closure: closure is a fact of the boundary that reads it
           # (`boundary_learning._closed_verdicts`, from the KC4 pool). The
           # hard-coded `batch_closed: False` this replaced made every row
           # refusable forever.
           "batch_id": f"BG-{strategy_id}",
           "batch_note": ("closure is read at the phase boundary from the "
                          "KC4 pool; P-R39 consumes only a resolved batch")}
    if verdict_store is not None:
        p = Path(verdict_store)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open_append(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"strategy_id": strategy_id, "on": on,
                                 **rec}, ensure_ascii=False) + "\n")
    return rec


# ------------------------------------------------------- C13 stamp priors

def read_class_weights(path) -> Tuple[Dict[str, Mapping], str]:
    """F283 / CL-1443 (R-CL1443-1, O2r, PROVISIONAL): P-R40's stamp-class
    weights, read WHOLE from `stamp_weights.json` (the `weights` map
    `boundary_learning` steps). Absent or unreadable reads as {} — every
    class at its initial 1.0 — and the reason is returned for the log;
    never an error, so a torn or missing store cannot stop a sweep."""
    p = Path(path)
    if not p.exists():
        return {}, f"absent ({p.name}): every class at 1.0"
    try:
        w = json.loads(p.read_text(encoding="utf-8")).get("weights")
    except (OSError, ValueError, AttributeError) as exc:
        return {}, f"unreadable ({type(exc).__name__}): every class at 1.0"
    if not isinstance(w, Mapping):
        return {}, "unreadable (no weights map): every class at 1.0"
    return dict(w), f"read {len(w)} class weight(s) from {p.name}"


def _class_weight(class_weights: Mapping, cls: str) -> Tuple[float, bool]:
    """(weight, on_record). A class with no numeric weight on record reads
    its initial 1.0, never 0 (note section 8 item 2). The weight is used as
    P-R40 sets it: nothing clamps or thresholds it (item 3)."""
    ent = class_weights.get(cls)
    w = ent.get("weight") if isinstance(ent, Mapping) else None
    if isinstance(w, bool) or not isinstance(w, (int, float)) \
            or not math.isfinite(w) or w <= 0:
        return 1.0, False
    return float(w), True


def prior_order(cells: Sequence[Mapping], targeting_rows: Sequence[Mapping],
                class_weights: Optional[Mapping] = None
                ) -> Tuple[List[Mapping], int, dict]:
    """R-CL-30: the spawner's try-order weighted by P-R38 stamps. A stable
    sort by prior weight, descending — NEVER a filter (an UNSUITABLE label
    lowers priority, it never zeroes a cell), and never visible to the
    judge. Cells without a stamped bar carry the module's own UNMEASURED
    weight, so an unstamped intraday cell is neither promoted nor demoted
    against its siblings.

    *(F336 / CL-1432, 2026-12-11.)* A row's stamps are keyed by
    `creation_universe_sync.row_symbols` and a cell is looked up through
    `spawn_symbols`, exactly. Before, both sides were cut to a base at the
    last ".", so "ASML.US" and "ASML.AS" shared one key and one listing's
    stamps weighted the other's cells.

    *(F283 / CL-1443, R-CL1443-1 O2r, built PROVISIONAL 2026-12-21.)*
    `class_weights` is P-R40's map (`read_class_weights`). A STAMPED cell's
    try-weight is multiplied by its row's class weight
    (`vindication_arms.stamp_class`, the key the step writes); an unstamped
    cell — every shadow-slice instrument — is never weighted, so the arm
    P-R40 measures against stays outside the weight's reach. Still a stable
    sort, never a filter. None (the default) is the shipped order exactly;
    otherwise the labels carry one `class <key> x<w>` count per class, so a
    demoted class's deferral can be seen in the log. `moved` still counts
    R-CL-30 labels only. In a queue that drains (the live one, 9-34%
    deferred) this changes WHEN a cell is tried, not WHETHER (note section
    17): the loop is wired, and its effect on what passes is near zero at
    today's sizes, which is CL-1137's finding again."""
    from adaptive_apex.prospecting.creation_universe_sync import (
        lookup, row_symbols)
    from adaptive_apex.prospecting.vindication_arms import stamp_class
    stamps = {}
    for r in targeting_rows:
        inst = r.get("instrument")
        if inst and isinstance(r.get("stamps"), Mapping):
            for k in row_symbols(str(inst), r.get("venue")):
                stamps.setdefault(k, r["stamps"])
    weights: List[float] = []
    base: List[float] = []
    labels: Dict[str, int] = {}
    for c in cells:
        st = lookup(stamps, str(c.get("symbol", "")))
        bar = str(c.get("_iv", "1d"))
        if st is None:
            w, basis = 0.5, "no stamps for this instrument: UNMEASURED weight"
        else:
            try:
                w, basis = family_bar_prior(st, family="", bar=bar)
            except SpawnPriorMisuse as exc:
                w, basis = 0.5, f"prior refused ({exc}); UNMEASURED weight"
        base.append(w)
        if st is not None and class_weights is not None:
            cls = stamp_class(st)
            cw, on_record = _class_weight(class_weights, cls)
            w = w * cw
            key = f"class {cls} x{cw:.2f}" + (
                "" if on_record else " (no weight on record)")
            labels[key] = labels.get(key, 0) + 1
        weights.append(w)
        labels[basis[:40]] = labels.get(basis[:40], 0) + 1
    order = sorted(range(len(cells)), key=lambda i: -weights[i])
    # "moved" = cells PROMOTED or DEMOTED by a measured label (weight away
    # from the UNMEASURED 0.5), not positions shifted — the first live
    # sweep logged 206 for one promoted cell, which read as a large
    # reordering it was not.
    moved = sum(1 for w in base if w != 0.5)
    return [cells[i] for i in order], moved, labels


# ----------------------------------------------------------- F28 profile

def f28_block(*, capture_per_trip_bps: Optional[float], g1_doors,
              delay: Optional[Mapping] = None) -> dict:
    """The five-dial profile AT JUDGEMENT, persisted so the decay monitor
    can ever route (addendum 301 cut 4: no profile was ever recorded).
    None where a dial was never measured — the router skips it BY NAME.

    `delay` (F196 / CL-762) is `delay_sweep.record`'s block: its dial is
    the delay, in bars, at which gross capture per trip meets the round-trip
    cost. Absent or UNMEASURED, the dial stays None with the reason."""
    _d = delay if isinstance(delay, Mapping) else None
    _dial = _num(_d.get("dial_bars")) if _d else None
    if _d is None:
        _dbasis = "never measured: no delay sweep was run for this row"
    elif _dial is None and _d.get("state") == "MEASURED":
        # CL-762 curve only (four-step redo, c827779e): measured, no dial
        _dbasis = str(_d.get("basis"))
    elif _dial is None:
        _dbasis = ("delay sweep UNMEASURED: "
                   + str(_d.get("reason") or "no reason given"))[:200]
    else:
        _dbasis = str(_d.get("basis"))
    by = {d.name: d for d in g1_doors}
    lag = by.get("regime_lag")
    dd = by.get("drawdown_envelope")
    return {
        "cost_dial_bps": capture_per_trip_bps,
        "delay_dial_bars": _dial,
        "parameter_dial_steps": None,
        "regime_lag_dial_bars": _num(getattr(lag, "threshold", None)),
        "bad_luck_dial_drawdown": _num(getattr(dd, "value", None)),
        "basis": {
            "cost": ("gross capture per round trip on the dev window, bps: "
                     "the cost at which net capture is zero"
                     if capture_per_trip_bps is not None else "not supplied"),
            "delay": _dbasis,
            "parameter": "plateau is pass/fail only; no step count (declared)",
            "regime_lag": "the lag door's threshold: median holding period",
            "bad_luck": "the drawdown door's value: resampled p95 envelope",
        },
        "delay_sweep": _d,
    }


# ------------------------------------------------------------ C1 the ledger

def initialise_f25(ledger: RunningScoreLedger, *, strategy_id: str,
                   creation_score: Optional[float], judged_on: str) -> dict:
    """F25 = F24 at the pass — the ledger's one evidence-free write."""
    if creation_score is None:
        return {"initialised": False,
                "note": "no creation score (g2 None); F25 not initialised"}
    try:
        ledger.initialise(strategy_id=strategy_id,
                          creation_score=float(creation_score),
                          judged_on=judged_on, recorded_at=judged_on)
    except ForwardFeedbackRefused as exc:
        return {"initialised": False, "note": f"refused: {exc}"[:160]}
    return {"initialised": True, "f25": ledger.current(strategy_id),
            "note": "F25 starts equal to the creation score (v21 line 259)"}


# --------------------------------------------------------- C9 live lag

def live_lag_vs_dial(*, cls: str, dial: Optional[float],
                     period_rows: Sequence[Mapping]) -> dict:
    """The live regime lag against the F28 dial for a class. The live
    number would ride `dials_vs_f28.regime_lag` on the tester's period
    rows; none carries one today, and that is recorded as the declared
    absence it is."""
    seen = [r["dials_vs_f28"]["regime_lag"] for r in period_rows
            if isinstance(r.get("dials_vs_f28"), Mapping)
            and _num(r["dials_vs_f28"].get("regime_lag")) is not None]
    if not seen:
        return {"class": cls, "dial_bars": dial,
                "live_lag_bars": {"not_applicable": (
                    "no live regime-lag telemetry: the dial channels "
                    "activate with the live twin at T2")},
                "delta_bars": None}
    live = sum(seen) / len(seen)
    return {"class": cls, "dial_bars": dial, "live_lag_bars": live,
            "delta_bars": (live - dial) if dial is not None else None,
            "n": len(seen)}


# ------------------------------------------------------------ C10 data gate

def data_gate_record(*, instrument: str, dated_closes: Mapping,
                     bar_size: str, provenance: str, tradeable: Optional[bool],
                     regime_labels: Mapping, family_trips_per_bar: float,
                     minimum_trades_per_cell: int,
                     minimum_trades_provenance: str) -> dict:
    """The data gate's verdict for one instrument, RECORDED beside the
    loop's own gates — it changes no verdict here (its `tradeable=None`
    is a hard fail by design and the loop has already ruled on these
    series; the module's own comment names that concern). The record is
    what the fabric's hand_off rows and the cost/feasibility feedback
    read."""
    marked_labels = {ts: marked(lab) for ts, lab in regime_labels.items()}
    try:
        v = evaluate(instrument=instrument, dated_closes=dated_closes,
                        fields_present=("close",), bar_size=bar_size,
                        provenance=provenance, tradeable=tradeable,
                        regime_labels=marked_labels,
                        family_trips_per_bar=family_trips_per_bar,
                        minimum_trades_per_cell=minimum_trades_per_cell,
                        minimum_trades_provenance=minimum_trades_provenance)
    except Exception as exc:
        return {"ready": None, "error": f"{type(exc).__name__}: {exc}"[:200]}
    return {"ready": bool(v.ready),
            "hard_fails": [c.name for c in v.checks if not c.met and not c.waiver],
            "waivers": [c.name for c in v.waivers],
            "untestable_cells": [c.label for c in v.untestable_cells],
            "cells": len(v.cells),
            "remedy_routes": list(v.remedy_routes),
            "use": "recorded, gates nothing here (item 14 S2)"}
