"""R-A wired — the creation loop's cell BUDGET across arms, and P-R37's
coverage quota inside it (build order line 6: item 9 + item 14's P4, ONE
act; 2026-09-18).

THE GAP, NAMED (R3; ledger addendum 289). "The daemon has NO budget logic
at all: the queue's shape (five intervals for crypto, one for everything
else) IS the allocation." The ruled allocator existed — prospecting/
focus_allocator + attention_index + budget_governor — and the daemon did
not import it. What the system did in the gap's absence: a round-robin
over class queues that spent ~88% of every sweep on crypto intraday arms
that had never produced a pass (94,580 family-cell rows; 12 passes, all
on the two daily arms).

WHAT R-A RULES, AND HOW EACH CLAUSE IS CARRIED HERE
  "cell budget allocated across arms (asset class x interval)"
      -> `arm_of`: class from the vendor suffix (.CC crypto, .FOREX forex,
         else equity — the rule hunt_arm_rates_measured.json used), x the
         hunt interval. A BUDGET of cells per arm per sweep pass, not a
         reorder: the two reorders already at this site change nothing
         measurable because the sweep runs the whole queue regardless.
  "yield is passes per cell, cost is cells scored"
      -> `fold_arms`: finds = FINAL PASS rows; looks = spend = ALL rows
         for the arm (the measured table's denominator, so the MC and the
         daemon measure the same quantity).
  "the index carries the explicit exploration bonus (P-R15) over a
   sliding window (P-R14)"
      -> `attention_index` per arm, unchanged; the window is the full
         history with `derived_discount`'s own answer (breakpoints
         unmeasured -> gamma 1), DECLARED on the plan. The MC's 14-day
         window is the alternative and they disagree; stated, not hidden.
  "the leaving rule is MVT"
      -> `mvt_should_leave`: an arm whose yield has fallen to the pool
         average leaves FOCUS. It is never closed.
  "the ruled shadow slice of 10% is always spent OUTSIDE the current
   focus, so no arm is ever closed and every arm is re-measured"
      -> 10% of the BUDGET, split equally across the non-focus arms in a
         seeded rotation (seed = tick ordinal, the pre-registration's
         rule); the other 90% index-proportional across focus arms, then
         water-filled to capacity as in the MC. With no non-focus arm the
         10% is spread over all arms and the plan says so.
         THIS DIFFERS FROM WHAT THE MC GRADED: the MC's floor rules spread
         EPS/n over ALL arms including focus. R-A's words govern; the
         shipped rule is therefore added to the MC as a seventh rule and
         the gate is re-run — the historical GREEN graded six other rules.
  "the re-ask floor stays at 21 bars"
      -> untouched: the floor is checked inside the cell loop AFTER the
         queue is built; a deferred cell is NOT marked, so it is picked up
         on the next pass. Nothing is ever dropped, only moved in time.
  P-R37 "at least one spawn per untried family per phase, inside the
   UU/KU share of the tier budget and inside the evidence-density floor"
      -> `quota_rows` from family_coverage over the SAME progress ledger;
         a quota cell is exempt from its arm's cap (charged to the KU+UU
         share, reported), issued once per phase, and only while the
         governor's density gate authorises. Family = the EFFECT name
         (the cell key's and the odds store's vocabulary; 4 of 16 differ
         from the engine family, and the engine name would mark four
         heavily-tried families "untried").

Every number on the plan carries its measurement or its R1 basis; the
index and odds bases are copied through verbatim. DETERMINISM: no clock;
the only randomness is the rotation offset = tick_ordinal % n.

F07 (2026-11-02, CL-82 / CL-53; research/R-F07-hunt-allocator-learner.md)
  * THE ARM KEY. `arm_of_cell_key` split the head once, so an instrument
    gate key `SYM@8h@eodhd` read the interval `8h@eodhd`: measured, 15
    phantom arms carrying 292,630 rows that no queue could ever fund, each
    real arm's history split across two keys. The interval is now the token
    after the symbol; a vendor suffix is ignored; an interval outside
    BARS_PER_DAY reads None (counted on the plan, never an arm).
  * A LOOK IS A CELL THE BUDGET CHARGED. R-A rules "cost is cells scored";
    the fold counted every row, data refusals included. A look is now a
    family cell (`SYM|effect...`) other than a `seeded` credit -- exactly
    what the loop's cap counter charges -- and an instrument-level refusal
    is the arm's AVAILABILITY (`refused`), recorded and never a zero-reward
    pull (sleeping bandits, Kleinberg, Niculescu-Mizil & Sharma 2010, A).
  * THE TIER SPLIT IS SPENT. R-CL-14's split was written per arm and read
    by nothing (CL-53). `tier_caps` turns the phase's split into per-tier
    caps that sum to the arm's cells; `tier_admit` is the one admission
    rule the loop asks. With no UU lane in this loop (UU_LANE_IN_LOOP,
    register row L22(b)) the UU share is RELEASED first-come to the other
    tiers and never taken from KK's or KU's own share (R-F07-1,
    provisional): holding it unspent would cut every sweep's spend 15% and
    the budget, which measures the loop's own output, would read that as
    lost throughput.

R-CL475-1 (ruled by Hussain 2026-11-02, ledger addendum 1024; CL-475, CL-488)
  * THE BUDGET IS DAILY AND EQUALS R-A'S PREMISE. `budget_per_sweep` measured
    the loop's own CAPPED output per data day and applied it per sweep, so it
    was circular and its unit was wrong. It fell from 811 to 83 and then rose
    to 224, while thousands of cells a day were deferred (CL-488). The ruled
    budget is `day_budget`: the daily arms at capacity under the 21-bar re-ask
    floor. Each 1d arm contributes its queued instruments x effects x 1 bar/day
    / 21. That is the R-A gate's own arithmetic
    (`scripts/mc_hunt_allocation.py`'s measured table), recomputed from the
    LIVE arm table at every plan and written on the plan with its basis, never
    a constant. The ~550 presented with the ruling was the gate's 2026-09-17
    table at 16 families. On 2026-11-02 the live table at 22 effects gives
    about 1,337.
  * ENFORCED PER DAY. A sweep spends what the day has LEFT: the day's budget
    minus the cells already charged on the same run day (`spent_on_day`,
    counted on the progress ledger from the first plan of that day). Each arm
    keeps its own daily capacity minus its own spend. Both clamps are needed,
    because the shadow rotation moves arms between sweeps, so a per-arm
    subtraction alone would let a day overspend (gate I1's plant).
  * R-A'S 10% SLICE AND 50/35/15 ARE UNCHANGED (1024 (v)). The shares, the
    water-filling and the tier caps are exactly as before; only the total they
    divide changes. `BUDGET_MODE = "sweep"` reverts to the old estimator in
    one word.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.prospecting.attention_index import (
    IndexValue, PatchEvidence, attention_index, mvt_should_leave)
from adaptive_apex.prospecting.family_coverage import (
    PHASE_QUOTA_CAP, coverage_matrix, quota_queue)
from adaptive_apex.prospecting.focus_allocator import SHADOW_SLICE, TIER_SPLIT
from adaptive_apex.research.tier_budget import OPENING_SPLIT
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

REASK_BARS = 21
BARS_PER_DAY = {"1d": 1.0, "8h": 3.0, "4h": 6.0, "1h": 24.0, "15m": 96.0}
CLASS_SUFFIX = {".CC": "crypto", ".FOREX": "forex"}
BUDGET_WINDOW_DAYS = 14
#: R-CL475-1 (addendum 1024): "daily" is the ruled budget; "sweep" is the
#: retired self-measured estimator, kept so the act reverts in one word.
BUDGET_MODE = "daily"
DAY_BUDGET_INTERVAL = "1d"
TIERS = ("known_known", "known_unknown", "unknown_unknown")
#: The plan has always written the split in focus_allocator's short keys, and
#: learning_health compares it plan to plan; the caps read the long names.
SHORT = {"known_known": "KK", "known_unknown": "KU", "unknown_unknown": "UU"}
#: Does the creation loop run an unknown-unknown lane? Register row L22's
#: open item (b): "no loop runs the finder". Pinned against the loop's own
#: source by tests/test_f07_hunt_allocator.py, so it cannot go stale.
UU_LANE_IN_LOOP = False
#: F283 / CL-1652, R-CL1652-1 RULED by Hussain (ledger addendum 2039): "the learning group should
#: get 65% and non learning should get 35%". Chosen a priori by him ("a level playing field"). The
#: share of each sweep's budget looked at by the NO-LEARNING control: cells drawn by a seeded hash,
#: never by a yield, index, credit or rank (research/R-CL1652-1-learning-efficacy.md section 6).
CONTROL_SHARE = 0.35
#: The control draw's seed, chosen a priori (the addendum's number). Fixed, so every draw can be
#: recomputed from the record (S8).
CONTROL_SEED = 2039
CONTROL_BASIS = ("R-CL1652-1 RULED (ledger addendum 2039): a no-learning control at 35% of each "
                 "sweep's budget; a walked cell is a control look when "
                 "learning_control.control_uniform(seed, tick, sym|effect|@interval) < p, "
                 "p = min(1, control cells / queued cells), so the learned walk order cannot pick the "
                 "sample; the learner water-fills the other 65% (its 10% shadow slice inside it) and "
                 "never reads a control look (fold_arms skips them)")
RESERVE_POLICY = ("R-F07-1 (provisional, 2026-11-02): with no UU lane the UU "
                  "share is released first-come to KK/KU once a tier's own "
                  "share is full, never taken from KK's or KU's own share; "
                  "with a lane it is held for UU")
PLAN_BASIS = ("R-A (ledger addendum 289); item 9 (addendum 289); P-R37 "
              "(prospecting v5 overlay:10); P-R5 shadow slice 10% "
              "(shadow_preregistration.md, a priori); P-R14 window = full "
              "history, breakpoints unmeasured (attention_index."
              "derived_discount); P-R15 bonus per attention_index; MVT per "
              "P-R3; capacity = queue cells x effects x bars/day / 21-bar "
              "re-ask floor; tier split R-CL-14 APPLIED as per-arm tier "
              "caps (F07 / CL-53; R-F07-1 for the UU share); a look is a "
              "budget-charged family cell, a refusal is availability (F07 / "
              "CL-82, R-A 'cost is cells scored'); the budget is DAILY at "
              "the daily arms' capacity, each sweep spending what the day "
              "has left (R-CL475-1, addendum 1024)")


# ------------------------------------------------------------------- arms

def class_of(sym: str) -> str:
    for suf, cls in CLASS_SUFFIX.items():
        if sym.endswith(suf):
            return cls
    return "equity"


def arm_of(sym: str, iv: str) -> str:
    return f"{class_of(sym)}@{iv}"


def arm_of_cell_key(cell: str) -> Optional[str]:
    """'SYM|effect', 'SYM|effect|@4h', '...|DATE', or the instrument-level
    'SYM' / 'SYM@4h' gate keys -> the arm. None for an unparseable key."""
    if not cell:
        return None
    parts = cell.split("|")
    toks = parts[0].split("@")        # SYM, SYM@iv or SYM@iv@vendor (F07 / CL-82)
    head = toks[0]
    iv = toks[1] if len(toks) > 1 else "1d"
    for p in parts[1:]:
        if p.startswith("@"):
            iv = p[1:]
    if not head or iv not in BARS_PER_DAY:
        return None
    return arm_of(head, iv)


def is_charged(row: Mapping) -> bool:
    """A family cell the arm's budget charged: `SYM|effect...` and not a
    `seeded` credit (the loop marks seeds before its cap counter)."""
    return ("|" in str(row.get("cell", ""))
            and not str(row.get("outcome", "")).startswith("seeded"))


def fold_arms(progress_rows: Sequence[Mapping]) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for r in progress_rows:
        arm = arm_of_cell_key(str(r.get("cell", "")))
        if arm is None:
            continue
        d = out.setdefault(arm, {"looks": 0, "finds": 0, "refused": 0})
        if "|" not in str(r.get("cell", "")):
            d["refused"] += 1            # availability, never a look (CL-82)
            continue
        if not is_charged(r):
            continue
        # F283 / CL-1652 (addendum 2039): a CONTROL look is the learner's
        # counterfactual, never its evidence (R-CL1652-1 section 3 and 6).
        if is_control_row(r):
            continue
        # F10 / CL-802 (G23 CP-RELOOK, pin 7): a relook re-asks a parked
        # cell's SAME window at a new cost. Its pass increments a RELOOK
        # counter, never the arm's looks or finds, which drive the
        # allocator; the budget it spent still counts (`spent_on_day`).
        from adaptive_apex.research.cost_relook import is_relook_row
        if is_relook_row(r):
            d["relook_looks"] = d.get("relook_looks", 0) + 1
            if "FINAL PASS" in str(r.get("outcome", "")):
                d["relook_finds"] = d.get("relook_finds", 0) + 1
            continue
        d["looks"] += 1
        if "FINAL PASS" in str(r.get("outcome", "")):
            d["finds"] += 1
    return out


def is_control_row(row: Mapping) -> bool:
    """Is this progress row a look of the no-learning control (CL-1652)?"""
    c = row.get("control")
    return isinstance(c, Mapping) and c.get("arm") == "control"


def control_block(budget: int, queued_cells: int, *, share: float, tick_ordinal: int) -> dict:
    """The control's part of one sweep's budget (CL-1652): round(share x budget) cells, drawn per
    walked cell with probability p = min(1, cells / queued cells). Zero share = no control."""
    cells = int(round(share * max(0, int(budget)))) if share > 0 else 0
    n = max(0, int(queued_cells))
    p = min(1.0, cells / n) if (cells and n) else 0.0
    return {"share": share, "cells": cells, "queued_cells": n, "p": p, "seed": CONTROL_SEED,
            "tick_ordinal": tick_ordinal, "basis": CONTROL_BASIS if share > 0 else
            "no control this sweep (share 0)"}


def control_share_now(progress_rows: Sequence[Mapping], *, on: str) -> Tuple[float, dict]:
    """The control share this sweep runs at (CL-1691): R's tier on the progress record, read as of
    the run day `on` (R-CL1652-2 RULED, ledger addendum 2048). It starts at CONTROL_SHARE (0.35,
    addendum 2039) and steps only on fresh evidence; the block is written on the plan."""
    from adaptive_apex.health.learning_control import tier_state
    st = tier_state(progress_rows, on=on)
    return float(st["c"]), st


def find_instruments(progress_rows: Sequence[Mapping]) -> Dict[str, int]:
    """Per arm, how many DISTINCT instruments its finds rest on: RECORDED beside
    `finds` on the plan, read by nothing that decides (F217 / CL-1065, R-2 of
    research/R-CL1065-2-readback-audit-four-steps.md).

    `fold_arms` counts a FINAL PASS row per look, so a cell re-asked on an
    overlapping held-out period that passes again is a second find. On the live
    stores of 2026-12-04, equity@1d's 16 finds rest on 9 instruments (AMD.US 7)
    and forex@1d's 7 on 3. The index keeps R-A's own yield (addendum 289); this
    only shows how few periods the focus stands on. Rows are filtered exactly
    as `fold_arms` filters them (charged looks, relooks apart)."""
    from adaptive_apex.research.cost_relook import is_relook_row
    seen: Dict[str, set] = {}
    for r in progress_rows:
        cell = str(r.get("cell", ""))
        arm = arm_of_cell_key(cell)
        if arm is None or "|" not in cell or not is_charged(r) or is_relook_row(r):
            continue
        if "FINAL PASS" in str(r.get("outcome", "")):
            seen.setdefault(arm, set()).add(cell.split("|")[0])
    return {a: len(s) for a, s in seen.items()}


def count_unparsed(progress_rows: Sequence[Mapping]) -> int:
    return sum(1 for r in progress_rows if str(r.get("cell", ""))
               and arm_of_cell_key(str(r.get("cell", ""))) is None)


# ------------------------------------------------------------------ tiers

def tier_caps(cells: int, split: Mapping[str, float]) -> Dict[str, int]:
    """The phase's split as per-tier caps that SUM to the arm's cells:
    KK and KU rounded half-up, UU the remainder (CL-53)."""
    c = max(0, int(cells))
    kk = min(c, int(math.floor(c * float(split["known_known"]) + 0.5)))
    ku = min(c - kk, int(math.floor(c * float(split["known_unknown"]) + 0.5)))
    return {"known_known": kk, "known_unknown": ku, "unknown_unknown": c - kk - ku}


def new_tier_state() -> Dict[str, Dict[str, int]]:
    return {}


def tier_admit(state: Dict[str, Dict[str, int]], arm: str, tier: str,
               caps: Mapping[str, int], *, uu_lane: bool) -> Tuple[bool, str]:
    """The ONE admission rule for a family cell's tier inside its arm.
    Mutates `state` only when it admits. No caps for the arm -> admitted
    (the arm itself is uncapped, as before line 6)."""
    if not caps:
        return True, "no tier caps for this arm"
    st = state.setdefault(arm, dict({t: 0 for t in TIERS}, reserve=0))
    if st.get(tier, 0) < int(caps.get(tier, 0)):
        st[tier] = st.get(tier, 0) + 1
        return True, f"{tier} share"
    if (not uu_lane and tier != "unknown_unknown"
            and st["reserve"] < int(caps.get("unknown_unknown", 0))):
        st["reserve"] += 1
        return True, "UU share released: no UU lane (R-F07-1)"
    return False, f"{tier} share spent"


# ------------------------------------------------------------------ index

def arm_indices(fold: Mapping[str, Mapping]) -> Tuple[Dict[str, IndexValue], float]:
    total_looks = sum(v["looks"] for v in fold.values())
    total_finds = sum(v["finds"] for v in fold.values())
    pool = (total_finds / total_looks) if total_looks else 0.0
    out = {}
    for arm, v in sorted(fold.items()):
        ev = PatchEvidence(patch_id=arm, looks=int(v["looks"]),
                           finds=float(v["finds"]), spend=float(v["looks"]),
                           trials_in_cluster=int(v["looks"]))
        out[arm] = attention_index(ev, pool_yield_per_cost=pool,
                                   window_looks=max(total_looks, 2))
    return out, pool


def focus_and_shadow(fold: Mapping[str, Mapping], pool: float, *,
                     tick_ordinal: int) -> Tuple[List[str], List[str], str]:
    """MVT decides focus; the rest is the shadow set, rotated by the tick."""
    focus, rest = [], []
    for arm in sorted(fold):
        looks = fold[arm]["looks"]
        y = (fold[arm]["finds"] / looks) if looks else 0.0
        (rest if mvt_should_leave(patch_marginal_yield_per_cost=y,
                                  fabric_average_yield_per_cost=pool)
         else focus).append(arm)
    note = "focus = arms above the pool average (MVT, P-R3)"
    if not focus:
        focus, rest = sorted(fold), []
        note = ("no arm above the pool average (all yields equal): every "
                "arm is focus and the shadow slice spreads over all arms")
    if rest:
        off = tick_ordinal % len(rest)
        rest = rest[off:] + rest[:off]
    return focus, rest, note


def shares(indices: Mapping[str, IndexValue], focus: Sequence[str],
           shadow: Sequence[str]) -> Dict[str, float]:
    out = {a: 0.0 for a in indices}
    tot = sum(indices[a].value for a in focus) or 1.0
    main = (1.0 - SHADOW_SLICE) if shadow else 1.0
    for a in focus:
        out[a] += main * indices[a].value / tot
    if shadow:
        for a in shadow:
            out[a] += SHADOW_SLICE / len(shadow)
    else:
        for a in indices:
            out[a] = (1.0 - SHADOW_SLICE) * out[a] + SHADOW_SLICE / len(indices)
    return out


def water_fill(shares_: Mapping[str, float], budget: float,
               capacity: Mapping[str, float]) -> Dict[str, int]:
    """The MC's `_apply_capacity`, verbatim in behaviour (pinned equal)."""
    arms = list(shares_)
    got = {a: 0.0 for a in arms}
    remaining = float(budget)
    open_arms = set(arms)
    for _ in range(10):
        if remaining <= 0 or not open_arms:
            break
        tot = sum(shares_[a] for a in open_arms) or 1.0
        for a in list(open_arms):
            add = remaining * shares_[a] / tot
            room = capacity.get(a, 1e12) - got[a]
            take = min(add, max(0.0, room))
            got[a] += take
            if got[a] >= capacity.get(a, 1e12) - 1e-9:
                open_arms.discard(a)
        remaining = budget - sum(got.values())
    return {a: int(round(got[a])) for a in arms}


def capacity_per_arm(cells_by_arm: Mapping[str, int], *, n_effects: int
                     ) -> Dict[str, float]:
    out = {}
    for arm, n in cells_by_arm.items():
        iv = arm.split("@", 1)[1]
        out[arm] = n * n_effects * BARS_PER_DAY.get(iv, 1.0) / REASK_BARS
    return out


def _days_before(on: str, n: int) -> str:
    import datetime as _dt
    return (_dt.date.fromisoformat(on) - _dt.timedelta(days=n)).isoformat()


def budget_per_sweep(progress_rows: Sequence[Mapping], *, on: str,
                     fallback: float) -> Tuple[int, str]:
    """Measured recent throughput: family cells per data day over the
    BUDGET_WINDOW_DAYS days before `on` (continuous-mode cell keys carry
    their data date). DEFECT FOUND BY THE FIRST LIVE PROBE, KEPT AS A
    NOTE: "the last 14 dated days" first ran 2025-06-24..2026-09-11,
    because dead tokens carry years-old last-bar dates — the window is a
    calendar window before the sweep date, threaded in, never a clock.
    No dated rows in the window -> the structural fallback (sum of arm
    capacities), said so."""
    since = _days_before(on, BUDGET_WINDOW_DAYS)
    per_date: Dict[str, int] = {}
    for r in progress_rows:
        parts = str(r.get("cell", "")).split("|")
        if len(parts) >= 3 and len(parts[-1]) == 10 and parts[-1][4] == "-":
            d = parts[-1]
            if since <= d <= on:
                per_date[d] = per_date.get(d, 0) + 1
    if not per_date:
        return int(round(fallback)), (f"no dated cells in {since}..{on}; budget "
                                      "= sum of arm capacities (structural)")
    dates = sorted(per_date)
    mean = sum(per_date.values()) / len(dates)
    return int(round(mean)), (f"mean family cells per data day over "
                              f"{len(dates)} dated day(s) in {since}..{on} "
                              "on bg_progress (measured throughput)")


def day_budget(cells_by_arm: Mapping[str, int], *, n_effects: int
               ) -> Tuple[int, str]:
    """R-CL475-1: the daily arms at capacity under the 21-bar re-ask floor,
    from the live arm table. (budget, basis). No daily arm queued reads 0 and
    says so; it is never filled from elsewhere."""
    cap = capacity_per_arm(cells_by_arm, n_effects=n_effects)
    daily = sorted(a for a in cap if a.split("@", 1)[1] == DAY_BUDGET_INTERVAL)
    total = sum(cap[a] for a in daily)
    terms = "; ".join(f"{a} {int(cells_by_arm[a])} x {n_effects} / {REASK_BARS} "
                      f"= {cap[a]:.1f}" for a in daily)
    if not daily:
        return 0, ("R-CL475-1 (addendum 1024): no daily arm is queued, so the "
                   "day budget is 0 (never filled from another figure)")
    return int(round(total)), (
        f"R-CL475-1 (addendum 1024): the daily arms at capacity under the "
        f"{REASK_BARS}-bar re-ask floor, from the live arm table: {terms}; "
        f"sum {total:.1f}")


def spent_on_day(progress_rows: Sequence[Mapping], plans: Sequence[Mapping],
                 *, on: str) -> Tuple[Dict[str, int], str]:
    """Cells already charged on run day `on`, by arm. Counted on the progress
    ledger from the FIRST plan of that day (`progress_rows_at_start`), so a
    sweep that died before its end row still counts. A first plan without
    that field (written before F07) falls back to the day's sweep-end rows,
    said so."""
    first = next((p for p in plans if p.get("kind") == "plan"
                  and p.get("run_on") == on), None)
    out: Dict[str, int] = {}
    if first is None:
        return out, f"no plan yet on {on}: nothing spent"
    start = first.get("progress_rows_at_start")
    if isinstance(start, int) and 0 <= start <= len(progress_rows):
        for r in progress_rows[start:]:
            if is_charged(r):
                arm = arm_of_cell_key(str(r.get("cell", "")))
                if arm is not None:
                    out[arm] = out.get(arm, 0) + 1
        return out, (f"charged family cells on the progress ledger from row "
                     f"{start} (the first plan of {on})")
    for p in plans:
        if p.get("kind") == "sweep_end" and p.get("run_on") == on:
            for a, n in (p.get("run_by_arm") or {}).items():
                out[a] = out.get(a, 0) + int(n)
    return out, (f"the first plan of {on} carries no progress offset: the "
                 "day's sweep-end run counts (a sweep that died is not counted)")


# ------------------------------------------------------------------- quota

def odds_from_store(odds_store: Optional[Mapping]) -> Dict[Tuple[str, str], float]:
    out: Dict[Tuple[str, str], float] = {}
    for k, v in ((odds_store or {}).get("odds") or {}).items():
        if "|" in k and isinstance(v, Mapping) and isinstance(v.get("mean"), (int, float)):
            f, b = k.split("|", 1)
            out[(f, b)] = float(v["mean"])
    return out


def quota_rows(progress_path, *, bucket_of: Mapping[str, str],
               effects: Sequence[str], odds: Mapping[Tuple[str, str], float],
               spent: set) -> Tuple[List[dict], dict]:
    buckets = sorted(set(bucket_of.values()) | {"unbucketed"})
    try:
        matrix = coverage_matrix(progress_path, bucket_of=bucket_of)
    except Exception as exc:
        return [], {"error": f"{type(exc).__name__}: {exc}"[:160]}
    rows = [dict(r) for r in quota_queue(matrix, families=list(effects),
                                         buckets=buckets, presence_odds=odds)]
    pending = [r for r in rows if (r["family"], r["bucket"]) not in spent]
    return pending, {"matrix_cells": len(matrix), "queue": len(rows),
                     "already_spent_this_phase": len(rows) - len(pending),
                     "cap": PHASE_QUOTA_CAP,
                     "charged_to": "KU+UU tier share (P-R37); reported, "
                                   "UU has no lane in this loop"}


#: F332 / CL-1413: what makes a quota row OWED this sweep.
QUOTA_REACH_BASIS = (
    "CL-1413: a quota row is owed only where a member of its bucket queued this "
    "sweep may be created (screening_stage.resolve(...).creation_allowed: "
    "creation refuses FAIL only, CL-39 sub-ruling 2); a row with no such member "
    "is UNREACHABLE this sweep, named with its refused members, never owed, and "
    "asked again on the next plan")


def quota_members(bucket: str, *, bucket_of: Mapping[str, str],
                  queued: Sequence[Tuple[str, bool]]) -> List[str]:
    """The queued members of `bucket` that may carry a quota look, in queue
    order, each once. `queued` is the sweep's (symbol, creation_allowed)
    pairs. A refused member never carries a look: creation refuses it before
    any look (F332 / CL-1413). The bucket of a symbol with no cut entry is
    "unbucketed", the spend site's own default."""
    out: List[str] = []
    for sym, ok in queued:
        if ok and bucket_of.get(sym, "unbucketed") == bucket and sym not in out:
            out.append(sym)
    return out


def split_quota(quota: Tuple[List[dict], dict], *, bucket_of: Mapping[str, str],
                queued: Sequence[Tuple[str, bool]]) -> Tuple[List[dict], dict]:
    """F332 / CL-1413: `quota_rows`' output split into the rows OWED this
    sweep and the rows no queued member can carry. The owed rows are returned
    as the quota's rows; the unreachable ones are reported beside them with
    their reason and refused members. An errored quota passes through."""
    rows, rep = quota
    if "error" in rep:
        return quota
    refused: Dict[str, List[str]] = {}
    for sym, ok in queued:
        b = bucket_of.get(sym, "unbucketed")
        if not ok and sym not in refused.setdefault(b, []):
            refused[b].append(sym)
    owed, unreachable = [], []
    for r in rows:
        b = r["bucket"]
        if quota_members(b, bucket_of=bucket_of, queued=queued):
            owed.append(dict(r))
            continue
        ref = refused.get(b, [])
        why = (f"every queued member is refused at creation: {', '.join(ref[:5])}"
               if ref else "no member of the bucket is queued this sweep")
        unreachable.append(dict(r, why=why, refused_members=ref[:5]))
    return owed, dict(rep, owed=len(owed), unreachable=unreachable,
                      unreachable_count=len(unreachable),
                      reach_basis=QUOTA_REACH_BASIS)


# -------------------------------------------------------------------- plan

def build_plan(*, progress_rows: Sequence[Mapping], cells_by_arm: Mapping[str, int],
               n_effects: int, tick_ordinal: int, on: str, phase: str,
               density_gate: Tuple[bool, str], quota: Tuple[List[dict], dict],
               budget_override: Optional[int] = None,
               split: Optional[Mapping[str, float]] = None,
               split_basis: str = "R-CL-14 opening split",
               cap_split: Optional[Mapping[str, float]] = None,
               day: Optional[Mapping] = None,
               control_share: float = 0.0) -> dict:
    """`day` (R-CL475-1): {"budget", "basis", "spent", "spent_basis"} from
    `day_budget` and `spent_on_day`. With it, this sweep water-fills what the
    day has left, each arm clamped to its own capacity left today. Without it
    (or with `budget_override`), the old per-sweep path, unchanged."""
    fold = fold_arms(progress_rows)
    for arm in cells_by_arm:                       # a queued arm never seen
        fold.setdefault(arm, {"looks": 0, "finds": 0, "refused": 0})
    split = dict(split or OPENING_SPLIT)
    cap_split = dict(cap_split or split)    # R-CL48-1's switchback arm, when one runs
    indices, pool = arm_indices(fold)
    focus, shadow, focus_note = focus_and_shadow(fold, pool, tick_ordinal=tick_ordinal)
    sh = shares(indices, focus, shadow)
    cap = capacity_per_arm(cells_by_arm, n_effects=n_effects)
    for arm in fold:
        cap.setdefault(arm, 0.0)
    day_block = None
    if budget_override is not None:
        budget, budget_basis = int(budget_override), "override supplied by the caller"
        ctrl = control_block(budget, sum(cells_by_arm.values()), share=control_share,
                             tick_ordinal=tick_ordinal)
        cells = water_fill(sh, budget - ctrl["cells"], cap)
    elif day is not None:
        b_day = int(day["budget"])
        spent = {a: int(n) for a, n in dict(day.get("spent") or {}).items()}
        spent_total = sum(spent.values())
        budget = max(0, b_day - spent_total)
        cap_left = {a: max(0.0, cap[a] - spent.get(a, 0)) for a in cap}
        ctrl = control_block(budget, sum(cells_by_arm.values()), share=control_share,
                             tick_ordinal=tick_ordinal)
        cells = water_fill(sh, budget - ctrl["cells"], cap_left)
        budget_basis = (f"R-CL475-1: what the day has left, {b_day} - "
                        f"{spent_total} charged earlier on {on} = {budget}")
        day_block = {"budget": b_day, "basis": str(day.get("basis", "")),
                     "spent_before": spent_total, "spent_by_arm": spent,
                     "spent_basis": str(day.get("spent_basis", "")),
                     "remaining": budget, "mode": "daily (R-CL475-1)"}
    else:
        budget, budget_basis = budget_per_sweep(progress_rows, on=on,
                                                fallback=sum(cap.values()))
        ctrl = control_block(budget, sum(cells_by_arm.values()), share=control_share,
                             tick_ordinal=tick_ordinal)
        cells = water_fill(sh, budget - ctrl["cells"], cap)
    q_rows, q_rep = quota
    ok, why = density_gate
    # F217 / CL-1065 (R-2): recorded beside `finds`, read by nothing that decides
    fi = find_instruments(progress_rows)
    arms = {}
    for arm in sorted(fold):
        looks, finds = fold[arm]["looks"], fold[arm]["finds"]
        arms[arm] = {
            "looks": looks, "finds": finds,
            "find_instruments": fi.get(arm, 0),
            "yield_per_cell": (finds / looks) if looks else None,
            "index": indices[arm].value, "index_basis": indices[arm].basis,
            "capacity_per_day": cap[arm], "share": sh[arm], "cells": cells[arm],
            "role": "focus" if arm in focus else "shadow",
            "mvt_leave": arm not in focus,
            "refused": int(fold[arm].get("refused", 0)),
            "tier_cells": tier_caps(cells[arm], cap_split),
            "queued_cells": int(cells_by_arm.get(arm, 0)),
        }
    return {
        "kind": "plan", "run_on": on, "tick_ordinal": tick_ordinal,
        "phase": phase, "budget_per_sweep": budget, "budget_basis": budget_basis,
        "budget_day": day_block,
        # F283 / CL-1652 (addendum 2039): the no-learning control's cells, taken
        # off the budget BEFORE the learner water-fills the rest.
        "control": ctrl,
        "pool_yield_per_cell": pool, "arms": arms,
        "focus": focus, "shadow": {"slice": SHADOW_SLICE, "arms": shadow,
                                   "rotation_seed": tick_ordinal,
                                   "cells": sum(cells[a] for a in shadow),
                                   "floor_cells": int(round(SHADOW_SLICE * (budget - ctrl["cells"]))),
                                   "overflow_cells": max(0, sum(cells[a] for a in shadow)
                                                         - int(round(SHADOW_SLICE * (budget - ctrl["cells"])))),
                                   "overflow_note": ("cells above the 10% floor are "
                                                     "the water-filling overflow from "
                                                     "focus arms at capacity (item 9: "
                                                     "'capacity-aware water-filling as "
                                                     "in the MC')"),
                                   "note": focus_note},
        "quota": {"rows": q_rows if ok else [], "deferred_rows": [] if ok else q_rows,
                  "density_gate": {"authorised": ok, "reason": why}, **q_rep},
        "unparsed_rows": count_unparsed(progress_rows),
        "tier_split": {SHORT[t]: float(split[t]) for t in TIERS},
        "tier_split_basis": split_basis,
        "tier_caps_applied": True,
        "tier_reserve": {"uu_lane": UU_LANE_IN_LOOP, "policy": RESERVE_POLICY},
        "tier_note": ("R-CL-14 split APPLIED per arm as tier caps (F07 / "
                      "CL-53); this loop spawns known_known and known_unknown "
                      "only, so the UU share is released per R-F07-1"),
        "class_mix": class_mix(sh),
        "basis": PLAN_BASIS,
    }


def class_mix(shares_: Mapping[str, float]) -> Dict[str, float]:
    """The same yield measure, aggregated to class — for the targeting
    table's class mix (R-A's last clause)."""
    out: Dict[str, float] = {}
    for arm, s in shares_.items():
        cls = arm.split("@", 1)[0]
        out[cls] = out.get(cls, 0.0) + s
    tot = sum(out.values()) or 1.0
    return {c: v / tot for c, v in sorted(out.items())}


def interleave_by_class(rows: Sequence, class_shares: Mapping[str, float],
                        class_of_row) -> List:
    """A stable interleave of the table rows so classes appear in
    proportion to their shares — a REORDER, never a drop; a class with
    no share keeps its rows at the end in their original order."""
    by_cls: Dict[str, List] = {}
    for r in rows:
        by_cls.setdefault(class_of_row(r), []).append(r)
    emitted = {c: 0 for c in by_cls}
    out: List = []
    total = len(rows)
    while len(out) < total:
        best, best_deficit = None, None
        for c, q in by_cls.items():
            if emitted[c] >= len(q):
                continue
            share = class_shares.get(c, 0.0)
            deficit = share * (len(out) + 1) - emitted[c]
            key = (deficit, share, -sorted(by_cls).index(c))
            if best is None or key > best_deficit:
                best, best_deficit = c, key
        out.append(by_cls[best][emitted[best]])
        emitted[best] += 1
    return out


# ------------------------------------------------------------ the MC rule

def mc_shares(stats: Mapping[str, Sequence[int]], *, tick_ordinal: int
              ) -> Dict[str, float]:
    """The shipped rule in the MC's terms: stats = arm -> [passes, cells]."""
    fold = {a: {"looks": int(v[1]), "finds": int(v[0])} for a, v in stats.items()}
    indices, pool = arm_indices(fold)
    focus, shadow, _ = focus_and_shadow(fold, pool, tick_ordinal=tick_ordinal)
    return shares(indices, focus, shadow)


# ------------------------------------------------------------- persistence

def read_plans(path) -> List[dict]:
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


def quota_spent_in_phase(plans: Sequence[Mapping], phase: str) -> set:
    spent = set()
    for p in plans:
        if p.get("kind") == "sweep_end" and p.get("phase") == phase:
            for f, b in p.get("quota_spent", []):
                spent.add((f, b))
    return spent


def append(path, row: Mapping) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
