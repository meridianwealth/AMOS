# R-CL814-1 — the first tradable price for passes judged before R-CL476-1

F03-DATA-GATE-GATES-NOTHING, row CL-814, part (h) of the row (the T2 gate's
letter (h) went to the measured spread, f9ea175a). Session A2, worktree wt-A2,
2026-11-19. Four steps, one commit each (amos-assistant, 2026-11-19).

**Four-step: step 1 of 4**

## The question

Addendum 665 (2026-10-09), RULED *"yes"*: *"a strategy that passes at the
decision price but fails at the first price we could really have traded is
never passed on bars and never refused for it. It WAITS on finer data"*.

R-CL476-1 (addendum 1019, 2026-11-02), as `research/fill_convention.py` carries
it: *"The creation judge prices each decision at the fill its VENUE can give ...
New judgements only."*

Every admitted strategy was judged before R-CL476-1. 48 of 48 pool pass rows
carry no `fill_convention` plan (`scripts/measure_cl814_t2_data_gate.py`,
f9ea175a). The question for Hussain: do the legacy passes owe the first
tradable price before T2?

## STEP 1 — each option broken ALONE on the stores

Stores read (live tree, 2026-11-19):
* the forward pool, `data/tester/registry.jsonl`: 49 strategies;
* T2 status: 47 HOLDING_AT_T1 and 2 VOID; none has passed T2;
* CL-476's own live leg, `artifacts/mc_cl476_fill_convention/run.json`
  (`live_leg`, state RAN, 2026-11-02): every non-hold single-rule strategy
  frozen at T0, replayed under each convention its series can price, with
  `fill_convention.sensitivity`'s word.

**The pool, measured by kind:**

| Kind | n | CL-476 live leg word |
|---|---|---|
| buy_and_hold | 35 | not measured (the live leg skips buy-and-hold by design) |
| single rule | 13 | ROBUST (the worst executable convention moves the holdout Sharpe by less than 1 standard error) |
| single rule | 1 | SENSITIVE: **S-BG-7900**, *"moves the holdout Sharpe -6.25 standard errors"*, which is **VOID by ruling** (addendum 665 section 1) and out of the forward book |

**Options, each broken alone:**

* **O1, status quo:** R-CL476-1's "new judgements only", so legacy passes reach
  T2 without the first-tradable check.
  * On today's stores it lets through **no** strategy that the measurement flags:
    the one SENSITIVE pass is already void.
  * **Breaks on:** (i) it rests on a measurement 17 days old that nothing
    re-reads, so a re-cached series or a new legacy admission is unchecked;
    (ii) addendum 665's wording is "never passed on bars", and under O1 that
    wording binds only new judgements by default, never by a ruling. Today that
    is an R4(a) contradiction in scope between two rulings.
* **O2, hold every legacy pass at T2 until it is re-judged at its executable
  fill.**
  * **Breaks on:** no route re-judges a legacy pass.
    `fill_convention.bound_rejudges_due` covers only rows priced under the
    declared bound, so all 48 would be held with no way out.
  * That includes the 13 the store already measured ROBUST, and the 35
    buy-and-hold strategies, for which a decision-to-fill delay is a single
    entry, not a per-trade convention.
  * A hold that cannot lift is a refusal, which addendum 665 says (h) is not
    (*"never refused for it"*).
* **O3, hold only what the store says moves:** at T2, a legacy single-rule pass
  whose `sensitivity` word is SENSITIVE or UNMEASURED waits, reading WAITS ON
  FINER DATA. A ROBUST pass and a buy-and-hold proceed.
  * Today it holds **none** (13 ROBUST; the SENSITIVE one is void).
  * **Breaks on:** (i) SENSITIVE (a 1-standard-error move in Sharpe) is not
    the ruled criterion (a pass that FAILS at the first tradable price). The
    two can disagree, one way or the other, so a ROBUST pass could still flip
    from pass to fail near the bar. (ii) Its reading is 17 days old and has
    no re-read route.

**What step 1 settles:** on the stores as they stand, **the choice moves no
strategy**: O1 and O3 hold none and O2 holds 48. What the options differ on is
the FUTURE pass and the stale measurement. Step 3 refines on that, and step 2
reads the sources on what "the first tradable price" is owed.

Own measurement: derived from data, the three stores named above. This step runs
no simulation; it owes one at step 4.

**Four-step: step 2 of 4**

## STEP 2 — graded sources, full text, at each break

Read 2026-11-19 by a research leg (session A2's `research-leg` agent). Every
source below was read in FULL TEXT at the URL named. Dwork et al. was read to
the first 100k of 152k characters, and only text from that part is quoted.
The scale is addendum 411's: A = peer-reviewed and replicated, B = a
practitioner selling something (named), C = anecdote, E = worth
pre-registering. Two earlier notes cited source 1 from its abstract only
(`research/R-CL476-fill-convention.md` and
`research/R-CL479-equity-order-session.md`). It is read here in full and is
NOT carried over from them.

| # | Source (URL read) | Grade | Finding, verbatim, and where | Scope: what it does NOT cover |
|---|---|---|---|---|
| 1 | Lou, Polk & Skouras (2019), "A tug of war: overnight versus intraday expected returns", JFE 134:192-213. personal.lse.ac.uk/polk/research/TugOfWar.pdf | A (peer-reviewed; replicated in the paper on 9 non-US markets and on pre-1962 US data) | *"profits are either earned entirely overnight (for reversal and a variety of momentum strategies) or entirely intraday"* (abstract, p.192). Tables 2-3: momentum CAPM alpha 0.98%/month overnight vs -0.02% intraday; short-term reversal +0.93% overnight vs -1.05% intraday; time-series momentum on 22 index futures 1.40% overnight vs -0.10% intraday. The market itself (CRSP) splits 0.55% overnight vs 0.38% intraday (p.199). | US stocks 1993-2013, monthly value-weight long-short portfolios. Its "open" is the first-half-hour VWAP, not the opening print. It covers no single-asset daily rule, no buy-and-hold book, and no crypto (which trades 24/7 with no overnight gap; any crypto reading is inference). |
| 2 | Bajgrowicz & Scaillet (2012), "Technical trading revisited", JFE 106:473-491. bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Bajgrowicz_Scaillet.pdf | A | *"even in-sample, the performance is completely offset by the introduction of low transaction costs"* (abstract). 7,846 daily rules on the DJIA, 1897-2011: the in-sample edge is gone at one-way costs of 16/35/70 bps (Table 2), and the out-of-sample edge at under 5-35 bps (Table 5). | It prices close to close (s_{k,t-1}·y_t, §3.2), which is OUR legacy convention, and does NOT test an execution lag. It shows that daily rules are fragile to small frictions, not to fill timing. One index; no ETFs or crypto. |
| 3 | Board of Governors / OCC / FDIC, SR 26-2 (17 Apr 2026), which *"supersedes and replaces SR letter 11-7"* (cover letter, p.1). federalreserve.gov/supervisionreg/srletters/SR2602.pdf | Regulator guidance, outside A-C: authoritative, but not evidence. By its own text it *"does not set forth enforceable standards"* (p.2). | *"The timing, nature, and frequency of validation activities vary based on model purpose, model methodology, frequency and scope of model changes"* (§V, p.7). *"A model that no longer performs as expected may warrant overlays, adjustment, or redevelopment"* (p.9). Use before validation may need *"placing limits on model use or more closely monitoring its performance"* (p.8). | Banks over $30bn. Its definition of "model" EXCLUDES *"deterministic rule-based processes ... where there are no statistical, economic, or financial theories underpinning"* them (p.3). It says nothing explicit on grandfathering after a standard changes, so it is an ANALOGY here. SR 11-7 itself was not reachable (404) and is not quoted. |
| 4 | Dwork, Feldman, Hardt, Pitassi, Reingold & Roth, "Generalization in adaptive data analysis and holdout reuse" (the arXiv companion to Science 2015). ar5iv.labs.arxiv.org/html/1506.02629 | A | *"Reusing a holdout set adaptively multiple times can easily lead to overfitting to the holdout set itself."* (abstract) | Machine learning, not trading. It binds a re-judgement only where the result SELECTS or ADAPTS (a re-run that can change who survives). A pure re-pricing of a fixed rule is a non-adaptive query. |

**THE SOURCE THAT ARGUES THE OTHER WAY: source 4.** A blanket re-judgement of
the 48 on the same holdout is a second look. If it decides who survives, it
inflates false discovery, which argues against O2. Source 2 also uses the
close fill as the literature's standard convention. That makes the close a
convention, not evidence that it is acceptable.

**NOT USED (no full text this run; nothing is quoted from them):**
* Perold (1988), paywalled.
* Brock, Lakonishok & LeBaron (1992).
* Sullivan, Timmermann & White (1999).
* Harvey & Liu.
* PRA SS1/23: its PDF was fetched but not parsed.
* SR 11-7: 404, superseded by source 3.
* Novy-Marx & Velikov (2016): not fetched this run.

**What the sources say at each break of step 1:**

* **O1's break (i), a stale measurement with no re-read:** source 3's
  validation is *"frequency and scope of model changes"* driven. A re-cached
  series is a change in the data a rule is judged on. The guidance supports a
  re-read triggered by a change; it does not support a blanket one.
* **O1's break (ii), the R4(a) scope contradiction between addendum 665 and
  R-CL476-1:** no source settles a ruling's scope; this stays Hussain's.
  Source 1 shows the contradiction is not academic. For reversal-type rules
  the whole return sits in the gap a next-open fill gives up, so "never passed
  on bars" can bind in practice.
* **O2's break (a hold with no route out, all 48 alike):** source 1 says the
  fill-timing effect is FAMILY-specific. Buy-and-hold carries only the
  market's overnight/intraday split, with no gap traded per rule. Source 4
  says a blanket re-judge is a reused-holdout look. Both bear AGAINST
  treating the 35 buy-and-hold strategies like the 13 rules.
* **O3's break (i), SENSITIVE (1 SE) is not the ruled criterion
  (pass flips to fail):** sources 1 and 2 together say that a daily rule's
  edge can be small enough to sit inside one friction. A ROBUST reading (a
  move under 1 SE) can still flip a pass that sits within 1 SE of the bar.
  This break is REAL and the sources sharpen it. The criterion should be the
  ruled one: does the pass survive at the executable fill? The SE word is not
  that test.
* **O3's break (ii), a 17-day-old reading:** source 3's change-driven
  revalidation applies, as for O1 (i).

**THE GAP THE SOURCES LEAVE (grade E):** none of the four measures a one-day
lag on daily single-asset rules, ETFs or crypto. Our own CL-476 live leg is
the only measurement in scope. Step 4 pre-registers the experiment. On the
13 legacy single-rule passes, it applies the RULED criterion (each pass
re-judged at its executable fill, pass or fail at the same bar), not the SE
word. The 35 buy-and-hold passes are priced once at their entry, the one
place the convention touches them.

**Four-step: step 3a of 4 (an option added while refining, broken alone on the stores before step 3)**

## STEP 3a — O4, found while refining, and broken on the stores

**Where O4 comes from.** It is a ruled precedent, not a new idea. R-CL520-1 was
RULED by Hussain (ledger, dated note under addendum 1148, 2026-11-11): *"the
one-time re-check when a derived delay bound replaces the a-priori one stays
RETIRE-ONLY, as built"*. Addendum 1148 adds that *"a re-score under a figure
fixed in code beforehand adds no model to N (Bailey and López de Prado;
White)"*, with *"the re-check counted in the KC4 pool and as the row's second
look"*.

**O4: a one-time re-check, used only to hold.** Each legacy SINGLE-RULE pass
is re-judged ONCE through the loop's own full path: G1 doors, KC1, KC4 SPA,
G2 and G3, with parameters frozen at T0 and the executable convention fixed in
code beforehand (the worst one its series can price). The re-check is counted
in the KC4 pool as the row's second look. A pass that FAILS the re-check waits
at T2, with WAITS ON FINER DATA (addendum 665: *"never passed on bars and
never refused for it"*). A pass that holds proceeds. A buy-and-hold pass
proceeds with no re-check, because the convention touches only its single
entry. The re-check is re-owed only when the series it stood on changes
(`series/fingerprint.py`), never on a calendar.

**The stores, read 2026-11-19 (`artifacts/mc_cl476_fill_convention/run.json`
`live_leg.passes`, joined to `data/loop_state/bg_passes.jsonl` by
strategy_id).** There are 14 legacy single-rule passes. Every one has
judged_under same_close and the holdout_note *"background sweep; holdout read
once, here"*:

| strategy | instrument | family | word | worst move (SE) | KC4 SPA p | effective trials |
|---|---|---|---|---|---|---|
| S-BG-0238 | AMD.US | breakout | ROBUST | next_open -0.27 | 0.0061 | 2 |
| S-BG-0239 | AMD.US | ma_cross | ROBUST | next_open -0.04 | 0.0091 | 2 |
| S-BG-8878 | ABBN.SW | ma_cross | ROBUST | next_close -0.11 | 0.0322 | 2 |
| S-BG-7669 | CHFSGD.FOREX | stretch_reversion | ROBUST | next_open 0.00 | 0.0467 | 5 |
| S-BG-7685 | CHFZAR.FOREX | stretch_reversion | ROBUST | next_open 0.00 | 0.0009 | 2 |
| S-BG-7900 | MXNZAR.FOREX | stretch_reversion | SENSITIVE (VOID) | next_close -6.25 | 0.0 | 2 |
| S-BG-7903 | MXNZAR.FOREX | stoch_rsi | ROBUST | next_close -0.63 | 0.0003 | 2 |
| S-BG-10385 | 009150.KO | breakout | ROBUST | next_close -0.23 | 0.0459 | 2 |
| S-BG-10696 | AIQUY.US | divergence | ROBUST | next_close +0.17 | 0.0002 | 2 |
| S-BG-10924 | ATEYY.US | macd | ROBUST | next_open +0.89 | 0.0474 | 2 |
| S-BG-11265 | CHRW.US | rsi_reversion | ROBUST | next_close +0.12 | 0.0009 | 2 |
| S-BG-12567 | DPLM.LSE | ma_crossover | ROBUST | next_close -0.15 | 0.001 | 2 |
| S-BG-14325 | MCK.US | stoch_rsi | ROBUST | next_close +0.71 | 0.0412 | 2 |
| S-BG-15164 | PSO.US | stretch_reversion | ROBUST | next_close -0.90 | 0.0337 | 4 |

**What this measurement adds to step 1 (derived from data, the two stores
named):** O3's break (i) is no longer only argued. **Six of the 13 ROBUST
passes have a KC4 SPA p between 0.032 and 0.047, against the 0.05 bar.**
S-BG-15164 moves -0.90 SE at p = 0.0337. A ROBUST word does not say whether a
pass survives, and step 2's sources 1 and 2 say why it cannot.

**O4, broken alone:**
* **(a) No route exists today.** `fill_convention.bound_rejudges_due` covers
  bound-priced rows only. `scripts/counterfactual_cost_rejudge.py` re-judges
  crypto cells at a COST, not under a convention. A convention re-check is
  therefore a BUILD, reusing the loop's own judge as that script does (scratch
  trial pools, never the counted ledger, except the one counted second look
  R-CL520-1 rules).
* **(b) It re-opens a settled ruling's SCOPE.** R-CL476-1's "new judgements
  only" would gain one retire-only exception. That is the question Hussain is
  asked; it is not resolved here.
* **(c) Reused holdout.** Each pass row says *"holdout read once, here"*. O4
  is a second read. It is one-sided: it can only hold a pass, never create one.
  That is the shape R-CL520-1 ruled admissible, and step 2's source 4 binds a
  look that can SELECT. A hold-only look cannot add a false pass; it can only
  hold a true one wrongly. Step 4 measures that cost.
* **(d) Small N.** 13 re-checks, one each. N per cell is the single strategy,
  so no pooled statistic is formed.
* **(e) Uncounted trials.** Each re-check is counted in the KC4 pool as the
  row's second look. This moves the SPA bar for LATER judgements by 13 trials
  out of a pool of thousands. The size of that shift is a step-4 reading.
* **(f) Cost differences.** None. The convention moves; the registry cost does
  not.
* **(g) Duplication.** It reuses the judge and the convention pricer
  (`fill_convention`) and duplicates neither.
* **(h) The way out of the wait.** A held daily pass waits on finer data: its
  hourly leg (`close_plus_latency`, *"priced only in the hourly leg"*) or a
  measured delay. Unlike O2, the hold has a named route out. Where no hourly
  cache exists for the instrument, the hold stands until one does. That is a
  wait with a named input, not a refusal.

**Today's stores do not settle O4's outcome.** Whether any of the six near-bar
passes FAILS the full judgement at its executable fill is unknown until the
re-check runs. That reading is step 4's, pre-registered.

**Four-step: step 3 of 4**

## STEP 3 — refine, and the recommendation (stated BEFORE the pre-registration)

**RECOMMENDATION: O4 for the 13 legacy single-rule passes, and O1 for the 35
buy-and-hold passes.** In detail:
* Each of the 13 live legacy single-rule passes is re-checked once under the
  loop's own full judgement path, at the worst executable convention its
  series can price, fixed in code beforehand.
* The re-check can only HOLD, never create a pass. It is counted in the KC4
  pool as the row's second look.
* A pass that fails the re-check waits at T2, with WAITS ON FINER DATA, until
  its hourly leg or a measured delay prices it.
* The re-check is re-owed only when its series fingerprint changes.
* Buy-and-hold proceeds on R-CL476-1 as it stands.

**Why, from steps 1, 2 and 3a:**
1. **O3 is ruled out on the store.** Its SE word is not addendum 665's
   criterion (*"passes at the decision price but fails at the first price we
   could really have traded"*). Six of its 13 ROBUST passes sit at KC4 p
   between 0.032 and 0.047 against a 0.05 bar (step 3a), so a move under 1 SE
   can flip them. Source 2 (Bajgrowicz & Scaillet, A) says small frictions
   erase daily-rule edges.
2. **O2 is ruled out.** It has no route out, and a hold that cannot lift is
   the refusal addendum 665 forbids. Source 1 (Lou, Polk & Skouras, A) says
   fill timing is family-specific, so holding the 35 buy-and-hold passes with
   the 13 rules is not grounded. Source 4 (Dwork et al., A) says a blanket
   re-judge that SELECTS reuses the holdout.
3. **O1 is ruled out for the rules.** It leaves addendum 665 unapplied to 13
   passes, six of them near the bar, on a measurement 17 days old with no
   re-read. For buy-and-hold, O1 is right: the convention touches one entry,
   and no source or store says it moves a buy-and-hold verdict.
4. **O4 is the shape Hussain already ruled** for the delay bound (R-CL520-1):
   retire-only, a figure fixed beforehand, the second look counted. Source 3
   (SR 26-2, an analogy) supports change-driven revalidation over a calendar
   one.

**What the recommendation costs, stated now so step 4 can measure it:**
* A hold-only look can wrongly HOLD a true pass: a false hold, which delays
  it; it never refuses one.
* Each re-check is one more trial in the KC4 pool.
* A convention re-check route has to be BUILT (step 3a (a)).

**What remains Hussain's (drill step 6: a decision path, and a ruling's
scope):** whether R-CL476-1's "new judgements only" gains this one
retire-only exception.

**The question for step 4 (to be pre-registered):** in worlds planted like
our 13, with true passes, false passes and near-bar passes at our measured p
values, how often does O4 hold a false pass that O1 lets through, and how
often does it wrongly hold a true one? Each is compared with O1 and O3 on
fixed seeds and on fresh seeds. The scenarios the research covered (a
family-specific timing effect, a friction-fragile daily rule, a reused
holdout) must each be a world.

**Four-step: step 4 of 4 — PRE-REGISTRATION, committed before any code is written or run**

## STEP 4 — pre-registration

**The gate:** `scripts/mc_cl814_first_tradable.py`. It is committed ALONE,
after this pre-registration and before any scored run; its blob is pinned in
the results commit. It prints to stdout only and writes no file.

**THE WORLD (grade E: a proxy, not the judge).**
* One row is one legacy single-rule candidate with T = 2,256 holdout bars
  (S-BG-0238's count, `live_leg`).
* Per-bar returns at the decision close: r_t = mu0 + sigma * e_t.
* At the executable fill: r'_t = mu0 * (1 - k) + sigma * (sqrt(w) * e_t + sqrt(1 - w) * z_t).
  e_t is SHARED (the holdout is reused); z_t is the part of the bar return
  that depends on when the fill lands.
* The values of w are {0.3, 0.6, 0.9}.
* **The legacy pass (the selection, so the winner's curse is in the world):**
  the row's decision-close t-stat exceeds T_PASS = 1.645, a one-sided 5%
  proxy for the KC4 SPA bar of p < 0.05. Only passing rows go on.
* **The candidate mix:** half nulls (mu0 = 0) and half edges. An edge's
  decision-close t is drawn as N(2.5, 1), so that it is near the bar, as six
  of ours are.
* **THE TRUTH:** a row is GOOD if its executable edge mu0 * (1 - k) > 0, and
  BAD otherwise. That is addendum 665's criterion in population form.
* **Families (each a scenario a step-2 source covered):**
  * **GAP** (source 1, reversal-type): k ~ U(0.6, 1.6), so the edge shrinks,
    vanishes or reverses at the next fill.
  * **TREND** (source 1, momentum-type over days): k ~ U(0, 0.3).
  * **NONE** (the GREEN twin): k = 0.
  * **FRAGILE** (source 2): the GAP family with the edge drawn smaller,
    t ~ N(1.9, 0.5).

**THE POLICIES.**
* **O1:** promote every legacy pass.
* **O3:** hold a pass whose shift (t_exec - t_same) is below -1, i.e.
  SENSITIVE beyond 1 SE.
* **O4:** hold a pass whose executable t_exec is at or below T_PASS (the
  re-check fails), and promote the rest.
* **O2:** hold all. It is reported, not scored, since it holds everything by
  construction.

**THE MEASURES**, per family and per w, each as a Wilson 95% CI over rows:
* BAD-PROMOTED = the share of BAD passes promoted.
* FALSE-HOLD = the share of GOOD passes held.

**CRITERIA (chosen a priori, the reasoning stated):**
* **C1 (the point of O4):** in GAP and in FRAGILE, at every w, O4's
  BAD-PROMOTED is below O1's, and the two-proportion 95% CI of the difference
  excludes 0. Why: a BAD pass promoted reaches live money, which is the
  defect addendum 665 names.
* **C2 (O4 against the SE word):** in GAP and in FRAGILE, at every w, O4's
  BAD-PROMOTED is at or below O3's, with the upper CI of (O4 - O3) at most
  0.02. Why: step 3 claims the SE word is the weaker test, and this checks it.
* **C3 (O4's cost):** at w >= 0.6, O4's FALSE-HOLD upper CI is at most 0.25
  in every family. At w = 0.3 it is reported only. Why, chosen a priori: a
  hold DELAYS and never refuses (addendum 665's wait), so up to one true pass
  in four delayed is tolerable. w = 0.3 means a fill-dependent part of 70%,
  more than the daily bars we hold carry. That is a reading, not a measured
  figure, so it is reported, not gated.
* **C4 (the GREEN twin):** in NONE, at every w, O4's BAD-PROMOTED and O1's
  BAD-PROMOTED agree within CI. This is the null side: with no timing effect,
  O4 adds nothing bad.
* **THE TRIAL COUNT, arithmetic and not simulated:** adding 13 to a KC4 pool
  of 235,113 rows (`data/trials/kc4_pool.jsonl`, 2026-11-19) scales the
  expected maximum Sharpe by `pool_deflation.expected_bar_change(235113,
  235126)`, which is about 1.000002. It is negligible and recorded in the
  results.

**R24.**
* RED plant: GAP at w = 0.6. O1's BAD-PROMOTED must be at least 0.25, or the
  world plants no defect and the run is void.
* GREEN twin: NONE at w = 0.6, on the same path (`simulate()`).
* Fixed seeds: 814, 1019 and 20261119. A fresh seed comes from `--seed`, and
  its verdict must match the fixed seeds'.
* Rows: 20,000 candidates per (family, w, seed).

**DECISION RULE.** If C1, C2, C3 and C4 all hold on the fixed seeds and on a
fresh one, step 3's recommendation stands and goes to Hussain as the ask. If
C1 or C2 fails, that is the finding: the recommendation is withdrawn and the
note says why. If only C3 fails, O4 goes to Hussain with its false-hold cost
stated as measured. No criterion, threshold or world is changed after the
first run.

**Four-step: step 4 of 4 — RESULTS (the gate as committed in 05a32934, blob 27645477b83552bb1e6ad8b68862cf06dbd636ab, unchanged)**

## STEP 4 — results

The gate was run 2026-11-19 on the fixed seeds (814, 1019, 20261119; 20,000
candidates per cell per seed) and on one fresh seed (77031). **Both give the
same verdict: C1 PASS, C2 PASS, C3 FAIL, C4 FAIL. The RED plant is planted**
(GAP at w = 0.6: O1's BAD-PROMOTED is 1.0000).

The O4 rows, fixed seeds, rate [Wilson 95%]:

| family, w | O4 BAD-PROMOTED | O4 FALSE-HOLD | O1 BAD-PROMOTED | O3 BAD-PROMOTED |
|---|---|---|---|---|
| GAP, 0.3 / 0.6 / 0.9 | 0.042 / 0.070 / 0.096 | 0.820 / 0.806 / 0.797 | 1.000 | 0.100 at w=0.6 |
| FRAGILE, 0.3 / 0.6 / 0.9 | 0.058 / 0.084 / 0.122 | 0.835 / 0.821 / 0.815 | 1.000 | 0.118 at w=0.6 |
| TREND, 0.3 / 0.6 / 0.9 | 0.246 / 0.451 / 0.737 | 0.209 / 0.176 / 0.138 | 1.000 | 0.787 at w=0.6 |
| NONE, 0.3 / 0.6 / 0.9 | 0.292 / 0.472 / 0.747 | 0.122 / 0.088 / 0.039 | 1.000 | 0.798 at w=0.6 |

* **C1 PASS.** In GAP and FRAGILE, at every w, O4 promotes far fewer BAD
  passes than O1: O4 - O1 = -0.93 [-0.934, -0.926] in GAP at w = 0.6, and
  every CI excludes 0.
* **C2 PASS.** O4's BAD-PROMOTED is at or below O3's in every GAP and FRAGILE
  cell, e.g. O4 - O3 = -0.030 [-0.036, -0.023] in GAP at w = 0.6. The SE word
  lets through more bad passes than the re-check does.
* **C3 FAIL.** O4's FALSE-HOLD is about 0.80 in GAP and in FRAGILE at every w,
  against a bar of at most 0.25. In TREND (0.176 and 0.138) and NONE (0.088
  and 0.039) at w >= 0.6 it is within the bar.
  * **What the FAIL measures:** the pre-registered truth is GOOD when the
    executable edge is above 0. In GAP, most GOOD rows are edges cut by 60-99%
    by the fill: positive, but far below the bar.
  * O4 holds them. They are exactly addendum 665's case, *"passes at the
    decision price but fails at the first price we could really have traded"*,
    which 665 says WAITS.
  * The pre-registered truth is therefore stricter than the ruled criterion,
    and C3 counts some of 665's own waits as false holds. **This is recorded
    as a reading. C3 is not re-scored and its truth is not changed** (R3:
    nothing about the check is changed to accommodate the result).
* **C4 FAIL, in the benign direction.** In NONE, O4's BAD-PROMOTED is BELOW
  O1's, not equal to it: -0.53 [-0.553, -0.504] at w = 0.6. The re-check
  holds null passes that the legacy look let through (a second look at
  partly fresh noise).
  * My criterion was written two-sided ("agree within CI"), where the claim it
    guards is one-sided ("O4 adds nothing bad"). That is a pre-registration
    defect of mine, named here, and the criterion is not re-written.
  * Read one-sided, O4 is no worse than O1 in NONE.
* **THE TRIAL COUNT:** expected_bar_change(235113, 235126) = 1.0000022. It is
  negligible.

**BY THE DECISION RULE.**
* C1 and C2 hold, so step 3's recommendation is NOT withdrawn.
* C3 fails, so O4 goes to Hussain with its false-hold cost stated as measured:
  in a reversal-type world, about 4 in 5 of the passes whose edge survives
  only in part are held. Each is held until its hourly leg or a measured delay
  prices it, never refused.
* C4's fail is not a case the rule names, so it goes to Hussain as measured,
  with my criterion defect named.

**What the result means for our 13:**
* O4 holds those whose re-check fails, plausibly some of the six near-bar
  passes (step 3a).
* It promotes the rest, and holds none of the 35 buy-and-hold passes.
* Where a reversal-type rule's edge mostly lives in the gap, O4 holds it, and
  that hold is 665's wait.

**LEARN (drill step 23):** the twin's criterion was mis-specified as two-sided,
which is a step-13 judgement error. The lesson: a twin's criterion names the
direction it guards.

*Dated note, 2026-11-20 (A2), a form gap corrected.* These results did not write the commit of the pre-registration they answer. It is **bf219c52** (the section "STEP 4 — pre-registration" above). The gate, `scripts/mc_cl814_first_tradable.py`, was committed alone after it at 05a32934, and these results at c2f2085b. Checked 2026-11-20 with `git log` on this note and on the gate. `tools/ask_readiness.py` read *"C1: the results (c2f2085b) cite no pre-registration commit"* before this note. Nothing in the results changes.

## RULED, and the build plan (for the session that builds it)

**R-CL814-1 RULED (A) by Hussain, verbatim "A"** (ledger note fbdf37fe, under
addendum 1348, 2026-11-19). It carries this note's C3 cost and the named C4
defect. `tools/record_ruling.py` REFUSES CL-814 (*"addendum 1348's RULINGS
line does not rule CL-814 (segments: none)"*). As with CL-850, the fold turn's
vault Status cell cites fbdf37fe.

**What must be built, as ruled:**
* once only;
* hold-only;
* through the loop's own full judge, at the worst executable convention fixed
  in code;
* counted as the row's second look in the KC4 pool;
* a failing pass waits at T2 with WAITS ON FINER DATA;
* re-owed only on a change in the series fingerprint.

**The seams found (2026-11-19, read in this tree, 81b88df9 and later):**
1. **WHO is due:** the live legacy single-rule passes.
   * Source: `bg_passes.jsonl` rows whose `fill_convention.judged_convention_of`
     is not a recorded executable plan, joined to `forward_registry.read(...).live`.
   * Buy-and-hold is excluded (the ruling's O1 half).
   * The function sits beside `fill_convention.bound_rejudges_due` (the
     R-CL517-2 (iv) shape), e.g. `legacy_rechecks_due(rows, done)`, where
     `done` is the re-check store.
2. **THE RE-JUDGE:** `scripts/counterfactual_cost_rejudge.py` already runs the
   loop's own full path, sandboxed (`loop_sandbox.redirect_loop_paths`,
   `write_fence`, scratch trial pools; `_one_cell_judged`). The re-check
   reuses that path with the cost unchanged and the fill PLAN fixed to the
   worst executable convention (`fill_convention.plan_fills` /
   `judged_record(..., plan=)`).
   * "Worst" means the lowest holdout Sharpe among the conventions the series
     can price: the CL-476 live leg's readings, recomputed, not read from the
     17-day-old artifact.
   * Parameters come FROZEN from `data/tester/t0_frozen.jsonl` (`params`),
     never re-fitted.
3. **THE COUNTED LOOK:** exactly one KC4 pool row per re-check, written as
   R-CL520-1 (3) writes its re-check ("counted in the KC4 pool and as the
   row's second look"). Find that writer in the CL-520 build before writing a
   new one (S3).
4. **THE RECORD:** an append-only re-check store under `data/tester/`, written
   kill-safe (F98, `durable_replace` / locked append). Each row carries
   strategy_id, the convention, the verdict (HOLDS / WAITS), the series
   fingerprint it stood on (`series/fingerprint.py`), the gate blob and the
   date.
5. **T2:** a new wait reason in the shape of `_delay_wait_reason`, read in
   `scripts/t2_live_run.py` and passed to `t2_promotion_gate` as a new
   condition (i), INSERTIONS only, as (h) was. A pass whose newest re-check
   reads WAITS refuses with WAITS ON FINER DATA. One that is due but not yet
   re-checked also waits, since a missing reading is never a pass.
6. **THE TRIGGER:** a re-check is due again only when
   `fingerprint.verdict_for_row` says the series moved from the fingerprint
   the last re-check stood on. There is no calendar trigger.
7. **THE WAY OUT:** a WAITS row lifts only when its hourly leg prices it
   (`close_plus_latency` on the 1h cache) or a measured delay exists. That is
   the existing `delay_wait_reason` route. Reuse it; do not build a new one.

**Drill, step 6:** this is a decision-path change and it is RULED (fbdf37fe),
so it is not parked. Plants owed:
* RED: a legacy pass whose re-check fails still reaches the T2 gate's pass.
* GREEN twin: one whose re-check holds is unchanged.
* Also: a buy-and-hold pass is never re-checked, and a second re-check
  without a fingerprint change is refused.

## BUILD, and R-CL814-2 (provisional): the judge the legacy rows allow, measured (A2, 2026-11-19)

**Built and landed as d4fa5470.** These are listed in the commit's own message: `adaptive_apex/research/convention_recheck.py`, `scripts/run_convention_recheck.py`, the T2 gate's condition (i) `first_tradable_wait_reason`, and `tests/test_cl814_convention_recheck.py` (19 collected, 19 passed). The 12 live legacy single-rule passes now wait at T2 until re-checked. S-BG-7903 has been VOID since step 1, which is why there are 12, not 13. **The counted `--run` has NOT been run.**

**The finding that made seam 2 unbuildable as written (measured on the live `bg_passes.jsonl`):** all 13 legacy pass rows carry no `data` block (no F29 consumed identity), no `cost`, no `judged_object` and no `f28`. CL-520's route re-judges on exactly those, so it cannot run on these rows. The re-check is therefore the loop's own `judge_survivor` in its LEGACY configuration (PROVISIONAL R-CL814-2):
* the candidate object at the params frozen at T0;
* `fold_select=None` and `order_charge=None`;
* the series and registry cost as prepared today;
* the plan fixed before the look (`convention_recheck.worst_convention`);
* counted as the R-CL520-1 second look (a spawn in the live KC4 pool, `BOUND_REJUDGE` kind).

**THE BREAK-TEST (derived from data: an UNCOUNTED dry run on a scratch copy of `data/trials/kc4_pool.jsonl` and scratch stores, with the live tree's loop code; the harness lives only in the session scratchpad).** All 12 were run twice: at the plan as built (EXEC) and at the decision close (SAME), through the same judge on the same day.

| strategy | SAME (today's judge) | EXEC (as built) | KC4 p SAME / EXEC | holdout bar Sharpe SAME / EXEC |
|---|---|---|---|---|
| S-BG-0238 | FAIL | FAIL (next_open) | 0.0134 / 0.0175 | 0.0569 / 0.0526 |
| S-BG-0239 | FAIL | FAIL (next_open) | 0.0122 / 0.0517 | 0.0372 / 0.0399 |
| S-BG-7669 | FAIL | FAIL (next_close) | 0.0607 / 0.0614 | 0.0178 / -0.0040 |
| **S-BG-7685** | **PASS** | **FAIL** (next_close) | 0.0011 / 0.0200 | 0.0579 / 0.0548 |
| S-BG-8878 | FAIL | FAIL (next_close) | 0.0545 / 0.0827 | 0.0352 / 0.0269 |
| S-BG-10385 | FAIL | FAIL (next_close) | 0.0734 / 0.0936 | 0.0470 / 0.0418 |
| **S-BG-10696** | **PASS** | **FAIL** (next_close) | 0.0001 / 0.0002 | 0.0434 / 0.0481 |
| S-BG-10924 | FAIL | FAIL (next_open) | 0.1686 / 0.3712 | 0.0149 / 0.0442 |
| S-BG-11265 | PASS | PASS (next_open) | 0.0008 / 0.0011 | 0.0446 / 0.0475 |
| S-BG-12567 | FAIL | FAIL (next_close) | 0.0092 / 0.0020 | 0.0335 / 0.0311 |
| S-BG-14325 | FAIL | FAIL (next_open) | 0.0818 / 0.1225 | 0.0606 / 0.0627 |
| S-BG-15164 | FAIL | FAIL (next_close) | 0.0621 / 0.0703 | 0.0387 / 0.0162 |

(The Sharpe columns are the judged row's `fill_convention` readings. In the SAME arm the EXEC column is the twin's next close.)

**What it shows:**
* **As built, the re-check holds 11 of 12, and 9 of those 11 fail TODAY'S judge at the decision close itself.** Every row reads effective_trials 16,720 to 16,726, against 2 to 5 on its legacy row. The failing doors include sample_sufficiency, cost_speed_limit, kc1, kc2 and kc3, all added or changed since August and September.
* Those 9 holds are not addendum 665's case (*"passes at the decision price but fails at the first price we could really have traded"*). They wait for reasons the fill does not cause, and the only route out is a moved series. That is close to O2, which step 3 ruled out as a refusal 665 forbids.
* **Only 2 of 12 are 665's case:** S-BG-7685 and S-BG-10696 pass at the decision close and fail at the executable fill under the same judge. One (S-BG-11265) passes both. S-BG-10696 fails on its doors, not on KC4: p is 0.0002 at the fill.

**RECOMMENDATION (for the assistant, provisional R-CL814-2):** the ATTRIBUTABLE PAIR.
* Each legacy pass is judged twice, through the same legacy-configured judge on the same day: at the decision close and at the worst executable convention. Both are counted, so 24 trials join a pool of 235,113; expected_bar_change is negligible, as step 4 computed for 13.
* It WAITS only when the decision close PASSES and the fill FAILS.
* A pass that fails both is the judge's drift, not the fill. R-CL814-1 leaves it to the existing gates, as O1 does.
* On today's stores this holds 2 (S-BG-7685, S-BG-10696).

Its breaks:
* (i) Two reads of the same holdout. They are hold-only, so neither can create a pass.
* (ii) It is not the "one look" the ruling's text says. That is why it goes to the assistant and is not self-applied.
* (iii) A drift that fails both arms leaves 665 unchecked for that pass, until a judge that passes it at the decision close exists.

The alternative is to run as built (holds 11), named above.
