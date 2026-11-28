# R-F04 — the shape map files the rule, the cap counts the theme, the scope keeps each family to its mechanism

*2026-10-13. Cluster `F04-SHAPE-MAP-COVERAGE` (CL-11, CL-23, CL-30, CL-31, CL-44). Every ruling these rows asked
for was already given, and is quoted, not re-opened: CL-30's shape assignments (`shape-family-map-2`, 2026-10-09;
`martingale_dca` as stretch, 2026-10-12), CL-11 and CL-23 (2026-10-12, addendum 665, "yes"), the options-derived
signal ruling (same sitting), CL-44 via addendum 533 R3 (ratified 2026-10-03). CL-31 asks for none. Self-resolved
readings are marked R-F04-n and are PROVISIONAL until Hussain's confirm.*

## 1. The three sources, and where they disagreed

**The code** (station 1, re-measured). `spawn()` bound the family from the SHAPE alone
(`shape_family_map.bind`), so 10 of the 16 hunted families were registered in the KC4 pool under another rule's
family. **The row's harm is NARROWER than it reads, and that is a finding.** A code reconciliation found that the
wrong family sits only on the spawn and pilot rows. No judged number reads it: k_eff, the SPA, deflation, g5, the
family fade and the hunt allocator all key on the loop's own family. Learning health's `new_cells_last4d`, the
scorecard's Trials sheet and the tester's spec hash do read it. The map docstring's own warning ("wedging ... into
`breakout` … precisely what produced the 74-collapse") was about this binding, and the R4 (a) contradiction between
the map (6 of 16 bound) and `KU_HYPS` (16 of 16) is resolved by ruling in `KU_HYPS`' favour.

**The vault.** CL-44's ruling caps a theme at two variants per instrument. The code ran **eight** momentum and
**seven** reversal variants on every cell. The library's four non-price families and the two dead known-knowns
were absent from the hunt. Their library candidates bake one instrument in: `volume_spike` reads SPY's volume
whatever the instrument, and `lead_lag` reads Bitcoin's price for any follower. Three of the four auxiliary feeds
are CSVs written once (2026-08-25) and refreshed by nothing.

**The research** (§2). Every one of the six new routes is weak or contested net of cost. That is consistent with
the rulings, which admit on MECHANISM and let the bar decide. It would be inconsistent with admission on yield,
which P3 (`artifacts/f04_rulings_2026-10-09/`) already measured as a re-look inflator.

**Why they disagreed.** In each case it is an unbuilt intent behind a later ruling: the map was frozen 2026-08-28,
and the 2026-09-01 widening never bumped it. The cap was ratified 2026-10-03, and nothing reads it. The admissions
were ruled 2026-10-12, and no code existed. No source was stale and no literature had been overturned.

## 2. Literature, graded

The full extraction is in the session scratchpad. Quotes were taken from the PDFs with pypdf, and where a source
could not be read it is marked CITED AND NOT QUOTED. Grades: A = peer-reviewed and replicated; A-1 = peer-reviewed,
one study; B = self-published by someone selling something; C = anecdote; E = pre-register.

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Bollerslev, Tauchen & Zhou 2009, *RFS* | VRP predicts quarterly index returns, t 2.86, R² 6.82% (p.17), 1990–2007, high-frequency RV | `vrp_timing`'s definition and its 63-bar hold |
| A | Bollerslev, Marrone, Xu & Zhou 2014, *JFQA* | replicated in 7 countries, peaking near 4 months; and **under no predictability the 95th-percentile R² is ~5–6%** at 2–4 months | the horizon; and the warning that BTZ's 6.82% barely clears noise |
| A-1 | Pyun 2019, *JFE* — **argues the other way** | out-of-sample R² −0.8% to 5.2%, "all far from being statistically significant", unless scaled by a variance beta | VRP is admitted on mechanism, never claimed to work |
| A | Baker, Bradley & Wurgler 2011, *FAJ*; Blitz & van Vliet 2007, *JPM* | long-only low-volatility: quintiles/deciles of trailing vol, monthly rebalance | `low_vol_rank`'s form |
| A-1 | Novy-Marx 2014; Cederburg & O'Doherty 2016; Hou, Xue & Zhang 2020 — **the other way** | explained by profitability/size/value; a conditional CAPM resolves it; the idiosyncratic-vol decile is not significant (t 1.71) | kept as a known-known on its replication record, not on these |
| A-1 | Liu, Tsyvinski & Wu 2022, *JF* | in crypto 1 of 10 volatility sorts is significant | `low_vol_rank` is scoped to equities |
| A | Gervais, Kaniel & Mingelgrin 2001, *JF*; Kaniel, Ozoguz & Starks 2012, *JFE* | high-volume premium on the stock's OWN volume (top 20% of its prior 49 days) | `volume_spike` scoped to own volume |
| A | Kaniel, Ozoguz & Starks 2012 — **the same paper, the other way** | not significant after institutional implicit costs in the G-7 | the bar decides; expect little |
| A-1 | Guo et al. 2024, *JEDC* | cross-crypto predictability out of sample after costs (long-short) | `lead_lag` scoped to crypto followers of Bitcoin |
| A | Chordia, Roll & Subrahmanyam 2005 — **the other way** | daily dependence is arbitraged within minutes | the bar decides |
| A-1 | Fantazzini & Kolodin 2020; Kristoufek 2020 — **the other way** | causality runs price → hash rate | `aux_trend` admitted on its ruling, expected weak |
| A-1 | Simon & Wiggins 2001 (TRIN contrarian); Brown & Cliff 2004 (no short-horizon prediction) | for and against | `aux_extreme` admitted on its ruling |
| B | Hurst, Ooi & Pedersen 2017 (AQR, sells funds) | combines 1/3/12-month speeds; 2010–16 Sharpe 0.06/0.30/0.73 — the fast speeds decayed first | a slow anchor plus one faster speed |
| A-1 | Bailey & López de Prado 2014; Harvey & Liu 2015 | every trial raises the bar | the cap, and counting earlier looks |
| A | Jensen, Kelly & Pedersen 2023, *JF* | 13 themes formed by correlation clustering (Ward on 1 − residual correlation) | themes are mechanism clusters, keyed on the rule |
| A | Hou, Xue & Zhang 2020, *RFS* — **the other way** | 65% of 452 anomalies fail at \|t\| 1.96 | expect most admitted routes to fail |
| B | Capriole "Hash Ribbons" (sells a fund) | 9 signals | not leaned on |

**Agreement:** every source agrees that the six routes are weak or contested, and none recommends admitting one
on observed yield. The rulings agree, admitting on mechanism with every look counted. The code now agrees,
admitting each route only where its mechanism applies, with its earlier looks counted.

## 3. Our own data — measured (grade D)

* **Within-theme correlation** (51 random cached daily series, candidate parameters, gross returns):
  ts_momentum and breakout correlate at **0.55**; stretch_reversion and rsi_reversion at **0.69**, one of the most
  redundant pairs in the theme; the lowest pairs sit near 0.07–0.14. Stored as
  `artifacts/f04_shape_map_2026-10-13/within_theme_correlation.json`.
* **What the cap changes:** before, 8 momentum and 7 reversal variants ran per (instrument, interval). After, 2
  and 2 run, plus CL-11's dated admissions where they are in scope (`scripts/mc_f04_shape_map.py` I3).
* **Real passes:** every live pass re-binds to its own family; under version 1 the four disagreements the row
  measured reproduce (I2).
* **The library's earlier looks** land on three hunted cells: lead_lag on ETH-USD (S147, 6 configurations),
  aux_trend on BTC-USD (S276, 3) and aux_extreme on GLD (S114, 6). Each count is read from the strategy's own last
  record. Every other library look is on SPY, FX ETFs or ETF baskets, which the scoped hunt never runs (I7).
* **The feeds:** hash rate and TRIN are last dated 2026-08-24. The ETF-volume and leader CSVs were written once,
  on 2026-08-25. Equity OHLCV volume is last dated 2026-09-01 and crypto OHLCV volume 2026-09-02. The VIX on the
  live cross-asset panel is current to 2026-10-09, and so is the estate's own BTC-USD.CC daily cache.

## 4. Simulation — the pair choice (`scripts/mc_f04_shape_map.py` I6, pre-registered)

Pre-registered before running (sha1 `f162bcd25c0cad909f6eadfc634159e2e864050d`). Four policies, run on real
variant returns with planted edges, judged by a Šidák bar at the spawned k, 200 reps × 51 series:

| theme / policy | FWER (null) | power, edge in one variant | power, edge in all | pair corr |
|---|---|---|---|---|
| momentum P0 (all 8, today) | 0.075 | 0.268 | 0.612 | — |
| momentum **P1 (a priori pair)** | 0.060 | **0.154** | 0.583 | 0.55 |
| momentum P2 (least-correlated) | 0.061 | 0.127 | 0.516 | 0.17 |
| momentum P3 (least-correlated, exposure ≥ ½) | 0.059 | 0.163 | 0.623 | 0.50 |
| reversal P0 (all 7) | 0.048 | 0.273 | 0.656 | — |
| reversal **P1** | 0.050 | **0.147** | 0.538 | 0.69 |
| reversal P2 | 0.044 | 0.097 | 0.397 | 0.06 |
| reversal P3 | 0.052 | 0.132 | 0.510 | 0.33 |

**D-I6 as written: P1 stands.** P2 loses power in every edge world, because the least-correlated partners are
the ones seldom in the market. P3 fails the reversal theme. **The cap's price is measured and is a reading for
Hussain, not a change:** when the edge sits in one variant, the pair finds it about a quarter of the time (P1
0.15 against P0 0.27), because that variant is spawned only 25–29% of the time. Addendum 533's own trade-off
priced exactly this.

## 5. Break-testing the research, and what I improvised

* **Diversity-first pair selection was the obvious improvement.** It was simulated and is REFUTED (§4).
* **The harness was wrong twice before it ran.** First, it demeaned each bootstrap resample, which makes the
  null t exactly 0 and FWER a vacuous 0. Second, it handed the policy every theme instead of one. Both were found
  before any result was read.
* **The scope was wrong in two ways, both found by running it.** First, the low-volatility peer set mixed stocks
  with gold funds (GLD, BAR, CEF): gold then ranks lowest on most dates and the rule becomes "hold gold". Peers are
  now single companies only. Second, scoping only the candidate would have left the judge's SPA model set (the
  whole grid) reading SPY's volume and a frozen leader column. The whole grid is now scoped per cell, from a
  pristine copy.
* **The VIX closes after the instrument.** It closes at 16:15 ET, after the US close and after London's, so the
  rule reads the PREVIOUS day's VIX. A planted same-day read is the I5 leak plant.
* **Two drafts of I5 itself read GREEN against that leak plant, and only running the plant showed it.**
  - Draft one perturbed only the VIX dated AFTER the cut. A same-day read never touches those dates.
  - Draft two perturbed from the cut-1 bar inclusive, but at six random cuts. The VRP position is held for 63-bar
    terms and is in the market 86% of the time, so a random cut almost never lands on a decision.
  - The shipped check audits every decision from flat: 207 of them on SPUS. At each one, the VIX dated that bar is
    tripled. Under the leak 165 of 206 decisions move; under the shipped rule 0 of 207 do.
  - The lesson: **a causality check must be exposed to the decisions it claims to protect.** The number of
    perturbations is not the measure.
* **The gate failed open, and a peer found it.** Session -a1 found that the loop raised on a missing
  `config/theme_variants.yaml`. It now degrades to the pre-F04 behaviour, with the cap off and the six new families
  withheld.
* **Checked before adopting:**
  - *Reused holdout:* the library's earlier looks read these cells' holdouts, so their configurations count into
    the deflation (CL-11 (4)).
  - *Hindsight labels:* none. Both new rules are causal by construction and by I5.
  - *Small N per cell:* `low_vol_rank` needs at least 10 ranked peers. `volume_spike` will likely never reach the
    bar, which the ruling accepted.
  - *Uncounted trials:* each spawn is a counted trial, as before, and the library looks are now counted.
  - *Cost differences:* none; the F10 cost route is unchanged.
  - *A settled ruling re-opened:* NONE.
  - *An existing module duplicated:* NONE — screening comes from `screening_stage.resolve`, the VIX from
    `cross_asset_panel.load`, parks go through `creation_gate`, and data gaps through `data_gaps`.

## 6. Self-resolved readings, PROVISIONAL

* R-F04-1: bind by the RULE (`bind_rule`), keeping `bind` shape-only (a test pins its signature).
* R-F04-2: the six new families' shapes (`shape_family_map.FAMILY_SHAPE`, `PROVISIONAL_SHAPES`).
* R-F04-3: their themes.
* R-F04-4: the first-pass pair, a priori, with diversity-first refuted.
* R-F04-5: the cap governs every (instrument, interval), so beyond-cap families are withheld on re-asks too, not
  only on new instruments, because 533 B measured today's practice as the corner to leave.
* R-F04-6: the scopes and the VRP index list.
* R-F04-7: 533 R3's third clause ("the present grids of 9–12 points are retired as search space") is MET by
  construction. Nowhere is a grid searched: the loop and the library both trade the pre-registered candidate.
  The grid's role as KC4's comparison set is R-CL-23's, and is unchanged.

## 7. Limits

* The pair MC's judge is a Šidák proxy, not the estate's eight doors.
* The VRP's realised variance is daily, not five-minute.
* The low-volatility panel uses 58 single names, not a market.
* Volume for ETFs held in the frozen CSV is never read, because own volume comes from OHLCV companions.
* 4 of the 6 new families wait on feeds with no producer, logged through the door. Until a producer exists they
  are admitted and park.

## 8. The provisional readings, break-tested after the fold (2026-10-13, same day)

Hussain asked whether R-F04-1..7 had been researched and break-tested before they were applied. Four had not:
R-F04-2, R-F04-3, R-F04-5 and R-F04-7, plus the VRP threshold inside R-F04-6. They were then pre-registered
(`artifacts/f04_provisional_2026-10-13/preregistration.md`, sha1 `416d9f8b…`) and run as
`scripts/mc_f04_provisional.py`: GREEN 5 of 5 on seeds 20261013 and 43, 4 of 4 plants RED. Measured on our own
cached series:

* **B1 (R-F04-2, -3), on real positions:**
  - lead_lag CONFIRMED momentum: phi 0.177 against reversal −0.279, 15 instruments.
  - aux_trend CONFIRMED momentum: phi 0.172, one instrument.
  - volume_spike, vrp_timing and low_vol_rank read DISTINCT from every capped theme (phi ≤ 0.15), so none is a
    disguised variant escaping the cap.
  - **aux_extreme was CONTRADICTED.** Its positions correlate with no reversal anchor (0.007), and it enters
    after the instrument's own 20-bar rise 361 times against 277 (p 0.001). It is a market-state read like the
    VRP. It moved to `threshold` / regime-fragility, as that theme's second first-pass variant. A disguised
    momentum family planted under its own theme reads ESCAPES THE CAP.
* **B2 (R-F04-5), simulated:**
  - **The pre-registered world was wrong about the live judge.** It assumed a bar that rises with the variants
    spawned. No live gate does that: g2 gates nothing since addendum 621, and KC4's model set is the family's own
    grid. That is a fact about the code, recorded independently of the result.
  - In that pre-registered world, letting all eight variants keep re-asking dominates: power 0.45 against
    0.155, FWER 0.040 against 0.045.
  - In the live judge's world, the same rule keeps the shipped cap. Eight variants raise the family-wise false
    pass from 0.096 to 0.303.
  - **So the cap is the only cross-rule control the estate has.** The better policy waits on a gate that counts
    looks across rules. Logged as CL-219, cluster F08 (CL-77's phase BHY, built and unwired).
* **B3 (the VRP threshold), on the real regressor with synthetic outcomes:**
  - The median stays. Above-zero and the top tercile beat it nowhere.
  - At BTZ's effect size the loop's screen detects VRP 9% of the time, a measured weakness of the screen and
    not of the threshold.
  - The re-implementation matches the shipped rule on 100% of bars.
* **B4 (R-F04-7), a static audit:** no production path selects over a grid. The only selections are in two
  research scripts, `scripts/plant_buckets.py` (a pooled fit) and `scripts/plant_strategies.py` (a planted
  leak). A first draft of the classifier matched words, read `best_case_bps` as an argmax, and was replaced by
  a structural check.
* **A correction to §5 and to addendum 694:** the library's earlier looks enter `effective_trials`, and that
  count feeds g2 alone. **They reach no gate**, CL-219.

**Agreement:** the data agree with five of the six shapes and themes. They disagree with aux_extreme's, and the
data win. The simulation agrees with the shipped cap under the judge that runs, and with the ruling's literal
"first pass" under a judge that counts. The difference is a missing gate, now on the record, not a choice
between readings.
