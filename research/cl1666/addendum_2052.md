## Addendum 2052 — F118 / CL-1666 BUILT at 9f2755d2: the T2 unknown-order gate's worlds hold their own cache and venue account, so the gate reads GREEN and measures CL-536 again; two of its plants found off target and logged as CL-1692 (2026-12-24)

**Context.** Session A4, worktree wt-A4, F118-RELEASE-GATE-CLEARING, continuing after addendum 2050. R-CL1218-1..7
and R-CL1468-3 are still with Hussain.

**THE GAP (R3).** `scripts/mc_cl536_t2_unknown_order.py` drives the REAL `t2_live_run._live_order_held`, and the
guards added after the gate read inputs its worlds never held:
- CL-1510's decision bar, from the cache's daily file;
- CL-479's auction cap, from the cache's OHLCV (60 of 252 days);
- CL-1118's GBP cross;
- CL-1501's venue account.

CL-1501 reads the account BEFORE the CL-524/536 hold, so every LATER send was refused there and the hold that U1
tests was never reached. The row named two reads, and the measurement found the third (R4 clause (a): the build
follows the measurement). At 7e43aa17, 367 of 450 first sends were refused before the venue, and the gate read RED
on U4.

**BUILT (9f2755d2).**
- `plant_world_cache` plants each world's own daily bar at the venue's own quote (read from `_Adapter`, the one
  source), its OHLCV (`CACHE_DAYS` = `auction_capacity.ADV_WINDOW`, derived) and GBPUSD at parity (the unit
  fixture's precedent, CL-1118).
- `world_run` points `t2.CACHE_DIR` and `market_data.CACHE` at that cache and hands both back.
- `_Adapter` answers `get_account_snapshot` and `get_open_positions` with `WORLD_CASH` (a priori, far above a GBP 25
  pilot).
- `gate_report.NON_RECORD_SITES` declares the three temp-cache writes.

**What the mechanism does that the check does not require:**
- The guards run UNSTUBBED on planted inputs: a world whose bar disagrees with its quote is still refused by
  CL-1510 (plant P4). Fowler (B, ThoughtWorks): stubs can "run green but mask inherent errors".
- Any later guard reading either cache root reads the world's, never the live estate's.
- The gate's own plants are reached again.

**FOUND AND LOGGED, NOT BUILT: CL-1692** (door, vault ae9b2b67, door lines f1192fc9). Two of the six plants no
longer fire on their target clause:
- `--plant-resend-unknown` (U1) is stopped first by CL-1187's one-pilot rule (730+ refusals);
- `--plant-undecidable-empty` (U5) is caught on U1/U2, never on U5.

Repairing a plant or its TARGET is a change to the gate's check, so it is its own act (R3). It is F118's.

**PROOF.**
- `tests/test_cl1666_t2_gate_world_cache.py`, 6 collected. On 7e43aa17, 4 plants FAILED and 2 twins passed
  (`research/cl1666/plants_on_head.txt`). After: 26 collected and 26 passed with
  `tests/test_cl536_t2_unknown_order.py`. Focused: 26 collected, 26 passed.
- The gate as shipped, on the CLI (`research/cl1666/gate_fixed.txt`):
  - healthy: **VERDICT GREEN** on the fixed seeds (RED at HEAD), and GREEN with fresh seed 2022070419;
  - `--arm before`: RED on U3 and U4;
  - per-lookup-count, no-book, unverified-deadline and ended-adopted: RED on target;
  - the other two: NOT FIRED, which is CL-1692.
- `tests/test_artifact_records.py`: one run read 1 failure while fix_blast ran git work beside it. It passed alone,
  and the file read 23 of 23 on two re-runs. Recorded, not explained further.
- fix_blast of 9f2755d2: owed after the running blast of 1a093b1c ends (one at a time). Its result follows as a
  dated line.
- Note: `research/R-CL1666-t2-gate-world-cache.md`.

**Classification.** Engineering. The gate's world, not the order path: `t2_live_run.py` is unchanged, and so are
U1-U5, TARGET and `main`. Three new numbers, none in a decision path:
- `CACHE_DAYS` is derived;
- `OHLCV_VOLUME` and `WORLD_CASH` are a priori, each with its basis on the constant.

**LIMITS.**
- The world's GBP cross is parity, so pilot quantities are not realistic. The gate scores existence and holds,
  not sizes.
- CL-1692 is open in this cluster.

RULINGS: none yet. None raised by this build. R-CL1218-1..7 and R-CL1468-3 are pending with Hussain, as sent.

FILES. `scripts/mc_cl536_t2_unknown_order.py`; `adaptive_apex/governance/gate_report.py`;
`tests/test_cl1666_t2_gate_world_cache.py`; `research/R-CL1666-t2-gate-world-cache.md`; `research/cl1666/`;
`adaptive_apex/health/benchmark.py` and `tools/fold_clusters.py` (CL-1692's door lines, f1192fc9);
`MILESTONE_LEDGER.md` (this addendum).
