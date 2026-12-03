# R-CL813 — R-F57's three pre-registered experiments and the held book's ISUS series: pre-registration, then results

*Fault CL-813 (`[RESEARCH]`, K00:measured), cluster `F57-ISUS-RESEARCH-PROXY`
#2, session A6, worktree wt-A6, 2026-11-20. RESEARCH ONLY to station 3: the
cluster is ruling-held by R-F57-1 (HALT class 7, raised in ledger addendum
664, not taken; `adaptive_apex/governance/id_registry.py` at the "164" entry).
Nothing here changes a series, a score, a weight or a store any loop reads.
Read before this note: `research/R-F57-isus-research-proxy.md` (the source of
the three experiments, its line 108), whose findings are not re-derived here.*

## 1. Route (R4)

**The claim, with its file and quote.** The vault register row CL-813: *"The
held book scores ISUS on SPY.US in USD without settling whether the proxy is
faithful, and none of R-F57's three pre-registered experiments has run.
Carries register row L41 (b), (c)"*. The code it names:
`adaptive_apex/testing/t0_parity.py` `SERIES_SPEC` (`"symbol": "SPY.US"`,
`"role": "research_object"`, `"trade_route": {"symbol": "ISUS.LSE", ...}`),
and `adaptive_apex/research/held_book.py` `load_research_series`, which
replays a member on the series the declaration names.

1. **Our own cached data.** The caches the experiments need are current:
   `data/cache/ISUS_LSE_ohlcv.csv` (EODHD, adjusted, 3,054 bars 2008-01-22 to
   2026-11-19, fetched 2026-11-20), `SPY_US_daily.csv`, `SPUS_US_daily.csv`,
   `HLAL_US_daily.csv` and `GBPUSD_FOREX_daily.csv`, all written 2026-11-20.
   No NAV series for ISUS exists in the estate (`ls data/cache`, no match for
   ISDU or nav; `capability_inventory --check nav` names no ETF NAV store).
2. **Docstring.** `proxy_fidelity.py`: *"It never changes which series T1
   scores on, and no decision path reads its store: choosing the scoring
   series is ruling R-F57-1"*. Its newest row (as_of 2026-11-19) is MEASURED:
   research-object score **−0.796**, research object in GBP **−0.405**, trade
   route **−0.251**, gap −0.545, `sign_agrees: true`, 58 bar points; the live
   score is **−0.817** on 52 points, still `reproduced: false`.
3. **Provenance and its scope.** Addendum 664 raised R-F57-1 and
   pre-registered three experiments without their materiality. CL-187 and
   CL-188 were folded into L41 (addendum 672). CL-813 (F202 / CL-771) is that
   residue given a handle.
4. **Who consumes the value — a consumer the earlier note did not name.**
   `held_book.held_book_members` takes a member's WEIGHT from its published T1
   score and excludes a non-positive one. Read on the live stores 2026-11-20
   (`load_held_book`, read-only): **BH-ISUS-001 is EXCLUDED, "negative score
   is not a weight (judge.py)"**, and the book is five members (S-BG-0238,
   S-BG-0239, S-BG-7685, S-BG-11265, S-BG-14325) of 49 admitted. So R-F57-1
   decides held-book MEMBERSHIP through the score's sign, as well as the
   number T1 publishes. Today both series read negative, so membership would
   not move; at the 20-bar horizon the sign disagrees in 22% of windows (R-F57
   bootstrap), and the membership would move with it.
5. **The store.** `data/tester/proxy_fidelity.jsonl`, as in 2.
6. **Ledger.** R-F57-1 has no disposition: grep of `MILESTONE_LEDGER.md` for
   "R-F57-1" finds only the raising (664), the routing list (around 83770) and
   no ruling. The bulk ratification of self-resolved provisionals (around
   96316) does not cover it, because addendum 664 RAISED it and did not
   self-resolve it.

**Step that answered:** 4. A consumer the earlier note did not name, membership
of the held book, makes R-F57-1 bear on the held book directly. The book is
not a separate question.

## 2. Differential

* **(H1) The residue is only unrun experiments.** If so, running E1-E3 closes
  CL-813's (c), and (b) is a separate co-movement question.
* **(H2) (b) and R-F57-1 are one question, reached through two consumers.**
  The held book reads the T1 score (weight and membership) AND the series
  (co-movement and g4 tail correlation). Whichever series T1 scores on, the
  book inherits its sign. Only the co-movement input could take a different
  series.

Separating evidence: route 1 step 4 above shows the weight path. H2 holds for
the weight. For the co-movement input, E4 below measures whether the series
choice moves anything.

## 3. Gap (R3)

**Missing:** the evidence R-F57-1 was promised in addendum 664 (three
experiments), and any measurement on our stores of the held book's
co-movement under each candidate series. F47 argued the US-close proxy for g4
from a SYNTHETIC world (`scripts/mc_f47_held_book_series.py`, arm
ASYNC-MEMBER) and never measured it on the real members. **What the system
does without it:** the sitting is asked R-F57-1 on the 2026-10-09 bootstrap
alone. The held book weights and gates ISUS on a USD score that, by R-F57's
own bootstrap, disagrees in sign with the holder's return in about one window
in five.

## 4. Classification

Research and measurement only: a script under `scripts/` that reads caches
and writes one JSON under `artifacts/`, plus this note. No series, score,
weight, store or loop changes. Not money, a venue order, the universe or
compliance (ISUS's CONDITIONAL screening is untouched), not an amendment, not
an append-only rewrite, not an external send. The issuer read was a public
page fetch (sends nothing). **No new number enters a decision path.** R-F57-1
itself stays HALT class 7, Hussain's.

## 5. Pre-mortem

Assume in a month that this research misled the ruling. Possible reasons:
(i) a substitute experiment (E1', E2') was read as the pre-registered one.
Countered: each is labelled SUBSTITUTE, with what it cannot say. (ii) The
bootstrap overlapped windows and understated uncertainty. Countered: block
bootstrap, two fixed seeds and a fresh one, and the reported spread.
(iii) A weekly or monthly scorer looked better because it has fewer points,
not because it is better. Countered: E3 compares sign disagreement at MATCHED
calendar horizons, never at matched point counts. (iv) The held book's
members change, and E4's answer goes stale. Countered: E4 reports per member
with the member list and date, and the question it answers is whether the
series choice CAN move a reading by the F47 tolerance.

## 6. Step 1 — break each option on our stores: the pre-registration (committed BEFORE any code is written or run)

**Four-step: steps 1-4 committed** *(section 11 is step 4; the gate's results commit
closes it)*

This note is the four-step note for R-F57-1, refreshed. The options before
the sitting are: **(A)** keep scoring on SPY.US in USD (today); **(B)** SPY.US
converted to GBP; **(C)** the trade route, ISUS.LSE adjusted, in GBP (R-F57's
recommendation); **(D)** a US-listed Islamic proxy (SPUS or HLAL) in GBP;
**(E)** keep the series and change the scorer to weekly or monthly sampling.
For the held book there is a further fork: **(F)** the book's co-movement
input follows whatever series T1 scores on, or **(G)** stays on a US-close
series whatever T1 scores on. Each experiment below breaks one or more of
them ALONE on our stores: E1' breaks (D), E2' breaks (C), E3 breaks (E)
against (A) and (B), and E4 breaks (F) against (G). R-F57's 2,000-window
bootstrap is (A) and (B)'s break and is re-measured here, not carried over.

Common to all: the data are the caches named in route step 1, read 2026-11-20,
on the joint calendar of ISUS.LSE and SPY.US from **2016-01-01** (R-F57's
window, chosen there; 2020-01-01 where SPUS or HLAL is needed, their
inception). The account currency is GBP, converted through
`proxy_fidelity.to_account_currency` (the shipped converter). Every bootstrap
is a block bootstrap: block 10 trading days, 2,000 draws, seeds **7 and 11**
fixed, and the fresh seed is the run day as an integer (20261120). The gate
script is committed ALONE after this note, before any scored run.

**E1' — the composition attribution (SUBSTITUTE for E1, the 2020/2024
constituent check).** E1 needs constituent lists of the MSCI USA Islamic index
at its 2020 and 2024 reviews. The estate holds none
(`data_vendors/index_membership.py` reconstructs S&P 500 membership only),
and the issuer publishes current holdings only. E1 proper is **NOT RUN**.
E1' splits the weekly tracking difference of ISUS (GBP) against SPY (GBP),
2020 onward, into SPUS−SPY (an S&P Shariah screen, the effect of screening in
general) and ISUS−SPUS (MSCI's methodology against S&P's). It reports each
leg's share of the tracking variance, and the calendar-year gaps for 2020 and
2024.
*Materiality:* a US-listed Islamic proxy is a live OPTION for R-F57-1 only if
its weekly TE to the route is under **half** of SPY-in-GBP's (chosen a
priori: halving the error is the smallest gain worth a second declared object
and its upkeep). If the ISUS−SPUS leg carries more than half the variance, the
gap is the index methodology itself, and no S&P-family proxy can close it.

**E2' — the route's own noise (SUBSTITUTE for E2, the premium against
NAV×GBPUSD).** E2 needs the fund's NAV history. The issuer's legacy fund-data
download (`…/1506575576011.ajax?…dataType=fund`) returned the product page's
HTML on 2026-11-20, measured. No NAV store exists. E2 proper is **NOT RUN**.
E2' estimates the transient, mean-reverting component of ISUS.LSE's price
against SPY in GBP from the variance of the k-day tracking difference,
Var(TD_k) = a + b·k over k = 1..10. The intercept gives a transient noise sd
of sqrt(a/2) (the Roll 1984 logic: a transient error adds a fixed variance at
each end of a horizon and does not grow with it). That component holds the
premium noise and the London-New York asynchrony together, so it is an UPPER
bound on the premium. Then the score error that noise alone induces on the
route's own score is measured at 20/60/120/250 bars, by adding iid noise of
that sd to the route's prices in the bootstrap.
*Materiality:* the route's own noise is immaterial to R-F57-1 if its induced
median score error at 60 bars is under **one third** of SPY-in-GBP's median
error there (0.33 in R-F57, re-measured here). Chosen a priori: under a third,
the proxy's error dominates whatever noise the route brings.

**E3 — verdict stability at daily, weekly and monthly scoring (as
pre-registered).** In the same bootstrap, for each window, the score is a
Sharpe ratio annualised from the series' own sampling. It is computed on
daily, weekly (Friday or last joint day) and month-end samples of the same
windowed path, for each candidate (SPY USD, SPY GBP, and 2020+ SPUS GBP and
HLAL GBP) and for the route. Windows are at MATCHED calendar length: 60, 120
and 250 trading days. The report gives the sign disagreement with the route
and the median absolute error, per sampling.
*Materiality:* a coarser scorer is a live alternative to switching the series
only if, at 120 and 250 days, its SPY-GBP sign disagreement falls to **half
or less** of the daily scorer's (chosen a priori: same halving logic as E1').
Otherwise a scorer change does not stand in for the series switch.

**E4 — the held book's ISUS co-movement series (CL-813 (b), CL-187).** For
each current member m of `load_held_book` on the live stores (read-only), take
its replayed daily returns. For each candidate ISUS series s (SPY.US USD,
SPY.US GBP, ISUS.LSE GBP), take buy-and-hold daily returns. Report: daily
Pearson; lower-tail correlation through the SHIPPED
`tail_correlation.tail_correlations`; and weekly Pearson. The Epps signature
is a route whose daily correlation sits below its weekly one by more than the
proxy's does.
*Materiality:* the series choice matters for the book's co-movement input if,
for ANY member, the lower-tail correlation under the route and under the
proxy differ by more than **0.10**. That is F47's tolerance, chosen a priori
there (`scripts/mc_f47_held_book_series.py` R1 block), and carried here
unchanged.

**What would change the recommendation of R-F57.** E1' showing a US proxy
under half SPY-GBP's TE would add an option. E2' over its line would argue
against scoring on the route. E3 under its line would offer a scorer change
instead of the series switch. E4 over its line would make the held book's
co-movement series a second ruling, distinct from the score's series.

## 7. Sources, graded (read in full text for this note)

| Grade | Source | Verbatim | For us |
|---|---|---|---|
| B | iShares MSCI USA Islamic UCITS ETF factsheet, "October 2026", data as at 31-Oct-2026 (BlackRock sells the fund), fetched 2026-11-20 from the issuer's `gls-download` link, all 4 pages read with `pypdf` | *"Benchmark : MSCI US Islamic Gross Index in USD (NET)"*; *"Distribution Frequency : Semi-Annual"*; calendar year *"Share Class 8.74 13.84 -5.15 21.02 7.11 28.89 -11.66 24.94 8.88 16.36"* against *"Benchmark 8.91 13.97 -4.98 21.28 7.25 29.21 -11.67 25.04 8.99 16.51"* (2016-2025); *"Number of Holdings : 140"*; Top 10 *"MICROSOFT 16.14% ... ADVANCED MICRO DEVICES 4.93% ... Total of Portfolio 51.67%"* | The fund tracks its OWN index to within about 0.1-0.3 points a year, so ISUS's gap to SPY is the index. **AMD is 4.93% of ISUS**, and two of the five held-book members (S-BG-0238, S-BG-0239) trade AMD.US. E4 must read that overlap as a real common exposure, not as noise |

The literature that motivates E2' (Roll 1984, transient error in a price
series) and E4 (Epps 1979, asynchronous closes) is graded and quoted in
`research/R-F57-isus-research-proxy.md` (Lo & MacKinlay 1990, Petajisto 2017,
Engle & Sarkar) and in `scripts/mc_f47_held_book_series.py`. It is **NOT
USED** here to decide anything until read again in full text for this note.
The experiments are measurements on our stores (D), and their materiality
lines are a priori (E), stated above.

**Simulation leg:** scripts/mc_cl813_isus_proxy_experiments.py

**Agreement:** at pre-registration, the issuer leg (B: the fund tracks its
own index to about 0.1-0.3 points a year) and R-F57's bootstrap (D) agree
that ISUS's gap to SPY is index-level. Whether the substitute experiments and
the held-book measurement agree with them is unknown until the scored run,
and is written in section 8. *Added after the run (2026-11-20):* they AGREE
that the gap is the index (E1': the methodology leg carries 95%) and that a
US-close series is right for co-movement (E4, the F47 sim and the asynchrony
literature). They DISAGREE on the route as a SCORING series: R-F57 treated
its own price noise as truth for P&L, and E2' measures that noise at about
half of SPY-GBP's error.

## 8. Step 1 results — each option broken on the stores (the scored run)

*Run 2026-11-20 by `scripts/mc_cl813_isus_proxy_experiments.py` at blob
`7f5d3d9d` (commit 2dac6365), `--run-on 2026-11-20 --live <live root>`. Record:
`artifacts/mc_cl813_isus_proxy_experiments/run_2026-11-20.json`. Planted run
GREEN: 9 of 9 plants alarmed, 0 of 9 twins. Seeds 7, 11 and 20261120; every
figure below agrees across the three seeds within the spread shown. Joint
days: 2,343 from 2016, 1,692 from 2020. Derived from data, the caches named
in section 1.*

**E1', which breaks (D), a US-listed Islamic proxy. BROKEN: (D) is not a live
option.** Weekly, 2020 onward, 360 weeks. The MSCI-against-S&P methodology
leg (ISUS − SPUS) carries **95.4%** of the tracking variance against SPY in
GBP; the Shariah screen as such (SPUS − SPY) carries **4.6%**. Weekly TE to
the route: SPY USD **13.7%**, SPY GBP **10.0%**, SPUS GBP **10.8%**, HLAL GBP
**9.6%**. The line was under half of SPY-GBP's (5.0%); no candidate is near
it. Calendar-year GBP return, route against SPY GBP, SPUS GBP and HLAL GBP:
2020 **2.4%** against 12.7%, 19.2% and 18.8%; 2024 **11.2%** against 27.1%,
28.7% and 18.7%; 2025 8.4% against 9.3%, 11.2% and 9.9%. The gap is MSCI's
index itself. The issuer's own factsheet (section 7, B) agrees: the fund
tracks that index to within 0.1-0.3 points.

**E2', which breaks (C), the route. OVER ITS LINE: the route carries
material transient noise of its own.** Transient noise sd of ISUS.LSE against
SPY in GBP: **0.638%** a day (identical across seeds, as a deterministic
fit). That is above the estimator's measured resolution floor of about 0.3%.
Noise of that size moves the route's own score by a median of **0.70 / 0.37
/ 0.26 / 0.21** at 20 / 60 / 120 / 250 bars (seed 7; the others within
0.03). SPY GBP's median error against the route at 60 bars, re-measured, is
**0.64-0.71** (block, both periods). The line was a third of that, about
0.22. The route's noise error is **0.37, more than half**. The line is
crossed at every horizon (at 250 bars, 0.21 against 0.33).

**What this does and does not say** — it is the pre-registered line, and it
is read as written. It does NOT say SPY is closer to what the account earns:
the account earns the route's price, transient noise included, and E2'
cannot separate the premium from the London-New York clock (section 6 calls
it an upper bound). What it does say: a daily Sharpe on the route, over a
T1-length window, is roughly half noise relative to its own fair-value path.
A switch to the route alone therefore swaps one error of about 0.65 for a
smaller one of about 0.37. It does not remove the error. A refined option
must be broken in its own right (section 9).

**E3, which breaks (E), a coarser scorer standing in for the switch. BROKEN,
and structurally.** At 120 and 250 days, SPY-GBP's sign disagreement with the
route is **the same** under daily, weekly and monthly sampling (block, seed
7: 12.7% / 12.7% / 12.75% at 120 and 9.75% / 9.75% / 9.5% at 250; contiguous
calendar windows: 11.95% / 11.95% / 11.95% and 6.3% / 6.3% / 6.3%). Every
seed and both periods read the same. The reason is arithmetic, not sampling.
The sign of a Sharpe ratio is the sign of the window's mean return, which
is the window's total log return whatever the sampling. A coarser scorer
cannot change a sign verdict. It can only change the magnitude, and it makes
the magnitude WORSE: the median error at 60 days rises from 0.64 daily to
0.71 weekly and 2.0 monthly. The line was "half or less"; the measured ratio
is 1.0.

**The re-measured break of (A) and (B)**, R-F57's bootstrap repeated, not
carried. Sign disagreement with the route, daily, block, 2016 onward:
SPY USD **19-22%** at 60 days, **13-15%** at 250; SPY GBP **12-15%** at 60,
**9-10%** at 250. Contiguous calendar windows at 250 days: SPY USD 13-16%,
SPY GBP **6.3-8.2%**. From 2020, HLAL GBP is the lowest at 250 contiguous
days (4.4-5.4%), and SPY GBP reads 7.3-8.6%. R-F57's figures hold.

**E4, which breaks (F) against (G), the held book's co-movement series. OVER
ITS LINE for (F): the series choice matters, and the Epps signature is on
the real members.** Lower-tail correlation, route minus SPY USD, per member:
S-BG-0238 (AMD) **−0.327**, S-BG-0239 (AMD) −0.078, S-BG-7685 (CHFZAR) −0.062,
S-BG-11265 (CHRW) +0.064, S-BG-14325 (MCK) **−0.177**. Two members are
beyond the 0.10 line. The Epps signature: against the route, the daily
Pearson sits BELOW the weekly for four of five members (0238 0.171 / 0.221,
0239 0.239 / 0.305, 11265 0.151 / 0.267, 14325 0.130 / 0.205). Against SPY
USD the daily sits at or above the weekly for the same four (0.244 / 0.250,
0.390 / 0.359, 0.335 / 0.281, 0.288 / 0.244). AMD is 4.93% of ISUS, and
still the AMD member reads 0.096 tail correlation on the route against 0.423
on SPY: the London close hides a co-movement that is real. SPY USD against
SPY GBP stays inside 0.06 for every member, so currency is not what moves
the book's input; the clock is.
**A second effect, found and not pre-registered:** the SHIPPED reporter
(`tail_correlations`, R-CL-25) declares the pair UNMEASURED for 4 of 5
members on the route, against 3 of 5 on SPY USD. S-BG-14325's pair is
REPORTED at 0.786 on SPY USD and UNMEASURED on the route. Under (F), g4
would lose measured pairs as well as read lower ones.
So (G) holds on the real members: the book's co-movement input should stay
on a US-close series whatever T1 scores on. That is F47's synthetic finding
(ASYNC-MEMBER), now measured on the stores.

**What is left standing after step 1:** (A) is broken by R-F57 and here
(about one window in five has the wrong sign). (B) is the best of the US-close
series on sign and still disagrees with the route 6-15% of the time. (C) is
broken in part by E2', since its own daily score is about half transient
noise. (D) and (E) are broken. For the held book, (G) stands and (F) is
broken. Section 9 (step 2, research at each break) and section 10 (step 3,
the refined options and the recommendation) follow in their own commits. Any
option that step 3 adds goes back through step 1 on the stores, in its own
commit, before step 4.

## 9. Step 2 — research at each break (full text only; abstract reads NOT USED)

*2026-11-20. Two delegated research legs (`research-leg`) and one measurement
on our stores. Every source below was read in FULL TEXT in this run unless
it is marked otherwise. The abstract-depth citations in
`research/R-F57-isus-research-proxy.md` (Lo & MacKinlay 1990, Petajisto
2017) are NOT carried over, and they shape nothing here.*

### 9.1 The break of (C): is the route's transient noise the route's own?

| Grade | Source (read) | Verbatim | For us |
|---|---|---|---|
| A- | Engle & Sarkar, "Pricing Exchange Traded Funds", NYU WP S-DRP-02-11 (2002), full text (archive.nyu.edu/bitstream/2451/26827/2/S-DRP-02-11.pdf); published J. Derivatives 13(4) 2006, that text not read | *"For international ETFs ... Premiums and discounts are much larger and more persistent, frequently lasting several days."* *"the uncertainty will be part of the risk in holding the asset ... a one-time risk for each holding period much like the bid-ask spread ... For a buy-and-hold trader, these costs are probably insignificant"*. For EWA, a state-space model *"attributes much of the measured premium to errors in the NAV"* | Premium sd for international funds averages 78 bps a day, day-to-day autocorrelation about 0.30 (US-listed, foreign holdings, 1997-2002: the MIRROR of ISUS). Part of a measured premium is a STALE REFERENCE, not the price. For a buy-and-hold holder the premium is a cost borne once per holding period |
| A- | Levy & Lieberman, "Overreaction of country ETFs to US market returns", WP 31 Oct 2011, full text (efmaefm.org/0EFMSYMPOSIUM/2012/papers/021.pdf); published JBF 37(5) 2013 | *"any premiums or discounts that existed at the last trading session of the previous trading day are eliminated by a price reversal in the opposite direction"*; *"Such ETFs could be a useful vehicle ... only in the long-run."* | About 80% of the prior day's premium reverses at the next open (coefficient −0.60 to −0.90, 20 US-listed iShares country ETFs 2000-2010, intraday against iNAV). ARGUES THE OTHER WAY on one point: it treats the deviation as real overreaction, not a stale reference |
| A | Lo, "The Statistics of Sharpe Ratios", FAJ 58(4) 2002, full text | Serial correlation *"can yield Sharpe ratios that are considerably smaller (in the case of positive serial correlation) or larger (in the case of negative serial correlation)"*; *"unless there is significant serial correlation in return series Rt, the robust Sharpe ratio estimator should not be used."* (Lo was then at AlphaSimplex, which sells investment products) | A transient error in a price shows as NEGATIVE lag-1 autocorrelation in that series' own returns. Lo's procedure tests for it before correcting anything |

**The measurement Lo prescribes, on our stores (derived from data, 2,343
joint days from 2016; NOT pre-registered: run in step 2 after the step-1
results, and to be pre-registered for step 4):**

| Series | lag-1 autocorr | Ljung-Box(10) (1% critical 23.2) | Own transient sd implied (sqrt(−ac1·var)); 2-se upper |
|---|---|---|---|
| ISUS.LSE (route) | −0.017 | **10.3, not significant** | 0.14% / **0.26%** |
| SPY.US USD | −0.114 | (not run) | 0.40% / 0.47% |
| SPY.US in GBP | −0.163 | **179.4** | 0.48% / 0.54% |
| route − SPY GBP (TD) | **−0.489** | 651.8 | — |

**This contradicts E2's attribution, and under R4 clause (a) the
contradiction IS the finding.** E2' measured a transient component in the
DIFFERENCE between the route and SPY-in-GBP. Section 6 attributed it to the
route. Lo's test locates almost none of it in the route's own returns: at the
2-se upper bound the route carries 0.26%/day. The rest sits in the US-close
series converted at a GBPUSD fix (SPY GBP's own lag-1 autocorrelation is
−0.163) and in the London-New York clock. SPY USD's −0.114 also carries
ordinary market mean-reversion over 2016-2026, so this method bounds noise
from above and does not measure it exactly. E2's step-1 verdict stays as
recorded, crossed as written. It is not re-thresholded (R3: nothing about the
check changes to suit a reading). What changes is what it is evidence OF: E2'
measured the proxy-route clock mismatch, which is the asynchrony E4 also
found, not noise that the route alone carries. On the route's own bound
(0.26%/day, about 0.4 of 0.638), the induced score error at 60 bars would sit
well under the third-of-SPY-GBP line. That is an ARGUMENT, not a
measurement, and step 4 pre-registers it as one.

### 9.2 The break of (F)/(G): asynchrony and the held book's co-movement

| Grade | Source (read) | Verbatim | For us |
|---|---|---|---|
| A- | Raddant & Kenett, "Interconnectedness in the Global Financial Market", OFR WP 16-09 / arXiv 1704.01028, full text (ar5iv) | *"The correlation of daily returns will naturally under-represent the amount of comovement between the most distant countries"*; *"Significant differences ... arise when the markets are more than three time zones apart."*; *"the correction ... does not fully explain the issue"* | London-New York is five zones apart, beyond its line. Remedies: synchronous pseudo-closes, or aggregation to weekly. No tail measure; 2006-2013 daily and weekly |
| A (mechanism) | Münnix, Schäfer & Guhr, "Compensating asynchrony effects in the calculation of financial correlations", Physica A / arXiv 0910.2909, full text | *"the correlation coefficient of the synchronous part of the return time series is multiplied by the fractional overlap."* | The mechanism: measured correlation shrinks by the overlap fraction. Intraday TAQ 2007, so applying it to daily closes is ANALOGY (ours, not the paper's) |
| E | Chakrabarti & Sen, "Copula estimation for nonsynchronous financial data", arXiv 1904.10182, full text bar the last 4% | *"We demonstrate underestimation of the copula parameter"* | True ρ 0.8 estimated at 0.47 previous-tick (intraday simulation). Tail dependence under asynchrony is NOT analysed. A preprint; worth pre-registering, not deciding on |
| A- | Chicheportiche & Bouchaud, "Non-linear dependences in finance", arXiv 1309.5073, PARTIAL full text (100k of 261k characters) | *"bivariate Gaussian variables are such that τ*UU=0 for any value of ρ<1"* | A tail co-movement is not a fixed function of Pearson, so E4's Pearson gap cannot be read across to the tail measure, or the reverse. Each must be measured, as E4 did |
| B | P. Burns, R-SIG-Finance post 2008-11-15 and the Portfolio Probe blog 2011-11-21, full text (Burns sells Portfolio Probe portfolio software) | *"weekly seems to get rid of the majority of the asynchrony effect"*; *"correlations appear to be too small ... the diversification of portfolios will look too good."* | Names the consequence for a book in one line: an asynchronous member makes diversification look better than it is |

NOT USED (abstract or snippet only, PDFs unreadable this run): Epps (1979);
Burns, Engle & Mezrich (1998); Martens & Poon (2001); Longin & Solnik (2001);
Ang & Chen (2002); Forbes & Rigobon (2002); Petajisto (2017); Lo & MacKinlay
(1990); Dimson (1979); Scholes & Williams (1977). The source arguing the other
way, Boyer, Gibson & Loretan (Fed IFDP 597: conditioned correlations differ
from unconditional ones even when the truth is constant), was abstract-only
and is NOT USED. Its point, that E4's 10%-quantile co-exceedance is a
conditioned statistic, is carried as a caveat to step 4 and not as evidence.

**What step 2 settles at the break of (F)/(G):** every full-text source that
speaks to the point says daily correlation across closes five hours apart is
biased toward zero. The B source names the book-level consequence
(diversification flattered). No full-text source measures TAIL correlation
under asynchrony, so E4's tail gaps (−0.33, −0.18) are our own measurement
(D) and unconfirmed by literature (E). (G) is supported on the Pearson leg by
A- sources. Its tail leg rests on our stores alone.

**Agreement (step 2):** the three legs agree that the London close biases the
route's co-movement with US-close series toward zero: the code (E4's Epps
signature on four of five members), the literature (A- and B, full text) and
F47's synthetic gate. They DISAGREE on where E2's transient noise lives. Step
1 attributed it to the route; Lo's autocorrelation test, run on the same
stores, places at most 0.26%/day of it there and the rest in the clock and the
GBPUSD fix. This is the same asynchrony E4 measured, seen from the scoring
side.

## 10. Step 3 — refine, and the recommendation (stated BEFORE step 4's pre-registration)

**What steps 1 and 2 leave.** (A) and (B) are wrong in sign against the
held instrument in 19-22% and 12-15% of 60-day windows. That error is
structural, not sampling: a sign verdict is the sign of total return (E3), so
no scorer frequency repairs it. (D) is broken: the gap is MSCI's methodology,
95% of the variance (E1'), so no S&P-family or FTSE-family US ETF closes it.
(E) is broken by arithmetic. (C), the route, was weakened in step 1 by E2'.
Step 2 located that noise in the clock and the GBPUSD fix, not in the route
(Lo's test: the route's own transient sd is at most 0.26%/day). For the held
book's co-movement input, (G) stands and (F) is broken: the route's London
close biases its daily and tail co-movement with US-close members toward zero
(E4; A- and B full-text sources).

**The two purposes pull in OPPOSITE directions, and that is why one series
cannot serve both.** For a SCORE (what the account earned) the target is the
held instrument's own price, clock included: the clock is part of what the
holder earns. For a CO-MOVEMENT input (does this position diversify the book)
the target is synchronous co-movement, and the London close hides it. R-F57
reached the same split in its last paragraph ("per-purpose"). Steps 1 and 2
now measure both halves on our stores.

**Refined option (H), new in this step: split by purpose.**
* T1's running score for BH-ISUS-001, the strategy metrics and the T-R2 paper
  twin are scored on the TRADE ROUTE, ISUS.LSE adjusted in GBP, re-based from
  admission. Its consequences:
  * the held book's WEIGHT and MEMBERSHIP for BH-ISUS-001, which read that
    score's value and sign;
  * the published score moves, by the shadow's own row of 2026-11-19, from
    −0.817 (SPY USD, 52 points) to about −0.251 (route, 58 points). Both are
    negative, so membership does not change today.
* T0 parity keeps the RESEARCH OBJECT, SPY.US. Its question is whether the
  rule computes, asked of the object addendum 130 judged.
* The held book's CO-MOVEMENT input for BH-ISUS-001 (its replayed daily
  returns going into correlation and g4) stays on a US-CLOSE series, SPY.US.
  USD and GBP differ by less than 0.06 in E4 and USD is what runs today, so
  nothing moves there.
* `proxy_fidelity` keeps running in shadow and records the clock gap every
  cycle.

**The recommendation: (H).** The reason, from steps 1 and 2 only:
* the account earns the route, and every alternative score is wrong in sign
  against it about one window in eight to one in five, by arithmetic that no
  scorer fixes;
* the one measured argument against the route (E2') was located by Lo's test
  in the clock, not in the route;
* that same clock is why the book's co-movement must NOT move to the route
  (E4, full-text A-/B).
One series cannot be right for both purposes, and (H) gives each purpose the
series that is right for it.

**What (H) re-opens or newly reads (classification, unchanged):** a number
a decision path newly reads (T1's score, and through it the held book's
weight and membership). That is HALT class 7, R-F57-1, Hussain's. It is not a
Sharia, live-order or money row. It may therefore be eligible for a
PROVISIONAL build under ledger note 0766b79b once this note reads READY on
`tools/ask_readiness.py`, but that is the sitting's call through
amos-assistant, not this session's.

**(H) is a NEW option, so before step 4 it goes back through step 1, in its
own commit.** The break to run on the stores: a member whose WEIGHT stands on
one series (the route) and whose RETURNS in the book stand on another (SPY
USD) carries the two series' drift gap into the book's expected return. R-F57
measured that gap at −1.3%/yr (USD) to −2.2%/yr (GBP), weekly 2016-2026. Step
1b measures, on the live held book, whether the book's reading for BH-ISUS-001
moves materially between "returns on SPY USD" and "returns on the route".
This would apply in a world where its score were positive, because today the
member is excluded. Materiality is carried from E4: a 0.10 move in the
member's mean lower-tail correlation, or a sign change in its contribution.

### 10.1 Step 1b — (H) broken alone, on the code and the stores (its own commit)

**The break as written above is REFUTED by the consumer's code.** The held
book has exactly one decision consumer: `judge.g4_correlation_to_book`
(`adaptive_apex/research/judge.py:289`, called from `scripts/
loop_background.py` through `load_held_book`; `scripts/calibration_run.py`
reads it too). Its docstring: *"Mean lower-tail correlation to the held book,
running-score weighted."* The weight multiplies a per-member CORRELATION, and
a member's returns enter only through that correlation, which is centred and
quantile-based. No expected return is ever formed from weight × returns, so
the drift gap between SPY and the route (−1.3% to −2.2%/yr) has no term to
enter. Under (H), weight and returns standing on different series is
coherent by construction: the score says how much the member COUNTS, and the
US-close returns say how it CO-MOVES.

**What (H) does move, measured on the stores (E4's record, derived from
data):** nothing in the book's co-movement input, because that stays on
SPY.US. What moves is the weight. Re-based, BH-ISUS-001's score is −0.251
on the route against −0.817 published. Both are negative, so it stays
excluded. Had it been positive, its tail correlation to the five members
would have read on SPY USD (mean of the five raw tail correlations 0.433),
not on the route (0.317). That is a −0.116 gap, beyond the 0.10 line,
which is exactly what (G) avoids. **The one real break of (H) is the
sign-flip risk it inherits from (C).** At short horizons, membership follows
the route's score, which is noisy (se about 1.07 on 58 points, per the shadow
row). That is a property of scoring any held position on a short window, not
of (H), and it bears equally on (A) and (B), with their larger errors on top.

**(H) survives step 1b.**

## 11. Step 4 — the pre-registration of the simulation (committed BEFORE its gate is written)

**Gate:** `scripts/mc_cl813_split_by_purpose.py`, committed ALONE after this
section and before any scored run, with its blob pinned. **Seeds:** 7, 11 and
the run day as an integer. **Worlds:** 200 per seed and arm, 2,343 trading
days each (the stores' joint span from 2016).

**Calibrated to the stores (derived from data, sections 8 and 9):**
* A US factor f with daily sd 1.1%.
* The FUND's synchronous fair value: f plus an index-methodology difference
  with 10%/yr TE (E1': 10.0% weekly to SPY GBP).
* The ROUTE: the fund observed at the London close. A share
  λ = 0.5 of each day's US move lands the same day and the rest the next day
  (a priori: 16:30 London against a 16:00 New York close leaves about half
  of the US session after London closes). Plus transient noise of sd
  σ_r ∈ {0, 0.14%, 0.26%, 0.64%}: zero, our point estimate, the 2-se bound
  and the E2' upper case.
* The PROXY: f at the US close (SPY), in GBP through an FX fix with transient
  noise 0.3%/day (chosen a priori so SPY GBP's lag-1 autocorrelation sits
  near the stores' −0.16), plus FX vol 8%/yr.
* The holder's TRUE score in a window is the Sharpe of the fund's FAIR-VALUE
  path in GBP. This is deliberately not the route, so the route is NOT right
  by definition: it is scored against a truth it has to earn.
* Members: four US-close strategies, each loading 0.3-0.6 on f plus
  idiosyncratic noise. Their true co-movement with the fund is computed on
  the synchronous fair value.

**Arms, each with its pre-registered line (all a priori, carried from
sections 6 and 10):**
* **S1, scoring (H against B and A).** Median |score − true score| and sign
  disagreement at 60 and 250 bars, block-bootstrap-free: contiguous windows
  inside each world. (H) holds if, at σ_r ≤ 0.26%, the route's median error
  is BELOW SPY GBP's at both horizons. At σ_r = 0.64% the outcome is
  reported, whichever way it goes.
* **S2, attribution (is step 2's Lo test valid?).** In each world, the
  route's own lag-1 autocorrelation is tested at |ac1| > 2/sqrt(n). The
  method is valid if it flags at least 90% of worlds at σ_r = 0.64% and at
  most 10% at σ_r = 0, while the TRACKING DIFFERENCE's ac1 is strongly
  negative in both (the clock alone).
* **S3, co-movement (G against F).** Mean over members of
  |tail_corr(series, member) − tail_corr(fair value, member)|, through the
  SHIPPED `tail_correlation.tail_correlations`, for the route and for the
  proxy. (G) holds if the proxy's mean error is below the route's by at least
  0.05. **This arm can go against (G)**: the proxy is a different index, so
  its co-movement is not the fund's either. If the route's error is smaller,
  or the two sit within 0.05, (G) is NOT supported, and the held-book half of
  the recommendation is withdrawn and reported.

**What would change the recommendation:** S1 failing at σ_r ≤ 0.26% withdraws
the scoring half of (H). S2 failing makes step 2's attribution unsafe, and
step 1's E2' reading then stands against the route. S3 failing withdraws the
co-movement half.

**Caveat carried from step 2:** the tail statistic is conditioned (Boyer,
Gibson & Loretan, NOT USED, abstract only). S3 measures it against a known
synchronous truth, which is the remedy available to a simulation and not to
the stores.

### 11.1 Step 4 results, as run — and a defect in the WORLD, named

*`scripts/mc_cl813_split_by_purpose.py` blob `673f88a5` (commit f5a24271),
`--run-on 2026-11-20`. Record: `artifacts/mc_cl813_split_by_purpose/
run_2026-11-20.json`. Instruments GREEN on all three seeds. The NOISY-OWN
twin read 0.10, 0.00 and 0.075, inside its line.*

| Arm | Pre-registered line | Result (three seeds) | Verdict as written |
|---|---|---|---|
| S1 scoring | route error below SPY GBP's at 60 and 250 bars for σ_r ≤ 0.26% | at 60 bars: route 0.46-0.61 against SPY GBP 0.64-0.68 against SPY USD 0.86-0.91. At 250: 0.23-0.30 against 0.30-0.33 against 0.42-0.45. Sign disagreement: route 1-4%, SPY GBP 14-16%, SPY USD 18-22% | MET |
| S2 attribution | flag at least 90% at σ_r 0.64%, at most 10% at 0 | flagged **100%** at 0, 0.14% and 0.26%, and **30-35%** at 0.64% | **FAILED** |
| S3 co-movement | proxy error at least 0.05 below the route's | proxy 0.112-0.114 against route 0.162-0.166. The margin is 0.053, **0.049** and 0.051; proxy better in 71-75% of worlds | MET on two seeds, missed by 0.001 on seed 11: **NOT MET as a whole** |

**The defect (R4 clause (a): the world contradicts the stores).** The clock
was modelled as `route_t = 0.5·fvG_t + 0.5·fvG_{t−1}`. Two adjacent route
returns then share half of one day's move, so the route's lag-1
autocorrelation is about **+0.5** and its variance about half the fair
value's. On the stores the route's own lag-1 autocorrelation is **−0.017**
(section 9.1), and its daily sd (1.08%) is no lower than SPY's. The real
mechanism splits each US day into the part before the London close and the
part after: `route_t = m_t + p_{t−1}`, two INDEPENDENT pieces. That carries
no autocorrelation and no variance loss. This one modelling error explains
all three anomalies:
* S2 flags every noise-free world, because the +0.5 is the smoothing, not
  noise.
* S1's route error FALLS as noise rises. Added noise restores the variance
  the smoothing removed, which no real mechanism would do.
* S3's route error carries the smoothing as well as the asynchrony.

So S2's failure is the WORLD's, not Lo's method's, and it is shown by the
stores rather than argued. Still, as pre-registered the result is: S2
FAILED, S3 NOT MET, S1 met in a world known to be wrong. **None of the three
is evidence for or against (H).** Under R3 nothing about a check changes to
suit a reading, and this is not that: the LINES stay exactly as written. The
WORLD is amended, in section 11.2, by its own pre-registration, gate commit
and run. Nothing here is re-thresholded.

### 11.2 Step 4 amendment 1 — the world's clock, pre-registered before the gate changes

**The ONE change: the clock.** Each day's US factor f, index difference and
GBPUSD move are drawn as two independent pieces: before the London close
(share φ of the variance and drift) and after it (share 1 − φ). Then:
* `route_t = before_t + after_{t−1} + e_t − e_{t−1}`, in GBP;
* the fund's synchronous fair value is `before_t + after_t`;
* the members, both proxies and every line stay as in section 11.
**φ = 0.5**, chosen a priori as before: at 16:30 London, New York is at
11:30, two hours into a 6.5-hour session. The overnight gap and the opening
hour carry a large share of daily variance, so "about half" is the a-priori
reading; this is NOT measured. A **sensitivity run at φ = 0.3** is reported
beside it. It decides nothing alone.

**A new instrument, WORLD-MATCHES-STORES (added because 11.1's defect
passed every instrument):**
* plant: the 11.1 clock must read a mean route lag-1 autocorrelation above
  +0.3;
* twin: the amended clock at σ_r = 0 must read within ±0.05 of 0 (the
  stores read −0.017);
* a world that fails the twin prints no arm results.

**Unchanged:** the seeds (7, 11, the run day); 200 worlds of 2,343 days; S1,
S2 and S3 and every line in section 11; and the rule that S3 can go against
(G), with what is withdrawn if it does.

### 11.3 Step 4 results on the amended world — the evidence for (H)

*Gate blob `ded17b17` (commit ffaa491e), `--run-on 2026-11-20`. Record:
`artifacts/mc_cl813_split_by_purpose/run_2026-11-20_amendment1.json`.
Instruments GREEN on all three seeds, 5 of 5 plants and 0 of 5 twins each.
WORLD-MATCHES-STORES: the amended clock reads route lag-1 autocorrelation
−0.008, +0.001 and −0.001 (stores −0.017); the old clock reads +0.50.*

| Arm | Line (section 11, unchanged) | φ = 0.5 (three seeds) | φ = 0.3 (sensitivity) | Verdict |
|---|---|---|---|---|
| S1 scoring | route error below SPY GBP's at 60 and 250 bars for σ_r ≤ 0.26% | at 60 bars: route **0.21-0.22** against SPY GBP 0.64-0.67 against SPY USD 0.85-0.89. At 250: **0.05-0.06** against 0.30-0.34 against 0.41-0.45. Sign disagreement: route **2-5%**, SPY GBP 13-17%, SPY USD 18-22%. At σ_r 0.64% the route still leads (0.30-0.31 against 0.66-0.67) | 60 bars: 0.24 against 0.65; 250: 0.06 against 0.31-0.34 | **MET** |
| S2 attribution | flags at least 90% at 0.64%, at most 10% at 0 | **100%** at 0.64%; **2.5-6%** at 0. The tracking difference reads ac1 **−0.40 to −0.43** in every world, the clock alone (stores −0.49) | 100% / 1.5-5.5% | **MET** |
| S3 co-movement | proxy error at least 0.05 below the route's | proxy **0.108-0.109** against route **0.174-0.182**; margin **0.065-0.074**; proxy better in 78-83% of worlds | margin 0.077-0.087 | **MET** |

**What this establishes, and its limits.**
* **S2 validates step 2's attribution.** On a world matched to the stores,
  the clock alone drives the tracking difference's autocorrelation to about
  −0.4, while the route's OWN returns stay near zero. That is the stores'
  pattern (−0.49 and −0.017). E2's 0.64%/day was therefore the clock, as
  step 2 said.
* **S2's power at the 0.26% bound is about 30-40%** (it flags 29-42% of
  worlds there). So "the stores do not flag" is consistent with the route's
  own noise anywhere up to about 0.26%, and does not show it is near zero.
  S1 holds across that whole range.
* **S1 measures (H)'s scoring half against the fund's synchronous fair
  value, NOT against the route itself.** Even by that stricter yardstick the
  route's score errs about a third as much as SPY GBP's at 60 bars and a
  sixth as much at 250, and has the wrong sign about a quarter as often.
* **S3 supports (G).** For co-movement, the US-close proxy is nearer the
  synchronous truth than the London-close route, even though it is a
  different index.
* **Limits.** φ is a priori, not measured; the 0.3 sensitivity changes no
  verdict. FX enters as iid noise, and members as linear factor loadings. The
  tail statistic is conditioned (caveat, section 11). None of these is
  measured on the stores beyond the calibration instrument.

**Steps 1-4 are complete for R-F57-1, and the recommendation stands: (H).**

**Simulation leg (step 4):** scripts/mc_cl813_split_by_purpose.py

**Agreement (step 4, final):** all three legs agree on (H). The code and the
stores (E1'-E4, the Lo test) and the simulation on a stores-matched world
(S1-S3) agree that the account's score belongs on the route and the book's
co-movement on a US-close series. The full-text literature (A- and B: Engle
& Sarkar, Levy & Lieberman, Lo, Raddant & Kenett, Burns) agrees on the
co-movement half, and has the premium a buy-and-hold holder bears once per
holding period. They still DISAGREE on one point: no full-text source
measures TAIL correlation under asynchrony, so S3 and E4 carry that leg alone
(D and E), together with the conditioned-statistic caveat. The step-4 world
was itself wrong once (11.1) and was caught by the stores, not by its own
instruments. That is why it now carries WORLD-MATCHES-STORES.

## 12. Step 3 restated — the recommendation after step 1b (its own commit)

*Why this section exists. `tools/ask_readiness.py`, run on 425a17b3, read the
note NOT READY: step 1b (a1ea31d9, section 10.1) landed after step 3
(cef5de65), so the recommendation predates a break; the amendment's
pre-registration named no gate; and the results cited none. This section
restates the recommendation after every break. Section 13 pre-registers a
CONFIRMATORY replication on fresh seeds. The amendment-1 results (11.3) have
been SEEN, so re-running them under a new pre-registration would prove
nothing, and fresh seeds are the honest cure.*

**The recommendation, restated after step 1b: (H), split by purpose.**
* BH-ISUS-001's T1 running score, its strategy metrics and its T-R2 paper twin
  are scored on the trade route, ISUS.LSE adjusted in GBP, re-based from
  admission. That moves the held book's WEIGHT and MEMBERSHIP for
  BH-ISUS-001, which read the score.
* T0 parity keeps the research object, SPY.US.
* The held book's CO-MOVEMENT input for BH-ISUS-001 stays on SPY.US, a
  US-close series.

**The reason, from steps 1, 1b and 2:**
* Every non-route score has the wrong sign against the held instrument in
  about one window in eight to one in five. That is arithmetic no scorer
  fixes (E3).
* The only measured argument against the route (E2') was located by Lo's
  test in the London-New York clock, not in the route (9.1).
* The same clock biases the route's co-movement with US-close members toward
  zero (E4; A- and B full text), so co-movement must not move.
* Step 1b refuted the feared incoherence of a weight and returns on two
  series: g4 never forms weight × return (`judge.py:289`).

Unchanged since step 3: R-F57-1 is HALT class 7, Hussain's.

## 13. Step 4 pre-registration — a confirmatory replication on fresh seeds (committed BEFORE its gate)

**Gate:** `scripts/mc_cl813_split_by_purpose_replication.py`, committed ALONE
after this section and before its run. It is a thin wrapper: it imports the
amendment-1 world, instruments and arms from
`scripts/mc_cl813_split_by_purpose.py` at blob `ded17b17` (commit ffaa491e,
unchanged since) and changes ONE thing, the seeds.

**Seeds: 13, 17 and 19**, chosen a priori as three seeds this note has
never run. There is no run-day seed: the run day 20261120 was used in 11.1
and 11.3. Everything else is as in sections 11 and 11.2: 200 worlds of
2,343 days; φ 0.5 with a 0.3 sensitivity run; the five instruments, including
WORLD-MATCHES-STORES; and the arms S1, S2 and S3 with their lines unchanged.

**What counts:** (H) is confirmed if S1, S2 and S3 are each MET on all three
fresh seeds at φ = 0.5. Any arm not met on any fresh seed is reported as a
FAILED REPLICATION of that arm, and the half of (H) it bears on is withdrawn
in the ask:
* S1 bears on the scoring half;
* S3 bears on the co-movement half;
* S2 bears on step 2's attribution, and through it on E2's reading.

## 14. Step 4 results — the confirmatory replication, against the pre-registration at aba6c48f

*Gate `scripts/mc_cl813_split_by_purpose_replication.py`, blob `8c8f5ade`
(commit 7d2c50d2, alone, after the pre-registration aba6c48f), over
`scripts/mc_cl813_split_by_purpose.py` blob `ded17b17`. Record:
`artifacts/mc_cl813_split_by_purpose/replication_seeds_13_17_19.json`.
Instruments GREEN: 12 of 12 plants alarmed, 0 of 12 twins. Fresh seeds 13,
17 and 19.*

| Arm (line unchanged) | φ = 0.5, seeds 13 / 17 / 19 | φ = 0.3 | Verdict |
|---|---|---|---|
| S1: route error below SPY GBP's at 60 and 250 bars for σ_r ≤ 0.26% | at σ_r 0.26%: 60 bars route **0.21-0.22** against SPY GBP 0.64-0.67; 250 bars **0.055-0.056** against 0.30-0.31. Sign disagreement at 60: route **3.8-4.7%** against 15.4-16.1%. Met at every σ_r up to 0.26%, on every seed | 60: 0.24-0.25 against 0.64-0.66; 250: 0.060-0.061 against 0.30-0.31 | **CONFIRMED** |
| S2: flags at least 90% at 0.64%, at most 10% at 0 | **100%** / **4.5-5.5%**; tracking-difference ac1 −0.40 | 100% / 4.5-6.0% | **CONFIRMED** |
| S3: proxy tail error at least 0.05 below the route's | route 0.174-0.179 against proxy 0.109-0.116; margin **0.058 / 0.069 / 0.071** | margin 0.083-0.088 | **CONFIRMED** |

**(H) is confirmed on fresh seeds, at both φ.** No arm failed, so no half of
(H) is withdrawn. The limits stated in 11.3 carry over unchanged: φ is a
priori; FX is iid; members are linear; the tail statistic is conditioned; and
S2's power at the 0.26% bound is low.

**Agreement (final, after the replication):** code and stores (E1'-E4 and
the Lo test), the stores-matched simulation (11.3 and its replication here)
and the full-text literature agree on (H). The scoring half (the route) and
the co-movement half (a US-close series) each have the support of all
three legs, except where the literature is silent. No full-text source
measures tail correlation under asynchrony, so that leg rests on our
measurement and the simulation alone. Where the legs DISAGREED, on E2's
attribution, the disagreement was traced to the London-New York clock and
confirmed by S2 on two independent seed sets.

## 15. Step 4 pre-registration, fresh — a self-contained gate (committed ALONE, before its gate exists)

*Why (2026-11-20). `tools/ask_readiness.py` read 89e2c7ce NOT READY on G1:
the replication imports `scripts/mc_cl813_split_by_purpose.py`, committed
(ffaa491e) BEFORE its pre-registration (aba6c48f). amos-assistant declined
to present a NOT READY note and named the honest cure, the one F243 and
R-CL741-1 used: a fresh step 4 whose gate defines its world in its own file.
Sections 11-14 and both self-corrections stay on record as they are.*

**What I had already SEEN when writing this, declared:**
* the amendment-1 world's code (ffaa491e);
* its results (11.3), all three arms MET on seeds 7, 11 and 20261120;
* its replication (14), all three MET on seeds 13, 17 and 19.
This pre-registration therefore cannot be blind to the world. What it can
be blind to is the SEEDS, and it is: no run uses them before this commit
lands.

**Gate:** `scripts/mc_cl813_split_by_purpose_fresh.py`, a NEW file committed
ALONE after this section. It defines its world, instruments and arms IN ITS
OWN FILE: a copy of the amendment-1 code (section 11.2's clock, PHI 0.5,
PHI_SENS 0.3, the five instruments including WORLD-MATCHES-STORES, the arms
S1, S2 and S3). It imports nothing from any `scripts/mc_*` file.

**Seeds:** fixed **23 and 29**, never run before. The fresh seed is
`int(<this commit's sha>[:8], 16)`, which cannot be known until this
section is committed. The gate takes it as `--prereg-sha` and the results
cite it.

**Unchanged:** 200 worlds of 2,343 days; φ 0.5 with a 0.3 sensitivity run;
S1, S2 and S3 with every line in section 11; and what is withdrawn if an arm
fails (section 13).

## 16. Step 4 results — fresh, against the pre-registration at f7bea4e7

*Gate `scripts/mc_cl813_split_by_purpose_fresh.py`, blob `d93c36c8`, commit
b1052700 (alone, after the pre-registration f7bea4e7, not edited since).
Run with `--prereg-sha f7bea4e7c3c2…`. Record:
`artifacts/mc_cl813_split_by_purpose/fresh_f7bea4e7.json`. Instruments
GREEN: 12 of 12 plants alarmed, 0 of 12 twins. Seeds 23, 29 and
int(f7bea4e7, 16) = **4156466407**. **Correction:** the gate commit's message
(b1052700) printed the fresh seed as 4156482791, an arithmetic slip in the
MESSAGE only. The gate computes the seed from the sha, and the record
carries 4156466407.*

| Arm (line unchanged) | φ = 0.5, seeds 23 / 29 / 4156466407 | φ = 0.3 | Verdict |
|---|---|---|---|
| S1: route error below SPY GBP's at 60 and 250 bars for σ_r ≤ 0.26% | at σ_r 0.26%: 60 bars route **0.22-0.23** against SPY GBP 0.64-0.67; 250 bars **0.056-0.057** against 0.32-0.33. Sign disagreement at 60: route **3.7-4.2%** against 14.7-15.6%. Met at every σ_r up to 0.26% on every seed | 60: 0.24-0.25 against 0.65-0.68; 250: 0.062-0.063 against 0.31-0.33 | **MET** |
| S2: flags at least 90% at 0.64%, at most 10% at 0 | **100%** / **2.5-5.5%** | 100% / 3-6% | **MET** |
| S3: proxy tail error at least 0.05 below the route's | route 0.173-0.183 against proxy 0.109-0.115; margin **0.071 / 0.063 / 0.068** | margin 0.082-0.088 | **MET** |

**Step 4 is MET on a self-contained gate and seeds never run before.** The
recommendation, (H), stands as restated in section 12. Declared again: the
world was SEEN before this pre-registration (section 15); the seeds were not.

**Agreement (step 4, fresh):** the three legs agree on (H). Code and stores
(E1'-E4, the Lo test), this simulation (and its two earlier runs, sections
11.3 and 14) and the full-text literature all agree, except on tail
correlation under asynchrony, where the literature is silent and our
measurement and simulation stand alone.

## 17. BUILT PROVISIONAL — option (H), with its break-test (session A1, worktree wt-A1, 2026-12-03)

*Handed from batch B-2026-12-03 (Hussain, "approving the batch") by
amos-assistant: "BUILD the recommendation PROVISIONAL with its break-test".
The claim is `--provisional` on this note (READY on `tools/ask_readiness.py`,
ledger 0766b79b). R-F57-1 is NOT ruled: this is built for his confirm or
overturn, and an overturn is one key removed (below).*

**What was built (the gap: T1 had no way to score one leg on another series
than the one T0 and the held book read, and no seam for a leg whose series
changes).**
* `t0_parity.SERIES_SPEC["ISUS"]["score_on"] = "trade_route"` and one reader,
  `t0_parity.scoring_spec(inst) -> (spec, tag)`. `research_symbol` and
  `series_spec` are unchanged, so T0 and the held book's co-movement stay on
  SPY.US (the other half of (H)).
* `scripts/t1_paper_run.py` loads each daily leg from `scoring_spec` and hands
  the engine its tag.
* `adaptive_apex/testing/series_seam.py` (new): a stepped row carries
  `scored_series` when it stands on a declared scoring series; `on_current`
  keeps, per leg, only the rows on the series of its newest seam-bearing row.
* `t1_paper`: a prior snapshot on another series is not the leg's prior. The
  leg replays from ADMISSION on the new series (the "re-base from admission"
  of addendum 664's ask) and one `series_rebase` marker goes to telemetry.
  Snapshots and T1 trades carry the tag (`telemetry_store.write_trade`
  `scored_series`). No row is rewritten or deleted.
* Readers on the money and score paths call `on_current`: `forward_exposure.
  leg_bar_points` (so the running score, the forward judge, T2's sizer and
  the proxy-fidelity reader), `paper_rate.restated_bar_path`, `t2_live_run`
  `_paper_fills_bps`, `_paper_fill_qtys` and the fixed-fee fills, and
  `forward_intake.derive_intake_rows`.

**What the mechanism does that the plants do not require (R3).** It re-bases
ANY leg whose declared scoring series changes, in either direction: an
overturn (deleting the `score_on` key) re-bases BH-ISUS-001 back onto SPY.US
from admission by the same rule, with no code change.

**Plants** (`tests/test_cl813_scoring_series.py`): 6 RED on HEAD 010d9311,
3 twins GREEN on HEAD; 9 of 9 GREEN built. One fixture was corrected before
the first green run: the BH-Z case had placed an untagged trade AFTER the
marker, an order the engine cannot write (after a re-base every trade is
tagged).

**Measured on copies of the live stores (derived from data, 2026-12-03,
`data/tester/t1_state.jsonl` and the BH-ISUS-001 telemetry rows copied to the
scratchpad, cache `ISUS_LSE` via `adjusted_source.resolve`, ADJUSTED_NEWEST,
newest bar 2026-12-02):** the published score moves from **-0.236 (SPY.US
USD, 60 points)** to **-0.052 (route, 67 points)** at a flat 25 bps a side
(the runner charges the registry rate per fill, so its figure will differ by
the cost; the shadow's route figure on 2026-12-02 is -0.037). Both negative:
BH-ISUS-001 stays EXCLUDED from the held book, so membership moves nothing
today. **0 of the other 48 strategies' bar paths move** (`on_current` is the
identity on an untagged store). One marker; the one current trade is on
ISUS.LSE.

**Break-test, the seven items.**
* *Reused holdout.* The forward window's scores were SEEN (the shadow,
  sections 1 and 8) before (H) was chosen. (H) does not rest on them: it rests
  on E3's arithmetic (a sign verdict is the sign of total return) and on the
  stores-matched simulation, MET on seeds never run before (section 16).
* *Hindsight labels.* None: no label is fitted; the series choice is by the
  instrument held.
* *Small N per cell.* 67 points, IID se about 1.0 (the shadow row): the score
  is noise at this length whichever series it stands on. (H) does not make it
  less noisy; it makes it noisy about the right thing. Membership flips on
  sign; today both signs agree.
* *Uncounted trials.* Five series options (A)-(E), two co-movement options
  (F), (G), and (H): eight, all in sections 6-10, none dropped.
* *Cost differences.* The route is charged under the SAME registry key
  (ISUS/ibkr, GBP) as before; only the price series changes. Cost is not what
  separates the options.
* *A settled ruling it re-opens.* Addendum 130 (BH-ISUS-001 judged on SPY.US):
  NOT re-opened, T0 keeps SPY.US. Addendum 717 ruling 3 (windows restart only
  on a replay that changes decisions): not used; a series seam is not a
  release restart, and `window_restart` is untouched. R-CL984-1 (past rows
  never rewritten): kept.
* *An existing module it duplicates.* `window_restart` cuts by DATE and cannot
  express "these rows are on another series" (the old and new rows share
  dates); `proxy_fidelity.shadow_score` replays the route into SCRATCH and is
  read by no decision path. Neither is duplicated; the shadow keeps running
  and now measures the published score against the research object instead.

**Pre-mortem of the build (assume it failed in a month).** (i) The route's
cache goes stale: the runner's `consumable` holds back unfinished bars, and
the shadow's `STALE_AFTER_DAYS` names a stale route, but T1 has no staleness
rule of its own for a route; named, not built. (ii) A reader not wired here
mixes the two series: named below. (iii) The overturn path: one key removed,
re-base back by the same rule, covered by the plant's symmetric case.

**Not wired, named (each reads T1 rows or a declared series and is not on the
score or money path):** `pending_carry` (the decision-bar carry shadow),
`health/monitors.py` T1 counts, `scripts/measure_strategy_metrics.py` (its
docstring binds it to the held book's one-series-per-instrument rule, which
(H) keeps on SPY.US: provisional, part of the ask), `testing/bar_refresh.py`
(refreshes `series_spec` symbols; the route is kept current by the shadow's
fetch today), `holder_restatement`, `health/forward_lane.py`,
`health/watcher.py`.

**Agreement (the build):** code (the seam, plants 9/9), stores (the score
moves -0.236 to -0.052, 0 other paths move) and the research (sections
10-16) agree on (H). They disagree on nothing measured; the one open leg is
the literature's silence on tail correlation under asynchrony (section 16),
which the build does not touch because co-movement stays on SPY.US.

RULINGS: R-F57-1 BUILT PROVISIONAL as option (H), for Hussain's confirm or
overturn through amos-assistant. Overturn = delete `score_on` from
`SERIES_SPEC["ISUS"]`; the next T1 cycle re-bases back.

**Focused set (tools/suite_time.py focused --run, 2026-12-03).** First run:
1107 collected, 1104 passed, 3 failed, 2 errors. Two causes, both in the
runner wiring, both fixed in CODE, no test edited: (1) the runner called
`scoring_spec` for every daily leg, bypassing its own `series_spec` name,
which `tests/test_cl984_c1_adjusted_default.py` patches; with the patch
bypassed the leg read the real cache and the suite guard refused a live
write (`LiveStoreWrite`). Now an undeclared leg reads `series_spec` exactly
as before and only a declared route takes `scoring_spec`'s spec. (2) the
added keyword split the call text `tests/test_cl523_cl525_twin_delay.py`
pins; the keyword now sits before it. Second run: **focused 1107 collected,
1107 passed; live lane 8 collected, 8 passed.**

### Break test F57-ISUS-RESEARCH-PROXY#1
*(#1 and #2 were prescribed by one claim, the command run twice by mistake on 2026-12-03; both carry the same artefacts.)*
- attack the check's own claim :: `tests/test_cl813_scoring_series.py` test_twin_bar_path_untagged_unchanged, plus the live-copy census in section 17 (0 of 48 other strategies' bar paths move; `on_current` is the identity on an untagged store)
- include files I did not write :: `tests/test_cl984_c1_adjusted_default.py` and `tests/test_cl523_cl525_twin_delay.py` caught two wiring defects in the first focused run (section 17)
- vary the world size :: the full live `data/tester/t1_state.jsonl` copy, 49 strategies (evidence@88ef054f3e6d), against the 2-row plants
- try the obvious fix and show it is wrong :: `adaptive_apex/testing/window_restart.py` apply cuts by date; old and re-based rows share dates, so a date cut cannot separate the series (section 17, duplicates)
- run it where I did not write the tests :: `tools/suite_time.py focused --run`, 1107 collected, 1107 passed; live lane 8 of 8
- reproduce on the unchanged code first :: 010d9311, the plants 6 RED, the twins 3 GREEN
- walk it on the AST, not on a string :: NOT PERFORMED
### Break test F57-ISUS-RESEARCH-PROXY#2
- attack the check's own claim :: `tests/test_cl813_scoring_series.py` test_twin_bar_path_untagged_unchanged, plus the live-copy census in section 17 (0 of 48 other strategies' bar paths move; `on_current` is the identity on an untagged store)
- include files I did not write :: `tests/test_cl984_c1_adjusted_default.py` and `tests/test_cl523_cl525_twin_delay.py` caught two wiring defects in the first focused run (section 17)
- vary the world size :: the full live `data/tester/t1_state.jsonl` copy, 49 strategies (evidence@88ef054f3e6d), against the 2-row plants
- try the obvious fix and show it is wrong :: `adaptive_apex/testing/window_restart.py` apply cuts by date; old and re-based rows share dates, so a date cut cannot separate the series (section 17, duplicates)
- run it where I did not write the tests :: `tools/suite_time.py focused --run`, 1107 collected, 1107 passed; live lane 8 of 8
- reproduce on the unchanged code first :: 010d9311, the plants 6 RED, the twins 3 GREEN
- walk it on the AST, not on a string :: NOT PERFORMED
