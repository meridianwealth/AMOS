"""Crowding v2 — Lou-Polk comomentum on RESIDUAL returns, benchmark-netted,
gated by planted worlds. Ratified by Hussain 2026-09-02 (fabric ledger
addendum 178); supersedes the raw-return v1 whose live tick read sector
membership as crowding.

WHY v1 WAS BLIND, IN ONE LINE (the ratified instruction's own finding):
comomentum is DEFINED on abnormal returns — on raw returns it reads
0.47-0.71 in EVERY planted world, crowded or not.

THE RATIFIED DESIGN, STEP BY STEP (each step proven necessary by a
planted world in the instruction's table):
1. **Rolling-beta residualisation** — weekly returns regressed on the
   market factor and the segment/industry factor over rolling 12-month
   (52-week) windows, Lewellen-Nagel style as Lou-Polk. Fixed betas fail
   world E (a loading jump reads as crowding, 0.24 vs 0.00).
2. **Unit = edge family WITHIN a patch**, measured on the instruments the
   family currently SELECTS (from the trial registry), not the patch.
3. **Comomentum = mean pairwise residual correlation among the selected
   set (trailing 52 weeks) MINUS the same over the family's NON-selected
   instruments in the same patch** — the neutral benchmark. Without it an
   unmodelled common factor reads as crowding (world F: 0.34 vs -0.01).
4. **Signal = quintile of the current value against the family-patch's
   OWN history** (Lou-Polk's quintiles). A SLOW tilt: applied to
   attention and spawn priors at boundaries, never tick to tick —
   Lou-Polk's effect appears in years one and two.
5. **Hygiene**: thin/penny/unvetted-volume instruments excluded before
   measuring.
6. **Index entry = (1 - clipped quintile score), exponent 1** as the
   declared prior (P-R13 clarification); the router learns the exponent
   from stage 4. Grade E, ledgered.

SWITCH-ON IS GATED: the planted harness (crowding_harness.py, zero KC4)
must pass — every no-crowding world inside its noise band — and the gate
record must exist before any index consumes this term. Reference bands
(60 seeds): A 0.00+-0.02 · B 0.26+-0.05 · C 0.00+-0.02 · D 0.26+-0.05 ·
E 0.00+-0.02 · F -0.01+-0.04. The named reference sim
(/home/claude/crowdsim.py) is absent from this machine, so REPRODUCING
those bands from the written spec IS the equivalence check.

DETERMINISM: pure numpy functions of supplied arrays; no clock, no
unseeded randomness anywhere (the harness threads seeds).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

import numpy as np

#: Rolling regression window, weeks — 12 months, Lewellen-Nagel as
#: Lou-Polk (ratified step 1).
BETA_WINDOW = 52
#: Trailing measurement window for the pairwise correlation, weeks
#: (ratified step 3).
COMOMENTUM_WINDOW = 52
#: Minimum instruments on each side of the benchmark subtraction —
#: a pair is not a crowd (carried over from v1, a priori).
MIN_MEMBERS = 3
#: Hygiene floors (ratified step 5) — a priori, grade E: below either,
#: an instrument is excluded before measurement.
MIN_PRICE = 1.0
MIN_MEDIAN_DOLLAR_VOLUME = 1e5


class CrowdingMisuse(Exception):
    pass


def rolling_residuals(returns: np.ndarray, factors: np.ndarray, *,
                      window: int = BETA_WINDOW) -> np.ndarray:
    """Residuals from per-window OLS of each instrument on the factor set.

    `returns`: T x N weekly; `factors`: T x K (market first, then
    segment/industry/class). Returns (T - window) x N residuals: at each
    t >= window, betas are fit on [t-window, t) and applied to week t —
    strictly trailing, so a loading jump is absorbed within one window
    (world E's requirement) and no future data enters any residual."""
    T, N = returns.shape
    if factors.shape[0] != T:
        raise CrowdingMisuse("returns and factors disagree on T")
    if T <= window + 2:
        raise CrowdingMisuse(
            f"{T} weeks <= window {window} + 2 — nothing to residualise")
    X_full = np.column_stack([np.ones(T), factors])
    out = np.empty((T - window, N))
    for t in range(window, T):
        X = X_full[t - window:t]
        Y = returns[t - window:t]
        beta, *_ = np.linalg.lstsq(X, Y, rcond=None)
        out[t - window] = returns[t] - X_full[t] @ beta
    return out


def mean_pairwise_correlation(residuals: np.ndarray) -> float:
    """Mean off-diagonal correlation across columns (instruments)."""
    n = residuals.shape[1]
    if n < 2:
        raise CrowdingMisuse("one column has no pairs")
    corr = np.corrcoef(residuals, rowvar=False)
    off = corr[np.triu_indices(n, k=1)]
    return float(np.nanmean(off))


def comomentum(selected: np.ndarray, benchmark: np.ndarray, *,
               window: int = COMOMENTUM_WINDOW
               ) -> Tuple[Optional[float], str]:
    """Ratified step 3: selected-set mean pairwise residual correlation
    minus the non-selected benchmark's, both over the trailing window.
    (value, basis); None when unmeasurable, with the reason."""
    if selected.shape[1] < MIN_MEMBERS or benchmark.shape[1] < MIN_MEMBERS:
        return None, (f"unmeasured: {selected.shape[1]} selected / "
                      f"{benchmark.shape[1]} benchmark instruments — both "
                      f"sides need >= {MIN_MEMBERS}")
    if selected.shape[0] < window or benchmark.shape[0] < window:
        return None, (f"unmeasured: {min(selected.shape[0], benchmark.shape[0])} "
                      f"residual weeks < {window} window")
    sel = mean_pairwise_correlation(selected[-window:])
    ben = mean_pairwise_correlation(benchmark[-window:])
    value = sel - ben
    return value, (f"comomentum v2: selected {sel:+.3f} minus benchmark "
                   f"{ben:+.3f} = {value:+.3f} over {window} trailing "
                   "weeks of rolling-beta residuals (Lou-Polk on abnormal "
                   "returns; benchmark nets unmodelled common factors)")


def quintile_score(current: float, history: Sequence[float]
                   ) -> Tuple[Optional[float], str]:
    """Ratified step 4: the current value against the family-patch's OWN
    history, as quintile rank scaled to [0, 1]. Needs 10 historical
    values (a priori — two per quintile) else unmeasured."""
    hist = [h for h in history if h is not None]
    if len(hist) < 10:
        return None, (f"unmeasured: {len(hist)} historical values < 10 — "
                      "quintiles against a thinner history are noise; the "
                      "tilt waits (slow by design: Lou-Polk's effect is "
                      "years one and two)")
    rank = sum(1 for h in hist if h < current) / len(hist)
    quintile = min(4, int(rank * 5))
    return quintile / 4.0, (f"quintile {quintile + 1}/5 against "
                            f"{len(hist)} own-history values")


def crowding_index_term(score: Optional[float]) -> Tuple[float, str]:
    """Ratified step 6: (1 - clipped quintile score), exponent 1 (the
    P-R13 clarification's declared prior; router learns it from stage 4).
    Unmeasured -> neutral 1.0 with the gap named."""
    if score is None:
        return 1.0, "crowding unmeasured — neutral 1.0, gap declared"
    clipped = min(0.999, max(0.0, score))
    return 1.0 - clipped, (f"(1 - {clipped:.2f})^1 — quintile crowding "
                           "tilt, exponent 1 declared prior, grade E")


@dataclass(frozen=True)
class HygieneVerdict:
    eligible: Tuple[str, ...]
    excluded: Mapping[str, str]


def hygiene_filter(instruments: Sequence[str], *,
                   last_price: Mapping[str, float],
                   median_dollar_volume: Mapping[str, Optional[float]]
                   ) -> HygieneVerdict:
    """Ratified step 5: thin/penny/unvetted-volume instruments are
    excluded BEFORE measurement, each with its reason."""
    eligible, excluded = [], {}
    for inst in instruments:
        price = last_price.get(inst)
        adv = median_dollar_volume.get(inst)
        if price is None or price < MIN_PRICE:
            excluded[inst] = f"penny/unpriced: last price {price}"
        elif adv is None:
            excluded[inst] = "unvetted volume: no measured dollar volume"
        elif adv < MIN_MEDIAN_DOLLAR_VOLUME:
            excluded[inst] = f"thin: median dollar volume {adv:.0f}"
        else:
            eligible.append(inst)
    return HygieneVerdict(eligible=tuple(eligible), excluded=excluded)


# ---------------------------------------------------------------------------
# F341 / CL-1436 (PROVISIONAL R-CL1436-1, research/R-CL1436-1-crowding-measure.md):
# THE BOUNDARY CALLER. The ratified v2 above had no caller from addendum 178 on:
# nothing measured a family-patch cell, stored its history or wrote
# PatchEvidence.crowding, so every patch entered the index uncrowded. Once per
# phase this measures every cell on the instruments its family SELECTS (a present
# recut presence record), ranks it by the ratified quintile against its own prior
# phase-boundary values (each strictly trailing, read from the same cache), folds
# the cells per patch by a selection-weighted mean (fold P1), and appends ONE record
# per phase. What it does that no check requires: the stored per-phase history
# (option O-B) accrues from the first phase whatever is ruled, and a tick reads the
# phase's frozen record, never a value recomputed tick to tick (ratified step 4).
#
# THE TERM IS HELD OFF: the pre-registered gate read RED in both rounds (its red
# plant P was not seen red; the note's sections 5 and 7), so by the pre-registered
# branch the record says applied False and `phase_crowding` hands the index None.
# Switching it on is the ruling R-CL1436-1, one flag below. The recommendation is to
# switch it on (section 8).
# *(Dated note, 2026-12-22, F348 / CL-1465: R-CL1436-1 is RULED yes, ledger addendum
# 1834, and the flag below is on. The pre-registered RED verdict stays on the record.)*
# ---------------------------------------------------------------------------

#: R-CL1436-1, UNRULED: the pre-registered RED branch holds the term off.
#: *(Dated note, 2026-12-22, F348 / CL-1465, session A11: the line above no longer
#: holds. R-CL1436-1 was RULED yes by Hussain on 2026-12-21, "yes for ruling 1",
#: ledger addendum 1834: crowding v2 (O-C, fold P1) goes into the attention index.
#: A phase already recorded held off stays held off for that phase (one frozen
#: record per phase); the switch reaches the index from the next phase record.)*
APPLY_TO_INDEX = True
#: Weeks between phase boundaries for the backfilled history: a calendar
#: quarter (`phase_calendar.PHASE_BASIS`), 13 weeks.
BOUNDARY_STEP_WEEKS = 13
#: Prior boundaries the backfill reads (the gate's 15, `scripts/mc_r_cl1436_1_*`).
BOUNDARY_HISTORY = 15
HELD_OFF_REASON = ("R-CL1436-1 gate RED (plant not seen red, rounds 1 and 2); term "
                   "held off pending the ruling")
APPLIED_REASON = ("R-CL1436-1 RULED yes by Hussain 2026-12-21 (ledger addendum "
                  "1834): crowding v2 applied to the attention index")
FOLD_BASIS = ("patch crowding = mean of its scored cells weighted by selected-set "
              "size (fold P1, R-CL1436-1 section 3, PROVISIONAL)")


def weekly_returns(series) -> dict:
    """((iso_year, iso_week) -> log return) from (date, close) rows: the last
    positive close of each ISO week, as measured in R-CL1436-1 step 1."""
    import datetime as _dt
    last = {}
    for d, v in series:
        if v and v > 0:
            y, w, _ = _dt.date.fromisoformat(str(d)[:10]).isocalendar()
            last[(y, w)] = float(v)
    keys = sorted(last)
    return {keys[i]: float(np.log(last[keys[i]] / last[keys[i - 1]]))
            for i in range(1, len(keys))}


def _cell_value(weeks, chosen, bench, weekly, market_members, *, end_index):
    """One cell's v2 value over the weeks before `end_index` (exclusive), or None."""
    need = BETA_WINDOW + COMOMENTUM_WINDOW + 3
    span = weeks[max(0, end_index - need):end_index]
    if len(span) < need:
        return None

    def full(i):
        s = weekly.get(i, {})
        return all(w in s for w in span)
    sel = [i for i in chosen if full(i)]
    ben = [i for i in bench if full(i)]
    mkt = [i for i in market_members if full(i)]
    if len(sel) < MIN_MEMBERS or len(ben) < MIN_MEMBERS or not mkt:
        return None
    R = np.array([[weekly[i][w] for i in sel + ben] for w in span])
    m = np.array([[np.mean([weekly[i][w] for i in mkt])] for w in span])
    res = rolling_residuals(R, np.hstack([m, R.mean(axis=1, keepdims=True)]))
    value, _ = comomentum(res[:, :len(sel)], res[:, len(sel):])
    return value


def boundary_record(*, phase: str, on: str, weekly: Mapping[str, dict],
                    patch_of: Mapping[str, str], class_of: Mapping[str, str],
                    selected: Mapping[Tuple[str, str], Sequence[str]],
                    eligible: Optional[Sequence[str]] = None,
                    apply: Optional[bool] = None) -> dict:
    """The phase's crowding record. `weekly`: instrument -> weekly_returns;
    `patch_of`/`class_of`: instrument -> patch id / asset class; `selected`:
    (patch, family) -> the instruments with a present recut record; `eligible`:
    the hygiene filter's survivors (None = every instrument with a series).
    `on` is threaded (no clock): the boundary is the last full ISO week before it."""
    import datetime as _dt
    apply = APPLY_TO_INDEX if apply is None else apply
    keep = set(weekly) if eligible is None else set(eligible) & set(weekly)
    members: dict = {}
    by_class: dict = {}
    for inst in sorted(keep):
        members.setdefault(patch_of[inst], []).append(inst)
        by_class.setdefault(class_of[inst], []).append(inst)
    y, w, _ = _dt.date.fromisoformat(on[:10]).isocalendar()
    weeks = sorted({wk for i in keep for wk in weekly[i] if wk < (y, w)})
    cells = []
    for (patch, family), chosen in sorted(selected.items()):
        sel = sorted(set(chosen) & keep)
        ben = sorted(set(members.get(patch, ())) - set(sel))
        mk = by_class.get(class_of[sel[0]], []) if sel else []
        values = [_cell_value(weeks, sel, ben, weekly, mk,
                              end_index=len(weeks) - BOUNDARY_STEP_WEEKS * k)
                  for k in range(BOUNDARY_HISTORY + 1)]
        current, prior = values[0], values[1:]
        score, basis = ((None, "unmeasured: too few members or weeks")
                        if current is None else quintile_score(current, prior))
        cells.append({"patch": patch, "family": family, "n_selected": len(sel),
                      "value": None if current is None else round(current, 6),
                      "prior": [None if v is None else round(v, 6) for v in prior],
                      "score": score, "basis": basis})
    patches = {}
    for patch in sorted({c["patch"] for c in cells}):
        scored = [c for c in cells if c["patch"] == patch and c["score"] is not None]
        if not scored:
            patches[patch] = None
            continue
        wsum = sum(c["n_selected"] for c in scored)
        patches[patch] = round(sum(c["score"] * c["n_selected"] for c in scored) / wsum, 6)
    return {"phase": phase, "on": on, "applied": bool(apply),
            "reason": APPLIED_REASON if apply else HELD_OFF_REASON,
            "fold": FOLD_BASIS, "patches": patches, "cells": cells,
            "history_step_weeks": BOUNDARY_STEP_WEEKS,
            "history_boundaries": BOUNDARY_HISTORY}


def boundary_rows(path) -> list:
    """Every recorded phase, oldest first; [] when none is recorded."""
    from pathlib import Path as _P
    if not _P(path).exists():
        return []
    from adaptive_apex.governance import jsonl_rows
    return jsonl_rows.rows(_P(path))


def record_boundary(path, record: dict) -> bool:
    """Append the phase's record once: a phase already recorded appends nothing
    (False), so a tick reads the frozen phase, never a recomputed one."""
    import json as _json
    if any(r.get("phase") == record["phase"] for r in boundary_rows(path)):
        return False
    from adaptive_apex.governance.locked_append import append_line
    append_line(path, _json.dumps(record, sort_keys=True))
    return True


def phase_crowding(path, phase: str) -> Tuple[dict, str]:
    """{patch: crowding or None} for the index this phase, with the basis. Held
    off (every value None) unless the phase's record says applied."""
    rows = [r for r in boundary_rows(path) if r.get("phase") == phase]
    if not rows:
        return {}, f"crowding: no boundary record for {phase} — unmeasured"
    rec = rows[0]
    if not rec.get("applied"):
        return ({p: None for p in rec["patches"]},
                f"crowding measured for {phase}, NOT applied: {rec['reason']}")
    # the ratified clip (crowding_index_term): the index refuses crowding >= 1,
    # and a patch whose only scored cell sits in the top quintile folds to 1.0
    return ({p: None if v is None else min(0.999, max(0.0, v))
             for p, v in rec["patches"].items()},
            f"crowding v2 for {phase}: {rec['fold']}, clipped to [0, 0.999]")
