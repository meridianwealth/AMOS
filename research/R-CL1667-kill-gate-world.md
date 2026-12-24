# R-CL1667 — the kill-scope gate's world carries the order path's later ruled gates

Session A6, worktree wt-A6, F204 / CL-1667 (logged by A5, 2026-12-24; handed to A6 by
amos-assistant). Base 72469bc4b. Written 2026-12-24.

## Route

**The defect claim (CL-1667, vault `05-build/open-items.md`):** `scripts/mc_cl796_kill_scope.py`
reads RED, quote: *"H2: SHIP held 1586 order(s) no stop names"*, and the row's impact cell says
*"a kill switch that holds orders no stop names is over-blocking on the live order path; if the gate
is right, live orders are held without a recorded reason"*.

R4, in order:

1. **Our own cached data.** Re-run at 72469bc4b, seed 796: rc 1, the same 1,586 of 3,600. Reproduced.
2. **The failing thing's own docstring.** The gate's truth is *"held iff GLOBAL stops or a switch
   matching the intent's identity stops or is corrupted"*: it models the kill reading as the ONLY
   reason an order is held. It was pre-registered 2026-11-19 (CL-796, addendum 1364).
3. **Provenance and its scope.** The world was written before three gates on the same path existed.
4. **Who consumes the value.** `scripts/loop_bars.py` `order_step` holds a row whenever ANY reason is
   present (`ok = not reasons`), and each row carries its reasons. **Step 4 answered:** every one of
   the 1,586 false holds carries a non-kill reason and none carries a kill-switch reason
   (`research/data/R-CL1667/attribution_on_head.json`, script beside it):
   - 777 ENTRY: *"live stop: the live stop switch for bar_loop is OFF (R-CL1085-1 (ledger addendum
     1911), A3+A1: every live entry is refused until Hussain turns it on)"*:
     `adaptive_apex/runtime/bar_orders.py` `preflight`, built d86c0bfbb (F28 / CL-1085);
   - 809 EXIT: *"CL-1180: no filled quantity is on record to sell"*: `scripts/loop_bars.py`
     `order_step`, built 392e9afed (F268 batch 2).
   Once those two are given their preconditions a third appears, CL-1168's pilot book
   (*"the pilot book cannot be read, so no entry is sent: EnvelopeUnreadable"*), from the same F268 work.

The row's open question (clause (b), "the commit that moved it has not been found") is answered:
392e9afed lies inside 0ba5bb7e..7f9cd1f48 (`git merge-base --is-ancestor`), which is why r20261223-7f9cd1f
read RED; d86c0bfbb landed after it and adds the ENTRY holds at HEAD. Neither commit touches the gate
(`git show --stat`: 0 lines naming mc_cl796). Both updated the CL-796 consumer tests, which say in
their own dated notes *"These worlds test other gates, so the switch reads ON here and each READY
strategy declares a stop"* and *"the world carries the ruled file, as a real root does"*
(`tests/test_cl796_kill_scope_consumers.py` lines 28-30 and 45-47).

**The defect claim does NOT survive as stated.** The kill switch is not over-blocking, and no live
order is held without a recorded reason: each hold names a ruled gate. What does survive, and is worse
than the row says: the gate is **blind**. All four arms read false_pass 0 and false_hold 0.4406, so
H3's plants no longer go RED either. H1 (no false pass) is vacuous for entries while every entry is
held anyway. The H3 lines were not visible because `fails[:20]` cut them below the world lines.

## Check what exists

`tools/capability_inventory.py --check` was run 2026-12-24 for "live stop switch" (one module: this
gate, after the edit's docstring), "pilot envelope" (`runtime/pilot_book.py` and this gate) and
"kill scope gate" (none). No module isolates a gate's world from the order path's gates. The
neutralising pattern already exists, in the two consumer test files (`_cl1085_live_stop_switch_on` in
`tests/test_cl796_kill_scope_consumers.py` and `tests/test_f268_bar_loop_position.py`). So does
`live_stops.HARNESS_UNGATED`, but `order_step` cannot be handed it: it passes no `stop_switch` to
`preflight`. Nothing new is needed beyond what those tests already do, plus the W0 guard below.

## Differential

- **G1: the gate's world is stale.** It gives none of the later ruled gates its precondition, so
  their holds read as kill holds. Evidence for: the attribution is 1,586 of 1,586 non-kill, 0 kill.
- **G2: the kill reading over-blocks** (the row's reading). Evidence against: no false-hold row
  carries a `kill switch:` reason; with the preconditions supplied, SHIP reads 0 false holds in
  10,800 intents over three seeds.
- **G3: order_step regressed and holds without reason.** Evidence against: every held row has at
  least one reason (attribution).

The evidence separates them: G1.

## Gap

**What is missing:** the gate has no way to tell a hold by the kill reading from a hold by any other
gate on the order path. When a new ruled gate lands without updating the gate's world, the gate
misreports it as kill over-blocking, or (as here) goes blind with its plants silently GREEN.
**What the system does today in its absence:** the gate reads RED on H2 for a reason that is not
its own subject, the plants stop measuring anything, and a session was sent to bisect a kill defect
that does not exist.

## Classification

This is engineering, with no ruling. The change touches only a gate script and a new test, not the
order path. It involves no money, no venue order, no universe and no compliance. No number in a
decision path moves. H1-H3, their thresholds (0, 0, > 0.02) and the seeds are unchanged.
**Stated so it can be checked against R3's "nothing about the check may be changed to accommodate
the build":** there is no build here that the check is being bent to fit. The check's world is
brought to the preconditions that three RULED builds already gave every consumer test of the same
path (add. 1911 for CL-1085; F268 for CL-1180 and CL-1168). The values supplied are chosen a priori:
stop 150 bps, dry notional GBP 10, filled qty 0.001, and the envelope copied from the consumer tests
(25 / 40 / 1000). They exist only to satisfy those gates and are never compared with anything.
**Named for amos-assistant to check, not decided past him:** this mirrors CL-742, where a
pre-registered gate was amended after RED runs and sent back. The difference is that here no
invariant, threshold or plant is amended or retired. The world gains the ruled preconditions, and a
new W0 line makes any future foreign hold fail loudly.

## Pre-mortem

Assume this repair failed within a month. Why?
- (a) A fourth gate lands on `order_step` and the world does not satisfy it. **Cured by W0:** the gate
  then fails with "W0: world INVALID" naming that gate's reason, and never reads it as H2.
- (b) Patching `read_switch` ON leaks out of the gate into a process that sends. The patch is
  restored in `finally`, pinned by `test_the_live_stop_switch_reader_is_restored`, and the gate is
  never imported by a sender.
- (c) Neutralising the live stop hides a real interaction between the kill reading and the live stop,
  for example the live stop masking a kill false-pass on entries. That interaction is the live stop's
  own subject, tested in `tests/test_cl1085_live_stops.py`. Here, the kill reading's false-pass is
  measured with nothing else holding, which is the strictest condition for H1.

## Research

| Grade | Source | Finding | Scope |
|---|---|---|---|
| B | M. Fowler, "Mocks Aren't Stubs", https://martinfowler.com/articles/mocksArentStubs.html, read in full 2026-12-24 (last sections "Further Reading", "Significant Revisions"). Sells: books (site's "Books" section, Amazon affiliate links); employer Thoughtworks; Meszaros's book is "in my series" | ARGUES THE OTHER WAY: classical tests are "mini-integration tests"; "client tests may catch errors that the main tests for an object may have missed"; stubbed tests can "run green" when expectations are wrong. Stub: "Stubs provide canned answers to calls made during the test" | unit-test design; practitioner argument, not measured |
| B | G. Meszaros, xUnit Test Patterns (Addison-Wesley 2007), pages "Fresh Fixture" and "Obscure Test" at xunitpatterns.com. NOT USED: the host refused the connection (ECONNREFUSED) on 2026-12-24; not cited for any finding | (would ground: a fixture sets up only what the test is about) | — |

**Decided on:** no A source applies. This is our own gate's hygiene, and the decision rests on our
own measurement (D, below). Fowler shapes the design: his objection is the reason the repair does not
stub silently. W0 makes the world's assumptions checked rather than assumed. The neutralised gates
are named in the gate's docstring. Each keeps its own test (`tests/test_cl1085_live_stops.py`,
`tests/test_f268_bar_loop_position.py`, `tests/test_f268_pilot_book.py`).

## Reconciliation

- **Code (what runs):** `order_step` holds on any reason. The gate counted every hold as a kill hold.
- **Vault (what was ruled):** CL-1085 is ruled OFF until Hussain turns it on (add. 1911), and CL-1180
  and CL-1168 are F268 eng builds. CL-796's FIXED cell cites this gate PASS.
- **Research:** a test that stubs collaborators can hide interactions (Fowler).

They disagree because of **an unbuilt intent**: each later build updated the consumer tests' worlds
but not this gate's. The vault's "gate PASS" is stale, not wrong at the time it was written.

## Measurement

Measured on this tree (72469bc4b), using the gate's own worlds:
- HEAD: 1,586 of 3,600 false holds, seed 796; ENTRY 777 (live stop), EXIT 809 (CL-1180); 0 with a
  kill reason (`research/data/R-CL1667/attribution_on_head.json`). P1, P2 and P3 false_pass all 0.0:
  the plants are blind.
- After (`research/data/R-CL1667/gate_run.txt`), seeds 796, 20261119 and fresh 20261224: PASS on each.
  SHIP false_pass 0, false_hold 0 of 3,600. Foreign holds 0. P1 false_pass 0.389 / 0.384 / 0.399;
  P3 0.151 / 0.151 / 0.168; P2 error 0.611 / 0.616 / 0.601. Every plant is RED (> 0.02).

**Simulation leg:** scripts/mc_cl796_kill_scope.py

The gate is itself the simulation (it carries its R24 literal), run on the fixed and fresh seeds as
above. Its plants are in `tests/test_cl1667_kill_gate_world.py`: 3 RED on
HEAD (`research/data/R-CL1667/plants_on_head_72469bc4b.txt`) and 4 of 4 green after. Scenario check:
the research's concern (hidden interaction) is covered by W0 plus each neutralised gate's own test, as
pre-mortem (c) states.

## Break-test before adopting

- reused holdout: none, since the gate has no holdout.
- hindsight labels: the truth is the world's own planted state, unchanged.
- small N per cell: 3,600 intents per seed, 3 seeds.
- uncounted trials: two shapes were tried. The first had only the live stop and the exit quantity, and
  257 of 1,200 entries were still held by CL-1168. The second is shipped. Both are recorded here.
- cost differences: none.
- a settled ruling it re-opens: none. The live stop stays OFF in `config/live_stops.yaml`; only the
  gate's reader is patched.
- an existing module it duplicates: none. The repair reuses the consumer tests' pattern.

## What the mechanism does that the check does not require

H2 going GREEN needed only the three preconditions. **W0** goes further: it makes any hold reason that
is not the kill switch's fail the gate with that reason named first, so the next ruled gate cannot
blind it silently. It also puts the invariant lines (W0, H1-H3) ahead of the world lines, so a long
failure list can no longer hide H3, as it did here.

**Agreement:** the code and the measurement agree that the holds are the later gates', not the kill
reading's, by 1,586 of 1,586. The vault disagrees only through a stale "gate PASS" left by an unbuilt
intent. Fowler disagrees with stubbing as such. The repair answers him with W0 and with each
neutralised gate's own test, rather than dismissing him.

### Break test F204-KILL-SCOPE-UNCONSULTED#1
- attack the check's own claim :: `tests/test_cl1667_kill_gate_world.py::test_a_foreign_gate_makes_the_world_invalid_and_is_named` plants a new gate holding every ENTRY; the gate fails with W0 naming it first
- include files I did not write :: `tests/test_cl796_kill_scope_consumers.py` (A9's, with A3's and A9's dated notes) run with mine: 30 collected, 30 passed
- vary the world size :: 40 worlds per test run (`tests/test_cl1667_kill_gate_world.py`) and 600 per seed in `research/data/R-CL1667/gate_run.txt`, both PASS
- try the obvious fix and show it is wrong :: the first shape (live stop ON and exit quantity only) still held 257 of 1,200 entries on CL-1168's envelope; recorded under "uncounted trials" above, with the probe `research/data/R-CL1667/attribution_on_head.py` as the method
- run it where I did not write the tests :: NOT PERFORMED (run only in wt-A6; the close's linked tree runs it at check T)
- reproduce on the unchanged code first :: `research/data/R-CL1667/attribution_on_head.json` and `research/data/R-CL1667/plants_on_head_72469bc4b.txt` (3 RED on 72469bc4b)
- walk it on the AST, not on a string :: NOT PERFORMED. W0 reads a hold reason by its `kill switch:` prefix, a string match on `bar_orders.preflight`'s message: a reworded kill reason would read as foreign and fail LOUD (W0), never pass silently
