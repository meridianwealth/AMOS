# R-CL286 — the ruled trigger "the account reports the entitlement" has no reader (F85 / CL-286, CL-797, CL-741 fold)

Session A14, worktree wt-A14, 2026-12-02. Hand F85-US-REALTIME-ENTITLEMENT, batch B-2026-12-02b (Hussain,
2026-12-02: *"all 14 with the four research ones built provisionally"*). Read first, not redone:
`research/R-F85-entitlement-and-what-waits-on-it.md` (A9, sections 1 to 18) and `research/R-F85-drift-statistic.md` (A7).

## 1. Route (R4)

**The claim, with its file and quote.** Ledger addendum 1045 (R-CL286-1, RULED, *"yes"*), clause (i): *"the estate
does nothing until the account reports the entitlement"*; clause (ii): *"once the entitlement reads live, the session
handed F85 runs the pre-registered comparison"*. Nothing in the estate reads whether it has. A9's station 1
(`research/R-F85-entitlement-and-what-waits-on-it.md` section 1): *"the ruled trigger has no detector: the day the feed
goes live is known only if a person runs the sampler on a US name during the session."*

- Step 1 (our own data): the quote store `data/health/ibkr_quote_spreads.jsonl` (live tree, read only) last written
  2026-10-20; no US row after the ruling of 2026-11-03.
- Step 2 (the failing thing's own docstring): `scripts/ibkr_quote_spread.py` *"the operator runs it"*, *"the script still
  samples whenever it is run"*: a hand-run research act, never scheduled.
- Step 3 (provenance and its scope): the field that decides is IBKR field 6509, *"The FIRST character is the grade:
  R realtime · D delayed"* (`scripts/ibkr_quote_spread.py`). Only the sampler requests it.
- Step 4 (who consumes): nobody consumes a grade outside the sampler; `execution/quote_coverage.measured_spreads` reads
  the sampler's `counted` field.
- Step 5 (the store of what happened): the session record (section 5) shows the gateway AUTHENTICATED through a full US
  regular session on 2026-11-30 with no US quote read.
- Step 6 (the ledger): 1045 rules the act and the trigger, and places the detection with nobody.

**Answered at step 5.** Clause (c) applies to the row's own premise: *"no US quote can ever be COUNTED"* was true of the
2026-09-30 counting rule and is no longer the code. CL-287 (2026-11-13) counts a two-sided DELAYED in-session sample
(`spread_estimate.quote_session`); *"the realtime statistic stays realtime-only"*. So a delayed US spread can now be
counted the next time anyone samples. What still needs the entitlement is 1045 (ii)'s comparison (delayed against
realtime on the same instants), and that is what has no trigger.

## 2. Check what exists (S3, S4)

`tools/capability_inventory.py --check entitlement`: `prospecting/availability_verdict.py` (a data vendor's plan
refusal), `runtime/broker_bars.py` (bars), `scripts/mc_cl741_undeclared_statistic.py` (a gate). `--check 6509`:
`execution/quote_windows.py` (docstring), `scripts/mc_cl287_quote_session_count.py`. `--check market_data_grade`:
nothing. `grep -rln ibkr_quote_spread` over `scripts/*loop*`, `scripts/run_*` and `config/`: nothing; no standing loop
runs the sampler. `execution/quote_coverage.py` names IBKR `AWAITING_LOGIN` and reads `counted`; it never reads a
grade. The session reader `connectors/ibkr_session.py` reads `/iserver/auth/status` only. **No module reads the
entitlement.** Reused here: `spread_estimate.quote_session` (the session half of the counting rule) and
`ibkr_adapter.normalize_quote`, unchanged.

## 3. Differential (step 4)

- **G1: no READER.** The facts are in a store and nothing interprets them. Evidence for: no module reads a grade.
  Evidence against as the whole gap: the store holds no US row after 2026-10-20, so a reader alone would say "no
  sample since 2026-10-20" forever. It would turn a check green and close nothing.
- **G2: no PROBE.** Nothing asks the venue for a US grade while the gateway can answer. Evidence for: the session record
  reads AUTHENTICATED 2026-11-30 15:17Z to 2026-12-01 00:33Z, covering the whole US regular session of 2026-11-30, and
  no US quote was read (section 5).
- **G3: the act not done.** The feed may simply not be enabled. True or false, G3 is Hussain's act and not a code gap.
  G2 is what would tell him which.

**Separating evidence:** the authenticated session of 2026-11-30 is the case G1 alone cannot catch and G2 does.
The gap is G2 with G1 as its consumer.

## 4. Gap (R3)

**Missing:** a standing read of the US quote grade while the gateway is readable, and a reader that says when
1045's trigger has fired. **Today, in its absence:** the trigger is noticed only if a person runs the sampler by hand
during a US session. The feed could go live and the 1045 (ii) comparison stay unowed with nothing saying so, and the
four US paper strategies keep standing on the delayed 2026-09-30 point.

**What the mechanism does that no check requires:** it reads the grade on every authenticated US trading day, so a
lapse (realtime read once, delayed later) is recorded as well as an arrival. It keeps its record apart from the
sampler's store, so a three-snapshot probe can never become a measured spread under the T2 gate (`quote_coverage`
condition (h)).

## 5. Measured on our stores

Derived from data, live tree read only, 2026-12-02 (scratch `m286.py`):
- `data/health/ibkr_quote_spreads.jsonl`: 21 rows. Every US row (AMD, CHRW, AIQUY, ATEYY on 2026-09-30; AMD and SPY on
  2026-10-20) is graded `delayed` or `not reported`, counted 0 under the rule of the day. The FX rows (CHFZAR,
  EURUSD) read `realtime`. SPY.US resolved to conid 756733 by secdef search (STK, ARCA) on 2026-10-20.
- `data/forward/ibkr_session.jsonl`: 326 rows, 2026-11-19T09:59Z to 2026-12-02T16:55Z. States: GATEWAY_DOWN 276,
  NOT_AUTHENTICATED 38, AUTHENTICATED 11, UNREAD 1. AUTHENTICATED spans: 2026-11-30T15:17Z to 2026-12-01T00:33Z (all of
  that day's US regular session, 14:30Z to 21:00Z) and 2026-12-02T13:14Z to 13:54Z (before the open).
- So in 13 days the probe would have fired on exactly ONE day, and that day was lost.

## 6. Classification (step 6)

Not money, not a venue order (a market-data snapshot, read only, the request the sampler already makes), not the
universe or compliance, not an amendment, no append-only rewrite, no external send beyond the gateway the loop
already reads. **New numbers:** the probe's cadence (once per US trading day), its snapshot count (3) and spacing
(2 s). None sits in a decision path: no cost, gate or size reads them. Each is stated with its basis in section 12.
**PROVISIONAL, R-CL286-2:** reading 1045 (i)'s *"does nothing until the account reports"* as permitting the read that
lets the account report. The alternative reading (do nothing at all, a person samples by hand) is the state the
2026-11-30 session lost. Routed to amos-assistant with this note.

## 7. Pre-mortem (step 7)

Assume it failed in a month. Why?
1. **The free feed is display-only and never reaches the API**, so the probe reads `D` forever. Then the probe is right
   and says so with a date, which is the evidence for 1045 (iv) or the API acknowledgement. Not a failure of the probe.
2. **The first snapshot of a conid returns nothing** (IBKR's pre-flight), so a probe of one call reads "no answer" every
   day. Guarded: up to 3 calls, 2 s apart, and "no answer" is its own verdict, never read as delayed.
3. **The probe displaces or disturbs his session.** It calls only the snapshot endpoint, never `/iserver/reauthenticate`
   or `/logout`. The loop already polls `/iserver/auth/status` every 60 s.
4. **The probe becomes a measured spread.** Guarded by its own record path, and a plant pins that
   `quote_coverage.measured_spreads` never reads it.
5. **The loop dies on a probe error.** Every probe error is caught and recorded; the cycle goes on.
6. **Nobody reads the record.** An alert rule reads it: the arrival of `R` raises once, a lapse raises once.

## 8. Research (step 8)

A `research-leg` run, 2026-12-02. **Every interactivebrokers.com page answered HTTP 403 and was not worked around, so
every IBKR row is SNIPPET-ONLY**: the quoted text is the search tool's, possibly its paraphrase. The weight a row
carries is said beside it.

| Grade | # | Finding | Quote (as returned) | Source | Depth |
|---|---|---|---|---|---|
| A | 1 | 6509's letters | *"R = RealTime, D = Delayed, Z = Frozen, Y = Frozen Delayed, N = Not Subscribed"*; second letter *"P = Snapshot, p = Consolidated"* | IBKR Web API docs, market-data-availability | vendor on its own field, SNIPPET-ONLY |
| A | 2 | Pre-flight | *"the initial request will not deliver any data, but rather makes the stream available for future snapshot requests"*; *"/iserver/accounts must be called prior to /iserver/marketdata/snapshot"* | IBKR Web API docs, top-of-book-snapshots | SNIPPET-ONLY |
| A | 3 | The API acknowledgement | *"required for all users who intend to request market data through any API platform"*; without it, *"not subscribed"* | IBKR docs, market-data-api-acknowledgement | SNIPPET-ONLY |
| A | 4 | Account conditions | IBKR PRO and *"$500 USD in their account in addition to the cost of all market data subscriptions"* | IBKR docs, market-data-requirements | SNIPPET-ONLY |
| A | 5 | Delay length | *"15-20 min delayed"* (API docs); *"usually 10-20 minutes behind"* (pricing) | IBKR | SNIPPET-ONLY; the estate's 15 min (`QUOTE_GRADE_DELAY_MINUTES`) is inside the band, not its edge |
| A | 6 | Free feed's scope | *"free real-time streaming market data on all US-listed stocks and ETFs from Cboe One and IEX. (Non-consolidated)"* | IBKR pricing | for what is sold; silent on the Web API |
| D (own) | 7 | **Argues the other way, and it is OURS** | *"The account holds "US Real-Time Non Consolidated Streaming Quotes" (fee waived) ... AMD.US returns `DPB` — delayed — on the snapshot endpoint AND on the websocket ... The cause is not established"* | ledger addendum 454 (2026-09-30), read in full | own measurement (D on the figure scale), one account, one day |
| — | 8 | Public counter-sources | five searches (GitHub issues of ib_insync, ib_async, ibind; forums): none found either way | — | absence, not evidence |

**What the research changes.** Row 7 against the ruling: addendum 454 says the free feed was ALREADY HELD on
2026-09-30, and addendum 1045 (2026-11-03) rules that Hussain *enable* it. Clause (a) of R4: **this contradiction is
the finding.** The act 1045 asks for may already be done, and the quote still read `D`. Rows 3 and 4 name the documented
preconditions the record does not show were met: the API acknowledgement and the PRO / $500 condition. A9's note
(section 1, from snippets) reached the acknowledgement too. **So the act likely owed is signing the Market Data API
Acknowledgement, not enabling the feed.** Only Hussain can see his account's settings. This goes to him as a fact
question (R-CL286-3), never a guess, and **no subscription is bought on it** (454's own words).

**What the research does to the build.** Row 2: the probe makes up to 3 calls, so the pre-flight's empty first answer
is never a verdict. Row 1: `N` (not subscribed) and `Y` (frozen delayed) are named verdicts, distinct from `D`, so the
record will tell an acknowledgement problem (`N`) from a delayed entitlement (`D`) if IBKR keeps to its own letters
(E: pre-registered below). Row 5: no figure here depends on the delay length.

**E, pre-registered before any probe runs:** after Hussain's account acts, the first in-session probe of SPY.US reads
the first letter of 6509. `R`: the trigger has fired and 1045 (ii) is owed. `D`: the feed does not reach the API with
those acts done, and 1045 (iv), the paid NBBO, is raised as its own question. `N`: the acknowledgement or account
condition is still unmet.

## 9. Reconciliation (step 9)

- **Code** runs the sampler by hand only, and since CL-287 counts a delayed in-session sample.
- **Vault** (CL-286's row) still says *"cannot produce a COUNTED sample"*: a stale document. CL-287 moved the code
  under it on 2026-11-13 and the row was never re-read.
- **Ruling** 1045 places the trigger on *"the account reports"* and places the detection with nobody: an unbuilt intent.
- **Research** (section 8) shows the ledger contradicting itself: 454 says the feed was held on 2026-09-30, and 1045
  rules it be enabled. 1045 presents options from R-F81 section 7 (2026-10-16). R-F81 is LATER than 454 and never
  cites it (`grep 454` over the note: no hit). So 1045 was presented without the record that the feed was already held:
  a document that missed an earlier record, not a stale one. Its trigger still stands, because a grade of `R` is what both readings wait on.

## 10. Simulation leg (step 13)

**Simulation leg (planted run):** tests/test_cl286_entitlement_probe.py

No figure, threshold or policy in a decision path moves, so no Monte Carlo is owed. The replay that matters is
section 5's: over the 13 days of session record, the probe's due rule fires on one day (2026-11-30). The tests replay
the due rule on the stored spans.

## 11. Contract (step 11)

- **WILL go quiet:** no authenticated US trading day passes without a grade on the record (the probe record has a row
  for every US session day the session record shows AUTHENTICATED in regular hours).
- **Must NOT move:** `quote_coverage.measured_spreads` and the T2 gate's (h) for every instrument; the sampler's store;
  every existing `ibkr_session` alert.
- **By:** the first authenticated US session after adoption.

## 12. Build (step 17)

- `adaptive_apex/connectors/ibkr_entitlement.py` (new): `due`, `probe`, `maybe_probe`, `verdict_of`, `state`, its own
  record `data/health/us_entitlement_probe.jsonl`. Constants and their bases are in its docstring (R1): SPY.US and conid
  756733 derived from data (the sampler's store, 2026-10-20); 3 calls, 2 s apart, and 3 attempts a day chosen a priori
  from IBKR's pre-flight note (section 8 row 2).
- `scripts/capture_venue_telemetry.py` `main`: after the session poll, `maybe_probe` with the poll's state. Never raises.
- `adaptive_apex/alerts/rules.py` `ibkr_entitlement` (new, registered in `evaluate`). It raises P2 ARRIVAL, keyed on the
  first realtime read, until the sampler's store holds a realtime US row from that day on (1045 (ii) begun). It raises
  P2 LAPSE, keyed on the first settled non-realtime read after the newest realtime one. A delayed or not-subscribed
  read with no realtime before it raises nothing; that waits on his act, already on the record.
- **What it does that the check does not require:** it records every settled verdict per US trading day, so the record
  can tell `N` (an acknowledgement or account condition) from `D` (a delayed entitlement) for R-CL286-3; it catches a
  lapse; and it clears on the work being done, not on a timer.
- **Adoption:** the fill-capture loop runs from the current release. The probe reaches the loop only when a release
  carrying this commit is adopted, which is not this session's act.

## 13. Proof (step 18)

`tests/test_cl286_entitlement_probe.py`, 18 nodes. On HEAD b3229e6f, run from a `git archive` export in the
scratchpad (the worktree files untouched): **17 failed, 1 passed**. The one that passes is the twin
`test_green_twin_the_probe_record_is_never_a_measured_spread`, as a twin should. On the build: **18 passed**.
Focused (`tools/suite_time.py focused --run`, 4 paths, 36 files): build **802 collected, 801 passed, 1 skipped**; live lane 3 collected, 3 passed. Before, the same files less the new one on the HEAD export: 784 collected, 761 passed, 13 skipped, 10 failed. Every one of those 10 reads git or a committed file the export does not carry (cl123 store-out-of-git, cl242, cl50, f52, f72 store-out-of-git, f91 l1 and q16c), and all 10 pass in the tree on the build. 784 + 18 new = 802. **After the focused run, one edit:** the loop's probe call, its import included, went inside a `try` (before it, an import failure would have ended the loop). The three files that run that path, `test_cl286_entitlement_probe`, `test_f72_fill_capture` and `test_cl530_ibkr_unreadable`, were re-run: 79 collected, 79 passed.

## 14. Break-test (step 14)

- **Reused holdout / hindsight labels / small N / uncounted trials:** no statistic is fitted. The one replay (section 5)
  is the whole stored session record, 326 rows, read once.
- **Cost differences:** none charged. One snapshot burst a day against the gateway's own budget (the loop already
  calls `/iserver/auth/status` every 60 s). IBKR's "100 free snapshot quotes per month" was seen only as a search
  snippet, and nothing shows it applies to `/iserver/marketdata/snapshot`. At worst the probe makes 3 calls on each
  of roughly 21 trading days a month (about 63), under that figure even if it does apply.
- **A settled ruling it re-opens:** 1045 is not re-opened. Its trigger gets a reader (R-CL286-2, provisional), and the
  contradiction with 454 goes to Hussain as a fact question (R-CL286-3), not as a re-ask of (a).
- **An existing module it duplicates:** `ibkr_session` (session word, never a quote) and `ibkr_quote_spread` (a hand-run
  statistic) are reused at their seams and not copied. `quote_coverage` is read by the twin, unchanged.
- **Broke at design, before any code:** the obvious home for the probe row was the sampler's store. There, 3 delayed
  in-session snapshots would count under CL-287's rule and pass the T2 gate's (h) for SPY. Rejected before the first
  draft: the probe has its own record, and the twin pins it.
- **Limits, stated:** the probe reads one name, SPY.US. A feed that served some names realtime and not others would
  read on SPY alone. And the probe proves the grade the API reports, not who caused it.

## 15. CL-797 and CL-741

- **CL-741: DONE.** Built as RULED by A9 (9a0f7d2c, addendum 1437, register cell FIXED 2026-11-29). It was unfolded
  only; folded under this hand.
- **CL-797: stays OPEN. PROVISIONAL reading R-CL797-1, no build.** The stated absence (*"no matched-venue intraday
  equity quote exists"*, the 2026-10-09 note under addendum 665) is too strong for US names. The account returned
  two-sided DELAYED AMD.US quotes in three regular-hours windows on 2026-09-30, and since CL-287 such a quote counts
  in session. What is absent is (1) a REALTIME record (CL-286, this note) and (2) an intraday dimension in the cost
  registry: `apex_harness.e2_3` *"the registry has no intraday dimension, so both hours resolve the same 80bp
  schedule"*. (2) is a new number in a decision path (what a strategy is charged by hour), the drill's step-6 stop,
  and is not built. Reading: E2-3 stays OPEN on the restated absence (the realtime record and the registry's intraday
  dimension), not on "no quote exists". Break-test: the restatement moves no verdict, because E2-3 fails at any number
  of observations until (2) exists.

**Agreement:** code, vault and research agree that nothing read the grade and that the session was readable on
2026-11-30. They DISAGREE on whether the free feed is held: the ledger says held (454), the ruling asks for it to be
enabled (1045), and the vendor's docs name an API acknowledgement neither record mentions. The build does not depend
on which is right, because it reads what the API answers. The fact question goes to Hussain.
