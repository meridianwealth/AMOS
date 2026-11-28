"""The research budget by prior strength — 50/35/15, re-ruled only on survival.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spec's `tier_budget` node — the
station that decides where the loop's tries go — existed only as a line in
the YAML. R-CL-14 rules the numbers and the mechanics; nothing implemented
either.

THE OPENING SPLIT IS A RULING, NOT A MEASUREMENT
=================================================
R1 — BASIS: **primary source cited** — R-CL-14: *"the opening trial-budget
split is 50/35/15 across KK/KU/UU."* The register's entry marks it "RULING,
not measured", and this module carries it the same way: a constant with the
ruling's id on it, never a tunable.

RE-RULING: SURVIVAL COUNTS, SHRUNK, FLOORED — AND REFUSED UNTIL RULED
======================================================================
R-CL-14: re-ruled each phase from realised forward SURVIVAL COUNTS — never
returns or P&L, consistent with the no-rotation rule — SHRUNK toward the
opening prior, and not at all until a minimum forward count exists per tier.

Three consequences, each enforced:

* **The input type admits only counts.** `re_rule` takes integers per tier —
  spawned and survived — and there is no argument a return series could
  arrive through. The temptation is unrepresentable, the same construction as
  the shape map's score-free lookup.
* **The minimum forward count is REQUIRED with provenance** — it is on the
  spec's own `unmeasured_numbers` list, and a default here would measure it
  silently. Below the minimum on ANY tier, the whole re-ruling refuses:
  re-ruling two tiers on evidence and one on its prior would move budget
  between them on asymmetric information.
* **The shrinkage weight is REQUIRED with provenance** — R-CL-14 names the
  direction ("shrunk toward the opening prior") and no weight, exactly as
  R-CL-18's shrinkage rulings name direction without figure. A hard-coded
  weight would be a threshold set by a build.

The arithmetic, once admitted: each tier's survival RATE is blended with its
prior share — `share = w * prior + (1 - w) * rate_normalised` — and the
result renormalised so the three still sum to one. Rates, not raw counts,
so a tier that was given more tries does not win budget merely for having
been given more tries.

DETERMINISM
===========
Pure arithmetic. No clock, no randomness, no I/O. The switchback's
assignment is a hash of (seed, phase, sweep pair), never a random draw.

R-CL48-1 — WHEN THE LOOP APPLIES A RE-RULED SPLIT ITSELF (F07, 2026-11-02)
==========================================================================
Ruled by Hussain 2026-10-16 as the design (ledger addendum 764, *"yes"*):
once every tier holds the floor's tries, the loop applies `re_rule`'s split
ONLY when an exact test on the cumulative per-tier counts rejects equal
survival at 0.05 spent over the phases' looks AND the best tier's rate is at
least 1.5x the worst's, and never in the phase after a move. Every applied
split is assessed by a switchback (half of each phase's sweeps, seeded, at
50/35/15) read WORKS / HARMS / INCONCLUSIVE on its 95% one-sided bound; HARMS
reverts. `homogeneity_p` and `material` are ported line for line from the
ruled gate `scripts/mc_cl48_tier_rerule.py` (pinned equal by
tests/test_f07_hunt_allocator.py), and so are LOOK_ALPHA, MATERIALITY,
COOLDOWN_PHASES, HORIZON_LOOKS, SWITCHBACK_WINDOW_PHASES and SWITCHBACK_Z —
each R1 basis: that gate's pre-registration (sha1 e377b81c and its addendum
64b20115), ruled in 764.

Two readings of the ruled words, PROVISIONAL (IN FORCE, AWAITING
PRESENTATION), each break-tested in scripts/mc_f07_hunt_allocator.py:
  R-F07-2  "0.05 spent over the phases' looks" is the gate's Bonferroni over
           its 8-phase horizon; a look is a phase whose every tier holds the
           floor. After the 8th look the alpha is spent and the split HOLDS;
           a new horizon is a ruling.
  R-F07-3  The switchback runs only while the split differs from 50/35/15
           (there is nothing to compare otherwise); its window is the gate's
           two phases from the move, read at the first decision after it.

KNOWN GAPS, carried from addendum 764 and the F07 research (not re-opened):
at ~860 tries a quarter the switchback reads INCONCLUSIVE nearly always; an
exact conditional test spends less alpha than nominal (Lydersen et al. 2009);
the two halves draw on one cell pool (interference a switchback does not
cover, Bojinov et al. 2023). And until a UU lane runs (register row L22(b))
the UU tier holds 0 tries, so every decision reads REFUSED at the floor.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from typing import Iterable, List, Mapping, Optional, Sequence

#: R-CL-14's opening split. A RULING, not a measurement, and not a tunable.
OPENING_SPLIT = {"known_known": 0.50, "known_unknown": 0.35,
                 "unknown_unknown": 0.15}

TIERS = tuple(OPENING_SPLIT)


class TierBudgetMisuse(Exception):
    """The budget was asked to move on evidence it does not have."""


@dataclass(frozen=True)
class TierReRuling:
    """One phase's re-ruled split, and everything it rests on."""

    split: Mapping
    survival_rates: Mapping
    shrinkage_weight: float
    basis: str


def opening_split() -> dict:
    """The ruled opening. Returned as a copy so nobody edits the ruling."""
    return dict(OPENING_SPLIT)


def re_rule(*, spawned: Mapping, survived: Mapping,
            minimum_forward_count: int,
            minimum_forward_count_provenance: str,
            shrinkage_weight: float,
            shrinkage_weight_provenance: str) -> TierReRuling:
    """One phase's re-ruling, from survival counts alone."""
    if not (minimum_forward_count_provenance or "").strip():
        raise TierBudgetMisuse(
            "the minimum forward count is on the spec's unmeasured list; "
            "supplying one without provenance measures it silently (R1)")
    if not (shrinkage_weight_provenance or "").strip():
        raise TierBudgetMisuse(
            "R-CL-14 names the shrinkage DIRECTION and no weight; a weight "
            "without provenance is a threshold set by a build")
    if not 0.0 <= shrinkage_weight <= 1.0:
        raise TierBudgetMisuse(
            f"shrinkage weight {shrinkage_weight} is not a blend in [0, 1]")
    if set(spawned) != set(TIERS) or set(survived) != set(TIERS):
        raise TierBudgetMisuse(
            f"counts must cover exactly the three tiers {TIERS}; a missing "
            "tier would silently keep its prior while the others move")

    rates = {}
    for tier in TIERS:
        n, k = int(spawned[tier]), int(survived[tier])
        if k > n:
            raise TierBudgetMisuse(
                f"{tier}: {k} survived of {n} spawned — more survivors than "
                "tries is a counting defect, not a good phase")
        if n < minimum_forward_count:
            raise TierBudgetMisuse(
                f"{tier}: {n} forward strategies against a minimum of "
                f"{minimum_forward_count} ({minimum_forward_count_provenance}). "
                "The WHOLE re-ruling refuses — re-ruling two tiers on "
                "evidence and one on its prior would move budget between "
                "them on asymmetric information. The split stays at its "
                "prior until every tier clears the floor.")
        rates[tier] = k / n if n else 0.0

    total_rate = sum(rates.values())
    if total_rate == 0:
        # Every tier died. The evidence says nothing about RELATIVE merit,
        # and a 0/0/0 renormalisation would invent one. Hold the prior.
        return TierReRuling(
            split=opening_split(), survival_rates=dict(rates),
            shrinkage_weight=1.0,
            basis=("every tier's survival was zero: relative merit is "
                   "unmeasured, so the split holds at the opening prior — "
                   "shrinkage weight forced to 1.0, stated rather than "
                   "silently applied"))

    normalised = {t: rates[t] / total_rate for t in TIERS}
    blended = {t: shrinkage_weight * OPENING_SPLIT[t]
               + (1.0 - shrinkage_weight) * normalised[t] for t in TIERS}
    scale = sum(blended.values())
    split = {t: blended[t] / scale for t in TIERS}
    return TierReRuling(
        split=split, survival_rates=dict(rates),
        shrinkage_weight=shrinkage_weight,
        basis=(f"survival rates {rates} normalised and blended toward the "
               f"R-CL-14 prior at w={shrinkage_weight} "
               f"({shrinkage_weight_provenance}); counts, never P&L"))


# --------------------------------------------------- R-CL48-1 (F07, 2026-11-02)

#: R1 — basis: scripts/mc_cl48_tier_rerule.py's pre-registration, ruled in 764.
RERULE_ALPHA = 0.05
HORIZON_LOOKS = 8
LOOK_ALPHA = RERULE_ALPHA / HORIZON_LOOKS
MATERIALITY = 1.5
COOLDOWN_PHASES = 1
SWITCHBACK_WINDOW_PHASES = 2
SWITCHBACK_Z = 1.645
SWITCHBACK_SEED = 20261016          # the gate's seed; any fixed value would do


def homogeneity_p(k: Sequence[int], n: Sequence[int]) -> float:
    """p-value for equal survival across the three tiers from cumulative
    counts: the exact conditional multinomial test when any expected count is
    below 5, else the likelihood-ratio G against chi-square(2), whose survival
    function is exactly exp(-g/2). Ported from the ruled gate."""
    k = [float(x) for x in k]
    n = [float(x) for x in n]
    S, N = sum(k), sum(n)
    if S == 0 or S == N:
        return 1.0
    pi = [x / N for x in n]
    exp_s = [S * q for q in pi]
    exp_f = [(N - S) * q for q in pi]
    if min(min(exp_s), min(exp_f)) >= 5.0:
        obs = k + [a - b for a, b in zip(n, k)]
        exp = exp_s + exp_f
        g = 2.0 * sum(o * math.log(o / e) for o, e in zip(obs, exp) if o > 0)
        return float(math.exp(-g / 2.0))
    s = int(S)
    lpi = [math.log(q) if q > 0 else float("-inf") for q in pi]

    def lp(a: int, b: int) -> float:
        c = s - a - b
        tot = math.lgamma(s + 1) - math.lgamma(a + 1) - math.lgamma(b + 1) - math.lgamma(c + 1)
        for cnt, l in ((a, lpi[0]), (b, lpi[1]), (c, lpi[2])):
            if cnt:
                tot += cnt * l
        return tot
    ko = [int(x) for x in k]
    lobs = lp(ko[0], ko[1])
    tot = 0.0
    for a in range(s + 1):
        for b in range(s + 1 - a):
            v = lp(a, b)
            if v <= lobs + 1e-9:
                tot += math.exp(v)
    return float(min(1.0, tot))


def material(k: Sequence[int], n: Sequence[int], m: float) -> bool:
    r = [(float(a) + 0.5) / (float(b) + 1.0) for a, b in zip(k, n)]
    return max(r) / min(r) >= m


def _rate_ratio(k: Sequence[int], n: Sequence[int]) -> float:
    r = [(float(a) + 0.5) / (float(b) + 1.0) for a, b in zip(k, n)]
    return max(r) / min(r)


def _floor_defaults():
    from adaptive_apex.research import creation_feedback as cf   # no cycle at import
    return (cf.TIER_MIN_FORWARD, cf.TIER_MIN_BASIS,
            cf.TIER_SHRINKAGE, cf.TIER_SHRINK_BASIS)


def current_split(history: Sequence[Mapping]) -> dict:
    """The split in force: the newest decision row's, else the opening."""
    for row in reversed(list(history)):
        if isinstance(row.get("split"), Mapping):
            return {t: float(row["split"][t]) for t in TIERS}
    return opening_split()


def decide(*, spawned: Mapping, survived: Mapping, phase: str,
           history: Sequence[Mapping],
           minimum_forward_count: Optional[int] = None,
           minimum_forward_count_provenance: str = "",
           shrinkage_weight: Optional[float] = None,
           shrinkage_weight_provenance: str = "") -> dict:
    """R-CL48-1's decision for one phase, from cumulative counts.

    `history` is this record's earlier decision rows, oldest first. Returns a
    decision row: action REFUSED (a tier below the floor), HOLD (cooldown,
    alpha spent, not significant, or not material) or APPLY (with the split),
    the split in force after it, the test's p and ratio, and its look."""
    f, fb, w, wb = _floor_defaults()
    floor = int(minimum_forward_count if minimum_forward_count is not None else f)
    floor_basis = minimum_forward_count_provenance or fb
    weight = float(shrinkage_weight if shrinkage_weight is not None else w)
    weight_basis = shrinkage_weight_provenance or wb
    hist = [h for h in history if h.get("phase") != phase]
    split = current_split(hist)
    n = [int(spawned[t]) for t in TIERS]
    k = [int(survived[t]) for t in TIERS]
    row = {"phase": phase, "spawned": dict(zip(TIERS, n)),
           "survived": dict(zip(TIERS, k)), "split": split, "p": None,
           "ratio": None, "look": None, "floor": floor, "floor_basis": floor_basis,
           "rule": "R-CL48-1 (ledger addendum 764)"}
    low = [t for t, x in zip(TIERS, n) if x < floor]
    if low:
        row.update(action="REFUSED", reason=(
            f"below the floor of {floor} tries on {', '.join(low)} "
            f"({floor_basis}); the split holds"))
        return row
    prev_phases = sorted({h.get("phase") for h in hist if h.get("phase")})
    if prev_phases:
        last = [h for h in hist if h.get("phase") == prev_phases[-1]][-1]
        if last.get("action") in ("APPLY", "REVERT"):
            row.update(action="HOLD", reason=(
                f"cooldown: the split moved in {prev_phases[-1]}; never in "
                f"the phase after a move ({COOLDOWN_PHASES} phase)"))
            return row
    looks = [int(h["look"]) for h in hist if isinstance(h.get("look"), int)]
    look = (max(looks) if looks else 0) + 1
    row["look"] = look
    if look > HORIZON_LOOKS:
        row.update(look=None, action="HOLD", reason=(
            f"alpha spent: {RERULE_ALPHA} over {HORIZON_LOOKS} looks is used "
            "(R-F07-2, provisional); a new horizon is a ruling"))
        return row
    p = homogeneity_p(k, n)
    ratio = _rate_ratio(k, n)
    row.update(p=p, ratio=ratio)
    if not material(k, n, MATERIALITY):
        row.update(action="HOLD", reason=(
            f"not material: best/worst {ratio:.3f} < {MATERIALITY}"))
        return row
    if not p < LOOK_ALPHA:
        row.update(action="HOLD", reason=(
            f"not significant: p {p:.4g} >= {LOOK_ALPHA} (look {look} of "
            f"{HORIZON_LOOKS})"))
        return row
    rr = re_rule(spawned=dict(zip(TIERS, n)), survived=dict(zip(TIERS, k)),
                 minimum_forward_count=floor,
                 minimum_forward_count_provenance=floor_basis,
                 shrinkage_weight=weight,
                 shrinkage_weight_provenance=weight_basis)
    new = {t: float(rr.split[t]) for t in TIERS}
    if max(abs(new[t] - split[t]) for t in TIERS) <= 1e-9:
        row.update(action="HOLD", reason="the re-ruled split equals the one in force")
        return row
    row.update(action="APPLY", split=new, reason=(
        f"p {p:.4g} < {LOOK_ALPHA} and best/worst {ratio:.3f} >= "
        f"{MATERIALITY}: re_rule's split applied; {rr.basis}"))
    return row


def switchback_baseline(*, seed: int, phase: str, sweep: int) -> bool:
    """Is this sweep a BASELINE sweep (run at 50/35/15)? Sweeps are paired
    (0,1), (2,3), ...; a hash of (seed, phase, pair) picks which of the two is
    the baseline, so each phase runs half its sweeps at each split, seeded."""
    pair = int(sweep) // 2
    h = hashlib.sha256(f"{seed}|{phase}|{pair}".encode("utf-8")).digest()
    first_is_baseline = bool(h[0] & 1)
    return first_is_baseline if int(sweep) % 2 == 0 else not first_is_baseline


def assess(*, applied: Mapping, baseline: Mapping, z: float = SWITCHBACK_Z) -> dict:
    """The switchback reading: gain in survivors per try, applied minus
    baseline, with its one-sided 95% bounds (the gate's E2, line for line).
    WORKS when the lower bound is above 0, HARMS when the upper is below 0,
    else INCONCLUSIVE; only HARMS reverts."""
    Na, ka = int(applied.get("tries", 0)), int(applied.get("survived", 0))
    Nb, kb = int(baseline.get("tries", 0)), int(baseline.get("survived", 0))
    if Na <= 0 or Nb <= 0:
        return {"reading": "INCONCLUSIVE", "keep": True, "gain": None,
                "lower": None, "upper": None,
                "reason": "one arm of the switchback has no tries yet"}
    pa, pb = (ka + 0.5) / (Na + 1), (kb + 0.5) / (Nb + 1)
    g = ka / Na - kb / Nb
    se = math.sqrt(pa * (1 - pa) / Na + pb * (1 - pb) / Nb)
    lo, hi = g - z * se, g + z * se
    reading = "WORKS" if lo > 0 else ("HARMS" if hi < 0 else "INCONCLUSIVE")
    return {"reading": reading, "keep": reading != "HARMS", "gain": g,
            "lower": lo, "upper": hi, "z": z,
            "tries": {"applied": Na, "baseline": Nb},
            "survived": {"applied": ka, "baseline": kb}}


def switchback_window(history: Sequence[Mapping], sweeps: Sequence[Mapping],
                      phase: str) -> Optional[dict]:
    """At a decision in `phase`: is an applied split's window complete?
    R-F07-3: the window is the SWITCHBACK_WINDOW_PHASES phases from the move;
    read at the first decision after them. Returns the reading and the
    REVERT row when it HARMS, else None while no window is due."""
    moves = [h for h in history if h.get("action") == "APPLY"]
    if not moves:
        return None
    mv = moves[-1]
    win = [s for s in sweeps if s.get("since") == mv.get("phase")]
    phases = sorted({s.get("phase") for s in win})
    if len(phases) < SWITCHBACK_WINDOW_PHASES or phase in phases:
        return None
    if any(h.get("assessed") == mv.get("phase") for h in history):
        return None

    def tot(arm):
        rows = [s for s in win if s.get("arm") == arm]
        return {"tries": sum(int(r.get("tries", 0)) for r in rows),
                "survived": sum(int(r.get("survived", 0)) for r in rows)}
    reading = assess(applied=tot("applied"), baseline=tot("baseline"))
    reading["assessed"] = mv.get("phase")
    return reading


def phase_plan(record: Mapping, *, spawned: Mapping, survived: Mapping,
               phase: str, sweep_in_phase: int,
               seed: int = SWITCHBACK_SEED) -> dict:
    """What this sweep runs, from the record of earlier decisions. Pure.

    Decides ONCE per phase (when the record holds no row for `phase`): a due
    switchback window is read first (HARMS -> REVERT to the opening split,
    which is itself a move), then R-CL48-1. While the split in force differs
    from the opening, the sweep's switchback arm is drawn by
    `switchback_baseline`; the split RUN is the opening on a baseline sweep.
    The split IN FORCE changes only at a phase's first sweep."""
    hist = [dict(h) for h in (record or {}).get("decisions", [])]
    sweeps = list((record or {}).get("sweeps", []))
    new: List[dict] = []
    if not any(h.get("phase") == phase for h in hist):
        sw = switchback_window(hist, sweeps, phase)
        moved = False
        if sw is not None:
            harms = sw["reading"] == "HARMS"
            row = {"phase": phase, "assessed": sw["assessed"], "switchback": sw,
                   "action": "REVERT" if harms else "KEEP",
                   "split": opening_split() if harms else current_split(hist),
                   "reason": ("switchback HARMS: reverted to 50/35/15 (R-CL48-1)"
                              if harms else
                              f"switchback {sw['reading']}: the split is kept"),
                   "rule": "R-CL48-1 (ledger addendum 764)"}
            new.append(row)
            moved = harms
        if not moved:
            new.append(decide(spawned=spawned, survived=survived, phase=phase,
                              history=hist + new))
    in_force = current_split(hist + new)
    since = None
    for h in hist + new:
        if h.get("action") == "APPLY":
            since = h.get("phase")
        elif h.get("action") == "REVERT":
            since = None
    differs = max(abs(in_force[t] - OPENING_SPLIT[t]) for t in TIERS) > 1e-9
    arm = None
    run = in_force
    if differs and since is not None:
        base = switchback_baseline(seed=seed, phase=phase, sweep=sweep_in_phase)
        arm = "baseline" if base else "applied"
        run = opening_split() if base else in_force
    return {"new_decisions": new, "split_in_force": in_force, "run_split": run,
            "switchback_arm": arm, "since": since}
