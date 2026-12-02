# R-CL989 — the figure-check week that ended with nobody deciding, and the exit step no experiment carries

**Cluster:** F263-FIGURE-CHECK-WEEK-EXIT (CL-989), session A15, worktree wt-A15, 2026-12-02.
Dispatched from batch B-2026-12-02b (Hussain, 2026-12-02: "all 14 with the four research ones built
provisionally"). Research to station 3, then the four steps, then a PROVISIONAL build. Keeping or dropping the
figure check itself is Hussain's: it is a spend (the row's own ruling cell).

**Four-step: step 1 of 4**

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
