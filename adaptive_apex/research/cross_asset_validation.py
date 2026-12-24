"""KC5 — clearing the bar on a MAJORITY of assets, where a majority is
counted in independent votes rather than in names.

**THE GAP, NAMED BEFORE THE BUILD (R3).** §6 KC5: *"the candidate must clear
KC1 on a majority of qualifying crash-inclusive assets, with correlated assets
down-weighted as fewer than one independent vote each."* It has been a bar
without a method since ratification, and `kill_criteria.KC5_MISSING` refuses
to evaluate it and says so.

**THE DOWN-WEIGHTING ALREADY EXISTED AND NOBODY CONNECTED IT.**
`compliance/shortlist.effective_count` implements §18's
`n / (1 + (n-1)·rho-bar)` and `cluster_count` finds independent blocs — both
built 2026-08-20 for the breadth work, both exactly what "fewer than one
independent vote each" means. This module IMPORTS them rather than
reimplementing: two implementations of §18 is R-002's shape, and the
shortlist's version already carries the date-alignment fix a second one would
be free to get wrong again.

WHAT A MAJORITY MEANS HERE
===========================
Ten assets that are really one stream must not outvote three that are
genuinely independent. So:

  * each asset's vote weight is **`1 / size of its own bloc`**;
  * the bar is **half the EFFECTIVE electorate**, not half the names.

At rho-bar 0 every asset is its own bloc, ten assets cast ten votes, and the
bar is five. Where three names form one bloc they share a single vote between
them, so they cannot carry a five-asset universe alone — which is exactly what
a name count gets wrong.

**A UNIFORM WEIGHT WAS TRIED FIRST AND IS MATHEMATICALLY INERT.** The first
draft weighted every asset by `effective_count / n`. That scales BOTH the
passing votes and the electorate by the same factor, so the majority test is
algebraically identical to the name count and can never disagree with it — the
test that caught it failed with "correlated names carried a majority". The
weight has to depend on WHICH bloc an asset is in, which is why
`shortlist.clusters()` (bloc membership, not just a count) was added the same
day.

**A KNOWN DEFECT IN KC5'S OWN UNIVERSE RULE, RAISED AND NOT RESOLVED.** §8
qualifies assets as *"top-10 coins by HISTORY LENGTH"*, and maximum drawdown
is monotonically non-decreasing in history length — so the qualifier
systematically penalises the longest-history assets on the very metric KC1
measures. `length_comparability_warning()` reports it on every evaluation.
Fixing it is a §46.3/§51 act, not this build.

*Dated correction, 2026-12-24 (F01 / CL-1682, session A12):* the SIGN above is wrong for
the VOTE. Drawdown does grow with span, but KC1 votes on a ratio against buy-and-hold on
the same span, and measured on KC1's own rule (`scripts/mc_rcl1672_1_kc5_span.py`,
pre-registered 55d5636b, M1 on six seeds, grade E world) a longer span makes a member MORE
likely to pass on the same edge (+0.18 to +0.27). The defect stands (span moves the vote),
in the other direction: a history-length rank favours passing. The text above is kept as
written, for the record.

DETERMINISM
===========
No clock, no randomness. Correlations come from the shortlist's date-aligned
primitive, so the same series always give the same electorate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from adaptive_apex.compliance.shortlist import (
    ShortlistMisuse,
    clusters,
    effective_count,
    mean_pairwise_correlation,
)

#: Share of the EFFECTIVE electorate a candidate must carry.
#:
#: R1 — BASIS: **primary source cited**, §6 KC5's own word "majority". Stated
#: as a constant rather than inlined so that a future ruling raising the bar
#: is a one-line, visible change.
MAJORITY = 0.5

#: Fewest assets before a cross-asset claim is made at all.
#:
#: R1 — BASIS: **chosen a priori.** Three, matching
#: `cross_sectional.MIN_UNIVERSE_FOR_CLAIM`: with two, "a majority of assets"
#: is one asset, and any single result carries it.
MIN_ASSETS = 3


class CrossAssetMisuse(Exception):
    """KC5 was evaluated in a way that cannot be answered."""


@dataclass(frozen=True)
class AssetVote:
    asset: str
    cleared_kc1: bool
    weight: float


@dataclass(frozen=True)
class CrossAssetResult:
    """KC5's verdict, in effective votes."""

    votes: tuple
    rho_bar: Optional[float]
    effective_electorate: Optional[float]
    clusters: Optional[int]
    notes: tuple = field(default_factory=tuple)

    @property
    def nominal_passes(self) -> int:
        return sum(1 for v in self.votes if v.cleared_kc1)

    @property
    def effective_passes(self) -> float:
        return sum(v.weight for v in self.votes if v.cleared_kc1)

    @property
    def nominal_majority(self) -> bool:
        """What a NAME COUNT would have said. Reported for contrast only —
        this is the answer KC5 exists to refuse."""
        return self.nominal_passes > len(self.votes) * MAJORITY

    @property
    def passed(self) -> Optional[bool]:
        """KC5's actual verdict. None where rho-bar could not be measured —
        an unmeasurable electorate is not a failed vote."""
        if self.effective_electorate is None:
            return None
        return self.effective_passes > self.effective_electorate * MAJORITY

    @property
    def disagrees_with_name_count(self) -> bool:
        """**The case KC5 was written for**: a name-count majority that the
        effective count refuses, because the winners move together."""
        return self.passed is not None and self.passed != self.nominal_majority

    def summary(self) -> str:
        if self.passed is None:
            return f"KC5 NOT MEASURABLE: {'; '.join(self.notes)}"
        verdict = "PASS" if self.passed else "FAIL"
        flag = (" · DISAGREES WITH NAME COUNT"
                if self.disagrees_with_name_count else "")
        return (f"KC5 {verdict}: {self.effective_passes:.2f} of "
                f"{self.effective_electorate:.2f} effective votes "
                f"(nominal {self.nominal_passes}/{len(self.votes)}, "
                f"rho-bar {self.rho_bar:.3f}, {self.clusters} blocs){flag}")

    @property
    def effective_electorate_is_blocs(self) -> bool:
        """The electorate IS the bloc count — asserted so a future edit
        cannot quietly return to a uniform weight, which cannot disagree with
        a name count and therefore implements nothing."""
        return (self.clusters is not None
                and self.effective_electorate == float(self.clusters))


def length_comparability_warning(history_lengths: dict) -> Optional[str]:
    """Unequal spans make KC1 votes incomparable (F01 / CL-1682, corrected
    2026-12-24: this said §8's qualifier penalises the assets it selects for).

    Maximum drawdown grows with history, but KC1 compares the strategy's
    return-per-maxDD with buy-and-hold's on the same span, and under an edge
    the longer span passes MORE often (scripts/mc_rcl1672_1_kc5_span.py).
    """
    if not history_lengths:
        return None
    lo, hi = min(history_lengths.values()), max(history_lengths.values())
    if lo <= 0 or hi / lo < 1.5:
        return None
    return (f"LENGTH-COMPARABILITY DEFECT: histories span {lo} to {hi} bars "
            f"({hi / lo:.1f}x). Span moves the KC1 vote: under an edge a "
            "longer history passes MORE often (measured, "
            "scripts/mc_rcl1672_1_kc5_span.py, CL-1682) — and §8 qualifies "
            "assets BY history length. Raised 2026-08-21; a §46.3/§51 act, "
            "not repaired here.")


def evaluate(*, kc1_by_asset: dict, returns: dict,
             history_lengths: Optional[dict] = None) -> CrossAssetResult:
    """KC5 over a set of assets.

    `kc1_by_asset` maps asset -> whether it cleared KC1.
    `returns` maps asset -> {date: return}, for the correlation that sets the
    vote weights. Dated keys are required by the shortlist primitive, which
    refuses a bare sequence — a positional alignment silently pairs different
    calendar days and reported rho-bar 0.449 where the truth was 0.619.
    """
    if len(kc1_by_asset) < MIN_ASSETS:
        raise CrossAssetMisuse(
            f"KC5 needs at least {MIN_ASSETS} assets; {len(kc1_by_asset)} "
            "given. With two, 'a majority of assets' is one asset and any "
            "single result carries it.")
    missing = set(kc1_by_asset) - set(returns)
    if missing:
        raise CrossAssetMisuse(
            f"no return series for {sorted(missing)}. An asset that votes "
            "without a series would be weighted as fully independent, which "
            "is the assumption KC5 exists to refuse.")

    notes = []
    warning = length_comparability_warning(history_lengths or {})
    if warning:
        notes.append(warning)

    measurable = {a: returns[a] for a in kc1_by_asset}
    rho = eff = blocs = None
    weights = {a: 1.0 for a in kc1_by_asset}
    try:
        rho = mean_pairwise_correlation(measurable)
        blocs_found = clusters(measurable)
        blocs = len(blocs_found)
        # **PER-BLOC, NOT UNIFORM.** Each bloc casts one vote, shared by its
        # members. Three names moving together are one opinion held three
        # times, and §6's "fewer than one independent vote each" is exactly
        # that. The electorate is the number of blocs.
        for bloc in blocs_found:
            for asset in bloc:
                weights[asset] = 1.0 / len(bloc)
        eff = float(blocs)
    except ShortlistMisuse as exc:
        notes.append(f"rho-bar unmeasurable: {exc}")
        eff = None

    votes = tuple(AssetVote(asset=a, cleared_kc1=bool(kc1_by_asset[a]),
                            weight=weights[a])
                  for a in sorted(kc1_by_asset))

    result = CrossAssetResult(votes=votes, rho_bar=rho,
                              effective_electorate=eff, clusters=blocs,
                              notes=tuple(notes))
    if result.disagrees_with_name_count:
        notes.append(
            "THE NAME COUNT AND THE EFFECTIVE COUNT DISAGREE — this is the "
            "case KC5 was written for: assets that move together cannot "
            "outvote independent ones by being numerous.")
        result = CrossAssetResult(votes=votes, rho_bar=rho,
                                  effective_electorate=eff, clusters=blocs,
                                  notes=tuple(notes))
    return result
