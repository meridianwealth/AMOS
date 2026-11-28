# R-CL231 — the eight forward strategies with no creation-time R-CL-16 limit (2026-10-14)

**Question (fault CL-231, raised by addendum 678 and never seen by the
sitting):** for the 8 forward strategies with no R-CL-16 limit recorded at
creation, may a limit replayed now on their creation data stand in for the
missing record, or must they be re-spawned under the current writer
(R-CL-20)?

**Ruled 2026-10-14: re-spawn; no replayed limit.** Hussain, verbatim: *"yes
recreate"*. Record: the dated note under ledger addendum 665.

## 1. The eight, read 2026-10-14

| Strategy | Instrument | Verified (registry) | T2 state | Fills |
|---|---|---|---|---|
| S-BG-0238 | AMD.US | 2026-08-30 | HOLDING_AT_T1 | 2 |
| S-BG-0239 | (registry) | 2026-08-30 era | HOLDING_AT_T1 | 1 |
| BH-ISUS-001 | ISUS (hand-built buy-and-hold, no pass row) | — | HOLDING_AT_T1 | 1 |
| S-BG-7669 | CHFSGD.FOREX | 2026-09-11 | HOLDING_AT_T1 | 1 |
| S-BG-7685 | (registry) | 2026-09 | HOLDING_AT_T1 | 2 |
| S-BG-7900 | (registry) | 2026-09 | HOLDING_AT_T1, series REFUSED | 2 |
| S-BG-7903 | (registry) | 2026-09 | HOLDING_AT_T1, series REFUSED | 2 |
| S-BG-8878 | ABBN.SW | 2026-09 | REFUSED, cost schedule absent | — |

Sources: `data/tester/registry.jsonl`, `data/tester/t2_status.json` (as_of
2026-10-14). They are 8 of the 15 forward strategies. Every one is far below
the 30-informative floor.

## 2. What each route does (addendum 678's simulation, `scripts/mc_cl199_forward_stopout.py`)

* **Today (no record → the refusal route):** about 0.034 of bleeding dead edges
  caught.
* **A recorded frozen limit (FROZEN_LOSS):** 0.398 caught, 0.034-0.044 of
  real legs falsely retired.
* **A replayed limit:** its fidelity to the creation-time limit cannot be
  checked. The series (seam repair, split handling, refetch), the regime
  labeller (F60, `LABELLER_VERSION`) and the creation judge's units (CL-202)
  have all moved since creation. Addendum 678 dropped a reconstruction for
  this reason: *"no record pins the candidate, labels and series as they
  stood"*. Its catch and false-retirement rates are unknown in either
  direction.
* **Re-spawn (R-CL-20: "a retired strategy returns only as a NEW spawn
  citing the old row"):** the current writer records the limit at creation.
  It costs about 5-6 weeks of forward history and 1-2 trades per strategy.

## 3. The ruling, as presented

1. No replayed limit is ever read as a creation record.
2. Each of the eight is re-spawned through the current creation judge as a
   NEW spawn citing the old row (R-CL-20), and its limit is recorded then.
3. The old one keeps running on the refusal route until its re-spawn is
   judged, then stops either way. The new spawn carries on or does not pass.
4. A re-spawn that cannot be judged (missing data or cost) leaves the old one
   on the refusal route, and the reason is recorded.
5. The seven with a recorded limit, `STOPOUT_BASIS = "frozen"` and the 5%
   size bar are unchanged.

## 4. Known gap

BH-ISUS-001 is a hand-built buy-and-hold benchmark with no pass row, and the
creation loop cannot re-spawn it. It stays on the refusal route until a
creation record is written for it by hand.

## 5. Not decided here

The rulings sitting cannot see a second raise in one RULINGS line
(`adaptive_apex/alerts/rulings.py` `_sentences` / `ruling_sentence`). That is
CL-231's engineering half.
