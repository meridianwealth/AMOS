# R-CL230 — what a MISSING kill-switch file means (2026-10-14)

**Question (fault CL-230):** when the kill-switch file is missing, should the
live bot treat trading as DISABLED (fail closed, as a corrupted file already
does) instead of ENABLED as today?

**Ruled 2026-10-14:** a missing GLOBAL file fails closed; a missing SCOPED file
keeps meaning "never fired". Hussain, verbatim: *"recommendation ratified"*.
Record: the dated note under ledger addendum 665.

## 1. What the code does today (read 2026-10-14, HEAD 3ff2957)

`adaptive_apex/runtime/kill_switch.py` `KillSwitch.check`: missing file →
`MISSING_FILE_DEFAULT_ENABLED`, `enabled: True`, `fail_closed: False`; an
unparseable file → `CORRUPTED_FILE`, `enabled: False`, `fail_closed: True`.
The same rule serves every scope.

## 2. Every reader (searched across `adaptive_apex/`, `scripts/`)

| Reader | Scope | Missing file today |
|---|---|---|
| `adaptive_apex/run_live_loop.py` | GLOBAL, explicit path | trades on |
| `adaptive_apex/run_paper_live_loop.py` | GLOBAL, explicit path | trades on |
| `scripts/crypto_probe_run.py` | GLOBAL, reads the JSON itself | raises: already fails closed |
| `adaptive_apex/health/watcher.py` (`WATCH.kill_switch`) | GLOBAL | RED alarm |
| `adaptive_apex/alerts/rules.py` `kill_switch` | GLOBAL | "unreadable", defers to the watcher |
| `adaptive_apex/scenarios/apex_harness.py` F4-4, `tests/test_kill_switch_scopes.py` | INSTRUMENT, GLOBAL | enabled, pinned |

Scoped files are written ONLY when a condition fires
(`adaptive_apex/runtime/kill_conditions.py` `KillSwitchMonitor._write_disabled`).
On disk today: `data/kill_switch.json` (`{"enabled": true}`) and no scoped file.
No managed daemon (`scripts/daemon_manager.py` `LOOPS`) runs a live order loop,
and no live loop process was running at the time of reading.

## 3. Break test

* **The ruling (GLOBAL missing → closed, SCOPED missing → never fired):**
  nothing changes today, because the file exists. A deleted global file means a
  halt with working orders cancelled (the live loop's existing
  `halt_and_cancel` path) and the watcher's RED, where today it means trading
  continues under that RED.
* **Fail closed for every scope:** a scoped file exists only after its stop
  fires, so "missing" would read as stopped for every never-fired instrument,
  permanently. That is worse, and it is why the scopes split.
* **Keep as is:** the stop can revert to go when its record disappears, and
  since addendum 687 the global file is git-ignored, so `git clean -x` and
  `git stash --all` delete it.

## 4. Known gap

A fired SCOPED file is untracked and not ignored, so `git clean` can delete
it and the instrument reads never-fired. Covered only by the CL-167 standing
rule against those commands in this tree.

## 5. Not decided here

There is no run-room command to re-arm the switch; a re-arm is a hand edit.
Building the ruled behaviour (`KillSwitch.check`, and re-pointing
`tests/test_kill_switch_scopes.py`'s missing-file test for GLOBAL) is CL-230's
engineering half.

---

*Dated addition, 2026-10-14 (append; the fold of F73, session prod-a1). §§1–5
above are the ruling's research and stand unedited. What follows is the
engineering half: graded research, the route, the build, its simulation and
its break test.*

## 6. The engineering half — research, route, build

### 6.1 Route (R4), the claim with its file and quote

The claim: *"a stop that reverts to go when its record disappears"*. Step 2,
the failing thing's own docstring, answered it: `adaptive_apex/runtime/kill_switch.py`
`KillSwitch.check` at HEAD 4a86d82, *"# Missing file = SAFE DEFAULT (enabled)"*,
returning `"enabled": True, "fail_closed": False`. The comment calls the go
reading "safe" while the same function reads a corrupted file as stopped — R4
clause (a): two readings of one failure pointing opposite ways IS the finding.

Two further defects in the same function, found while routing, each with its
file and quote: (i) *"enabled = bool(data.get("enabled", False))"* sits OUTSIDE
the `try` that guards only `json.loads`, so a body that parses but is not an
object (`[]`, `null`, `true`, `"x"`) raises AttributeError — and
`adaptive_apex/run_live_loop.py` catches only `KeyboardInterrupt`, so the
process dies without reaching `halt_and_cancel`; (ii) the same line coerces by
truthiness, so `{"enabled": "false"}` reads ENABLED. Both measured on HEAD
(§6.7).

### 6.2 Differential

* **Candidate 1 (the row's): the missing-file default points the wrong
  way.** Separating evidence: the ruling (§§1–5), ARCH-06 §29 and §46.7
  (§6.6), and the fact that the corrupted reading already fails closed.
* **Candidate 2: the reader is not the gap — the file should never go
  missing** (keep it tracked, or recreate it at start). Separating evidence:
  CL-167's ruling took live stores out of git on purpose (addendum 687), and
  recreating `{"enabled": true}` at start writes GO over a stop whose file was
  deleted — the same fail-open by another route. Rejected.
* **Candidate 3: fail closed on every scope.** Rejected by the ruling's own
  break test (§3): scoped files exist only after a fire.

### 6.3 Gap (R3), and what the mechanism does that the check does not require

**Missing:** a reading of the GLOBAL switch that stops on absence, and a
reader that cannot raise or coerce on a file that is not a switch. **What the
system did in its absence:** a deleted global file traded on under the
watcher's RED; a malformed body killed the loop with orders resting; a string
`"false"` traded.

**Beyond the check:** every result now carries `path`, and every stopped
reading a `reason` (the missing-file one names how to re-arm); the read is one
call with no `exists()` first, so a scoped file removed between a check and a
read can no longer read CORRUPTED; and the build is MONOTONE — measured, it
never turns a stop into a go on any file state (§6.7 I1).

### 6.4 Classification (drill step 6)

The main reading is a **venue-order** act (it decides when working orders are
cancelled) and is RULED (Hussain, 2026-10-14, note under addendum 665). The two
further readings are in the same class and were **SELF-RESOLVED** on the
operator's standing instruction for this session ("solve any rulings you may
need to solve on your own with proper research"), and are PROVISIONAL until
Hussain's confirm — their fault row, CL-252, carries the question in its own
ruling cell so the sitting sees it:

* **R-CL230-2** — a file that parses but is not a JSON object reads
  CORRUPTED_FILE (stopped), never a raise.
* **R-CL230-3** — an `enabled` that is not a JSON boolean reads
  CORRUPTED_FILE (stopped), never coerced.

Both only ever move GO or RAISE to STOP (§6.7 I1). Every writer in the tree
writes a JSON boolean (searched `adaptive_apex/`, `scripts/`, `tools/`,
`tests/`: `KillSwitchMonitor._write_disabled` writes `False`; every test and
gate fixture writes `true` or `false`), so neither changes a reading any
writer produces.

### 6.5 Pre-mortem — "this fix failed in a month: why?"

1. *A person deleted the file to "reset" the bot and it would not trade.*
   That is the ruled behaviour; the result's `reason` names the re-arm.
2. ~~*A re-arm written by Windows PowerShell 5.1 with `-Encoding utf8` carries a
   BOM and reads CORRUPTED.* True, and true on HEAD as well (`read_text` with
   `utf-8` refuses the BOM): stopped, never wrongly go. LIMIT (§6.9).~~
   *(Struck 2026-10-15: FIXED as CL-267, ruled by Hussain in ledger addendum
   724 — a UTF-8 BOM is now decoded before parsing; §9.)*
3. *The scenario harness read its fresh temp path as stopped and F4 lost its
   teeth.* Measured: F4 never had teeth on the switch (§6.7 I5) — logged.
4. *The watcher or the alert disagreed with the bot.* Measured: they do, on a
   non-boolean `enabled` — logged.

### 6.6 Graded sources

| Grade | Source | What it says, quoted where read from source | Bears on |
|---|---|---|---|
| A | Saltzer & Schroeder, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), 1975, design principle (b) | *"Fail-safe defaults: Base access decisions on permission rather than exclusion. ... the default situation is lack of access, and the protection scheme identifies conditions under which access is permitted."* Their argument (paraphrased, not quoted): a mistake in a permission-based mechanism fails by refusing, which is noticed quickly; a mistake in an exclusion-based one fails by allowing, which may go unnoticed. | GLOBAL missing → stopped: trading is permitted by a written `true`, never by an absence |
| A | SEC Release 34-70694 (Knight Capital Americas LLC, 2013), the regulator's findings | ¶13: *"The new RLP code also repurposed a flag that was formerly used to activate the Power Peg code."* ¶22: Knight had no *"pre-set capital thresholds in the aggregate for the firm that were linked to automated controls that would prevent the entry of orders"*; and *"Knight also did not have procedures in place to halt SMARS's operations in response to its own aberrant activity."* (text extracted from the SEC's PDF with pypdf) | a control whose flag changed meaning, and no halt: what a stop that does not stop costs (over USD 460m in 45 minutes, per the same order) |
| A | Commission Delegated Regulation (EU) 2017/589 (MiFID II RTS 6), Art. 12(1) | *"An investment firm shall be able to cancel immediately, as an emergency measure, any or all of its unexecuted orders submitted to any or all trading venues to which the investment firm is connected ('kill functionality')."* | the ruled halt cancels working orders (`halt_and_cancel`), which the raise on a malformed file skipped |
| B | Kenexis Consulting (author K. Phillips), on energise-to-trip safety functions. Kenexis sells SIS lifecycle engineering services and software | *"Energized-to-Trip systems ... can be suitable in certain situations, particularly when nuisance shutdowns can be detrimental"*, which it then requires to carry *"Circuit Integrity Detection"*. **The source that argues the other way:** fail-safe is not free; where a spurious stop is costly a non-fail-safe design is allowed IF the loss of the signal is itself monitored | the SCOPED split: scoped files are written only on a trip (energise-to-trip), so missing must mean never fired; the price is integrity monitoring of a fired file, which this estate lacks (§4) |
| B | IEC 61511-1 cl. 10.3.2, as cited by practitioner sources — CITED AND NOT QUOTED from the standard (paywalled), so it shapes nothing | the safety requirements specification states a maximum allowable spurious trip rate per function | context only |

ARCH-06, the vault leg: **§29** lists kill-switch state among values *"Never
cacheable, and the attempt shall raise rather than warn"*; **§46.7** class 1
counts a *"kill-switch failure to fire"* as a safety breach, tolerance zero;
**§24** says regime change *"does not create blanket shutdown"* — the
pressure against failing closed on every scope.

**Reconciliation.** The code (HEAD) read absence as GO; the vault (§29, §46.7)
and the A sources read absence of a permission as NO. The disagreement is an
assumption the code made before any of this was written (the comment's
"SAFE DEFAULT", from the initial commit 49b3b1c), not a later ruling — the
first ruling on it is 2026-10-14's. The B source and §24 agree with each other
against blanket fail-closed, and the scope split is where all three meet.

### 6.7 Simulation — `scripts/mc_cl230_kill_switch_missing_file.py`

5,000 seeded file states (2 fixed seeds × 625 states × 4 scopes; one fresh
seed adds 2,500) — missing, empty, BOM, random bytes, non-objects, and objects
carrying every kind of `enabled` — read by HEAD's reader and the built one.

* **I1 MONOTONE** — seed 20261014: 417 GO→STOP, 584 RAISE→STOP, 1,499
  unchanged, **0 STOP→GO**; seed 7: 429 / 544 / 1,527 / **0**. Run twice,
  identical.
* **I2 THE RULED MAP** — 24 rows (6 readings × 4 scopes) as ruled and as
  self-resolved.
* **I3 NEVER RAISES** — 0 raises over every state.
* **I4 THE REAL DRILL** — `scripts/run_kill_drill.py` `run_drill`, shadow, on
  a scratch root: PASS on all four legs.
* **I5 THE PRICE** — *written first as "F4-1 loses its teeth"; the first run
  REFUTED it.* Against a memory-only monitor (`_write_disabled` removed),
  F4-1 PASSES under HEAD's reader AND under the built one, the after-fire
  refusal reading `LIVE_DISABLED` both times: `adaptive_apex/runtime/live_risk.py`
  :34 refuses on live-disabled before :37 reads the switch, and the builder
  leaves live disabled. The scenario was blind to the switch before this
  build — a pre-existing defect, logged as CL-250, not this build's price.
  The real drill FAILS the memory-only monitor under both readers: HEAD on its
  refuse leg, the built reader on its release-record leg (its refuse leg now
  reads the missing scratch file as stopped). The drill keeps its catch.

Plants, each RED: `--plant-as-built` (I2, I3), `--plant-all-scopes-closed`
(I2), `--plant-truthy` (I2), `--plant-raise-on-non-object` (I2, I3). Twin: the
built reader on the same states, GREEN. The gate was RED on HEAD before the
fix. The F4 scenarios re-scored the same day: F4-1, F4-2, F4-4 substantive
PASS and F4-3 vacuous PASS, before and after — unmoved.

**Does the simulation miss a scenario the research covered?** Saltzer &
Schroeder's undetected allow: covered by I1 and I2. Knight's flag whose
meaning drifted: covered by the non-boolean rows. RTS 6's cancel: every
invariant reads the loop's own halt predicate. The B source's monitoring of a
tripped signal's loss: NOT covered by any reader — §4's known gap (a fired
scoped file deleted reads never fired), carried as a LIMIT.

### 6.8 Break test before adopting

* **Reused holdout / hindsight labels / small N per cell / uncounted
  trials:** not applicable — no statistic is estimated; states are enumerated
  and fuzzed, and every reading is exact.
* **Cost differences:** none; no cost enters.
* **A settled ruling it re-opens:** none. Ruling item (4) keeps the corrupted
  reading as it was; R-CL230-2 and R-CL230-3 widen what reaches it and are
  surfaced as provisional, never presented as item (4).
* **An existing module it duplicates:** none. The watcher and the alert rule
  re-parse the file themselves — that duplication pre-exists, logged as
  CL-251.
* **The live estate today**, measured on this tree 2026-10-14:
  `data/kill_switch.json` reads `{"enabled": true}` → OK and enabled under the
  new reader; no scoped file exists; no process runs `run_live_loop`,
  `run_paper_live_loop` or `crypto_probe_run` (checked by command line); no
  member of `scripts/daemon_manager.py` `LOOPS` runs either loop. The build
  changes no reading on disk today.

### 6.9 Leftovers

* F4-1/F4-2's switch leg is blind (`LIVE_DISABLED` refuses first) — CL-250,
  needs a §46.3 repair ruling.
* the watcher and the alert rule parse the file themselves and stay silent on
  a non-boolean `enabled` — CL-251.
* R-CL230-2 and R-CL230-3 — FIXED as CL-252, provisional until confirmed.
* a fired scoped file deleted reads never fired — LIMIT, §4's known gap,
  covered only by the CL-167 standing rule.
* no run-room command re-arms the switch — LIMIT, ruled out of scope (§5).
* ~~a BOM-prefixed re-arm reads CORRUPTED (stopped) — LIMIT, the safe direction
  and HEAD's behaviour too.~~ *(Struck 2026-10-15: FIXED as CL-267, §9.)*
* CL-230's benchmark class is `K00:design`, assigned while it was an unruled
  design question; it is now plantable (`tests/test_cl230_kill_switch_missing_file.py`)
  — LIMIT, the class is the benchmark's calibration, not re-classed by a fold.

**Agreement:** the three legs agree on the ruled reading — the A sources
(fail-safe defaults; a halt that cancels), the vault (§29 raise, §46.7 zero
tolerance) and the simulation (0 STOP→GO over 7,500 states; the real drill
PASS). They DISAGREE in one place, and the disagreement is kept: the B source
says a trip-written signal needs its loss monitored, and the code has no such
monitor for a fired scoped file — a LIMIT, not resolved here. The measurement
also disagreed once with my own premise: I5's predicted price did not exist,
because the scenario it assumed could see the switch never could.

---

*Dated addition, 2026-10-14 (append; session prod-e0, after the machine
crashed with §6's build uncommitted). §§1–6 stand unedited. Hussain, in
session, chose "re-verify, overwrite only failures" for prod-a1's residue:
§6 was re-verified (its plants FAIL on a throwaway HEAD 4a86d82 worktree and
PASS on this tree; the gate GREEN on a fresh seed of my choosing, 31415; the
SEC order's ¶17 and ¶19 read from the order's own text) and nothing in it
was overwritten — landed as 5ae97db. What follows is the rest of the
cluster: CL-250 and CL-251.*

## 7. CL-250 and CL-251 — the scenario that could not see the switch, and the observers that disagreed with it

### 7.1 Route (R4), each claim with its file and quote

**CL-250.** Step 2, the failing thing's own docstring, answered it — against
itself: `adaptive_apex/scenarios/apex_harness.py` `_kill_condition_record`
says *"If the monitor only held the state in memory, this is where that would
show"*, then builds `LiveRiskManager(kill_switch=not state["enabled"])`,
whose `pre_submit_check` in `adaptive_apex/runtime/live_risk.py` returns
*"LIVE_DISABLED"* before it reads the switch. Measured (§7.6): a memory-only
monitor PASSED F4-1. R4 clause (a): the comment and the code are two owners
that disagree, and that IS the finding.

**CL-251.** Step 4, who CONSUMES the value, answered it. One fact is read by
the bot (`KillSwitch.check`) and was re-parsed by THREE observers, not the
row's two: `adaptive_apex/health/watcher.py` (*"if ks is None or "enabled"
not in ks"*), `adaptive_apex/alerts/rules.py` `kill_switch` (the same line,
then *"if ks.get("enabled") is False"*), and — found by the inventory, not
named by the row — `adaptive_apex/health/monitors.py` `c46` (*"if "enabled"
not in sw"*). Step 5, the store of what happened: none of the three has ever
alarmed on a non-boolean switch, because nothing on disk has ever held one;
R4 clause (b) — that silence is the defect claim surviving, not an answer.

### 7.2 Differential

* **CL-250, candidate 1 (the row's): build the risk manager live-enabled.**
  MEASURED and REFUTED as sufficient: since §6's build a never-written global
  scratch file reads STOPPED, so with live enabled alone a memory-only
  monitor is refused `KILL_SWITCH_ACTIVE` by the missing file and F4-1 still
  PASSES (`artifacts/cl250_f4_switch_repair_prediction_2026-10-14.md`).
* **CL-250, candidate 2: arm the file first AND build live-enabled.**
  Measured: F4-1 FAILS a memory-only monitor at class 1 and PASSES the real
  one. Adopted.
* **CL-250, candidate 3: the oracle is wrong.** Rejected by §46.3 itself:
  *"The oracle is never altered"*; the defect is in what the builder
  supplies, case (c).
* **CL-251, candidate 1: each observer should parse better** (copy the bot's
  rules into each). Rejected: more copies of the rules is the
  parser-differential shape itself (§7.5); they would drift again at the next
  ruling — R-CL230-2/3 were self-resolved the same day.
* **CL-251, candidate 2: one reader for every observer** (`KillSwitch.observe`,
  the same single read as `check`). Adopted.
* **CL-251, candidate 3: no alert, the watcher RED suffices.** Rejected by
  reading the consumer: the alert layer reads only the watcher's HEARTBEAT,
  never its receipts, so a watcher RED reaches no person — the Knight shape.

### 7.3 Gap (R3), and what each mechanism does that the check does not require

**CL-250 — missing:** a scenario leg that can fail when the switch does not
stop trading. **Without it:** F4-1 read PASS against a monitor that never
writes the switch, so a regression in the write path would be read as a
passing kill-switch scenario. **Beyond the check:** the after-fire refusal in
the record is now the system's (`KILL_SWITCH_ACTIVE`), not only a verdict.

**CL-251 — missing:** one reading of the switch shared by everyone who
reports on it. **Without it:** a file the bot stops on was GREEN to the
nightly, silent to the watcher and unsent to the operator; a JSON scalar body
raised inside all three. **Beyond the check:** `observe` names a STATE
(ARMED, TRIPPED, MISSING, UNREADABLE, NEVER_FIRED) and returns the parsed
record from the same read, so a P0 for a monitor fire now names its
condition — before, every `KillSwitchMonitor` fire paged as *"unnamed"*,
because the monitor writes `fired_by` and `condition` and the rule read only
`tripped_by` (found while building, fixed inside this diff with its own
plant).

### 7.4 Classification (drill step 6)

* **CL-250 is a §46.3 REPAIR, not an amendment**, and §46.3 gives it to
  engineering: *"Repair is permitted only where the verdict is PREDICTED
  BEFORE the change and is UNCHANGED after it"*; only a repair that MOVES the
  verdict *"is not engineering's to make"* and goes to §51. The row's ruling
  cell asked for a ruling; §46.3 is already the ruling for a
  verdict-preserving repair. That disagreement is recorded (R4 (a)), and the
  repair was taken under §46.3 with its prediction committed first (5ae97db,
  strictly before the builder change), in a commit of its own, never in the
  same act as the CL-251 build.
* **CL-251 adds an external send** (a P0 delivery) and is **SELF-RESOLVED,
  PROVISIONAL until Hussain's confirm**, on the operator's standing
  instruction for this session: **R-CL251-1 — a missing or unreadable global
  switch pages at P0, the tier of a trip**, because the bot's reading is the
  same (stopped, working orders cancelled). The P0 names the re-arm act, so
  it is an alarm with an operator action (§7.5, B). The watcher and c46
  changes only ever raise a grade, never lower one (measured, J4).

### 7.5 Graded sources

| Grade | Source | What it says | Bears on |
|---|---|---|---|
| A | SEC Release 34-70694 (Knight Capital, 2013) ¶19, read from the order's text | *"Knight's system sent 97 of these e-mail messages to a group of Knight personnel before the 9:30 a.m. market open. Knight did not design these types of messages to be system alerts, and Knight personnel generally did not review them when they were received."* | CL-251: a signal recorded but not delivered as an alert is not a control — the watcher receipt nobody is sent |
| A | Just, Jalali, Inozemtseva, Ernst, Holmes & Fraser, "Are mutants a valid substitute for real faults in software testing?", FSE 2014 (ACM SIGSOFT Distinguished Paper; 357 real faults, 5 programs) | mutant detection correlates significantly with real-fault detection, independent of coverage (paraphrased from the authors' abstract) | CL-250: a test a planted fault (the memory-only monitor) cannot fail says nothing about that fault |
| A, **argues the other way** | Papadakis, Shin, Yoo & Bae, "Are mutation scores correlated with real fault detection?", ICSE 2018 — CITED, NOT QUOTED | once suite size is controlled, the correlation is weak | CL-250: one killed mutant does not measure F4-1's strength; it shows only that this ONE fault is now caught, which is all that is claimed |
| A | parser differentials — Kaminsky, Patterson & Sassaman's X.509 work (FC 2010) as the usual origin; the LangSec literature — CITED, NOT QUOTED | components that parse one input under different rules disagree about what it means, and the disagreement is where the defect lives | CL-251: four parsers of one file |
| B | ISA-18.2 / EEMUA 191 as summarised by exida (sells alarm-management services) — the standards themselves not read | an alarm is a condition that requires a timely operator response | **argues the other way**, against more paging: the new P0 must name an operator action (it does: re-arm) and must not fire while trading continues (J1 is two-sided) |
| C | clinical alarm-fatigue percentages (Sendelbach & Funk 2013, via secondary sources quoting 72–99.4%) | — | not leaned on |

**Reconciliation.** The code had four parsers; the vault (§46.4 class 1,
*"kill-switch failure to fire"*; §29) treats the switch as one fact; the A
sources say a differential between parsers, and an undelivered signal, are
each a defect. Why they disagreed: the observers predate CL-230 — while a
missing file read GO, *"(the watcher alarms on this)"* was a health concern,
not a stop. CL-230 made absence a STOP and left three observers describing
the old world: a stale assumption, not a ruling.

### 7.6 Simulation

**CL-250** — measured BEFORE the change (the prediction artefact, 5ae97db),
in four cells (current/repaired builder × real/memory-only monitor) plus the
row's own proposal on its own. F4-1 and F4-2 read `(True, None)` before and
after with the real monitor; repaired + memory-only F4-1 FAILS class 1.
F4-2 is unchanged in every cell: its oracle asks only about the window before
the fire. `scripts/mc_cl230_kill_switch_missing_file.py` I5 was a pin of the
defect and went RED on the repair, as a pin of a measured defect must;
re-pointed with the old assertion struck in place.

**CL-251** — `scripts/mc_cl251_switch_observers.py` (R24 literal): the CL-230
gate's seeded file states written into a scratch estate, the three observers
scored against the bot's own halt predicate. Five invariants written before
the first run — J1 TOLD, J2 WATCHED, J3 NEVER RAISES, J4 c46 NEVER LOWERED,
J5 c46 AGREES. Built: GREEN. Plants, each RED with exit 1, each on the
invariant R24 names: `head` (J1, J2, J3, J5), `watcher-reparse` (J2, J3),
`rule-note-only` (J1), `c46-lowers` (J4). **The gate's first run read J2 RED
on the BUILT watcher** — the watcher alarms once per key per day and the gate
shared one health root across states: a fault in the gate, fixed (a fresh
health root per state), recorded because it is the shape that makes a gate
read RED for the wrong reason.

**Does the simulation miss a scenario the research covered?** Knight's
undelivered signal: J1. Parser differential: J2, J5. The B source's "no alarm
without an action, none while trading": J1 is two-sided and the P0 names the
re-arm. NOT covered: repeat paging. The rule emits one candidate per reading
with a stable key per status; the outbox's repeat and mute policy belongs to
the alerts layer and was not re-measured — a LIMIT.

### 7.7 Break test before adopting

* **Reused holdout / hindsight labels / small N per cell / uncounted
  trials:** not applicable — states are enumerated and fuzzed and every
  reading is exact; the CL-250 prediction is deterministic scenario runs.
* **Cost differences:** none enter.
* **A settled ruling it re-opens:** none. CL-230's ruling is the premise of
  both; R-CL230-2/3 are read, not changed; CL-89's tiers gain a condition at
  an existing tier, provisional.
* **An existing module it duplicates:** none — it REMOVES three duplicate
  parsers. `scripts/crypto_probe_run.py` still parses the file itself
  (*"assert ks.get("enabled") is True"*); it halts on anything but a JSON
  true, by assertion or by a raise, so it agrees with the bot in every
  direction that matters — a LIMIT, not this build.
* **The live estate today:** `data/kill_switch.json` reads
  `{"enabled": true}`, ARMED; the watcher, the rule and c46 read it
  quiet/GREEN before and after.

### 7.8 Leftovers

* `scripts/crypto_probe_run.py` parses the file itself — LIMIT, it halts on
  everything but a JSON true.
* `_kill_switch_record` (F4-3's builder) also builds its risk manager live
  disabled — LIMIT, `f4_3_oracle` reads only fire events, so the
  construction cannot move F4-3.
* repeat paging of the new P0 — LIMIT, the alerts layer owns delivery
  policy.
* the `[]` row of the watcher plant was already RED on HEAD — LIMIT, a twin
  inside a plant's parametrisation, kept for coverage and stated.

**Agreement:** the three legs agree — the A sources (an undelivered signal
and a parser differential are defects; a test a planted fault cannot fail
tests nothing about it), the vault (§46.3 gives a verdict-preserving repair to
engineering; §46.4 class 1) and the simulations (CL-250's four cells; CL-251's
five invariants GREEN, four plants RED). They DISAGREE twice, and both are
kept: the fault row's own repair proposal was insufficient, which only
running it showed; and the B source pulls against more paging, which is why
J1 is two-sided rather than "page on anything odd".

---

*Dated addition, 2026-10-15 (append; session prod-e0). §§1–7 stand unedited.*

## 8. RATIFIED (ledger addendum 715) — and the two wordings the code did not yet meet

Hussain ratified the three rulings on 2026-10-15 (*"for item 1 the
recommendation is accepted"*, ledger addendum 715, commit d9063b7), after a
separate pre-registered break test
(`artifacts/breaktest_provisionals_2026-10-14/killswitch/`). **R-CL230-2** as
worded. **R-CL230-3** and **R-CL251-1** with the wording that break test
forced, which the code did not match; both are built here.

### 8.1 R-CL230-3 — "a re-arm writes the JSON literal `true`; the alert names the value it found"

Every CORRUPTED reason now quotes what was read: a non-boolean `enabled` as
its JSON (`"false"`, `null`, `1`), a non-object or unparseable body as the
`repr` of its first 60 characters (so an empty file, a BOM or a control byte
is visible). The missing-file reason names the re-arm as
`{"enabled": true}`, `true` the JSON literal, and so does the alert's re-arm
line. Nothing the bot DECIDES changed: `check`'s status, `enabled` and
`fail_closed` are byte-for-byte as before on every state (the CL-230 gate's
I1–I3, re-run GREEN).

### 8.2 R-CL251-1 — "P0 only while a live order runner holds the account lock, or on two consecutive bad alert polls; otherwise P1"

* **The runner.** `adaptive_apex/runtime/account_lock.py` `holders_elsewhere`
  probes each `live-*.lock` without waiting and releases at once — a runner
  starting in that instant waits at most one 50 ms poll inside its own 5 s
  bounded acquire. It creates no file and writes no holder record.
* **The two polls.** `rules.evaluate` is one alert poll; it keeps the count of
  consecutive bad polls per root, in process. **The price, stated:** a
  notifier restart resets it, which delays a P0 by one poll and never
  suppresses the P1. A persistent counter was rejected: a new file under
  `data/` reads `U-UNCLASSIFIED` to `adaptive_apex/governance/live_stores.py`,
  and the outbox cannot carry it, because a P1 deferred in quiet hours writes
  no row, so the streak would be invisible overnight — when it matters.
* **The key.** The escalation is its own key (`...:P0`). Under the P1 key,
  `adaptive_apex/alerts/queue.py` `plan` would HOLD a P0 for its 30-minute
  repeat interval (measured by reading `plan`: a P0 whose key has one send and
  no resolution is held until `P0_REPEAT_S`). The P1 key stays on the record
  beside it, so the queue never reports it resolved while the switch is still
  broken.

### 8.3 Measured

`scripts/mc_cl251_switch_observers.py` gains **J6 THE RATIFIED TIER** (a first
bad poll with no runner pages P1 only; a second adds P0) and a fifth plant,
`always-p0` (the provisional wording). As built: GREEN on seeds 20261014, 7
and 1015; every plant RED on exactly the invariant R24 names. J1 now reads "a
page, P0 or P1, exactly when the bot stops". `tests/test_cl251_ratified_tier.py`:
11 plant nodes FAILED on HEAD 8521ccf; its three twins (a good poll resets the
streak, a trip never counts, no lock files means no runner) exercise the new
probe and streak, so they could not run there; all 14 pass after.
**A fault in the first draft of the test, found by running it:** the
lock-holding subprocess acquired through a temporary object, which was
collected, its handle closed and the lock released before the probe ran — the
probe was right and the plant was wrong.

### 8.4 Found by the same break test, LOGGED and NOT built

Both move a reading from STOP toward GO, which addendum 718 keeps as a
HALT-class choice for Hussain; each fault row carries its question.
* a BOM-prefixed re-arm reads CORRUPTED — 7 of 13 PowerShell 5.1 write
  methods emit a BOM (`killswitch/census*`);
* one transient unreadable read latches the live loop — 28.7% of reads bad
  under a concurrent `write_text`, 16.1% under `os.replace`; a ~0.3 s retry
  removes it in that test (`killswitch/race*`).

**Agreement:** the ratified wording, the code and the gate now agree. The one
disagreement kept is the in-process streak's restart price, stated above.

---

*Dated addition, 2026-10-15 (append; session prod-e0). §§1–8 stand; two of
their sentences are struck above, in place.*

## 9. CL-267 and CL-268 — RULED by Hussain ("accept", ledger addendum 724) and BUILT

* **CL-267.** `KillSwitch._evaluate` decodes a UTF-8 BOM before `json.loads`;
  nothing else is loosened — a UTF-16 file still fails to decode and reads
  CORRUPTED, and R-CL230-2/3 apply to the bytes after the BOM. **The re-arm
  guidance is now simply: write `{"enabled": true}`; a BOM in front is read
  through.**
* **CL-268.** `KillSwitch.check_settled` is the live loop's reading
  (`adaptive_apex/run_live_loop.py`): a CORRUPTED or MISSING-global reading is
  read once more after `REREAD_AFTER_S` (0.3 s, the ruling's figure) before
  the loop acts; a written `false` halts at once, with no sleep; a missing
  scoped file (never fired, GO) is never re-read.

**Measured** (`scripts/mc_cl267_cl268_bom_and_reread.py`, R24 literal): B1 —
over the CL-230 gate's states with and without a BOM, a BOM changes a reading
ONLY into the reading of the same bytes without it; B2 — the eight-row re-read
table; B3 — the race the ruling names, ONE person's rewrite landing while the
loop polls, real threads and the real sleep: a bare `check()` loop latched in
**60 of 60** trials, `check_settled()` in **0 of 60**. GREEN on seeds
20261015, 7 and fresh 1016; each plant (`no-bom`, `no-reread`,
`reread-on-false`) RED on its named invariant. The CL-230 gate keeps **0
STOP->GO** on every seed; the 4 transitions per seed that a BOM now opens
(a BOM in front of `{"enabled": true}`, each scope) are counted apart as
`bom_rearm_to_go`, and nothing else is exempt. The CL-251 gate's J4 exempts
exactly the same case (HEAD's c46 could not decode a BOM).

**The price, stated.** A genuinely unreadable or missing switch halts the live
loop about 0.3 s later. **Not gated, and stated:** under a CONTINUOUS writer
(the break test's ~1,800 writes/s) the re-read is bad about as often as the
first read, so the loop can still latch there; nothing in the estate writes
the switch continuously. The paper loop (`adaptive_apex/run_paper_live_loop.py`)
still reads `check()`: it sends no orders, and the ruling names the live loop.
