# The dominant-share threshold — research and recommendation (2026-10-02)

Question (Hussain, 2026-10-02: "research and recommend"): at what share of rows
should a dominant value count as "constant" for the constant-field rule?

## Recommendation

Rule NO share threshold.
1. The constant-field rule fires only when a field holds exactly ONE distinct
   value over at least 30 rows. Basis: reuse — the ruled 30-observation evidence
   floor, and the existing "holds a CONSTANT" detection in
   `adaptive_apex/health/checkers/productive.py` (state HELD when mR-bar is 0).
2. A share below 100% is RECORDED as a measurement and alarmed only on CHANGE,
   by the existing 3-sigma chart (n >= 20 firm, n >= 6 provisional). Basis: reuse.
3. No level threshold is introduced anywhere.

## Evidence

**Existing conventions (searched first).** None ratified for a dominant share.
Nearest: P-R33's 0.8/0.2 decisive cut (presence hit rates — a different
quantity), `FILL_SHARE = 0.5` and `MIN_COVERAGE = 0.95` (both marked a priori,
unruled, in code). Precedent for not inventing one: addendum 423 ("NO THRESHOLD
IS INVENTED, BECAUSE NONE IS NEEDED") and the H72 re-ruling ("wire-dont-
duplicate applies to numbers too").

**Literature (opened by me this session).** No consensus, and none validated
for fault detection — all three are defaults for dropping uninformative model
inputs:
- caret `nearZeroVar`: `freqCut = 95/5`, `uniqueCut = 10`, and BOTH conditions must hold (rdrr.io/cran/caret/man/nearZeroVar.html).
- scikit-learn `VarianceThreshold`: default removes zero-variance features only; 80% appears as a worked example (scikit-learn.org/stable/modules/feature_selection.html).
- ydata-profiling: imbalance alert at 0.5 on an entropy-based score (docs.profiling.ydata.ai, read through the fetch summariser).
Earlier pass: Daikon's inferred invariants were about one-third incorrect or irrelevant (Polikarpova et al., ISSTA 2009).

**Derived from the estate's data** (`share/share_study.py`; inputs are the
replay's per-field statistics over seven creation stores, snapshot 2026-10-02
12:01 UTC, and its hand labels):
- 254 fields have at least 30 rows. The top value holds >= 50% of rows on 162 of them (64%), >= 90% on 107 (42%), exactly 100% on 73 (29%).
- Of the 69 labelled single-field flags at >= 90%: 18 fault flags (6 distinct faults), 36 design, 8 declared gaps, 7 undetermined.
- Share as a fault-versus-design discriminator: AUC 0.415. A permutation band under "share carries no information" (4,000 shuffles, seed 20261002) is [0.353, 0.644]. Share does not discriminate.
- By band: [0.90, 0.95) 7 fault / 5 design; [0.99, 1.0) 0 fault / 9 design; exactly 1.0: 10 fault / 21 design.
- Marginal value of going below 100%: to 0.95 adds 13 flags and 0 distinct faults; to 0.90 adds 26 flags (15 design, 3 undetermined) and 1 distinct fault (CL-24).
- Same share, opposite labels: `venue = kraken` is 111 of 120 targeting rows (design) and `stamps.timeframe_labels.1d.label = UNMEASURED` is 111 of 120 (fault).

## Break tests

1. MY OWN HYPOTHESIS, REFUTED. I expected CL-24's 92.5% to be universe
   composition (UNMEASURED iff crypto). Measured crosstab: crypto 104
   UNMEASURED + 7 SUITABLE; equity 7 UNMEASURED + 2 SUITABLE. The two 111s are
   different rows. The equal shares are a coincidence of counts, which is itself
   why a share cannot tell them apart.
2. The exactly-constant rule alone still raises 43 flags for 5 distinct faults
   (21 design constants, 8 declared gaps). The share ruling does not solve that;
   it needs the "expected to vary" filter, a separate item.
3. RESIDUAL, NAMED. A field that was mostly one value from birth and never
   changes escapes both rules. CL-24 is that case. Two parts:
   - the UNMEASURED part is visible by counting the estate's own wording:
     `stamps.spread_tier` says unmeasured on 120/120 rows, `liquidity_tier` and
     the 1d timeframe label on 111/120;
   - `stamps.vol_regime_label = 'high'` on 111/120 uses no such wording and is
     caught by nothing here. It needs a declared expectation.
   Counting the wording is NOT pure wiring: H42's `knowledge_gaps` signal is
   ruled as "inventory rows with status missing plus boundary findings open"
   and `predictive_signals.py` says "Adding a fifth is a spec change". The
   existing pattern that fits without a spec change is a declared chart metric
   per owning component (`METRIC_KIND` in `monitors.py`).

## Falsifier

Re-measure when the labelled set holds at least 30 distinct faults. If the AUC
of share then sits clearly above the no-information band, a threshold is worth
ruling from that data.

## Limits

- Labels are one reviewer's reading of field names and values, not proofs.
- 18 fault flags are 6 distinct faults, so the flags are not independent and the AUC evidence is thin.
- Seven creation stores only; tester and fabric stores were not mined.
- The ydata-profiling default was read through a summariser.
