"""Creation loop, Phase 1 — the numbers that gate batch 1, measured not assumed.

**READ-ONLY AND RE-RUNNABLE.** Nothing here writes a record, selects a
candidate or changes a threshold. It runs each family's PRE-REGISTERED
candidate and variant set — whatever E15a already fixed — and reports
properties of those ruled rules. No variant is preferred, kept or ranked, so
no selection occurs and nothing here can become a threshold set with results
in view.

WHY THIS EXISTS AS A SCRIPT RATHER THAN A ONE-OFF
==================================================
Two of these numbers gate whether a batch can be judged at all (the loop's own
build order, step 0). A gating number that cannot be re-derived is a number
nobody can check, and both of the ones that matter here move whenever the
universe or a family convention changes.

WHAT IT MEASURES
================
* **turnover per family** — round trips per bar for the pre-registered
  candidate. The data gate needs it: its N-per-regime-cell check estimates the
  trade count as `bars x family a-priori turnover`, because no rule is bound
  that early (R-CL-22). It also sizes the pilot window.
* **within-family correlation** — how correlated a family's own variants are
  with each other, and how many blocs they form. This tests the loop's stated
  expectation that one family is approximately one cluster, and supplies g4's
  line on OUR data rather than on Carver's.

**A ROUND TRIP IS COUNTED AS AN IN-MARKET RUN BOUNDED BY FLAT BARS**, not by
reading a trade ledger. That is an approximation and it is stated: a rule that
reverses without going flat would under-count. Every family in E15a is
long-only with a flat state, so it holds for the current set and would need
revisiting if a reversing family is ever ratified.

**THE CORRELATION PRIMITIVE IS `shortlist.mean_pairwise_correlation`**, the
same one KC5's electorate uses, imported rather than reimplemented (R-002).
Note that it is FULL-SAMPLE Pearson: the loop rules LOWER-TAIL correlation for
clustering, and no lower-tail implementation exists yet. Tail correlations in
financial returns are typically HIGHER than full-sample, so the bloc counts
reported here are an UPPER bound on splitting — under the ruled measure
families would merge at least as much, never less. Stated so the numbers are
not read as final.

DETERMINISM
===========
No clock, no randomness. Same prices and same conventions give the same table.
"""

from __future__ import annotations

import sys

sys.path.insert(0, '.')

import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.compliance.shortlist import (  # noqa: E402
    clusters, mean_pairwise_correlation)

#: The five-asset-class basket every current measurement uses. Named rather
#: than discovered, so the table is comparable across runs.
UNIVERSE = ('EFA', 'GSG', 'IEF', 'SPY', 'VNQ')

#: The asset the variant-correlation pass runs on. One asset, because the
#: question is how a family's VARIANTS relate to each other; adding assets
#: would mix that with cross-asset correlation and answer neither.
VARIANT_ASSET = 'SPY'

#: Minimum usable return series length, in bars. Chosen a priori as the same
#: floor `run_specifications` already applies when assembling KC5's input, so
#: the two passes admit the same series.
MIN_BARS = 60


def _series(per, ticker, family, params):
    try:
        d = rs.dated_single(per, ticker, family, params, 0.0)
    except Exception:
        return None
    if len(d) < MIN_BARS or len(set(d.values())) <= 1:
        return None
    return d


def turnover_table(per):
    """Round trips per bar, per family, for the pre-registered candidate."""
    rows = []
    for family in sorted(rs.SINGLE):
        entry = rs.GRIDS.get(family)
        if not entry:
            continue
        _grid, candidate = entry
        trips = bars = 0
        in_market = []
        for ticker in UNIVERSE:
            d = _series(per, ticker, family, candidate)
            if d is None:
                continue
            values = list(d.values())
            active = [abs(v) > 1e-12 for v in values]
            trips += sum(1 for i, a in enumerate(active)
                         if a and not (i and active[i - 1]))
            bars += len(values)
            in_market.append(sum(active) / len(active))
        if not bars:
            continue
        rows.append((family, trips, bars, trips / bars,
                     sum(in_market) / len(in_market)))
    return sorted(rows, key=lambda r: -r[3])


def within_family_table(per):
    """How correlated a family's own variants are, and how many blocs."""
    rows = []
    for family in sorted(rs.SINGLE):
        entry = rs.GRIDS.get(family)
        if not entry:
            continue
        grid, _candidate = entry
        if len(grid) < 2:
            continue
        series = {}
        for i, params in enumerate(grid):
            d = _series(per, VARIANT_ASSET, family, params)
            if d is not None:
                series[f'v{i}'] = d
        if len(series) < 2:
            continue
        try:
            rho = mean_pairwise_correlation(series)
            blocs = len(clusters(series))
        except Exception:
            continue
        rows.append((family, len(series), rho, blocs))
    return sorted(rows, key=lambda r: -r[2])


def main() -> None:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    per = rs.series_for(rs.load_prices(), list(UNIVERSE))

    print('TURNOVER — pre-registered candidate, %s' % '/'.join(UNIVERSE))
    print('%-20s %8s %8s %12s %9s' % ('family', 'trips', 'bars', 'trips/bar', 'in-mkt'))
    print('-' * 62)
    for family, trips, bars, rate, in_mkt in turnover_table(per):
        print('%-20s %8d %8d %12.5f %8.1f%%' % (family, trips, bars, rate, 100 * in_mkt))

    print()
    print('WITHIN-FAMILY CORRELATION — variant set on %s' % VARIANT_ASSET)
    print('%-20s %6s %9s %7s' % ('family', 'vars', 'rho-bar', 'blocs'))
    print('-' * 48)
    rows = within_family_table(per)
    for family, n, rho, blocs in rows:
        print('%-20s %6d %9.3f %7d' % (family, n, rho, blocs))

    if rows:
        one = sum(1 for r in rows if r[3] == 1)
        rr = sorted(r[2] for r in rows)
        print()
        print('one family == one cluster holds for %d of %d families' % (one, len(rows)))
        print('within-family rho-bar: min %.3f  median %.3f  max %.3f'
              % (rr[0], rr[len(rr) // 2], rr[-1]))
        print("Carver's figure, on HIS data: ~0.55")
        print('NOTE: full-sample Pearson. The ruled measure is LOWER-TAIL, which')
        print('      is typically higher, so these bloc counts bound splitting ABOVE.')


if __name__ == '__main__':
    main()
