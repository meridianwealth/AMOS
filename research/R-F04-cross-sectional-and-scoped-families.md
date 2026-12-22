# F04-SHAPE-MAP-COVERAGE: three ruled effects the hunt cannot test (CL-1176, CL-1177, CL-1178)

Session A1, worktree wt-A1, 2026-12-22. Hand: F04-SHAPE-MAP-COVERAGE#5 (batch B-2026-12-21, Hussain
"okay approved"). Asks carried: **R-CL1176-1** (how a low-turnover cross-sectional effect is evidenced),
**R-CL1178-1** (a 12-1 cs_momentum convention version, and on which members), **R-CL1177-1** (whether
ISUS.LSE may be offered to `vrp_timing` alone). Each step below is its own commit (the four-step method;
`tools/ask_readiness.py` reads the order from git).


Measurement script, read only on the live tree's stores: `research/data/R-F04-cs/step1_feasibility.py`;
outputs `research/data/R-F04-cs/step1_2026-12-22.json` and `step1_2026-12-22_unbalanced.json`. It
computes NO return, Sharpe or edge figure for any candidate convention: a figure on the held-out window
before a counted trial would be an uncounted look (break-test items "reused holdout", "uncounted trials").

## 1. Step 1 — each option broken alone on our stores

### 1.1 CL-1177 (`vrp_timing`): the row's own diagnosis does not survive the store

The row says the family "has never been offered a cell" because SPUS.US, HLAL.US and ISUS.LSE are not in
the daily hunt. **Route step 5 (the store that records what happened) contradicts it.**
`data/loop_state/bg_parked.jsonl` holds 13 `vrp_timing` park rows at interval `1d`, every one
`"gap": "VARIANT_CAP"`, from 2026-10-13 to 2026-12-07, e.g. the newest:
*"58 variants spent on this instrument; MinBTL cap 24 on 1.74 holdout years"* (SPUS.US, 2026-12-07) and
*"55 variants spent on this instrument; MinBTL cap 27 on 1.85 holdout years"* (HLAL.US, 2026-12-02).
The cell IS reached at 1d and is parked before its trial; `bg_progress.jsonl` holds 0 rows because a park
writes no progress row. Session A1 recorded the same reading on 2026-11-17
(`research/R-CL512-spawn-provenance-i7.md`: *"vrp_timing's zero is the variant cap parking it before
spawn, not a convention refusal"*). By R4 clause (a) the contradiction is the finding.

Measured (step1 JSON, `vrp_budget`), trial keys by interval:

| instrument | trial keys | 1d | sub-day | latest vrp park | daily history |
|---|---|---|---|---|---|
| SPUS.US | 58 | 9 | 49 | 2026-12-07 VARIANT_CAP, cap 24 | 2019-12-18 .. 2026-12-07, 1,751 bars |
| HLAL.US | 55 | 9 | 46 | 2026-12-02 VARIANT_CAP, cap 27 | 2019-07-16 .. 2026-12-07, 1,860 bars |
| SPY.US (research proxy of SPUS) | 64 | 15 | 49 | none (not in scope) | 1993-01-29 .. 2026-12-21, 8,532 bars |
| ISUS.LSE | 0 | 0 | 0 | none (never offered) | 2008-01-22 .. 2026-12-07, 3,763 bars |

The cap's scope, "the instrument, across families and bar sizes", is RULED (CL-41 (ii), addendum 665,
as `research/R-CL1349-variant-count-at-trial.md` line 33 records). The SPUS and HLAL budgets were spent
before the family's first visit: the first `vrp_timing` park (2026-10-13) already reads 58 and 55.

Options, each broken alone:
- **O1 leave it.** The two reached instruments need cap >= 59 and >= 56; the cap rose 22 -> 24 in two
  months on SPUS, so the family stays parked for decades. Breaks: a ruled effect stays untested, and since
  CL-1345 the coverage page says so (LIVE_PARKED) rather than hiding it.
- **O2 the row's own fix, "route the three funds to the daily hunt".** Breaks on the store: SPUS and HLAL
  are already in it (13 parks at 1d). It changes nothing.
- **O3 exempt a scoped family from the cap, or count the cap per bar size.** Breaks: re-opens CL-41 (ii)
  (a settled ruling), and the counting literature (step 2) counts trials by data set, not bar size.
- **O4 widen the scope to SPY.US** (VIX is the S&P 500's own implied volatility; SPY trades via SPUS).
  Breaks: SPY.US has 64 trial keys, also over any cap its 1d holdout would give. Spent.
- **O5 offer ISUS.LSE to `vrp_timing` ALONE** (the one scoped instrument with a fresh budget, 0 keys,
  18.9 years of daily bars). Breaks found: (a) admitting ISUS.LSE to the universe generally would let the
  16 price families spend its budget exactly as they spent SPUS's; only a scope-only offer survives;
  (b) ISUS's eligibility record is CONDITIONAL and says *"Not an assertion that ISUS is cleared as a wave-1
  backtest candidate"* (`compliance/eligibility_registry.py`, `interim_isus_ibkr`), so the offer touches
  the screen's own reservation: a universe and compliance call, which the drill's step 6 parks for the
  sitting; (c) clock: ISUS closes 16:30 London, VIX at 16:15 New York, so a same-date join pairs a VIX
  close with an ISUS close 4h45m EARLIER; the rule must read the prior VIX date (series_clock's
  date-join rule).

### 1.2 CL-1176 (`low_vol_rank`): the per-instrument cell is the wrong unit, and the bucket route has a second break

Re-read on the row's own figures: JNJ 6, KO 5, PEP 7, XOM 11, PG 16 completed round trips over ~6,977 dev
bars, against a 30-trip floor (`MIN_TRADES = 30`, chosen a priori as the CLT rule of thumb).

- **O1 leave it.** 0 judged rows ever; the theme reads LIVE_PARKED since CL-1345.
- **O2 lower the floor for this family.** Breaks: re-opens an a-priori figure in a decision path (drill
  step 6, a NEW NUMBER), and the row itself rules it out. At 5 to 16 trips the per-trip mean has no CLT
  support whatever the floor says.
- **O3 the hold route (CL-74).** Breaks: `research/hold_route.py` nominates a premium the sweep FOUND as a
  buy-and-hold; low-vol membership switches (median turnover 9.1% of the quintile per monthly rebalance),
  so it is not a hold, and nothing has been found to nominate.
- **O4 the cross-sectional bucket route** (rank the PASS peers monthly by trailing volatility, hold the
  bottom quintile equal weight, judge the portfolio stream against 1/N and the singles by R-CL-28's
  simplicity gate, the route `cs_momentum` already rides; the observation is the portfolio's daily return,
  not a round trip). **Broken on our stores as the code stands:** `cs_momentum._aligned_closes` INTERSECTS
  the members' dates. On the 58 PASS peers that leaves **633 shared bars from 2024-03-27** (the youngest
  member sets the start), **6 development rebalances**; the same 58 members, sorted among those ALIVE at
  each date, give **432 monthly rebalances with >= 10 ranked peers since 1990-12-31, median 51 peers**.
  The intersection discards 98.6% of the sort's history. So O4 survives only with an unbalanced-panel sort.

### 1.3 CL-1178 (`cs_momentum`): the 12-1 version, and the bucket it would run on

- **O1 leave it** (one verdict, on a 12-bar convention its own docstring flags as near reversal).
- **O2 a 12-1 convention version on ebkt-001 as it stands.** Broken on our stores: `bucket_cut_v1.json`'s
  ebkt-001 now holds **184 members: 80 `.US`, 84 `.CC`, 18 `.FOREX`, 2 `.LSE`**. A momentum sort across
  crypto, currencies and equities ranks volatility as much as momentum (the crypto names' 12-month
  returns dwarf the rest), and Jegadeesh-Titman's effect is a cross-section of STOCKS. The intersection
  panel over the 180 cached members is **0 shared bars** (crypto's calendar and the equities' never
  intersect on enough members). The 2026-09-04 spawn ran on an 88-member freeze of an older cut.
- **O3 a 12-1 version on the bucket's equity members, sorted unbalanced.** The 12-1 formation needs 273
  bars before the first sort; unbalanced over ebkt-001 it ranks from 1991-01-21 with a median of 81 peers
  (the equity-only count is the build's to measure; the 80 `.US` members are the candidate).
- **O4 put cs families in the standing hunt (re-judged each sweep).** Breaks: re-judging a growing window
  every sweep re-reads the held-out window (reused holdout), each re-judgement is a KC4 trial, and the
  standing hunt is a ruled scope; a ONE-OFF counted spawn per convention version is the ratified shape
  (addendum 196: *"a longer formation ... as a NEW convention version with new trials, never an edit"*).

RULINGS: none yet (step 1 records breaks; the recommendation is step 3).

## 2. Step 2 — the sources, graded, quoted from full text

Three research legs (`research-leg` agents, 2026-12-22), one per row. Grades: A peer-reviewed and
replicated, B practitioner self-published (seller named), C marketing or anecdote, E worth
pre-registering. **Text route, stated:** the momentum and VRP legs read the PDFs directly. The low-vol leg
reached each PDF's full text only through a PDF-to-text reader and a summariser, so its quotes passed
through a summariser (it flagged Novy-Marx as "paraphrased in part"). They are marked **(s)** below and no
decision here rests on a single (s) figure; each is to be checked against the PDF before a ruling cites it.

### 2.1 The unit of evidence for the low-volatility effect (CL-1176)

| # | source | grade | what it measured | figure | scope |
|---|---|---|---|---|---|
| L1 | Baker, Bradley & Wurgler 2011, FAJ 67(1), https://anderson.ucla.edu/document/77984 | A | quintiles on trailing 60-month vol, rebalanced monthly, all CRSP, 1968-2008, monthly returns | lowest quintile Sharpe 0.39 (Table 1) (s) | no costs; long-only vs cap-weighted |
| L2 | Blitz & van Vliet 2007, JPM, https://repub.eur.nl/pub/10460/ERS-2007-044-F&A.pdf | B, Robeco sells low-volatility funds (peer-reviewed in JPM) | equal-weight deciles on 3-year weekly vol, monthly, ~2,000 developed stocks, 1986-2006 | lowest decile Sharpe 0.72, CAPM alpha +4.0% (Table 1) (s) | "transaction costs are ignored" (s) |
| L3 | Ang, Hodrick, Xing & Zhang 2006, JF 61(1), https://www.pbcsf.tsinghua.edu.cn/__local/5/46/C5/9F59EAAB349CC16CBB7059581A2_F019B2D0_53807.pdf | A | value-weight quintiles on 1-month idiosyncratic vol, 1963-2000 | 5-minus-1 raw -1.06%/month (p.284) (s) | idiosyncratic, very high turnover |
| L4 | Frazzini & Pedersen 2014, JFE 111(1), https://research-api.cbs.dk/ws/portalfiles/portal/60082899/lasse_heje_pedersen_et_al_betting_against_beta_publishersversion.pdf | A (AQR sells BAB-style funds) | beta-ranked long/short, rebalanced monthly, CRSP 1926-2012 | BAB Sharpe 0.78 (s) | leveraged long/short |
| L5 | Novy-Marx, "Understanding Defensive Equity" (2016 rev.), AGAINST, https://mysimon.rochester.edu/novy-marx/research/UDE.pdf | A-pending (working paper) | value-weight quintiles, monthly, 1968-2015 | ~57 of 68 bps alpha from the high-vol SHORT side (s) | bears on a long-only defensive rule |
| L6 | Novy-Marx & Velikov, "Betting Against Betting Against Beta", AGAINST, https://mysimon.rochester.edu/novy-marx/research/BABAB.pdf | A-pending | 1968-2017 | value-weighted 5-factor alpha "only 24 bps/month ... (t-statistic of 1.63)" (s) | micro-cap overweighting drives BAB |
| L7 | Lo 2002, FAJ 58(4), https://traders.studentorg.berkeley.edu/papers/The-Statistics-of-Sharpe-Ratios.pdf | A (copy read is likely unauthorised; the formula is the paper's Eq. 9) | SE of a Sharpe ratio | SE(SR) = sqrt((1 + SR^2/2)/T), T in return periods | asymptotic; sets no minimum T |
| — | Li, Sullivan & Garcia-Feijoo 2014, FAJ | abstract-only, **NOT USED** | | | |

What every A source shares (L1, L3, L4, L5): the observation is **a sorted portfolio's return per
rebalance period across a cross-section**, never one name's round trips. BBW, verbatim (s): *"the IR of a
long-only strategy in low-volatility stocks is unappealing at 0.08 to 0.17."* No source measures
single-name timing in and out of the bottom quintile; the per-instrument cell tests an object the
literature never tested.

### 2.2 Cross-sectional momentum's convention (CL-1178)

| # | source | grade | measured | figure | scope |
|---|---|---|---|---|---|
| M1 | Jegadeesh & Titman 1993, JF 48, https://www.bauer.uh.edu/rsusmel/phd/jegadeesh-titman93.pdf | A | J, K in {3,6,9,12} months, one-week skip, deciles, NYSE/AMEX 1965-1989 | 12/3 with skip: 1.49%/month, t=4.28 (Table I B); largest third 0.75%, t=3.03 (Table III) | gross; thousands of names |
| M2 | Asness, Moskowitz & Pedersen 2013, JF 68, https://w4.stern.nyu.edu/facdir/lpederse/papers/ValMomEverywhere.pdf | A (AQR sells value and momentum) | MOM2-12, top minus bottom third, value-weight, largest 90% of cap, 1972-2011 | US large 5.4%/yr, t=2.08, Sharpe 0.33 (Table I) | long-short; smallest universe ~76 names (UK) |
| M3 | Fama & French 2012, JFE 105, AGAINST for large caps, https://static1.squarespace.com/static/5e6033a4ea02d801f37e15bb/t/5f5aa60971907a7a732c83e7/1599776266330/Fama_French_size_value_momentum_JFE.pdf | A (DFA consultants) | t-11..t-1, 2x3 size sorts, 1990-2011 | North America BIG 0.44%/month, **t=1.23**; Japan t=0.25 (Table 1) | long-short, gross |
| M1' | J&T 1993 internal, AGAINST, https://www.bauer.uh.edu/rsusmel/phd/jegadeesh-titman93.pdf | A | 1927-1940 | 6/6 cumulative -40.81% by month 36 (Table VIII A); largest third 1985-89 0.35%, t=0.73 (Table VI) | |
| — | Daniel & Moskowitz 2016; Hong, Lim & Stein 2000; McLean & Pontiff 2016; Jegadeesh 1990; Lehmann 1990 | not read, **NOT USED** | | | |
| — | Sharia-screened momentum (J. Investing doi 10.3905/joi.2015.24.2.090; an Emerald chapter) | abstract-only, **NOT USED** | | | |

J&T on the skip, verbatim: *"By skipping a week, we avoid some of the bid-ask spread, price pressure, and
lagged reaction effects that underlie the evidence documented in Jegadeesh (1990) and Lehmann (1990)."*
AMP, verbatim: *"We skip the most recent month, which is standard in the momentum literature, to avoid the
1-month reversal in stock returns."* F&F, verbatim: *"average WML returns for all regions except Japan are
larger for small stocks."* J&T on the long side, verbatim: *"the abnormal performance of the zero-cost
portfolio is due to the buy side"*. **Silent, not negative:** no source read tests a 12-DAY formation, a
30-120-name cross-section, or a long-only top third against 1/N. Those are ours to measure, grade E.

### 2.3 VRP timing and how trials are counted (CL-1177)

| # | source | grade | measured | figure | scope |
|---|---|---|---|---|---|
| V1 | Bollerslev, Tauchen & Zhou 2009, RFS (CREATES RP 2008-48 draft read), https://repec.econ.au.dk/repec/creates/rp/08/rp08_48.pdf | A | monthly S&P 500 excess returns on VRP = VIX^2 minus 5-min realized variance, 1990-2007 | 3-month horizon t=2.86, adj. R^2 6.82%; 1-month t=1.76; VIX LEVEL alone t=1.41 (Tables 2, 4) | in-sample regression, no rule, no costs |
| V2 | Osterrieder, Ventosa-Santaularia & Vera-Valdes 2019, J. Fin. Econometrics 17(4), https://vbn.aau.dk/ws/files/312273869/VIX_VP_Predictability.pdf | A | daily S&P 500, 2000-2014, rolling OOS from 2009 | RMSE cut 1% to 8.5% vs historical mean, largest ~4 months (s 6.2) | one post-crisis regime; RMSE, not a rule's Sharpe |
| V3 | Cederburg, O'Doherty, Wang & Yan 2020, JFE 138, AGAINST, https://www.lehigh.edu/~xuy219/research/COWY.pdf | A | real-time volatility-managed market factor | Sharpe 0.42 vs 0.46 unmanaged (Table 5); 72 of 103 underperform | signal is realized variance, not VRP |
| T1 | Bailey, Borwein, Lopez de Prado & Zhu 2014, Notices AMS, https://carmamaths.org/jon/backtest.pdf | A (a proof; Lopez de Prado then at Guggenheim) | MinBTL | N is "the number of trials N used to identify the selected configuration" | |
| T2 | Bailey & Lopez de Prado 2014, JPM, "The Deflated Sharpe Ratio", https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf | B (practitioner journal; asset-manager author) | effective trials | "the N ... corresponds to the number of independent trials", N^ = rho^ + (1 - rho^) M | |
| — | Goyal & Welch 2008; Bekaert & Hoerova 2014; Drechsler & Yaron 2011; Harvey & Liu 2015; White 2000; Hansen 2005 | not read, **NOT USED** | | | |

BTZ, verbatim: *"The magnitude of the predictability is particularly strong at the intermediate quarterly
return horizon"*. Cederburg et al., verbatim: *"This poor out-of-sample performance ... stems primarily from
structural instability in the underlying spanning regressions."* BBLZ, verbatim (p.11): *"If the trials
performed were not independent, the number of independent trials N involved can be derived using a
dimension-reduction procedure, such as Principal Component Analysis."* Trials count by DATA SET and
selection process, not by bar size; correlated sub-day trials weigh less than full but are not free. That
supports CL-41 (ii)'s cap scope (counting all bar sizes is the conservative end) and gives no ground to
re-open it. How correlated the 49 sub-day SPUS trials are with a daily VIX rule is unsourced (grade E).

### 2.4 What the sources change against step 1

- CL-1176: confirms the per-instrument cell is not the literature's object (every A source sorts a
  cross-section and reports portfolio returns per month); confirms O2 (lower the floor) answers the wrong
  question; L5/L6 warn the long-only defensive leg is the WEAK half, so a long-only bottom-quintile sort
  against 1/N may honestly read null.
- CL-1178: 12-1 (skip one month) is the literature's form in every A source; F&F's big-stock t=1.23 and
  J&T's 1985-89 large-firm t=0.73 say a large-cap, Sharia-screened, long-only cut may honestly read null.
  The mixed-class ebkt-001 is no source's object.
- CL-1177: no ground to exempt or re-scope the cap (T1, T2); BTZ's own predictor is VIX^2 minus realized
  variance at a quarterly horizon, the VIX level alone t=1.41, so a daily VIX-level rule is the weak form.

## 3. Step 3 — the options refined, and the recommendation

**One gap under two rows (CL-1176, CL-1178), named (R3):** the estate's one route for a CROSS-SECTIONAL
effect (R-CL-28's bucket gate, ridden once by `cs_momentum`) builds its panel by INTERSECTING its members'
dates, so a bucket is held to its youngest member's history (step 1: 633 of ~9,000 bars for the 58 PASS
peers; 0 bars for today's ebkt-001), and nothing else in the hunt sorts a cross-section. In its absence a
cross-sectional effect is either forced into a per-instrument timing cell that the trade floor refuses
(low-vol), or judged once on a convention its author flagged (momentum). Every A source (L1-L4, M1-M3)
evidences these effects as a portfolio sorted over the members alive at each rebalance.

**What the mechanism does that the rows' checks do not require:** an unbalanced-panel sort (each rebalance
ranks only members with a full formation window ending at that bar, and refuses a date with fewer than
`family_scope.MIN_PEERS` = 10 ranked members, the estate's existing peer floor), one implementation for
any ranking signal (trailing return with a skip, trailing volatility), the three R-CL-28 streams on the
same alive-set, costs on weight changes as v1 charges them, and a versioned convention record so a
version is added, never edited. It serves any later cross-sectional family, not these two.

### R-CL1176-1 — RECOMMENDATION

Evidence the low-volatility effect as the literature does: **a cross-sectional bucket convention
`low_vol_bucket` v1** over the Sharia-PASS single-company peers (`family_scope.pass_equities`, the
per-instrument family's own peer set): rank by the standard deviation of the trailing 252 daily log
returns (the per-instrument family's own n = 252, q = 0.2), hold the BOTTOM quintile equal weight,
rebalance every 21 bars, judged by R-CL-28's simplicity gate against BH(B) (1/N) and S(B), on the gate's
held-out window, in ONE counted spawn with membership frozen at spawn. The 30-trip floor is untouched: it
governs timing cells; the bucket route never read it (as CL-74 gave buy-and-hold its own route). The
per-instrument `low_vol_rank` cell stays as ruled, refused, and reads LIVE_PARKED (CL-1345).
Reason: step 1 O2-O3 break, O4 survives with the unbalanced sort (432 monthly sorts, median 51 peers);
step 2 says the portfolio return per month IS the unit. Honest expectation stated now (L1's long-only IR
0.08-0.17, L5): it may read null, and a null is a verdict. Its parameters are the per-instrument family's
own (n 252, q 0.2, from CL-23's ruled convention) and v1's (21-bar rebalance): no new number.

### R-CL1178-1 — RECOMMENDATION

**`cs_momentum` v2: 12-1** (252-bar formation, skip 21 bars, top third equal weight, 21-bar rebalance,
unbalanced sort), on **ebkt-001's `.US` members only** (80 at today's cut, frozen at spawn), in ONE counted
spawn by the same gate; v1 and its record stand unedited. Reasons: M1-M3 all skip a month; the mixed-class
bucket (84 crypto, 18 FX) is no source's object and sorts volatility as much as momentum; O4 (standing hunt)
re-reads the held-out window each sweep and is refused. Honest expectation: M3 (big-stock t = 1.23) says a
large-cap long-only cut may read null. The skip 21 is "chosen a priori" from M2's "skip the most recent
month" at v1's own 21 bars per month.

### R-CL1177-1 — RECOMMENDATION (an ask; not built)

Correct CL-1177's diagnosis (the family IS reached at 1d on SPUS and HLAL and parked VARIANT_CAP, budgets
spent before its first visit), keep CL-41 (ii)'s cap scope (T1, T2), and **offer ISUS.LSE to `vrp_timing`
ALONE** (never to the price families, which would spend its budget as they spent SPUS's), with the VIX read
at the PRIOR US date. Not built provisionally: ISUS's own eligibility record reserves that it is *"Not an
assertion that ISUS is cleared as a wave-1 backtest candidate"*, which is the screen's own reservation and
a compliance-class act (drill step 6: STOP, for the sitting). Expectation (V1, V3): the VIX level is the
weak form of the predictor.

### What is built PROVISIONAL, and what waits

Built under `fold_claim --provisional` on this note: the unbalanced-panel bucket streams, the two new
convention versions as frozen records, and a spawn script per convention. **The spawns themselves are NOT
run:** a spawn spends KC4 trials and reads a held-out window once, which cannot be undone, so it is the
ruling's act. Ruled "no", the code is unused and v1 stands; ruled "yes", the spawn is one command.

Pre-adoption break-test of this recommendation (the seven items): reused holdout — one spawn per version,
held-out read once, no re-judging; hindsight labels — membership frozen at spawn by data presence, ranks
causal (formation ends at the rebalance bar, acts from the next); small N per cell — the step 4 gate
measures the gate's power at our panel sizes; uncounted trials — KC4 counts every leg, as v1's did; cost
differences — the same per-member side costs on |dw|, all three streams; a settled ruling it re-opens — none
(floor, cap and v1 untouched; v2 is the addendum 196 "new convention version"); an existing module it
duplicates — none: it extends `cs_momentum.py`, the only cross-sectional builder (inventory, step 1).

## 4. Step 4 — pre-registration (committed before any code)

**The build under test** (`adaptive_apex/research/cs_momentum.py`, added beside v1, v1's functions
byte-identical): `CONVENTIONS`, a frozen map of convention records keyed `"<family>/v<k>"`
(`cs_momentum/v2`: momentum, formation 252, skip 21, top 1/3, rebalance 21; `low_vol_bucket/v1`:
volatility, formation 252, skip 0, bottom 0.2, rebalance 21), and
`unbalanced_streams(prices, *, convention, side_cost_by_member, min_peers=MIN_PEERS)` returning the three
R-CL-28 streams on the UNION calendar, each rebalance ranking only the members with a full formation
window ending at that bar, refusing (holding the last weights) a rebalance with fewer than `min_peers`
ranked. Single version: momentum, own trailing return (same skip) > 0 (v1's clause); volatility, own
trailing-252 vol at or below the median of its own past readings (chosen a priori: the time-series
analogue of v1's own-sign clause, no new tuned number).

**The gate:** `scripts/mc_f04_cs_bucket.py`, committed ALONE after this section, never edited before the
results. Synthetic worlds only (no store is read, no trial is registered, no held-out window of ours is
touched). World: 60 members on a 9,000-bar calendar, listing bars drawn so that half list after bar
4,000 (our PASS panel's shape, step 1), returns = beta x market + idiosyncratic noise, each member's vol
drawn once.

Invariants (each must hold on fixed seeds [20261222, 20261223] AND a fresh seed):
- **I1 history kept:** the build's rebalances with >= 10 ranked members equal the gate's own independent
  count on the same world exactly; the intersection panel (v1's `_aligned_closes` on the same members)
  keeps fewer than half as many bars.
- **I2 causal:** perturbing every price after bar t leaves every weight set at a rebalance <= t unchanged.
- **I3 the planted premium is found:** with a planted premium on the bottom-vol members, the mean held-out
  M-minus-BH(B) Sharpe difference over the replications is positive, and larger than the same statistic
  on the null world (no premium).
- **I4 the null is quiet:** on the null world the Ledoit-Wolf one-sided test at alpha 0.05 rejects in no
  more than alpha + 2 binomial SE of the replications (the ruled test's own size).
- **I5 the convention is the one ruled:** the build's v2 ranking on a hand-made 3-member panel equals
  ln(P[t-21]/P[t-273]) ranking exactly.

RED plants, each on the same world through the same path: `--plant-intersect` (streams built on the
intersected panel) turns I1 RED; `--plant-lookahead` (formation ends at t+1) turns I2 RED;
`--plant-shuffle` (rank by a random draw) turns I3 RED. Power at our sizes (the "small N per cell" item)
is REPORTED, not gated: the planted-world rejection rate at 252 held-out bars.

What would change the recommendation: I3 failing on the GREEN build (the gate cannot find a planted
premium at our sizes: the spawn would be uninformative and the recommendation becomes "do not spend the
trial"); I4 failing (the test is oversized on our shape).

The sources this pre-registration stands on, by grade (the rows of section 2, re-keyed):

| grade | sources (section 2 ids) |
|---|---|
| A | L1 BBW 2011, L3 AHXZ 2006, L4 F&P 2014, L7 Lo 2002, M1 J&T 1993, M2 AMP 2013, M3 F&F 2012, V1 BTZ 2009, V2 OVV 2019, V3 COWY 2020, T1 BBLZ 2014 |
| B | L2 Blitz & van Vliet 2007 (Robeco sells low-volatility funds), T2 Bailey & Lopez de Prado 2014 (asset-manager author) |

**Simulation leg:** scripts/mc_f04_cs_bucket.py

**Agreement:** code, vault and research agree that CL-1177's family is reached and capped (the park
store, CL-41 (ii), T1/T2) and DISAGREE with the row's text, whose "never reached" reading was taken from
the progress store alone; on CL-1176 and CL-1178 the research (every A source sorts a cross-section) and
the ruled route (R-CL-28's bucket gate, addendum 196's "new convention version") agree, and the code
disagrees with both only in building its panel by intersection. Results to follow, citing this commit.

## 5. Results (against the pre-registration e43fcac4; gate 7e880f10)

Run 2026-12-22 on the working-tree build (the code under test, `cs_momentum.unbalanced_streams` and
`CONVENTIONS`, committed after these results). Records: `artifacts/mc_f04_cs_bucket/` (fixed, fresh,
three plants).

| run | verdict | I1 build = oracle (intersect bars / union bars) | I2 | I3 | I4 null reject | planted reject (power, reported) |
|---|---|---|---|---|---|---|
| fixed 20261222 | GREEN | 364 = 364 (1,042 / 8,987) | ok | ok | 0.067 | 0.067 |
| fixed 20261223 | GREEN | 337 = 337 (869 / 8,467) | ok | ok | 0.067 | 0.333 |
| fresh 20261224 | GREEN | 343 = 343 (882 / 8,891) | ok | ok | 0.100 | 0.133 |
| plant intersect | RED, I1 on both seeds | 38, 30 ranked | ok | ok | | |
| plant lookahead | RED, I2 on both seeds | ok | RED | ok | | |
| plant shuffle | RED: I3 on 20261222; on 20261223 I3 stayed ok (I2, I5 RED) | ok | RED | RED / ok | | |

Read against what was pre-registered:
- I1-I5 hold on both fixed seeds and the fresh seed. The intersected panel keeps 10-12% of the bars.
- **The shuffle plant turned I3 RED on one of two seeds**, not both: over 30 replications the planted
  world's mean Sharpe difference is noisy at 252 held-out bars. Stated, not re-run with more replications
  (that would edit the gate after its commit).
- **Power, the finding that matters for the asks:** at a 252-bar held-out window the ruled test finds a
  6%-a-year planted low-vol premium in 7% to 33% of replications. A spawn on v1's held-out length that
  reads null is WEAK evidence of absence. The held-out length (252, v1's) is carried unchanged: choosing a
  longer one is a new number in a decision path, so it is named in R-CL1176-1 and R-CL1178-1 as the one
  further choice the ruling may make, with this figure beside it. The recommendations stand (I3 held on
  the GREEN build); each ask now carries its power.

RULINGS: R-CL1176-1, R-CL1178-1, R-CL1177-1 asked (none ruled). Built provisional: the unbalanced sort and
the two convention records; the spawns wait on the rulings; R-CL1177-1 is not built.

## 6. The drill record (FIX_DRILL steps 2-15) for the provisional build

### Route
Defect claims, each with its file and quote. CL-1176: `scripts/loop_background.py` refuses the cell
"infeasible window ex ante" (the row's lines 4910-4928) for `low_vol_rank`. CL-1178:
`adaptive_apex/research/cs_momentum.py` *"the 12-BAR formation is far shorter than the literature's
12-month"*. The step that answered: **step 5, the store** (bg_parked.jsonl, bg_progress.jsonl, the
spawn record) for all three, and for CL-1177 it CONTRADICTED the row (R4 (a), section 1.1). The build's
own claim: `cs_momentum._aligned_closes` *"Intersect members on shared dates"*: answered at step 2 (its
own docstring) and measured at step 5 (section 1.2: 633 of the PASS peers' bars).

### Differential
- G1 the trade-count floor is wrong for this family (lower it): broken, section 1.2 O2; re-opens an
  a-priori number.
- G2 the hunt has no route for a cross-sectional effect except a bucket gate whose panel intersects its
  members: supported by section 1.2 O4 (633 vs 432 sorts) and 1.3 O2 (0 shared bars).
- G3 the family is unreached (CL-1177's text): contradicted by the park store.
Separating evidence: the unbalanced count against the intersection count on the same members (step 1),
and the gate's I1 (section 5).

### Gap
Missing: a cross-sectional sort over the members alive at each rebalance. Today: the bucket route
intersects dates and cannot build a panel for today's buckets (0 bars on ebkt-001), and low-vol is forced
into a per-instrument cell the floor refuses.

### Classification
No money, venue order, universe, compliance, §51/§46.3 amendment, append-only rewrite or external send.
No NEW NUMBER in a decision path: every figure is an existing ruled one (n 252, q 0.2 from CL-23's
low_vol_rank; 21-bar rebalance and top third from the 2026-09-04 ratification; MIN_PEERS from
family_scope); the 21-bar skip is chosen a priori from M2's "skip the most recent month". The decision
acts (the two spawns) are NOT taken: they wait on R-CL1176-1 and R-CL1178-1. R-CL1177-1 is
compliance-class (ISUS's own reservation) and is NOT built.

### Pre-mortem
Assume this failed in a month: (1) a spawn ran on the unbalanced sort and a member's missing bars read as
zero returns that flattered BH(B) (mitigation: membership frozen at spawn to members alive through the
held-out window, so BH legs carry no listing zeros there); (2) the held-out power (7-33%) made a null
read as a refutation (mitigation: the power is carried in each ask); (3) someone edited v1 instead of
adding a version (mitigation: the twin test pins v1's figures and its intersection refusal).

### Reconciliation
Code intersects; the vault's ruling (addendum 196) asked for a NEW convention version and the bucket
gate (R-CL-28) for cross-sectional families; the research sorts the alive cross-section. Why they
disagree: an unbuilt intent (v1 was built for one fixed, fully-listed bucket on 2026-09-04, and the
bucket cut has since grown across classes and listing dates).

### Own measurement
Measured on this tree, read only on the live stores (step1_feasibility.py, section 1): 58 PASS peers,
633 intersected bars from 2024-03-27, 432 unbalanced monthly sorts (median 51 peers); ebkt-001 184
members, 0 intersected bars.

**Simulation leg:** scripts/mc_f04_cs_bucket.py (results, section 5).

**Agreement:** the three legs agree that the per-instrument cell is not the literature's object and that
an alive-set sort is (store, sources, gate I1); they disagree on what a spawn can show: the sources
report t-statistics over hundreds of months, our gate shows 7-33% power at a 252-bar held-out window, so
a null from our spawn is weak evidence, and the asks say so.
