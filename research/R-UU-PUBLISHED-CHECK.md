# R-UU-PUBLISHED-CHECK — should the unknown-unknown finder check the literature first, and target current conditions?

*2026-10-13/14. Research, measurement and simulation; ruled 2026-10-14 (§8). Asked by Hussain in session, three
questions:*

1. *"is it worth it that we look at if there is a shape which the literature or the competition has discovered in
   that point in time before we look with no hypothesis? research and check"*
2. *"we need to atleast make sure we're looking in places which benefit us in the current regime/market condition
   for the current quarter or whatever research backed timeframe. our aim is to achive our milestone quick and this
   would help. research and break test this as well."* — and its follow-up, *"can we predict the shuffling of the
   top 20% so we dont do a regime based prediction but a regime relative prediction"*
3. *"can we run a simulation against the current unknown unknown finder and the one with these improvements folded
   in to analyse performance"*

Nothing here is built. The finder is `adaptive_apex/research/uu_finder.py` (CL-21), unwired (L22).

## 1. How the finder spends its looks and its budget (as ruled, CL-34)

Every instrument with at least 1,860 daily bars is looked at once per quarter, one at a time on its own history
plus one partner series; the looks are one Benjamini-Hochberg family within the tier and are NOT counted as rule
trials. Buckets are never tested as a group. UU's 15% is spent AFTER the look: fired leads go to the mechanism
proposer strongest first until the quarter's share is spent; the rest wait by name.

## 2. The literature check (question 1)

**Own data first (R4 step 1).** The finder's only real-data reading (`artifacts/mc_uu_none_path_real.json`, 32
daily series, 2026-10-07) fired on 10. Their top clusters, re-read this session:

| Leads | Top cluster | Filed by rule B as | Published, dated before the data |
|---|---|---|---|
| 7 | PARTNER (SPY's lagged return; six foreign ADRs) | NONE (new shape) | Lo & MacKinlay 1990 — nonsynchronous trading (A, CITED AND NOT QUOTED) |
| 1 | VOL | NONE (new shape) | a volatility-conditioned mean — an old literature, mapping ours, graded B |
| 2 | MA, TREND | known shape | our own map |

All 8 rule-B "new shape" leads were effects published decades before the data. The planned stale-price check is a
literature check for one effect.

**Every out-of-vocabulary cluster already has a published effect.** PARTNER: Lo & MacKinlay 1990; Hou 2007; in
crypto, Guo, Sang, Tu & Wang 2024 (*J. Economic Dynamics & Control* 163) on cross-coin lead-lag. VOLUME: Llorente,
Michaely, Saar & Wang 2002 (*RFS* 15(4)) — volume decides whether a return continues or reverses; Bianchi, Babiak &
Dickerson 2022 (*J. Banking & Finance* 142) — the lagged-return-by-volume interaction predicts crypto returns.

**Why the date matters.** McLean & Pontiff 2016 (*J. Finance* 71(1), abstract read): 97 predictors, returns 26%
lower out-of-sample and 58% lower post-publication, about 32% attributed to publication-informed trading. A matched
lead should carry its publication date: it says how crowded the effect is likely to be. Martin & Nagel 2022 (*JFE*):
in a high-dimensional world in-sample predictability appears even when investors learn optimally; out-of-sample tests
keep their meaning — the finder's walk-forward design is the right one, and a point-in-time catalogue is its
literature analogue.

**Only replicated effects.** Harvey, Liu & Zhu 2016 (*RFS*): the factor zoo; a new factor should clear t > 3.
Jensen, Kelly & Pedersen 2023 (*J. Finance* 78(5)): most factors do replicate and cluster into 13 themes. Chen &
Zimmermann 2022 (*Critical Finance Review* 11(2)) publish 319 predictors with their sources — a dated catalogue
exists for equities; none of comparable quality was found for crypto.

**"The competition"** can only mean public work (papers, preprints, practitioner posts, products); private desks'
discoveries are unobservable. Stated as a limit, not solved.

## 3. Targeting current conditions (question 2)

`scripts/mc_uu_regime_target.py` → `artifacts/mc_uu_regime_target_2026-10-14.json` (1,294 cached daily series, 35
quarters 2018-2026, Ljung-Box Q over lags 1..5 on returns standardised by trailing 20-day vol):

| | Crypto | FX | Equities |
|---|---|---|---|
| rank correlation of predictability, quarter to next (0 = chance) | 0.13 (±0.02) | 0.05 (±0.03) | 0.01 (±0.01) |
| top 20% that stay top 20% (20% = chance) | 33% | 24% | 21% |

The same at 1, 2 and 4 quarters of lookback. Direction does not carry (lag-1 sign agrees 53%). High-vol quarters are
barely more predictable (7.1% vs 6.5% flagged). Literature: Lo's adaptive markets; Tran & Leirvik 2020 (*FRL* 35,
crypto efficiency is time-varying); Henkel, Martin & Nardari 2011 (*JFE* 99, predictability in contractions);
Gupta & Kelly 2019 (*JPM*, one-month factor momentum positive for 59 of 65 factors); Asness, Chandra, Ilmanen &
Israel 2017 (*JPM*, value-based factor timing does not work).

**Break-test.** Selecting on last quarter and then testing a window that contains it raised the false-alarm rate
from 8.0% to 8.75% on GARCH-t null series; testing only later data did not (7.1% vs 7.9%). The spec forbids regime
as an input to the screen (`amos_creation_loop_v21.yaml`, `edge_screen`: *"regime label is NOT an input here"*) — so
any targeting could only ever set the proposer's ORDER, never what is looked at.

## 4. Regime-relative reshuffle (question 2's follow-up)

`scripts/mc_uu_shuffle.py` → `artifacts/mc_uu_shuffle_2026-10-14.json` (crypto, median 227 coins, 34 quarterly and
100 monthly-stepped handovers). Four whole-market readings known at the quarter's end (Bitcoin up, Bitcoin vol
high, cross-section dispersion high, market-wide predictability high) do NOT predict the reshuffle of the top 20%:
stay rates 29-35% either way, 1 of 8 tests under 5% and with identical stay rates there. Walk-forward: coin traits
(beta to Bitcoin strongest, negative; vol and current predictability positive) beat last quarter's ranking, 36.4% vs
31.6% top-20% hit (+4.8 ± 1.1); adding the market regime made it worse (-2.2 ± 0.9). Literature: Daniel & Moskowitz
2016 (*JFE*) — rankings reverse in rare panic states; Kim, Shamsuddin & Lim 2011 — predictability follows crises and
bubbles, rare events a 34-quarter sample barely holds. Persistence is about twice as strong in the coins with any
zero-return days (0.22 vs 0.10), so part of it is stale prices.

## 5. The simulation (question 3) — `scripts/mc_uu_improvements.py`

**Leg 1, filing, on planted worlds** (16 worlds × 60 reps, seed 20261014; worlds, battery, residual rule and
attribution are `scripts/mc_uu_none_path.py`'s; paired — one battery and attribution per cell, read by every arm).
Truths fixed before the run. Record: `artifacts/mc_uu_improvements_v2_seed20261014_reps60_legboth.json`.

| | Current | Improved: top-cluster match | **Improved, CONFIRMED** | Improved + VOL |
|---|---|---|---|---|
| published effects filed as a NEW shape | 81% | 25% | **30%** | 11% |
| published effects routed PUBLISHED with a citation | 0% | 58% | 51% | 81% |
| novel structure filed new (any lane) | 82% | 75% | **79%** | 61% |
| novel structure NONE-STRONG | 12% | 7% | 7% | 5% |
| in-vocabulary shapes filed new | 36% | 29% | 32% | 29% |
| proposer budget on published or null | 24% | 23% | 23% | 22% |

The plain top-cluster match sent 12% of the 11-day cycle (a novel world) to PUBLISHED: attribution on a novel
structure is noisy. CONFIRMED routes PUBLISHED only when the residual with the published clusters also stripped no
longer fires; otherwise NONE-WEAK. It removes the cycle's mis-route (0%) and keeps 79% of novel structure filed new.
VOL on the list cuts novel recall to 61%, so it stays off until a grade-A citation exists. The budget saving is
nil: PARTNER-led leads are already held, and weak lanes already wait. The gain is that published effects stop
reaching the sitting as new shapes.

**Leg 2, the queue, on real crypto.** The first run's (`..._seed20261014_reps60_legboth.json`) "p-order" used last
quarter's strength — improvement 6 itself, not the ruled order — and is superseded, kept (append-only). v2 takes
leads = coins whose 1,500-bar dependence is significant (the finder's firing, by proxy), 17 quarters, ~28 leads
each; outcome = still significant next quarter:

| budget per quarter | RULED (long-window strength) | current-quarter strength | coin traits vs Bitcoin |
|---|---|---|---|
| 5 | 18.8% | 22.4% (±3.1) | 24.7% (±5.6) |
| 10 | 18.8% | 18.8% (±3.2) | 21.2% (±2.8) |
| 20 | 13.6% | 13.6% (±0.9) | 14.3% (±1.0) |

No order beats the ruled one beyond noise; §4's +4.8 points was over all coins and does not hold among fired leads.

## 6. The honest limits

* Planted structures at one amplitude each; 60 reps a world; the CURRENT column was not reconciled figure by figure
  against 7d's summary, whose metrics are defined differently.
* Leg 2 uses Ljung-Box Q as a proxy for the finder's battery (which needs 1,860 bars and cannot be re-run per
  quarter); survivors only (Ammann et al. 2022 put crypto survivorship at 62% a year equal-weighted).
* Lo & MacKinlay, Hou and the VOL literature are CITED AND NOT QUOTED; the other sources were read at abstract or
  search-summary level this session.
* Bucket-level (pooled) looks were asked about and not researched.
* None of this moves the milestone until the finder is wired (L22).

## 7. What the improvements list became

Kept (ruled §8): strip the published clusters before the residual test; file a confirmed match PUBLISHED with its
citation and date and route it to the known tiers; the stale-price hold is the catalogue's first entry; papers count
only from their publication date when the finder is tested on the past. Dropped by measurement: ordering the queue
by current conditions, by coin traits, or by whole-market regime; VOL on the catalogue.

**Agreement:** the three legs agree. The literature says the finder's out-of-vocabulary clusters are all published
and that publication dates the effect; the own-data leg found all 8 real "new shape" leads were published effects;
the simulation measured that a confirmed catalogue check cuts published effects filed as new from 81% to 30% at a
cost of 3 points of novel recall, and that no queue reordering beats strongest-first.

## 8. Ruled

*2026-10-14, ledger addendum 704:* RULED by Hussain, verbatim *"ruled"*, in answer to the session's two-line summary
of §5 — *"The stricter published-effect check works: published effects wrongly filed as new shapes fall from 81% to
30%, and genuinely new patterns flagged as new drop only from 82% to 79%. The queue-order changes made no measurable
difference, so "strongest lead first" stays as ruled; the check needs your ruling before anything is logged or
built."* The formulation and its fault row are in the addendum.

## 9. Graded sources (appended 2026-10-14, session prod-49, at CL-249's build)

*Appended, nothing above changed.* The grades were in the prose of section 2; the proposal-legs check
(`tools/r24_conformance.py`) reads them only from a table, so the note read as having no graded source. Scale:
**A** peer-reviewed and replicated; **B** practitioner-measured, self-published; **C** marketing or anecdote;
**E** worth pre-registering as an experiment. Dates are the journal's cover month, re-verified this session against
each publisher or repository record (Crossref, RePEc, the Warwick repository).

| Grade | Source | What it carries here |
|---|---|---|
| A | Lo & MacKinlay 1990, *RFS* 3(2) 175-205 | PARTNER: cross-security lead-lag from nonsynchronous prices; the catalogue's first PARTNER date, 1990-04-30 |
| A | Hou 2007, *RFS* 20(4) 1113-1138 | PARTNER: lead-lag runs from large to small within industries; replicates the effect |
| A | Llorente, Michaely, Saar & Wang 2002, *RFS* 15(4) 1005-1047 | VOLUME: volume decides continuation or reversal; the catalogue's VOLUME date |
| A | McLean & Pontiff 2016, *J. Finance* 71(1) | why the date matters: 58% lower returns post-publication |
| A | Jensen, Kelly & Pedersen 2023, *J. Finance* 78(5) | **the other way**: most published factors DO replicate, so "published" is not "dead" — a PUBLISHED lead is routed to the known tiers, never discarded |
| E | Bianchi, Babiak & Dickerson 2022, *J. Banking & Finance* 142, 106547 | VOLUME in crypto: peer-reviewed, a single study, not yet replicated; it dates the effect in crypto and the entry stands on Llorente et al. |
| E | Guo, Sang, Tu & Wang 2024, *J. Economic Dynamics & Control* 163 | cross-coin lead-lag: single study; not on the catalogue |

**Agreement:** the three legs agree. The graded literature (A) names both catalogue effects decades before our
data; our own stores (`artifacts/mc_uu_none_path_real.json`, measured: 8 of 10 real leads filed as new shapes were
these effects) show the finder rediscovering them; the simulation (`scripts/mc_uu_improvements.py`, 16 planted
worlds) shows the confirmed check removing most of the rediscovery at a small cost in novel recall. Where they
disagree is VOL: the literature for it reached only B, and the simulation showed it costing recall, so it stays off.
