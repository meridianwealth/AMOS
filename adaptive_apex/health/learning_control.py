"""A no-learning control for creation's allocator (F283 / CL-1652, session A2). ~~UNWIRED.~~
*(Dated note, 2026-12-24: R-CL1652-1 RULED by Hussain, ledger addendum 2039, 65% learning against
35% no-learning control. The draw is now WIRED: `hunt_allocation.CONTROL_SHARE` and the creation
sweep call `control_uniform`. `weekly_report` below is the weekly comparison, and it states no
verdict: the tier-change rule is still his. The text below describes the module as built, before the
ruling.)*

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
# The weekly comparison (CL-1652, R-CL1652-1 RULED, ledger addendum 2039). Read-only, decides nothing.
# --------------------------------------------------------------------------

NO_RULE_YET = ("no verdict: the weekly tier-change rule and the expectation it tests are not yet "
               "ruled (ledger addendum 2039 leaves them OPEN); a weekly p-value read without a "
               "sequential rule inflates false positives (Johari et al. 2022), so these numbers move "
               "nothing")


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


def weekly_report(progress_rows) -> dict:
    """Looks and finds of the learned and control arms per ISO week and cumulative, from the
    creation progress rows that carry a `control` tag (rows before the wiring carry none and are
    counted apart). A look is a charged, non-relook family cell (`hunt_allocation`'s own rule)."""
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
    return {"weeks": {w: _read(c) for w, c in sorted(weeks.items())},
            "cumulative": _read(total), "untagged_looks": untagged, "verdict": None,
            "note": NO_RULE_YET}
