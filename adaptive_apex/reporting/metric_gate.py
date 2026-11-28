"""F23 / X1 (charter build order addendum 29; register B-055): the R-A1
reliability gate propagates to every metric DERIVED from a series it failed.

The measurer (`scripts/measure_strategy_metrics.py`) already decides whether a
strategy's price series is trustworthy - too many bars excised by the MAD
guard, or a net beyond any sane bound - and records `net_reliable` with a
`net_basis` that says why. Until now only `net` rendered that gate, so a
series the estate had itself declared untrustworthy still published a profit
factor, a return-to-drawdown, a max drawdown and six more figures as clean
digits. Measured 2026-09-22: S-BG-7903 showed **PF 99.00** and **Ret/DD
29,278.87** beside a net reading "UNRELIABLE - 866 of 9,561 bars implausible".

Every figure in that block comes out of the same `measure()` loop over the
same cleaned-but-still-implausible series: the equity curve gives net, cagr,
maxdd, retdd and stab; the closed trades give pf, win and trades; cc
correlates the strategy's returns with the same underlying; fit is a weighted
score of the others. **None of them is independent of the series**, so none of
them survives it.

The gate therefore replaces every derived figure with the estate's own mark
for a value that is not measured - an em dash - and the reason, while `net`
keeps the full basis. The NUMBERS are not destroyed: they stay in
`data/tester/strategy_metrics.json`, which is the record. What changes is
what the page is allowed to publish as a measurement.

Read side only; no clock, no store access.
"""
from __future__ import annotations

from typing import Dict, Mapping

#: Every metric computed from the price series inside `measure()` that the
#: CONTRACT allows to carry the mark. `net` is excluded: it carries the full
#: basis sentence instead of the short mark.
DERIVED = ("cagr", "pf", "retdd", "maxdd", "win", "stab", "cc")

#: Derived exactly as the others, and just as untrustworthy - but typed
#: `number` in l.schema.json, REQUIRED inside `metrics`, and the block forbids
#: additional properties, so neither the mark nor an omission is lawful today.
#: **CR-046 PROPOSED** (2026-09-22) asks for both to admit the mark. Until it
#: is signed these two still publish digits from a series the estate
#: distrusts, and that gap is stated rather than quietly closed.
PENDING_CONTRACT = ("trades", "fit")

#: The estate's own mark for a value that is not measured (C3's rule: a dash,
#: never a tick, and never a digit that cannot be trusted).
MARK = "— unreliable series"


def gate(metrics: Mapping[str, object], reliable: bool) -> Dict[str, object]:
    """Return the metrics block as the page may publish it.

    `reliable is False` replaces every DERIVED figure with MARK; `net` is the
    caller's (it carries the basis). A reliable block is returned unchanged,
    field for field, so this can never alter a trustworthy measurement.
    """
    out = dict(metrics)
    if reliable:
        return out
    for k in DERIVED:
        if k in out:
            out[k] = MARK
    return out


def ungated_fields(metrics: Mapping[str, object]) -> tuple:
    """The fields that would carry the mark if the contract allowed it - the
    honest size of the remaining gap, for a report or a pin."""
    return tuple(k for k in PENDING_CONTRACT if k in metrics)


def gated_count(metrics: Mapping[str, object]) -> int:
    """How many fields of a block carry the mark - for a pin or a report."""
    return sum(1 for v in metrics.values() if v == MARK)
