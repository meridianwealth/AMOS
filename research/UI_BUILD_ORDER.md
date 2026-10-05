# UI BUILD ORDER — the backend work the front end cannot do

**Opened 2026-09-18.** Raised under Hussain's standing ruling this session:
*"for whichever designs the backend is missing, that should get added to the
build order as well."* Companion to `UI_BROKEN_LIST.md` (the defects) and
`UI_FIX_PLAN.md` (the dispositions).

Every item below was **measured**, not assumed. Each names the register entry it
closes, what is missing, where the data would come from, and what the UI does in
the meantime — because in every case the UI has been changed to state the
absence rather than fill it.

**Ordering principle:** an item whose data already exists somewhere in the estate
ranks above one that needs a new measurement. Five of the twenty-two are wiring;
the rest are builds.

---

## Tier A — the data exists; only the emit is missing (5)

### A1 · `opportunity_list` → the "Edges we missed" register — closes [B-040]
The page hardcodes three sentences. The real register exists in the OneClick
repo: `data/health/opportunity_list.json`, replayed by
`adaptive_apex/health/stage_probers.py`, which answers precisely this question
with per-stage first-loss attribution. **Work:** add an `edgesMissed` key (or
extend `L.edge`) carrying `{name, stage_first_lost, cause_class, date}` rows.
**Meanwhile:** the section still shows its three literals — *not yet fixed,
because inventing a shape here would prejudge the CR.*

### A2 · per-receipt chain hash → the record inspector — closes [B-049]
`inspR` showed `hash:'sha256:demo…'`, a literal placeholder inside an
integrity view. **Work:** emit the MX-07 chain hash per receipt in
`L.receipts.recent[]`. **Meanwhile:** the field now reads *"not emitted per
receipt — chain state is L.receipts.posture"*.

### A3 · sprint-slice and live-pot distances → the kill board — closes [B-041]
Two of three kill-board rows were literals (`£150 · stop-out £120 — £23 of
room`). The "Machine book" row proves the pattern works when the key exists
(`L.perf.dd_now`). **Work:** emit size, stop-out and headroom per pot.
**Meanwhile:** the row reads *"no sprint-slice distance is emitted"*.

### A4 · merged-portfolio figure → the portfolio section — closes [B-057]
The section showed `net +£650 · max DD -3.4%` over an empty holdings list.
**Work:** emit a combined book figure, or confirm none should exist until
something is allocated. **Meanwhile:** it states that nothing is allocated.

### A5 · run store → the run room — closes [B-018], [B-020]
No run store exists, so the adapter was projecting runbooks and work orders into
the run-history slot. **Work:** emit `runs[]` once an executor exists (see C1).
**Meanwhile:** the section reads *"No runs on record … until an executor exists
(MX-04)"* and `RUNS` is cleared rather than back-filled with fixtures.

---

## Tier B — the vault is not connected to anything (4)

This is the largest single gap in the estate and the blocker on Hussain's stated
goal of retiring Obsidian.

**Measured, with the mandated tool** (`python tools/sectiongraph.py
"$HOME/Documents/AMOS-vault" report`):

```
canonical sections   51
notes with refs      61
reference edges    1080      (§46 alone referenced 258x)
```

**Measured, in the UI:** the whole 590KB page contains **no** `AMOS-vault`, no
`ARCH-06`, no `§NN` and no vault path. The constitution is 17 hand-typed clauses
(`C-1.1 … X-1`) whose ids exist nowhere in the vault; the graph draws 12 nodes
and 12 edges — **1.1% of the edge count, with zero overlap.**

### B1 · a vault emitter — closes [B-042], [B-063]
**Work:** emit ARCH-06's sections as the constitution: id, title, body, status,
and the §-reference edges. `tools/sectiongraph.py` already parses exactly this
and is the mandated answer to "what references §N". **Decision required first:**
does the constitution page render the vault, or does `CL9` remain a curated
front-of-house layer over it? That is a ruling, not an implementation choice.

### B2 · the §-reference graph — closes [B-064]
**Work:** emit the 1,080 edges (or a bounded neighbourhood per section) so the
graph draws the real dependency structure. The link *mechanism* already works —
all 27 `vopen` targets resolve — so this is corpus, not plumbing.

### B3 · drift against the vault — closes [B-015], [B-032]
The drift walk invents six `C-x.y` ids pointing at OneClick paths, three of them
the same file, and reports *"6/6 chains complete · every rule in force has a repo
artefact behind it"* — a total claim over a self-selected six. **Work:** walk the
51 real sections; per section emit **governance-missing** (no clause) and
**repo-empty** (the cited path does not exist or is empty) as distinct states,
which is what Hussain asked the section to answer and what it structurally
cannot today.

### B4 · a rules store the approval writes to — closes [B-044]
`apprR` signs a real receipt and then claims *"Merged into the constitution"*;
`MANDATE` and `RATIFIED` are page constants no code writes to, and the in-memory
`st=1` dies on reload. **Work:** a store an approval commits to — which, if B1
lands, is the vault. **Meanwhile:** the approval queue is empty rather than
filled with inbox items ([B-043] fixed).

---

## Tier C — mechanisms that do not exist (7)

### C1 · the ops executor (MX-04) — closes [B-019] dead code, rules [B-001]/[B-002]
Commands can only oscillate `idle ↔ requested`; the guard is deliberate and its
message honest. The unreachable execution branch has been **deleted** (it walked
to VERIFIED on a timer — the lie the charter forbids). **Work:** a real executor
whose VERIFIED arrives from the venue. **Ruling still open:** whether the two
red sweep checks are retired or made to pass by this build — two evidence
routes, never one act (R3).

### C2 · component check runner — closes [B-029], [B-050]
"Run a check now" claimed *"pass · receipted"*, and the component lab **signed a
receipt** for a sandbox run and a parameter sweep that never happened — false
entries in an append-only ledger. All three now state they are not wired and
write nothing. **Work:** route to `scripts/run_full_assurance.py` and the C9
grader, both of which exist in the OneClick repo.

### C3 · learner report cards — closes [B-053]
`L.learners` is `[]` **and the emitter is right**: `l_emitter.py` lists it among
keys it refuses to invent — *"their shapes demand numbers no store measures yet
— emitting would invent them"*. **Work:** a store scoring the five `L.lq`
questions from held-out drift, update cadence and forgetting curves (H32).
**Meanwhile:** the shelf counts the array and reads *"none yet"* instead of
*"all ✓"*.

### C4 · `alive` cadence history — closes [B-004]
Two of three `L.alive` fields are honest `"not reporting — cadence history not
yet stored"`. **Work:** store the cadence. **Meanwhile:** the key is now bound
and rendered ([B-003] fixed) with those strings shown as emitted.

### C5 · per-crew health probes — closes [B-013], [B-030 partially]
`const PROBES` is nine literal states with a hardcoded warning (`"1 cost family
at 1.3× — fix Fri"`). No per-crew probe key exists. **Work:** emit probe states
per crew. **Severity note:** this is the defect that makes a green tick
impossible to turn red, and it survived the A2 indicator sweep.

### C6 · crew narrative store — closes [B-027]
`POSTS` is three hardcoded posts with the literal timestamps `'2h'`, `'5h'`,
`'yesterday'` — they cannot age. **Correction to the ledger:** addendum 285
records *"crew feed = real checker words"*; the verb ticker did die, **the feed
did not**. **Work:** emit crew posts with real stamps.

### C7 · earned-cap computation — closes [B-035], [B-036], [B-037]
`const APPS` is nine literals; the "slice of earned cap", stop-out, concurrent
families and the "£250 signal" are all `APPS[k]` lookups consulting no cap, no
exam and no cost registry, under copy reading *"how much of each **earned** cap"*.
**Work:** compute appetite from the registry and the T2 budget gate; give
"Sign this plan" a structured schema and a consumer (today it files a free-text
sentence and nothing reads it). **Ruling required:** what "earned" means
formally.

---

## Tier D — content to be written, not wired (2)

### D1 · depth-graded explanations — closes [B-066]
`L` is graded to four levels in all 17 clauses; `why`, `alt` and `enf` are
single strings in all 17. Measured on an open clause: **473 of 654 characters
(72%) are identical at Plain and Everything**, and a Plain reader is shown the
raw assertion `sweep: "gate: leverage is the line"`. **Work: 51 strings** (17 × 3),
written to the standard the existing `L` gradations set. **Sequencing: do not
start before B1 is ruled** — if the constitution comes from the vault, these are
written against the 51 sections, not the 17 clauses, or the work is done twice.

### D2 · per-item lessons — closes [B-025], [B-028 partly], [B-046], [B-052]
Four sites render a general answer where a specific one exists: the feed's learn
button, the trial registry and effect reports, and every one of 358 components.
`learn()` is keyed on a topic shelf `LX[k]`, not on records. **Work:** a lesson
keyed per record. **Partly closed already:** "Why this?" now reads each post's
own `why` ([B-028] fixed), which proves the pattern.

---

## Tier E — rulings, not builds (5)

Surfaced, not resolved. None is an implementation choice.

| # | Question | Entry |
|---|---|---|
| E1 | Retire the two stale sweep checks, or make the executor satisfy them? | B-001, B-002 |
| E2 | Is `check_contract.py` going RED on a second consecutive run a genuine invariant or a checker-ergonomics defect? | B-005 |
| E3 | What shape should the desk panel resolve to? | B-017 |
| E4 | What should the run-room register enumerate, given it currently reads only its own manifest? | B-021 |
| E5 | Which stage vocabulary is canonical — the tester's (`HOLDING_AT_T1`/`REFUSED`) or the UI's? The classifier now accepts both, which is a bridge, not an answer. | B-056 |

---

## Also raised — not a UI defect, but load-bearing

### X1 · the reliability gate guards one metric of ten — [B-055]
Three of eight strategies carry `net: "UNRELIABLE — 54 of 9234 bars implausible
… (R-A1)"`, while `cagr`, `pf`, `maxdd`, `retdd` and `stab` — **computed from the
same series** — render clean. The table shows **PF 99.00** and **Ret/DD
29,278.87** with no flag. **Work (emitter side):** propagate the A1 gate to every
metric derived from a series it has failed. The UI renders the ledger faithfully
([B-054] verified, 0 mismatches), so this cannot be fixed in the page.

### X2 · no verification gate renders a narrow viewport — [B-048]
`verify/playwright.config.js` pins one project at 1920×1080. A **+67px
horizontal overflow at 390px**, present on every page, survived every gate. Now
fixed in CSS, and measured after: 390 = 390, no overflow. **Work:** add a narrow
viewport to the gate matrix, or this class recurs.

---

# ADDENDUM 1 — 2026-09-18, same day: coverage audit and a correction

Raised by Hussain's question: *"will this build order resolve all the issues we
have highlighted so far?"* The honest answer was **no**, and auditing it produced
a correction that makes the remaining work **smaller**, not larger.

## Coverage audit — mechanical, against all 66 register entries

```
register entries                    66
fixed and verified this session     34
named in the build order (v1)       39
in NEITHER                           6  -> B-014, B-033, B-038, B-060, B-062, B-065
```

Of the six: **B-033** is a parent with no separate fix, **B-062** is a verified
non-defect, **B-065** is superseded by B-066 and documented. **Three are real
holes** and are ordered below, together with five entries that were closed only
in part.

## THE CORRECTION — four of these are already emitted, and one v1 item is misfiled

I classified several of these as builds without checking the live ledger. That
was wrong, and it was the same mistake I have now made twice in this session:
reading the code and not the data. Measured just now from `state/L.json`:

```
L.loops.line  "2/3 loops with fresh progress (<3h) · 12 final passes / 2842 judged
               failures · 8 admitted to paper · 0 promoted to live · 7d window:
               0 passes / 477 judged"

L.loops.recs  [["Creation funnel: STARVING",
                "0 passes in 7d / 477 judged (last pass 2026-09-09, 9d ago);
                 toll gate killed 62% of the last 3000 cells;
                 FAILING DOORS: cost_speed_limit 477, sample_sufficiency 476,
                 drawdown_envelope 406"]]

L.edge.missed [["ruled opportunity list",
                "22 entries replayed through stage probers (fix class I) —
                 per-stage receipts in the harness ledger"]]

L.gaps        ["4 cost schedules interim/UNMEASURED — stated gaps carried on every resolve",
               "3 T2 budget(s) NOT VIABLE — e.g. cost floor GBP5,445 exceeds the ceiling GBP1,000",
               "no per-component grade store; no learner-observation store; no
                verdict-maturation store (honest absences)"]

L.changes     [{"t":"Addendum 307: ITEM 8 LEGS 2 AND 3 DONE …","tags":["ledger"],"when":"2026-09-18"}, …]
```

**Consequences:**

- **A1 is misfiled as "the emit is missing".** `L.edge.missed` already carries
  the ruled opportunity list. A1 becomes a **bind**, not an emit. *(v1's A1 text
  is superseded by A6 below.)*
- **Two of the four capabilities Hussain asked for are already emitted** — the
  tries denominator and the failing-gate aggregate, the latter naming the doors
  and their counts. Neither needs a build; both need a surface.

---

## Tier A additions — bind what is already emitted (6)

**A6 · `L.edge.missed` → the "Edges we missed" section** — closes B-040
Supersedes v1's A1. The section still renders three literals. Bind it. Note
`L.edge.pred` and `L.edge.gaps` carry honest absences that belong beside it.

**A7 · `L.gaps` → the five priced gaps** — closes B-038
The money page's five gap rows are literals and three of their actions are
toasts that assert facts about the world (*"Vendor quotes requested"*, *"Test
fire scheduled"*, *"The continuity form … drafted"*) that nothing can check.
`L.gaps` carries three real, cited gap statements. Bind it; drop the asserting
toasts to honest statements.

**A8 · `L.changes` → a changes surface** — closes B-012 (second row)
`L.changes` is live and carries dated addenda (306, 307 — today). The "What
changed" row still toasts *"Not built: there is no changes page yet."* Build the
surface; the data is waiting.

**A9 · `L.loops.line` → the tries denominator on the strategies page** — closes B-060 (1)
The databank shows 8 strategies and never says they sit against **2,842 judged
failures / 12 final passes**. One line, already emitted.

**A10 · `L.loops.recs` → the failing-gate aggregate** — closes B-060 (3)
The exact question asked — *"what gates are we failing"* — is emitted with
counts: **cost_speed_limit 477, sample_sufficiency 476, drawdown_envelope 406**,
plus *"toll gate killed 62% of the last 3000 cells"* and *"Creation funnel:
STARVING"*. It appears on no strategy surface.

**A11 · Split `asOf` in the emitter** — closes B-009 at source
`asOf` packs two dates (`"Fri 18 Sep, 14:30 · tester cycle 2026-09-03"`). The UI
now reads `L.meta.emitted_at` instead, so the symptom is gone — but one key
carrying two dates is the defect, and the next consumer will make the same
mistake.

---

## Tier C additions — mechanisms still missing (4)

**C8 · The shadow gate-calibration surface** — closes B-060 (4)
The largest of the four. A front-end sandbox for calibrating gates: where each
threshold came from, what it refuses, and what moving it would have done.
Existing machinery: `research/monte_carlo.py`, `hansen_spa.py`'s `spa_decompose`
("which model won, and how far short the bar was"), the shadow bench.
**Needs Hussain's specification before any build.**

**C9 · Learning-from-failures surface** — closes B-060 (2)
Distinct from A10: A10 says *which door*, this says *what was learned*. Blocked
behind C3 (the learner store) — the measurement must exist first.

**C10 · Crew shadow surfaces** — closes B-014
26 of 43 crew controls are `moment()` toasts — *"Check ran in the sandbox"*,
*"Read-only — look at everything, change nothing"*, per-crew shadow blurbs.
Overlaps C2 (the check runner); the read-only inspectors are their own build.

**C11 · Ledger-backed inbox state** — closes B-022 fully
Read / saved / archived now persist per device via `LS72` and the page says so.
A real store means it survives a device change and can be read back.

---

## Open questions carried, not answered (2)

**Q1 · Why is `L.tasks` empty?** — B-026
I guarded the crash and said at the time the empty list was the real finding. It
is still unanswered. `adPending()` now admits only items with a real diff, so
the queue is honestly empty — but nothing explains why no task is ever emitted.

**Q2 · Per-part measurement coverage** — B-031
`PARTREP` is demoted below the honest default, so an unmatched part now reads
"not measured". **How many of the 358 do?** Not measured. Worth knowing before
deciding whether the fallback should exist at all.

---

## SCOPE LIMIT — stated so it is not mistaken for coverage

This register covers **the pages walked in this session**: home, feed, ops,
parts, rules, const, strat, gaps, crew, data.

**Ten pages were never audited:** trade, look, sharia, settings, chart, edge,
analytics, calendar, shadow, work. Ledger addendum 284 separately records that
its own audit left **42 of trade's 102 controls unclicked** (plus parts 9,
const 2), and *"unclicked is not the same as working"*.

**So: completing every item in this build order closes every issue we have
found. It does not close every issue that exists.** The honest next step, if the
goal is completeness, is to walk the ten unaudited pages the same way.

Nothing here covers defects in the OneClick backend that the UI does not
surface; that is a different register.

---

# DEFERRED BY RULING — Hussain, 2026-09-18

Two whole-estate jobs were raised and **deliberately parked**. Recorded here so
they are not mistaken for oversights, and not restarted without a decision.

**D-1 · The ten unaudited pages.** trade, look, sharia, settings, chart,
analytics, calendar, edge, shadow, work. Never opened in this session's walk;
their controls, numbers and sources are unchecked. Ledger addendum 284 notes its
own audit left **42 of trade's 102 controls unclicked**, and that *"unclicked is
not the same as working."*

**D-2 · The OneClick backend itself.** This register only asks *"does the screen
match the ledger?"* It never asks *"is the ledger right?"* A wrong figure the UI
renders faithfully is invisible to every check here. One such case surfaced by
accident and is filed as X1 — a profit factor of 99.00 and a Ret/DD of 29,278.87
published from a series the emitter had already flagged UNRELIABLE.

**Ruling:** *"for now make a note of it and let's just focus on the problems I
have highlighted."* Work continues on the 66 in `UI_BROKEN_LIST.md` only. These
two resume on Hussain's word.

---

# ADDENDUM 2 — 2026-09-18, third session: rulings resolved, Tier A closed out

**E1, E5, B1 — SELF-RESOLVED**, each with its grounds in `research/R-RULINGS.md`
and its residual named for Hussain: E1 is on the §46.3 pre-stage-exit review
(a removal and a repair-with-verdict-move); E5's fixture migration is CR-028;
B1's overlay-prose question and body route are CR-029.

| Item | Was | Now |
|---|---|---|
| A2 | emit the chain hash | **DONE** — `receipts.recent[].hash/prev_hash/seq`; chain listed with `inspC` |
| A3 | emit pot distances | **bind DONE** to `L.envelopes`; **A3b NEW:** per-strategy R-CL-16 stop-out distance, `research/drawdown_limit.calculate` per paper leg — emitter build |
| A4 | emit or confirm none | **confirmed none** until allocation; paper book shown beside, labelled |
| A5 | emit `runs[]` | blocked on C1 (unchanged) |
| A11 | split `asOf` | **DONE** — `meta.tester_cycle`; `loops` is closed by the schema |
| B1 | ruling | **emitter DONE** (`L.vault`: 51 sections / edges / notes / hottest / orphans); UI bind is Tier B's next act |
| **A12 NEW** | — | `inputs` id minting belongs to the bridge (B-073): assign the id on POST, return it; the page stops deriving ids from the chain count |
| **A13 NEW** | — | a `--plant-*` exists for every property; **a forbidden string must be measured against the page before it is listed** (the "£23 of room" lesson) |

**Deferred by ruling, still:** D-1 (trade/look/sharia/settings/chart/analytics/
calendar/edge/shadow/work) — three `Sep 16` literals and one `£150 in the
sprint pot` literal were SEEN on trade/shadow by a global scan and left as
found. D-2 unchanged; one OneClick note recorded: `PROMOTED`, `DEMOTED`,
`HOLDING` are in the checker's known set and have no writer.

---

# ADDENDUM 3 — 2026-09-18: Tier B closed

| Item | Now |
|---|---|
| B1 vault emitter | **DONE** (CR-029 signed; body route lawful, law 1 amended) |
| B2 §-reference graph | **DONE** — typed `cite` edges, 51 section nodes, findings in words |
| B3 drift against the vault | **DONE** — per-section walk; 7 uncited, 6 unpinned named live |
| B4 rules store | **DONE** — the inputs ledger, projected; no vault writer; `_cr_counts` first-line blindness fixed |
| D1 depth-graded strings | **unblocked** — written against sections (13 keyed); still content work |
| **B5 NEW** | the 7 sections no repo artefact cites (§26, §38, §42, §45, §47, §48, §49): each is a citation gap or a mechanism gap — one work order each, owner: the nightly (H35a's class) |
| **B6 NEW** | the 6 implemented-unpinned sections: a test citing each, or a stated reason none is owed |

Tier C stands as listed (C1 executor, C2 check runner, C3 learners, C4 alive
cadence, C5 crew probes, C6 crew narrative, C7 earned cap, C8 gate-calibration
surface (needs Hussain's spec), C9, C10, C11).

*Dated append, 2026-09-19 (OneClick addendum 317):* rulings given — **E2**
genuine invariant, made to say so; **E3** route to the owning page; **E4**
the register enumerates the emit's absences; **C7** earned = the T2 gate's
viable ceiling (today £0 everywhere, said so); **C8** read-only replay per
door, no threshold changeable from the page. Each is now a build.

*Dated append, 2026-09-19:* E2, E3, E4 built and closed; C7 built (earned =
viable ceiling); C8 first shape built. **C8b NEW:** persist per-door values
and thresholds in the judged rows so the ±1-step replay becomes computable.
**B-036** (structured sign-plan schema + consumer) remains.


# ADDENDUM 4 — 2026-09-19, fourth session: C1 the executor DONE; A12 DONE; two new CRs

| Item | Now |
|---|---|
| C1 executor (MX-04) | **DONE** — `research/R-C1-executor.md`; OneClick `runtime/command_executor.py` + `scripts/loop_executor.py` (daemon `executor`) + `_runs` emit + emit lock; charter run room renders `L.runs`, the signature is a distinct act on the context packet; **CR-031 PROPOSED** (`runs`) |
| A12 bridge-assigned input ids | **DONE** — pulled forward (the executor keys runs on the input id); **CR-032 PROPOSED**; found and fixed **B-074** on the way (every page signature had been refused 422) |
| A5 run store → the run room | **UNBLOCKED and bound** — `runs.recent` IS the run store; the honest empty stays when the store is absent |
| B-001's BLOCKED intent (E1) | the venue-bearing harness now carries it: mc_render PR12 renders a served VERIFIED run and `--plant-runs` goes RED; the live proof signs CMD-006 through the real bridge and watches the executor mint VERIFIED with its chain receipt |
| **B-075 NEW → FIXED** | six unmeasured ETA literals on the command rows — the measured last duration renders |
| C8b, B-036, B5/B6, A3b, D1 | unchanged; next in order |

**Surfaced for Hussain with CR-031 (defaults built):** whether artefact-witness
+ chain receipt may spell VERIFIED for a run, or runs stop at EXECUTED +
receipt; the a-priori figures (poll 5 s, validity 24 h, per-command timeouts,
heartbeat stale after 3 intervals); CMD-004 mapped to the whole nightly
because no standalone grader exists; CMD-005 refused with the reconciler's
real state.

**Not started, by design:** running CMD-001..004 live from this session (each
is a real operational run with side effects the owner schedules — the sample
pass used CMD-006, the pack export, which is what the page reads anyway).


# ADDENDUM 5 — 2026-09-19, fourth session (continued): B-036 DONE; C8b deferred on ownership

| Item | Now |
|---|---|
| B-036 structured sign-plan + consumer | **DONE** — `research/R-B036-plan.md`; reader `reporting/plan_projection.py` (bounds, expiry, revoke), `L.plan` (**CR-033 PROPOSED**), the money page reads it back, MC gate + plant, live pass signed and revoked |
| the executor as ledger watcher | **DONE** — any signed input reaches `L` within seconds (was: the next hourly pass) |
| provisional input ids | page-side `inp-p…` until CR-032's bridge answers (B-076) |
| C8b | **deferred this session on OWNERSHIP** — `scripts/loop_background.py` is the concurrent backend session's, uncommitted; next charter session |
| B5 / B6, A3b, D1 | next in order |

**Surfaced with CR-033:** the 90-day validity; the bounds; whether `stop_dd`
/ `slots` bind anything before an allocator exists (default: carried, read
by nothing, said so).


# ADDENDUM 6 — 2026-09-19, fourth session (continued): A3b DONE

| Item | Now |
|---|---|
| A3b per-strategy R-CL-16 stop-out distance | **DONE** — `research/R-A3b-stopout.md`; `testing/stopout_distance.py` (the ruled calculator, two floors, seed), `L.stopouts` (**CR-034 PROPOSED**), the kill board lists every paper leg; every live leg unmeasured today, proven on a planted leg |
| B5 | deferred with C8b on ownership (health package / creation loop are the backend session's) |
| B6 | next |
| D1 | after B6 |

**Surfaced with CR-034:** the seed; whether the T2 station should persist the
per-leg figure it could compute (default: the projection, memoised).


# ADDENDUM 7 — 2026-09-19, fourth session (continued): B6 DONE by reading; the walk corrected (B-077)

| Item | Now |
|---|---|
| B6 | **DONE** — two sections (§12, §50) were already pinned and the tests now cite them; four were the walk over-counting other documents' numbers and recorded misnumberings — no test owed, reason stated (register) |
| **B-077 NEW → FIXED** | the walk excludes another document's §N, recorded misnumberings, and its own module and pins; live "pinned by no test" is 0 |
| B5 | now 8 uncited sections (§10 joined honestly: its only citation was the walk's own pins file) — deferred with C8b on ownership |
| D1 | next |


# ADDENDUM 8 — 2026-09-19, fourth session (continued): D1 DONE

| Item | Now |
|---|---|
| D1 depth-graded explanations | **DONE** — 153 new strings against the keyed sections and records, Technical kept verbatim; `gr()` / `grAll()`; sweep +3; PR15 + `--plant-depth`; B-066 re-measured 72% → 0% |
| D2 per-item lessons | unchanged (Tier D) |
| B5, C8b | deferred on ownership |
| Tier C remainder (C2, C3, C4, C5, C6, C9, C10, C11) | as listed |


# ADDENDUM 9 — 2026-09-19, fourth session (continued): C8b DONE

| Item | Now |
|---|---|
| C8b persist door values; compute the replay | **DONE** — `door_records` on the judged row, `door_replay` in the emitter with declared steps (a priori, surfaced); live rows fill from the daemon's next judged cell |
| B5 | now unblocked on ownership (the backend tree is committed) — next |
| D2, Tier C remainder | after B5 |

**Surfaced:** the per-door replay steps (`DOOR_STEP`), a priori — a ruling
if the replay is ever read as more than a read-only sensitivity.


# ADDENDUM 10 — 2026-09-19, fourth session (continued): B5 DONE

| Item | Now |
|---|---|
| B5 uncited sections → work orders | **DONE** — leg (d) of the nightly's vault check; eight section-keyed findings on the live dry read; orders file once at the next nightly |
| Remaining on this register | D2 (per-item lessons); Tier C: C2 check runner, C3 learners, C4 alive cadence, C5 crew probes, C6 crew narrative, C9, C10, C11; Q1/Q2; B-076 (Hussain); the five proposed CRs' signatures |


# ADDENDUM 11 — 2026-09-19, fourth session (continued): D2 DONE

| Item | Now |
|---|---|
| D2 per-item lessons | **DONE** — `L.lessons` (**CR-035 PROPOSED**), per-record LEARN on strategies, the two shelves, every component, every inbox item; absence stated where no record-keyed lesson exists |
| Tier C remainder | C2 check runner, C3 learners, C4 alive cadence, C5 crew probes, C6 crew narrative, C9, C10, C11 — next |
| Q1 / Q2, B-016 class (evidence points), B-076 | open |


# ADDENDUM 12 — 2026-09-19, fourth session (continued): C4 DONE

| Item | Now |
|---|---|
| C4 alive cadence history | **DONE** — `watcher.append_cadence` + `_alive` median/worst over 24 h; first live row at the next watcher cycle |
| C2, C3, C5, C6, C9, C10, C11 | remaining Tier C |


# ADDENDUM 13 — 2026-09-19, fourth session (continued): C5 and C6 DONE

| Item | Now |
|---|---|
| C5 per-crew health probes | **DONE** — `L.probes` (**CR-036 PROPOSED**): the nightly receipts folded per crew per lens; the supervisor band gets probes; MC gate `scripts/mc_crew_probes.py` |
| C6 crew narrative store | **DONE** — `L.posts` (**CR-037 PROPOSED**): one post per crew from its own ledger, stamp verbatim; steers stay first |
| B-078 page-side `L.learned=` literal + one rulings stamp | NEW, OPEN — next small item |
| C2, C3, C9, C10, C11 | remaining Tier C (C9 behind C3) |


# ADDENDUM 14 — 2026-09-19, fourth session (continued): B-078 DONE (page side)

| Item | Now |
|---|---|
| B-078 page-side `L.learned=` literal | **DONE** — assignment deleted; rows are fixture data; `lrnAge` from the row's own stamp against `meta.emitted_at`; `lrnCrew` maps loop → crew; **CR-038 PROPOSED** for the fixture rows' shape |
| C2, C3, C9, C10, C11 | remaining Tier C (C9 behind C3) — C2 next |


# ADDENDUM 15 — 2026-09-19, fourth session (continued): C2 DONE

| Item | Now |
|---|---|
| C2 component check runner | **DONE** — bounded envelope args on the executor; CMD-007 / CMD-008; `probes.components` cards; **CR-039 PROPOSED**; MC gate `scripts/mc_command_args.py` |
| B-031 the `'Universe map':[…]` figure table | OPEN — unreferenced now; a delete plus a source check |
| C3 learners, C9 (behind C3), C10, C11 | remaining Tier C |


# ADDENDUM 16 — 2026-09-19, fourth session (continued): B-031 DONE

| Item | Now |
|---|---|
| B-031 frozen figure table | **DONE** — `PARTREP` deleted; sweep +1 (352) |
| the engineer-lens feed rows (`fEngineer`, literal incidents) | OPEN — same class as C6, the engineer lens; next small item |
| C3 learners, C9 (behind C3), C10, C11 | remaining Tier C |


# ADDENDUM 17 — 2026-09-19, fourth session (continued): B-080 DONE

| Item | Now |
|---|---|
| B-080 the four non-owner feed lenses | **DONE** — each reads its emitted keys, states absence; sweep +6 |
| C3 learners, C9 (behind C3), C10, C11 | remaining Tier C |


# ADDENDUM 18 — 2026-09-19, fourth session (continued): C11 DONE

| Item | Now |
|---|---|
| C11 ledger-backed inbox state | **DONE** — `L.inboxState` (**CR-040 PROPOSED**); marks are signed preference records; MC gate `scripts/mc_inbox_state.py` |
| C3 learners, C9 (behind C3), C10 | remaining Tier C |


# ADDENDUM 19 — 2026-09-19, fifth session: C3 DONE

| Item | Now |
|---|---|
| C3 learner report cards | **DONE** — `L.learnerCards` (**CR-041 PROPOSED**): the H32 receipts folded per learner, newest heavy day, five answers with an explicit unmeasured state, the estate's word; `learners` derived from the same fold; the creation analyzer names all five questions and grades the tier budget from its own plan ledger; MC gate `scripts/mc_learner_cards.py`; runner `scripts/run_learner_measurement.py` |
| C9 learning-from-failures surface | unblocked (the measurement exists) — next |
| C10 read-only inspectors | after C9 |
| Q1 / Q2, B-016's evidence-points currency, B-076 (Hussain) | open |
| CR-031 … CR-041 signatures | Hussain |


# ADDENDUM 20 — 2026-09-19, fifth session: C9 DONE

| Item | Now |
|---|---|
| C9 learning-from-failures surface | **DONE** — `L.failureLearning` (**CR-042 PROPOSED**): one line per mechanism from its own record, learned only where the effect is measured; on the strategies page under A9/A10; MC gate `scripts/mc_failure_learning.py` |
| C10 read-only inspectors | next (the last Tier C item) |
| Q1 / Q2, B-016's evidence-points currency, B-076 (Hussain) | open |
| CR-031 … CR-042 signatures | Hussain |


# ADDENDUM 21 — 2026-09-20: the follow-ups C3 and C9 surfaced, consolidated in one place

*Why this addendum exists:* the items below were on the record but scattered
across two research notes' "recorded, not built" sections, two CRs' "surfaced"
sections and two ledger addenda; addendum 20 named only C10, Q1/Q2, B-016,
B-076 and the CRs. A successor working from this file alone would have missed
five of them. Each row names its class, what exists today, where it was first
recorded, and a default order (a default, not a ruling — Hussain may reorder).

| # | Item | Class | What exists today (measured) | Where it was surfaced | Default order |
|---|---|---|---|---|---|
| F1 | **C10 · crew shadow surfaces** (B-014) | BUILD, research first | 26 crew-page controls are `moment()` toasts; `CREWLIVE` is a literal pulse engine on the same row | build order Tier C; R-C5C6 §6; R-C2 §6 | next session |
| F2 | **Q1 · why `L.tasks` is always empty** (B-026) | DIAGNOSIS, may become a build | the queue is honestly empty (`adPending` admits only real diffs); no store explains why no task is emitted | build order "Open questions carried" | after C10 |
| F3 | **Q2 · per-part measurement coverage** (B-031) | MEASUREMENT | unmatched parts read "not measured"; how many of the registry's parts are measured is itself unmeasured | build order "Open questions carried" | after C10 |
| F4 | **Five spec learners with no analyzer** — edge map regime weights, family conventions, allocator slot-score weights, owner calibration (Train), goal contract versions | BUILD ×5, each its own research | `bg_regime_dials.json` all 0.0 with no history; no family-conventions store; 0 allocator batches in `data/tester/telemetry.jsonl`; no owner-calibration series; `goal_contract.json` has versions but no update rule to grade | R-C3 §1/§6; CR-041 "Surfaced"; `L.learnerCards.unmeasured_learners` names them live | one per session, allocator slot-score weights first (its scheduler exists: `testing/scheduler.py`) |
| F5 | **A lessons-resolution mechanism** | BUILD, research first | 949 REAL lessons filed, `resolved` true on 0; the router names a route on 1; nothing closes a lesson | R-C9 §1/§6; CR-042 "Surfaced"; `L.failureLearning` lessons line reads *recorded only* | after F4's first item |
| F6 | **H33 process roots ↔ findings gap classes** | RULING (Hussain) | `PROCESS_ROOTS` keyed by process class (stale_locator …); findings keyed by gap class (G7 210 · G5 60 …); 0 H33 receipts on the ledger; no class can escalate | R-C9 §1/§6; CR-042 "Surfaced" | raise with the CR signatures |
| F7 | **CMD-009 · run the learner measurement from the run room** | BUILD, small | `scripts/run_learner_measurement.py` exists and files receipts marked manual; no executor map entry | R-C3 §6; CR-041 "Surfaced" | with C10 or any small slot |
| F8 | **Retire the curated `remedy` / `effects` keys** | CR (contract) | both are hand-typed record restatements in the emitter (their own docstrings say a store does not exist); `failureLearning` now reads the stores | R-C9 §1/§6; CR-042 | after CR-042 is signed |
| F9 | **B-016 · evidence-points currency** | RULING (Hussain) | open since 2026-09-18 | build order, successor prompt | with the CR signatures |
| F10 | **B-076 · the stale elevated bridge** (pid 11260 beside 13204 on 8787) | ACTION (Hussain) | every live POST this and last session was answered under the page's provisional id | ledger addenda 334, 337, 338 | before the next live POST proof |
| F11 | **CR-031 … CR-042 signatures** | RULING (Hussain) | twelve additive keys emitted and rendered; fixture and contract unchanged until signed | `contract/changes/`, CHARTER.md index | Hussain's |
| F12 | **The emitter's paused writer** (observed 2026-09-19 19:36–19:56) | DIAGNOSIS, not claimed as a defect | seq minted once with no L.json write; no violations file; a hand emit succeeded; the daemon was back on cadence by 20:30 | ledger addendum 338, dated note | if it recurs |

Rules that bind every row: R1 (state the basis with the figure), R2 (close
with a dated disposition the moment the evidence completes; check for an
existing disposition before raising a ruling), R3 (name the gap, build the
gap not the check, never change a check in the same act). BUILD rows follow
the per-build routine in `research/SUCCESSOR_PROMPT.md` §7. RULING and ACTION
rows are Hussain's: implement the stated default, mark provisional, surface.


# ADDENDUM 22 — 2026-09-20, sixth session: C10 DONE (addendum 21 row F1)

| Item | Now |
|---|---|
| F1 · C10 crew activity surfaces | **DONE** — `L.crewActivity` (**CR-043 PROPOSED**): per crew three figures, the newest rows of its own ledger (stamp verbatim, repeat count) and rows per day ending at the store's newest day, each with its source; the incident, the drill and the quarantine from the health estate's own records; two ruled dated boundaries; `CREWLIVE`, the random sparks, the fictional incident, the "41 s" and the literal heartbeat medians are gone; MC gate `scripts/mc_crew_activity.py`; `research/R-C10-crew-activity.md` |
| B-014's count | re-measured: 102 controls on the owner lens, 2 toasts (both honest "being built"); the register entry's basis was pre-C2 |
| **F13 NEW** | the HOME page's own literal copy — "Everything is okay." (family lens) and "measured: median 6 m 40 s, worst 11 m 12 s" (the `ok` status narrative) — seen by C10's source scan, outside the crew page; same class as C10, a small bind to `L.status` / `L.alive` |
| **F14 NEW** | sub-day activity per crew: the fabric ledger, the tester's progress ledger and the harness ledger stamp a DAY; a finer series needs the loops to stamp their rows (backend track) |
| F2 Q1, F3 Q2, F4, F5, F7 | next, in addendum 21's order (note for F2: on 2026-09-20 `L.tasks` was NOT empty — one task, the 12 draft CRs awaiting signature; the diagnosis should start from that emit) |
| F6, F8, F9, F10, F11, F12 | Hussain's / conditional, unchanged (F10: two listeners on 8787 counted again today, pids 11260 and 13204; nothing was posted) |

*Dated note, 2026-09-20 (addendum 22, F13):* the home page also carries `one twitchy test quarantined — replacement · this week` (its own Degraded row, line 1350 of the page) — the same class; mc_render's first C10 run listed it and "Everything is okay." as forbidden source patterns and went RED on the HOME page's copies, so both were measured present and un-listed (A13). F13 now names three literals.

# ADDENDUM 23 — 2026-09-20, sixth session: F2 (Q1) DONE

| Item | Now |
|---|---|
| F2 · Q1 why `L.tasks` is empty | **ANSWERED** (`research/R-Q1-tasks.md`): its only source was the unsigned-CR count, empty on 2026-09-18 because every CR was signed; **BUILT**: `reporting/owner_tasks.py` adds the OPEN work orders whose newest closure-chain row is runbook fix class I (input from Hussain) — one today, open eleven days; MC gate `scripts/mc_owner_tasks.py`; sweep +2 |
| F13 | + `guide()`'s "Next check: Friday 17:00." (home guide card) — four home-page literals now named |
| **F15 NEW** | a richer `tasks` shape (`src`, `id`, `class`) — a CR for Hussain; the words carry the source today |
| F3 Q2, F4, F5, F7 | next, in order |

# ADDENDUM 24 — 2026-09-20, sixth session: F3 (Q2) DONE

| Item | Now |
|---|---|
| F3 · Q2 per-part measurement coverage | **MEASURED and BUILT** — `L.partCoverage` (**CR-044 PROPOSED**): tested 280 · named by a graded capability 112 · receipted by module 3 · named by none 276, of 388, per crew (Make 11/116, Prove 12/120); on the parts page under the registry; MC gate `scripts/mc_part_coverage.py`; `research/R-Q2-part-coverage.md` |
| **F16 NEW** | overridden definitions that render nowhere: `function vParts` (line ~3382) and the first `crew67=function` (~3229) are shadowed by later redefinitions; `adParts()` / `APARTS` are read by nothing since C2 — a deletion with a source check, one small slot |
| **F17 NEW** | a module ↔ spec-component map (the fifty component receipts cannot count as a coverage ladder until `COMPONENTS` names implementation refs) — the backend track's |
| F4, F5, F7 | next, in order |

# ADDENDUM 25 — 2026-09-20, sixth session: F4 (allocator slot-score weights) DONE

| Item | Now |
|---|---|
| F4 · allocator slot-score weights | **DONE** — `health/allocator_learning.py` reads the scheduler's own records (envelope git versions, `ALLOC-` batch rows, the paper book's matured n); disciplined graded against batch / phase boundaries, not_frozen only with evidence pending, the rest SKIPPED and named until the first batch; a fourth card on `L.learnerCards` (crew PR); MC gate `scripts/mc_allocator_learning.py`; `research/R-F4-allocator-learner.md`. Live: 21 manual receipts, the card folded at seq 7563 |
| F4 · remaining | four learners uncovered: edge map regime weights (next — `bg_regime_dials.json`, fifteen dials all 0.0, no history), family conventions (no store), owner calibration (no series), goal contract versions (versions, no update rule) — one per session |
| **F18 NEW** | a structured counterfactual allocation table beside each `ALLOC-` batch (the scheduler records prose) — needed before the allocator's `improving` can be measured; backend track |
| F5, F7 | next, in order |

# ADDENDUM 26 — 2026-09-20, sixth session: F7 (CMD-009) DONE

| Item | Now |
|---|---|
| F7 · CMD-009 | **DONE** — `run.learners` in the executor map (arg-less; witness: the summary file); the parts page's learners shelf STAGES it, the signature is the act; **CR-045 PROPOSED**; sweep +5 (397 → 402); mc_render PR25 + `--plant-measure`; `research/R-F7-cmd009.md`. No live POST proof until F10 |
| **F19 NEW** | a bounded per-loop argument for CMD-009 (`--loop`) — a runner change first, then the C2 shape |
| F5 | next (research first: what "resolved" means per lesson cause — intake_mismatch 746, data_revision 203) |
| F4 remaining | edge map regime weights next session |

# ADDENDUM 27 — 2026-09-20, sixth session: F5 DONE; the session's build rows closed

| Item | Now |
|---|---|
| F5 · lesson resolution | **DONE** — `testing/lesson_resolution.py`: a lesson closes only by its cause's rule on a later record (a regenerated scorecard row; a later parity-OK day), its own append-only store written by the tester loop each cycle, dated by the evidence; the lessons ledger carries no resolution field (C9's line read one that never existed — corrected); live: 209 closed, 767 open, 0 unruled; MC gate `scripts/mc_lesson_resolution.py`; `research/R-F5-lesson-resolution.md` |
| **F20 NEW** | de-duplicating lesson ids (one per strategy per cause with a `last_seen`) — the two writers file one row per cycle while a defect persists (108 for one halt); a writer change, backend track |
| **F21 NEW** | per-item resolution on `L.lessons` (D2): a small bind reading the resolution store |
| Session's build rows | F1, F2, F3, F4 (first learner), F5, F7 — DONE. Remaining BUILD: F4 × 4 learners (edge map regime weights next). RULING/ACTION (Hussain): F6, F8, F9, F10, F11. Conditional: F12. New this session: F13–F21 |

# ADDENDUM 28 — 2026-09-22: the five rulings taken one by one; each row's new class (Hussain: "keep this in the build order for now")

| # | Item | Was | Now | Basis |
|---|---|---|---|---|
| F6 | H33 process roots ↔ gap classes | RULING | **BUILD** — `escalate` counts the findings' gap classes too; a recurring gap class escalates with root "unmapped" (visible, never a skip); G8 → code_ahead_of_spec; no other mapping ruled | ratified 2026-09-22; OneClick ledger dated ruling under addendum 345 |
| F8 | retire the curated `remedy` / `effects` keys | CR | **BUILD after a removal CR** — CR-042 is signed; propose the removal CR, then the emitter and page drop the two keys | ratified 2026-09-22 |
| F9 | evidence-points currency (B-016) | RULING | **BUILD (small, charter)** — drop the EVP counter and every award sentence; a sweep check that no control awards a score; a forbidden-source entry measured before listing | ratified 2026-09-22: "drop it" |
| F10 | the stale bridge listener (B-076) | ACTION | **PENDING Hussain's elevated shell** — `Stop-Process -Id 11260 -Force`; the unelevated attempt was refused; verify one listener on 8787 afterwards | ratified 2026-09-22 |
| F11 | CR-031 … CR-045 signatures | RULING | **DONE** — signed as a batch 2026-09-22 (status lines, index, audit GREEN) | — |
| **F22 NEW** | the contract bump 1.11.0 → 1.12.0 | — | **BUILD (design side)** — the fifteen signed keys into `l.schema.json`'s required set and the in-page fixture (`scripts/extract_contract.py`, never mid-task); check_contract must stay GREEN against the live emit | follows F11 |

Order is unchanged until Hussain adds the items the previous session highlighted; nothing here starts on its own.

# ADDENDUM 29 — 2026-09-22: EVERYTHING highlighted on the record and not yet a row, consolidated (Hussain: "everything that has been highlighted")

*Sources swept:* the register's 80 entries against its disposition tables and FIXED headings (every entry not closed there is closed by a build-order row marked DONE, except the three named below); the build order's own X1/X2 and the D-1/D-2 deferral; every research note's "Recorded, not built" list (C1, C2, C3, C5/C6, C9, C10, Q1, Q2, F4, F5, F7, A3b, B-036); the ledger's "DEFECTS FOUND" dated notes (addenda 338–345); and the estate's own newest-day RED/AMBER receipts (2026-09-22: 26 distinct component × checker pairs) — which the register never held because it only ever asked "does the screen match the ledger?". Rows F12–F22 already exist and are not repeated. Each row: class, what exists (measured), where raised, default order. Nothing starts on its own.

**A · Charter track (the page and its gates)**

| # | Item | Class | What exists (measured 2026-09-22) | Where raised | Default order |
|---|---|---|---|---|---|
| F23 | **X1 · the A1 reliability gate propagates to every metric derived from a failed series** | BUILD (emitter side, `scripts/measure_strategy_metrics.py`) | S-BG-7903 renders `net: UNRELIABLE — 866 of 9,561 bars implausible` beside PF 99.00 and Ret/DD 29,278.87 unflagged; S-BG-7900 the same with PF 29.99; the page renders the ledger faithfully (B-054), so only the measurer can fix it | build order X1 / B-055 | **1st** — a wrong figure published as clean is load-bearing |
| F24 | **X2 · a narrow viewport in the gate matrix** | BUILD (harness) | `verify/playwright.config.js` pins one project at 1920×1080; mc_render runs at 1600×1000; the 390-px overflow (B-048) was fixed in CSS and no gate would catch its return | build order X2 / B-048 | after F23 |
| F25 | **the metamorphic pin reads live, moving stores** | BUILD (OneClick test harness) | `tests/test_l_metamorphic.py` builds twice from the live root while the loops write; it flaked in the F2 run (failureLearning moved) and twice on 2026-09-19 (addendum 312 class); the successor rule is "rerun alone" — a pair built from ONE frozen snapshot cannot flake | ledger addenda 312, 339, 341 | after F24 |
| F26 | **the dossier's REPORT CARD never opens live** | DECISION (Hussain) | it opens only for a registry row flagged learner; the live census flags none (learners are estate concepts, not modules) — delete the section, or key it to `L.learnerCards` by crew | R-C3 §6 | with F22 |
| F27 | **the fixture's nine invented learner rows** | CR (folds into F22) | `learners` fixture rows ("Regime reader", "Crowding proxy" …) with invented ticks; a fixture key is a contract key | R-C3 §6; CR-041 | inside F22 |
| F28 | **HE's probes fold the estate-wide lenses (ARCHITECTURE, DOUBLE_LOOP, HARMONY)** | RULING (Hussain) | built as: every lens with a receipt on a crew's components shows, so the estate-wide ones appear under HE; a different placement is a ruling | R-C5C6 §6 | with the next rulings |
| F29 | **a single-points-of-failure register** | RULING (Hussain) | no store; the engineer lens now states the absence; whether one belongs (and who writes it) is a ruling | R-C10 §6 | with the next rulings |
| F30 | **`gDo()` signs a task's sentence as an input** | DIAGNOSIS | for a class-I order the signature records that it was seen, not the ruling itself; a "seen" record is honest but a reader may take it for the ruling — the button's caption should say which | R-Q1 §6 | with F9 (same page) |
| F31 | **the two deferrals** — D-1 the ten unaudited pages (trade, look, sharia, settings, chart, analytics, calendar, edge, shadow, work; 42 of trade's 102 controls unclicked) and D-2 the backend register | RULING (Hussain) — the deferral of 2026-09-18 said "resume on Hussain's word" | untouched since; the shadow page's page-side exam verdicts and literal `RECS`/`CLOCKS`/`WIG` were seen by C10 and left | build order D-1/D-2 | **if lifted:** one page per session, the same walk as the first ten |

**B · Backend track (the estate's own highlighted findings — the nightly's newest day, 2026-09-22; work orders OPEN 526 against the H28 cap of 8, closed 0)**

| # | Item | Class | What exists (the receipt) | Default order |
|---|---|---|---|---|
| F32 | **T0 parity RED** — 8 of 82 parity rows not PARITY_OK (S-BG-7685 flipping since 2026-09-09; 230 lessons filed, none closable until a day reads OK) | BACKEND (tester / data) | component 34 CORRECT RED; the lessons store F5 built shows exactly this backlog | 1st of B |
| F33 | **review debt** — 358 instruments admitted pending review (function screen or lookthrough owed), AMBER every run since 2026-09-09; the one class-I work order (WO-2026-09-09-0003) F2 surfaced | BACKEND + Hussain's input | component 2 CORRECT AMBER; on the guide card since F2 | 2nd |
| F34 | **PRODUCTIVE 3-sigma bands stale** — targeting rows 120 vs band [38.95, 75.05] (the table was re-ruled to K=120), fabric looks 10,860 vs [7,223, 10,740], frontier 35 vs [26.5, 34.5], registry rows 13 vs [5.4, 8.8], parity rows 82 vs [17.7, 42.0] — eight components AMBER on bands measured before the estate grew | BACKEND (health calibration) | components 4, 5, 7, 8, 9, 14, 15, 16, 17, 33, 34 PRODUCTIVE AMBER | 3rd — a band that never re-bases turns growth into alarm |
| F35 | **ALIVE provisional deadlines** — judge gates 24.6 d vs a measured deadline of 19.8 d; edge screen and trial registry at 0.08 d vs 0.08 d | BACKEND (health calibration / the judge's cadence) | components 20, 23, 30 ALIVE AMBER [PROVISIONAL deadline] | 4th |
| F36 | **work orders 526 OPEN, 0 closed, cap 8** — the closure chain diagnoses 390 and remediates 2; nothing closes | BACKEND (the fault-to-fix loop) | `L.wip`, `L.failureLearning` findings line "recorded only" | 5th |
| F37 | **the acceptance matrix's timing** — the nightly never runs `--acceptance`; no store says how fast a plant is caught | BACKEND (health) | R-C10 §6 | 6th |
| F38 | **the decay lesson's route** — "retire; fade rate written back to g5 priors" named on one lesson, no record shows it taken; a resolution rule needs the retirement record | BACKEND (tester) | R-F5 §6 | 7th |
| F39 | **the thresholds version as a second learned file** for the allocator's learner, once a batch records one | BACKEND (tester) | R-F4 §6 | with F18 |

**Default order for the charter track, all rows (A above plus the open rows of addenda 21–28):** F23 · F22 (with F26, F27) · F9 (with F30) · F6 · F8 · F24 · F25 · F13 · F16 · F21 · F15 · F17 · then the four learners one per session · then F31 if lifted. Rulings for Hussain, together: F28, F29, F31; and the one elevated command F10. The B rows are the backend track's and are listed so the whole highlighted set is in one place.

# ADDENDUM 30 — 2026-09-22: the walker (Hussain: "is there a way we can uplift you so you can do this?")

| # | Item | Class | What exists | Where raised | Default order |
|---|---|---|---|---|---|
| **F40** | **the walker** — a standing gate that does on every page × lens what Hussain's walkthroughs did by hand: token provenance (every number/date traced to a key), a temporal diff (what does not change between two emits is a literal), a control census (every handler traced to a write, a navigation, an inspector, a toast or nothing), a total-claim scan ("all", "N/N", "live" beside a real population), a contradiction scan, and a heading-versus-keys check against the in-page spec and the design contract (the fifth class, mechanised — R-UPLIFT §5), with one judged line per section written by me and overrulable by Hussain; RED on any new find against its own baseline; four plants | BUILD (harness) | mc_render covers keys and plants one property at a time; nothing walks every rendered token or every control; the twelve register entries Hussain diagnosed are four mechanical classes plus one ("the wrong question") that stays a person's | `research/R-UPLIFT-walker.md` | **before F31** — it multiplies every later page walk |

# ADDENDUM 31 — 2026-09-22, seventh session: F40 the walker DONE, and the six defects it found on its first run

| Item | Now |
|---|---|
| F40 · the walker | **DONE** — `verify/walk/mc_walk.js` + six library modules; six checks (provenance, temporal diff, control census, claims, contradictions, heading-versus-keys); five plants, each RED; `--mc` GREEN (the finding set is identical under every perturbation); a 1,549-finding baseline over 20 pages × 5 lenses; `research/R-F40-walker.md` |
| **F41 NEW** | **B-081** the home page computes "723 hand-offs" by summing four joints whose units differ (charter law 1) | 
| **F42 NEW** | **B-082** the home page's engineer lens keeps the fictional incident and the 1.3× cost row that C10 removed from the crew page; its heading reads no crew key |
| **F43 NEW** | **B-083** "silence for 15 min" beside an emitted deadline of 5 min |
| **F44 NEW** | **B-084** the crew page's bell badge reads 0 until the feed page has been rendered |
| **F45 NEW** | **B-085** "0 implemented but pinned by no test" is a dead filter — the state it asks for is not in the emitter's vocabulary |
| **F46 NEW** | **B-086** the crew page's investor lens is four literal rows under a crew heading (B-080's class, on a lens that fix did not cover) |
| F31 · the ten-page walk | **UNBLOCKED and armed**: eight of the ten deferred pages carry the eight largest finding counts outside `const` (look 580, trade 142, edge 95, chart 80, settings 60, analytics 45, sharia 40). One page per session, starting from its census |
| F24 · a narrow viewport in the gate matrix | **partly served**: the walker takes `--width`, so a 390-px walk needs no new harness; the row is now "add the narrow walk to the standing gate list" |

**Order from here:** F41–F46 are small page fixes found by the walker and fix best as one act (they are all
"a literal where a key exists"); then F23 (the unreliable-series flag), F22 (the contract bump), F9, F6, F8;
then the ten-page walk one page per session, each starting from its census.

# ADDENDUM 32 — 2026-09-22: F23 / X1 DONE

| Item | Now |
|---|---|
| F23 · X1 the reliability gate propagates | **DONE** — `reporting/metric_gate.py`: every metric DERIVED from a series R-A1 declared untrustworthy renders the estate's mark; only `net` carries the reason; the numbers stay in the store. Three of eight strategies were publishing nine clean figures beside their own warning (PF 99.00, Ret/DD 29,278.87). Six pins; MC gate `scripts/mc_metric_gate.py` (500 GREEN, leak plant RED 189); sweep +4 (409 → 413). `research/R-F23-metric-gate.md`. **X1 / B-055 closed** |
| **F47 NEW** | the three unreliable series are unreliable for a reason (a mis-scaled or glitchy vendor series) — the DATA fix belongs to the backend rows F32/F34; the gate keeps the estate honest until then |
| Order from here | F22 the contract bump (with F26, F27) · F9 (with F30) · F6 · F8 · F24 · F25 · F13 · F16 · F21 · F15 · F17 · then the four learners and the ten-page walk, each page starting from its census |

# ADDENDUM 33 — 2026-09-22: F22 the contract bump DONE (1.11.0 → 1.12.0)

| Item | Now |
|---|---|
| F22 · the contract bump | **DONE** — eleven keys added; **nine REQUIRED** on a measured split (built against an empty root, those nine still emit a stated absence — each CR's own promise, now pinned; `stopouts` and `lessons` omit when their store is absent, so they are properties only). `stopouts` typed `array` after the check caught an assumed `object`. Golden fixture gained the nine in their stated-absence shape. Version updated in the schema, the fixture, `inputs.schema.json`, the page's spec, the sweep's assertion, `SKILL.md`, `WORKSHEET.md` and `CHARTER.md`. check_contract GREEN at 1.12.0 · 71 required keys |
| **F48 NEW** | the page's EMBEDDED fixture does not carry the eleven new keys, so an offline page states their absence. Honest; filling it would mean inventing eleven keys' worth of data. A decision, not a defect |
| **F49 NEW** | **B-087** the golden fixture breaks two identities the live emit satisfies (`I6-drift-refs-resolve`, `P4-strategies-on-book`) — pre-existing, verified not caused by the bump |
| **F50 NEW** | **CR-046** `metrics.trades` and `metrics.fit` admit the reliability mark — F23's last two fields, blocked by the contract, stated in code and pinned as still leaking. Hussain's signature |
| Order from here | F9 (with F30) · F6 · F8 · F24 · F25 · F13 · F16 · F21 · F15 · F17 · F26/F27 · then the four learners and the ten-page walk |

# ADDENDUM 34 — 2026-09-22: F9, F29, F30, F6 DONE

| Item | Now |
|---|---|
| F9 · evidence points | **DONE** — dropped everywhere; four pins including one that lets the fix NOTE quote the old wording without firing |
| F29 · SPOF register | **DONE** — the section is gone, heading included; the C10 check superseded by the ruling |
| F30 · a signature is not a ruling | **DONE** — the decision toast says it records a sighting |
| F6 · H33 by gap class | **DONE** — and the larger finding: `escalate_multilevel` / `escalation_receipts` were **called from nowhere**, so H41's ladder had never run and the ledger held zero receipts. Now wired into the nightly, with the ruled G8 root and `unmapped` named on every level. `research/R-F6-gap-escalation.md` |
| **F51 NEW** | **the H41 thresholds no longer fit the estate's volume** — priors of 3/6/12 in 28 days put every gap class at L4 on the first run (G7 at 273), and the s44 load prior of 8 is tripped by 62× (component 50 at 498 open orders). H41 declared them provisional *until the control charts hold history*; they do now. **Hussain's ruling** |
| **F52 NEW** | five gap classes (G7, G5, G12, G2, G11) have no process root. One ruling each; every nightly receipt now names the gap by class. **Hussain's** |
| Order from here | F8 · F24 · F25 · F13 · F16 · F21 · F15 · F17 · F26/F27 · F47 · then the four learners and the ten-page walk |

# ADDENDUM 35 — 2026-09-22: F8, F25, F24 DONE — and F53, which F24 found and closed the same day

| Item | Now |
|---|---|
| F8 · `remedy` and `effects` | **DONE as a PROPOSAL** — Hussain's ruling of 2026-09-22 was conditional on CR-042, which was signed in the same batch, so the act it requires is a change request: **CR-047 PROPOSED**. `contract/` is never edited inside an implementation task. Nothing in the emitter, the schema or the page moved |
| F25 · the metamorphic pin read live, moving stores | **DONE** — `tests/frozen_stores.py`: one choke point (`builtins.open`, `os.path.getmtime`, `os.path.getsize`) makes every read under `data/` return its first-read bytes for the duration of a comparison. Both properties wrapped; a THIRD pin appends a real row to a store between the two builds and asserts the comparison still holds — run without the freeze, that same act moves `alive` and it fails. The two-way proof. Four measured flakes in four days are now structurally impossible, and the old remedy ("re-run it alone") was a habit, not a fix |
| F24 · a narrow viewport in the gate matrix | **DONE** — and the row was NOT "partly served". The six existing checks read text, and narrow text is still text. The walker gained a **seventh check**, horizontal overflow, with `--plant-overflow` (RED at both widths) and a baseline **per width** — a 390px walk against the wide baseline reported 1,500 wide-only findings as "no longer present" and said nothing |
| **F53 · B-088 — DONE the same day** | the check found the trade page 112px over at 390px **and 46px over at 1600px** — the narrow run found it first, the page was never clean at any width. Two causes in one class (`nowrap` tab strips wider than their columns), plus a third found by searching the site rather than stopping at the first hit (a 2px `.hlskin` bleed painting off-canvas). Now **0px at both widths under both lenses**. Three traps recorded in `research/R-F40-walker.md` §13, each measured: `overflow-x:auto` would clip the Pro popup on the ticket row; `flex-wrap:wrap` would strand the active tab's ink bar; widening the grid column would move 68px of desktop layout for one chip |
| Order from here | F13 · F16 · F21 · F15 · F17 · F26/F27 · F47 · F48 · F49/B-087 · F50 · F12 · F14 · F18–F20 · then the four learners and the ten-page walk |
| **Hussain's, unchanged** | F51 (the H41 thresholds no longer fit the estate's volume) · F52 (five gap classes with no process root) · F10 (`Stop-Process -Id 11260 -Force`, elevated) · signatures for **CR-046** and **CR-047** |

# ADDENDUM 36 — 2026-09-22: F13 DONE, and what it found under the four literals it was given

| Item | Now |
|---|---|
| F13 · the home page's own literals | **DONE** — but the row named four and the answer was not four. One was a **live false claim** (the family lens said "Everything is okay." while `L.status` read `attention` and the Correct checker was failing). One was **already gone**, closed here with a dated disposition rather than carried. One was in **dead code** — four of the ten explainers are opened from nowhere, and between them carried five figures contradicting `L.parts`, `L.heartbeats` and `L.alive`, so they were deleted, not bound. One was an **invented weekday** the preference record never carried |
| **the two the row never mentioned** | the two LIVE explainers contradicted the rows they open from: "Worst month: −4.2%" beside a row reading `L.perf.worst` (−0.1% worst paper leg), and "41 strategies under exam · First verdicts Sep 16" beside a row reading `L.verdicts.due` (none scheduled, no maturation store) with `L.strategies` holding 8. Both now read their own rows' keys, as functions, because `PEEK` is built while `L` is still the fixture |
| **two holes in the gate**, both proven by a RED before anything was fixed | (1) PR1a never opened an explainer, so `first verdicts Sep 16` sat on the FORBIDDEN list since B-007 with the gate GREEN and the literal one tap away. It now opens, reads and closes every one, as B-071 taught it to do for the mode sheet. (2) both lists were exact-substring tests, so an entry could miss by one character and a list matching nothing read exactly like a list doing its job. A **distinctive** phrase is now matched with case and punctuation normalised; a short code token still requires exact |
| **B-089 NEW, and CLOSED** | `const RATIFIED` — a **five-row rulings register of the page's own**, two rows stamped `yesterday` and `today`. **B-070 at a second site**, hidden for its whole life by one capital letter. No ledger key carries rulings; `L.sharia.override` says a ruling changes only by a dated signed addendum. Rows deleted, both shelves state the absence, the scholar lens now renders `L.sharia.steps` |
| **`hc()` could never return "up"** | found only by a pin failing: `HC_GOOD` matched `on\s+track` with a space while the emitter writes `on-track` with a hyphen, so no status value could read as good and the owner lens's "all calm" was unreachable. The regex now accepts either |
| **F55 NEW** | **B-090** the walker's three blind spots, measured: a relative stamp (`yesterday`), a short date (`12 Jun`), and a qualitative whole-estate claim ("Everything is okay.") — it reported identical findings on those pages before and after the fix. The third is the register's most common class and is worth an eighth check |
| Verification | sweep **427** (419 + 8 pins), audit GREEN, check_contract GREEN at 1.12.0, mc_render **GREEN PR1–PR25**, walk **GREEN at 1600 and 390**, plants RED |
| Order from here | F16 · F21 · F15 · F17 · F26/F27 · F47 · F48 · F49/B-087 · F50 · F12 · F14 · F18–F20 · **F55** · then the four learners and the ten-page walk |

# ADDENDUM 37 — 2026-09-22: F16 DONE — and the premise it was given was false

| Item | Now |
|---|---|
| F16 · overridden definitions and the dead adapter path | **DONE** — and the row's premise ("a later definition means the earlier body is dead") is **false in this page**. Deleting all fourteen shadowed definitions on that premise made the sweep refuse to parse the file: `vStrat=(f=>function(){return f()+aisle([...]);})(vStrat)` is a **decorator**, and there are twenty-odd of them in two families. A decorator READS the current value, so the earlier definition is load-bearing even when a still-later assignment discards the chain |
| the corrected criterion | a definition is dead only if the name is **never read between the end of its body and the next plain replacement**. A mention in a comment is not a read — `vParts` was held alive by a fix note describing what it renders. **Five of fourteen** are removable (12,588 chars); the other nine are decorated on purpose (17,603 chars) |
| the write-only half | `APARTS` was declared, assigned once per tick from `adParts()`, and **read nowhere** — its only other mention is a B-031 fix note. Both gone; the measurement is re-asserted inside the edit so a reader that crept in would abort it |
| **the mechanism, not the deletion** | **`verify/dead_code.js`** — a gate carrying the corrected criterion. It lexes the page properly (counting braces alone gets `${f({a:1})}` wrong, which is what cut a body short on the first attempt), separates decorated from replaced and reports both, ignores comment mentions, and `--plant` must go RED. Verified RED on the plant, GREEN clean |
| the proof | the walker's census over **20 pages × 5 lenses × 8 finding kinds**, run cleanly before and after with the same served ledger: **identical, 0 cells differing** |
| **B-091 NEW, and CLOSED** | found while assembling that proof: the walker **wrote its census during a `--plant` run**, so the census committed with F13 carried the heading plant's row and the first comparison read it as a change. A plant run no longer writes the census |
| Verification | sweep **427/0**, audit GREEN, **dead_code GREEN**, check_contract GREEN at 1.12.0, mc_render GREEN PR1–PR25, walk GREEN at 1600 and 390 |
| Order from here | F21 · F15 · F17 · F26/F27 · F47 · F48 · F49/B-087 · F50 · F12 · F14 · F18–F20 · F55 · then the four learners and the ten-page walk |

# ADDENDUM 38 — 2026-09-22: F21 DONE — the bind was in the emitter, and the count was nineteen times too big

| Item | Now |
|---|---|
| F21 · per-item lesson resolution | **DONE** — and the page needed nothing. `learnRec` already rendered `r.resolved` per row. The defect was in the emitter: `_lessons` computed resolution as `bool(r.get("resolved"))` **from the lessons ledger**, which by design carries no such field — F5 built a separate store for exactly that reason, and CLAUDE.md's pointer says so in its own words. Measured before the fix: 50 of 50 emitted rows carried the flag, **0** read true, all 10 strategies read `unresolved == n`, and **13** resolutions with dated evidence sat unread in a store that was already listed as a source of the key |
| **the second defect, not on any row** | both stores **re-file every cycle**. The lessons ledger holds 1,023 REAL rows carrying **53 distinct lessons**, one of them filed 88 times; the resolution store holds 209 rows carrying 13 ids. So `count: 1023` was a filing count rendered as a lesson count, `n: 108` described a strategy with 7 lessons, and `recent` showed the same lesson five times. The cause mix said data revisions were 27% of what the estate learns from; by lessons it is **15%** |
| what is built | `_lesson_resolutions()` joins by lesson id (newest row wins); a resolved row carries **`resolved_on`** and the **evidence** that closed it; `count`/`n` count distinct lessons, `rows` carries the filing volume beside them so nothing is hidden, `recent` is deduplicated, the cause mix counts lessons. The page renders it and computes nothing: `· resolved 2026-09-11`, the closing evidence, and `· filed N times` |
| no contract change | `lessons` is typed `{"type":"object"}` with no declared properties and no `additionalProperties` — checked **before** the shape was touched, which is the lesson F23 paid for |
| the two-way proof | with the join 1 resolved, without it 0. Five pins in `tests/test_lessons_emit_join.py`, one of which files a ledger row **claiming** `resolved: true` with no row in the store and requires it to read unresolved |
| Verification | sweep **427/0**, audit GREEN, dead_code GREEN, check_contract GREEN at 1.12.0, mc_render GREEN PR1–PR25, walk GREEN at 1600 and 390 |
| Order from here | F15 · F17 · F26/F27 · F47 · F48 · F49/B-087 · F50 · F12 · F14 · F18–F20 · F55 · then the four learners and the ten-page walk |

# ADDENDUM 39 — 2026-09-22: F15 PROPOSED as CR-048 (the act a contract row requires)

| Item | Now |
|---|---|
| F15 · a richer `tasks` shape | **PROPOSED — CR-048.** `tasks` items are `{do, wy, t}` with `additionalProperties: false`, so this is a contract row and the act is a change request, not an edit |
| the measured case | `adaptive_apex/reporting/owner_tasks.py` already holds the **work order id, the finding id, the runbook fix class, the closure state and the two store paths** — and flattens every one into two English sentences, because the item admits no field for them |
| the argument, which is about the signature and not the display | `gDo()` calls `sign(g.do)`, so **the signed record's payload is the prose sentence**. The chain carries `"Sign or amend 12 draft CR(s): CR-031 CR-032 …"` and nothing downstream can join that signature back to the work order or the CR it settles without re-parsing English. A signature that cannot be joined to its subject is a record of an act, not of a decision |
| what it unlocks | with `class` on the row, the estate's own rule that **only fix class I ever reaches Hussain** becomes checkable — it is asserted in prose today and verified by nobody. Surfaced in the CR as a row of its own, not folded in |
| shape | `id`, `class`, `src` — all **optional**, because the CR-signature task covers several CRs at once and has no single id |
| Order from here | F17 (backend) · F26/F27 · F47 · F48 · F49/B-087 · F50 · F12 · F14 · F18–F20 · F55 · then the four learners and the ten-page walk |
| **Hussain's, now five** | **CR-046**, **CR-047**, **CR-048** signatures · F51 (H41 thresholds) · F52 (five gap classes with no process root) · F10 (the elevated `Stop-Process`) |

# ADDENDUM 40 — 2026-09-28: F49 and F55 DONE, and two defects in the gates themselves

| Item | Now |
|---|---|
| F49 · B-087 the golden fixture | **DONE** — the contract's own reference L was not a lawful L. `I6` was RED on **ten** `aligned` drift rows citing module names from an earlier architecture (`governor/envelope.py`, `judge/gates.py`, `render_pages.py` …) with prose where `I6` reads a path; `P4` was RED because its two positions carried £132 and £24 of gain attributed to strategies the fixture does not have. The aligned rows are now the live chain's six, verbatim — the estate's own derivation, citing files that exist. One flat seed position keyed to `FIX-1`. Both violations re-planted, both RED. Also removed: a `plan` carrying a 2026-09-19 signature and an `inboxState` carrying live counts — snapshots of a past emit in a reference document. **B-092** |
| F55 · B-090 the walker's blind spots | **DONE** — an **eighth check**: a whole-estate verdict compared against the served status word, and a relative or yearless date no served string carries. Two plants, both RED. `verify/walk/lib/verdicts.js`, `research/R-F55-verdicts-and-stamps.md` |
| **what it found on its first run** | **seven** defects, each confirmed against a key: the OWNER's landing line read "On track · nothing broken" while `L.status` read `attention` and Correct was **failing**; the rules page carried an invented ruling, an invented relative date and a 42-minute incident the ledger calls *none on record*; a kill drill dated 28 Aug against a served drill of 2026-09-16; a re-ruling dated 27 Sep against a key with no date; **B-089's sibling** on the trade page (the same R-CL-26 / 12 Jun at a site F13 did not reach); and the Mirror's promised repricing. Verdict findings **7 → 0** |
| **a gap in F13's own fix** | B-036 lists `the Mirror reprices tonight`; the page said `the Mirror reprices **the road** tonight`. F13's normalisation closes punctuation and case drift and **not an inserted word**, so that entry had matched nothing for its whole life. A distinctive phrase now matches in order with at most **two** inserted words — bounded on purpose, break-tested on eight cases |
| **B-093 NEW, and CLOSED** | **the render gate had been RED for six days and the defect was in the gate.** PR2 exempts a key the fixture never declared, but wrote `… ? LFIX.has(kk) : true` — and `LFIX` is null until the adapter first runs, so across seventy keys one lost the race and an *unknown* became a *failure*. PR2 now waits for the adapter and reports a page whose adapter never runs as exactly that. Reproduced on the committed page first, so it was never attributed to this session's work |
| **F48 stands, now for a measured reason** | filling the page fixture with the ten missing keys was tried and **reverted**: the adapter *empties* a key the fixture declares and *deletes* one it does not, so all ten stopped reaching their stated-absence paths and six checks went RED. A key's presence in the fixture changes how the adapter treats its absence |
| the walk, re-baselined deliberately | six days of ledger drift, 510 sites, **every one `unsourced` or `staticNums`** — checked by kind before the act: headings 174 unchanged, toast at 17 distinct sites unchanged, verdicts / claims / contradictions / overflow all **0**. 1,453 at 1600px and 1,263 at 390px |
| Verification | sweep **427/0**, audit GREEN, dead_code GREEN, check_contract GREEN **live and fixture**, mc_render **GREEN PR1–PR25**, walk **GREEN at 1600 and 390**, four plants RED |
| Order from here | F19 · F17 · F14 · F18 · F20 · then F26/F27 (yours) · F47 → F32/F34 · F12 · then the four learners and the ten-page walk |

# ADDENDUM 41 — 2026-09-28: F19 DONE — CMD-009 carries a bounded loop

| Item | Now |
|---|---|
| F19 · a bounded per-loop argument for CMD-009 | **DONE**, runner first and the C2 shape after — a map entry naming an argument the runner cannot take is a command that refuses at the wrong end |
| the runner | `--loop creation\|fabric\|tester\|allocator\|all`, the vocabulary **derived from `ANALYZERS`** so a new analyzer cannot be unreachable and a removed one cannot be offered. The summary records `loop` and **`not_measured`**, naming every analyzer the run did not touch, so it can never read as a full measurement |
| the witness names the loop | `learners_<today>_<arg:loop>.json`, `all` included. A one-loop run that wrote the full run's filename would witness a measurement that did not happen. The two summary files written before this keep their old names; they are history, not a pattern |
| the C2 shape | `arg_rules={"loop": …}` in the map — spelled there rather than imported from the runner, because the map is where a reader sees what a command accepts. A test pins the two sets against each other, which is the right way round: the map is the contract, the runner the implementation |
| why the argument at all | an on-demand measurement is almost always about the one loop whose behaviour just changed. Running all four re-files the other three's answers and supersedes them by ledger order for no reason |
| the run room | each **learner card** stages its own loop, the value read from the card's `key` — never typed. The shelf stages `all` explicitly. Eight pins in `tests/test_learner_loop_arg.py`, plus the envelope's loop asserted in the sweep and in PR25 |
| **two defects found while wiring it** | the staged label used the card's prose label, which for `the fabric's learners` put an **unescaped apostrophe inside the handler's single-quoted string** and read *"the the fabric's learners learner"*. The label now uses the card key, which is an identifier. And my own first correction to the sweep was **wrong**: the control renders on the parts page, not crew — measured across all eleven pages before the check was re-aimed at `lrnRows()`, the renderer that owns it, because the shelf it sits in is a collapsed `<details>` the sweep does not expand |
| three checks re-spelled, none weakened | the sweep's three F7 staging checks and **PR25**, each keeping every property it existed to hold (the control's own rendered handler must stage, staging files nothing before signature, one envelope per signature, an absent map row says so) and each gaining one: **the envelope must carry the loop** |
| Verification | sweep **430/0** (427 + 3), audit GREEN, dead_code GREEN, check_contract GREEN live and fixture, mc_render **GREEN PR1–PR25**, walk **GREEN at 1600 and 390** (re-baselined for the label change: 1,448 and 1,258) |
| the suite, honestly | **5,468 passed / 7 skipped / 1 failed on 5,476**. The failure is `test_account_fee_state.py::test_the_live_ledger_cannot_exercise_the_pin_and_this_records_why`, committed by a **concurrent session** on 09-26 (addendum 434). Its own assertion says the remedy: *"the live ledger now spans more than one measurement date — retire this test and assert the dated behaviour on real data instead."* It has expired by design, it is that session's row, and nothing here touches it |
| Order from here | F17 · F14 · F18 · F20 · then F26/F27 (yours) · F47 → F32/F34 · F12 · then the four learners and the ten-page walk |

# ADDENDUM 42 — 2026-09-28: F20 DONE — a lesson is filed once, and seen again at most once a day

| Item | Now |
|---|---|
| F20 · de-duplicating lesson ids | **DONE** — `adaptive_apex/testing/lesson_filing.py`. The first filing appends the REAL row and stamps `filed_on`; a repeat on the SAME day appends **nothing**; a repeat on a later day appends one small `SEEN` row carrying the id, the day, and the date it was first filed. The measured **88 filings of one lesson become four** |
| the measurement it closes | 1,023 REAL rows carrying **53 distinct ids**. F21 fixed the reading side; this is the writing side, which is where the growth came from |
| a SEEN row, not a field | the ledger is append-only and no writer rewrites a row already on it — the property F5 relied on when it put resolutions in their own store. Every existing reader filters `kind == "REAL"`, so none sees a sighting unless it asks. Pinned |
| the comparison is `filed_on` | a lesson's `date` is the date of the thing it is about, and the parity id embeds the **data** date — which is exactly why one lesson could be re-derived for weeks. The filing day is threaded in, never read from a clock: intake already had the loop's day, and `run_parity` gained an optional `run_on` its runner fills |
| nothing already filed is touched | those rows are the record of what was filed; F21's reader-side dedupe is what makes them harmless. Legacy rows carry no `filed_on`, so an old duplicate becomes a SEEN row rather than another REAL one |
| pins | ten, including the measured 88-filing case reproduced as four days by twenty-two cycles, and one asserting a SEEN row stays invisible to every REAL-filtering reader |
| **a defect in my own record-keeping, caught by the ledger's own gate** | addendum **356 was already taken** by the concurrent session, which is now at 441; and three backticked paths in it named files that do not exist — the very fabrications the entry was about. Renumbered **442** with 356 struck and readable; the paths are prose. **In a shared ledger the number is read from the file at commit time, never from memory.** Of 351–355, none collided |
| Order from here | F17 · F14 · F18 · then F26/F27 (yours) · F47 → F32/F34 · F12 · then the four learners and the ten-page walk |

# ADDENDUM 43 — 2026-09-30, eighth session: the WALKER's site key was not digit-proof, and the cost was a FALSE NEGATIVE

*A CHECK REPAIR, taken before F17 and committed as its own act (R3 forbids
repairing a check in the same act as a build). Found by running the six gates on
an unchanged HEAD. Full record: `research/R-F17-walker-sitekey.md`; OneClick
ledger addendum **456**.*

| Item | Now |
|---|---|
| **what went red on an unchanged tree** | the 1600px walk, `25 NEW finding(s)`, with no change in either repository — against a baseline the handover had re-recorded the same day. The handover's own rule decided the order of work: ask whether the GATE is right, and reproduce on HEAD, before attributing |
| **defect 1 — the window** | `lib/tokens.js:17` cuts the context as **28 characters** either side; `skeleton` strips the non-alphabetic characters only *afterwards*, so digits DISPLACE letters. Measured and isolated to width by a control: `screened 214 of 340` → `hecrewscreenedofinstrumentstodayac`, `…of 9999…` → `thecrewscreenedofinstrumentstodaya`, `…of 999…` → identical to the base. One extra digit shifted the 34-letter window by one letter |
| **the cost, and it is a MISSED defect** | `mc_walk` matches a base token to the perturbed renders by that key, so a token whose key moved reads as *"bound"* and is never listed. **`staticNums` 1120 → 1283 on the same unchanged page: one static figure in eight was being excused because a number NEAR it changed width.** `unsourced` stayed at 428, as predicted — that check never used the match |
| **defect 2 — the kind** | 15 of the 25 had an identical `page|lens` and skeleton to a baseline entry under the OTHER kind. `provenance.isSourced` is a value-coincidence test, so which list a site lands in moves with the data while the site does not. The walker LISTS, never grades, so the grading cannot be the identity |
| **the repair** | `skelAt` removes non-letters BEFORE cutting the window (`span = 24` letters, **chosen a priori**, nothing tuned against the finding count); `skel` travels on the token and on the finding, so identity is never re-derived from the display string; `flatten` folds the two numeric kinds into `numsite`; `skeleton` retained and struck in place for the non-numeric kinds |
| **the gate for it** | `node verify/walk/mc_walk.js --selftest` — five invariants through the **real `findingsFor`/`flatten` path**, so an edit that stops threading `skel` fails rather than passing quietly. Two of the five are RED on the shipped code. A browser plant is the wrong shape and it is recorded why: this defect is in the pipeline's own identity function, which no page can exercise deliberately |
| **verification** | 1600px re-baseline 1,281 sites → re-run **GREEN, 0 new 0 gone**; 390px 1,107 sites → **GREEN, 0 new 0 gone**; **all eight plants RED**, each on its own run; `--mc 3` GREEN, finding set identical under every perturbation; sweep · audit · dead_code · check_contract all still GREEN |
| **the site count FELL while findings ROSE** | 1478 → 1281 sites over 1548 → 1711 findings. The fold merges a site seen under both kinds; the letters window merges the several character-window spellings of one site. Fewer, more stable identities over more findings — and invariant 5 is the asserted guard that the merge did not go one step further and collapse two real sentences |
| **NOT fixed, and not absorbed** | the other 10 of the 25 are numbers inside a served PROSE string (`2 · looser 2 · tighter 2 · 28 rows pre-date value persistence` — `pre-date` is in no page literal). The site identity for such a number IS the prose, and served prose moves with the estate's condition. A standing class, recorded rather than engineered away: stripping served words from the skeleton was **weighed and rejected**, because it would blind the gate to a genuinely new shelf. This is why the baselines go stale in about two days, and the repair does not change that |
| **two stated gaps** | the 390px `staticNums` split before the repair was never measured, so **+163 is 1600px only**; and whether any of the 163 is a legitimately derived or zero-valued figure is **not claimed** — §9 limitations 1 and 3 of `R-F40-walker.md` apply to all 163 as to the other 1,120. The claim is that 163 sites were being excused **without being looked at** |
| **F17, researched and the row REFUTED — see addendum 44** | F17 asks for a module ↔ spec-component map so the fifty component receipts become a fourth coverage ladder. Measured: neither derivable channel supports it. Held for its own entry rather than folded into a check repair |
| Order from here | F17 (researched — read addendum 44 first) · F14 · F18 · then F26/F27 (yours) · F47 → F32/F34 · F12 · then the four learners and the ten-page walk |

# ADDENDUM 44 — 2026-09-30, eighth session: F17 — the row's PREMISE IS REFUTED, and what was built instead

*Research → break-test → MC → build, and the break-test refuted the design
before it was built. Full record: `research/R-F17-component-implementation.md`.
OneClick ledger addendum **457**.*

| Item | Now |
|---|---|
| **F17 · module ↔ spec-component map** | **REFUTED as specified, and a different mechanism BUILT.** `adaptive_apex/health/component_implementation.py`: a CANDIDATE-link set carrying its own disagreement rate, plus the two omissions named in both directions. 16 pins; MC gate `scripts/mc_component_implementation.py` GREEN over 300 worlds with **five plants all RED** |
| **why the premise is wrong, and it is architectural** | **a component is graded from its RECORD.** `monitors.WIRINGS` maps each of the fifty to the store its receipt is judged against, and a store is written by a handful of modules. The other ~400 parts are invisible to component grading **by construction, not by omission** — so the fifty receipts can never be a PART-coverage ladder however the map is built |
| **the break-test, measured before designing** | two derivable channels. STORE (`WIRINGS[no].artifact` → modules whose path literals name it): **13 of 50** components, 15 of 417 modules. LABEL (the canonical spec label cited in a module's text — `spec_requirements`' own PRESENT grade, which it calls weak): **19 of 50**. Union **32 of 50**, 75 of 496 modules |
| **the refutation itself** | of the **6 components reached by BOTH channels, only 2 share a single module**. Component 3 *Background pre-screener*: the label channel names `prospecting/pre_screener.py`, the store channel names two modules that merely write `screen_buckets.json`. **2 of 6 is far below the ≈0.73 precision the traceability literature already calls insufficient for automation** |
| **the naive channel maps the CHECKER** | before any exclusion the store channel's worst module was `health/monitors.py` at **41 of 50 components** — it *is* the checker, so it names every store. Naming a store is reading it. `loop_stages`' own convention reused: health and reporting reads are OBSERVATION, listed apart |
| **a defect in MY OWN first exclusion, found by reading the output** | holding health/reporting apart **globally** emptied components **48, 49 and 50** — and for a CROSS-CUTTING component the harness IS the implementation. The rule is **per component loop**. Now the gate's `--plant-observer`, and it is the plant that fires first, on component 48 at world 10 |
| **what the mechanism does that no check requires (R3)** | **`unimplemented` — 18 of 50 components, BY NAME.** Today all fifty carry a graded receipt nightly, so the report reads *"fifty components, all graded"* while a component implemented by **nothing** would still be graded (SKIPPED or AMBER off an empty store) rather than reported unimplemented. And **`unnamed_parts` — 421 of 496**, the reverse omission the structural-traceability proposals state they cannot detect; this estate can, because it has a census |
| **the settled ruling a hand map re-opens** | H35a's **"derive-never-hand-maintain, H35a's rule"**, written into `spec_requirements.py`. That is why the row's literal ask — put `implementation_refs` on `COMPONENTS` by hand — was not taken. The A-grade literature agrees from the other side: trace links decay, and a stale link is actively harmful because it misleads about actual structure |
| **nothing is emitted, deliberately** | no `L.` key, page untouched. A fourth ladder on `L.partCoverage` changes a closed shape and **CR-044 is itself still unsigned** — stacking an unsigned change on an unsigned change is how a contract stops meaning anything. `fourth_ladder()` is built and pinned so the wiring is one call once CR-044 is signed, and it carries its own note that the ladder measures RECORD coverage, so a thin count cannot read as a coverage failure when it is the architecture |
| **FOR HUSSAIN — a governance call, default implemented** | two honest answers: **(1) close F17 as refuted** and re-label the fifty receipts as *record* coverage in the report's words — which is what they have always measured; or **(2) commission a hand-vetted declaration**, accepting the measured decay cost, with this derivation kept as the candidate generator and the disagreement report as the standing staleness check. **(1) is implemented as the stated default** because it re-opens no ruling; (2) re-opens H35a and is not engineering's |
| **recorded, not built** | the eight components with no `artifact` path (22, 24, 25, 28, 29, 36, 43, 45) are invisible to the store channel — `WIRINGS`' own question. `grounded_store` is prose (`"fabric_ledger LOOKs"`) and is deliberately not read as a path. The label channel's noisiest labels are ordinary English (`Data gate` names 12 modules); a per-label specificity weight needs its own measurement before it is worth having |
| Order from here | F14 · F18 · then F26/F27 (yours) · F47 → F32/F34 · F12 · then the four learners and the ten-page walk. **F17's remaining question is Hussain's, not a build** |

# ADDENDUM 45 — 2026-10-01, eighth session: F14 — the two fields that carry an hour are DATA DATES

*Research → break-test → MC → build. Full record:
`research/R-F14-subday-activity.md`. OneClick ledger addendum **458**.*

| Item | Now |
|---|---|
| **F14 · sub-day crew activity** | **BUILT, and the row's premise sharpened to something more dangerous than it said.** `adaptive_apex/health/activity_stamps.py` — a write stamp in its own store, the declared decoys, and the gate that refuses to draw a series it cannot support. 29 pins; MC gate `scripts/mc_activity_stamps.py` GREEN over 400 worlds with **five plants all RED**. LO wired through `scripts/loop_fabric.py` |
| **the measurement** | **TWO** stores carry an hour, not one: `fabric_ledger.occurred_at` on 875 of 49,589 rows and `bg_failures.run_on` on 2,490 of 4,931. That looked like good news. It is the opposite |
| **THE DECOY — both are DATA dates** | `occurred_at = 2025-07-04 00:00` sits against `recorded_on = 2026-09-18` — the act occurred **fourteen months before it was recorded**, and **2,810 rows** carry an `occurred_at` strictly before their own `recorded_on`. `bg_failures.run_on` carries `2022-10-14 02:00` on a row whose `interval` is `1h`: **the hour is the data BAR's.** A series from either would plot **when the market data was**, clustered at bar boundaries like 02:00 — plausible and entirely wrong. The F21 shape, and `run_on` is the name the harness ledger uses for a genuine write date, which is what makes it dangerous rather than merely wrong |
| **the honest statement neither the row nor C10 reaches** | **ZERO of the four crews carry a sub-day stamp of their own ACTIVITY.** C10's docstring says "only the creation ledger carries an hour, so a sub-day series would be invented for three crews of four" — it is four of four, and one of the two apparent fields is a trap |
| **why a separate store, and it is a HARD constraint** | `fabric_ledger.MEASURED_FIELDS` is a closed set and `_from_json` reads `d[f]` over it, **refusing the whole file** on a missing key by design. A new field would make **all 49,589 existing rows unparseable** and break every reader at once; the store is append-only so no migration exists. The estate has answered this shape twice already — F5's own store for resolutions, F20's SEEN row rather than a field |
| **one deliberate departure, reasoned** | the stamp store reads with `.get()` and SKIPS a bad row rather than refusing the file — the opposite of the fabric ledger. The refusal that protects a ledger of ACTS is the wrong trade for a ledger of stamps: losing the file loses every other crew's. The skip is **counted and returned**, never silent |
| **where the writer had to live** | not in a loop's library module: `loop_stages` derives each loop's stores **from its import closure's path literals**, so a health import inside `prospecting/fabric_ledger` would change what the loop-learning checker sees as the prospecting loop's own stores. The stamp is written by the RUNNER, and the store sits under `data/health/`, which no loop owns |
| **the gate (R3 — what no check requires)** | draws nothing below `MIN_COVERAGE = 0.95` (**a priori, UNRULED**, gating a chart and never a decision), because a chart's SHAPE is what a reader takes from it and a series over 1.8% of rows is a lie a count beside it does not repair. Every answer carries `placed` and `unplaceable` drawn or not, and the refusal says WHY coverage is short so it does not read as a defect. Coverage is measured against the **crew's own ledger**, never the stamp store, which counting itself would always read 100%. `over_stamped` names a double-stamping day the cap would otherwise hide |
| **a finding about my own gate, kept** | `--plant-date` was at first a **NO-OP**: with the date check blinded the datetime check still rejected a bare date — the module has defence in depth. The gate reported *"the plant was NOT caught … the gate is not proving what it claims"* rather than passing, which is how it was found. A plant that does not create the hole proves nothing, and a gate that cannot say so is worse |
| **stated limitations** | coverage compares a stamp's write day against the ledger's own day field, so a **backdated manual run** reads as low coverage rather than as backdating — true, but it will look like a gap. **Three crews are not wired**: MA's seam is `scripts/loop_background.py`, PR's the tester loop's progress writer, HE's the harness ledger's — two lines each, each a live daemon, so each is its own observable act. Until then those crews read 0% **and say so** |
| **nothing emitted** | `L.crewActivity` is CR-043 and still unsigned; a sub-day field would be a further change to it. The reader is built and pinned so wiring is one call. **Stamping is forward-only** — the series begins the day the daemon restarts onto this code, and `first_stamped_on` carries that date. No stamp is ever derived from a data date |
| Order from here | F18 · then F26/F27 (yours) · F47 → F32/F34 · F12 · then the four learners and the ten-page walk. **F14's three unwired crews are a follow-on act, not a reopened row** |

# ADDENDUM 46 — 2026-10-01, eighth session: F18 — the scheduler records a CONSTANT, and most of the table was already in the record

*Research → break-test → MC → build. Full record:
`research/R-F18-allocator-counterfactual.md`. OneClick ledger addendum **462**
(first written as ~~459~~ — the concurrent session had taken it).*

| Item | Now |
|---|---|
| **F18 · structured counterfactual allocation table** | **BUILT** — `adaptive_apex/testing/allocator_counterfactual.py`: per slot class, who was next and by how much, with the part that cannot be derived reported as UNDERIVABLE rather than as a margin of zero. 18 pins; MC gate `scripts/mc_allocator_counterfactual.py` GREEN over 400 worlds with **five plants all RED** |
| **zero batches exist** | `data/tester/telemetry.jsonl` carries **13,446 rows and not one batch** — the allocator has never run one, which is why `allocator_learning` grades its questions SKIPPED. Built against PLANTED batches and proved on them, per the standing ruling that a build is never blocked on evidence that does not exist yet |
| **the scheduler records a CONSTANT, not prose** | `testing/scheduler.py` holds the ONLY production call to `write_batch` and passes `counterfactual_allocation` as an **unconditional string literal**, so every batch would carry the identical sentence. `write_batch`'s own `_require` checks the field is **non-empty**, which a literal satisfies — the guard measures presence, not content, so nothing in the estate could see this |
| **most of it was already recorded** | `candidate_table` carries every scored candidate, winners AND losers (`write_batch` refuses an empty one because *"an allocator that records only its picks has hidden its own counterfactual"*), and `remainder_T1` rows carry their `score`. **The structured table is a DERIVATION, not a new measurement** — the third row this session whose bind sat elsewhere than the row put it: F17's was architectural, F14's a decoy field, this one unextracted data |
| **the one real gap, and it explains the constant** | the prose claims the top remainders *"would have challenged the incumbents"*. `schedule` receives incumbents as **strategy IDs only**, with no scoreable candidate behind them, and scores only its candidates — **no incumbent is ever scored at decision time**, so the contest cannot be evaluated even in principle. The author could not compute it, so a sentence was written instead. Closing it is a change to the scheduler's **CALLER contract**, not a line in the scheduler, and is recorded rather than taken |
| **the split that makes it honest** | **LOST ON SCORE** — the batch filled ≥1 slot in that class, so the margin against the lowest filled score is real. **NEVER COMPETED** — the class was already full, so no contest happened and the counterfactual needs the incumbents' scores: `margin: None` with the reason, never a zero and never silently dropped |
| **a property of the scheduler found by RUNNING the gate** | the gate's first margin invariant asserted non-negativity and went **RED on the clean run — the module was right and the invariant was wrong.** `schedule` recomputes every score through `rho_after_fill` after each addition, so a winner's score is the one it had when taken while a remainder's is the one it had at the end: a remainder can end ABOVE a candidate already given a slot. A real statement about the fill ORDER; clamping it would hide it. The derivation keeps it and makes it EXPLAIN itself. Same lesson as addendum 456's walker repair from the other direction — there the check's claim about itself was false, here my own check's claim about the code was |
| **the derivation never reads the prose** | deriving from the constant would import the defect; a pin proves the same table with two different prose values derives identically. `prose_variation` counts distinct values and calls the field constant only with two or more batches to compare |
| **two numbering findings, both mine and both recorded** | **459 was already taken** — the number must be read in the SAME act as the write, not merely the same session. And the renumbered heading was first spelled `## Addendum ~~459~~ 462`, copying addendum **316**'s form — **which is invisible to the citation checker** (`citation_check.ADDENDUM_HEAD` is `^## Addendum (\d+)\b`, and a leading `~` does not match), so a renumbered addendum escapes verification and its number resolves to another entry. This entry puts the LIVE number in the heading and the struck one in the body. 316's heading is a pre-existing instance, not edited, now on the record |
| **nothing emitted, nothing changed** | no `L.` key and no page change — the allocator has no batch to show, so a key would render an absence. `scheduler.py` and `telemetry_store.py` are read and quoted, **not changed**: detecting the constant and replacing it are two acts, and replacing it means deciding what the scheduler should write, which is the same caller-contract question |
| Order from here | **the three named rows F17, F14, F18 are done.** Next: F26/F27 (yours) · F47 → F32/F34 · F12 · then the four learners and the ten-page walk. Open follow-ons from this session, each its own act: F14's three unwired crews (MA, PR, HE), F18's incumbent-score caller contract, and F17's one ruling |

*Dated correction to addendum 46's order line, 2026-10-01 (read bottom-up —
this supersedes it):* that line listed three follow-ons as open. **All three are
now closed** — F17's ruling (OneClick addendum 465, ratified and the signed half
printing nightly), F14's crews (470: PR wired, MA and HE refused with their
measurements), F18's caller contract (472: there is no caller, so the
requirement is stated at the seam). **The build order is NOT finished.** What
remains, measured this date:

| What | Whose | State |
|---|---|---|
| **F26** the dossier's report card never opens live | **Hussain** | DECISION — delete the section, or key it to something that exists |
| **F27** the fixture's nine invented learner rows | **Hussain** | CR, folds into F22 — a fixture key is a contract key |
| **F32** T0 parity RED | backend (mine) | **STILL OPEN AND WORSE in absolute terms: 15 of 192 rows `DEFECT_DATA_REVISION` today, against the row's 8 of 82** — the share improved (9.8% → 7.8%) while the count nearly doubled. The 230 filed lessons stay uncloseable until a day reads OK |
| **F34** PRODUCTIVE 3-sigma bands stale | backend (mine) | measured values sit OUTSIDE their own bands (targeting 120 vs [38.95, 75.05]; fabric looks 10,860 vs [7,223, 10,740]; frontier 35 vs [26.5, 34.5]) |
| **F47** the three unreliable series | waits on F32/F34 | the metric gate keeps the estate honest until the DATA fix lands |
| **F12** the emitter's paused writer | conditional | DIAGNOSIS, not a defect — only if it recurs |
| the four learners · the ten-page walk | later | after the above |

**Next build, if nobody redirects: F32**, because F47 waits on it and its defect
count is growing rather than holding.

*Dated disposition, 2026-10-01 — **F32 is an ACTION, not a build** (OneClick
addendum 478; read bottom-up, this supersedes the correction above):*

| Item | Now |
|---|---|
| **F32 · T0 parity RED** | **NOT A BUILD.** All 15 non-OK rows are ONE strategy carrying the SAME flip on 2026-09-11, re-reported on 15 later run days. `scripts/t0_rebase.py` was built 2026-09-13 for exactly this finding, **has never been run (0 rebased rows)**, and its own docstring says *"the act is Hussain's"* (fix class D). **An ACTION row like F10, waiting eighteen days.** `python scripts/t0_rebase.py --strategy S-BG-7685 --date 2026-09-11 --recomputed 0 --reason "..." --by Hussain --on <date>` |
| **the §46.3 repair, DONE** | addendum 323 raised it and `t0_rebase`'s KNOWN LIMIT restated it: **c34 graded EVERY row of an append-only ledger, so one revision ever made it RED FOREVER.** Repaired — it grades the latest row per strategy and REPORTS the history. As shipped RED on 15 of 192 rows; repaired **RED on 1 of 15 strategies**, so the defect is still named and only the verdict can now recover. Latest is by `data_date` not ledger order, pinned, so a re-base alone does not turn it green. Five pins |
| **why "230 lessons, none closable" was true** | `lesson_resolution` closes a data_revision lesson only on a later `PARITY_OK` row, which is unreachable while the flip sits in the 30-bar window. **Not a wrong resolution rule — an unreachable condition.** The re-base makes the next row read OK and all of them close together |
| **F32b NEW — the lesson id is keyed on the CHECK date** | `t0_parity` files `T0-PARITY-{sid}-{data_date}` where `data_date` is the day the check ran, so **one revision mints a new lesson every day**: 427 `data_revision` rows across only 15 ids, all for one flip. F20's dedupe capped the re-filings (423 REAL, 4 SEEN) but cannot collapse genuinely distinct ids. Keying on the FLIP date makes it one lesson forever. **Its own act** — it moves the lesson id space that F20 and F21 just worked, and should not ride on a monitor repair |
| Order from here | **F34** (mine, next) · then F26/F27 and F32's re-base (all **Hussain's**) · F47 behind F32/F34 · F32b · F12 if it recurs · then the four learners and the ten-page walk |

*Dated disposition, 2026-10-01 — **F34's premise is REFUTED; the build is
SCOPED and deliberately NOT started** (OneClick addendum 480; read bottom-up):*

| Item | Now |
|---|---|
| **F34 · PRODUCTIVE bands stale** | **RESEARCHED, premise REFUTED.** 19 of 58 baselines alarm (not the row's eight components) and **all nineteen show a confirmed sustained shift** — trailing same-side runs of 8 to 22, against the Nelson rule-2 threshold of eight. That makes the row's "re-base it" reading look right. **It is not** |
| **why** | **every alarming series is MONOTONE — a cumulative total.** `c04.fabric_looks` 10865 flat, `c07.frontier_entries` 35, `c09.targeting_rows` 120, `c33.registry_rows` 15, `c39.t2_holding` 10; `c34.parity_rows`, `c37.telemetry_rows`, `c50.real_lessons` still climbing. These are row counts of append-only stores and the size of a ruled table. **An individuals chart on the LEVEL of a cumulative total alarms forever by construction** — the band is not stale, it is being asked about the wrong quantity |
| **and the row's own fix would make it WORSE** | five of them have **stopped moving**, so their increments are exactly zero. Re-basing on a run of identical values gives `mr_bar = 0` and the limits collapse to **`[c, c]` — a zero-width band where any change at all alarms.** For the still-growing three a re-base only defers the next inevitable alarm. **The prescription is refuted by the data the row itself cites** |
| **the correct instrument, and the estate already has it** | chart the **INCREMENT**. `rows_per_day` metrics already sit in the same baselines store beside the level ones, so these nineteen are simply wired to the wrong quantity. A daily increment can fall as well as rise, so limits mean something and a genuine slowdown becomes visible instead of being drowned by a level that can only go up |
| **scoped for the next session** | (1) re-wire the nineteen to their increment, reusing the `rows_per_day` twin where it exists; (2) **handle zero increment explicitly** — a store that stops filling must ALARM, which is the funnel-starvation signal, not collapse to a zero-width band; (3) **do not migrate the existing baselines** — an increment is a different measurement and must start its own, reading UNMEASURED for six days and saying so (differencing the stored levels is the honest shortcut but inherits their gaps, so measure before trusting); (4) four pins, including the zero-width-band refutation so nobody re-proposes the re-base |
| **not started, and why** | the build is ~19 metric rewirings plus two 16-minute suite runs. **Deliberately not begun on a half-full context**, per the standing instruction not to start a build that might run out mid-way. The research is the half that mattered, because **the row directs the next session at the wrong fix** |
| Order from here | **F34's build** (scoped above, first thing next session) · F26, F27 and F32's re-base (all **Hussain's**) · F47 behind F32/F34 · F32b (the lesson id keyed on the check date) · F12 if it recurs · then the four learners and the ten-page walk |


*Dated disposition, 2026-10-04 — **the WALK's baseline is UNATTRIBUTABLE, and
that is the finding; the fix is built and the re-baseline is NOT taken**
(read bottom-up, this supersedes the order line above):*

| Item | Now |
|---|---|
| **the walk, RED on 348 new sites** | **NOT re-baselined, deliberately.** The cause is not merely unknown but UNKNOWABLE retrospectively: the baseline is a pure function of the served `state/L.json`, that file is **uncommitted and overwritten in place by every emit** (`L.json.tmp` -> `os.replace`), and its last commit (2026-09-16) **predates the current baseline (2026-09-30) by a fortnight**. The L the baseline was recorded against no longer exists anywhere |
| **what the research says** | **A** - a stored baseline IS the oracle (Barr, Harman, McMinn, Shahbaz & Yoo, *The Oracle Problem in Software Testing: A Survey*, IEEE TSE 41(5):507-525, 2015); *Snapshot testing in practice: Benefits and drawbacks* (J. Systems & Software, 2023) names fragility and constant golden-standard updates the dominant drawback - **publisher returned 403, so the abstract and reported conclusions only, stated not hidden**. **B/C** - "approval fatigue" / "snapshot inflation", and a circulating practitioner rule to establish the root cause above ~20 simultaneous failures; 348 is seventeen times that. **The source arguing the other way** - the approval-testing tradition ships bulk accept (`testthat::snapshot_accept`, DiffEngineTray) and frames it as *"intentional change, or regression?"*, which is a question about **CAUSE**, not about sites. That argument is right, and it is why the answer is cause-partitioning rather than either pole |
| **MY OWN FIRST HYPOTHESIS WAS REFUTED BY THE METHOD** | I diffed the live L against HEAD's and found 13 added keys. **An invalid comparison** - HEAD predates the baseline, so those keys were already present when it was recorded. Ablation measured the 13 explaining **3 of 348**, and the four `look`-page keys (`buckets`, `fabric`, `kk`, `targeting`) a further **15 of 310**. **Re-baselining would have buried 345 findings and looked entirely defensible doing it** |
| **the unexplained set, for whoever reviews it** | 310 on `look` numsite (the text is instrument screening rows - *"btc crypto passes bitcoin"*, *"bhp equity passes bhp view only"*), 30 on `parts` numsite, 5 `strat` overflow. Also **318 baseline findings GONE** against 348 arrived - churn in both directions at that scale is a table whose row identities changed, not new sections appearing |
| **BUILT** | `--without k1,k2` (causal attribution; **refuses an absent key**, because a no-op ablation would report every finding as explained having changed nothing; suppresses the census write for the reason the code already gives for plants - *"the census is the page's state; a plant is not the page"* - an ablated L is not the page either; and `--baseline --without` is **refused outright**). `--dump f.json`. And the fix: **every `--baseline` now records `<baseline>.input.json`** - the key set and sha256 of the L it was taken from - with a normal run REPORTING the drift against it. **Input drift is evidence, never a verdict**: the data changes daily and that is not a fault. R3 - no criterion moved, default run byte-identical |
| **THE METHOD'S LIMIT, carried because break-testing found it** | Ablation is **ASYMMETRIC**. A finding that SURVIVES is provably not caused by those keys; one that VANISHES **may have been hidden rather than explained**. So the review set is the surviving side only, and "EXPLAINED" was the wrong word - one word away from treating three disappearances as cleared. **The first break-test was WEAK**: the plant sits on `crew|owner` and I had ablated LOOK keys, so it was never at risk and its 2/2 survival proved nothing. Ablating the crew page's own nine keys instead, the plant survives 2/2 - non-destructive for that plant |
| **a second degradation, recorded** | **While the walk is RED, its own plant verification is degraded.** Every plant exits 1 whether or not it planted anything, because the baseline is already stale. What proves detection is the DELTA above the clean 348 - measured +2 / +2 / +1 / +2 / +1 / +1 / +1 / +1 across the eight, so each does create its hole |
| **also found** | **`F34` was ALREADY BUILT** before this session and the handover that queued it (2026-10-01 15:08) was written hours before it landed. Verified rather than rebuilt: `chart_increment` carries F34's dated rationale verbatim, `METRIC_KIND` is consulted with a `_waiting` for an undeclared kind, gate GREEN at 400 worlds, 14 pins pass. **The prompt is stale and should not be followed as written** |
| Order from here | the **unexplained 345** want a review before any re-baseline (bucket them, do not read them) - then **F26/F27** (both **Hussain's**) - then the four learners and the ten-page walk. **Do NOT run `--baseline` until the review has happened**: with the input record now written on every baseline, the NEXT one is attributable by construction, but this one still is not |


*Dated disposition, 2026-10-05 — **F27 BUILT, F26 RULED AND NOT BUILT**, and
both rulings were delegated (read bottom-up):*

| Item | Now |
|---|---|
| **F27 · the fixture's nine invented learner rows** | **BUILT, and the defect was not where the row put it.** The row reads *"a fixture key is a contract key"*, which pointed at `contract/fixtures/L.golden.json`. **The fixture is UNTOUCHED and should be**: golden-master practice holds that *"a golden master taken from current output promotes every live defect to the specification, invisibly"* and that a fixture should carry *"malformed records, boundary dates, empty sections"* — synthetic data of the same SHAPE as production. Emptying it to mirror today's `[]` would canonise today's emptiness and exercise nothing. **The defect was in the PAGE**: `lrnRows()`'s fallback rendered those nine rows as ticks and crosses ABOVE its own disclosure that the key was not emitted. A disclosure that accompanies a fabrication rather than replacing it is not a disclosure. The rows go; the line stays, in the components shelf's own words — *no row is invented* |
| **why the rows could never be honest** | `learners` is DERIVED from `learnerCards` (`l_emitter.py:3011`, `_lp.binary(obj["learnerCards"])`, commented *"one fold, two keys"*), and `learner_projection.py:9` records that the binary form **cannot say `unmeasured`** — so every row it drew was a tick or a cross where the truth may be neither. That is why `learnerCards` exists |
| **MY OWN FIRST REASON WAS WRONG** | I wrote that the fallback *"could only ever render the fixture's invented names"*. On that reasoning the branch is UNREACHABLE, because `Object.assign(fixture, live)` backfills an omitted key from the fixture's own well-formed `learnerCards`. The truth is narrower: `lrnCards()` is null when `learnerCards` is absent **OR MALFORMED** (`cards` not an array), and a malformed LIVE value overrides the fixture's good one — so it is reachable on a **partial emit**, the case `check_contract.py` contemplates. Corrected in the page, because a wrong reason in a comment is inherited |
| **C3's design is respected** | The page notes *"with the key absent the binary contract rows render under a stated line"* (C3, CR-041). The stated line stays. Only the invented rows go |
| **F26 · the dossier's REPORT CARD** | **RULED: leave it, and here is why rather than a shrug.** It is DOUBLY dead — gated on `c[4] && li>=0`, and the census never sets `c[4]` while `li` is always `-1` against an empty `learners`. Romano et al. (*A Multi-Study Investigation Into Dead Code*, IEEE TSE 2018; *A Folklore Confirmation*, 2024) find developers remove dead code *"when they are sure that it is actually dead and its removal is both low-risk and low-cost, while ignoring chances for removal because of high-risk"*. Sure it is dead; **cutting markup from a 20-page single-file page while the walk baseline is RED is not low-risk**. And the register's alternative — re-key it to `L.learnerCards` by crew — would **duplicate `lrnLine`**, which already renders the same five questions live per crew. R-C3's *"Left as is"* stands, now with the measurement behind it |
| **ALSO FOUND, recorded not built** | **`src/index.html` is a tracked page copy already diverged by ~125KB** (575,881 bytes against `ui/apex_v107.html`'s 700,658), carrying this same fabrication — and **no gate or server reads it**: `extract_contract.py`, `verify/dead_code.js`, `verify/walk/mc_walk.js` and `bridge/serve.py` all read `ui/apex_v107.html`. Unread dead weight and a trap for anyone who edits it believing it is the source. Deleting a 575KB tracked file is its own act |
| **verified** | sweep GREEN · dead_code GREEN · mc_render GREEN PR1–PR25 · check_contract GREEN at 1.12.0. Walk against the session's OWN pre-edit dump rather than the stale baseline: 1,311 → 1,312 sites, **+1 net**, and `look numsite` reads 53 arrived / 53 gone, **net +0** — a third independent confirmation of the re-keying diagnosis. No `parts` or learners finding arrived |
| **LIMIT, stated** | the branch is reachable only via a **malformed** live `learnerCards`, and neither the walker (which deletes keys, letting the page's embedded fixture backfill them) nor the sweep can synthesise that state. No live regression is verified; **the degraded path itself is not render-tested** |
| Order from here | the **22-finding review set** from `verify/walk/distinct.py` — then F9 (with F30) · F6 · F8 · F24 · F25 · F13 · then the four learners one per session · then F31's ten-page walk. `universe`'s feed-versus-nullable-cap ruling (GAPS.md **G-02**, ruling 2) remains **Hussain's**, and law 8 stays unexercised until it lands |


*Dated disposition, 2026-10-05 — **FOUR ROWS WERE ALREADY BUILT, and the
fifth attempt re-opened a settled ruling and was reverted.** Read bottom-up.*

**The finding that matters more than any single row: this document's rows lag
the work, and a session that follows them builds what is already built.**
Measured this date, four in a row:

| row | the row says | the code says |
|---|---|---|
| **F34** | *"F34's build (scoped above, first thing next session)"* | **BUILT.** `chart_increment` in `adaptive_apex/health/monitors.py` carries F34's dated rationale verbatim — the 19-of-58 monotone finding, the explicit STARVING alarm on a zero increment, the refusal to difference the level baselines. Gate GREEN at 400 worlds, 14 pins. The handover queuing it was written at 15:08 on 2026-10-01, **hours before the build landed** |
| **F24** | *"the row is now 'add the narrow walk to the standing gate list'"* | **DONE.** `SUCCESSOR_PROMPT.md:592` already reads *"The standing gate list now has two walks, and both must be run after any page change"*, and `baseline-390.json` exists. F24 delivered the walker's seventh check (overflow) and a baseline per width |
| **F9** | *"BUILD (small, charter) — drop the EVP counter…"* | **DONE.** The page carries *"F9 (2026-09-22, ruled: 'drop it'; B-016): the evidence-points counter is GONE… a score nobody records is a score nobody has."* And the second half is built too — the sweep carries **three** guards: no `EVP++` in live code, a render of every page × lens checking `innerText` for "evidence point", and a page-copy check |
| **F13** | four home literals named | **DONE.** Three of the four are gone; the fourth is ratified behaviour, not residue — see below |

### F13, and the mistake I made on it

I read `vFamily()`'s `hc(L.status)==='up'?'Everything is okay.':…` as an
overclaim: one served field licensing a claim about the whole estate, the
same shape as B-053's *"vacuous truth shown as a clean bill of health"*. I
rewrote it to quote the field in both branches.

**The sweep went RED and it was right.** F13's own check, written 2026-09-22,
pins BOTH directions:

    L.status='attention' -> must NOT say "Everything is okay", must say the word
    L.status='on-track'  -> MUST say "Everything is okay"   <- plainness, deliberate

The defect F13 named was that the sentence rendered **unconditionally** while
`status` read "attention". That is fixed. **An ok estate reading plainly is
the ratified requirement**, because the family lens is the one a non-engineer
reads. I had treated a settled, checked decision as a defect — *"a settled
ruling it re-opens"*, which is on the adoption-hazard list I was given.
**Reverted; all gates GREEN.** The check is the spec, and when a check fails
the build is wrong.

### Recorded, not built: nothing checks a whole-population claim that carries no number

Looking for F13's residue surfaced a real gap. The walker's `claims` lens
tests RATIOS — its findings read *"#/# · neither side of the ratio is a
served count"*. **A universal claim with no number at all is invisible to
it**: "everything", "all", "none", "no X" are unchecked. A check for those
would have to know that the family lens's plainness is a RULED exception, so
it is not a mechanical addition.

**Not built now, on sequencing rather than reluctance**: the walk baseline is
already red and unattributable, so a new check would pile findings onto a
gate whose output cannot yet be reviewed. The review comes first.

### The 390-px walk, which I owed and had not run

*"Both must be run after any page change"* — and F27 changed the page. Run:
**199 raw new findings → 15 distinct** by `verify/walk/distinct.py`, the same
structure as 1600 (look 30/28 re-keying, 4.6x lens inflation). **The six
`parts` findings appear at BOTH widths**, so they are real and not
width-specific.

### What those six actually are, and whose they are

Traced to `L.components.registry` rows 2,3,4,5,7 — the **CL-89 alerts
components** registered by the concurrent session:

    "CONTENT rules - what may never leave the estate, enforced before a send
     (CL-89 component 6)"
    "The OUTBOX - an append-only ledger of every delivery decision
     (CL-89 component 1)"

The flagged number is **"component 6"** — a component index embedded as PROSE
inside a description rather than carried as a served field. Same shape as the
OneClick estate's own `exit_reason` note: *"prose by the estate's own naming
habit, and the field-reach question does not judge prose."* **They belong to
the session that added CL-89**, and this is the second time CL-89 has
surfaced as an unfinished edge of that work — the first being
`tests/test_health_benchmark.py` failing on `CL-89` unclassed in
`adaptive_apex/health/benchmark.py`'s `FAULT_CLASS`.

### Order from here, corrected

**F8** (retire `remedy`/`effects`; needs a removal CR first — CR-042 is
signed and `failureLearning` reads the stores) · **F6** (a ruling: 0 H33
receipts exist, so keying process roots to gap classes would invent a join) ·
the **whole-population claims check** · then the four learners one per
session · then F31's ten-page walk. **F34, F24, F9, F13 are DONE and their
rows above are stale** — strike them before working from them again.
