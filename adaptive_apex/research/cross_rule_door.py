"""KC4's bar, counted across the RULES tried on one instrument (CL-219, F08).

**THE GAP, NAMED BEFORE THE BUILD (R3).** CL-219: *"no live door's bar rises
with the number of rules tried on an instrument."* The creation judge's
`final` is `g1 PASSED and kc4`, and KC4's SPA pool is the candidate family's
OWN grid. Many rules are judged on one instrument (up to 12 families on one
cell in the judged stores, 2026-10-14) and each is accepted on its own, so a
theme's variants (addendum 533 R3, *"each a counted trial"*) and the
library's earlier looks (CL-11 (4), *"every earlier look counts toward the
multiple-testing bar"*) enter only `effective_trials`, which feeds g2, which
gates nothing since addendum 621. What the estate does in this door's
absence: the theme cap is the only cross-rule control.

THE RULING THIS IMPLEMENTS, AND THE ONE IT DOES NOT RE-OPEN
============================================================
**R-KILL-4 (Hussain, 2026-08-22)** rules KC4's pool: *"EVERY CONFIGURATION
COMPARED IN THE RUN — for a swept strategy, its own grid plus every other
configuration the same act evaluated"*, with alpha 0.05, block 5.0, 10,000
resamples and seed 20260821. The judge read "the same act" as one judge
call. This door reads it as the sweep's act on the instrument: every rule
the plan admits there, at the configuration it is screened at. Level,
block, resamples and seed are R-KILL-4's, unchanged; the method is
R-KILL-1's SPA, unchanged.

WHY THE CANDIDATE MUST CLEAR THE BAR ITSELF (measured, pre-registered)
=====================================================================
`scripts/mc_cl219_design.py` (`artifacts/cl219_cross_rule_kc4_2026-10-14/`,
two rounds, two seeds each). R-KILL-4's pool read LITERALLY into the global
SPA (D1) failed its own error rate in every world: a null rule rides another
rule's edge through the maximum. Only D2 — the candidate's own studentised
mean against the bootstrapped maximum over the pool
(`hansen_spa.spa_candidate_test`) — held KC4's claimed rate (any null rule
passing <= 5% + 2 se) in all nine worlds on both seeds, under the screen's
selection on the development window as well. A pool of only the rules that
REACHED the judge, and a pool without the candidate's own grid, both
breached (round 2): the pool is the PLANNED set, never the survivors.
**The price is power**: the edge rule's pass rate fell from ~0.19 to ~0.08
in those worlds. That is the cost of the door making the claim R-KILL-1
gives it — *"SPA asks whether the result is luck"* — across the search that
was actually run; it is stated, not hidden.

LOOKS THAT CANNOT BE SEEN
=========================
SPA takes series, never a count (`hansen_spa`: *"a pool that cannot be
produced cannot be faked"*). The library's earlier looks (CL-11 (4)) and any
admitted rule whose returns could not be computed are counted by a
WEIGHTED BONFERRONI split of the level (Holm 1979; weights proportional to
counts): the seen pool is tested at alpha * m_seen / (m_seen + u), each
unseen look notionally at alpha / (m_seen + u). The union bound keeps the
whole family at alpha; nothing unseen is invented into the SPA.

POLICY — R-F08-2, SELF-RESOLVED AND PROVISIONAL
===============================================
`CROSS_RULE_POLICY = "GATE"`: the door reaches `final` in one direction (it
can only lower a pass), like CL-140's clamp. CL-11 (4) rules that earlier
looks count toward THE multiple-testing bar, and a door that only records
would leave that ruling unmet. Reverting is one word, `"RECORD"`, and the
judged row says which policy decided. Hussain's to confirm.

DETERMINISM
===========
No clock. The seed is R-KILL-4's, threaded by the caller.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import hansen_spa as HS

POLICY_GATE = "GATE"
POLICY_RECORD = "RECORD"
#: R-F08-2 — self-resolved 2026-10-14, PROVISIONAL pending Hussain's confirm.
#: R1 — BASIS: CL-11 (4) (ruled 2026-10-12) requires earlier looks to count
#: toward the multiple-testing bar; a recorded-only door meets no bar.
CROSS_RULE_POLICY = POLICY_GATE

PASSED = "PASSED"
FAILED = "FAILED"
CANNOT_EVALUATE = "CANNOT_EVALUATE"
NOT_CONSULTED = "NOT_CONSULTED"


class CrossRuleMisuse(Exception):
    """The door was asked for something it must not answer."""


def split_level(alpha: float, seen_models: int, unseen: int) -> float:
    """Weighted Bonferroni: the seen pool's share of `alpha`.

    `seen_models` counts the candidate and every model in its pool; `unseen`
    every look that was taken and cannot be reproduced as a series.
    """
    if not 0.0 < alpha < 1.0:
        raise CrossRuleMisuse(f"alpha={alpha} is not a significance level")
    if seen_models < 1 or unseen < 0:
        raise CrossRuleMisuse(f"seen={seen_models}, unseen={unseen}")
    return alpha * seen_models / (seen_models + unseen)


@dataclass(frozen=True)
class RulePool:
    """The other rules the plan admits on this instrument, as series.

    `series` maps a rule key (``family|k=v,...``) to its development-window
    returns, aligned to the candidate's; `unseen` names each admitted rule
    that could not be reproduced and why; `prior_looks` is CL-11 (4)'s count
    of the library's earlier configurations on this (family, instrument).
    """

    series: Mapping[str, Sequence[float]]
    unseen: Tuple[Tuple[str, str], ...] = ()
    prior_looks: int = 0
    admitted: Tuple[str, ...] = ()


@dataclass(frozen=True)
class PoolUnavailable:
    """The live loop TRIED to build the pool and could not. Distinct from
    `None` (a direct caller that never asked): under GATE this refuses, for
    `apply`'s reason — found by the 2026-10-14 break test, where a raised
    pool reached the judge as `None` and the door let the candidate through."""

    reason: str


@dataclass(frozen=True)
class CrossRuleVerdict:
    state: str
    p_candidate: Optional[float]
    p_global: Optional[float]
    level: Optional[float]
    alpha: float
    pool_size: int
    rules_seen: Tuple[str, ...]
    rules_unseen: Tuple[Tuple[str, str], ...]
    prior_looks: int
    argmax: Optional[str]
    policy: str
    reason: str = ""
    resamples: Optional[int] = None
    extra: dict = field(default_factory=dict)

    @property
    def gates(self) -> bool:
        return self.policy == POLICY_GATE and self.state != NOT_CONSULTED

    def as_record(self) -> dict:
        return {"state": self.state, "p_candidate": self.p_candidate,
                "p_global": self.p_global, "level": self.level,
                "alpha": self.alpha, "pool_size": self.pool_size,
                "rules_seen": list(self.rules_seen),
                "rules_unseen": [list(u) for u in self.rules_unseen],
                "prior_looks": self.prior_looks, "argmax": self.argmax,
                "policy": self.policy, "gates": self.gates,
                "resamples": self.resamples, "reason": self.reason,
                "method": "Hansen consistent recentring, single-step maximum "
                          "(Romano-Wolf; Step-SPA step 1); weighted Bonferroni "
                          "for unseen looks", **self.extra}


def not_consulted(reason: str, *, alpha: float = HS.KC4_SIGNIFICANCE_LEVEL,
                  policy: str = CROSS_RULE_POLICY) -> CrossRuleVerdict:
    return CrossRuleVerdict(NOT_CONSULTED, None, None, None, alpha, 0, (), (),
                            0, None, policy, reason)


def evaluate(*, candidate: str, candidate_dev: Sequence[float],
             own_grid_dev: Mapping[str, Sequence[float]], rules: RulePool,
             alpha: float, block_length: float, resamples: int, seed: int,
             policy: str = CROSS_RULE_POLICY) -> CrossRuleVerdict:
    """The door. Every parameter but `policy` is required, R-KILL-2's rule."""
    if policy not in (POLICY_GATE, POLICY_RECORD):
        raise CrossRuleMisuse(f"policy {policy!r}")
    pool = {f"grid:{k}": list(v) for k, v in own_grid_dev.items()}
    for k, v in rules.series.items():
        pool[f"rule:{k}"] = list(v)
    unseen = tuple(rules.unseen)
    u = len(unseen) + int(rules.prior_looks)
    seen_rules = tuple(sorted(rules.series))
    if not rules.series and u == 0:
        # Nothing ACROSS rules to count: the plan admits no other rule here and
        # the library looked at none. R-KILL-4's own-grid door then decides
        # alone, unchanged — this door must not re-cut a ruled KC4 on a cell
        # where CL-219 has nothing to say (break test, 2026-10-14).
        return not_consulted("no other rule admitted on this instrument and no "
                             "earlier look: R-KILL-4's own-grid KC4 stands alone",
                             alpha=alpha, policy=policy)
    if not pool:
        return CrossRuleVerdict(
            CANNOT_EVALUATE, None, None, None, alpha, 0, seen_rules, unseen,
            int(rules.prior_looks), None, policy,
            "no pool: neither the candidate's grid nor any other rule could be "
            "produced as a series", resamples)
    level = split_level(alpha, len(pool) + 1, u)
    try:
        res = HS.spa_candidate_test(
            candidate=candidate, candidate_returns=list(candidate_dev),
            pool_returns=pool, block_length=block_length,
            resamples=resamples, seed=seed)
    except HS.SPAMisuse as exc:
        return CrossRuleVerdict(
            CANNOT_EVALUATE, None, None, level, alpha, len(pool), seen_rules,
            unseen, int(rules.prior_looks), None, policy,
            f"SPAMisuse: {str(exc)[:200]}", resamples)
    passed = res.p_candidate <= level
    return CrossRuleVerdict(
        PASSED if passed else FAILED, res.p_candidate, res.p_global, level,
        alpha, len(pool), seen_rules, unseen, int(rules.prior_looks),
        res.argmax, policy,
        (f"candidate p {res.p_candidate:.4f} {'<=' if passed else '>'} level "
         f"{level:.4f} over {len(pool)} models ({len(seen_rules)} other rules, "
         f"{len(own_grid_dev)} grid members; {u} unseen looks)"),
        resamples, {"candidate_statistic": res.candidate_statistic,
                    "global_statistic": res.global_statistic})


def apply(verdict: CrossRuleVerdict, final: bool) -> Tuple[bool, str]:
    """Lower `final` only. A door that cannot evaluate under GATE refuses:
    a bar that cannot be computed is not a bar that was cleared."""
    if not verdict.gates or not final:
        return final, ""
    if verdict.state == PASSED:
        return True, ""
    return False, (f"cross-rule KC4 {verdict.state}: {verdict.reason}"
                   " (CL-219; R-F08-2 GATE)")
