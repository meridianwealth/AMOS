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

EARLIER LOOKS, WEIGHTED BY EFFECTIVE BREADTH (R-F08-2's limit (i))
=================================================================
The library's earlier looks on a (family, instrument) are configurations of
ONE rule on ONE instrument, so they are correlated with each other and a
raw count treats them as independent: at 30 looks the break test measured
GATE losing 75% of true edges (`artifacts/breaktest_provisionals_2026-10-14/
f08/report.md`, world A3). They are now counted by their effective breadth
AT THE TAIL the level reads, `effective_looks`: the k looks of one family
are one Bonferroni block whose share is the exact probability that ANY of
them crosses the per-look threshold, under an equicorrelated Gaussian at
`rho_floor` — the LEAST correlated pair of that family's visible grid on
this instrument, at its one-sided Fisher lower 95% bound. Slepian's
inequality (1962): Gaussians at least that correlated have a maximum no
more likely to cross, so the block's share is an upper bound and the
family stays at alpha. **Not the participation ratio**: PR is a variance
breadth (R-F24-1's statistic), and at the tail it under-counts — 30 looks
at rho 0.85 are 1.4 by PR and 6.3 at the level (measured,
`scripts/mc_f08_ratified_limits.py`, whose PR plant goes RED on the
family-wise rate). A family whose grid cannot be produced as two or more
series counts its looks raw, named. The assumption carried: the library's
earlier configurations are at least as correlated as the hunt grid's least
correlated pair on the same instrument.

DRIFT-REFUSED (R-F08-2's limit (ii))
====================================
A refusal is classed DRIFT-REFUSED when the instrument's buy-and-hold
explains the candidate over the development window: the candidate's mean
is positive, the buy-and-hold mean is positive, and the share of the
candidate's mean carried by its exposure (beta times the buy-and-hold mean,
OLS) is at least `DRIFT_SHARE_MIN`. RECORDED ONLY: the class changes no
decision, so the forward record can test the refusals (the break test's
A1 world: GATE refuses 70% of drift-only rules, and both real refusals on
AMD had the shape). Without a buy-and-hold series the class is
UNMEASURED, never REFUSED by default.

POLICY — R-F08-2, RATIFIED (ledger addendum 715, Hussain, 2026-10-15)
=====================================================================
`CROSS_RULE_POLICY = "GATE"`: the door reaches `final` in one direction (it
can only lower a pass), like CL-140's clamp. Ratified AS A STATED COST
CHOICE, not as a consequence of CL-11 (4): its pre-registered break test
refuted the wording that it follows from CL-11 (4) — at the central world
GATE gives up about 2.4 true edges per false pass removed, about 1 at the
estate's near-null base rate. The two limits above are part of the ruling.
It RE-OPENS if the own-grid KC4 pass rate on judged rows rises above
`REOPEN_OWN_GRID_PASS_RATE` (`own_grid_pass_rate` reads it). Reverting is
one word, `"RECORD"`, and the judged row says which policy decided.

DETERMINISM
===========
No clock. The seed is R-KILL-4's, threaded by the caller.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from statistics import NormalDist
from typing import Iterable, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import hansen_spa as HS

POLICY_GATE = "GATE"
POLICY_RECORD = "RECORD"
#: R-F08-2 — RATIFIED by Hussain 2026-10-15 (ledger addendum 715) as a STATED
#: COST CHOICE with two limits (earlier looks by effective breadth;
#: DRIFT-REFUSED recorded). R1 — BASIS: the ruling; the break test that
#: forced its wording is `artifacts/breaktest_provisionals_2026-10-14/f08/`.
CROSS_RULE_POLICY = POLICY_GATE
#: R1 — BASIS: addendum 715, verbatim: "It re-opens if the own-grid KC4 pass
#: rate rises above 0.22" (the simulated pi .05 rate; the estate measured 18.2%).
REOPEN_OWN_GRID_PASS_RATE = 0.22
#: R1 — CHOSEN A PRIORI: "explains" read as AT LEAST HALF of the candidate's
#: mean carried by its buy-and-hold exposure; the gate measures its sorting.
DRIFT_SHARE_MIN = 0.5
#: R1 — CHOSEN A PRIORI: the one-sided Fisher-z bound on the least-correlated
#: grid pair, at 95% (z 1.645): a LOWER correlation only widens the count.
RHO_FLOOR_Z = 1.6448536269514722

REFUSED = "REFUSED"
DRIFT_REFUSED = "DRIFT-REFUSED"
UNMEASURED = "UNMEASURED"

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


_N = NormalDist()


def _pearson(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    n = min(len(x), len(y))
    if n < 3:
        return None
    mx, my = sum(x[:n]) / n, sum(y[:n]) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x[:n], y[:n]))
    sxx = sum((a - mx) ** 2 for a in x[:n])
    syy = sum((b - my) ** 2 for b in y[:n])
    if sxx <= 0.0 or syy <= 0.0:
        return None
    return sxy / math.sqrt(sxx * syy)


def rho_floor(grid: Mapping[str, Sequence[float]]) -> Optional[float]:
    """The least-correlated pair of a family's visible grid, at its one-sided
    Fisher lower 95% bound, clamped to [0, 0.999]. None where fewer than two
    usable series exist, or a member is constant: the caller then counts the
    looks raw."""
    series = [list(v) for v in grid.values() if len(v) >= 4]
    if len(series) < 2:
        return None
    rs = []
    for i in range(len(series)):
        for j in range(i + 1, len(series)):
            r = _pearson(series[i], series[j])
            if r is None:
                return None              # a constant member: no floor is honest
            rs.append((r, min(len(series[i]), len(series[j]))))
    r, n = min(rs)
    r = max(min(r, 0.999999), -0.999999)
    lo = math.tanh(math.atanh(r) - RHO_FLOOR_Z / math.sqrt(max(n - 3, 1)))
    return min(max(lo, 0.0), 0.999)


def p_any_crosses(k: int, rho: float, q: float, nodes: int = 400) -> float:
    """P(max of k equicorrelated standard normals > q), by quadrature over the
    common factor. Exact for the model; the integrand is smooth."""
    if k <= 0:
        return 0.0
    if rho <= 0.0:
        return 1.0 - _N.cdf(q) ** k
    sr, se = math.sqrt(rho), math.sqrt(1.0 - rho)
    lo, hi = -8.5, 8.5
    h = (hi - lo) / nodes
    tot = 0.0
    for i in range(nodes + 1):
        f = lo + i * h
        w = ((0.5 if i in (0, nodes) else 1.0) * h * math.exp(-0.5 * f * f)
             / math.sqrt(2 * math.pi))
        tot += w * (1.0 - _N.cdf((q - sr * f) / se) ** k)
    return min(max(tot, 0.0), 1.0)


def effective_looks(alpha: float, fixed_count: float,
                    blocks: Sequence[Tuple[int, float]]
                    ) -> Tuple[float, Tuple[float, ...]]:
    """The weighted-Bonferroni total with each correlated block of earlier
    looks counted by its effective breadth at the level it is read at.

    `fixed_count` is every look counted at face value (the seen pool's models
    and the raw unseen looks); `blocks` is (k, rho_floor) per family. At the
    fixed point the per-look level a = alpha / total and each block's count
    is P(any of its k crosses z(1 - a)) / a, so the shares sum to exactly
    alpha. Iterated from the raw count downward; never above k, never below
    1 for a non-empty block.
    """
    if fixed_count < 1:
        raise CrossRuleMisuse(f"fixed_count={fixed_count}")
    effs = [float(k) for k, _ in blocks]
    for _ in range(200):
        total = fixed_count + sum(effs)
        a = alpha / total
        q = _N.inv_cdf(1.0 - a)
        new = [min(float(k), max(1.0, p_any_crosses(k, rho, q) / a))
               if k > 0 else 0.0 for k, rho in blocks]
        done = max((abs(x - y) for x, y in zip(new, effs)), default=0.0) < 1e-10
        effs = new
        if done:
            break
    return fixed_count + sum(effs), tuple(effs)


def drift_explanation(candidate_dev: Sequence[float],
                      buy_and_hold_dev: Sequence[float]) -> dict:
    """How much of the candidate's development mean its buy-and-hold exposure
    carries (OLS beta on the instrument's own returns, same bars)."""
    if len(candidate_dev) != len(buy_and_hold_dev) or len(candidate_dev) < 3:
        return {"state": UNMEASURED, "reason": "buy-and-hold not aligned with "
                "the candidate's development window"}
    c, b = list(candidate_dev), list(buy_and_hold_dev)
    n = len(c)
    mc, mb = sum(c) / n, sum(b) / n
    sbb = sum((x - mb) ** 2 for x in b)
    if sbb <= 0.0:
        return {"state": UNMEASURED, "reason": "buy-and-hold has no variance"}
    beta = sum((x - mb) * (y - mc) for x, y in zip(b, c)) / sbb
    a = mc - beta * mb
    resid = [y - a - beta * x for x, y in zip(b, c)]
    s2 = sum(e * e for e in resid) / max(n - 2, 1)
    se_a = math.sqrt(s2 * (1.0 / n + mb * mb / sbb)) if s2 > 0 else 0.0
    share = (beta * mb / mc) if mc > 0 else None
    explains = bool(mc > 0 and mb > 0 and beta > 0 and share is not None
                    and share >= DRIFT_SHARE_MIN)
    return {"state": "MEASURED", "beta": beta, "candidate_mean": mc,
            "buy_and_hold_mean": mb, "drift_share": share,
            "alpha_mean": a, "alpha_t": (a / se_a) if se_a > 0 else None,
            "bars": n, "explains": explains,
            "rule": (f"candidate mean > 0, buy-and-hold mean > 0, beta > 0 and "
                     f"beta x buy-and-hold mean >= {DRIFT_SHARE_MIN} of the "
                     f"candidate's mean")}


def own_grid_pass_rate(rows: Iterable[Mapping]) -> dict:
    """R-F08-2's re-open reading: the share of judged rows whose OWN-GRID KC4
    passed (`kc4_pass`). A row without that reading is not counted, and the
    count says how many were skipped."""
    n = passed = skipped = 0
    for r in rows:
        k = r.get("kc4_pass") if isinstance(r, Mapping) else None
        if not isinstance(k, bool):
            skipped += 1
            continue
        n += 1
        passed += k
    rate = (passed / n) if n else None
    return {"rows": n, "passed": passed, "skipped": skipped, "rate": rate,
            "threshold": REOPEN_OWN_GRID_PASS_RATE,
            "reopens": bool(rate is not None and rate > REOPEN_OWN_GRID_PASS_RATE)}


def _gate_era(row: Mapping) -> bool:
    """R-CL1139-1: a row is the GATE's when its OWN record says the GATE decided it (read from the
    row, never from a date, so a revert to RECORD stops the population growing by itself)."""
    xr = row.get("kc4_cross_rule") if isinstance(row, Mapping) else None
    return isinstance(xr, Mapping) and xr.get("policy") == POLICY_GATE


def _has_kc4(row: Mapping) -> bool:
    return isinstance(row, Mapping) and isinstance(row.get("kc4_pass"), bool)


def _standardised(gate_rows: Sequence[Mapping], pre_rows: Sequence[Mapping]) -> Optional[float]:
    """The GATE-era own-grid pass rate at the PRE-GATE family mix (direct standardisation; families
    present in both eras only). Describes how much of a rise is composition; decides nothing."""
    def by_fam(rows):
        d: dict = {}
        for r in rows:
            n, p = d.get(r.get("family"), (0, 0))
            d[r.get("family")] = (n + 1, p + bool(r["kc4_pass"]))
        return d
    g, p = by_fam(gate_rows), by_fam(pre_rows)
    num = den = 0.0
    for fam, (n0, _) in p.items():
        if fam in g and g[fam][0]:
            num += n0 * (g[fam][1] / g[fam][0])
            den += n0
    return (num / den) if den else None


def _clustered_lower_bound(rows: Sequence[Mapping]) -> Tuple[Optional[float], int]:
    """One-sided 95% lower bound on the pass rate, clustered by (instrument, interval), CR1 with
    t(G - 1) critical values (Cameron & Miller 2015, section VI: "One should at a minimum use
    T(G - 1) critical values"). (bound, clusters); None below two clusters."""
    n = len(rows)
    if not n:
        return None, 0
    rate = sum(bool(r["kc4_pass"]) for r in rows) / n
    g: dict = {}
    for r in rows:
        k = (r.get("instrument"), r.get("interval", "1d"))
        g[k] = g.get(k, 0.0) + (bool(r["kc4_pass"]) - rate)
    G = len(g)
    if G < 2:
        return None, G
    var = sum(v * v for v in g.values()) / (n * n) * G / (G - 1)
    from scipy.stats import t as _t
    return rate - float(_t.ppf(0.95, G - 1)) * math.sqrt(var), G


def reopen_reading(rows: Iterable[Mapping]) -> dict:
    """R-F08-2's re-open condition, read by R-CL1139-1 (self-resolved, its status kept in health/f08_reopen.py; research/R-CL1139-1-R-CL1210-1-
    four-steps.md section 3.2): the DECIDING reading is the own-grid KC4 pass rate on the rows the
    GATE decided (`_gate_era`), by the point estimate, against `REOPEN_OWN_GRID_PASS_RATE` (the
    ruling's own words). Printed beside it and deciding nothing: the cumulative rate over every row
    (`own_grid_pass_rate`), the clustered lower bound on the GATE-era rate, and the GATE-era rate at
    the pre-GATE family mix. Reading only: it never changes `CROSS_RULE_POLICY`, and whether the
    ruling is re-opened is Hussain's."""
    rows = list(rows)
    kc4 = [r for r in rows if _has_kc4(r)]
    gate = [r for r in kc4 if _gate_era(r)]
    pre = [r for r in kc4 if not isinstance(r.get("kc4_cross_rule"), Mapping)]
    n = len(gate)
    passed = sum(bool(r["kc4_pass"]) for r in gate)
    rate = (passed / n) if n else None
    met = bool(rate is not None and rate > REOPEN_OWN_GRID_PASS_RATE)
    bound, clusters = _clustered_lower_bound(gate)
    std = _standardised(gate, pre)
    cum = own_grid_pass_rate(rows)
    t = REOPEN_OWN_GRID_PASS_RATE
    sides = {"bound": bound is not None and bound > t, "standardised": std is not None and std > t,
             "cumulative": bool(cum["reopens"])}
    agree = [k for k, v in sides.items() if v == met]
    differ = [k for k, v in sides.items() if v != met]
    words = (f"deciding reading {'MET' if met else 'not met'}; "
             f"{', '.join(agree) or 'none'} agree; {', '.join(differ) or 'none'} differ")
    if met and not sides["standardised"]:
        words += ("; at the pre-GATE family mix the rate is not above the threshold, so the rise is "
                  "carried by the GATE era's family mix")
    return {"deciding": {"rows": n, "passed": passed, "rate": rate, "met": met, "threshold": t,
                         "population": "rows whose kc4_cross_rule.policy is GATE"},
            "cumulative": cum, "bound": bound, "clusters": clusters, "standardised": std,
            "pre_gate_rows": len(pre), "skipped": len(rows) - len(kc4), "agree": words}


@dataclass(frozen=True)
class RulePool:
    """The other rules the plan admits on this instrument, as series.

    `series` maps a rule key (``family|k=v,...``) to its development-window
    returns, aligned to the candidate's; `unseen` names each admitted rule
    that could not be reproduced and why; `prior_looks` is CL-11 (4)'s count
    of the library's earlier configurations on this (family, instrument).

    `prior_by_family` splits `prior_looks` per family, and `prior_grids` holds
    each such family's visible grid on this instrument, aligned to the
    candidate's development window, from which the looks' effective breadth
    is read (R-F08-2 limit (i)). Looks not split by family count raw.
    """

    series: Mapping[str, Sequence[float]]
    unseen: Tuple[Tuple[str, str], ...] = ()
    prior_looks: int = 0
    admitted: Tuple[str, ...] = ()
    prior_by_family: Tuple[Tuple[str, int], ...] = ()
    prior_grids: Mapping[str, Mapping[str, Sequence[float]]] = field(
        default_factory=dict)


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
    refusal_class: Optional[str] = None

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
                "refusal_class": self.refusal_class,
                "method": "Hansen consistent recentring, single-step maximum "
                          "(Romano-Wolf; Step-SPA step 1); weighted Bonferroni "
                          "for unseen looks, earlier looks by effective breadth "
                          "at the level (Slepian bound)", **self.extra}


def not_consulted(reason: str, *, alpha: float = HS.KC4_SIGNIFICANCE_LEVEL,
                  policy: str = CROSS_RULE_POLICY) -> CrossRuleVerdict:
    return CrossRuleVerdict(NOT_CONSULTED, None, None, None, alpha, 0, (), (),
                            0, None, policy, reason)


def evaluate(*, candidate: str, candidate_dev: Sequence[float],
             own_grid_dev: Mapping[str, Sequence[float]], rules: RulePool,
             alpha: float, block_length: float, resamples: int, seed: int,
             policy: str = CROSS_RULE_POLICY,
             buy_and_hold_dev: Optional[Sequence[float]] = None
             ) -> CrossRuleVerdict:
    """The door. Every parameter but `policy` and `buy_and_hold_dev` is
    required, R-KILL-2's rule. `buy_and_hold_dev` is the instrument's own
    returns over the candidate's development bars; it classes a refusal and
    decides nothing."""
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
    # R-F08-2 limit (i): earlier looks split by family count by effective
    # breadth at the level; the rest, and every unseen admitted rule, raw.
    m_seen = len(pool) + 1
    split_level(alpha, m_seen, u)            # the argument checks, unchanged
    by_fam = [(f, int(k)) for f, k in rules.prior_by_family if int(k) > 0]
    raw_prior = int(rules.prior_looks) - sum(k for _, k in by_fam)
    if raw_prior < 0:
        raise CrossRuleMisuse(f"prior_by_family sums above prior_looks "
                              f"({rules.prior_by_family} vs {rules.prior_looks})")
    blocks, breadth = [], []
    for f, k in by_fam:
        grid = rules.prior_grids.get(f) or {}
        rho = rho_floor(grid)
        if rho is None:
            raw_prior += k
            breadth.append({"family": f, "looks": k, "rho_floor": None,
                            "effective": float(k), "grid": len(grid),
                            "note": "grid not produced as two or more "
                                    "series: counted raw"})
        else:
            blocks.append((f, k, rho, len(grid)))
    fixed = m_seen + len(unseen) + raw_prior
    total, effs = effective_looks(alpha, fixed, [(k, r) for _, k, r, _ in blocks])
    for (f, k, rho, g), e in zip(blocks, effs):
        breadth.append({"family": f, "looks": k, "rho_floor": rho,
                        "effective": e, "grid": g})
    level = alpha * m_seen / total
    u_eff = total - m_seen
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
    extra = {"candidate_statistic": res.candidate_statistic,
             "global_statistic": res.global_statistic,
             "unseen_raw": u, "unseen_effective": u_eff,
             "prior_breadth": breadth}
    refusal = None
    if not passed:
        # R-F08-2 limit (ii): RECORDED ONLY — the class decides nothing.
        if buy_and_hold_dev is None:
            extra["drift"] = {"state": UNMEASURED,
                              "reason": "no buy-and-hold series was passed"}
            refusal = UNMEASURED
        else:
            extra["drift"] = drift_explanation(candidate_dev, buy_and_hold_dev)
            refusal = (UNMEASURED if extra["drift"]["state"] == UNMEASURED
                       else DRIFT_REFUSED if extra["drift"]["explains"]
                       else REFUSED)
    return CrossRuleVerdict(
        PASSED if passed else FAILED, res.p_candidate, res.p_global, level,
        alpha, len(pool), seen_rules, unseen, int(rules.prior_looks),
        res.argmax, policy,
        (f"candidate p {res.p_candidate:.4f} {'<=' if passed else '>'} level "
         f"{level:.4f} over {len(pool)} models ({len(seen_rules)} other rules, "
         f"{len(own_grid_dev)} grid members; {u} unseen looks, "
         f"{u_eff:.2f} effective)"),
        resamples, extra, refusal)


def apply(verdict: CrossRuleVerdict, final: bool) -> Tuple[bool, str]:
    """Lower `final` only. A door that cannot evaluate under GATE refuses:
    a bar that cannot be computed is not a bar that was cleared."""
    if not verdict.gates or not final:
        return final, ""
    if verdict.state == PASSED:
        return True, ""
    cls = f" [{verdict.refusal_class}]" if verdict.refusal_class else ""
    return False, (f"cross-rule KC4 {verdict.state}{cls}: {verdict.reason}"
                   " (CL-219; R-F08-2 GATE, ratified addendum 715)")
