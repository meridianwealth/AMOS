# R-CL721 — the point-in-time replay and the holdout reservation, wired RECORD-ONLY (F01)

Session A2, worktree wt-A2, 2026-11-16. CL-721 was logged on Hussain's word,
quoted: *"walk forward and point in time were created to get used not sit
there and do nothing while we use a more mediocre version of backtest"*
(vault 46cfca9a, repo c974d720).

Rulings (all Hussain's):
- CL-721 "a" (ledger 98402954): record beside every judgement first, then
  decide once the owed simulations show it should.
- R-L02-1 (1f14895b): the replay runs inside the creation judge, in the same
  act as its holdout read, recording only. The reservation is written at a
  cell's first visit, recording only.
- R-L02-2 (2e7ed7a7): a replay of the window a strategy was selected on never
  counts as forward evidence for sizing.
- R-L02-3 is CL-722, not this row.

The design is A7's: `research/R-L02-replay-walkforward-wiring.md` (41607f84).
This note records the build and what it changed in that design.

## Route (R4)

**The claim, with its file and quote.**
`adaptive_apex/research/pit_replay.py` says of itself: *"Nothing hands the
paper engine a historical series over a reserved window"*. And
`holdout.reserve_dated` *"has no loop caller"* (A7's §2.3, measured).

Step 5 (the store) answered:
- `holdout_reservations.jsonl` held 12 rows, all written by the fit-arms
  gates;
- no `pit_replays.jsonl` existed.

The walk-forward half of the row is answered too: its fold signs have been
recorded on every judged row since 2026-10-08 (A7's §2.1, addendum 620). It
needs no wiring, only the re-open reading that its own ruling names.

## Gap (R3)

**Missing:** a call, inside the judgement, from the creation judge to the
paper engine over the holdout it just read, and a reservation written before
that read.

**What happens today in its absence:**
- every judged row carries only the judge's same-bar, half-cost backtest;
- the live engine's figure for the same window exists only in a one-off
  measurement script.

## Differential, and one correction to the design

- **(a) Wire as designed:** `step_paper` on the judge's candidate.
- **(b) Wire the JUDGED object.** Since F12 (CL-51 / CL-326, addendum 814) the
  loop judges the STATION (`JUDGED_OBJECT = "station"`), the average of the
  grid's positions, and the forward stage trades it on `step_paper_averaged`.
  Under (a) the replay would score a different object from the one the judge
  passed, and from the one T1 would trade.

(b) is built. A7's design text (*"by the shipped `step_paper`"*) carries an
assumption that predates the judged-object ruling, the stale-document cause.

How it is done:
- `replay_window` chooses `step_paper_averaged` for station params;
- the judge passes `sb.station.record()`;
- `replay_judged` derives the traded params with the intake's own
  `averaged_position.derived_params`, so scope and convention version
  included.

## Classification

Record-only, as ruled. No verdict reads the block, and a test pins that the
name is used only on the row. No figure or threshold is set. No external send.
The new store `data/trials/pit_replays.jsonl` is already classed
E-EVIDENCE-LEDGER by `live_stores.classify`.

## Pre-mortem

1. **The judge slows.** About 0.4 s a cell (A7's measurement), which R-L02-1
   accepted. The pool's first-look map is folded INCREMENTALLY
   (`FirstLookIndex`: only appended bytes are read), because the pool is
   147 MB and 221,683 rows (measured 2026-11-16). Re-reading it per cell would
   cost seconds.
2. **The replay ledger grows by a row per judged cell, and its one-look check
   re-reads it.** `ReplayLedgerIndex` folds it incrementally, and
   `record_replay(known=...)` uses it.
3. **A failure in the replay takes the judge down.** `replay_judged` never
   raises. A refusal or a failure is the block's `state`, with its reason.
4. **A reader takes the replay figure as sizing evidence.** Every block
   carries `forward_evidence: False` and R-L02-2's words.
5. **The reservation store floods.** It is written once per (instrument,
   interval), only when none exists, so at most about 1,100 rows.
6. **The counterfactual harness now replays too.** Its paths are redirected
   to scratch by `redirect_loop_paths`, and its write fence covers the temp
   folder the engine stores use. Measured in the focused run.

## Measured on this tree

The wired `replay_judged` was run on the live cache, read-only, with scratch
ledgers, for three of A7's reference cells (point candidates):

| Cell | Wired | A7's reference (`scripts/measure_pit_replay.py`) |
|---|---|---|
| PSO.US stretch_reversion | 0.420 | 0.42 |
| CHFSGD.FOREX stretch_reversion | 0.102 | 0.102 |
| MCK.US stoch_rsi | 1.362 | 1.362 |

All three read UNRESERVED, as A7 predicted: no reservation predates their
families' first looks.

## Research

A7's graded table (`research/R-L02-replay-walkforward-wiring.md` §4) carries
it; it is not re-graded here. That includes Dwork et al. 2015 on one look
being free when no decision sits between two reads, which is the basis of
R-L02-1's "no extra look".

## Simulation

None for the record-only wiring: a shadow that gates nothing cannot move a
pass rate (A7 §7).

What CL-721 still owes, by its ruling "a", is the simulation that would let a
replay DECIDE: a replay gate at creation (A7 §5.3, "a pass also needs the
paper-engine holdout Sharpe to clear the judge's bar"), pre-registered as E.
The third window (A7's F) is NOT proposed (R-L02-2: a §51 amendment, with its
own simulation, raised only if wanted). The forward judge's expectation is
CL-722's, already ruled.

## Break test

- **Reused holdout:** none. The replay reads exactly the window the judge just
  read, in the same act (R-L02-1, Dwork 2015).
- **Hindsight labels:** the replay's regime count refuses non-FILTERED labels
  (`replay_window`).
- **Small N per cell:** recorded, not decided.
- **Uncounted trials:** one look per window, enforced, with a relook counted.
- **Cost differences:** the engine charges the full side cost on each order
  (T-R1). The judge charges half the round trip per flip. The difference is
  what the replay is there to show.
- **A settled ruling it re-opens:** none. Addendum 643 (a passed cell is
  never re-judged) is untouched: the replay runs only inside a judgement.
- **An existing module it duplicates:** none. It uses `pit_replay`,
  `holdout.reserve_dated`, `averaged_position.derived_params` and
  `jsonl_rows.lines`.

## The owed simulation, run (CL-721 "a": decide only once a simulation shows it should)

The gate is `scripts/mc_cl721_replay_gate.py`, pre-registered and committed
before its counted run (b5fd4a1d), with R24, G1-G4 and the plant.

**Trials, all counted here.**
- Smoke 1 (24 worlds, seed 1) found the first truth classes, sign-based,
  nearly empty: the engine moves the LEVEL of these families' edges, not
  their sign.
- The pre-registration was then amended, before any counted run, and its
  docstring says so: the classes became above and below B, the oracle path
  went to 30,000 bars, and phi 0.1 was added. B, 0.80 and one half did not
  move.
- Smoke 2 (28 worlds, seed 1) was for timing only.
- Then the counted run: 240 worlds each on seeds 7211 and 7212, and fresh
  seed 20261116.

| | 7211 | 7212 | fresh 20261116 |
|---|---|---|---|
| G1: BELOW-bar judge passes the gate refuses (needs >= 0.5) | 0.500 (se 0.069, n 52) | **0.462** (se 0.062, n 65) | 0.528 (se 0.083, n 36) |
| G2: ABOVE-bar judge passes the gate keeps (needs >= 0.80) | 0.857 (se 0.032) | 0.807 (se 0.042) | 0.868 (se 0.031) |
| G3: null pass rate, judge then gate | 0.229 then 0.200 | 0.286 then 0.257 | 0.086 then 0.086 |
| plant (the replay reads the backtest's figure) | RED | RED | RED |

**G1 sits exactly at its bar and fails it on one seed, so G4 fails.** The
pre-registered standard is not met.

Where the gate does work is on the case it was built for. On REVERT phi 0.1,
the backtest convention most overstates the edge (oracle 0.13-0.29 against
the judge's 0.5), and the gate refuses 20-29 of 33-34 judge passes on every
seed. It costs 13-19% of the genuinely above-bar passes (G2).

**A limit that bites:** the oracle is ONE long path per process, and its
value moves by seed (TREND mu 0.0008 reads 0.37, -0.12 and 0.63). So the
above/below class of a whole process can flip between seeds, which blurs G1.

**Reading.** The simulation does not show the gate SHOULD decide to the
pre-registered standard. By CL-721's ruling the replay therefore stays
record-only. A7's own route (§5.3) remains the honest next evidence: the gate
earns its way in shadow once enough creation passes carry the `paper_replay`
block on REAL series. That record now accrues on every judgement.

**Agreement:** the code (an engine and a reservation built and unused), the
vault (CL-721 and R-L02-1/2 ruled) and the research (A7's) agree on
record-first. They disagreed on WHICH object to replay. The code's F12 ruling
settles it: the station, built.
