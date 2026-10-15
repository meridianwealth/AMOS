# R-F13 — breadth and theme: what the estate can reach, what it hunts, and how breadth is admitted and held

Cluster F13 `BREADTH-AND-THEME` — CL-18, CL-32, CL-33, CL-35, CL-98 (and CL-220,
found and folded here). 2026-10-13, session prod-40.

Rulings read, all RATIFIED 2026-10-03 (addendum 533 R1, R2, R3, R5 as revised;
the ratification note sits in addendum 534's block, which is why CL-98 cites
"534 R3"): R1 the theme vocabulary of seven; R2 the admission bar (a screen pass
on at least one cell AND the book's effective rank up by >= 0.5 at 3,300 bars);
R3 two variants per theme; R5 no numeric target — the effective rank measured
yearly with its sd, never to fall. Nothing below changes a ruled number.

## 1. The breadth statistic — sources, graded

| Grade | Source | Quote (page) | What it settles here |
|---|---|---|---|
| A | Roy & Vetterli 2007, EUSIPCO, "The effective rank" | "erank(A) = exp{H(p1,...,pQ)}" (p.606); a highly correlated Gaussian pair has "an effective rank slightly greater than one" (p.607) | The ruled statistic is a measure of dimensionality: a duplicate pair counts as more than one |
| A | Plerou et al. 2002, PRE 65 066126, §VI.E | "eigenvectors corresponding to the smallest eigenvalues contain as significant participants, pairs of stocks which have the largest values of Cij" | The small eigenvalue of a near-duplicate pair (about 1 - rho) is the SPREAD between them, not a source |
| A | Laloux, Cizeau, Bouchaud & Potters 1999, PRL 83 | "lambda max/min = sigma^2(1 + 1/Q +- 2 sqrt(1/Q))"; "the smallest eigenvalues of this matrix are the most sensitive to this 'noise'" (p.1) | Eigenvalues far below the bulk are near-collinearity, not independent bets |
| A | Bouchaud & Potters 2009, arXiv:0910.1205 | "small eigenvalues correspond to long-short portfolios ... the difference between two very strongly correlated stocks" (p.17) | As Plerou |
| A | Deguest, Martellini & Meucci 2013, SSRN 2355778 | "ENB measures the effective number of (uncorrelated) baskets"; PCA weaknesses: "lack of clear interpretation ... difficulty to estimate the sign" (p.3) | ENB is a property of a held portfolio; the weight-free eigen-entropy is a different object |
| A | López de Prado & Lewis 2019, Quantitative Finance (SSRN 3167017) | clustering "determines the number of effectively uncorrelated trials" (p.2) | Independent bets are counted by clusters, and the authors call it a proxy |
| B | Polakow & Gebbie, arXiv physics/0601166 (practitioners at an asset manager) | the effective number of bets is "the smallest M resulting from uniquely arranging N objects ... into M clusters" (p.5) | A cluster count does not fall when a duplicate is dropped |
| B | Portfolio Optimizer blog (sells an optimisation API) | PCA-ENB "leads to counter-intuitive results" | Shapes only |

CITED AND NOT QUOTED (shapes nothing): Meucci 2009 *Risk* (SSRN 403 — read only through DMM 2013); Meucci-Santangelo-Deguest 2015 full paper (abstract only); Carli-Deguest-Martellini 2014; Grinold 1989; Ding-Martin 2017; Politis-Romano 1994; Künsch 1989.

**Arguing the other way:** Deguest-Martellini-Meucci and the minimum-torsion line argue for entropy over UNCORRELATED FACTORS tied to the process, not for a cluster count; and no source settles the sampling error of an eigen-entropy on dependent returns — the block bootstrap used here is chosen a priori and pre-registered, not quoted.

## 2. The theme requirements — sources, graded

| Grade | Source | Quote (page) | Requirement |
|---|---|---|---|
| A | Jensen, Kelly & Pedersen 2023 J. Finance (NBER w28432) | "We group factors into clusters using hierarchical agglomerative clustering ... one minus their pairwise correlation" (p.30) | Themes are correlation clusters; a theme can mix price and accounting members |
| A | Moskowitz, Ooi & Pedersen 2012 JFE | "go long the contract if positive and short if negative" (p.6); 58 futures (p.1) | The canonical TSMOM needs a short side and futures; a long/flat spot version is untested (E) |
| A | Frazzini & Pedersen 2014 JFE | "holding $1.4 of low-beta stocks and short-selling $0.7 of high-beta stocks" (p.3) | BAB needs leverage and a short: unreachable |
| B | Blitz & van Vliet 2007 (Robeco sells low-volatility funds) | "leverage is needed in order to take full advantage of the attractive absolute returns of low risk stocks" (p.13) | Long-only low-vol keeps the risk-adjusted part |
| A | Bali, Cakici & Whitelaw 2011 JFE | "average returns of deciles 1 to 7 are approximately the same ... from decile 7 to decile 10, average returns drop" (p.7) | The MAX premium is the short leg: long-only is an exclusion screen |
| A | Gervais, Kaniel & Mingelgrin 2001 J. Finance | "unusually high (low) trading volume ... tend to appreciate (depreciate)" (p.4) | Needs volume and a cross-section |
| A | Koijen, Moskowitz, Pedersen & Vrugt 2018 JFE | currency carry is "the interest rate differential between two countries" (p.3); commodity carry is "the slope between two futures prices" (p.13) | Two carry routes: interest (riba) and the futures basis |
| A | Israel & Moskowitz 2013 JFE (abstract) | "long positions make up almost all of size, 60% of value, and half of momentum profits" | Long-only is a degradation, not a binary |
| A | Stambaugh, Yu & Yuan 2012 JFE | "78% of the benchmark adjusted profits from shorting that leg occur in months following high sentiment" (p.4) | Anomaly mispricing concentrates in the short leg |
| A | Hou, Xue & Zhang 2020 RFS | short-term reversal, Amihud and MAX "do not survive" (p.3) | Existence is a separate axis, graded beside reachability |

Normative, not graded on the scale: AAOIFI Shari'ah Standard No. 20 as adopted by the State Bank of Pakistan (Circular C3, App. A, p.3): "It is not permitted according to the Shari'ah to undertake futures contracts either through their formation or trading." It disagrees with the estate's R-CL-21 — logged as CL-221 for the Sharia authority, not resolved here.

C, shapes nothing: a Shariah advisory firm's note calling retail spot FX impermissible — passed to governance in the addendum, never into the map.

CITED AND NOT QUOTED: Jegadeesh-Titman 1993; Jegadeesh 1990; Lehmann 1990; Heston-Sadka 2008; AAOIFI's own text (members only).

## 3. The estate's own measurements (station 1, derived from data)

Measured 2026-10-13 on CL-18's five series (AMD, BTC, EURUSD, SPY, XAUUSD) at 3,300 bars, the 16 pre-F04 families at their fixed candidates, gross:

- The 16-family book's effective rank is 6.9-7.7; the CAPPED book (R3's first-pass families that run on a price series: 5) is 3.6-4.1. **The ruled cap lowers the ruled statistic by ~3.3**, paired block-bootstrap sd 0.12-0.23. Read literally, R5 forbids R3.
- Leave-one-out contributions span -0.38 to +0.83. The rank is not monotone: removing `ts_momentum`, `ma_cross` or `martingale_dca` RAISES it on several series.
- `dead_cat` has 0% exposure on EURUSD, SPY and XAUUSD and still adds ~0.8 — `family_collinearity._pearson` returns 0.0 for a constant stream. Since F04, `low_vol_rank` and `vrp_timing` are constant on all five series too: two more phantom bets per instrument in F24's re-measure. Logged and folded as CL-220.
- The live screen passes 7,458 of 9,799 screen looks in `data/trials/kc4_pool.jsonl` and records no p-value; 129 looks carry the rule token CL-113 added.
- The fundamentals cache holds quarterly statements back to 1985 WITH `filing_date` for 60 names — point-in-time-capable accounting history. R1's stated basis for excluding the accounting themes ("fundamentals the estate does not buy") was untrue when ruled.

## 4. The simulations (`scripts/mc_f13_breadth.py`, pre-registered)

Pre-registration `artifacts/f13_breadth_2026-10-13/preregistration.md` (sha1 833ef7da), addendum D7 (61279c4e) and addendum 2, D8 (428646f6), written after a development run and disclosed as such; and addendum 3, D9 (b57ee12d), written AFTER the full D8 runs because the `raw_never_fall` plant read GREEN under D8 alone, disclosed as such and carrying its own DROP rule. Results: the table below, from the full-count runs on seeds 20261013 (run twice) and 43; the D8-only runs are kept under `d8_runs/`.

| Invariant | seed 20261013 | seed 43 | Reading |
|---|---|---|---|
| I1 R2's screen leg (reported) | literal admits nulls 0.644 at k=20, 0.957 at k=60; BHY holds nulls at 0.012-0.015, power 0.4905 at 10% edge over 60 | literal 0.637 / 0.949; BHY 0.011-0.016, power 0.48475 | RED as pre-registered: the literal reading fails size, BHY fails its 0.50 power line, R-F13-1 DROPPED, raised as CL-246 |
| I2 raw rank catches real losses | act B FALL 1.0; act C raw delta -0.053; act D raw delta -1.767, FALL 1.0 | act D raw delta -1.771, FALL 1.0 | GREEN |
| I3 statistics compared (reported) | effective rank, participation ratio, MP signal count, clusters per planted world | same | reported only; the ruled statistic is kept |
| I4 admission reads planted families | 1.0 on new 5 of 5, variant 5 of 5, new 1 of 5 (300 reps) | same | GREEN |
| I5 a constant stream is not a bet | rank 6.543 without and with the flat stream; it is excluded and named | same | GREEN |
| I6 coverage map against permissions | today, futures, rates carry closed, no-volume worlds all read as specified | same | GREEN |
| I7 D7 (significance alone, reported) | act A FALL 0.42 | act A FALL 0.387 | RED, recorded and not re-cut; superseded by D8 |
| I8 D8 + D9 on representatives | act A 0.0, act B 1.0, act C 0.0 (delta +0.005), act D 0.0 (delta +0.202) | act A 0.0, act B 1.0, act C 0.0, act D 0.0 (delta +0.2005) | GREEN on both: a pruned duplicate is not a fall, a lost source is |
| Determinism | digest 7cefb4f57baa, identical on the repeat | digest 09f322072b16 | - |
| Plants (quick) | `raw_never_fall`, `max_aggregate`, `zero_as_independent`, `sharia_unlockable` each RED; clean GREEN | - | every plant discriminates (`run_plants_quick.txt`) |

Under D8 alone the `raw_never_fall` plant read GREEN (act C's raw delta sits inside the 0.10 floor, so the floor held it and the representatives were never exercised); D9's act D is R3's own shape and now separates the two readings: raw -1.77 FALL, representatives +0.20 HOLD.

## 5. Reconciled — code, vault, research

- **The code ran nothing the rulings asked for on breadth.** The vault ruled the bar, the cap, the record; F24 built the measurement and F04 the cap; no admission path, no record and no coverage existed. That is unbuilt intent, not a disagreement.
- **The vault's R3 and R5 collide in the code's arithmetic**, and the research says why: the ruled statistic credits near-duplicates with partial bets (§1). Reading R-F13-2 keeps the ruled statistic and computes it over cluster representatives for the never-fall comparison, so a pruned duplicate is not a fall and a lost source is.
- **The vault's R2 screen conjunct is not load-bearing as worded** once many cells are screened: "passed on at least one cell" at 5% per cell admits a noise family with probability 1 - 0.95^k (D1: 0.65 at 20 cells, 0.95 at 60). The estate already rules a control that fixes the size — BHY at phase end (CL-77 (a)) — and the draft reading R-F13-1 applied it to the family's looks; **it failed its own pre-registered power line** (0.49 at 10% edge cells over 60, against 0.50) and was DROPPED. The leg is built as ruled (the literal reading), the BHY state is reported beside it, and the choice is raised to Hussain as a fault row. With the live screen recording no p-value (register row L09's open part), the leg reads UNMEASURED, never passed.
- **The vault's R1 rests on a premise the cache contradicts** (60 names of point-in-time accounting history). The map flags the nine accounting themes "a vocabulary act is owed"; the vocabulary is Hussain's and is not changed here.
- **The research's long-only finding reshapes the map**: long-only is recorded per route as the share of the premium the long leg carries, with its source, and gates nothing.

**Agreement:** all three legs agree that the effective rank over the full spectrum is a dimensionality measure that rewards duplicates and flat streams (the literature says so, our cache shows the cap's -3.3 and the phantom streams, the simulation reproduces both); they disagree on what should count bets — clusters (López de Prado; our representatives) against factor entropy (Meucci's later line) — and that disagreement is why the ruled statistic is kept and only its never-fall comparison is read on representatives.

## 6. Self-resolved readings — PROVISIONAL until Hussain's confirm

- ~~**R-F13-1** R2's screen conjunct = at least one look surviving BHY at q 0.05 over every look the family took (the CL-77 (a) control); no measured p-value = UNMEASURED.~~ DROPPED 2026-10-13: BHY's power at 10% edge cells over 60 was 0.4905 and 0.48475, under the pre-registered 0.50. The leg is the ruled literal reading; the choice is Hussain's (fault row).
- **R-F13-2** R5's never-fall is the ruled rank over cluster representatives (average linkage, cut at rho 0.50), paired on one window, FALL iff the delta < -max(1.645 x paired sd, 0.10) (D8; 0.10 is R5's own sd); the raw rank's delta is reported beside it. D7 (significance alone) FAILED on act A and is recorded, not re-cut; D9 (the cap-shaped prune, act D) was added after the full runs because the raw-rank twin read D8 GREEN.
- **R-F13-3** R2's delta across instruments = the median over in-scope reference instruments with the ruled 3,300 bars.
- **R-F13-4** a constant stream is excluded from every breadth figure and named; no exposure floor above zero.
- **R-F13-5** the theme requirements table (routes, Sharia line, long-leg share, existence grade) and the four map states; an out-of-mandate theme whose route is met reads "a vocabulary act is owed", never in-vocabulary.
- **R-F13-6** the pre-R2 families are grandfathered by date; F04's six stand on the CL-11 / CL-23 rulings that name them, their R2 readings recorded.
- **R-F13-7** R3 and R5 were ratified in one act, so R5's baseline is the POST-cap book: the first record measures the cap's act against the 16 pre-cap families and records it as R3's price (`r3_cap_price`, `r3_cap_clusters_lost`), never as an R5 breach. On representatives the cap still reads FALL on all five series (delta -1.0 to -2.25): the clusters it lost are bollinger_squeeze and vcp everywhere (exposure 3-18%), plus one series-specific family on three series — real sources by the representatives' own count, which is the finding, not a defect of the reading.

*Dated note, 2026-10-15 (session prod-f77; fault CL-266, ruled by Hussain in ledger addendum 729).* R-F13-2's representative rank reads breadth through a HARD cut at rho 0.50, so a family that BRIDGES two clusters merges them, and adding it read as a fall: representative delta about -0.80 while the raw rank rose 0.39 to 0.48. Five changes to the statistic were measured over two pre-registered rounds, and none passed (`artifacts/breaktest_rf77_2_2026-10-15/cl266/RESULT.md`): the raw rank, the cut moved to 0.70 or 0.30, a soft mean over cuts, FALL-only-if-both, and one partition over both memberships. **Ruled "adopt": the statistic stays, and an act that only ADDS families is never a never-fall FALL** (`never_fall`, `addition_only`). Both deltas are still recorded, and `statistic_state` keeps what the statistic alone read. The rule is post-hoc and untested on real streams; it was presented as such. Known gaps, pinned by tests in `tests/test_f13_breadth_and_theme.py`: a MIXED act (a bridge added and something dropped) reads by the statistic; and once a bridge is in, a later drop of the source it merged reads HOLDS, where with no bridge it reads FALL. The second is R-F13-2's own property, not the rule's.
