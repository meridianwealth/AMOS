# R-F23 — the reliability gate propagates: no digit of an untrustworthy series is published

*2026-09-22, seventh session. Build order F23 (addendum 29), the first row after the walker because a wrong
figure published as clean is the one defect that silently changes whether a strategy looks viable. Closes
register X1 / B-055. Research → break-test → MC → build.*

## 1. What exists (measured)

`scripts/measure_strategy_metrics.py` replays each registered family rule over an adjusted-close series and
returns ten figures. Before returning it applies **R-A1**: bars whose log return is implausible are excised
by a MAD guard and counted, and if more than 2% of bars were excised (or |net| exceeds 100,000%) the
measurement is marked `net_reliable: false` with a `net_basis` saying why. The comment there is explicit:
*"the number is kept for the record but the UI must render the gate, not the digits."*

**Only `net` ever rendered that gate.** Measured on the live store, 2026-09-22 — three of eight strategies
are unreliable, and every one published nine clean figures beside the warning:

| Strategy | net | pf | retdd | maxdd |
|---|---|---|---|---|
| S-BG-7903 | UNRELIABLE — 866 of 9,561 bars implausible (9.1%) | **99.00** | **29,278.87** | −0.7% |
| S-BG-7900 | UNRELIABLE — 866 of 9,561 bars implausible (9.1%) | **29.99** | **245.14** | −16.9% |
| S-BG-0238 | UNRELIABLE — 54 of 9,234 bars implausible (0.6%) | 2.31 | 1,946.99 | −74.5% |

The register found this by accident (X1: *"a profit factor of 99.00 and a Ret/DD of 29,278.87 published from
a series the emitter had already flagged UNRELIABLE"*) and filed it as load-bearing: **the page renders the
ledger faithfully — B-054 verified 0 mismatches — so this cannot be fixed on the page.**

## 2. The gap, named

Every one of those figures comes out of the same `measure()` loop over the same cleaned-but-still-implausible
series: the equity curve gives net, cagr, maxdd, retdd and stab; the closed trades give pf, win and trades;
cc correlates the strategy against the same underlying; fit is a weighted score of the rest. **None is
independent of the series.** The gate guarded one field of ten and let nine through.

## 3. Alternatives weighed

1. **Drop the unreliable strategies from the emit.** Hides the finding. **Rejected** — the estate's rule is
   to state an absence, not to remove the row.
2. **Colour or badge them on the page.** The page would then decide what is trustworthy; the charter's first
   law forbids it and B-054 proved the page renders faithfully. **Rejected.**
3. **Gate only the egregious fields (pf, retdd).** A threshold on a threshold, and the next bad series would
   publish a clean-looking maxdd or win rate. **Rejected** — the rule is the series, not the figure.
4. **Recompute on a longer clean window.** That is a measurement change, needing its own evidence; it does
   not make today's published digits safe. **Recorded, not built.**
5. **Gate everything derived, keeping the numbers in the store.** **Adopted.** The record keeps its figures
   (`data/tester/strategy_metrics.json` is unchanged); what changes is what may be *published* as a
   measurement, and the mark is the estate's own — an em dash, C3's rule that an unmeasured value is a dash
   and never a tick.

## 4. Built

`adaptive_apex/reporting/metric_gate.py` — `DERIVED` (the nine fields computed from the series), `MARK`,
`gate(metrics, reliable)` (a reliable block is returned field for field; an unreliable one carries the mark
on every derived field and keeps `net`, which holds the basis), `gated_count`. The emitter calls it once,
after building the block. Pins +6 (`tests/test_metric_gate.py`), including one that fails if a metric is
added to the block without being named DERIVED or `net` — so coverage is a decision, not an oversight.
Charter: sweep +4 (409 → 413), planting an unreliable row and a trustworthy one and reading both back.

**MC gate** `scripts/mc_metric_gate.py`: 500 random blocks (random field subsets, values that look clean,
values already marked, zeros, random reliability) against four invariants — I1 a reliable block is
untouched, I2 every derived field of an unreliable block is marked and `net` is not, I3 the key set is
preserved exactly, I4 **no digit survives** in any field but `net`; plus a check that the gate never mutates
its input, because the store is the record. **500 GREEN**; `--plant-leak-pf` (the defect as it stood) **RED
in 189 of 500**.

## 5. What the mechanism does that no check requires (R3)

A series the estate has declared untrustworthy can no longer publish *any* figure as a measurement, not the
one that happened to look absurd. The next bad series will be caught by the same rule without anyone
noticing a 99.00 first — which is how this one was found, by accident, and only once.

## 6. Recorded, not built

- Re-measuring on a longer clean window (alternative 4) — a measurement change with its own evidence.
- The three unreliable series are unreliable for a *reason* (a mis-scaled or glitchy vendor series); the
  data-side fix belongs to the backend track's F32/F34 rows, and this gate is what keeps the estate honest
  until then.
- `fit` is computed from the gated metrics; it is marked, but a downstream consumer that ranks by `fit`
  sorts those rows last (`sqNum` → −1e9). That is correct today and worth a ruling if ranking ever matters.
