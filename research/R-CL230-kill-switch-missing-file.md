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
2. *A re-arm written by Windows PowerShell 5.1 with `-Encoding utf8` carries a
   BOM and reads CORRUPTED.* True, and true on HEAD as well (`read_text` with
   `utf-8` refuses the BOM): stopped, never wrongly go. LIMIT (§6.9).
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
* a BOM-prefixed re-arm reads CORRUPTED (stopped) — LIMIT, the safe direction
  and HEAD's behaviour too.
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
