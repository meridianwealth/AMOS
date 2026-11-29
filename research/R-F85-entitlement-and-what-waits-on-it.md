# R-F85 — what waits on the US realtime entitlement, and what does not (CL-286, CL-741, CL-797)

Session A9, worktree wt-A9, 2026-11-20, HEAD 6fc61980. **Research only, stations 1 to 3** (the hand:
batch B-7, Hussain 2026-11-19 "yes", held by the build order). No build, no claim, no registered figure
moves. The earlier note of this cluster is `research/R-F85-drift-statistic.md` (A7, CL-711); it is read
and not redone.

**Four-step: step 4 of 4**

(The line above is for CL-741, whose ask Hussain sent back to the four-step method; section 7 is its step 1, section 11 its step 2, sections 12 and 13 its step 3, and sections 14 and 15 its step 4. Section 16 is the ask. Section 17 says why the ask-readiness check cannot read these headings.)

## 1. Station 1 — each row re-verified on HEAD

### CL-286 — the account returns no US realtime quote

**The claim, with its file and quote.** `scripts/ibkr_quote_spread.py`: *"IBKR field 6509, market-data
availability. The FIRST character is the grade: R realtime · D delayed"*. The live record
`data/health/ibkr_quote_spreads.jsonl` (read only, 21 rows, file last written 2026-10-20) holds 11 US
rows, every one `realtime 0`, grades `delayed` or `not reported`.

**Still true, and three things the row does not say:**

- **The ruling is given; the act is not on the record.** Ledger addendum 1045 (2026-11-03): CL-286
  RULED, option (a), *"the estate does nothing until the account reports the entitlement"*. Enabling
  the feed is Hussain's own act in the account's market-data settings. Measured on this tree
  2026-11-20: no row of the quote ledger is newer than 2026-10-20, so **no sample has been taken since
  the ruling** and the record cannot say whether the feed is enabled.
- **Nothing can read it today.** `data/forward/ibkr_session.jsonl` (read only, 25 rows from
  2026-11-19T09:59Z to 2026-11-20T10:02Z): every row `GATEWAY_DOWN`, `ConnectionError`. The sampler
  refuses an unauthenticated session by its own docstring.
- **Nothing in the estate would notice the entitlement arriving.** Addendum 1045 clause (i) waits on
  *"the account reports the entitlement"*, and `tools/capability_inventory.py --check entitlement`
  names two modules, neither of which reads field 6509 for this purpose
  (`prospecting/availability_verdict.py`, a data-vendor plan refusal; `runtime/broker_bars.py`, bars).
  The only reader of the grade is the sampler, run by hand. So the ruled trigger has no detector: the
  day the feed goes live is known only if a person runs the sampler on a US name during the session.

### CL-741 — the undeclared schedule keeps the median read

**The claim, with its file and quote.** `adaptive_apex/execution/venue_fee_measure.py`
`drift_vs_registry`: *"stat = declared or "median""*, and the verdict text *"quote-sampled median
spread (the schedule's statistic is UNDECLARED, read as the median)"*.

**Still true on HEAD. Measured on this tree 2026-11-20** (`build_default_registry()` and the live
`data/health` store, read only; the script is the scratch `m741.py`, its figures reproduced by the two
calls named here):

- **61 schedules. 2 declare `p90`** (AMD.US and CHRW.US v2). **56 are UNDECLARED with a spread above
  zero; 3 are UNDECLARED at zero** (Kraken).
- **None of the 56 says in its own fields that its spread is a sample median.** A crude word count over
  each schedule's own text (not a classifier, and REG-35e refuted keyword gates here, so this is a
  shape and not a gate): 48 mention Roll, 15 a tick, 5 "a priori", 3 nothing but "unmeasured"; the
  words "median" and "p90" appear in none. A7's station-4 correction already found the same by
  reading: one constant on record names a sample statistic, and it is the p90.
- **`latest_measurements` gives 20 rows; 4 carry a measured spread.** Under the shipped one-day age
  gate (`MEASUREMENT_MAX_AGE_DAYS = 1`) 18 of the 20 are SKIPPED and **one spread verdict is live
  tonight: Kraken BTC-USD**, registered 0.0, EQUAL through the reader's zero branch. The other three
  (CHFZAR.FOREX 2026-09-30, CHFZAR 2026-10-01, EURUSD.FOREX 2026-10-20) are stale because the IBKR
  sampler has not run since 2026-10-20.
- The row's own measurement, *"(b) would turn 4 spread verdicts into NOT_COMPARABLE"*, is therefore
  true of the four measured rows with the age gate off and **true of one verdict on a normal night**.

### CL-797 — E2-3 cannot score

**The claim, with its file and quote.** `adaptive_apex/scenarios/apex_harness.py` `e2_3`,
`why_it_fails`: *"the registry has no intraday dimension, so both hours resolve the same 80bp
schedule; Kraken's spread_cost component is 0.0 at both, so the cost path does not read the quote at
all. Open item #57 — what remains is matched-venue observations, not a ruling"*.

**Still true on HEAD, and the stated absence it stands on has moved.** The ruling (ledger, dated note
of 2026-10-09 under addendum 665): *"It stays OPEN on a STATED ABSENCE: no matched-venue intraday
equity quote exists, by his ruling not to buy IBKR equity market data (X23, addendum 562; the equity
half of Y02 was measured impossible in addendum 573 §5)"*. Two later records bear on that sentence:

- **Addendum 1045 (2026-11-03) rules a free US realtime equity feed onto the same account.** X23 was
  a ruling not to BUY; 1045 enables a feed that costs nothing. They do not contradict, but the
  absence the Y03 ruling states (*"no matched-venue intraday equity quote exists"*) ends the day that
  feed reads live. The Y03 row and CL-797 cite 562 and 573 and not 1045.
- **Addendum 573 §5 measured ISUS (LSE): bid and ask null.** The same account, 2026-09-30, returned
  two-sided DELAYED quotes for AMD.US at three regular-hours windows (10:26, 11:06, 11:14 ET;
  3.65 to 9.61 bps, `R-F81` §8). So "no equity quote by any route" (573's consequence) was true of the
  LSE instrument it measured and is not true of US names, delayed.

## 2. Route (R4), per row

| Row | Step that answered | What it answered |
|---|---|---|
| CL-286 | 6, the ledger | The defect claim stands and is already ruled (1045). What is open is an act, not a question |
| CL-741 | 3, the provenance and its scope | No undeclared schedule's provenance says "median". Clause (c): UNDECLARED states the absence of a declaration and bounds nothing about what the figure is |
| CL-797 | 6, the ledger, then 5, the store | The absence is ruled; the store shows US delayed two-sided quotes exist, and 1045 changes the realtime half. Clause (a): two records disagree on whether an equity quote can exist, and that is the finding |

## 3. Differential — at least two candidate gaps per row

**CL-286.**
1. *The account lacks the entitlement* (the row's reading). Evidence for: 11 of 11 US rows graded
   delayed while CHFZAR read realtime in the same session.
2. *The feed is enabled but does not reach the API* (the entitlement is a display entitlement). The
   record cannot separate 1 from 2: both read `D` at the snapshot endpoint. **What separates them is
   IBKR's own word on which subscriptions feed the API, and one sampler run after the act** (section 6).
3. *No detector*: the ruled trigger depends on a hand-run sampler with a logged-in gateway. True
   whichever of 1 and 2 holds.

**CL-741.**
1. *The reader's fallback is the gap* (the row's reading): an undeclared point is read as a median.
2. *The registry's missing declarations are the gap*: 56 points whose statistic is none of the two the
   reader knows (a Roll estimate, a tick, a mean of window means, an a priori figure). No reader
   fallback can be right for a point that is not a sample quantile at all.
   **What separates them:** under 1 a better fallback fixes it; under 2 the comparison is between
   unlike things for every undeclared row and the honest outputs are "not comparable" or a comparison
   whose verdict names both sides for what they are. The count above (0 of 56 a declared median)
   favours 2.

**CL-797.**
1. *No observations* (the ruled reading): a matched-venue equity quote by session phase does not exist.
2. *No mechanism*: the registry has no intraday dimension, so E2-3 fails with any quantity of
   observations. `e2_3`'s own docstring says so (*"Apex resolves the same registered schedule at both
   hours because the registry has no intraday dimension"*), and addendum 491 point 3 says wiring an
   observed spread into a resolved cost is a governance act.
   **What separates them:** observations alone leave `cost_resolved_bps` equal across buckets and the
   oracle still fails. Both gaps are real and they are in series: observations first (they decide
   whether an intraday dimension is material for a US name at IBKR), mechanism second, and the second
   is a new number in a decision path.

## 4. Gap (R3), named per row

- **CL-286.** Missing: (i) the entitlement, Hussain's act, ruled; (ii) a record that says whether a US
  quote came back realtime, taken without a person remembering to look. In its absence the US spread
  points stand on one day of delayed quotes (n = 17 and n = 5), and the F131 US intraday leg, the
  drift watcher for US names and E2-3 all wait on a state nothing reads.
- **CL-741.** Missing: for 56 schedules, any statement of what kind of figure the spread is. In its
  absence the drift reader compares a sample median with it and, on DRIFT, prescribes *"a new dated
  version with the measured median spread"*, that is, it names the statistic to register for a point
  that never declared one.
- **CL-797.** Missing: session-phase quote observations at the venue the account trades US equities
  on, and after them a ruled way for the cost path to read time of day. In its absence E2-3 fails at
  rate 0.0 for a reason its record states.

## 5. Classification (drill step 6)

| Row | Class | Why |
|---|---|---|
| CL-286 | **Hussain's act, already ruled** | An account setting; a session cannot take it. The detector in section 4 (ii) is engineering and moves no figure |
| CL-741 | **Hussain's, by his own word** | He sent R-CL711-1 back to the four-step method (2026-11-16). One ask back, after the four steps. Step 1 is section 7 here |
| CL-797 | **Stays OPEN, ruled; the re-read is his** | Observations are engineering once a feed exists. An intraday dimension in the registry is a NEW NUMBER in a decision path and parks for the sitting. Whether 1045 changes Y03's stated absence is a reading of his ruling, not mine |

## 6. External research — does the free feed reach the API? (CL-286, differential 2)

Research leg run 2026-11-20. **The limit first:** every IBKR docs, FAQ and knowledge-base page answered
HTTP 403 to a fetch, so IBKR's own wording on the central question was seen as SEARCH SNIPPETS ONLY and
is not confirmed against the page. Under the four-step rule a snippet is not a full-text read; nothing
below is decided on, and no A-grade source exists for any part of this question.

| Grade | Source, depth | Finding, in its words | Scope |
|---|---|---|---|
| B | IBKR, which sells data subscriptions: IBKR docs, "TWS data vs API data"; SNIPPET ONLY | *"IBKR allows for free on-platform data; however, data on the API is considered off-platform."* and of a free bundle, *"it does not provide data via API or 3rd Party platform."* | Does not name Cboe One, IEX or the IBKR-PRO non-consolidated subscription; which API is not stated |
| B | IBKR: IBKR pricing page; SNIPPET ONLY | *"IBKR clients receive free real-time streaming market data on all US-listed stocks and ETFs from Cboe One and IEX. (Non-consolidated)"*; *"does not show the NBBO."* | Display or API not stated |
| B | IBKR: IBKR docs, market-data API acknowledgement and requirements; SNIPPET ONLY | *"The Market Data API Acknowledgement is required for all users who intend to request market data through any API platform."*; *"Subscribe to the market data through the Client Portal Market Data Subscriptions Page before requesting market data through the API."* | Whether the free subscription is on by default: not found |
| B | IBKR: Web API docs, market-data availability; SNIPPET ONLY | 6509: *"R = RealTime, D = Delayed, Z = Frozen, Y = Frozen Delayed, N = Not Subscribed"*, and a code O for an incomplete API acknowledgement | Client Portal Web API v1 |
| B | IBKR: Legacy TWS API docs, market data type; FULL TEXT (fetched, quotes extracted by a small model) | *"If live data is available a request for delayed data would be ignored by TWS."* | TWS API only; no Web API statement found either way |
| B | Cboe, which sells the feed: Cboe One product page; FULL TEXT, footnote dated 2026-11-18 | *"Cboe One Feed Quotes are within 1% away from the National Best Bid and Offer (NBBO) 97.56% of the time, on average."* | One day, internal, method unpublished; "within 1%" is a 100 bps band; four Cboe venues, not IEX |
| C | Argues the other way, carries IBKR referral links: dev.to post, March 2026; FULL TEXT | *"Without a paid subscription, the API receives the free non-consolidated US equity data (Cboe One + IEX)"* | Asserted, no log; the author's stated use is forex |
| E | our own account | Whether the free feed turns a US 6509 from D to R at `/iserver/marketdata/snapshot` | One sampler run after the act decides it |

**What this does to the differential.** Reading 2 (the feed is a display entitlement and does not reach
the API) is LIVE and unresolved: IBKR's own snippets lean that way, one C source says the opposite,
and no source names this feed and this endpoint together. Four consequences, none decided here:

- **The act has two or three parts, not one.** By IBKR's snippets: the subscription active on the
  username the gateway logs in with, AND the Market Data API Acknowledgement signed, both in Client
  Portal > Settings > Market Data Subscriptions. Addendum 1045 names only the feed.
- **Option (a) may not be able to close CL-286.** If reading 2 holds, a US quote stays `D` at the API
  after the free feed is enabled, and what closes the row is a paid API-entitled subscription, which
  1045 clause (iv) makes its own question for Hussain.
- **Experiment 2 of R-F81 §14 may be unmeasurable as written.** *"Delayed against realtime on the same
  instants"* needs both grades at once; IBKR's TWS page says a delayed request is ignored when live
  data is available, and no Web API switch was found. On one username the comparison would have to be
  realtime now against realtime fifteen minutes earlier, which tests the reader's time shift and not
  the delayed feed. That is a change to a pre-registered experiment and is raised, not made.
- **Cboe's 97.56% places no bound at our scale.** The registered US points are 9 to 16 bps; a 100 bps
  band says nothing about them. 1045 clause (ii) already publishes the figure as non-consolidated.

**Still unverified:** the full text of IBKR's "TWS data vs API data" page; whether the free
subscription is on by default; whether this account's API acknowledgement is signed; what 6509's
second character reads for a non-consolidated quote.

## 7. CL-741, step 1 of the four steps — each option broken ALONE on our stores

The options as they stand before any refinement. Every break is measured on the registry on HEAD and
the live `data/health` store of 2026-11-20, read only.

**(a) UNDECLARED keeps the median read, labelled** (as built, in force).

- *Break a1, the comparison is unlike on every row it touches.* 0 of 56 undeclared points declares a
  median. On the four measured rows: Kraken's registered 0.0 folds the spread into the taker fee;
  CHFZAR's 1.309 is a mean of three window means; EURUSD's 1.40 is a Roll estimate.
- *Break a2, the prescribed act.* EURUSD.FOREX reads DRIFT (median 0.089 against 1.40) and the detail
  prescribes a new version *"with the measured median spread"*. The same sample's p90 is 0.178, twice
  the median. The reader chooses the statistic of a future registration, which is a ruling (R-F12-1..3
  went to Hussain on exactly this figure).
- *Break a3, unbounded for a future p90 point.* The gate's own plant: wrong 0.502 to 0.508 of the time
  at n >= 17 (`R-F85-drift-statistic.md`, Simulation). Not re-measured here; cited by section.
- *What did NOT break:* on every measured row in the store the verdict is the same under the median
  and the p90 (Kraken EQUAL/EQUAL, CHFZAR.FOREX 1.383/1.500 EQUAL/EQUAL, CHFZAR 1.226/1.425
  EQUAL/EQUAL, EURUSD 0.089/0.178 DRIFT/DRIFT against a 25% tolerance). **The store holds no row where
  the choice of statistic flips a verdict.** n = 4 rows; that is small and says so.

**(b) UNDECLARED is refused as NOT_COMPARABLE.**

- *Break b1, it silences the one live spread verdict.* Tonight that is Kraken BTC-USD, whose zero
  branch (*"registered == 0 and measured <= 1.0"*) is not a statistic comparison at all: it checks the
  touch stays under 1 bp while the fee carries the spread. Refusing it loses a real check.
- *Break b2, it silences a true finding.* EURUSD's DRIFT is real under either statistic (15.7x and
  7.9x). Under (b) it reads NOT_COMPARABLE and nothing prescribes anything.
- *Break b3, it changes behaviour two test files pin* (`test_venue_fee_measure`,
  `test_venue_fee_drift_join`); R3 forbids that in the same act as a build. A reason about sequencing,
  not about which option is right (the row's own point).
- *What did NOT break:* it can never prescribe registering the wrong statistic.

**Options the breaks suggest, to be broken alone in step 3's own commit if they are carried** (named
here so they are not introduced after the simulation): (c) an undeclared row is read under BOTH
statistics the row carries, the verdict is given only where both agree and is NOT_COMPARABLE where
they differ, and the prescribed act names no statistic; (d) the zero-spread schedules get their own
declared kind (the touch bound) so Kraken's check is not a casualty of (b). On the store today (c)
would give the same four verdicts as (a) and prescribe nothing about the statistic; that is one
measurement at n = 4, not a result.

**Not done here, by the hand's scope:** step 2 (full-text sources at each break), step 3 (refine and
recommend), step 4 (pre-register, then simulate). Each is its own commit.

## 8. CL-797 — what the entitlement changes, and what it does not

- **It changes the observations.** The sampler already stamps each sample with its venue's session
  state at the quote's own time (CL-287, addendum 1192). A US name sampled at the open, mid-session
  and the close on the free feed is the "matched-venue observation" open item #57 names. It would be
  non-consolidated top of book, published as such (1045 clause ii), never the NBBO.
- **Delayed quotes could give a first reading today, with a login and no entitlement.** The record
  already has AMD.US at 10:26, 11:06 and 11:14 ET. Three mid-morning windows on one day say nothing
  about open against close. That is an experiment (E), not evidence.
- **It does not change the verdict.** E2-3's oracle compares `cost_resolved_bps` across buckets; with
  no intraday dimension in the registry it fails at any number of observations. The mechanism is a
  new number in a decision path and is not built or proposed here.
- **E2-3's scenario is driven on Kraken** (`E2_3_BUCKETS`, UTC hours), and addendum 491 records that a
  continuous venue has no session. Re-driving it on a US equity is a change to the scenario, which is
  §46.3's route and never taken in the same act as a build (R3).

## 9. Pre-mortem — assume the cluster is still open in a month: why?

- The feed was enabled and nobody ran the sampler in US hours with the gateway up, so nothing knew.
- The feed was enabled, the sampler ran, and the grade still read `D` because the free feed is a
  display entitlement; the cluster then waits on option (b), a paid subscription, which 1045 clause
  (iv) makes its own question.
- CL-741's ask went back a second time because an option first appeared after the simulation.
- CL-797 was read as closed by the entitlement, when the mechanism half is untouched.

## 10. What waits on what

| Item | Waits on | Whose |
|---|---|---|
| The pre-registered delayed-against-realtime comparison (R-F81 §14, experiment 2) | the feed live AND a gateway login in US hours | Hussain's two acts, then the F85 hand |
| US spread points re-measured (R-F81 §14, experiment 1) | the same, over several days | the F85 hand |
| A record of the grade a US quote came back at, without a hand run | nothing but a gateway login | engineering, held at station 3 by the build order |
| CL-741's ask | steps 2 to 4 of the four-step method | the F85 hand, then Hussain |
| E2-3 observations | the feed, or a login for a delayed first reading | the F85 hand |
| E2-3's mechanism and any re-read of Y03's stated absence | a ruling | Hussain |

**Agreement:** code, ledger and store agree that no US realtime quote has ever been counted on this
account and that the ruling to enable one is given. They **disagree** in two places. The Y03 ruling
says no matched-venue equity quote exists while the store holds delayed US quotes and addendum 1045
rules a realtime feed: an unbuilt intent meeting a ruling dated before the feed was chosen. And the
drift reader's label says "read as the median" for points the registry's own text says are Roll
estimates, ticks and means: an assumption the registry's own provenance overturns.

## 11. CL-741, step 2 of the four steps — research at each break (2026-11-20, session A9)

Two research legs, run 2026-11-20. **How every quote reached this note:** through a fetch tool whose
own model returns quotes in fragments of about 125 characters, and PDFs through a text proxy. No quote
was checked by eye against its page; table figures are as that chain transcribed them. A source read
only as an abstract, or not obtained, is listed NOT USED and nothing rests on it. **Hyndman & Fan (1996),
graded A in `R-F85-drift-statistic.md`, could NOT be read in full text in this run and is NOT USED
here**; nothing in this section rests on it.

| Grade | Source, depth | Finding, in its words | Scope: what it does not cover |
|---|---|---|---|
| A | Roll (1984), *J. Finance* 39(4); FULL TEXT (OCR of a scan) | p. 1129: *"First, note that s is not necessarily the quoted spread."* p. 1134: *"This is an estimate of the average effective spread and should be smaller than the quoted spread"*. p. 1133: weekly estimates *"are about six times as large on average as those derived from daily data"* | US daily and weekly returns, 1963 to 1982. No intraday bars, no FX |
| A | Corwin & Schultz, 2009 NBER draft of the *J. Finance* 2012 paper; FULL TEXT of the draft | Table 1 Panel B, 911,719 stock-months: quoted spread median 0.0178, p90 0.0760; Roll median 0.0127 with negative estimates set to zero, 0.0275 with them dropped. *"positive monthly serial correlation estimates occur for 37.6% of the stock months"*. Table 3: Roll mean error +0.0006, mean absolute error 0.0174 | US stocks 1993 to 2005, monthly from daily data. Percentiles are ACROSS stock-months, not inside one sample. Draft, not the published tables |
| A | Hasbrouck (2009), *J. Finance* 64(3); FULL TEXT | *"The moment estimate is feasible, however, only if the first-order sample autocovariance is negative."* On a large active issue: *"No approach using daily trade data is likely to achieve a precise estimate of such a magnitude."* | About 300 US firms a year, annual estimates from daily closes |
| A | Abdi & Ranaldo, April 2017 working paper of the *RFS* 2017 paper; FULL TEXT of the working paper | Table III: effective spread mean 0.82%, Roll mean 1.50%, correlation 0.454 | US stocks 2003 to 2015, monthly. Working-paper version |
| A | Goyenko, Holden & Trzcinka (2009), *JFE* 92(2); FULL TEXT of the body. **Argues the other way** | *"We can safely assert that the literature has generally not been mistaken in the assumption that liquidity proxies measure liquidity."* And its own limit: *"Roll and Gibbs do well in many cases, but they are not consistent: they have periods of much lower correlation (1997–2000) and subsamples that are much lower (large cap stocks and low effective spread stocks)"* | Pooled research use, monthly and annual. Tests no per-instrument tolerance |
| A | Mancini, Ranaldo & Wrampelmeyer, August 2009 draft of the *J. Finance* 2013 paper; FULL TEXT of the draft | Table 2: quoted spread, bps, mean and median across 488 days: EUR/USD 1.09 and 0.96, USD/CHF 2.60 and 2.21, GBP/USD 4.38 and 2.82 | EBS interdealer, 2007 to 2008. Across days, not inside a sample. Draft |
| A | JCGM 200:2012 (the VIM), entries 2.46 and 2.41; FULL TEXT. A standard, not an empirical finding | 2.46: *"comparability of measurement results, for quantities of a given kind,"* ... *"that are metrologically traceable to the same reference"*. 2.41: the chain is *"documented"* | Defines a term. Says nothing of what a monitor should do when the kind is unrecorded; mapping "median, p90, model estimate" onto "kind" is our analogy |
| A | Saltzer & Schroeder (1975), *Proc. IEEE* 63(9), fail-safe defaults; FULL TEXT | A mistake in a permission-based mechanism *"tends to fail by refusing permission"*, *"a safe situation, since it will be quickly detected."* The opposite *"may go unnoticed in normal use."* | Access control. Its reason refusal is safe is that it is NOTICED |
| A | Molinari (2020), "Microeconometrics with Partial Identification", arXiv 2004.11751; FULL TEXT of sections 1.1 to 2.3 | *"the objective is to make transparent the relative role played by the data and the assumptions in shaping the inference that one draws"*. And the limit: *"the data alone are silent on the sign of the ATE"* | Econometric identification, not monitoring |
| A | Geifman & El-Yaniv (2017), "Selective Classification for Deep Neural Networks", arXiv 1705.08500; FULL TEXT. **Argues the other way** | *"Clearly, the risk of a selective classifier can be traded-off for coverage."* | Classifiers. Abstaining has a cost in coverage; it is never free |
| A | Michels et al. (2025), "Alarm fatigue in healthcare: a scoping review", *BMC Nursing* 24:664; FULL TEXT (first 100,000 of 115,084 characters) | *"A high frequency of false alarms creates distrust in the alarm system"* ... *"eventually leading to disregard of the alarm"* | Bedside alarms with human responders; qualitative |
| B | Beyer et al., *Site Reliability Engineering* (2016), ch. 6 and ch. 10; FULL TEXT. Google sells cloud services | *"Every page should be actionable."* And: *"Borgmon allows engineers to write smarter alerting rules by using the collection failure itself as a signal."* | One vendor's practice, no measurement |

NOT USED (abstract only, unreadable or not obtained): Hyndman & Fan (1996); Harris (1990); McInish &
Wood (1992); Chordia, Roll & Subrahmanyam (2001); Leamer (1983); Manski (any primary); Parasuraman &
Riley (1997); Chow (1970); El-Yaniv & Wiener (2010). Fong, Holden & Trzcinka (2017) was read in full
but one of its transcribed figures needs a spot-check, and nothing here rests on it.

**What the sources say at each break, and where they stop.**

- **Break a1 (unlike things compared).** 48 of the 56 undeclared points mention a Roll estimate. Roll's
  own text says the figure is not the quoted spread and should sit below it, and it moves about
  sixfold with the sampling interval. Corwin & Schultz's table puts the Roll median at 0.71 or 1.54 of
  the quoted median depending only on how undefined estimates are handled (derived from data: Table 1
  Panel B, 0.0127/0.0178 and 0.0275/0.0178). Either ratio is outside the reader's 25% tolerance. So
  for a Roll point a DRIFT verdict can be true of nothing but the estimator. **Limit:** every Roll
  validation read uses daily closes of US stocks; ours are Roll on intraday bars, and no source covers
  that. The VIM's definition agrees by analogy only.
- **Break a2 (the act names a statistic).** Nothing in the literature read speaks to it. It is a
  finding about our reader's own text, and R-COST-CORRECTIONS already governs how a point is restated.
- **Break a3 (a future undeclared p90).** No source gives a p90/median ratio INSIDE one instrument's
  quote sample. Corwin & Schultz's 4.27 is across stock-months and is not that number. **Measured on
  our store instead** (`data/health/ibkr_quote_spreads.jsonl` and the F81 fixture, read only): the
  sample p90 over the sample median is 1.08, 1.12, 1.13, 1.16 (CHFZAR, n = 33, 59, 60, 12), 2.00
  (EURUSD.FOREX, n = 29), 1.25 (AMD.US delayed, n = 17), and 1.00 twice (n = 3 and n = 5). Two of
  eight are at or beyond the 25% tolerance. Eight samples; that is small and says so.
- **Breaks b1 and b2 (refusing silences).** Saltzer & Schroeder's case for a refusing default rests on
  the refusal being noticed. Measured on this tree: the two consumers act on DRIFT and ABSENT only
  (`alerts/rules.py:536`, *"if status in ("DRIFT", "ABSENT")"*; `health/full_assurance.py:773`), so a
  NOT_COMPARABLE is on the nightly line and raises nothing. As the reader stands, a refusal here is
  the unnoticed kind. The selective-classification sources say the same from the other side: an
  abstention is paid for in coverage. Google's text (B) treats an inability to evaluate as a signal
  to raise.
- **Both ways at once.** The bounds literature supports giving the verdict that holds under every
  admissible assumption and reporting the rest as assumption-dependent, and records that such a rule
  can end up saying nothing at all (Molinari). The alarm literature says a verdict that is often
  wrong gets ignored. Neither literature covers a reference whose kind is unrecorded; **that case is
  E, ours to measure**, and step 4 is where.

**Not decided here.** Step 3 states the recommendation.

## 12. CL-741, step 3, first part — the options refining adds, each broken ALONE on our stores (2026-11-20)

Section 7 named two options the breaks suggest. Before either is carried they are broken here, in
their own commit, on the stores. **Measured on this tree 2026-11-20**, read only: every HISTORICAL
measured spread row in the live `data/health/venue_fee_measurements.jsonl` (Kraken public Ticker) and
`data/health/ibkr_quote_spreads.jsonl`, 160 rows, each put through the shipped `drift_vs_registry` twice
with the age gate off, once as written and once with its own p90 in the median's place. All 160 carry a
p90. One (an early CHFZAR row) resolves no schedule for its day and reads ABSENT; 159 remain.

| Venue, instrument | Rows | Registered | Under the median | Under the p90 |
|---|---|---|---|---|
| kraken BTC-USD | 149 | 0.0 | EQUAL | EQUAL |
| kraken BTC-USD | 3 | 0.0 | EQUAL | DRIFT |
| kraken BTC-USD | 2 | 0.0 | DRIFT | DRIFT |
| ibkr CHFZAR.FOREX and CHFZAR | 4 | 1.309 | EQUAL | EQUAL |
| ibkr EURUSD.FOREX | 1 | 1.40 | DRIFT | DRIFT |

**A correction to section 7 first.** It said *"The store holds no row where the choice of statistic
flips a verdict"*. That was true of the four LATEST rows it read and is not true of the history: **3 of
159 rows flip** (1.9%), all Kraken BTC-USD, ten samples each, where the median stayed under the reader's
1 bp touch bound and the p90 did not (for example 2026-10-30: median 0.013, p90 1.877). Section 7's
sentence stands corrected by this paragraph; the step it skipped was reading the store's history and
not only `latest_measurements`.

**(c) Read an undeclared point under BOTH statistics; give a verdict only where they agree, otherwise
say the verdict depends on the statistic; the prescribed act names no statistic.**

- *Break c1, it abstains exactly where a tail moved.* The 3 flipping rows are nights when Kraken's
  touch spiked in the tail of ten samples. (a) called them EQUAL; (c) would call them
  statistic-dependent; neither says DRIFT. Whether a tail spike past the bound is a finding depends
  on what the 1 bp bound is a bound ON, and that is undeclared too.
- *Break c2, an abstention nothing raises.* The consumers act on DRIFT and ABSENT only (section 11).
  As the consumers stand, (c)'s third state is as quiet as (b)'s refusal, on 1.9% of stored rows
  where (b) is quiet on all of them.
- *Break c3, it does not cure break a1.* A Roll point is compared with two quote statistics in place
  of one. Agreement between two unlike comparisons is still an unlike comparison. What it does
  give is a verdict that no choice between the two sample statistics could overturn: EURUSD's
  DRIFT holds under both.
- *Break c4, it could say nothing at all on a wide sample.* If a sample's p90 sits more than 25% above
  its median, a point registered AT the median reads EQUAL under one and DRIFT under the other every
  healthy night. On the store 8 of 160 rows (5%) have a p90 more than 1.25 times the median; the
  other 152 do not. Whether that rate holds for instruments not yet sampled is not measurable here,
  and is a world step 4 must carry.
- *What did NOT break:* it needs nothing a row lacks (0 of 160 rows lack a p90); it leaves 155 of 159
  stored verdicts as they are; it never prescribes a statistic.

**(d) Each schedule declares the KIND of its spread** (a sample quantile, a touch bound for the
zero-spread schedules, a model estimate), and the reader compares only like kinds.

- *Break d1, 56 declarations are claims nobody can ground.* Section 1 measured it: none of the 56
  undeclared points with a spread says what statistic it is, their texts mention Roll, ticks and
  a priori figures in overlapping ways, and A7's station 4 already refused to declare from prose
  (a keyword gate over basis text was refuted here, REG-35e). Declaring is 56 dated acts on the cost
  registry, each a claim about a past session's method.
- *Break d2, for a model estimate there is no like kind to compare with.* The samplers write quote
  statistics; none writes a Roll estimate. A declared "model estimate" would be NOT_COMPARABLE every
  night, which is option (b) for 48 points with more ceremony.
- *What did NOT break:* the three zero-spread schedules are identifiable from the schedule itself
  (`spread_bps == 0`, the spread folded into the taker figure), with no prose read. That one piece is
  structural and survives.

**Carried to the refinement:** (c), with c2 and c4 as the things it must answer; and from (d) only
the structural piece. (d) as a whole is dropped: it cannot be made honest without 56 claims.

## 13. CL-741, step 3, second part — the refined set and the recommendation (2026-11-20)

Stated before any pre-registration and before any simulation code exists, from sections 7, 11 and 12
only.

**The refined set of three.**

- **(a) as built.** An undeclared point is read against the sample median, labelled UNDECLARED; a
  DRIFT prescribes a new version *"with the measured median spread"*.
- **(b) refuse.** An undeclared point is NOT_COMPARABLE.
- **(c′) both statistics, with three repairs from the breaks.**
  1. An undeclared point is read against the sample median AND the sample p90, each at the reader's
     existing 25% tolerance. EQUAL if both read EQUAL, DRIFT if both read DRIFT, otherwise a third
     state, STATISTIC_DEPENDENT, whose text carries both figures.
  2. A DRIFT on an undeclared point prescribes no statistic. Its act reads: say which statistic the
     point is, then a dated version (answers break a2).
  3. STATISTIC_DEPENDENT is a state the two consumers act on, beside DRIFT and ABSENT (answers break
     c2, and section 11's point that a refusal is safe only when it is noticed).
  The zero-spread schedules keep their 1 bp touch bound and are read under the same both-statistics
  rule; nothing is declared for any schedule (the one structural piece kept from (d)).

**Recommendation: (c′).** The reasons, each from a section above:

- (a) is wrong about half the time on an undeclared p90 point (section 7, a3, the CL-711 gate's own
  plant) and it chooses the statistic of a future registration (a2). On the store it called three
  tail-spike nights EQUAL (section 12).
- (b) gives up 155 of 159 stored verdicts that hold under either statistic, among them EURUSD's
  DRIFT, and its refusal reaches no consumer (sections 11 and 12).
- (c′) keeps those 155, turns the 3 that depend on the statistic into a state that says so, and
  prescribes nothing it cannot know. Section 11's sources support a verdict that holds under every
  admissible assumption (Molinari) and warn that an abstention costs coverage (Geifman & El-Yaniv).
  (c′) pays that cost only where the two statistics disagree.

**What (c′) does not do, stated before it is tested.**

- It does not make a Roll point comparable with a quote (break c3). A DRIFT under both statistics on
  such a point means the charged figure is far from the quotes whichever of the two is read. That is a
  finding about the charge, and it is not evidence the market moved.
- On a sample whose p90 sits more than 25% above its median it can read STATISTIC_DEPENDENT on a
  healthy night (break c4). 5% of stored rows are that wide. If the simulation shows the third state
  on more than one healthy night in four in the store-shaped worlds, (c′) is not adopted (section 14
  fixes that figure and its basis before any run).
- It changes behaviour two test files pin, and it adds a state to two consumers. That is a build with
  its own plants, taken only if Hussain rules (c′). Nothing is built here.

**The fallback, fixed now:** if (c′) fails its pre-registered criterion, the recommendation is that
(a) stays in force as built with repair 2 alone (the act names no statistic), and the note says (c′)
failed and by how much. No fourth option is introduced after the simulation.

## 14. CL-741, step 4 — the PRE-REGISTRATION (2026-11-20, committed before any simulation code exists)

*A count corrected first:* sections 12 and 13 say "155 of 159" stored verdicts hold under either
statistic. Section 12's own table sums to **156** (149 + 2 + 4 + 1) with 3 that flip. 156 is the
figure; the 155 was an arithmetic slip and is corrected here, not edited away above.

**The gate:** `scripts/mc_cl741_undeclared_statistic.py`, to be committed ALONE after this section
and before any scored run, its blob named in the results section. **Seeds, declared now:** 7 and 11
fixed, and the fresh seed is the ordinal of the run day 2026-11-20 (739940). One design, run once.

**What it asks.** For a registered spread whose statistic is undeclared, which of (a), (b), (c′) of
section 13 gives the verdict a reader who KNEW the statistic would give, how often does each say
nothing, and how often does each miss a gross move?

**The arms, all through the shipped `venue_fee_measure.drift_vs_registry` on the shipped default
registry, against one shipped undeclared schedule (CHFZAR at ibkr, registered 1.309 bps, untouched):**

- (a): the shipped reader on the row as written.
- (c′): the shipped reader twice on the same row, once as written and once with the row's own p90 in
  the median's place; EQUAL if both EQUAL, DRIFT if both DRIFT, otherwise STATISTIC_DEPENDENT.
- (b): NOT_COMPARABLE on every row, by definition; it needs no code path and is scored as a constant.

**The worlds.** A night's quotes are lognormal. The world is scaled so that, on the day the point was
registered, the statistic the world SECRETLY gave the point equals 1.309.

- *Kinds scored:* MEDIAN, P90, MEAN (the population median, p90 or mean was what got registered).
- *Sigma, store-shaped:* 0.06, 0.12, 0.17. **Derived from data:** the within-sample p90 over median on
  our own samples is 1.08 to 1.25 (section 11), and for a lognormal sigma = ln(ratio) / 1.2816.
- *Sigma, wide (reported, not in the criterion):* 0.30 (the CL-711 gate's own grid) and 0.54 (**derived
  from data:** EURUSD.FOREX's 2.00). These are break c4's worlds.
- *Scenarios:* H healthy; S every quote x1.6; N every quote x0.6; T a 30% tail at x2.2. The CL-711
  gate's four, reused unchanged.
- *Samples a night:* 5, 17, 60 (the CL-711 gate's three). 100 nights per cell per seed.
- *Truth:* the world's own statistic for its kind, on tonight's population, against 1.309 at the
  reader's own tolerance (`SPREAD_TOLERANCE_REL`, 25%). Analytic for H, S and N; 200,000 draws on a
  fixed seed for T. Truth never reads a sample or a reader's output.

**Reported only, never in the criterion, and why.**

- *Roll kinds* (the point is 0.71 or 1.54 of the population median; **derived from data:** Corwin &
  Schultz Table 1 Panel B as transcribed in section 11). No like-for-like truth exists for them that
  does not assume what is being tested, so the gate reports how often each arm says DRIFT on a
  HEALTHY night and nothing more. This is break c3 measured, not scored.
- *The zero-spread schedule* (Kraken BTC-USD, registered 0.0, the 1 bp touch bound; healthy median
  0.016 bps, **derived from data:** the live store). Worlds H, every quote x100, and a 30% tail at x150.
  What the bound is a bound ON is undeclared, so the gate reports each arm's verdict shares. Break c1.

**The criterion, fixed before running.** All of it at n >= 17, on the store-shaped sigmas, on every
seed. "Wrong" means a verdict of EQUAL or DRIFT that differs from truth; saying nothing is counted
separately and is never "wrong".

- **C1.** (c′)'s wrong rate is at most 0.10 in each kind. *Basis: the CL-711 gate's own bar, reused.*
- **C2.** (c′)'s wrong rate, pooled over the three kinds, is below (a)'s.
- **C3.** On HEALTHY nights (c′) reads STATISTIC_DEPENDENT at most 0.25 of the time in each kind,
  pooled over the three store-shaped sigmas. *Basis: chosen a priori, section 13's "one healthy night
  in four"; no source read gives a figure (section 11: the reject cost is "difficult in some
  applications" to define).*
- **C4.** On the gross moves S and N, where truth is DRIFT, (c′) says DRIFT at least 0.90 of the time
  in each kind. *Basis: chosen a priori, the complement of C1's bar.*
- **The plant, must read RED on every seed:** (a) on the P90 kind in scenario T has a wrong rate above
  0.10. It is the CL-711 defect in this gate's worlds; if the gate cannot see it, the gate is blind.

GREEN is all four and the plant RED. Anything else is NOT GREEN and the fallback of section 13 is the
recommendation. The thresholds are not revisited after a run.

**What I expect, written before running, so the result can be held against it.**

- C3 is the one that can fail. At sigma 0.17 a MEDIAN point's p90 sits 1.24 times above it, at the
  edge of the tolerance, so that cell will read STATISTIC_DEPENDENT on something like half of healthy
  nights. Pooled with the two narrower sigmas I expect the kind to come in under 0.25, and I have NOT
  checked. Every cell above 0.25 is reported by name whether or not C3 passes.
- In scenario T (c′) will say STATISTIC_DEPENDENT where truth is DRIFT for a P90 point. That is not
  "wrong" by this criterion and it is a miss; it is reported as one.
- Both comparing arms will say DRIFT on most healthy nights for both Roll kinds.

**The seven, before adopting anything from it.**

- *Reused holdout:* none; nothing is fitted. The store rows of sections 7 and 12 shaped the sigma grid
  and are not scored by the gate.
- *Hindsight labels:* truth is the generating world's own statistic. The Roll and zero worlds, where
  a truth would have to assume the answer, are reported and not scored.
- *Small N per cell:* 100 nights per cell per seed; every criterion clause pools at least 600.
- *Uncounted trials:* one design, one run at the declared seeds. A re-run for any reason is counted
  in the results section.
- *Cost differences:* none; `price()` reads no part of this.
- *A settled ruling it re-opens:* none. F81's p90 for the US points and the 25% tolerance stand.
  R-CL711-1 is the provisional under review, by Hussain's own word.
- *An existing module it duplicates:* `scripts/mc_cl711_spread_statistic.py` tests a DECLARED p90
  point; this gate tests the undeclared case that gate left as its leftover. It reuses that gate's
  scenarios, sample sizes and bar.

## 15. CL-741, step 4 — the RESULT (2026-11-20)

**Simulated.** `scripts/mc_cl741_undeclared_statistic.py --run-on 2026-11-20`, committed alone at
cc29f8c0 (blob b4101b9e) after the pre-registration (b842dca5) and before this run. Seeds 7, 11 and
739940, 100 nights per cell. **Run once; no re-run.** Record:
`artifacts/mc_cl741_undeclared_statistic/mc_cl741_2026-11-20.json`. Before the script was committed it
was compiled and one hand-made row was put through each arm; no world was drawn.

**Verdict: GREEN on every seed, and the plant reads RED on every seed.** At n >= 17, store-shaped sigmas:

| Clause | Bar | Seed 7 | Seed 11 | Seed 739940 |
|---|---|---|---|---|
| C1, (c′) wrong, worst kind (MEDIAN) | at most 0.10 | 0.0096 | 0.0088 | 0.0092 |
| C2, wrong pooled, (c′) against (a) | (c′) below (a) | 0.0042 against 0.1704 | 0.0044 against 0.1731 | 0.0046 against 0.1717 |
| C3, (c′) silent on healthy nights, worst kind (MEDIAN) | at most 0.25 | 0.165 | 0.1367 | 0.1417 |
| C4, (c′) catches a gross move, worst kind (MEDIAN) | at least 0.90 | 0.9158 | 0.9258 | 0.9183 |
| Plant, (a) wrong on a P90 point in the tail world | above 0.10 | 0.9733 | 0.975 | 0.9833 |

(a)'s wrong rate by the point's secret kind: MEDIAN 0.009, P90 0.26 to 0.27, MEAN 0.24. (a) is right
when the point happens to be a median and wrong about a quarter of the time when it is not. (b) is a
constant: never wrong, silent every night, catches nothing.

**Held against what section 14 expected.**

- *The sigma 0.17 cell exceeds the bar, as expected.* On healthy nights (c′) reads STATISTIC_DEPENDENT
  0.385 to 0.435 of the time for a MEDIAN point at sigma 0.17 and 0.26 to 0.325 for a MEAN point. Both
  are above 0.25. C3 passes only because the two narrower sigmas read 0.00 to 0.06. Named as a limit.
- *The tail world, as expected and wider than I wrote.* In scenario T (c′) reads STATISTIC_DEPENDENT
  0.95 to 0.97 of the time in EVERY kind. For a P90 or MEAN point truth is DRIFT and (a) says EQUAL
  0.96 to 0.98 of the time; for a MEDIAN point truth is EQUAL and (a) is right. (c′) is wrong in
  neither and gives a verdict in neither. I expected the miss for P90 and did not write down that
  it is also silent where (a) is right.
- *The Roll worlds, half wrong.* I expected both arms to say DRIFT on most healthy nights for both
  Roll kinds. For a point at 0.71 of the median both do, every night. For a point at 1.54 of the
  median (a) says DRIFT every night and (c′) only 0.48 to 0.51 of nights, because the p90 lands near
  the registered figure. Reported, not scored.

**Reported only (section 14 fixed these as outside the criterion).**

- *Wide samples, break c4.* At sigma 0.30 and 0.54 (c′) is silent on 0.85 to 0.98 of healthy nights
  and 0.48 to 0.70 of all nights. Its wrong rate for a MEDIAN point at sigma 0.54 is 0.13 to 0.14,
  above the 0.10 bar. On a sample that wide (c′) is option (b) with rare verdicts. One stored
  instrument is that wide: EURUSD.FOREX (2.00), whose DRIFT is 8 to 16 times and holds anyway.
- *The zero-spread schedule, break c1.* Healthy and x100 worlds: both arms agree on every night. With
  a 30% tail at x150, (a) says EQUAL on 81 to 100 of 100 nights and (c′) says STATISTIC_DEPENDENT on
  64 to 100. These are the three stored Kraken nights of section 12.

**Does it miss a scenario the research covered?** Checked against section 11: unlike kinds (the three
scored kinds and two Roll kinds), a tail move (T), a wide sample (the two wide sigmas), a zero bound.
Not covered: Roll on intraday bars, which no source read covers either; and a sample with fewer than
5 quotes.

**Break-test of the result (the seven, after the run).** No holdout reused; truth never read a sample;
600 or more nights behind every clause; one design, one run; no cost moves; no ruling re-opened; the
CL-711 gate is extended, not duplicated. One thing the result does NOT license: C3's pass is a pass
on a grid weighted equally over three sigmas I chose from eight stored samples. An estate whose
instruments mostly sample like sigma 0.17 or wider would see the third state far more often than
0.17, and the gate says so in its own cells.

**Agreement:** the store (section 12), the literature (section 11) and the simulation agree that a
verdict holding under both statistics is rarely wrong (0.004) where the median read is wrong about a
quarter of the time on any point that is not a median, and that refusing outright gives up verdicts
that are right. They **disagree** on how often (c′) falls silent: 1.9% of stored rows, 14 to 17% of
healthy nights in the store-shaped worlds, and most nights on a wide sample or a tail move. The store
is mostly Kraken rows with a p90 equal to the median, so the store's figure is the optimistic one.

## 16. The one ask (R-CL741-1), as it goes to amos-assistant

**Question.** When a registered spread does not say what statistic it is (56 of the registry's 61
schedules), how should the nightly cost-drift check read it?

- **(a) Keep it as built.** Compare with the sample median and label the verdict UNDECLARED.
  Breaks: wrong about a quarter of the time on any point that is not a median (simulated 0.24 to
  0.27; 0.97 on a p90 point when the tail moves); its DRIFT message tells the reader to register
  the median. Right when the point is a median.
- **(b) Refuse.** NOT_COMPARABLE for every undeclared point. Breaks: never wrong and never says
  anything; on the store it gives up 156 of 159 verdicts that hold under either statistic, EURUSD's
  drift among them, and no alert reads the refusal.
- **(c′) Read both the median and the p90 (RECOMMENDED).** A verdict where both agree, a named third
  state where they do not, raised to the two consumers; a DRIFT prescribes no statistic. Breaks:
  silent on 14 to 17% of healthy nights in store-shaped worlds, on about 40% at the widest
  store-shaped sample, and on most nights when only the tail moves or the sample is wide; it does not
  make a Roll estimate comparable with a quote. Wrong 0.4% of the time.

**Recommendation: (c′).** It passed the pre-registered gate on every seed. Until ruled, (a) stays in
force as built (addendum 718).

**What a yes costs:** a build in `venue_fee_measure.drift_vs_registry` and the two consumers, with its
own plants, and a change to behaviour two test files pin. **What it does not settle:** the 56 points
stay undeclared; declaring them is 56 dated claims and is not proposed.

## 17. Dated addition, 2026-11-20 — why the ask-readiness check reads this note NOT READY, and what it cannot be made to read

`py -3.14 tools/ask_readiness.py research/R-F85-entitlement-and-what-waits-on-it.md` reads **NOT
READY**, with three findings of one kind: *"O1: no 'Step 1' heading landed before the pre-registration
b842dca5 (UNREADABLE: name the step in its heading)"*, and the same for Step 2 and Step 3. This
section puts the reason on the record. It changes no heading above and rewrites no history.

**The cause is mine: the headings do not name their steps the way the checker reads them.**
`adaptive_apex/governance/ask_readiness.py` `classify`: *"Step k" opens step k only where the heading
BEGINS with it (after any section number)*. Sections 7, 11, 12 and 13 begin "CL-741, step 1 of the
four steps", "CL-741, step 2 ...", "CL-741, step 3, first part" and "CL-741, step 3, second part".
The step is named in each, after the row id, so none is read. The two step-4 headings are read
because the checker also reads "pre-registration" and "result" at level 2. The step skipped was
running the checker on the note before the first step was committed.

**Where each step landed, for a reader with `git log -p` on this file.**

| Step | Section | Commit that introduced the section | Before the pre-registration b842dca5? |
|---|---|---|---|
| 1, each option broken alone on the stores | 7 | 684f238f | yes |
| 2, sources at each break, full text | 11 | ceca0209 | yes |
| 3, the added options broken alone | 12 | b22a8918 | yes |
| 3, the refined set and the recommendation | 13 | 17eba877 | yes |
| 4, the gate alone | the script, not this note | cc29f8c0 | after it, before the run |

**A rename now cannot make it read READY, and I have not tried to force it.** The checker dates a
heading by the commit that INTRODUCED it (`introductions`). Measured on this tree 2026-11-20 by an
in-memory replay of the checker's own `judge` on this note's real history, nothing written and no
commit made:

- as the note stands: the three findings above;
- with the four headings renamed in one further commit: still NOT READY, each finding now reading
  *"(it landed after)"*, because a renamed heading is a heading introduced after the results;
- with the same six commits and the headings readable in the commits that introduced them: **READY**,
  no finding. So the order, the quotes, the stated recommendation, the gate committed alone and the
  citation of the pre-registration all pass; the wording of four headings is the only thing that
  does not.

**What would make it read READY, and why none of it is done here.** Only a NEW pre-registration and a
new run after readable step headings exist. A pre-registration written after its own results are
known is not one, and a re-run at the same seeds returns the same record. Doing that would satisfy
the checker and prove nothing. It is not done.

**What the checker's own text says, and where that is not true.** Its docstring: *"a false NOT READY
costs the builder a heading rename"*. Once the results have landed a rename does not cure it (the
second replay above). That is logged as a fault through the door and is not fixed here.

**So the reading on record is:** NOT READY by the tool, for a cause the tool cannot be shown, with the
order verifiable by hand in five commits. Whether the ask is presented on that basis is
amos-assistant's and Hussain's call, not this note's.

## 18. CL-741 BUILT — option (c′) as ruled (2026-11-29, session A9, claim at ac8dccde)

**The ruling.** R-CL741-1, option (c′), RULED by Hussain, "both" (ledger note d374390f under addendum 1421). Not
ruled, and not built: declaring the 56 points.

**Gap (R3).** Missing: a reading of an undeclared registered spread that gives a verdict only where the choice of
statistic cannot overturn it, an act that names no statistic, and a third state the consumers raise. What the
system did without it: `drift_vs_registry` read every undeclared point against the sample median alone
(*"stat = declared or "median""*), labelled it UNDECLARED, and on DRIFT prescribed *"a new dated version with the
measured median spread"*. Both consumers acted on DRIFT and ABSENT only.

**Built.**
- `venue_fee_measure._undeclared_spread_verdict`: an undeclared point is read against the row's median AND its
  p90, each by `_spread_equal` (the reader's unchanged 25% tolerance and 1 bp touch bound). EQUAL if both EQUAL,
  DRIFT if both DRIFT, otherwise **STATISTIC_DEPENDENT**, whose detail carries both figures and which statistic
  read which way. A row lacking either statistic is NOT_COMPARABLE; neither is read alone in its place (the
  CL-711 rule, extended). The verdict carries `measured_median_bps` and `measured_p90_bps`; `measured_bps` stays
  the median so the nightly line's existing shape holds.
- A DRIFT on an undeclared point reads *"say which statistic the registered point is, then a new dated version at
  that statistic; no statistic is prescribed here"* (repair 2).
- `ACTED_STATUSES = ("DRIFT", "ABSENT", "STATISTIC_DEPENDENT")`, read by BOTH consumers: `alerts.rules.cost_drift`
  raises a P1 candidate `cost:STATISTIC_DEPENDENT:<inst>:<venue>`, and `full_assurance._cost_drift` reads AMBER
  (repair 3). Neither keeps its own list, and a test fails if one does.
- `_drift_text` names the STATISTIC_DEPENDENT rows with both figures.
- A declared schedule (AMD.US and CHRW.US v2, p90) is read exactly as before.

**What the mechanism does that the check does not require:** any consumer added later reads the one tuple, so the
third state cannot go quiet in one place; a row the samplers did not fill is refused, not half-read; and the act
text is the same for every undeclared point, so no future DRIFT can choose a statistic by default.

**Classification.** Ruled by Hussain; no figure moves, the tolerance and the touch bound are unchanged, `price()`
reads none of it. One design detail is mine and goes as a provisional: a row carrying the median but no p90 is
NOT_COMPARABLE (the ruling reads both; the alternative, the median alone, is option (a) on that row). Today no
stored row lacks a p90 (169 of 169 carry one), so it moves no verdict.

**Pre-mortem.** Assume it failed in a month. (1) A wide sample (EURUSD-like, p90/median 2.00) reads
STATISTIC_DEPENDENT most healthy nights and the P1 alert is muted as noise: section 15 measured it, and it is the
ruled cost; the alert's own text names the act (say which statistic), which ends it for that point. (2) A
sampler is added that writes a median and no p90: every undeclared row it feeds reads NOT_COMPARABLE, which the
nightly line names. (3) Kraken's tail nights raise P1 for a 1 bp touch bound whose basis is undeclared: 4 of 168
stored rows, about 2%.

**Measured on our stores** (2026-11-29, read only, the live `data/health` ledgers, scratch `m741b.py`): 169
spread rows (9 more Kraken rows than section 12's 160). Under the built reader: 157 Kraken EQUAL, 2 Kraken DRIFT,
**4 Kraken STATISTIC_DEPENDENT**, 4 CHFZAR EQUAL, 1 EURUSD DRIFT, 1 ABSENT (the early CHFZAR row); no
NOT_COMPARABLE. Tonight (`latest_measurements`, on 2026-11-29): EQUAL 2, SKIPPED 18, nothing raised; the IBKR
sampler has still not run since 2026-10-20.

**Simulated.** `scripts/mc_cl741_built_conformance.py --run-on 2026-11-29` (R24 literal; seeds 7, 11, 739949). It
imports the pre-registered gate (cc29f8c0) unchanged for its worlds, truths, helpers and bars. **GREEN on every
seed:** 0 mismatches between the shipped reader and the ruled combinator, computed independently, over 30,900
nights a seed (every kind, sigma, scenario, n and the zero-spread worlds); C1 to C4 re-scored with the shipped
reader as arm c pass on every seed with the same figures as section 15 on the two fixed seeds (C3 MEDIAN 0.165
and 0.1367). **Plant RED on every seed:** the frozen median read disagrees with the ruling on 10,052 to 10,127
nights and is wrong on 0.973 to 0.978 of P90 points in the tail world. Record:
`artifacts/mc_cl741_built_conformance/mc_cl741_built_2026-11-29.json`. The pre-registered gate itself is not re-run:
its arm a was the pre-build reader, so on the built tree it would measure something else.

**Break-test (the seven).** Reused holdout: none, nothing fitted. Hindsight labels: the ruled combinator is computed
from the row, never from the reader's output. Small N: 30,900 nights a seed. Uncounted trials: one run. Cost
differences: none. A settled ruling re-opened: none; (c′) is the ruling, F81's p90 and the tolerance stand. An
existing module duplicated: none; the gate imports the pre-registered gate rather than copying it.

**Tests.** `tests/test_cl741_both_statistics.py` (12; 8 RED on HEAD ac8dccde, 4 twins GREEN). Changed by function
identity, because the ruling changes the behaviour they pinned: `test_cl711_spread_statistic.py`
`test_twin_green_an_undeclared_point_keeps_the_median_read_and_says_so` (now reads both, and the median-only row is
NOT_COMPARABLE); the `BARE_SPREAD` fixture of `test_venue_fee_drift_join.py` and the AMD.US ledger row of
`test_venue_fee_measure.py` `test_drift_reads_the_ibkr_preview_and_quote_ledgers` gain a p90 (the stored 1.425;
0.18 a priori for a one-tick quote). The three files: 27 collected, 27 passed before and after.

**Agreement:** code, ruling and simulation agree: the shipped reader is the ruled (c′) on every simulated night,
and the store's verdicts move only where the two statistics split (4 Kraken nights). They **disagree** on one
thing the ruling did not say: what a row without a p90 is. The build refuses it, and that is the provisional.

**Leftovers.** The 56 points stay undeclared (not ruled). CHFZAR's mean-of-window-means point is read against two
one-run statistics. CL-286 still waits on Hussain's IBKR acts and one sampler run; CL-797 stays OPEN on its
ruling.
