# R-CL1085 build — the ruled live stop, wired (F28 / CL-1085)

Session A9, worktree wt-A9, 2026-12-23, base e909d204f. Hand: F28-LIVE-PATH-RESIDUE. Ruling: R-CL1085-1,
RULED by Hussain 2026-12-23, *"okay accepted"* (ledger addendum 1911). The research, the break-tests, the
simulations and the ruled recommendation are `research/R-CL1085-1-four-steps.md` (READY at 6132badf); this note
carries the drill's build sections and does not repeat them. `scripts/fix_loop.py take CL-1085` refuses rows
the checker did not open (as for CL-1109 and CL-1563), so the diagnosis and the contract are carried here.

**Simulation leg (planted run):** tests/test_cl1085_live_stops.py

The policies this build wires were simulated in the four-step note (`scripts/mc_cl1085_wiring.py`,
`scripts/mc_cl1085_crowd_levels.py`); this build moves no figure, so its own leg is the planted run above. The
crowd-levels gate's owed correction was re-run: `artifacts/mc_cl1085_crowd_levels_v2.json` (below).

## Sources (graded; the full table, with raw-byte quotes, is the four-step note's sections 2, 6, 8 and 13)

| Grade | Source | What it carries for this build |
|---|---|---|
| B | (Kraken sells exchange services) Kraken REST AddOrder, https://docs.kraken.com/api/docs/rest-api/add-order (four-step note V1, read 2026-12-22) | `price` is the "Trigger price for `stop-loss` ..."; `trigger` is `index` or `last`, default last: the adapter's `_stop_fields` |
| B | (IBKR sells brokerage) IBKR stop order page and TWS API docs (four-step note section 12.1, `f1667b657d5c574f`, `a793f050602aa05e`) | a US stock stop is simulated by IBKR and its trigger method defaults: the IBKR adapter sends `STP` and no trigger method |
| B | (Kraken sells exchange services) Kraken support, "Other order options" (four-step note section 7.1) | an untriggered stop is not in the visible book: the stop rests at the venue, which can see it (LIMIT) |

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/runtime/exit_plan.py`: *"Nothing in `LiveBot`,
`run_live_loop` or any adapter imports this module; `ENABLED_ON_LIVE_BOT` is False"*; `live_bot.py` (HEAD
e909d204f) called `self.lifecycle.on_entry_filled(quantity=..., entry_price=..., entry_ts=...)` with no
`stop_bps`; `live_kraken_adapter._to_kraken_order_type`: *"(MKT and LIMIT are); nothing was sent"*;
`tradeability.orders_to_cancel` returned every WORKING order of the instrument, a booked stop included.
**The step that answered: step 2, the failing things' own docstrings**, which name the planners as unwired by
design pending this ruling (R-CL809-1 and R-CL809-3, addendum 1629: "the planner only, with wiring into
LiveBot a later build"). Step 6 (the ledger) holds the ruling that now asks for the wiring: addendum 1911.

## Differential

* **G1 — the planners are unwired (the row's reading).** No sender places a venue stop, the cancel paths would
  pull one, the dead-man would arm over one, and T2 and the bar loop send a live entry with no stop rule.
  Separated by reading the shipped code (step 1 §1.0 of the four-step note, measured by
  `research/cl1085/measure_step1.py`). **Chosen.**
* **G2 — the planners are wired but disabled by `ENABLED_ON_LIVE_BOT`.** Refuted: nothing reads that constant
  (grep of `adaptive_apex/`, `scripts/`, `tools/` at e909d204f: only the two planners and one test).
* **G3 — the venue cannot hold our stop (an adapter gap only).** Partly true and folded into G1: the Kraken
  adapter refused the type, but adding the type alone leaves no caller.

## Gap (R3)

**What is missing:** the ruled exit (E3) and operator door (H3) in the live order path, behind a switch per
sender. **What the system does today in its absence:** a filled live position would be held with nothing at
the venue, every halt, suspension or outage would leave it bare, and the only route out of a frozen book is a
person at the venue's website, unrecorded. Exposure is zero today (no live order journaled; T2 0 of 49 ready),
so the gap costs nothing until a live entry happens.

**What the mechanism does that the check does not require.** The gates scored policies; this build makes every
sender read one module (`runtime/live_stops.py`) for the switch, the level, the trigger and the size, so a
fourth sender cannot invent its own. The stop is TENDED every tick (placed again when the venue reports it
removed), its state after a restart is the VENUE's (C2), a refused stop halts the bot by name rather than
retrying blind, and the operator door re-reads the venue's position after cancelling, so a stop that filled
mid-cancel is never sold over.

## Classification (drill step 6)

A venue order and a new number in a decision path: **parked for the sitting, and ruled there** (R-CL1085-1,
addendum 1911). The new numbers are the ruling's own: `I3_WIDEN` 2.0 (section 15's pre-registration, 4% against
2%), `GAP_P95_BPS` (section 12.1, derived from data), `BREACH_TOL` 1e-9 (the gate's own float tolerance, chosen a
priori, owed by the ruling's LEFTOVERS) and the door's `CONFIRM_WAIT_S` 30 s (chosen a priori: three times the
bot's 10 s submit deadline; past it nothing is sold). Nothing sends live until Hussain turns a switch on.

## Pre-mortem

Assume this fails within a month. Why?
1. **The switch is turned on before the validate-only send** — refused in code: ON counts only with
   `validated_by` naming a journal row (`read_switch`).
2. **A restart sells over a stop that filled while down** — C2 asks the venue by client id first; the plant
   `test_plant_c2_a_restart_asks_the_venue_and_a_stop_that_filled_while_down_closes_the_position` sends nothing.
3. **The harness bypass leaks into production** — `HARNESS_UNGATED` is pinned absent from `run_live_loop.py`,
   `run_live_bot.py`, `t2_live_run.py` and `loop_bars.py`.
4. **A stop rests through a LULD pause in equities and does not execute** — IBKR's written answer is owed before
   an equity switch goes on (four-step note §16, dated note); `config/live_stops.yaml` says so. **LIMIT.**
5. **The venue holding the stop trades against it** — not measurable from price data. **LIMIT, named at the ruling.**
6. **Two stops rest at once** (a lost answer, then a re-send) — the UNKNOWN state is resolved by client id under
   `submit_resolution.resolve` before any re-send; a duplicate would be a refused sell for funds at Kraken.

## Reconciliation

* **Code** (what runs): the planners existed, tested, uncalled; the cancel paths and the dead-man were B1.
* **Vault / ledger** (what was ruled): A3+A1, B2, C2, D every sender, E1, F1, G per class, H1, I2 equities and FX,
  I3 crypto, J not built (addendum 1911).
* **Research** (what is known): four-step note §2, §8, §13 (graded; no A-grade source on switch-off-at-deploy;
  Osler, Brunnermeier and Pedersen, Kraken and IBKR primary pages).
* **Where they disagree, and why.** D ("every live sender") against the code: no T2 or bar-loop strategy carries a
  stop rule, so under F1 their live entries are refused, and the stop they would rest after a fill is
  unreachable. Shipping that after-fill path now would be the dead code behind a flag the four-step note names as
  A3's break (i) (Knight Capital). **Reconciled:** T2 and the bar loop get the switch and the F1 gate now (every
  live entry refused until a strategy declares a stop and the switch is on); the IBKR `STP` order type ships in
  the adapter; the after-fill stop and exit sequence for those two senders is its own row (§3.2's "the signal
  strategies with no stop level stay their own row").

## Measured on this tree

* The corrected gate on the stores (live tree caches, read-only), 2026-12-23: `artifacts/mc_cl1085_crowd_levels_v2.json`
  **GREEN** in every class (I2 breach share: crypto 0.000, US equities 0.007, EU/Asia equities 0.008, FX 0.000; T1
  holds in every class). Plants: `--plant-equality` RED (crypto I2 0.486, the defect), `--plant-sweep` RED (T1 crypto),
  `--plant-no-gap-size` RED (US equities 0.085, EU/Asia 0.120). Outputs: `research/data/R-CL1085/gate_v2*.out.txt`.
  These equal section 16's post-hoc tolerance reading; no criterion moved.
* Plants on HEAD e909d204's code (only the new module overlaid): 21 RED, 23 pass
  (`research/data/R-CL1085/plants_on_head_e909d204.txt`). After the build: 44 passed.

## Simulation leg

`scripts/mc_cl1085_crowd_levels.py` (section 15's gate, its T3 breach test corrected with its owed plant at the
budget) and `scripts/mc_cl1085_wiring.py` (section 4's B and C arms, unchanged). Each was checked against the
scenarios the research covered (four-step note §3.3, §14.3).

**Agreement:** the three legs agree that a resting venue stop protects a dead bot and not a gap, and that sizing
is the only bot-free answer to a gap; they DISAGREE on D's reach (ruled every sender; the code has no stop rule
outside LiveBot), reconciled above as a gate now and an own row for the after-fill stop.

## Contract (drill step 11)

* **Goes quiet:** no LiveBot, T2 or bar-loop live entry without the sender's switch ON and a stop rule; no
  cancel-everything path pulls a protective stop; no dead-man armed over one.
* **Must not move:** every validate-only, shadow and paper path; the order-race, testing-engine and restart
  harnesses' verdicts (they pass `HARNESS_UNGATED` explicitly); the closure set's other tests.
* **By:** this build's commit.

## LIMITS

* Predation by the party HOLDING a resting stop is not measured (named to Hussain at the ruling).
* Equities and FX crowd-level reads are daily-grain (§12.2).
* IBKR's written answer on a simulated stop through a LULD pause is owed before an equity switch goes on.
* T2 and bar-loop after-fill stop and exit sequence: its own row (above).
