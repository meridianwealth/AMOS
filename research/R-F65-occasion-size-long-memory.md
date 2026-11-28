# R-F65 — the regime-proposal occasion's size under persistent and long-memory volatility

Session adaptive-apex-oneclick-prod-8a, 2026-10-29 to 2026-10-30. F65, fault CL-203
(engineering, no ruling needed per its own row), handed by amos-assistant and taken on
Hussain's "yes" at this session's terminal.

## Gap (R3, named before the build)

What is missing: no measurement of the occasion statistic's SIZE on a healthy world
whose volatility is persistent or long-memory, at the LIVE labeller. What the estate
does today in its absence: `regime_proposals.coverage_test` divides Kupiec's LR by a
two-state Markov inflation, and the only size evidence is F59's gate, whose worlds are a
two-state switching chain, the one world where the correction's assumption holds. The
row measured 17% on the retired unbounded labeller and 1% on the bounded one, and asked
that a remedy be MEASURED before it is chosen (addendum 667's HAC lesson).

What the mechanism does that the row does not require: it measures which world class the
estate's own series resemble (§3.3), records that every day the gate runs, and carries a
plant for each design the decision refused, so a later "fix" that re-introduces one
turns the gate red.

## 1. Station 1 — the row re-verified

* The live labeller is FILTERED-2 (`regime_estimator.THRESHOLD_DEPTH_BARS` 1,008, F60,
  2026-10-09); `run_regime_proposals.py` calls `hit_sequence` with no labeller, so it is
  the live one. The 17% the row quotes is FILTERED-1's, which no live caller uses.
* `markov_dependence` and `coverage_test` are unchanged since F59 (addendum 667).
* F59's gate record (`artifacts/mc_f59_regime_proposals.json`, GREEN, size 3.5-6.0%,
  power 58-65% at the smallest drift) REPRODUCES ONLY UNDER FILTERED-1: its own seed-7
  cell read through the live labeller is 0.0% (§3.4).

## 2. Sources, graded

| Grade | Source | What it says | What it shapes |
|---|---|---|---|
| A | Kupiec (1995), J. Derivatives 3(2) | the proportion-of-failures LR, chi-square(1) under i.i.d. hits | the statistic, unchanged |
| A | Politis & Romano (1994), JASA 89(428) | the stationary bootstrap: blocks of geometric length resample a weakly dependent series and keep it stationary | arms A1 and A2 |
| A | Geweke & Porter-Hudak (1983), J. Time Series Analysis 4(4) | the log-periodogram regression estimate of the memory parameter d | §3.3, J3 |
| A | Bouri, Gil-Alana, Gupta & Roubaud (2019), Int. J. Finance & Economics 24(1) | long memory in Bitcoin's volatility | the FD world |
| A | Geyer (1992), Statistical Science 7(4) | the initial monotone sequence estimator of the autocorrelation sum | pilot 1's per-world arm, refused |
| D | addendum 667 §6a, measured (F59) | six HAC and batch-means variants size WORSE than the Markov inflation on Markov worlds | why no long-run-variance estimator was pre-registered |
| D | this note's pilots, deciding run and gate | below | the decision |

The A rows are cited from the literature and PARAPHRASED, not quoted: none was re-read
in this session, and none carries a figure the decision rests on. Every figure that
decides anything is a D row, measured here.

## 3. Measurement

### 3.1 Development pilots (seeds 9000000+ and 9100000+, never pooled with the decision)

Pilot 1 (200 worlds a cell) measured the TRUE inflation of the realised share across
worlds against each per-world estimate. On the live labeller every per-world estimate
OVER-states it (MARKOV true 8.7 vs Markov 19.8, Geyer 19.7, batch means 18.6-19.0): the
1,008-bar threshold sample pins a healthy world's share near 0.30, a negative dependence
at lags near the labeller's depth that no estimator sees in ~2,700 bars. On FILTERED-1
the Markov arm under-states it (AR0.985 true 74.6 vs 33.9) and over-fires 13-23%. Geyer
cures the AR worlds on FILTERED-1 (6.5-8%) and not long memory (19.5%). Pilot 2 (100 a
cell) found a relabelled stationary bootstrap holding 4-9% on all eight healthy cells,
and a 63-bar block too short (10-20%). That shaped the pre-registered arms.

### 3.2 The deciding run (pre-registered, `artifacts/mc_f65_occasion_size/`)

Seeds 6500000+, 200 worlds a cell, every arm on the same worlds (`decide.json`).
Live-labeller healthy cells, A0 / A1 / A2: MARKOV 0.0 / 7.0 / 7.0%; AR0.97 1.5 / 7.0 /
7.5%; AR0.985 5.0 / 9.0 / 9.5%; FD0.35 4.0 / 12.5 / 13.0%. Pooled 2.6 / 8.9 / 9.3%. A0
fails the band on MARKOV alone; A1 and A2 fail on FD0.35 and pooled. **By the rule, A0
stands and no arm passes.** On FILTERED-1, A0 is 6.5 / 14 / 22 / 27.5% (CL-203's
over-size reproduced). Power at the live labeller, A0 against A1: MARKOV 12.5 / 81.5 /
100% against 33.5 / 87 / 100%; AR0.985 5 / 10 / 35% against 8.5 / 16 / 40%.

### 3.3 Which worlds the estate's series resemble (after the decision; amendment 1)

GPH on log squared returns, last 3,000 bars of the ten regime-loop instruments: d 0.273
(XLM) to 0.570 (DOT); BTC 0.471, ETH 0.347, XRP 0.416. The same estimator on 100 worlds a
class: MARKOV 0.073 (p10-p90 -0.063 to 0.212), AR0.97 0.311, AR0.985 0.527, FD0.35 0.247.
Every real series lies above MARKOV's p90: F59's world matches the data on lag-1 hit
persistence (rho 0.89-0.93) and NOT on memory. On the three data-like classes A0 reads
1.5, 5.0 and 4.0%, inside alpha; the bootstrap reads 7, 9 and 12.5%.

### 3.4 F59's gate on live code (measured in a throwaway export of 258a9dc3)

RED: the green twin 0/2 fixed seeds (rate 0.0%, band floor 0.01), the `uncorrected`
plant's corrected arm 0.0%, power 10 / 76 / 100% against its record's 65 / 99 / 100%.
Not run in the live tree, because it rewrites its own tracked record.

## 4. The standing gate (`scripts/mc_f65_occasion_size.py`, default mode)

J1: A0's live size on the data-like cells, each at most 0.10 and pooled at most 0.075.
J2: the gate sees FILTERED-1's over-size on AR0.985 (above 0.10). Plants `uncorrected`,
`unbounded` and `bootstrap` each turn J1 red; the twin is A0. Live leg J3 records each
series' d. Seed 6600000 and fresh seed 739919 (2026-10-30), 200 worlds a cell: **GREEN**
both; twin 0.5 / 2.0 / 8.0% (pooled 3.5%); plants raw 62.5-72.5%, unbounded 14.5-33%,
bootstrap 7.5 / 8.5 / 15.5%. The MARKOV twin, 0.5%, is reported, never decisive.

## 5. Reconciliation — code, vault, research

* Code: the statistic is unchanged; `coverage_test`'s docstring now carries the measured
  size domain. Nothing the sweep raises changes.
* Vault: CL-203 named both errors (over on FILTERED-1, under on FILTERED-2) and asked for
  a measurement before a remedy; the measurement refused the remedy.
* Research: the bootstrap literature's premise, weak dependence within a block, fails on
  long memory exactly as Politis & Romano's conditions say; the data are long-memory.

**Agreement:** the literature (A), F59's measurement (D) and this note's worlds (D) agree
that no per-world variance estimator recovers the share's spread under the bounded
labeller, and that a block bootstrap under-states it under long memory; they disagree on
nothing. What they leave open is the power the conservative statistic costs (§6).

## 6. Limits (each tagged in the addendum)

* The live occasion is CONSERVATIVE on data-like worlds (0.5-8%) and nearly silent on a
  short-memory one (0.0-0.5%). Its power at the smallest drift is 12.5% on MARKOV and 5%
  on AR0.985. A proposal the evidence supports can go unraised.
* F59's gate is RED at HEAD on its band floor, since F60 bounded the labeller. Accepting
  that RED, or repairing the gate's world, changes a check: Hussain's, raised.
* GPH is biased at small m and with Student-t noise in log squared returns (FD0.35 reads
  0.25); it is used only to place the real series among the synthetic classes with the
  same estimator, never as a point estimate of d.
