# R-CL733-1: what happens to a due regime proposal whose window the series does not cover?

Session A4, worktree wt-A4, 2026-11-17. Cluster F32-REGIME-LOOPS-NOT-RUNNING, row CL-733.
R-CL733-1 (addendum 1265: *"A due proposal whose window the series does not cover is deferred, not
resolved INCONCLUSIVE"*) was SENT BACK by Hussain for the four steps (ledger note 96ac4339, *"send
the rest for four step method"*). It stays in force until he rules. The method, in order:
1. break-test EACH option on its own;
2. research at the breaks, sources fetched and quoted;
3. refine, and recommend with the reason;
4. only then a pre-registered simulation (committed before any code is run).

Each step is its own commit. This commit carries the frame and step 1 only.

## Route (R4)

**The claim.** `MILESTONE_LEDGER.md` addendum 1265, R-CL733-1: *"Stated limit: an instrument whose
series stops for good stays open, visible on every sweep's `awaiting_bars` row and `series_read`."*
Step 2, the owner's own text: `adaptive_apex/research/regime_proposals.py` `window_short` treats
*"An absent series and a window with fewer bars than the horizon"* as data gaps, and the deferral
has no end. Step 4, who consumes the value: `adaptive_apex/health/milestone_score.py` `rule_a_class`
returns `AWAITING_HORIZON` while `due_open` is non-empty (line 816), AFTER the `NOT_MET` test and
BEFORE any `MET` path. The claim survives at step 4: the stated limit was read as "visible", but its
consumer turns "stays open" into "S1-7 can never read MET". The provisional's break-test did not
follow the value to its consumer.

## Differential

1. **The deferral is right and only its limit is unbounded.** If so, a bounded exit (a counted VOID)
   repairs it and nothing else changes.
2. **Deferral is the wrong policy and burning was right.** If so, the measured lateness costs little
   and a permanent INCONCLUSIVE is the honest record.
3. **The window itself is the wrong object** (score what bars exist). If so, a partial-window score
   beats both.

Separated by: how often each case occurs on our stores (below), and what each option does to Rule A's
reading, which is the decision the record feeds.

## Gap (R3)

**Missing:** a terminal state for a due proposal whose series will never cover its window (vendor
stop, or the instrument leaving `scripts/regime_loop.py` `PAIRS`). **What the system does today:**
it writes an `awaiting_bars` row on every sweep for ever, and Rule A reads the class UNMEASURED
(`AWAITING_HORIZON`) for ever, whatever the other proposals show.

## Classification

A scoring policy on SHADOW proposals at authority A1: nothing is applied, traded or sent. No money,
venue, universe or compliance; no §51 or §46.3 amendment; no append-only rewrite. Any bound proposed
is a NEW NUMBER in the S1-7 milestone reading, so it goes to Hussain as a ruling inside the ask and is
not self-resolved.

## Pre-mortem

Assume the chosen policy failed within a month. Why?
- **Defer for ever:** one pair's vendor feed stops; S1-7 reads UNMEASURED for ever and nobody notices
  because the row says "awaiting", which looks like progress.
- **Burn at the horizon:** a sweep lands before the morning refresh; claims are lost; Rule A never
  reaches its 5-occasion floor (`RULE_A_MIN_OCCASIONS = 5`, line 698).
- **Void after a bound:** feeds stop after crashes; voiding drops exactly the outcomes that would have
  told against a proposal, and S1-7 reads MET on the survivors.
- **Partial window:** a late sweep scores more bars than an early one, so the score depends on the
  day the sweep ran.

## Own measurement (measured on the live stores, 2026-11-17, read-only)

From `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`:
- **The record** (`data/loop_state/bg_regime_proposals.jsonl`): 6 rows: 4 `raised`, 1 `considered`,
  1 `campaign`, all `run_on` 2026-10-09. 0 resolved, 0 `awaiting_bars`. The XLM and XRP proposals
  (63 bars) are due at tick 739961 = 2026-12-11; BTC and ATOM (126 bars) at 740024 = 2027-02-12. The
  wired sweep has not reached the running loop through a release, so no sweep has run since 2026-10-09.
- **The sweep's ten series** (`data/cache/<PAIR>_CC_daily.csv`, the `PAIRS` universe): all fetched
  2026-11-17; last bar 2026-11-17 (BTC, ETH) or 2026-11-16 (the other eight). 0 holes in their whole
  history. `PAIRS` was created in b0bfc7fa (2026-08-27) with these ten and its membership has not
  changed since (`git log -L` on the block; 35864867 touched the lines around it only).
- **Vendor stops in the wider cache** (all 354 `*-USD_CC_daily.csv`): **93 are vendor-stopped**, i.e.
  `fetched_on` 2026-11-17 in `.provenance.json` and last bar more than 30 days earlier (UNI-USD's is
  2025-04-17). Stop age: min 71 days, quartiles about 763 / 1,460 / 1,621 days. A refetch does not
  revive them.
- **Do stops follow crashes?** Return over the 63 bars before the last bar (92 stopped with 70+ bars;
  261 live): stopped quartiles **-50% / -16% / 0%**, **25% below -50%**; live quartiles -32% / -23% /
  -8%, **7% below -50%**. Derived from data: the stopped set has 3.5 times the live set's share of
  halvings. Stops are not ignorable in Rubin's sense; they are associated with the outcome.

## 1. Break-test each option ALONE

Each option is tested on its own, against the same five questions: does it burn a claim on a data
gap; can it block MET for ever; can it choose the scored bars after the fact; does it lose outcomes
selectively; does it add a writer, a number or a duplicate module?

**O1. Defer, unbounded (R-CL733-1 as written, HEAD).**
- **B1.1 blocks MET for ever on a dead series.** `rule_a_class` checks `due_open` before any MET path.
  One proposal on a stopped feed makes S1-7 UNMEASURED permanently. Rate: 0 of 10 sweep series have
  stopped; 93 of 354 crypto series in our own cache have. Real for the universe, not yet for `PAIRS`.
- **B1.2 the same block when an instrument leaves `PAIRS`.** `load_series` is called on `universe()`
  only (`scripts/run_regime_proposals.py` line 83), so a removed pair's series is never loaded; its
  proposal reads "absent" and is deferred for ever.
- Does NOT hide failure: `NOT_MET` is tested first (line 812), so a dead series cannot mask losses.
- Does NOT choose bars: the window is the first H bars after `last_labelled`, whatever the run day.
- Does NOT burn: the CL-733 simulation scored 40 of 40 within 2 sweeps of the horizon.

**O2. Resolve INCONCLUSIVE at the horizon (HEAD before 2026-11-16).**
- **B2.1 burns claims on lateness.** `scripts/mc_cl733_regime_scorable.py`: 1-3, 4-6, 9-12 and 20-24 of
  40 burned at p_late 0, 0.1, 0.3, 0.5 (three seeds). p_late on the live loop is unmeasured (grade E):
  the sweep has never been scheduled.
- **B2.2 shrinks Rule A's occasions.** A burned proposal's `claim` returns None and is "not counted";
  with 4 proposals on record and a floor of 5 occasions, every burn delays any verdict.
- **B2.3 records a missing observation as an outcome.** Not biased if lateness is independent of the
  outcome (it is clock-driven), but the row is permanent, and a vendor stop (MNAR above) is burned the
  same way as a late sweep.
- Never blocks MET.

**O3. Defer to a bound, then a counted VOID (and VOID at once when the instrument leaves `PAIRS`).**
- **B3.1 a new number.** The bound is in the S1-7 decision path. Its basis must be stated; a constant
  chosen a priori would be the weakest basis available.
- **B3.2 selective loss.** Stops follow crashes (25% vs 7% halvings, above). A VOID drops the outcome
  most likely to tell against the proposal, so S1-7 could read MET on survivors. Counting VOIDs makes
  them visible but does not stop a MET.
- **B3.3 a series that revives after its VOID.** The VOID is permanent; deterministic, but the claim is
  lost when the data did come.
- Removes B1.1 and B1.2.

**O4. Score the partial window (the bars that exist at the horizon).**
- **B4.1 the scored window moves with the run day.** Bars after the proposal grow each day, so the
  same proposal scores differently on an early sweep and a late one: the "window is fixed" property
  that answered hindsight in the CL-733 break-test is lost.
- **B4.2 the forecast was for an H-bar share.** `share_forecast` gives a distribution over the bucket
  of the next H bars' tail share; k < H bars is a different quantity, so the score is not a score of
  the forecast that was made.
- **B4.3 a minimum k is another new number,** and a dead series truncates at its crash (MNAR again).

**O5. Refresh before deferring (the sweep calls `get_daily(..., refresh=True)` when short).**
- **B5.1 a second cache writer.** `adaptive_apex/testing/bar_refresh.py` and the creation loop already
  keep these files current (all ten fetched today). The sweep becomes another writer of the cache pair
  (F200's multi-writer census) and makes a network call inside the scoring path.
- **B5.2 does not touch the dead series.** The 93 stopped series were refetched today and stayed
  stopped. Alone, O5 is O1 plus a fetch: B1.1 and B1.2 stand.
- Its only gain is on a late sweep, which O1 already absorbs at a cost of one sweep.

### What step 1 leaves standing

| | burns on lateness | blocks MET for ever | chooses bars | selective loss | new number / writer |
|---|---|---|---|---|---|
| O1 defer unbounded | no | **yes** (B1.1, B1.2) | no | no | no |
| O2 INCONCLUSIVE | **yes** (B2.1) | no | no | yes, unflagged | no |
| O3 bound + VOID | no | no | no | **yes** (B3.2) | **number** (B3.1) |
| O4 partial window | no | no | **yes** (B4.1) | yes | number |
| O5 refresh first | no | **yes** (B5.2) | no | no | **writer** (B5.1) |

O4 breaks on the one property every other option keeps (a fixed window) and on the forecast's own
definition; it is dropped unless step 2 finds a proper score for a truncated window. O5 is a
complement, not an alternative, and its gain is already O1's. The live question for step 2 is the
pair O1 / O3: how to end a deferral without B3.1's arbitrary number and without B3.2's selective loss.
Step 2 sources to fetch and quote: Gneiting & Raftery (2007) on proper scores and realised outcomes;
Rubin (1976) on ignorable missingness (MCAR / MAR / MNAR); Shumway (1997) on delisting returns, which
argues against simply dropping a stopped series; and one paper on survivorship bias in crypto data.

## 2. Research at the breaks, graded and quoted

Each source was fetched on 2026-11-17 and is quoted from what was read. Where only an abstract
could be read, that is said.

| Grade | Source | Read | Quoted | Bears on |
|---|---|---|---|---|
| A | Gneiting, T. & Raftery, A. E. (2007), "Strictly proper scoring rules, prediction, and estimation", *JASA* 102(477), 359-378 | full text (the authors' PDF, Univ. of Washington) | *"Scoring rules assess the quality of probabilistic forecasts, by assigning a numerical score based on the predictive distribution and on the event or value that materializes."* §2: *"if the forecaster quotes the predictive distribution P and the event x materializes, then his or her reward is S(P, x)."* | B2.3, B4.1, B4.2 |
| A | Rubin, D. B. (1976), "Inference and missing data", *Biometrika* 63(3), 581-592 | NOT the full text (paywalled; the Harvard repository answered 429). Read through Seaman, Galati, Jackson & Carlin (2013), "What is meant by 'missing at random'?", *Statistical Science* 28(2), full text (arXiv 1306.2812) | Seaman et al.: *"it is often said that if data are missing at random, valid inference using likelihood approaches (including Bayesian) can be obtained ignoring the missingness mechanism."* | B3.2: whether a stop may be ignored |
| A | Shumway, T. (1997), "The delisting bias in CRSP data", *Journal of Finance* 52(1), 327-340 | abstract only (JSTOR paywall; IDEAS/RePEc record) | *"Using over-the-counter price data, the author shows that the omitted delisting returns are large."* The abstract also says delistings for negative reasons are generally unanticipated and their returns are missing for most such stocks since 1962. | **argues the other way** for O3: a stopped series is not a neutral omission |
| B | Ammann, M., Burdorf, T., Liebi, L. J. & Stöckl, S. (2022), "Survivorship and delisting bias in cryptocurrency markets", working paper, Univ. of St. Gallen, 19 May 2022 (not refereed; the authors sell nothing, but it is unreplicated, so B, not A) | full text (the authors' PDF) | *"We manually collect delisting returns for all 1'222 delisted cryptocurrencies. For 932, that is 76.3%, of all delisted coins, the delisting return equals -100%. This leads to an average delisting return of -77.8%."* And: *"Shumway and Warther (1999) estimate a performance-related delisting return of -55% for Nasdaq listed s[tocks]"*. | B3.2, in our own asset class |

### What the research says at each break

- **B2.3 / B4 (what a score is).** A proper score needs *"the event or value that materializes"*. The
  forecast is a distribution over the bucket of the NEXT H bars' tail share (`share_forecast`). Until
  H bars exist, that event has not materialised. INCONCLUSIVE at the horizon (O2) records a score with
  no event; a partial window (O4) scores a different event from the one forecast. Both fail the
  definition. **O4 is dropped**: no source offers a proper score of an H-bar forecast on k < H bars,
  and B4.1 (the window moving with the run day) has no repair inside O4.
- **B3.2 (may a stop be ignored?).** Ignoring missingness is valid only under MAR (Rubin, via Seaman
  et al.). Shumway (A, equities) and Ammann et al. (B, crypto) find delisted outcomes large and
  negative, and our cache agrees (25% vs 7% halvings before a stop, step 1). **A stop is MNAR. A VOID
  that drops the proposal is not honest.** The field's repair is an imputed terminal return
  (Shumway & Warther's -55%; Ammann et al.'s -77.8% average, -100% for 76.3%), not an omission.
- **Transfer from clinical trials** (brainstormed at the break, method only, no source leaned on):
  a participant lost to follow-up is not dropped under intention-to-treat; a worst-case imputation
  counts the loss against the treatment as a sensitivity bound. Here the "treatment" is the
  proposal, and Rule A's question is whether proposals lose to the current value. The worst case for
  the proposal is a LOSS.
- **B3.1 (the bound's number).** None of the sources gives a waiting time. Two bases already in the
  code avoid a constant chosen a priori: (i) the proposal's OWN window length H: one more window past
  the horizon (63 or 126 days on a 7-day crypto calendar); (ii) `SHELF_LIFE_DAYS = 90`
  (`milestone_score.py` line 127), itself R-F53-2, chosen a priori and provisional. Measured against
  (i): the shortest stop in our cache is 71 days old and the median about 1,460 (step 1); the ten
  sweep series have never had a hole. A refresh outage of a day or two is far inside either bound.
- **B5.1 stands unanswered by research** and needs none: the cache has refreshers
  (`testing/bar_refresh.py`, the creation loop); the sweep adds no writer. O5 is dropped as an
  option and carried only as an observation: a sweep that defers names `last_trusted` in
  `series_read`, which is what a reader needs to see a stall.

### Where the sources disagree

Gneiting & Raftery support deferral (no score without a materialised event). Shumway and Ammann et
al. say a deferral that ENDS in an omission is biased. They do not conflict: the first governs
WHEN to score, the second governs what to record when the event will never materialise. Read
together they give the shape of step 3: defer while the event can still materialise; at a bound,
record a terminal outcome that is not neutral.

## 3. Refine, and recommend before any simulation

Dropped at steps 1-2: **O4** (partial window: no proper score, window moves with the run day) and
**O5** (refresh first: a second writer, and no effect on a dead series).

The bound, for every option that has one, is **the proposal's own window length H, counted from its
horizon tick**: a proposal is *stopped* when `run_on >= horizon_tick + H` and its window is still
short. Basis: derived from the proposal itself (its own `horizon_bars`), so no new constant. It is
63 or 126 days for the four proposals on record (crypto bars are calendar days), against a measured
shortest stop of 71 days and no hole ever in the ten series. A revived series is scored normally:
"stopped" is a reading, never a written resolution, so it is withdrawn the day the window fills.
An absent series (the instrument left `PAIRS`) is a short window like any other.

**The refined set, which the simulation compares:**

| | while waiting | once stopped | where it lives |
|---|---|---|---|
| **S0** defer unbounded (O1, HEAD) | `awaiting_bars` | blocks: `AWAITING_HORIZON` for ever | sweep |
| **S1** INCONCLUSIVE at the horizon (O2, the old HEAD) | burned at once | n/a | sweep |
| **S2** bound, then VOID, not counted (O3 as drafted) | `awaiting_bars` | dropped from Rule A | reader |
| **S3** bound, then counted as a LOSS (worst-case imputation, Shumway / Ammann et al.'s repair) | `awaiting_bars` | a LOSS in its sweep date's occasion | reader |
| **S4** bound, then a tipping-point reading (new, from the clinical-trials transfer) | `awaiting_bars` | NOT_MET if the observed proposals alone fail; MET only if Rule A still passes with every stopped one counted a LOSS; otherwise UNMEASURED, reason `STOPPED_SERIES`, naming them | reader |

**S4 and its reasons, before the run.**
- Against S0: it ends the permanent block (B1.1, B1.2).
- Against S1: it burns nothing on lateness (B2.1) and scores no unmaterialised event (Gneiting &
  Raftery).
- Against S2: it never lets a stop help a proposal (B3.2: stops are MNAR, Shumway, Ammann et al., our
  25% vs 7%).
- Against S3: an imputed loss is a bound, not an outcome. Counting it as a real loss can produce a
  NOT_MET (a statement that the loop is dishonest) out of a vendor outage. S4 uses the worst case
  only where it is conservative: to withhold MET, never to assert NOT_MET.
- What S4 costs: if the stopped proposals could tip the verdict, S1-7 reads UNMEASURED until later
  occasions outweigh them. That is the truth about what the data can show, and it says why by name.

**Break-test of S4 alone** (the seven items, before the run):
- *Reused holdout:* none; the window is still the first H bars after `last_labelled`.
- *Hindsight labels:* the bound and the imputation do not depend on the outcome.
- *Small N per cell:* `RULE_A_MIN_OCCASIONS = 5` unchanged. A stopped proposal is not an occasion
  for the floor: only an observed outcome counts towards it.
- *Uncounted trials:* none. Every proposal ends observed, stopped (named), or still waiting.
- *Cost differences:* none; no trade.
- *A settled ruling re-opened:* **yes, Rule A** (ledger 03c8f3b0) as read by `rule_a_class`: a
  proposal past its horizon but stopped no longer blocks. So S4 goes to Hussain as the answer to
  R-CL733-1, never self-resolved.
- *An existing module duplicated:* none. The change is inside `rule_a_class`. The sweep keeps its
  `awaiting_bars` rows unchanged.
- *New break found:* a stopped proposal sits in its own sweep date's occasion. If that date also has
  observed outcomes, the worst-case mean of the occasion mixes the two. The S4 reading recomputes the
  occasion's mean with the LOSS added, which is the worst case of that occasion; stated, not hidden.

**What the simulation must show for S4 to be recommended** goes in the pre-registration (step 4),
committed before the script runs.

## 4. Pre-registration (committed with the script, BEFORE it is run)

**Script:** `scripts/mc_cl733_1_stopped_series.py`. Every policy is read through the SHIPPED
`milestone_score.rule_a_class` (sign test, `RULE_A_MIN_OCCASIONS = 5`, `KC4_SIGNIFICANCE_LEVEL`).
S2-S4 change only which rows it is given, and S1 replays the old sweep's burn.

**Worlds (all chosen a priori):** weekly sweeps for 52 weeks from 2026-10-09 (the record's first
sweep), 0, 1, 1 or 2 proposals per sweep, H in {63, 126} (the two on record). Each proposal is a WIN
with probability q: q = 0.50 is the null (the proposals are not worse, so Rule A should come to MET)
and q = 0.30 is "worse" (it should not read MET). Stop: marginal s in {0, 0.10, 0.25}. s = 0.25
brackets our cache's 93 of 354 (26%) and s = 0.10 a universe kept clean. Coupling k = 1 (MCAR) or
k = 3 (MNAR: a LOSS three times as likely to stop as a WIN; the cache's 25% vs 7% halvings is about
3.5). p_late in {0.1, 0.3}. 300 worlds a cell. Read at the year's end, 2027-10-08.

**Invariants** (R24 in the script): I1, S4's wrong MET <= S3's + 0.02; I2, S4's false NOT_MET <= S2's
+ 0.02. Both hold BY CONSTRUCTION, because S4 reads through S2 and S3, so they are code checks, not
evidence. I3: S4 stuck UNMEASURED < S0's at q 0.50, s 0.10, k 1. I4 (healthy): at s = 0, S0, S2, S3
and S4 agree on every world. **Plant** `--plant-s4-voids` (S4 built as S2) must turn I1 RED, which
happens only if D1 below holds. Seeds: fixed 7331, fresh 20261117.

**Decision legs (the evidence), each read as the worst cell over its worlds:**
- **D1**, against S2: S2's wrong-MET rate exceeds S4's by more than 0.02 in some MNAR worse world.
- **D2**, against S3: S3's false NOT_MET rate exceeds S4's by more than 0.02 in some null world
  with stops.
- **D3**, against S0: S0's stuck UNMEASURED rate exceeds S4's by more than 0.02 in some null world
  with stops.
- **D4**, S4's own cost: its `STOPPED_SERIES` rate in the null worlds at s = 0.10. Above 0.5 it is
  material and is reported as the price of S4.
- S1 is reported, not legged: steps 1-2 already broke it on a definition, not on a rate.

**Decision rule.** If D1, D2 and D3 all hold on both seeds, S4 is recommended as the answer to
R-CL733-1, with D4 stated beside it. If any leg fails, the policy it compares against is not
dominated on these worlds. The recommendation then becomes a stated choice between S4 and that
policy for Hussain, with the failing leg's numbers. **A flip after the run is not allowed:** if the
legs disagree with step 3's recommendation, the result is written as a disagreement, never as a new
recommendation that "followed the simulation".

**Scenarios the research covers that the worlds must not miss:** lateness (p_late), a permanent
stop (s), a stop tied to the outcome (k = 3), an instrument leaving `PAIRS` (the same as a permanent
stop to the reader: an absent series is a short window). **Not covered, and said so:** a series that
stops and then REVIVES after its bound. S4's reading withdraws "stopped" on revival by construction,
so the only cost is a reading that changes later, which the worlds do not count.

## 5. Result (appended after the run; sections 1-4 were committed in 767b9a30 before it)

`scripts/mc_cl733_1_stopped_series.py`, records `artifacts/mc_cl733_1_stopped_series/run_2026-11-17.json`
(seed 7331) and `run_2026-11-17_seed20261117.json` (fresh seed 20261117). Run time about 3 s each.

**Gate:** I1-I4 GREEN on both seeds. Plant `--plant-s4-voids`: I1 RED (D1 falls to 0.0), as required.

**Decision legs (seed 7331 / 20261117):**
- **D1** holds, **narrowly**: S2's wrong MET exceeds S4's by **0.030 / 0.033** in the worst MNAR worse
  world (threshold 0.02). The VOID leak is real but small on these worlds.
- **D2** holds: S3's false NOT_MET exceeds S4's by **0.213 / 0.197** (at s = 0.25, MCAR, S3 calls a
  fair loop NOT_MET in 20-23% of worlds; S4 in 2-5%).
- **D3** holds: S0's stuck UNMEASURED exceeds S4's by **0.207 / 0.214**.
- **D4 material**: S4's UNMEASURED in the null worlds at s = 0.10 is **0.78 / 0.75**.

**By the pre-registered rule, S4 is the recommendation, with D4 stated beside it.** Step 3's
recommendation and the legs agree.

**S1 (burn at the horizon), reported:** it reads MET in 96-100% of null worlds, but also in **37-74%
of worse worlds with stops** (S0-S4: 0-9%). It reaches a verdict by discarding outcomes, and the MNAR
cells are where it is wrongest. Steps 1-2 broke it on a definition, and the run shows the price.

### The finding the legs do not carry: the bound does not free S1-7 under a steady flow of stops

D4's 0.78 is NOT S4's tipping point at work. Broken down by reason at q 0.50, s 0.10, k 1 (seed
7331): **S2 reads UNMEASURED `AWAITING_HORIZON` in 79% of worlds, and S4 in 80% (73% labelled
`STOPPED_SERIES`, 7% `AWAITING_HORIZON`)**. The cause is in the reader, not in the bound: with
proposals raised every week, at any reading date some stopped proposal is past its horizon but
still inside its H-day wait, and `rule_a_class` returns `AWAITING_HORIZON` while ANY due proposal is
unresolved (line 816). The bound moves the block; it does not remove it. MET in the null worlds at
s = 0.10: S0 1-2%, S2-S4 14-22%; at s = 0.25 every bounded policy reads MET in 1-3%.
- **The same clause bites with no stops at all:** at s = 0 a sweep that is one week late leaves a due
  proposal open, and S1-7 reads UNMEASURED in **10% (p_late 0.1) to 32% (p_late 0.3)** of null
  worlds at a random reading date. This is Rule A's reader as shipped, independent of R-CL733-1.
- **A labelling defect in the script, stated:** S4 reports `STOPPED_SERIES` whenever any stopped
  proposal exists, even when an in-wait proposal is the real blocker. The rates are right; the
  reason split is not. A built S4 must name each blocker by its own reason.
- **How much this matters on our own stores today:** little. 0 of the 10 `PAIRS` series has ever
  stopped (step 1), so s is near 0 for the live sweep, and only the lateness clause applies. The
  93 of 354 is the wider universe, which the regime sweep does not read.

**What this means for the ask, with no flip:** S4 stands as the answer to R-CL733-1 under the rule
committed before the run. **The run surfaced a candidate it did not test:** apply the tipping point to
EVERY unresolved due proposal (MET only if Rule A passes with each counted a LOSS; NOT_MET on the
observed alone; otherwise UNMEASURED naming them), with no bound at all. That would remove both the
stop block and the lateness block. It re-reads Rule A's ruled clause *"every proposal past its
horizon resolved"* (ledger 03c8f3b0) directly, so it is not adopted here. It is offered to Hussain as
its own four-step item, and it has NOT been break-tested.

**Agreement:** the code (a reader that blocks MET on any open due proposal), the ledger (Rule A as
ruled, and R-CL733-1's stated limit) and the research (no score without a materialised event;
stopped outcomes are not ignorable) agree that a stopped proposal must neither be burned nor
dropped, and that its worst case may withhold MET but should not assert NOT_MET. They DISAGREE on
one point: R-CL733-1's limit called a dead series "visible, not silent", which reads as harmless.
The run shows it is not harmless: the block it causes is structural under a steady flow of proposals,
and a bound alone does not end it.

## Dated addition, 2026-11-17 (session A4): the BUILD of S4 against the simulated S4

R-CL733-1 was RULED S4 by Hussain (ledger 0ba0a135). The build is in
`adaptive_apex/health/milestone_score.py`, `rule_a_class`. There are two places where it departs from the
script's S4. Both are deliberate, and each follows this note's own text:

- **Each blocker is named by its own reason.** This is the "labelling defect" stated above: "A built S4 must name
  each blocker by its own reason". If an in-wait proposal and a stopped one are both open, the build
  reads `AWAITING_HORIZON`, naming only the in-wait proposals. The script reads `STOPPED_SERIES`.
- **The floor counts observed outcomes only**, as the break-test of S4 says: "only an observed outcome
  counts towards it". The script's S3 leg resolves stopped proposals as LOSS rows, so its S4 could in
  principle reach the 5-occasion floor through stopped proposals. The build reads `BELOW_FLOOR` there.

**Agreement, measured** with `research/R-CL733-1-agree_s4.py` (it is kept under `research/`, so it is
no reader the F53 firewall scans). The command was `py -3.14 research/R-CL733-1-agree_s4.py 20261117 7331`, run from the
tree root. It ran the script's own worlds, 6,000 per seed, with `horizon_bars` written on each raised row:

| seed | worlds | state differs | reason differs (both UNMEASURED) |
|---|---|---|---|
| 20261117 | 6000 | **0** | 2983, all script `STOPPED_SERIES` vs build `AWAITING_HORIZON` |
| 7331 | 6000 | **0** | 2994, all script `STOPPED_SERIES` vs build `AWAITING_HORIZON` |

So the verdicts the pre-registered decision was taken on are unchanged: MET, NOT_MET and UNMEASURED agree
on every world. Only the reason label moves, and it moves in the direction this note asked for. The floor
corner never fired on these worlds; it is pinned by `tests/test_cl733_1_stopped_series.py`
`test_a_stopped_proposal_does_not_count_towards_the_floor`. One consequence for D4: most of S4's "78%
UNMEASURED" now reads `AWAITING_HORIZON` when the reasons are split by blocker. That matches the breakdown
above (S2 alone reads it in 79%).
