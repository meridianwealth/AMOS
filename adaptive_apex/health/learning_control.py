"""A no-learning control for creation's allocator (F283 / CL-1652, session A2). ~~UNWIRED.~~
*(Dated note, 2026-12-24: R-CL1652-1 RULED by Hussain, ledger addendum 2039, 65% learning against
35% no-learning control. The draw is now WIRED: `hunt_allocation.CONTROL_SHARE` and the creation
sweep call `control_uniform`. `weekly_report` below is the weekly comparison, and it states no
verdict: the tier-change rule is still his. The text below describes the module as built, before the
ruling.)*
*(Dated note, 2026-12-24, CL-1691: R-CL1652-2 RULED by Hussain, ledger addendum 2048 — R adopted,
rho_min 1.25, fresh evidence for each tier step, the judge-reach read reported only. The engine
(`find_factor`, `EProcess`, `next_tier`) is moved here unchanged from `scripts/mc_r_cl1652_2_tier.py`,
`tier_state` is R-B as `scripts/mc_r_cl1652_2_restart.py` simulated it, and the sweep reads its control
share from `tier_state` through `hunt_allocation.control_share_now`. `weekly_report` states the
standing product's verdict when it is given a read date. The phase-read `verdict` and
`HORIZON_READS` stay, serving the R-CL1652-1 gate only.)*

THE GAP, NAMED BEFORE THE BUILD (R3). No arm of creation runs without the learner. H32's "improving"
compares the focus arms with their own earlier rate (`learning_health._improving_trend`), and the
fabric's "win share" compares two learned posteriors. The shadow slice is the residual of the MVT focus
(`hunt_allocation.focus_and_shadow`), so it loses whenever any find exists: measured 2026-12-24, 25
finds in 34,157 focus looks against 0 in 133,353 (research/R-CL1652-1-learning-efficacy.md step 1).
Nothing can say that learning makes creation find more.

WHAT THIS IS. Pure functions for the design recommended in that note's section 3 (D): a seeded control
draw that no learned quantity moves, the one-sided exact conditional binomial test of finds per look
(learned against control), and the three-state verdict under a Bonferroni spend over a fixed horizon of
phase reads. **Nothing on the sweep's path calls it**: moving creation looks into a control arm is a new
number in a decision path (the share c), which is Hussain's. The gate
`scripts/mc_r_cl1652_1_control.py` imports it.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The draw is a hash, so it is deterministic (S8) and
reproducible from the record alone; it takes no yield, index, credit or rank argument, so the
temptation to steer it is unrepresentable (tier_budget's construction); the verdict names HARMS as well
as WORKS; and a horizon that ends INCONCLUSIVE says "learning not shown" with its counts, never "not yet
powered".

THE NUMBERS, WITH THEIR BASIS (R1).
  * `ALPHA = 0.05` over `HORIZON_READS = 8` phase reads, Bonferroni: the R-F07-2 precedent
    (`tier_budget`, ruled in addendum 764's design), chosen a priori; repeated reads of a fixed-horizon
    test otherwise inflate false positives (Johari et al. 2022, graded A in the note's step 2).
  * c is NOT here: it is the caller's, and the note's step 4 measures which c has power.

STATED LIMITS.
  * The exact conditional test is conservative at small counts (it spends less alpha than nominal).
  * It compares FINDS, the yield learner's outcome; paper outcomes need the paper leg (years at today's
    pace, the note's section 3 (5)).
"""
from __future__ import annotations

import hashlib
import math
import statistics
from typing import Optional

ALPHA = 0.05
HORIZON_READS = 8

WORKS, HARMS, INCONCLUSIVE = "WORKS", "HARMS", "INCONCLUSIVE"


class LearningControlMisuse(Exception):
    """Raised rather than answered, where answering would invent a fact."""


def control_uniform(seed: int, tick_ordinal: int, cell: str) -> float:
    """A deterministic uniform in [0, 1) from (seed, tick ordinal, cell): sha256, never a random draw."""
    h = hashlib.sha256(f"{seed}|{tick_ordinal}|{cell}".encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") / 2 ** 64


def is_control(seed: int, tick_ordinal: int, cell: str, c: float) -> bool:
    """True when this cell's look this tick is a CONTROL look, with probability c."""
    if not 0.0 <= c < 1.0:
        raise LearningControlMisuse(f"control share {c} must be in [0, 1)")
    return control_uniform(seed, tick_ordinal, cell) < c


def _binom_sf(k: int, n: int, p: float) -> float:
    """P(X >= k) for X ~ Binomial(n, p), summed exactly in log space."""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    lp, lq = math.log(p), math.log1p(-p)
    terms = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq
             for i in range(k, n + 1)]
    m = max(terms)
    return min(1.0, math.exp(m) * sum(math.exp(t - m) for t in terms))


def conditional_p(finds_learned: int, looks_learned: int, finds_control: int, looks_control: int,
                  direction: str = "greater") -> Optional[float]:
    """One-sided exact conditional p-value: given k finds in both arms, the learned arm's share is
    Binomial(k, n_L / (n_L + n_C)) when the rates are equal. "greater" tests learned > control,
    "less" learned < control. None when either arm has no looks or no find exists: unmeasured."""
    if looks_learned <= 0 or looks_control <= 0:
        return None
    k = finds_learned + finds_control
    if k == 0:
        return None
    share = looks_learned / (looks_learned + looks_control)
    if direction == "greater":
        return _binom_sf(finds_learned, k, share)
    if direction == "less":
        return _binom_sf(finds_control, k, 1.0 - share)
    raise LearningControlMisuse(f"direction {direction!r} must be 'greater' or 'less'")


def verdict(finds_learned: int, looks_learned: int, finds_control: int, looks_control: int,
            alpha: float = ALPHA, horizon_reads: int = HORIZON_READS) -> str:
    """One phase read: WORKS, HARMS or INCONCLUSIVE at alpha / horizon_reads each side."""
    if horizon_reads < 1:
        raise LearningControlMisuse("a horizon needs at least one read")
    level = alpha / horizon_reads
    g = conditional_p(finds_learned, looks_learned, finds_control, looks_control, "greater")
    if g is not None and g < level:
        return WORKS
    s = conditional_p(finds_learned, looks_learned, finds_control, looks_control, "less")
    if s is not None and s < level:
        return HARMS
    return INCONCLUSIVE


# --------------------------------------------------------------------------
# R, the weekly tier rule (CL-1691; R-CL1652-2 RULED by Hussain, ledger addendum 2048).
# The engine below is MOVED UNCHANGED from scripts/mc_r_cl1652_2_tier.py (blob 9c8cedda), the gate
# that simulated it; tests/test_cl1691_tier_rule.py pins the two copies equal. Its numbers, with their
# basis (R1): TIERS 0.35 is Hussain's (addendum 2039), 0.20 / 0.10 / 0.05 chosen a priori (halving to
# a standing 0.05 floor, R-CL1652-2 section 3); RHO_GRID chosen a priori (section 3); ALPHA_SIDE is
# ALPHA split two ways; RHO_MINS are the values the gate reported, kept so the tracked grid is the
# simulated one; RHO_MIN 1.25 is Hussain's ("start with 1.25", addendum 2048).
# --------------------------------------------------------------------------

TIERS = (0.35, 0.20, 0.10, 0.05)
RHO_GRID = (1.5, 2.0, 3.0, 5.0, 10.0)
ALPHA_SIDE = 0.025
RHO_MINS = (1.25, 1.5, 2.0)
_TRACK = tuple(sorted(set(RHO_GRID) | {1.0 / r for r in RHO_GRID} | {1.0} | set(RHO_MINS)))
RHO_MIN = 1.25


def find_factor(rho: float, s: float, learned: bool) -> float:
    """The likelihood of a find's arm under rate ratio rho, over its likelihood under equal rates.
    A find falls in the learned arm with probability rho s / (rho s + 1 - s)."""
    d = rho * s + 1.0 - s
    return (rho / d) if learned else (1.0 / d)


class EProcess:
    """Cumulative log likelihood of every find's arm under each tracked rho, at its week's s."""

    def __init__(self):
        self.L = {r: 0.0 for r in _TRACK}
        self.n = 0

    def add(self, s: float, learned: bool) -> None:
        if not 0.0 < s < 1.0:
            raise ValueError(f"learned share {s} must be in (0, 1)")
        for r in _TRACK:
            d = r * s + 1.0 - s
            self.L[r] += math.log((r * s / d) if learned else ((1.0 - s) / d))
        self.n += 1

    def _mix(self, alts, base) -> float:
        lb = self.L[base]
        return statistics.fmean(math.exp(self.L[a] - lb) for a in alts)

    def works(self) -> bool:
        return self._mix(RHO_GRID, 1.0) >= 1.0 / ALPHA_SIDE

    def harms(self) -> bool:
        return self._mix(tuple(1.0 / r for r in RHO_GRID), 1.0) >= 1.0 / ALPHA_SIDE

    def meets(self, rho_min: float) -> bool:
        alts = tuple(r for r in _TRACK if r > rho_min)
        return self._mix(alts, rho_min) >= 1.0 / ALPHA_SIDE

    def below(self, rho_min: float) -> bool:
        alts = tuple(r for r in _TRACK if r < rho_min)
        return self._mix(alts, rho_min) >= 1.0 / ALPHA_SIDE


def next_tier(c: float, ep: EProcess, rho_min: float) -> float:
    """R: one tier down when the always-valid lower bound on rho reaches rho_min; else hold."""
    if c not in TIERS:
        raise ValueError(f"control share {c} is not a tier {TIERS}")
    i = TIERS.index(c)
    if ep.meets(rho_min) and i + 1 < len(TIERS):
        return TIERS[i + 1]
    return c


TIER_BASIS = ("R-CL1652-2 RULED by Hussain (ledger addendum 2048): R with rho_min 1.25 and fresh "
              "evidence for each tier step. The step product takes the finds made at the current "
              "tier, read at the end of each completed ISO week; meets(1.25) steps one tier "
              "(0.35, 0.20, 0.10, 0.05 floor) and restarts it. The standing product takes every "
              "find and is never restarted: WORKS is reported, HARMS and below-expectation go to "
              "Hussain and move no tier. Each find's learned share s is its own sweep's share of "
              "tagged looks. The judge-reach read is reported only. Gate: "
              "scripts/mc_r_cl1652_2_restart.py")


def _reads(ep: EProcess) -> dict:
    return {"finds": ep.n, "works": ep.works(), "harms": ep.harms(), "below": ep.below(RHO_MIN)}


def tier_state(progress_rows, *, on: str) -> dict:
    """R-B's state on the creation progress record alone, as of the read date `on` (never the wall
    clock, S8): the control share the next sweep runs at, every step taken, the standing product's
    reads, the judge-reach read, and what goes to Hussain. Only ISO weeks before `on`'s week are read,
    so a tier is fixed for a whole week. A look counts as `weekly_report` counts it; a row whose tag
    names no sweep (`tick`) cannot give its find a share and is counted apart."""
    from adaptive_apex.research.cost_relook import is_relook_row
    from adaptive_apex.research.hunt_allocation import arm_of_cell_key, is_charged
    now_week = _week(on)
    if now_week is None:
        raise LearningControlMisuse(f"read date {on!r} is not an ISO date")
    sweeps: dict = {}
    untagged = 0
    for r in progress_rows:
        cell = str(r.get("cell", ""))
        if "|" not in cell or arm_of_cell_key(cell) is None or not is_charged(r) or is_relook_row(r):
            continue
        tag = r.get("control")
        arm = tag.get("arm") if isinstance(tag, dict) else None
        if arm not in ("learned", "control"):
            continue
        tick = tag.get("tick")
        wk = _week(r.get("t", ""))
        if not isinstance(tick, int) or wk is None:
            untagged += 1
            continue
        sw = sweeps.setdefault(tick, {"week": wk, "learned": 0, "control": 0, "finds": [],
                                      "judged": []})
        sw["week"] = min(sw["week"], wk)
        sw[arm] += 1
        out = str(r.get("outcome", ""))
        if "FINAL PASS" in out:
            sw["finds"].append(arm == "learned")
        if out.startswith("judged") or "FINAL PASS" in out:
            sw["judged"].append(arm == "learned")
    standing, step, judge = EProcess(), EProcess(), EProcess()
    c, steps, uninformative = TIERS[0], [], 0
    weeks = sorted({sw["week"] for sw in sweeps.values() if sw["week"] < now_week})
    by_week: dict = {}
    for tick in sorted(sweeps):
        by_week.setdefault(sweeps[tick]["week"], []).append(sweeps[tick])
    for wk in weeks:
        for sw in by_week[wk]:
            n = sw["learned"] + sw["control"]
            s = sw["learned"] / n
            if not 0.0 < s < 1.0:
                uninformative += len(sw["finds"])
                continue
            for a in sw["finds"]:
                standing.add(s, a)
                step.add(s, a)
            for a in sw["judged"]:
                judge.add(s, a)
        if c != TIERS[-1] and step.meets(RHO_MIN):
            steps.append({"week": wk, "from": c, "to": next_tier(c, step, RHO_MIN), "finds": step.n})
            c = steps[-1]["to"]
            step = EProcess()
    st = _reads(standing)
    to_hussain = []
    if st["harms"]:
        to_hussain.append({"read": "HARMS", "finds": st["finds"],
                           "why": "the learned arm finds less often than the no-learning control"})
    if st["below"]:
        to_hussain.append({"read": "BELOW_EXPECTATION", "finds": st["finds"],
                           "why": f"the rate ratio is shown below rho_min {RHO_MIN}"})
    return {"c": c, "tier": TIERS.index(c), "rho_min": RHO_MIN, "steps": steps,
            "step_product_finds": step.n, "standing": st,
            "judge_reach": {**_reads(judge), "moves_tier": False},
            "to_hussain": to_hussain, "uninformative_finds": uninformative,
            "untagged_looks": untagged, "weeks_read": [weeks[0], weeks[-1]] if weeks else [],
            "read_on": str(on)[:10], "basis": TIER_BASIS}


# --------------------------------------------------------------------------
# The weekly comparison (CL-1652, R-CL1652-1 RULED, ledger addendum 2039). Read-only, decides nothing.
# --------------------------------------------------------------------------

NO_RULE_YET = ("no verdict without a read date: the rule (R, ruled in ledger addendum 2048 on the "
               "split of addendum 2039) reads completed ISO weeks before a date; a weekly p-value "
               "read without a sequential rule inflates false positives (Johari et al. 2022), so "
               "these counts alone move nothing")
RULE_NOTE = ("verdict = the standing product of R (ledger addendum 2048): always-valid at every "
             "weekly read; the p-values beside it are descriptive and move nothing")


def _week(t: str) -> Optional[str]:
    import datetime as _dt
    try:
        d = _dt.date.fromisoformat(str(t)[:10])
    except ValueError:
        return None
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def _arm_counts() -> dict:
    return {"learned": {"looks": 0, "finds": 0}, "control": {"looks": 0, "finds": 0}}


def _read(c: dict) -> dict:
    lo, co = c["learned"], c["control"]
    per_k = lambda a: (round(1000.0 * a["finds"] / a["looks"], 4) if a["looks"] else None)  # noqa: E731
    return {**c, "finds_per_1000": {"learned": per_k(lo), "control": per_k(co)},
            "p_learned_greater": conditional_p(lo["finds"], lo["looks"], co["finds"], co["looks"],
                                               "greater"),
            "p_learned_less": conditional_p(lo["finds"], lo["looks"], co["finds"], co["looks"],
                                            "less")}


def weekly_report(progress_rows, on: Optional[str] = None) -> dict:
    """Looks and finds of the learned and control arms per ISO week and cumulative, from the
    creation progress rows that carry a `control` tag (rows before the wiring carry none and are
    counted apart). A look is a charged, non-relook family cell (`hunt_allocation`'s own rule).
    Given a read date `on` (CL-1691), it also carries R's `tier_state` as `rule`, and `verdict` is
    the standing product's: HARMS, WORKS or INCONCLUSIVE."""
    progress_rows = list(progress_rows)
    from adaptive_apex.research.cost_relook import is_relook_row
    from adaptive_apex.research.hunt_allocation import arm_of_cell_key, is_charged
    weeks: dict = {}
    total = _arm_counts()
    untagged = 0
    for r in progress_rows:
        cell = str(r.get("cell", ""))
        if "|" not in cell or arm_of_cell_key(cell) is None or not is_charged(r) or is_relook_row(r):
            continue
        tag = r.get("control")
        arm = tag.get("arm") if isinstance(tag, dict) else None
        if arm not in ("learned", "control"):
            untagged += 1
            continue
        wk = _week(r.get("t", ""))
        if wk is None:
            continue
        find = "FINAL PASS" in str(r.get("outcome", ""))
        for c in (weeks.setdefault(wk, _arm_counts()), total):
            c[arm]["looks"] += 1
            c[arm]["finds"] += int(find)
    out = {"weeks": {w: _read(c) for w, c in sorted(weeks.items())},
           "cumulative": _read(total), "untagged_looks": untagged, "verdict": None,
           "note": NO_RULE_YET}
    if on is not None:
        rule = tier_state(progress_rows, on=on)
        st = rule["standing"]
        out.update(rule=rule, note=RULE_NOTE,
                   verdict=HARMS if st["harms"] else WORKS if st["works"] else INCONCLUSIVE)
    return out
