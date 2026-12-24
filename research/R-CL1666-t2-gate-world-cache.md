# R-CL1666 — the T2 unknown-order gate's worlds hold their own cache and account

Session A4, worktree wt-A4, F118-RELEASE-GATE-CLEARING / CL-1666, 2026-12-24. Built on
7e43aa170. Research, build and proof in one note.

## 1. Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, CL-1666:
*"`scripts/mc_cl536_t2_unknown_order.py` (F135 / CL-536's gate) reads RED at HEAD for its worlds,
not for T2: its sends go through the real `t2_live_run._live_order_held`, which since CL-1510
... reads a decision bar from the data cache and refuses fail-closed without one, and since
CL-479 sizes an IBKR opening auction from an OHLCV cache"*.

- Step 1, our own data: a run at 7e43aa17 (`research/cl1666/gate_head.txt`, 6.4 s) reads *"VERDICT
  RED (as built; U1 ok, U2 ok, U3 ok, U4 FAIL, U5 ok; 3 seeds)"*, with
  `first_send_refused_before_venue` 367.
- Step 2, the gate's own docstring already records the same failure once: *"every IBKR first
  send was refused before the venue and no IBKR world tested anything (found by reading 178
  'unresolvable' worlds, not by the verdict)"*.
- Step 4, the consumer: `_edge_refusal` is RULED fail-closed (R-CL1510-1). The guard is right,
  and the world is missing its inputs.
- **Step 5, beyond the row: a third later guard.** With the cache planted, a tally of every
  refusal inside the gate (section 8) found *"CL-1501: the kraken account could not be read, so
  no entry is sent unbounded: AttributeError: '_Adapter' object has no attribute
  'get_account_snapshot'"*: 812 refusals over 120 worlds. CL-1501's cash check sits BEFORE the
  CL-524/536 hold in `_live_order_held`, so every LATER send was refused there, and the hold
  that U1 tests was never reached. The row named two reads; the defect was three.

**Answered at step 5. Contradiction (a): the row's two-read scope and the measurement disagree,
and the build follows the measurement.**

## 2. Differential

- (a) **T2's order path is wrong.** Ruled out: every refusal is a ruled guard (CL-1510, CL-479,
  CL-1501) doing what it says on missing input.
- (b) **The gate's worlds lack the inputs later guards read.** Confirmed by plant P1: 367
  refused before the venue on HEAD, and 0 after.
- (c) **Stub the guards, as the unit fixture does.** Considered.
  `tests/test_cl536_t2_unknown_order.py` (A3, the same day) stubs `_decision_bar` with the
  venue's own quote. A gate that stubs a guard does not run it. Planting the guard's INPUTS runs
  the real `_decision_bar`, the real auction cap and the real cash check. Plant P4 shows the real
  CL-1510 band still refuses a world whose bar disagrees with its quote. Chosen: (b) by planting.

## 3. Gap (R3)

**Missing:** a world-local data cache (decision bar, OHLCV, GBP cross) and a world-local venue
account. Today the gate reads the tree's cache and an adapter with no account, so its sends are
refused before T2's unknown-order logic runs. Its verdict is then about the estate's cache, not
about CL-536.

**What the mechanism does that the check does not require:**
- Every guard that reads the cache through `t2.CACHE_DIR` or `market_data.CACHE` now reads the
  world's, including the next one added, never the live estate's.
- The cash check runs against a stated account.
- The guards are not stubbed: they run on planted inputs, so a world that is wrong (P4) is still
  refused.
- The gate's own plants are reached again: 4 of 6 fire on target.

## 4. Classification

Engineering. This is the gate's world, not the order path: `t2_live_run.py` is unchanged. No
money, venue order, universe or compliance.

New numbers, each in the gate's world, none in a decision path:
- `CACHE_DAYS` is DERIVED: `auction_capacity.ADV_WINDOW`, 252.
- `OHLCV_VOLUME` 50,000,000 is a priori: the order of a liquid US name's daily share volume.
- `WORLD_CASH` 10,000 is a priori: far above a GBP 25 pilot, so cash never binds.
- The GBPUSD cross is planted at parity, as the gate's own unit fixture plants it (CL-1118, A3:
  *"a world, not a criterion"*).

The gate's criteria (U1-U5, TARGET, `main`) are unchanged.

## 5. Pre-mortem: "it failed in a month — why?"

- **A fourth guard reads something the world lacks.** It refuses, and `first_send_refused_before_venue`
  rises above 0 again. P1 pins that at 0 on the fixed seeds, so the next such guard fails a test,
  not only the gate.
- **The world's prices drift from the adapter's.** Ruled out: the planted bar reads its price
  from `_Adapter` itself, the one source.
- **The plants stop isolating their mechanisms.** Already true for two of six, measured here and
  logged as **CL-1692**: `resend-unknown` is stopped first by CL-1187's one-pilot rule, and
  `undecidable-empty` is caught on U1/U2, never U5. Repairing a plant is a change to the check,
  so it is its own act.

## 6. Sources

| Grade | # | Source | Quote | Scope |
|---|---|---|---|---|
| B | 0 | Fowler, "Mocks Aren't Stubs", https://martinfowler.com/articles/mocksArentStubs.html (read in full, 2026-12-24; ThoughtWorks, which sells software consulting). Sections "Classical and Mockist Testing" and "Test Isolation" | "The classical TDD style is to use real objects if possible and a double if it's awkward to use the real thing." Also: "you also run the risk that expectations on mockist tests can be incorrect" ... "resulting in unit tests that run green but mask inherent errors." | For running the REAL guards on planted inputs (a fake world) rather than stubbing them: a stubbed guard can run green and hide the guard's own behaviour. P4 is that point measured. |
| record | 1 | `t2_live_run._edge_refusal` docstring (R-CL1510-1, addendum 1949) | "no decision price: the band cannot be checked and the decision is not on the record, so the send fails closed" | The guard is ruled. The world must supply its input. |
| record | 2 | `t2_live_run._live_order_held`, CL-1501 comment | "T-R9 on the BOOK, before anything is journalled or sent: the account's available cash ... an entry it cannot pay for, or an account that cannot be read, refused" | Why a world needs an account, and why its absence starves the later hold. |
| record, **argues the other way** | 3 | `tests/test_cl536_t2_unknown_order.py` world fixture (A3, CL-1510 dated note) | "This world had no decision bar; it is given one at the price the venue quotes ... A world, not a criterion" (by stubbing `_decision_bar`) | Stubbing is the lighter route. Not taken for the gate, because it skips the guard (section 2(c)). Its parity GBPUSD cross IS followed. |

Research on record, not repeated: `research/R-CL1149-noop-gate-homes-and-partial.md` and
`research/R-CL998-noop-gate-credential.md`, the same world re-pointing pattern in another gate.

## 7. Reconciliation

- **The code:** three ruled guards each read an input the world did not hold.
- **The record:** the gate's docstring already met this failure once, for IBKR listings, and
  fixed it in the world.
- **The unit fixture:** it met the same guard the same day and gave its world the input.

They agree that the world, not the guard, carries the fix. They disagree on stub against plant,
which section 2(c) decides.

## 8. Measured

Measured on this tree (wt-A4 at 7e43aa170):

| Run | first send refused before the venue | failing worlds | Verdict | Record |
|---|---|---|---|---|
| HEAD | 367 of 450 | U4 367 | RED | `research/cl1666/gate_head.txt` |
| cache planted, no account (an intermediate state, not shipped) | 97 (the auction cap needed 60 days, and 30 were planted) | U4 97, and 812 CL-1501 refusals on later sends | RED | this note, section 1 |
| the fix (cache with `CACHE_DAYS` derived, plus account), seeds 536 and 1666, n=60 | **0** | **none** | GREEN | tests |
| per plant, fixed seeds 135, 536, 1135 | — | per-lookup-count U2 2, no-book U3 142, unverified-deadline U2 4, ended-adopted U2 15 (on target); resend-unknown U3 132 U4 318 (U1 0), undecidable-empty U1 7 U2 6 (U5 0) | — | `research/cl1666/plant_target_probe.txt` |

The refusals that remain after the fix are the mechanisms under test (SUBMIT_UNKNOWN, the CL-524
hold) and CL-1187's one-pilot rule.

Plants on 7e43aa170 (`research/cl1666/plants_on_head.txt`): 4 failed (P1 no refusal, P2 the
world's own cache, P3 the plants on target, P4 the real guard on a wrong world) and 2 twins
passed. After the fix: `tests/test_cl1666_t2_gate_world_cache.py` and
`tests/test_cl536_t2_unknown_order.py`, 26 collected, 26 passed.

**Simulation leg (planted run):** tests/test_cl1666_t2_gate_world_cache.py

## 9. Break-test

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none
  apply. There is no trading figure, and the gate's seeds are its own fixed set plus a fresh one.
- A settled ruling it re-opens: none. R-CL1510-1 and CL-1501 run unchanged, on planted inputs.
- An existing module it duplicates: none. The gate's own `_Adapter` and `world_run` are extended.
  `tests/t2_screened_world.py` covers screening and spread roots, not this cache or this account.

**Agreement:** the code, the record and the measurement agree. Every refusal was a ruled guard
on a missing world input. With the inputs planted, the healthy gate is GREEN and the gate's
plants are reached again.

**Disagreement:**
- The row named two reads, and the measurement found a third (CL-1501).
- Two of the six plants are off target (CL-1692, logged and not built here).

## 10. Proof

The gate as shipped, run on the CLI after the fix (`research/cl1666/gate_fixed.txt`):

| Arm | Result |
|---|---|
| healthy, fixed seeds 135, 536, 1135 | **VERDICT GREEN**, U1-U5 ok, rc 0 (RED at HEAD) |
| healthy, + fresh seed 2022070419 | **VERDICT GREEN**, 4 seeds |
| `--arm before` (the code before CL-536's fix) | RED on U3 and U4 (the fault) |
| `--plant-per-lookup-count` / `no-book` / `unverified-deadline` / `ended-adopted` | RED on U2 / U3 / U2 / U2: each on its own target |
| `--plant-undecidable-empty` / `resend-unknown` | NOT FIRED on U5 / U1: CL-1692, logged, not built here |

- `scripts/fix_loop.py` refuses a row outside its live queue, as for CL-1093, CL-1148 and CL-1149.
  The plants and twins are the proof.
- Focused set: `research/cl1666/focused.txt`.
