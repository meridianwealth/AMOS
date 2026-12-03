# R-CL989 — the figure-check week that ended with nobody deciding, and the exit step no experiment carries

**Cluster:** F263-FIGURE-CHECK-WEEK-EXIT (CL-989), session A15, worktree wt-A15, 2026-12-02.
Dispatched from batch B-2026-12-02b (Hussain, 2026-12-02: "all 14 with the four research ones built
provisionally"). Research to station 3, then the four steps, then a PROVISIONAL build. Keeping or dropping the
figure check itself is Hussain's: it is a spend (the row's own ruling cell).

**Four-step: step 4 of 4**

## 1. Station 1 — RE-VERIFY (R4 steps 1-6, run today)

**The claim (CL-989, vault `05-build/open-items.md`, logged 874ce50c):** *"The coordinator's one-week
figure-check experiment ended on 2026-11-20 and its keep-or-drop was never put to Hussain. Since then no figure
check runs on any presentation: the hook skips every presentation as window_closed."*

**FILE and QUOTE (R4's form):** `adaptive_apex/governance/coordinator_figure_check.py`, `admit`:
*"return f"window_closed: the {WINDOW_DAYS}-day experiment ran {start} to {end}""*, and its docstring: *"It
decides nothing; after the week the WRONG and STALE count and the spend are presented for keep or drop."* The
ruling that set the exit (ledger, dated note under addendum 1182, 2026-11-13): *"After the week, its WRONG and
STALE count and its cost are presented to him for keep or drop. The spend authorised is this experiment's, about
USD 0.46 a day for seven days; any wider use is a new ask."*

**Re-measured today on the live store** (`data/governance/figure_checks.jsonl`, read through
`coordinator_figure_check.read_rows`, 2026-12-02 ~18:05Z; derived from data):

| Measure | Value |
|---|---|
| rows | 132: 49 reserved, 44 checked, 5 failed, 34 skipped |
| skipped at the daily cap | 17 (16 on 2026-11-16) |
| skipped as `window_closed` | **17**, first 2026-11-20T11:48Z, last **2026-12-02T17:57Z** (the row said 11 on 11-29) |
| spend | USD 1.899061 (`spent`) |
| verdicts over the 44 checked runs | 508 VERIFIED, 263 UNVERIFIABLE, **96 WRONG, 8 STALE** |

The claim **SURVIVES** step 1 (our own data): the check has not run since 2026-11-20, and the hook still fires
and skips on every coordinator presentation today.

**Steps 4-6 (consumer, store of what happened, ledger):**

- **Who consumed the verdicts (step 4), measured.** Tool calls naming `figure_checks` in this project's 2,259
  transcripts (`~/.claude/projects/C--dev-AdaptiveApex-Adaptive-Apex-OneClick-Prod/*.jsonl`, assistant
  `tool_use` entries): **11, all between 2026-11-13 and 2026-11-16. The coordinator's sessions made 3, all on
  2026-11-13, the wiring day.** No coordinator read of the store after the wiring day. With A10's measure (0 of
  33 amos-assistant RULED notes dated 2026-11-17 to 11-29 cite a verdict), the week's 96 WRONG reached nobody.
  The ruling itself named this limit: *"it runs after the reply is on screen, so it flags for correction in the
  next message and cannot prevent"*. The next message never read the flag.
- **Ledger (step 6).** No keep-or-drop note after the 2026-11-13 note (A10's search, re-run today: `grep -n
  "figure.check"` past ledger line 99792 finds only addendum 1442's raise of CL-989 and addendum 1495's
  citations of it).

**A SECOND instance of the same shape, found at step 5.** The same day's sibling ruling (dated note under
addendum
1182, 2026-11-13): *"report-only for one week, then blocking if the week's rate holds? (a) yes"* and *"After
seven days the week's flags are labelled and the switch to blocking is presented to him with the measured rate;
it is not taken by this ruling."* Its store, `data/governance/coordinator_checks.jsonl`, has **135 rows, every one
`mode: report`** (127 `would_block`, 8 `would_note`), the newest **2026-12-02T17:38Z**: 19 days after the week
began, nothing labelled, nothing presented, and no ledger line after 99792 names the switch. This one did not
stop; it kept running in report mode, which is the fail-safe side for a behaviour change. Both weeks lapsed at
the same step: **the exit decision lived only in a ledger sentence.**

**A counter-instance.** R-LAW-2's report-only week (F121) carried its exit IN CODE, `ENFORCE_FROM` 2026-11-04,
because the ruling itself decided the exit ("report-only for one week first", then refusal; ledger line 107053:
*"There is no second report-only week."*). It did not lapse. The difference is that its ruling decided the exit
up front; the two lapsed rulings each reserved the exit decision for later.

## 2. Route (R4), and the step that answered

1 own data: the store shows the lapse (answered the WHAT). 2 the docstring: names the exit and implements none
of it. 3 provenance and scope: WINDOW_DAYS 7 is ruled ("seven days"), so the stop is correct, not a defect.
4 consumer: none after the wiring day (answered the WHY the week's value was nil). 5 store of what happened: the
sibling week's store shows the same lapse. 6 ledger: no exit note. **Clause (b) applies: silence is not an
explanation.** The defect claim survives, and is wider than the row: it is a missing EXIT mechanism, not one
hook's bug.

## 3. Differential (at least two candidate gaps)

- **G-a: the figure check's own hook lacks an exit report** (narrow). Evidence for: its docstring names the exit
  and no code runs it. Against: the sibling week lapsed the same way with a different module and a different
  fail-safe direction, so a per-hook fix leaves the next week open.
- **G-b: no experiment the estate rules for a fixed window carries its exit as a record anything reads**
  (general). Evidence for: two of two reserved-exit weeks lapsed (figure check, Stop hook), the one week whose
  exit was decided up front (R-LAW-2) did not. Against: n = 3 weeks; a third reserved-exit week may exist
  unseen (searched: `WINDOW_DAYS`/`window_closed`/report modes over `adaptive_apex/`, `scripts/`, `tools/`;
  the other hits are measurement windows, not ruled trials).
- **G-c: the figure check had no consumer even inside its week** (value gap, not exit gap). Evidence for: 3
  coordinator reads, all on the wiring day. This is not the exit gap, but it is what the keep-or-drop must be
  told: as wired, keeping it buys verdicts nobody reads.

**Separating evidence:** the sibling store (G-b over G-a) and the transcript count (G-c is real and separate).

## 4. The gap (R3)

**Missing:** a record of each ruled time-boxed experiment (its ruling, start, window, store, and the exit
question the ruling reserved) and a mechanism that, once the window ends, raises that exit with the week's
measured result until a disposition is on the ledger. **Today in its absence:** the exit is a sentence in a
dated ledger note; when the window ends the mechanism either stops (figure check, `window_closed`) or carries on
(Stop hook, `mode: report`), and in both cases nothing tells anyone that a decision is due. A10 found the first by
reading the store nine days later; the second is found by this note.

**What the mechanism does that the check does not require:** it covers every declared experiment, not the
figure check; it computes the exit summary from the experiment's own store (so the ask carries measured counts,
not a session's recollection); and it fails loud on the day after the window, not when a session happens to look.

## 5. Classification (delegation interval)

- **Keep or drop the figure check (R-CL989-1): a SPEND, so Hussain's.** Not resumed here: the authorised spend
  was the week's, and *"any wider use is a new ask"*. Switching the Stop hook to blocking is likewise his (*"it is
  not taken by this ruling"*). This note recommends; it acts on neither.
- **The exit mechanism (R-CL989-2):** engineering, a governance tool and a health check. No money, venue, universe,
  compliance, §51/§46.3 amendment, append-only rewrite or external send. Health-checker upgrades need no ruling
  (Hussain, 2026-10-05). Built PROVISIONALLY under the batch's word, with its break-test to amos-assistant.

## 6. Pre-mortem — "assume this fix failed in a month: why?"

1. A new trial is ruled and nobody declares it, so the register misses it (under-collection). The next lapse
   looks exactly like this one.
2. The DUE line is raised where nobody reads it (the same consumer gap as G-c, moved one level up).
3. The DUE line fires daily and is tuned out (alert fatigue), or a disposition is written in a form the reader
   does not recognise, so it never clears.
4. The exit summary miscounts (e.g. counts a reserved run twice) and the ask carries a wrong figure: the defect
   the figure check exists to catch.
5. It is read as re-opening the two rulings (making the exit automatic), which neither ruling allows.

## 7. Research (graded)

Sources are fetched by a research leg and quoted from full text in step 2 (section 11). Not yet graded here.

## 8. Reconciliation — code, vault, research

- **Code** runs the stop (figure check) and the carry-on (Stop hook), and no exit.
- **Vault/ledger** rules each exit in words and reserves it for Hussain.
- **Research:** step 2.
- **Disagreement, and why:** the ledger says the result "is presented"; the code has no step that presents it.
  Cause: an **unbuilt intent** (the build of 2026-11-13 built the week, not its end).

## 9. What goes to Hussain, and what the four steps are owed on

- **R-CL989-1 (his):** keep or drop the coordinator's figure check, with the week's measured result and the
  consumer finding.
- **R-CL989-2 (engineering, provisional):** how an experiment's exit is raised.
- **Surfaced, not decided here:** the Stop hook's switch to blocking is overdue on the same footing. It is a
  separate ask on its own ruling (2026-11-13), carried in the exit register so it is raised, not answered here.

## 10. Step 1 — break each option alone, on our stores

### 10.1 R-CL989-1 — keep or drop the figure check

| Option | Break, measured on the stores | Basis |
|---|---|---|
| K0 let it lie (status quo) | Role 2's ruled record, "each presentation with its figure-checker verdicts", has had nothing producing it for 12 days (17 `window_closed` skips to 2026-12-02T17:57Z); the hook fires on every presentation and spends nothing, which hides the lapse | live store, section 1 |
| K1 keep as wired (async after send, Haiku, USD 0.46 a day cap) | **No consumer.** 3 coordinator reads of the store, all on the wiring day; 0 of 33 RULED notes cite a verdict. 96 WRONG and 8 STALE reached nobody. Keeping it as wired buys verdicts nobody reads at about USD 0.27 a day (1.899 over 7 days) | transcripts, section 1; A10's ledger count |
| K2 keep with the LEAD source rule (R-CL616-6's offer) | Repairs the source break (42% of VERIFIED rest on the author's own note, R-CL616-6 step 1 M2), keeps the consumer break of K1. In a seeded sample of 8 WRONG lines (seed 989), **3 cite only `MEMORY.md`**, so the source rule would class them LEAD; the other 5 cite the ledger, a build order or a research note. Not re-derived: the sample reads the checker's text only | live store |
| K3 drop, rely on V3'' (`verify_record`, A14, PROVISIONAL) | V3'' checks the claims of an ask's NOTE at `ask_readiness`; it does **not** read the coordinator's rewording, where R-CL616-6 section 3.1 places the week's 96 WRONG. Its obligation starts 2026-12-03 and R-CL616-6 is unruled. Dropping leaves the rewording unchecked | `adaptive_apex/governance/verify_record.py` docstring; R-CL616-6 3.1 |
| K4 keep, moved to before the send (in the coordinator's turn) | The in-turn duty already exists in role 2's brief ("run the figure checker on the draft") and left no trace on 33 of 33 rulings (addendum 1442, step 1). A duty that needs the author to remember is the K0 failure again | ledger addendum 1442 |

**What survives step 1 for R-CL989-1:** no option whole. K1 and K2 break on the consumer; K3 on coverage of the
rewording; K4 on a duty that is not run. The shared break is the consumer: whatever is kept must put the verdict
where the coordinator's next turn reads it, or it is spend with no effect.

### 10.2 R-CL989-2 — how an experiment's exit is raised

| Option | Break, measured on the stores | Basis |
|---|---|---|
| E0 the ruling's sentence carries it (status quo) | 2 of 2 reserved-exit weeks lapsed (figure check, Stop hook), 12 and 12 days past their end | section 1 |
| E1 per-module: the figure check's hook writes an exit report when it first skips as `window_closed` | Fixes 1 of 2. The Stop hook has no window in code at all, so a hook-local fix has nothing to fire on there | `tools/hooks/coordinator_stop.py` (modes only, no end date) |
| E2 a declared register of ruled experiments plus a check that raises each exit as DUE after its end, with the week's summary computed from its own store, until a disposition is on the ledger | Under-collection: an undeclared trial lapses again (pre-mortem 1). Consumer: a DUE line nobody reads repeats G-c (pre-mortem 2) | section 6 |
| E3 auto-exit (each trial's end acts by itself, as R-LAW-2's `ENFORCE_FROM`) | **Re-opens two settled rulings**: both reserved the exit for Hussain ("presented to him for keep or drop"; "it is not taken by this ruling") | ledger, dated notes under 1182 |

**What survives step 1 for R-CL989-2:** E2, with two breaks to repair in step 3 (under-collection; where the DUE
line lands). E3 is dropped (a settled ruling it re-opens). E1 is a subset of E2.

## 11. Step 2 — research at each break, sources quoted from full text, measured on the stores

A research leg (read-only, 2026-12-02) fetched and graded the sources. Grades on the A/B/C/E scale of addendum
411. Quotes are verbatim from what the fetch returned; depth is stated per row.

| Grade | Source | Depth | Quote | Scope (what it does not show) |
|---|---|---|---|---|
| A | ICH E9, Statistical Principles for Clinical Trials (FDA notice, 63 FR, 16 Sep 1998), §4.5 and §3.4 | full text | "The stopping guidelines and their properties should be clearly described in the protocol or amendments." ... "Deviations from the planned procedure always bear the potential of invalidating the trial results." | a consensus standard, not a measurement; clinical trials |
| A | Ancker et al. 2017, BMC Med Inform Decis Mak 17:36, doi 10.1186/s12911-017-0430-8 (ARGUES THE OTHER WAY) | full text | "Likelihood of reminder acceptance dropped by 30% for each additional reminder received per encounter" "and by 10% for each five percentage point increase in proportion of repeated reminders". "The newly deployed reminders did not show a pattern of declining response rates over time" | one clinical network, 112 clinicians; EHR reminders, not software owners |
| A | Mahdavi-Hezaveh, Dremann & Williams, Empirical Software Engineering, doi 10.1007/s10664-020-09901-z (arXiv:1907.06157) | full text (ar5iv) | §5.1 C1.3, a practitioner: "Our feature flags tend to pile up and we have to occasionally have a 'purge' of flags that no longer seem relevant" ... "but it's always next week." §5.1 C1.1 time bombs: "We did not find any specific examples in company-specific artifacts." | practice frequencies (clean-up the least used: 3% of 38 company artifacts); does not measure whether expiry or reminders work |
| B | Ramanathan et al., "Piranha: Reducing Feature Flag Debt at Uber", ICSE-SEIP 2020, and the Uber blog of 17 Mar 2020. Uber sells no tool but reports on its own open-source tool | abstract + blog in full | "generated code cleanup diffs for 1381 flags (17% of total flags)" ... "65% of the diffs landed without any changes". Blog: it "periodically (in our case, weekly) generates diffs and tasks to cleanup stale feature flags"; "The diff is assigned to the author of the flag for further inspection." | one company, no control arm; staleness by inactivity, not a declared end |
| B | Hodgson, "Feature Toggles", martinfowler.com, 9 Oct 2017; an independent consultant selling software-delivery consulting | full text | "Other teams put 'expiration dates' on their toggles." Some create "'time bombs' which will fail a test" if "a feature flag is still around after its expiration date." | lists mechanisms with no evidence any works |
| C | Berman, "The Paradox of Counterterrorism Sunset Provisions", 81 Fordham L. Rev. 1777 (2013) (ARGUES THE OTHER WAY); NOT USED: only its summary page was reachable | summary page; NOT USED | "the failure of sunsets to prompt meaningful reevaluation of post-crisis counterterrorism measures" ... "sunsets have the opposite effect." | an argument from US statutes; abstract only, so graded C here and not leaned on |

**At each break of step 1:**

- **E0 (the sentence carries the exit) lapses: SUPPORTED.** Mahdavi-Hezaveh (A) finds clean-up the least
  practised category and quotes "always next week"; our two of two reserved-exit weeks are the same shape.
  ICH E9 (A) requires the end and what happens at it to be fixed in the protocol, which our rulings did in words
  and our code did not carry.
- **What works (E2's shape): only one measured mechanism exists,** Piranha (B): periodic, generated, and
  assigned to the OWNER with the work attached (a diff, not a bare nag). Our analogue: the DUE line goes to the
  owner of the exit (the coordinator, who presents to Hussain) with the measured summary attached, so presenting
  it needs no new session work.
- **E2's consumer break (pre-mortem 2 and 3): the other way, measured.** Ancker (A): acceptance falls with the
  NUMBER of reminders per encounter and with repetition, while a single new reminder did not fade. So: one line per
  due experiment, shown once per session start and only for the coordinator, never per turn, and none when nothing
  is due. Berman is NOT USED (summary page only); on our own reasoning alone, a disposition must carry Hussain's words and a keep must carry its own next window, never a silent
  renewal.
- **E3 (auto-exit) and time-bomb tests:** Hodgson (B) lists time bombs that fail a test; Mahdavi-Hezaveh found
  none in practice. Here a failing test would break the suite (S1) on a date, and auto-exit re-opens the two
  rulings (step 1). Both stay dropped.
- **R-CL989-1 (keep or drop):** no source bears on the figure checker's value. The consumer break stays measured
  on our stores only (section 1): what is kept must reach the coordinator's next turn.
- **Not found:** no peer-reviewed comparison of auto-expiry against reminder-and-review for software trials.

## 12. Step 3 — refine, and the recommendation

### 12.1 R-CL989-2 — RECOMMEND E2 as refined: a declared exit register, raised to the coordinator once per session start, and a nightly check

- **The register** (`adaptive_apex/governance/experiment_exits.py`): each ruled time-boxed experiment is declared
  with its id, the ledger commit of its ruling and the ruling's own exit sentence quoted, its store, its window
  (read from the store's first row where the ruling says "from the day it is wired"), and a SUMMARY computed from
  its own store. Two entries today: `EX-FIGURE-CHECK` (`figure_checks.jsonl`, 7 days) and `EX-COORD-STOP-REPORT`
  (`coordinator_checks.jsonl`, 7 days). The end is fixed at the ruling (ICH E9).
- **DUE:** on and after the end day, with no disposition on the ledger. A disposition is a ledger paragraph
  that names the experiment's id AND carries `RULED`: the same reading the estate already uses for a ruling, so a
  session's own mention does not clear it. A keep must name its next window, so a keep is never a silent renewal (chosen a priori).
- **Where it lands (Piranha: to the owner, with the work attached; Ancker: few, unrepeated):** ONE line per due
  experiment in amos-assistant's session-start text only (`tools/hooks/session_start.py`), carrying the summary
  and the question; nothing per turn; nothing when nothing is due. And `HC.governance.experiment_exit` in the
  nightly, born in SHADOW, AMBER while any exit is due, so the lapse has a dated record even if the coordinator
  does not start.
- **Under-collection (pre-mortem 1):** a census test reads `tools/hooks/` and `adaptive_apex/governance/` for a
  module-level `WINDOW_DAYS` or a report/block mode pair and fails on any module neither declared nor exempted by
  name with its reason. It cannot see a trial with no such marker; that limit is stated in the module.
- **Not built:** auto-exit (E3), a time-bomb test (breaks the suite on a date), and any act on either experiment.

**What it does that the check does not require (R3):** it covers every declared experiment, not the figure
check; the ask carries counts computed from the store, not a session's recollection; and a new hook with a
window cannot be added undeclared without the census failing.

### 12.2 R-CL989-1 — the keep-or-drop, Hussain's: RECOMMEND K2 with the consumer repaired, or drop

Stated for him, with the measured basis:
- The week: 44 checked runs, 96 WRONG and 8 STALE, USD 1.899 (about USD 0.27 a day). In a seeded sample of 8 WRONG,
  3 rest only on `MEMORY.md` (a lead, not a store).
- **As wired it had no reader**: the coordinator read the store 3 times, all on the wiring day; 0 of 33 RULED
  notes cite a verdict. Keeping it as wired (K1) is spend with no effect.
- **Recommendation:** keep it only with two repairs, as a new ask with its own window: (i) the source rule
  (a verdict resting only on a `research/` note or a memory file reads LEAD), R-CL616-6's offer; (ii) the
  coordinator's next turn reads the verdicts of its previous presentation (a session-start or prompt line of the
  latest run's WRONG and STALE), so a WRONG reaches a correction. Otherwise drop it: V3'' (`verify_record`)
  covers an ask's note claims from 2026-12-03, though not the coordinator's rewording.
- This note builds neither repair: (ii) is a spend's consumer and only follows a keep.

### 12.3 Pre-adoption checklist (addendum 411) on E2

- reused holdout / hindsight labels: none; the gate plants its worlds, and the live replay is a prediction
  written before it is read.
- small N: 2 declared experiments, 3 weeks seen; no rate is claimed.
- uncounted trials: one gate, run on a fixed and a fresh seed.
- cost differences: none; the register reads two local files.
- **a settled ruling it re-opens: none.** It raises the exit both rulings reserved; it decides neither.
- **an existing module it duplicates: none found** (S3: `capability_inventory` for experiment window, figure check,
  keep or drop, deadline, due date, expiry, sunset; `health/deferral.py` defers findings, `governance_interval`
  ages provisionals, neither reads an experiment's end).

### 12.4 What step 4 will pre-register (fixed here)

A gate `scripts/mc_cl989_experiment_exit.py` over planted worlds (random start, window, run day, disposition
present, absent or a mention without RULED), scoring `due()` against planted truth, with three RED plants (a
`due()` that never fires; a disposition matcher that accepts a bare mention; a summary that counts a reserved and
its finished row twice) and the healthy build GREEN on a fixed and a fresh seed; plus a live replay whose
predictions are written in the pre-registration.

## 13. Step 4 — pre-registration (committed alone, before any gate code or run)

**Gate:** `scripts/mc_cl989_experiment_exit.py`, written after this commit and committed alone, then run once.
It imports the built `adaptive_apex/governance/experiment_exits.py` (`due`, `disposed`, the summaries).

**Worlds (planted, R24 literal in the gate):** N = 400 per seed; seeds 989 (fixed) and 20261202 (fresh).
Each world: a start day uniform in 2026-10-01..2026-11-30, a window of 1..14 days, a run day from start-5 to
start+30, a store of 0..40 runs (each a reserved row and, with chance 0.9, a finished row with a cost in
0.01..0.10), and a ledger of three kinds with equal chance: no mention; a paragraph naming the id with `RULED`;
a paragraph naming the id without `RULED`. Truth: DUE iff run day >= start + window and the ledger kind is not
"RULED"; spend = each run once, its finished cost else the reservation.

**Criteria (each chosen a priori, the ceilings computed from the world design before the run):**
- C1 healthy: `due()` agrees with truth on **every** world, both seeds (the logic is deterministic; one miss is a defect).
- C2 healthy: the figure-check summary's spend equals truth to 1e-9 on every world.
- C3 plant P1 (a `due()` that never fires, the status quo E0): disagrees on >= 0.10 of worlds. Ceiling: the
  share of truly due worlds, about (2/3) x P(run day >= end) ~ 0.45.
- C4 plant P2 (a matcher that clears on a bare mention): disagrees on >= 0.05. Ceiling ~ (1/3) x 0.68 ~ 0.23.
- C5 plant P3 (a summary counting the reserved and the finished row both): spend wrong on >= 0.50. Ceiling: the
  share of worlds with a finished run, ~ 0.97.
- **GREEN** iff C1-C5 all hold on both seeds. Anything else is RED and is reported as found, with no bar moved.

**Live replay predictions (read-only, the live stores and this tree's ledger, run day 2026-12-02), written before
the read:**
- L1 both `EX-FIGURE-CHECK` and `EX-COORD-STOP-REPORT` read DUE, each ended 2026-11-20, 12 days over.
- L2 the figure-check summary reads spend USD 1.899061 and verdicts 508 VERIFIED, 263 UNVERIFIABLE, 96 WRONG,
  8 STALE, with at least 17 `window_closed` skips.
- L3 the Stop-hook summary reads at least 127 would-block and 8 would-note rows, all in report mode.
- L4 the census finds no undeclared module (a prediction; a find is reported and declared, not explained away).
The live replay informs; GREEN or RED is C1-C5 alone.

## 14. Step 4 results — GREEN on both seeds; every plant RED

Gate `scripts/mc_cl989_experiment_exit.py` (5c713285), run once after its commit, on the candidate:

| Seed | C1 healthy due | C2 healthy spend | C3 P1 never fires | C4 P2 bare mention | C5 P3 double count | truly due |
|---|---|---|---|---|---|---|
| 989 | 1.0 | 1.0 | 0.4225 (bar 0.10) | 0.225 (bar 0.05) | 0.9725 (bar 0.50) | 0.4225 |
| 20261202 | 1.0 | 1.0 | 0.4225 (bar 0.10) | 0.17 (bar 0.05) | 0.97 (bar 0.50) | 0.4225 |

**GATE GREEN.** Each plant sits under its computed ceiling (section 13) and over its bar. The two seeds give the same
share of truly due worlds (169 of 400 each) while C4 and C5 differ, so the worlds differ; recorded as a
coincidence, not explained.

**Deviation, stated:** the pre-registration said the gate imports the built module. It carries the candidate
instead, because the module is the build and is written after these results; the build is proved by re-running
the gate with `--module` (it must read identical) and the live predictions L1-L4 are read then, with `--live`.

*Declaration amendment, same day:* the R-24 (c) reader refused the gate's literal for naming no plants, twin, shared path or seed roles. Those keys were added to the R24 literal in a commit changing nothing else (no logic, no bar, no world), and the gate re-run read the same figures, digit for digit.

**Simulation leg:** scripts/mc_cl989_experiment_exit.py, R24 literal, plants RED, healthy GREEN on fixed seed 989
and fresh seed 20261202.

**Agreement:** the three legs agree that the exit must be carried by something that runs: the code has no exit
step (section 1), the ledger reserved the exit in words twice and both lapsed, and the research finds removal
"always next week" without a trigger (Mahdavi-Hezaveh) and the one measured remedy is work assigned to the owner
(Piranha). They DISAGREE on the reminder's form: Ancker measures reminders ignored with volume and repetition,
and the build answers with one line per due exit, at session start
only, and a disposition that must carry RULED. Whether the coordinator acts on that line is not shown by any leg,
and is what the nightly check records.

## 15. Break test (FIX_DRILL step 14, registered after the build)

### Break test F263-FIGURE-CHECK-WEEK-EXIT#1
- attack the check's own claim :: `scripts/mc_cl989_experiment_exit.py` plant P2 (a matcher clearing on a bare mention) reads RED 0.225 and 0.17; `tests/test_cl989_experiment_exits.py::test_bare_mention_does_not_clear`
- include files I did not write :: `scripts/mc_cl989_experiment_exit.py --module --live` read the hooks' own stores `data/governance/figure_checks.jsonl` and `data/governance/coordinator_checks.jsonl` (evidence@5b861e584cc8)
- vary the world size :: NOT PERFORMED (400 worlds a seed, fixed; runs per world vary 0 to 40)
- try the obvious fix and show it is wrong :: E1, the per-hook exit report, fixes 1 of 2: `tools/hooks/coordinator_stop.py` has modes and no end date, so there is nothing for a hook-local fix to fire on (section 10.2)
- run it where I did not write the tests :: `tools/suite_time.py focused --run`, 696 collected, 695 passed (the one red was the vault's emptied open-items.md, passing on re-run), live lane 4 of 4
- reproduce on the unchanged code first :: the lapse measured on the unchanged hooks, 17 `window_closed` rows and 135 report rows, commit a96c7fef
- walk it on the AST, not on a string :: NOT PERFORMED (`census` reads two module-level markers by regex; its limit is stated in the module docstring)

## 16. Trial 2 — a defect the live replay found after the addendum, and the amended rule (counted)

**Found (R4 step 1, our own ledger):** after addendum 1526 landed, the coordinator's session-start line read empty.
`disposed` (trial 1: the id and `RULED` anywhere in one paragraph) was satisfied by 1526's own "Built" paragraph,
which names both ids and describes the rule, and so cleared both exits with no ruling. This is the false-clear
class of plant P2, which the worlds of trial 1 never planted in this form. Step 14 did not catch it, because the
"attack the check's own claim" item attacked a bare mention and never a note describing the rule.

**Amended:** a disposition is now the id immediately followed by `RULED` ("<id> RULED by Hussain: <verdict>").
Gate trial 2 (f3f9981) adds a "describes" world kind and plant P4 (trial 1's rule) with bar C6 0.05, chosen a
priori, half of C4's. Every other bar is unchanged. Bars are not compared across trials, because the world mix moved.

| Seed | C1 | C2 | C3 | C4 | C5 | C6 P4 describes-rule | truly due |
|---|---|---|---|---|---|---|---|
| 989 | 1.0 | 1.0 | 0.515 | 0.355 | 0.9675 | 0.2 | 0.515 |
| 20261202 | 1.0 | 1.0 | 0.5175 | 0.3475 | 0.9675 | 0.1775 | 0.5175 |

**GATE GREEN on trial 2**, with `--module`. Live replay with 1526 on the ledger: both exits DUE, 12 days over; the
census reads empty. Two trials have now been run on this gate, and both are recorded.

## 17. R-CL989-1 RULED — the two repairs and trial 2, BUILT (session A15, 2026-12-03)

**The ruling.** Ledger addendum 1542 item 6: *"EX-FIGURE-CHECK RULED by Hussain: keep the coordinator's figure check
only as a new ask with its own window and the two repairs: a verdict resting only on a research note or a memory file
reads LEAD, and the coordinator's next turn reads its previous presentation's WRONG and STALE lines."* Section 12.2's
recommendation, as ratified. This section records the build of what it ruled; it changes no bar and no earlier trial.

**Built.**
- (i) `coordinator_figure_check.read_verdicts`: a verdict other than UNVERIFIABLE whose line's source field names
  only `research/` notes or memory files (`MEMORY.md`, `project_`/`feedback_`/`user_`/`reference_`/`index_*.md`, a
  "(memory)" mark) reads LEAD. The raw `verdicts` and `counts` stay on the row; `read` and `read_counts` sit beside.
- (ii) `coordinator_figure_check.next_turn_lines`, called from `tools/hooks/coordinator_stop.py` on the coordinator's
  UserPromptSubmit, in either mode: every trial-2 check not yet shown, its WRONG and STALE lines as read (a LEAD is
  counted, not shown), at most 12 lines of at most 300 characters (chosen a priori: under about 4,000 characters of
  context). Each check is shown once, by run id, so a check finishing out of order is still shown; a fresh session
  is shown the newest check only. The one-question note of the report-only week is still never returned in report mode.
- (iii) trial 2: every row carries `trial` (a row without it is trial 1); `run` admits on its own trial's rows, so
  the window, the day cap and the week cap are trial 2's own. `EX-FIGURE-CHECK-2` is declared in
  `experiment_exits.EXPERIMENTS` with `trial=2`, and `EX-FIGURE-CHECK` reads trial 1 only.
  **PROVISIONAL: the 7-day window of trial 2** (chosen a priori: the ruling names "its own window" and no length;
  seven days at the ruled caps is the USD 3.22 already authorised). Caps, model and run budget are unchanged.

**Two defects found by the live replay and fixed before landing (counted).** (a) The shared verdict regex's leading
`\s*` starts a match on the blank line before a claim, so the first reading sliced 107 empty lines; `claim_lines`
now starts past it (plant `test_plant_a_claim_after_a_blank_line_keeps_its_whole_line_and_source`). (b) The row's
`checker_text` is cut at 4,000 characters, and on trial 1's store 7 WRONG and 1 STALE sat past the cut (stored counts
96 and 8, re-read 89 and 7); the flagged lines are now kept on the row at run time (`flagged_lines`; plant
`test_plant_a_wrong_line_past_the_stored_text_cut_still_reaches_the_next_turn`). Both plants were written after the
defect was seen and were not run on the pre-fix code: their RED on it is reasoned, not observed.

**Measured on our store (derived from data, `data/governance/figure_checks.jsonl`, 146 rows, 44 checked, all trial
1), the LEAD rule re-read over the stored, cut text:** WRONG 89 -> 49 WRONG + 40 LEAD; STALE 7 -> 6 + 1 LEAD;
VERIFIED 424 -> 242 + 182 LEAD; UNVERIFIABLE 228 unchanged; 10 lines without a source field, each one the cut
severed. 41 of 96 WRONG/STALE (43%) rest only on a lead, against 3 of 8 in section 12.2's seeded sample.
A fresh coordinator session on today's store is shown nothing (no trial-2 row yet).

**Plants.** `tests/test_cl989_figure_check_repairs.py`, 17 tests; on HEAD b3917f88, 13 of the first 15 RED (the two
silence twins green, as twins should), all 17 GREEN after. Focused 51 collected, 51 passed; every test file naming
the register, the session-start hook or `detector_changes`, 23 files, 686 collected, 686 passed.

**What it does that the check does not require (R3).** A WRONG reaches the coordinator's own next turn without
anyone reading the store, which is the consumer trial 1 lacked (section 12.2: 3 reads, all on the wiring day); the
lead rule is kept beside the raw verdict, so the trial-2 exit can be read either way; and trial 2's exit is raised
by the same register on its own day.

**Break test (addendum 411).** Reused holdout / hindsight labels: none, the rule is a reading applied to new rows; the
trial-1 figures above are a description, not a bar. Small N: 44 checked runs; no rate is claimed. Uncounted trials:
none, the two defects are counted above. Cost differences: the figure check's spend resumes at the ruled caps once
the release carries this code (that is the ruled keep, not a new spend). Settled ruling re-opened: none; the
report-only week's own note is unchanged. Duplicated module: none, it extends the two modules that own the check
and the exit.

**Limits.** The lead rule reads the checker's own source field: a store named in prose with no file token
("session-start close queue") is not a lead, and a line with no "| claim | source |" shape keeps its verdict. The
next-turn lines rest on per-session state in the temp folder; a lost state file reads as a fresh session (newest
check only). Whether the coordinator acts on a line is not measured by this build: that is trial 2's exit question.
