# R-F85 — what waits on the US realtime entitlement, and what does not (CL-286, CL-741, CL-797)

Session A9, worktree wt-A9, 2026-11-20, HEAD 6fc61980. **Research only, stations 1 to 3** (the hand:
batch B-7, Hussain 2026-11-19 "yes", held by the build order). No build, no claim, no registered figure
moves. The earlier note of this cluster is `research/R-F85-drift-statistic.md` (A7, CL-711); it is read
and not redone.

**Four-step: step 1 of 4**

(The line above is for CL-741, whose ask Hussain sent back to the four-step method; section 7 is its step 1.)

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
