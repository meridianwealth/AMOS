# R-CL415 — is a symbol's daily file the same instrument as its own 1h file?

*F03 `DATA-GATE-GATES-NOTHING`, fault CL-415 (logged by prod-8a under addendum
945, 2026-10-27). Session adaptive-apex-oneclick-prod-c5, 2026-10-28. Build:
`adaptive_apex/series/sibling_identity.py`; station-1 check `sibling_identity`
(SHADOW); gate `scripts/mc_cl415_sibling_identity.py`; census
`tools/sibling_identity.py`.*

## §1 Station 1 — what the row says, and what the cache says

The row: for some symbols *"the daily file and the 1h file of the SAME symbol
describe unrelated returns"* (UNI, APE, APT, JUP, RARE `.CC`; JPYCHF, JPYEUR,
NOKCHF `.FOREX`), and *"which file is the wrong one is UNDETERMINED"*.

Measured on our own stores, 2026-10-28, every cached symbol holding a daily
and a 1h file (916), by a whole-file table (station 1's own script, kept in the
session scratchpad) and then by the build:

1. **The row's class is two classes, and only one is an identity fault.**
   * The crypto names: the DAILY file is a different, older token that shared
     the ticker. UNI-USD.CC's daily file runs 2019-10-21 (0.0076) to
     2025-04-17 (0.00016); Uniswap launched 2020-09 and the 1h file reads 7.20
     today. APT's daily file starts 2021-11 (Aptos launched 2022-10); JUP's
     2017 (Jupiter 2024-01); LUNA's ends at the 2022-05 collapse. Median
     |log(daily/1h)| at the ruled close: UNI 10.8, APT 9.7, JUP 6.6.
   * The JPY and NOK crosses are the SAME instrument: daily and 1h levels agree
     within 2% on 1,576 of 1,576 dates (JPYCHF median gap 0.39%). The daily
     file sits on a 3-significant-figure grid (JPYCHF 0.00525: a 1e-5 step is
     0.19% of price) and 79% of its last 500 daily bars are unchanged. That is
     the existing GATING `quantised` check's class (zero-return share above
     0.2, 1d), not an identity question.
2. **"Which file is wrong" is not undetermined for the crypto names.** The
   venue reference snapshot (`kraken_reference_prices.json`, 2026-09-09)
   WITNESSES the 1h file on UNI (venue 6.79, 1h 6.16, daily has no bar near
   the date), JUP (venue 0.2513, 1h 0.2333, daily 0.000318) and GMT. LUNA has
   no witness (neither file is within ln 3 of the venue's 5.4e-5).
3. **The class is larger than the row: 22 crypto symbols**, not 5 (ACT, ARB,
   APT, GMT, ZKP, NTRN, HFT, LAYER, STX, SUPER, GTC, UNI, RARE, LIT, JUP, MASK,
   STRK, CYBER, LUNA, OMNI, ONE, RED). MXNZAR.FOREX reads a level of 6.90 — a
   factor of 1,000, CL-308's unit step, which the row excluded and the build
   names rather than hides.
4. **A correlation cannot decide identity.** USDC-USD.CC reads UNRELATED in
   29 of 29 quarters on the clock reader, yet its levels agree within 0.05%:
   a pegged coin's returns are noise. LUNA's collision reads RELATED in some
   quarters. LEVELS decide it.
5. **The creation loop's daily hunt is already protected on the Kraken-listed
   names** — the GATING `identity` check refuses UNI's daily file (0.00016
   against 6.79). It is not protected where no venue reference exists (every
   FX cross, every non-Kraken token), it never reads a 1h hunt's daily
   sibling, and no reader that joins the two files passes station 1.

## §2 Graded sources

| Grade | Source | What it says, and what it shaped |
|---|---|---|
| A | Schwenkler, Shah & Yang, "Aggregate Confusion in Crypto Market Data", *Management Science* (forthcoming), doi:10.1287/mnsc.2025.00611 — READ (SEC-hosted copy) | *"pervasive mislabeling, identifier instability, and large cross-provider discrepancies"*; decides whether providers' series under one ticker are one coin by clustering on LEVELS (7-day mean market cap, then close); *"16% of the sample on CoinGecko is plagued with re-used IDs"*, LUNA among them. Shaped: identity is decided on levels, not returns. Not replicated; two authors are at a data firm. |
| A | Alexander & Dakos (2020), "A critical investigation of cryptocurrency data and analysis", *Quantitative Finance* 20(2), 173-188 — READ | Found a provider's clock error by comparing it with a second source over time (*"after 30 January 2018, the CG – CC spread moved completely out of line"*). Also the CONTRARY: cross-venue BTC end-of-day prices *"some are up to 4%. Other coins have even more deviant prices, which can be more than 10%"*. Shaped: the 0.10 level floor. |
| A | Brownlees & Gallo (2006), *CSDA* 51(4) — READ | Cleaning compares each price with its own neighbours. Shaped: such a rule cannot see a wrong-asset file (a dead token is internally consistent), so an OUTSIDE reference — the sibling file — is required. |
| A | Münnix, Schäfer & Guhr (2010), *Physica A* 389(21) — READ | *"the tick-size can distort the calculation of correlations"*. Shaped: a rounded file is a quality question, separated from identity. |
| A | Makarov & Schoar (2020), *JFE* 135(2) — ABSTRACT ONLY | The contrary: *"Cryptocurrency markets exhibit periods of large, recurrent arbitrage opportunities across exchanges."* Two files may legitimately differ in level; shaped the floor with Alexander & Dakos. |
| A | Vidal-Tomás (2022), *IRFA* 81 — ABSTRACT ONLY | The contrary: the main databases are adequate for liquid coins. Strict source purism discards usable data. Shaped: nothing is deleted; the check names and the remedy is a separate act. |
| B | Coin Metrics, "Resolving Ticker Collision for zkSync (zk) and Polyhedra Network (zkj)" — READ; Coin Metrics sells reference data | A ticker collision fixed by a DATE cut. Shaped: the estate's `TRUNCATE` pattern is a known fix; the reader locates the quarters a cut would need. |
| B | New York Fed, CRSP-FRB link documentation (2018) — READ; institutional documentation, not a paper | Tickers *"are reassigned and not unique"*; a permanent identifier is the equities answer. The vendor gives us only the ticker, so levels are what is left. |
| — | Lo & MacKinlay (1988), variance ratio, *RFS* 1(1); Roll (1984), the bid-ask bounce — CITED AND NOT QUOTED | Shape nothing on their own authority. The variance-ratio form of the statistic is carried by its own derivation (one instrument's log ratio is stationary, two instruments' is a random walk) and by the simulation (§5). |

## §3 Reconciling the three sources

* **The code** judged one file per hunt and read the pair only for its clock
  (`series_clock`), which says UNRELATED and stops. The `identity` check reads
  one file against the venue, where a venue lists the symbol.
* **The vault** (the row) intended a check that names or refuses the pair, and
  left which file is wrong UNDETERMINED.
* **The research** says identity is a level question (Schwenkler et al.),
  that legitimate cross-feed gaps exist up to ~10% (Alexander & Dakos), and
  that self-consistency checks cannot see a wrong asset (Brownlees & Gallo).

Why they disagreed: the row read a CORRELATION and inferred identity, which the
research says cannot work (and which USDC refutes on our own cache). The row
also took one class for two. Reconciled: identity on levels where both files
carry the same unit, on the stationarity of the log ratio where a file may be
adjusted; the rounded crosses stay with `quantised`; the venue reference names
the file where it can.

## §4 The design, and the three times it was wrong

Pre-registered before code (`artifacts/mc_cl415_sibling_identity/preregistration.md`),
amended three times, each before the run it governs:

1. **Original statistic: track = one-day |dL| over the daily move.** The
   reader's first smoke run on the live cache false-alarmed on illiquid ADRs:
   SMCAY 3 of 23 quarters, DIFTY 8 of 19, at a CONSTANT level (DIFTY
   1.78-1.84). The 1h last print of an illiquid ADR is a bid-ask bounce (18
   bars a week alternating 23.00 / 23.25 / 24.25), larger than the daily move.
2. **Amendment 1: the same ratio over five days.** It cured SMCAY on the cache
   but, on the gate's first quick run (seed 7, 10 worlds), the simulated 3%
   spread still false-alarmed in 22.8% of quarters, and an independent
   collision at 2x the level was caught in only 88.9%.
3. **Amendment 3: the variance ratio of L itself**, median |L(i) - L(i-10)| /
   (sqrt 10 x median |L(i) - L(i-1)|): ~0.32 for one instrument, whatever the
   noise; ~1 for two, however correlated. The line is the geometric midpoint,
   10^(-1/4) = 0.5623, an a priori rule. K = 10 was chosen on exploration
   seed 99, never a gate seed.

Amendment 2 corrected the GATE before it ran: an invariant demanding 90% power
on a collision correlated 0.6 contradicted the build's own theory (that case
is a reported limit), and a plant made unfireable by amendment 1 was replaced
by one that restores the original statistic.

The check, before adopting: no holdout is reused (no strategy is judged); no
hindsight label (each quarter reads only its own files); N per cell is the
pre-registered 40-date floor; no trial is counted because nothing is selected;
no cost differs; no settled ruling is re-opened (the check enters SHADOW under
CL-39 sub-ruling 1); no module is duplicated — `series_clock` answers WHICH
clock and is imported, `data_defects.identity` answers file-against-venue and
its line is reused, never re-chosen.

## §5 Simulation, and our own stores

`scripts/mc_cl415_sibling_identity.py` under amendment 4, four seeds (7, 11,
415 fixed; 281028 fresh, fixed in the pre-registration), 200 simulated worlds
per scenario per seed; records `artifacts/mc_cl415_sibling_identity/run_seed*.json`,
the amendment-3 records kept under `seen_runs/`.

| Invariant | Reading (every seed) |
|---|---|
| I1 no false alarm on one instrument | 0 contradicted in 21,200 quarters (24/7, 24/5 rounded to 3 s.f., adjusted equity, illiquid ADR with a 3% bounce, a peg, a one-day offset clock) |
| I2 power | P-COLLIDE 100%, P-UNIT 100%, P-COLLIDE-2X 96.1-97.1% |
| I3 locality | P-PARTIAL 1,800 of 1,800 quarters after the break, 0 of 1,600 before |
| I4 / I5 witness and station | every separable world names the 1h file, breaches on the daily and clears the 1h; the one inseparable world per seed names none and holds both |
| I6 accounting, I7 determinism | hold |
| Plants | 20 of 20 RED (nolevel, notrack, levelforequity, k1, wholefile on four seeds); twin GREEN |
| Stated limit | P-COLLIDE-CORR (rho 0.6, level within ln 3): 77.1-78.2% caught |

**Measured on our own stores (the live leg, 916 symbols): RED on L1 alone.**
27 symbols carry at least one CONTRADICTED quarter: the 21 measurable crypto
collisions of §1 (RED-USD.CC's overlap is 41 days, under the floor in every
quarter: UNMEASURED, named), MXNZAR.FOREX (CL-308's x1000 step), COHR.US (a
TRUE equity ticker reuse found by the reader and no row: the daily file is
II-VI's adjusted history, 62.66 on 2021-09-01, the 1h file Coherent Inc,
253.47 the same day, joined at the July 2022 merger), APE-USD.CC (TRUE: another
token in the daily file until mid-2023), and three single quarters on
otherwise clean equities — AHCHY.US (1 of 19), ROL.US (1 of 24), SAR.US
(1 of 24). In-scope false alarms: 3 contradicted quarters in 18,162 measured
(0.017%). AHCHY's 1 of 19 exceeds the pre-registered 1 in 20 per symbol, and
the check was NOT redefined to pass it: the gate stays RED on L1. It is why the
check stays SHADOW — CL-39 sub-ruling 1 promotes only on zero clean false
alarms.

On the money path, measured the same day: of 23 judged passes, 4 stand on a
contradicted symbol, all MXNZAR.FOREX daily (addendum 665 already ruled them
VOID); the paper book's only overlap is MXNZAR (CL-308's own). APT, ARB and
STX are in `config/instrument_universe.yaml`; APT's `TRUNCATE` cut leaves the
other token's history from 2022-10 to 2025-06 in place.

**Agreement:** the three legs agree. The research (Schwenkler et al., grade A)
says identity is decided on levels; our own cache confirms it — a correlation
called a pegged coin unrelated and a collision related — and the simulation
shows the level route alone misses a collision within ln 3 that the variance
ratio catches. They DISAGREED once and the measurement won: the a priori
premise that one instrument's one-day log-ratio change stays below its daily
move was refuted by an illiquid ADR on our cache, which the literature on the
bid-ask bounce (Roll, cited and not quoted) would have predicted. The
remaining disagreement is stated, not resolved: one real-data false alarm in
19 quarters on AHCHY.US, which the simulated worlds never produced.

## §6 Limits

* The pair read is daily against 1h. A 15m, 4h or 8h file is not read
  against anything here; station 1 records None for those intervals.
* An equity collision between two instruments that TRACK each other (two
  share classes of one company) is not seen: on an adjusted class only the
  variance ratio is evidence.
* A collision correlated 0.6 or more with its namesake, at a level within
  ln 3 of it, is caught in roughly 70% of quarters (a stated limit, amendment 2).
* The venue snapshot is one date and lists crypto only; elsewhere the witness
  is UNDETERMINED and both files are held.
* Nothing is refused yet: the check is SHADOW. Promotion is a separate act.
