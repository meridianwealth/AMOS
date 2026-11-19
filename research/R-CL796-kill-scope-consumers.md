# R-CL796 — which order senders consult which kill-switch scope (F204-KILL-SCOPE-UNCONSULTED)

Session A9, worktree wt-A9, 2026-11-19. Rows: CL-796 (handed, batch B-7, Hussain
"yes"), and CL-885, CL-886, CL-887, logged through the door by this research
(vault ebe925e7 and a03455cb; code de3028a3 and bfdbe76a). Measured on this tree
at 1dd85e6d / bfdbe76a.

## Route (R4)

**The claim.** CL-796: *"The kill switch's VENUE, INSTRUMENT and STRATEGY scopes
can be written but no production component consults them; only the GLOBAL and
PAPER scopes are wired."* (vault `05-build/open-items.md`, row CL-796.)

1. **Our cached data.** The live root's `data/` holds exactly one switch file,
   `data/kill_switch.json`, reading `{"enabled": true}` (mtime 2026-06-10). No
   `kill_switch_*.json` scoped file exists anywhere under the live root
   (`find -maxdepth 4 -name "kill_switch*.json"`). So nobody has tripped a
   scope yet: the gap is latent, not yet a lost stop.
2. **The failing thing's own docstring.** `adaptive_apex/runtime/kill_switch.py`
   `KillSwitch.check`: *"a missing SCOPED file keeps meaning never fired: scoped
   files are written only when a stop fires
   (`kill_conditions.KillSwitchMonitor._write_disabled`)"*. The writer is named;
   no reader is.
3. **Provenance and its scope.** Vault `05-build/milestone-notes/M07-notes.md`
   line 72: *"The kill-switch scope mechanism is built and tested but nothing
   calls it with a non-`GLOBAL` scope"*. Open item 13 states the scope of that
   acceptance: *"Inert today because Apex trades exactly one instrument on
   exactly one venue with no named strategy variants … becomes load-bearing the
   first time Apex runs live/paper trading across more than one instrument,
   venue, or strategy simultaneously."* **That condition now holds**: the bar
   loop's order module (`adaptive_apex/runtime/bar_orders.py`, F153 / CL-521)
   turns every sub-day strategy's decision into an order intent carrying its
   own `strategy_id`, `symbol` and `venue`, and T2's `--live` does the same per
   daily strategy. The inert premise has expired; clause (c) applies: the
   acceptance explained an absence of need, not the present state.
4. **Who consumes the value.** Every production reader, by grep of
   `KillSwitch(` over `adaptive_apex/` and `scripts/` (mc_ scripts and tests
   excluded):
   | Reader | Kind | Scope read |
   |---|---|---|
   | `adaptive_apex/run_live_loop.py:113` | live order sender (validate-only today) | GLOBAL, anchored |
   | `adaptive_apex/run_paper_live_loop.py:83` | paper | PAPER |
   | `scripts/loop_bars.py` `_kill_switch` | live order sender (`--live`) | GLOBAL, **cwd-relative** (CL-886) |
   | `scripts/crypto_probe_run.py:104` | live probe | GLOBAL, anchored |
   | `scripts/t2_live_run.py` `_live_order` | live order sender (`--live`) | **none** (CL-885) |
   | `adaptive_apex/runtime/execution_probe.py` / `scripts/run_execution_probe.py` | live probe (`--confirm`) | **none** (CL-887) |
   | `alerts/rules.py:126`, `health/monitors.py:1766`, `health/watcher.py:421` | observers | GLOBAL only |
   | `scenarios/apex_harness.py:2025` | scenario F4-4 | GLOBAL and INSTRUMENT, path isolation only |
   No reader passes VENUE, INSTRUMENT or STRATEGY. The claim **survives**.
5. **The store of what happened.** No scoped file has ever existed in the live
   root (step 1); `data/live/order_events.jsonl` rows carry `strategy_id`,
   `symbol` and `venue` (CL-538), so the keys a scoped stop needs are on every
   order.
6. **The ledger.** No disposition of GOV-Q7 (iii) or open item 13 exists: both
   read OPEN, subsumed into X14 by addendum 603. CL-771 (A1, 2026-11-17) gave it
   this row. The row's own ruling cell: *"no (which component consults which
   scope is a design call recorded in the build)"*.

Answered at step 4: the defect claim stands, and the census found three more.

## Check what exists (S3, S4)

`tools/capability_inventory.py --check kill_switch` (8 modules), `--check
halt`, `--check pause`, `--check scope_id` (none). Read: `runtime/kill_switch.py`,
`runtime/kill_conditions.py` (the scoped WRITER, with no production caller),
`runtime/live_risk.py` (a boolean `kill_switch` flag, no reader of its own),
`testing/risk_switches.py` (tier 1 trips the GLOBAL file only),
`runtime/money_path.py` (`paths(mode, root).kill_switch`, absolute), and
`runtime/bar_orders.py` `preflight` (one reading per pass, for every intent).
Nothing resolves a scoped file's location from a root, and nothing combines
GLOBAL with scoped readings. No module to reuse beyond `KillSwitch` itself,
which this build extends rather than duplicates.

## Differential

* **G1: the scopes are unconsulted (CL-796 as written).** Evidence for: step 4.
* **G2: the scopes are consulted nowhere because they have no stable location.**
  `KillSwitch(scope=…)` without a path writes `data/kill_switch_<KEY>.json`
  *relative to the cwd*, while every live sender since F105 reads an ABSOLUTE
  path under the registered root. A reader built today with
  `KillSwitch(scope="INSTRUMENT", scope_id=s)` would read a different file from
  one placed beside the anchored GLOBAL switch. Evidence for: `kill_switch.py`
  `__init__`; `money_path.paths`. G2 is real and is a precondition of G1: wiring
  readers without one resolver would make a scoped stop land in one place and
  be read in another — CL-886's mechanism exactly.
* **G3: the senders' census is incomplete, not just the scopes.** Evidence for:
  CL-885 (T2) and CL-887 (IBKR probe) read no switch at all.
* **Separating evidence.** G1 alone predicts the global stop holds every sender;
  it does not (G3). G1 without G2 predicts a reader's file and the root's file
  agree; they do not (CL-886). All three hold; the gap is their union.

## Gap (R3)

**Missing:** one reading, taken by every order sender at the moment of each
order decision, that combines the anchored GLOBAL switch with the VENUE,
INSTRUMENT and STRATEGY switches for THAT order, read from ONE location
derived from the same root, and names which scope stopped it.
**Today in its absence:** a scoped stop, if written, is obeyed by nothing; the
bar loop reads GLOBAL once per pass from its cwd; T2's daily `--live` and the
IBKR probe read nothing.

What the mechanism does that the check does not require: (a) it re-reads the
switch per DECISION, not per pass, as ARCH-06 §29 requires (*"Never cacheable
… kill-switch state … re-evaluated on every decision, without exception"*);
(b) one resolver places scoped files beside the anchored GLOBAL file, so a
writer and every reader agree by construction; (c) it lists every scoped file
under a root with its state, so an observer can show a tripped scope that no
order has yet hit.

## Classification (step 6)

Not money, not the universe or compliance, not an amendment, not an
append-only rewrite, not an external send, and no NEW NUMBER: the re-read
uses the ruled 0.3 s (CL-268). It touches the venue order path only by
**holding** orders a stop names; it can never send one that today's code
would hold. The row is ruled engineering's (`needs_ruling: no`). The design
choices (which sender reads which scope; a scoped stop holds exits as the
global one does; a scoped stop in the single-instrument live loop holds and
cancels but does not end the process) are recorded as PROVISIONALS under
addendum 718 and routed to Hussain via amos-assistant.

## Pre-mortem

Assume this failed in a month. Why?
1. A scoped file was written under a key no order carries (`Kraken` vs
   `kraken`, `BTC/USD` vs `BTC-USD`, `sid|variant` vs `sid`): the stop is on
   disk and holds nothing. Mitigation: one key function shared by writer and
   reader (venue lower-cased, strategy id bare, the symbol as the order
   carries it), and the root listing (c) shows every tripped scope so an
   orphan is visible.
2. A new order sender is added and does not call the reading. Mitigation: a
   census test over every module that builds a venue order request
   (`submit_order(` / `place_order(` callers) asserting it reads the order
   reading — the same shape that found CL-885 and CL-887.
3. A corrupted scoped file stops one scope forever while the operator looks at
   GLOBAL. Accepted: CORRUPTED stops, as for GLOBAL (CL-230's rule); the
   listing names it.
4. A scoped stop holds an EXIT and leaves a position open. Accepted as the
   global switch's existing semantics (bar_orders holds every intent); NFA
   9046 is the one source that would let liquidating orders through, and
   adopting that is a policy change for a ruling, not this build.

## Research (graded)

| Grade | # | Source | Grade note | Finding | Scope |
|---|---|---|---|---|---|
| A | 1 | EU RTS 6 (Delegated Reg. 2017/589) Art. 12(1)-(3), legislation.gov.uk/eur/2017/589/article/12 | (binding text) | *"cancel immediately … any or all of its unexecuted orders submitted to any or all trading venues"*; 12(3) *"identify which trading algorithm … is responsible for each order"* | Cancels working orders, venue-scopable, attributable per algorithm; silent on blocking new orders, exits, re-arm |
| A | 2 | RTS 6 Art. 15(3), 15(5) | - | 15(5): controls *"on exposures to individual clients, financial instruments, traders, trading desks or the investment firm as a whole"*; 15(3): *"disabled until re-enabled by a designated staff member"* | Pre-trade controls, per instrument and firm; the only re-arm rule found (a person) |
| A | 3 | SEC Rule 15c3-5 (c)(1)(i), (d) | - | controls *"under the direct and exclusive control of the broker or dealer"* | US market access; customer and firm level; no kill-switch text |
| A | 4 | SEC Knight Capital, Rel. 34-70694 (2013), via the SEC press release 2013-222 | (secondary reading) | controls *"not capable of preventing the entry of orders"* | The regulatory case of a control that existed and did not hold the order path; our R-CL230 note quotes the order itself |
| A | 5 | CFTC Reg AT proposal, 80 FR 78824, §1.80(a)(2), (b)(1) | (proposal, not binding) | controls at the AT Person level *"or such other more granular level … by product, account"*; *"Cancel selected or up to all resting orders"* | US futures; selective cancellation; withdrawn later (not fetched) |
| A | 6 | NFA Interpretive Notice 9046 | (SRO rule) | block subsequent orders *"in their entirety or by kind"*, e.g. not *"orders that liquidate"* | **Argues the other way on exits**: the only source letting risk-reducing orders through |
| A | 7 | Subrahmanyam (1994) J. Finance 49(1), abstract | - | halts *"may have the perverse effect of increasing price variability"* | **Argues against halts**: market-wide halts, not a firm's own switch |
| A | 8 | Chen, Petukhov, Wang, Xing (2024) J. Finance 79(2), abstract | - | magnet effect near a breaker | Market-wide; not a firm switch |
| A | 9 | FCA multi-firm review 2025 §3.3.1 (paraphrased by the fetch) | (regulator), not verbatim) | controls placed so orders cannot leave the gateway; poorly owned controls | Not relied on: not verbatim |
| E | E | A planted scoped stop honoured on every order path | - | pre-registered as this build's gate, `scripts/mc_cl796_kill_scope.py` | — |

FIA's 2024 best practices (B: an industry body representing FCMs and
exchanges) could not be fetched this run; `research/R-CL116-double-send.md`
quotes it from an earlier run and is not re-cited here. The research leg was a
`research-leg` subagent on 2026-11-19; its quotes 3 to 5 were split by the
fetch tool and joining words may be paraphrased, as it said.

**Decided on A:** a kill must be scopable to venue, instrument and the
algorithm responsible (RTS 6 Art. 12, 15(5)); re-arming is a person's act
(Art. 15(3)), which matches CL-230's re-arm-by-writing rule. **Shaped, not
decided:** exits (NFA 9046) — left as the global switch's existing semantics
and named as a provisional. **Not leaned on:** the halt literature (7, 8)
argues against market-wide, automatic halts, not an operator's scoped stop;
it is the reason no automatic scoped trigger is added in this build
(`KillSwitchMonitor` stays without a production caller, named as a LEFTOVER).

## Reconciliation

* **Code** runs GLOBAL (anchored in two senders, cwd-relative in one, absent
  in two) and PAPER; scoped files have a writer and no reader.
* **Vault** (M07 notes, open item 13, GOV-Q7 (iii)) intended scopes and
  explicitly deferred the consumer choice *until* multi-instrument trading;
  that trigger has fired (step 3). The disagreement is a **stale premise**,
  not a contradiction of intent.
* **Research** (A) requires venue, instrument and algorithm scopes; it agrees
  with the vault's intent and disagrees with the code's state.
* The vault's own docstring in `kill_conditions.py` says *"`LiveRiskManager`
  and every other reader consult `KillSwitch.check()`"* — `LiveRiskManager`
  takes a boolean and reads no file. That sentence is a stale document; noted
  for the addendum, not rewritten here.

**Agreement:** (provisional, steps 2 to 10; restated at step 15) code, vault and research AGREE that orders must be stoppable by venue, instrument and the strategy responsible; they DISAGREE on the present state only because the vault's deferral rested on a single-instrument premise that the bar loop's order module (F153) ended, and the code was never revisited. Research and vault DISAGREE on nothing material; the research's one dissent (NFA 9046, exits pass) is left to a ruling.

## Own measurement (step 10)

Measured on this tree and on the live root, 2026-11-19:
* live root `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\kill_switch.json`
  = `{"enabled": true}`; zero scoped files.
* `releases\r20261118-9af1181`, `r20261118-abce320`, `r20261119-784e31a`:
  `data` is a junction to the live root's `data`, and `releases\current` points
  at `r20261118-9af1181`. So the registered bar loop daemon (`daemon_manager.py`
  `bar_loop`, `cwd=ROOT`) resolves the cwd-relative GLOBAL file to the live
  file **through the junction**: CL-886 is latent for the daemon and live for an
  operator's `loop_bars.py --live` started from any other directory, or with
  `--root`.
* No `loop_bars` process was running at the time of measurement (Win32_Process
  query).

(Steps 11 to 15 — contract, plants, simulation, break-test, triangulation — are
appended below as they are done.)

## Contract (step 11)

What WILL go quiet: CL-796, CL-886, CL-887 and CL-889 (and CL-885 when T2's
`_live_order` reads the order reading). What must NOT move: every existing
kill-switch test (`tests/test_kill_switch_scopes.py`, the CL-230, CL-251 and
CL-267/268 gates), the bar loop's shadow tests (`tests/test_f153_bar_loop.py`)
and the probe's tests (`tests/test_execution_probe*.py`); the live loop's
GLOBAL behaviour (any GLOBAL stop that reads not enabled ends the loop, as
before). By: the close of F204.

## Pre-registration (step 13), written before `scripts/mc_cl796_kill_scope.py`

**The question.** Does the shipped per-order reading hold exactly the orders a
stop names, on the shipped path (`scripts/loop_bars.py` `_kill_switch` into
`order_step` into `bar_orders.preflight`), and would each of the three earlier
shapes have failed?

**A world.** A fresh root with a GLOBAL switch (enabled with probability 0.85;
otherwise written false, missing, or corrupted, a third each), a universe of 4
strategies, 3 venues and 5 instruments (symbols with and without an exchange
suffix), and for each scope id a switch file with probability 0.25, its state
stopped, re-armed (`{"enabled": true}` written by a person) or corrupted
(0.6 / 0.25 / 0.15), written under a random WRITER spelling: a venue in any
case, an instrument bare or suffixed, a strategy bare. Then 6 order intents
(entries and exits), each a random (strategy, venue, instrument). All figures
are **chosen a priori** to put every combination in every seed; none is a
threshold in a decision path.

**Truth.** An intent must be HELD iff the GLOBAL switch stops, or a switch
whose identity matches the intent (venue case-insensitively; instrument by
symbol or its bare form; strategy by bare id) is stopped or corrupted. A
re-armed scope does not hold. Exits are held like entries (the global
switch's existing rule; PROVISIONAL).

**Arms**, on the same world: SHIP (the shipped path); P1 the HEAD shape (GLOBAL
only, from the root); P2 CL-886's shape (GLOBAL only, from the cwd, whose
switch differs from the root's); P3 the reading without key spelling (venue,
instrument and strategy keys used exactly as the order carries them).

**Hypotheses.**
* H1: SHIP sends no order the truth holds: false-pass = 0 in every world.
* H2: SHIP holds no order the truth passes: false-hold = 0 in every world.
* H3: each plant is RED: P1's and P3's false-pass rates are each > 0.02 over
  the run, and P2's error rate (false-pass + false-hold) is > 0.02.
* Worlds: 600 per seed, chosen a priori (a rate of 0.02 over 3,600 intents has
  a standard error near 0.002). Seeds: fixed 796 and 20261119, and the run day
  as a fresh seed.

**What would overturn the build:** H1 or H2 failing on any seed.
**Scenarios the research covered** that the world includes: venue and
algorithm scopes (RTS 6 Art. 12), instrument scope (Art. 15(5)), a person's
re-arm (Art. 15(3)). Not in the world, stated: cancelling a WORKING order
(the bar loop sends IOC only, nothing rests; the live loop's `HOLD_SCOPE`
cancels through `halt_and_cancel`, pinned by unit test, not simulated), and
exits passing (NFA 9046), which is a ruling, not this build.

## Simulation (step 13), as run

`scripts/mc_cl796_kill_scope.py`, output in `artifacts/mc_cl796_kill_scope.json`,
seeds 796 and 20261119 (fixed) and 1119796 (fresh; the run day equals the second
fixed seed, so a distinct fresh one was taken). 600 worlds and 3,600 intents a
seed. Derived from data (the gate's own worlds):

| Arm | false pass | false hold |
|---|---|---|
| SHIP | 0.0000 on every seed | 0.0000 on every seed |
| P1 (GLOBAL only, root) | 0.389 / 0.384 | 0 |
| P2 (GLOBAL only, cwd) | 0.17 / 0.15 | 0.44 / 0.47 |
| P3 (raw keys) | 0.151 / 0.151 | 0 |

H1, H2 and H3 hold on every seed: PASS. P3's misses are the instrument spelled
bare by a writer while the order carries the suffix (on this machine's
case-insensitive filesystem a venue's case alone cannot miss; on a
case-sensitive one it would, and SHIP lower-cases it either way). The re-read
wait is skipped in the gate for every arm (the re-read itself runs).

## Break-test before adopting (step 14)

* **Reused holdout:** none. No figure is fitted, and the worlds are generated
  per seed.
* **Hindsight labels:** none. Truth is the stop on disk at decision time.
* **Small N per cell:** 3,600 intents a seed and every arm sees the same
  intents. The rarest cell (a corrupted scoped file) is about 0.25 × 0.15 of
  scope ids. It is present in every seed, and a unit test also pins it
  (`test_order_reading_a_corrupted_scoped_file_stops_after_one_reread`).
* **Uncounted trials:** one design, run once on the fixed seeds and once fresh.
  The first focused run was RED on a CL-268 source pin. The design was changed
  to keep the live loop's settled GLOBAL read byte-identical, adding the scoped
  read beside it (`include_global=False`). That change is recorded here, and
  the pin was NOT edited (R3).
* **Cost differences:** each order makes up to 5 small file reads (GLOBAL,
  VENUE, two INSTRUMENT spellings, STRATEGY). A missing scoped file is not
  re-read. A corrupted one costs the ruled 0.3 s once.
* **A settled ruling it re-opens:**
  * CL-230: a missing GLOBAL file stops, and a missing scoped file has never
    fired. Kept.
  * CL-268: the 0.3 s re-read. Kept, and also applied to scoped files.
  * F105: absolute paths under the root. Extended to scoped files.
  * CL-521: bar_orders' preflight. Unchanged; it takes the reading as before.
  * Paper's own scope (F105 / CL-373). Untouched: the paper loop still reads
    PAPER only, so a live scoped stop does not halt paper.
  * Nothing ruled is re-opened.
* **An existing module it duplicates:**
  * `KillSwitch` is extended, not copied.
  * `kill_conditions.KillSwitchMonitor` still writes through `self.kill_switch.path`.
  * `risk_switches.trip_operational` writes GLOBAL only.
  * Neither is duplicated. Neither is yet given `scoped_switch` (LEFTOVER: the
    monitor has no production caller, which is its own question).
* **What broke and was fixed:**
  * The live loop's first version raised on a corrupted GLOBAL switch, where the
    old code `break`s on any not-enabled GLOBAL reading. It was restored to the
    old branches, and the restoration is pinned.
  * The comment block was duplicated in an edit. It was removed.

**Provisionals, under addendum 718 (routed to Hussain via amos-assistant):**
* **R-CL796-1:** a scoped stop holds EXITS as well as entries, as the GLOBAL
  switch already does in bar_orders. NFA 9046 would let liquidating orders
  through; that is a policy for a ruling.
* **R-CL796-2:** a scoped stop in the single-instrument live loop cancels the
  loop's working orders and holds it running, so a person's re-arm resumes it
  without a restart. A GLOBAL stop still ends the loop.
* **R-CL796-3:** the IBKR probe's kill reading holds the BUY. It does not hold
  the SELL that unwinds a filled BUY (the §32 stranding hazard).
* **R-CL796-4:** an INSTRUMENT stop holds an order whose symbol matches the
  stop's symbol or its bare form (before the last dot). This over-holds a
  dotted share class carried bare.

## Triangulation (step 15)

**Agreement:** the three legs AGREE:
* **Research (A):** RTS 6 Art. 12 and 15(5) require venue, algorithm and
  instrument scopes, and a person re-arms (Art. 15(3)).
* **Vault:** M07 and open item 13 intended the scopes and deferred only the
  consumer choice, until multi-instrument trading.
* **Code:** after the build, every live order sender reads one per-order
  reading. The census pins it for four senders, and T2's joins with CL-885.
* **Simulation:** SHIP is exact on 10,800 intents, and each earlier shape is
  RED.

They DISAGREE in two places, both recorded rather than resolved:
* **Exits.** NFA 9046 (A, an SRO rule for FCM order routing) would pass
  risk-reducing orders. The estate's GLOBAL switch holds them, and this build
  follows the estate (R-CL796-1).
* **Automatic triggers.** The halt literature (Subrahmanyam 1994; Chen et al.
  2024; A, market-wide halts) argues against automatic halts.
  `KillSwitchMonitor`'s automatic scoped writes remain unwired, and this build
  adds none.

## CL-885 and the Kraken probe (second landing, 2026-11-19)

A2 released `scripts/t2_live_run.py` (F03). `_live_order` now reads `kill_switch.order_reading` (GLOBAL, venue, instrument, strategy) after the F105 root verdict and before the account lock, the journal or the adapter. An unreadable switch refuses. Plants, RED on HEAD and green after: `test_plant_cl885_t2_refuses_before_the_send_while_a_switch_stops`, one per scope. The twin, green on both: `test_twin_cl885_t2_sends_when_no_switch_stops`.

`scripts/crypto_probe_run.py` keeps its F105-pinned `KillSwitch(...).check_settled()` GLOBAL read. It then reads the scoped switches with `include_global=False`, the same shape as the live loop.

`tests/test_f132_t2_reads_and_journal.py::test_the_order_path_hands_the_body_the_live_journal` stubbed `money_path.paths` with no `kill_switch`, so the new fail-closed read refused it. Its stub now carries an armed switch file. Its criterion, that the journal is handed to the body, is unchanged. Collected: 45 before, 45 after.

**Agreement:** unchanged from step 15. All six live senders now read the order reading, and the census pins them.
