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

**Four-step: step 1 of 4**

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
and is written in section 8.

## 8. Results

(Written after the gate's scored run, in a separate commit.)
