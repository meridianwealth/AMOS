# The three data-requirement thresholds — researched, derived, break-tested (2026-10-09)

RESEARCH ONLY. No existing file edited; no vault, ledger or git write; no daemon; no vendor fetch.

**New files**
- `scripts/mc_data_thresholds.py`
- `artifacts/data_thresholds_2026-10-09/`:
  - `preregistration.md` and `prereg_sha1.txt` (1be995cb…), written BEFORE any sweep;
  - row files for runs 1 and 2: `t1_rows*`, `t2t3_rows*`, `census_rows*`;
  - `analysis*.json`, `run1.log`, `run2.log`, `sha1_runs.txt`;
  - a copy of this note.

**Reproducibility.**
- Seed 20261009.
- Input sha1s are in `analysis.json` → `meta.inputs`.
- The 15m-cache digest of the 227 census series is `aa8aa43b…`.
- Determinism: see §7.

**Reuse.**
- Imported from `scripts/mc_data_requirement_key.py`:
  - its six planted worlds and path helpers, and the unchanged cross-sectional rep;
  - its single-world rep, COPIED and extended. The reproduction check reads IDENTICAL bar t-stats on three
    world × interval cells.
- From `scripts/mc_bar_latency_edge.py`: the loop's families, the loop's cost resolution, positions, and the
  fine-grid fills.

**Grades:**
- A: peer-reviewed, read.
- A-: peer-reviewed, abstract or partial read.
- D: our own measurement or simulation.
- E: chosen a priori.

**Asked.** Hussain asked "are they researched?" of three lines carried as grade E in addendum 665's dated notes:

| Line | Proposed value | Consequence |
|---|---|---|
| Noise share ρ | > 10% | measured spread (T1) |
| Delay retention | < 0.70 | finer data (T2) |
| Declared horizon | < 60 min | T2 |

**Answer in one line:** none of the three survives as a fixed line in the form proposed.
- **ρ** is the wrong key once U1 (judge at the first tradable price, already ratified) is in force.
- **Retention** cannot be pinned by the data, and a parameter-free rule beats every value of it.
- **The horizon line** is real, but it is a function of execution latency, and Apex measures none.

---

## 0. The pre-registered criterion (stated before looking; full text and hash in `preregistration.md`)

    cost(θ) = false passes + 1.0 × missed edges + w_nd × needless data demands
    w_nd = 0.10 (T1: a quote sample), 0.25 (T2: sub-15m data plus latency); chosen a priori
    truth = the same rule on quotes (mid), executed λ = 1 min later at the ask/bid (λ swept as sensitivity)
    choose the minimum; the band = within max(5%, one bootstrap SE); in the band, the fewest false passes;
    a band over half the range = "the data does not pin the line"; a parameter-free alternative wins any tie;
    leave-one-world-out (LOWO) is the hindsight guard

Money (£10k, L = 30%) was considered and NOT used. A false pass's loss depends on the null share
(`optimal_L_research.md` §0: −0.9%/yr book-wide if every pass is null), and data cost is mostly a one-off build.
A £ figure would have been an a-priori ratio dressed as a measurement. The ratio was instead swept 33×.

**Departures found after looking, each labelled POST HOC below and not used to choose a value:**
1. A spread sample is per INSTRUMENT, so one quote sample serves 80 cells. The per-cell w_nd = 0.10 overstates
   its cost about 80×.
2. Demanding T2 at 4h bars for a 20-minute hypothesis is needless by construction.
3. A sign-aware form of the flip rule.

---

## 1. T1 — noise share ρ > 10% ⇒ a measured spread

### 1.1 Research basis

| Source | Read | Grade | What it gives |
|---|---|---|---|
| Aït-Sahalia & Mykland (2003), NBER WP 9611 (RFS 2005 with Zhang) | full text (`scratchpad/txt/amz.txt`) | A | Eq. (3.7): the RMSE-optimal sampling interval for σ² under unmodelled noise is "∆∗ = 2^{2/3} a^{4/3} / σ^{4/3} · T^{1/3} + O(T^{−1/3})". And: "modelling the noise term explicitly restores the first order statistical effect that sampling as often as possible is optimal." |
| Hansen & Lunde (2006), *JBES* 24 (2004 WP version) | full text (`scratchpad/dt_pdf/hansen_lunde.txt`) | A | Corollary 3: "m∗0 ≈ (2λ)^{−2/3}" with "λ ≡ ω²/IV". Empirically, "λ̂ is typically found to be smaller than 0.1%"; for Alcoa, "λ̂ = 0.0727%, that leads to the optimal sampling frequencies: m∗0 = 77 … [returns that] spans 5 minutes". |
| Bandi & Russell (2008), *RES* 75(2) | abstract only (RePEc) | A- | "derive a mean-squared-error (MSE) optimal sampling theory". No value read. |

**Derived from those two formulas (D, arithmetic).** At the MSE-optimal sampling, the noise share of a return is

    ρ* = (2λ_T)^{1/3} / (1 + (2λ_T)^{1/3}),   λ_T = noise variance / (σ² × the estimation span T)

- **Hansen-Lunde's Alcoa figure gives ρ* = 10.2%.** So the 10% line has a primary-source anchor: it is the
  MSE-optimal noise share for estimating ONE DAY's variance of a liquid 2000-era DJIA stock.
- **ρ* is not a constant.** It falls as T^{−1/3}. From R1's class medians:
  - 20 bars of 15m: 9–16%;
  - 20 daily bars: 2–4%;
  - a 2-year span: 0.6–1.3%.
- **Grade.** The formula is A. Transferring it from VARIANCE estimation to a trading-verdict gate is E: the
  literature's loss is RMSE of σ², not a false pass.
- **No source read gives a noise-share line for trading verdicts.**

### 1.2 Derivation (MC, 9,600 cells)

**Set-up.**
- Rules: stretch and trend.
- Edge: none, or a marginal real edge, power-tuned once (0.25–0.33 truth-pass at 2,000 bars).
- σ: 10% or 60%. Spread: 2–80 bp.
- Bars: 15m to 1d; 2,000 or 16,000 bars per cell.
- The charged spread is m × the true spread, with log m ~ U[ln ¼, ln 4] (a priori).
- ρ is the 15m share plus 0.008 noise, scaled by Roll.

**Under U1** (verdict at the +15m print, net of the charged spread: the ratified convention):

| Policy | False passes | Missed edges | Data demands | Cost (prereg) |
|---|---|---|---|---|
| Never demand | 161 | 215 | 0 | **376** |
| ρ line 10% | 100 | 190 | 4,135 (4,049 needless) | 695 |
| ρ line 2% | 44 | 99 | 5,858 | 706 |
| Always demand | 0 | 0 | 9,600 | 922 |

- **Pre-registered result:** never demand. Every interior line loses.
- **Sensitivity.** It holds at every weight except w_nd = 0.03 with w_me ≥ 1, where the optimum flips to ~0%
  (always). No weight in the 33× sweep puts the optimum at an interior ρ.
- **The same holds** for truths at λ = 5 and 15, at fixed m from ¼ to 4, at both sample lengths, for the oracle
  ρ, and under LOWO (the line's pick is "never" on every fold).

**Why: ρ does not predict where the spread matters.** Faithfully, a demanded cell is judged at +15m with the TRUE
spread, so the measurement can fix only the spread part of an error.
- Measuring the spread changes the verdict in about 6–8% of cells in EVERY ρ band below 20%: 57 of 2,877 below
  1%; 56 of 787 at 10–20%. Above 40%, nothing passes either way.
- What it does do is real:
  - always measuring cuts false passes from 161 to 46 and missed edges from 215 to 125;
  - the ρ = 10% line removes only 58 false passes.
- The bounce false pass the 10% line was meant to stop is already removed by U1: only 2–4 of 1,200 bounce-only
  cells pass at +15m, even with the spread under-charged 4×.

**Under the OLD convention** (fill at the decision close), the line does work:
- Never demand: 460 false passes.
- The pre-registered band is ρ 17.5%–40% (chosen 17.5%, fewest false passes).
- So **10% was a reasonable line for a problem the ratified U1 rule has since solved.**

**Alternatives tested.**
- **(C1) Correction: always charge max(m·s, the Roll spread from the cell's own closes).**
  - Under U1, cost 568: worse than never. Roll's estimate absorbs TRUE reversion as spread and kills real
    reversion edges (510 missed).
  - Under the close convention, 533: better than any line. Rejected under U1.
- **(C2) A line on ρ × number of trades** (the √N bounce-t). Under U1, never. Under the close convention, LOWO
  761 against the ρ line's 738.
- **(C3) A ρ line on false-pass-signed shapes only.** Under U1, never.
- **(C4) Key the demand on the VERDICT, not on ρ.** Measure the spread for a cell that passes (C4a) or is
  within one t of passing (C4b), at the charged spread.
  - Faithful: C4a 26 false passes / 259 missed edges; C4b 38 / 181; never 161 / 215.
  - Cost 409–417 per cell, but this is per-cell costing.
  - **POST HOC** (one sample serves the instrument's 80 cells, w_nd → 0.00125): "always measure" costs 183,
    C4b 221 and never 376, and the ρ-line optimum is 0% (always).

### 1.3 Reconciliation (R4: file and quote)

- **The proposed line contradicts the ruling it serves (R4(a)).**
  - The ledger, addendum 665's KEY note (`MILESTONE_LEDGER.md`): *"Each cell is judged at its first tradable
    price net of a measured spread."*
  - That requires a measured spread for EVERY cell. The ρ > 10% line would require one only where ρ is high.
  - The ruling's text is the senior owner. The simulation agrees with the ruling, not with the line.
- **Settled rulings untouched.** CL-39 sub-ruling 1 (defect and shortfall checks stay apart: this is a
  shortfall check) stands, and so does addendum 492's oscillator volume mark (a field requirement, not keyed on
  ρ).

### 1.4 Proposal for T1 (for ratification)

> *"Drop the 10% noise-share cut-off. A measured spread is needed for any instrument with a strategy that passes or
> nearly passes, at any bar size, before that strategy can be promoted. Until it exists, the strategy waits; it is
> never judged on a class guess of the spread. The noise share is still recorded for every cell, but it decides
> nothing."*

**Effect.**
- **On the 12 live passes:** none is flagged by ANY ρ line ≥ 6%, because their measured 1d ρ is 0.6–5% and five
  have none. Under the proposal, all 11 instruments need a measured spread. For the IBKR names, the sampler
  `scripts/ibkr_quote_spread.py` waits on the gateway login: the same login already blocking four register items.
- **On the 16 × 5 table:** the "T1 FX, alts at 15m/1h" entries become "T1 for every instrument with a passing or
  near-passing cell, at every interval".
  - The 10% line would have flagged FX@15m 62%, alt@15m 36% and FX@1h 11% of instruments.
  - Under the proposal, the flag goes by instrument, not by class × interval.

---

## 2. T2 — delay retention < 0.70 ⇒ finer data

### 2.1 Research basis

- **No primary source gives a retention line.**
- The closest is the d/H decay rule in `data_req_research.md` §3, grade E: "a delay d loses about d/H of the gross
  edge".
- Moallemi & Sağlam (2013) (A-, read 2026-10-08) give the latency cost's DEPENDENCE (σ√Δt / spread) and no line.
- **The 0.70 itself was chosen a priori** (`data_req_research.md` U4: "pre-register the 0.7").

### 2.2 Derivation

**MC.** 2,280 cells: the six worlds of 2026-10-09 plus a trend half-life family h = 5…1440 min. Cliff: REQUIRE if
the bar passes and R15 < line; otherwise judge at +15m.

| Rule | False passes | Missed edges | Needless | Cost |
|---|---|---|---|---|
| Line 0.70 | 7 | 180 | 0 | 187 |
| Line argmin 0.90 | 7 | 147 | 112 | 182 |
| Haircut only (judge at +15m, never demand) | 7 | 285 + 53 tick edges | 0 | 345 |
| **Flip:** demand iff the bar passes AND +15m fails | 7 | 142 | 23 | **154.75** |

- **The line is not pinned.** The band is 0.40–0.95, 80% of the range. The argmin moves from 0.40 to 1.00 across
  the weight sweep.
- **By the pre-registered rule, the parameter-free flip wins:**
  - in-sample, 155 against 182;
  - LOWO, 155 against 203 for the line.

**Sensitivity to the bot's speed:**

| Truth latency | Flip | Line | Haircut |
|---|---|---|---|
| λ = 5 | 57 | 67 | 82 |
| λ = 15 | 37 | 33 at 0.30 | 87 |
| λ = 30 | 49 | 40 at 0.85 | 40 |
| λ = 60 | 110 | 54 at 0.95 | 100 |

**Once execution is as slow as the cache step, demanding finer data is useless.** The cell should instead be judged
at its real latency.

**Real census** (extended from 6 to **224 instruments**: majors, every 5th alt, every 3rd FX, every 8th US, every
2nd other-region, plus all pass instruments; 17,808 cells; last 730 days of the 15m cache).

Three findings:

1. **R15 mostly measures the BOUNCE, not decay.**
   - Among cells with 0.2 < R15 < 0.95 (n = 2,315), median R15 is 0.79, R30 0.75 and R60 0.73.
   - A flat (one-off) loss fits R60 with a median error of 0.15, against 0.30 for exponential and 0.60 for linear
     d/H.
   - At 15m, the first step loses a median 33% and the next 45 minutes only 18%.
   - The one-off loss at the first step is the decision print's bounce reverting. Finer prints carry the same
     bounce, so finer data cannot recover it.
2. **Per-cell retention is noisy.**
   - Share of cells under 0.70: 15m 41%, 1h 21%, 4h 11%, 8h 10%, 1d 13%.
   - But crypto at 1d (24/7, where 15 minutes is 1% of the bar) reads under 0.70 in only 1%, with an IQR of
     0.90–1.05. US/other 1d reads 17–22% because their "+15m" is the next session's first bar, i.e. U1's
     overnight gap.
   - **Two measurements of the same passes disagree (R4(a)):**

     | Pass | `census.json`, full history, next open | This census, 730-day 15m window |
     |---|---|---|
     | MCK stoch_rsi | 0.89 | −0.08 |
     | AIQUY divergence | 0.68 | 1.21 |
     | CHFZAR stretch | 0.845 | 0.26 |
     | ATEYY macd | 0.91 | 2.75 |

     A cliff at a cell level is cutting noise for low-Sharpe cells.
3. **The flips are almost all reversion.**
   - At 15m, 52 cells pass net at the decision close and only 11 pass at +15m. Of the 43 flips, **42 are
     reversion-signed** (31 FX): stretch 14, divergence 13, rsi 5, stoch 5, log_corridor 3, martingale 2. The
     other is 1 breakout.
   - In the MC, the flip's demands are needed in every momentum world (155 of 155, counting the top-gainer
     worlds) and in only 3 of 26 in the true-reversion world.

**POST HOC (sign-aware flip, not used to choose):**
- Demand finer data only for a false-KILL-signed shape (trend, breakout, ma_cross, calendar). A reversion-signed
  bar pass that fails at +15m is REFUSED, not sent for data. The bias sign is already ratified in
  shape-family-map-2.
- MC cost 152 against the plain flip's 155 at λ = 1. Better at every λ tested.
- Real: it demands 19 cells of 17,808 (15m 1, 1h 7, 4h 4, 8h 4, 1d 3), against 43/16/10/10/10 for the plain flip
  and 38/6/2/2/4 for the 0.70 line.
- It needs its own break-test before adoption: it was found on the data it would be judged on.

### 2.3 Proposal for T2 (for ratification)

> *"Drop the 0.70 retention cut-off. Every strategy is judged at the first price it could really have traded. If it
> passed at the decision price but fails there, then: for a reversal-type strategy that is the bounce, and it is
> refused; for a trend/breakout-type strategy it may be a fast edge, and it waits on finer data — but only if we
> can execute faster than 15 minutes. Otherwise it is judged at our real execution delay. Retention is still
> recorded, as a measurement, not a gate."*

**Effect.**
- **On the 12 passes:** no pass is sent for finer data under the flip, at 1d. Under the 0.70 line, AIQUY and PSO
  would have been sent.
- The re-read at the first tradable price is already owed under the ruled key, on each pass's OWN judged window.
  MCK (stoch_rsi) and CHFZAR (stretch) are the two to watch: they are weak on the 730-day window. If they fail it,
  they are refused (reversion-signed), not sent for data.
- **On the 16 × 5 table:** "T2 on retention" becomes "T2 on a failed first-tradable-price re-read, false-kill
  shapes only, and only while measured latency < 15 min". The reversion rows' "T2 on retention" entries become
  "refuse on a failed re-read".

---

## 3. T3 — declared horizon < 60 min ⇒ T2

### 3.1 Research basis

- **No primary source gives a horizon line.**
- It follows from the same d/H rule (E): a cache step of g minutes costs about g/H of an evenly decaying edge, and
  an execution delay λ costs λ/H.
- The 60-minute line is g/H ≤ 25% with λ = 0 (`data_requirement_key.md` §6: "one cache step is ≥ 25% of the
  horizon").
- **Minor finding:** that is ℓ = 0.25, while retention 0.70 implies ℓ = 0.30. The two E lines were never on one
  footing.

### 3.2 Derivation as a function of latency

Trend worlds with drift half-life h = declared horizon, judged at +g on the cache, against a bot of latency λ.
Share of cells where the cache verdict agrees with the truth:

| h \ λ | 1 min | 5 min | 15 min | 30 min |
|---|---|---|---|---|
| 20 min @15m bars | **0.15** | 0.88 | 1.00 | 1.00 |
| 40 min @15m / @1h | **0.33 / 0.42** | 0.68 / 0.60 | 1.00 / 0.93 | 1.00 / 0.72 |
| 60 min @1h | 0.93 | 0.93 | 0.97 | 0.90 |
| ≥ 120 min | ≥ 0.93 | ≥ 0.93 | ≥ 0.93 | ≥ 0.93 |
| ≤ 10 min | 1.00 (nothing visible to ANY bar-clock rule) | | | |

**Pre-registered sweep** (demand at every interval):
- g = 15, λ = 1: band {5, 45, 60}. "Never" costs 109; 60 costs 114.
- λ ≥ 5: never.
- This is dominated by needless demands at 4h bars.

**POST HOC** (demand only where the bar ≤ the line):

| Cache g | Bot λ | H* | Cost | Never |
|---|---|---|---|---|
| 15 | 1 | **45** (60 costs 78) | 73 | 109 |
| 15 | ≥ 5 | none | — | 54 at λ = 5 |
| 60 | ≤ 5 | **75–120** | — | — |
| 60 | ≥ 15 | none | — | — |

**The function, D on E.** T2 helps only while λ ≪ g. With λ ≈ 1 min, H* lands at 3–4 × g on a 15-minute cache
(between 40 and 60 minutes; the half-life grid cannot resolve it further) and at 1.25–2 × g on an hourly cache.
That is consistent with H* ≈ (g − λ)/ℓ with ℓ ≈ 0.25–0.35 at g = 15. At g = 60 it does NOT fit a single ℓ: the
form is approximate. Below H ≈ λ/ℓ no data helps, because we cannot execute in time.

### 3.3 What must be measured before the line can be set

λ is the time from the bar close to the fill. It has three parts:
- the data's arrival (vendor publication plus the loop's polling cadence);
- the decision;
- the venue round trip.

`adaptive_apex/runtime/latency_monitor.py`: *"Apex measures no latency of any kind. `latency_ms`,
`exit_latency_ms` and `data_age_ticks` exist only in the ported record schema and no code path writes any of
them."*

The venue round trip is milliseconds; the polling cadence is minutes, so it dominates. It can be measured without
a new feed, from the bar-close stamp of each decision against the fill stamp on the order journal
(`adaptive_apex/runtime/order_event_log.py`, intent written before the send) for paper and live fills.
- Median and p90 are needed per venue (Kraken, IBKR).

### 3.4 Proposal for T3 (for ratification)

> *"Keep 60 minutes provisionally, with a condition: a strategy whose hypothesis says it acts within an hour waits
> on finer data only at bar sizes of an hour or less, and only once our measured delay from bar close to fill is
> under about 5 minutes. If our delay is 15 minutes or more, finer data cannot help; the strategy waits on faster
> execution instead. The 60 is re-set from the measured delay: roughly the cache step minus our delay, times
> three to four."*

**Effect.**
- None on the 14 passes: no pass declares a horizon.
- On the 16 × 5 table: the "T2 at every interval for a declared sub-hour horizon" clause narrows to the 15m and 1h
  columns, and becomes "WAITING ON EXECUTION" while λ is unmeasured or ≥ 15 min. Applied today, that is EVERY
  such cell, because λ is unmeasured.

---

## 4. Line or continuous?

| Threshold | Fixed line supported? | Better tool |
|---|---|---|
| T1 ρ | No interior line under any weight; the line is moot under U1 | Key on the verdict (passing or near-passing cell → measured spread). Keep ρ as a diagnostic. The continuous Roll correction is REJECTED (it kills true reversion edges) |
| T2 retention | Band 0.40–0.95: not pinned | The parameter-free flip at the first tradable price, sign-aware (post hoc). The continuous haircut alone (judge at +15m) misses fast momentum edges (cost 345) |
| T3 horizon | Yes, but conditional on λ | A line as a function of (g, λ); provisional 60 at g = 15, λ ≈ 1 |

---

## 5. Break-test

- **Hindsight.**
  - The criterion was hashed before any sweep.
  - Three post-hoc departures are labelled and none chose a value: per-instrument costing, the bar cap, the sign
    flip.
  - World amplitudes were power-tuned once (the T1 probe is recorded in the script). One tuning pass failed for
    no power (0.06/0.6) and is on record.
- **Reused data.**
  - The six worlds and the R1 noise shares are 2026-10-09's.
  - The census is new: 224 instruments against 6.
  - The passes' retention is measured on a 730-day 15m window, not their judged window, and that matters
    (MCK, CHFZAR).
- **Small N.**
  - The h-grid is coarse: (40, 60] cannot be resolved further.
  - T1 has 25 reps per cell.
  - Bootstrap SEs are in `analysis.json`.
- **Sensitivity.**
  - The T1 verdict ("never" under U1) holds at 11 of 12 weight pairs.
  - The T2 argmin wanders from 0.4 to 1.0 with the weights, which is itself the finding.
  - T3 vanishes at λ ≥ 5 under w_nd = 0.25.
- **Uncounted trials.** About 24 ρ values, 15 retention values, 14 horizon values and 8 alternatives, by 2
  judges, 5 truths and 12 weights. None selects a strategy, so none feeds KC4's trial count.
- **Settled rulings.**
  - Addendum 665's KEY note is honoured. T1's proposal is its literal text ("net of a measured spread").
  - The bias sign is from the ratified shape-family-map-2 (KU_HYPS). martingale_dca's shape is provisional
    there, and that bears on the sign-aware flip.
  - CL-39 sub-ruling 4 (no bar-size route for shortfalls) is untouched: T2 is data at the same bar.
  - Sub-ruling 1: these are shortfall checks.
  - Addendum 492's volume mark stays.
- **Duplication.**
  - The +15m read is the existing U1 re-read.
  - Retention reuses `mc_bar_latency_edge.fine_returns`.
  - λ belongs in `latency_monitor.py`'s `effective_age_ticks`, which already exists and is fed by nothing.

## 6. Honest limits

- **Truth model.** The truth is a model of a quote bot at the same bar clock, with fixed latency and no queue or
  partial fills.
- **Proxy judge.** The pass test is t > 1.96, not the KC4 judge, on full samples, not holdouts.
- **Optimistic demands.** A demanded cell is "correct by assumption" in the primary score. The faithful score is
  reported for T1 only.
- **Synthetic worlds.** The real census has no truth, so it measures volume and noise only.
- **Moving data.** The caches move; the census digest pins today's.
- **No source gives a trading-verdict line for any of the three.** Every number here is D on A mechanisms, at
  best.

## 7. Determinism

Hashes are of the JSON blob as printed (`run*.log`). `sha1_runs.txt` hashes the files on disk, which differ only by
Windows line endings.

| Part | Run 1 | Run 2 | Result |
|---|---|---|---|
| T1 rows | 70d4a05a (16 workers) | 70d4a05a (60 workers) | identical |
| T2/T3 rows | 047a7476 (60 workers) | 047a7476 (16 workers) | identical: **worker count does not change results** |
| Analysis (re-run) | 5c6d0492 | 5c6d0492 | identical |
| Census rows | 98521bbb | 15ea32e3 | **differ, explained below** |

**The census difference is data, not code.**
- The 15m-cache digest moved from aa8aa43b to 40ccd556 between the runs: a live daemon refreshed a cache.
- MXNCAD.FOREX is the only symbol whose rows differ.
- The note's real-data figures are run 1's (cache digest aa8aa43b).

**A failed attempt, kept on record.** Run 2's first t2t3 attempt failed with a memory error at 60 workers on the
shared machine (`run2.log`). It was re-run at 16 workers.
