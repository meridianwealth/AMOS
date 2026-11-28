# R-CL894: the loop no-op gate reached the vendor and the live cache through the data layer

*Session A3, worktree wt-A3, F239-LOOP-NOOP-GATE-LEAK, row CL-894, 2026-11-20. Eng, no ruling. Base a319bb65.*

## Route

The claim (CL-894, vault `05-build/open-items.md`): `scripts/mc_loop_stage_noop.py` reads RED on I5 on a tree
identical to HEAD, "the caller is NOT identified". File and quote, from the gate's own output:
`I5 HERMETIC: [one] before wrote outside its world (refused): c:/dev/adaptiveapex/wt-a3/data/cache/ada-usd_cc_daily.csv.rwlock`.

R4 step 5 answered (the store that records what happened: the write fence's own refusal list). The stack was taken
at the moment of each refusal, by wrapping the fence's `refused` list for one drive (the row's audit-hook trace had
watched opens only, and the first refusal is an `os.mkdir`). Every one of the eleven refusals has one caller:

    scripts/loop_background.py  main
      _rpx.sweep_once(REPO / _rpx.RECORD_REL, run_on=run_on, instruments=sorted(set(_RL_PAIRS.values())))
    adaptive_apex/research/regime_proposals.py  sweep_once -> load_series
      raw = get_bars({"symbol": sym, "source": "eodhd"}, interval=SERIES_INTERVAL, fetched_on=fetched_on, ...)
    adaptive_apex/data_vendors/market_data.py  get_bars -> get_daily
      _publish(path, "date,value\n" + ..., sidecar)      (line 1025, AFTER adapter.fetch_ohlcv returned)
        CACHE.mkdir(parents=True, exist_ok=True)         (refusal 1)
        with pair_lock(path):                            (refusals 2 to 11, one a series)

The row's suspect (`_forward_regime` at `scripts/loop_background.py:336`) is not on any stack.

**What the row did not know.** The refused write sits after `adapter.fetch_ohlcv`. In a tree whose `data/cache`
lacks the ten crypto daily files (every session worktree: wt-A3 holds one file there), each drive FETCHED ten
series from the vendor with the estate's key, and only the publish that followed was refused. A gate run is four
drives, and every plant run four more. In the live tree the files exist (354 `*_CC_daily.csv` there), so the read
path took the pair lock instead, was refused, and the stage recorded READ_FAILED: no fetch, the same RED.

Step 6 (the ledger): the stage reached the data layer at 36fc351c (F32 / CL-733, 2026-11-16), the day CL-551's fix
(cc1d7a1f) landed. CL-551's own note, pre-mortem 1, named "a future leak of a kind none of these rules covers".

## Differential

(a) **One more caller unpinned.** The harness pins `mod.get_bars`, `aux_feeds.refresh_due` and
`kraken_reference.refresh_due` by hand; the regime sweep is a fourth caller nobody added. Evidence for: pinning
`sweep_once` would turn this RED green. Evidence against it being the whole gap: this is the third time in five
weeks a new caller re-opened the gate (CL-215, CL-551, CL-894), each found only after the gate had read RED for
days, and a pin removes the stage's real code from the no-op proof.

(b) **The world does not hold the data layer.** `market_data.CACHE` is one module constant that every reader
resolves at call time, and the harness never re-pointed it; nothing in I5 sees a socket. Evidence for: the loop's
own `_md.CACHE / f"{safe}_ohlcv.csv"` exists-checks (three sites) also read the live folder, by `exists()`, which
no open-hook records; and the fetches above left no trace in any I5 leg. Separating evidence: a stand-in loop that
calls `market_data.get_daily` directly for a symbol nobody pinned reaches the vendor under (a)'s repair and is
refused under (b)'s. That is test `test_plant_a_series_the_world_lacks_is_a_named_network_leak`.

(c) **The loop is wrong to call the stage without a loader seam.** Refuted as the gap: production wants the
ruled data layer there (CL-733's point), and `sweep_once` already takes `loader=` for its own tests.

(b) is the gap. (a) is its newest instance.

## Gap

Missing: the gate's world has no market-data layer of its own and no view of the network. In its absence, any
loop stage that reads `market_data` under its own import reads the live cache folder, and on a miss fetches from
the vendor and tries to publish into the live cache. The write fence catches only the last step, names no caller,
and the gate that proves a loop refactor changed nothing reads RED on no change, so F19 has no proof behind it.

What the build does that the check does not require: the check is green once ten lock opens stop. The build also
(i) refuses and names any reach for the network, which no existing leg saw; (ii) keeps the regime stage's real
code inside the proof, on planted series, with its record among the compared ledgers; (iii) covers every future
reader of the layer and the loop's own `exists()` checks, with no list to maintain.

## Classification

Eng, no ruling. Harness only: `scripts/mc_loop_stage_noop.py` and a new test file. No money, venue order,
universe, compliance, amendment, append-only rewrite or external send; no new number in a decision path. No
invariant, plant or threshold of the gate is changed; I5 gains a leg and can only read RED more often.

## Pre-mortem

Assume this failed in a month. Why?

1. A stage reads a series the world does not plant. Then it is a cache miss, the tripwire refuses the fetch, and
   I5 reads RED naming the host. That is a RED on no change again, but one that names its cause on the first run.
   The planted set is read from the loop's own source of the regime universe, so that list growing is covered.
2. The loop reaches the vendor through native code or a child process. PEP 578 hooks do not see those (source 1).
   The write fence already counts children as `unmediated`; native sockets stay a stated limit.
3. A stage derives its own cache path without `market_data.CACHE`. The write fence and the estate trace still
   name it, as they named this one.
4. The planted pair's shape drifts from what `_publish` writes (a new sidecar field the trusted-prefix rule needs).
   Then the stage records a degraded read identically in both arms and the proof silently covers less.
   `test_plant_the_regime_stage_stays_inside_the_world` asserts `missing == []` and a campaign row, so that reads RED.
5. The audit hook stays armed and breaks another harness in the same process. It is armed by state and disarmed in
   the drive's `finally`; `test_the_tripwire_is_disarmed_outside_a_drive` pins it.

## Graded sources

Read 2026-11-20 by a research leg through a page extractor; quotes are as the extractor returned them and were
not checked against raw page bytes.

| Grade | Source | Finding, quoted | Bearing |
|---|---|---|---|
| A | PEP 578 (normative), peps.python.org/pep-0578; `sys.addaudithook` and the audit events table, docs.python.org | "This is not sandboxing, as this proposal does not attempt to prevent malicious behavior"; "Hooks cannot be removed or replaced."; `socket.connect`, `socket.getaddrinfo` and `socket.sendto` are listed events | The tripwire is a tripwire, armed by state because it cannot be removed; native sockets and children are outside it |
| A | READ SECOND-HAND: Luo, Hariri, Eloussi & Marinov (FSE 2014), figures as carried in Gruber et al. (2021), Table IX; the paper itself could not be opened | Network 10 and IO 4 of the non-order-dependent root causes, against Async Wait 74 | Network is a real but minor class of test non-determinism; not leaned on |
| A | THE OTHER WAY: Spadini, Aniche, Bruntink & Bacchelli (EMSE 2019), s. 4.3 and 5.4 (Java, four systems; mocks, not fakes) | "the usage of mocks in test increases the coupling between the test and the production code."; "around 50% of changes in mock objects are actually due to implementation changes in production classes." | Against repair (a): each pinned caller is a mock that must follow the loop; three have already been missed |
| B | Fowler (sells Thoughtworks consulting and books), "Eradicating Non-Determinism in Tests", Remote Services | "it's vital to ensure determinism, so it's time to reach for a Test Double"; "How can we be sure that the double behaves in the same way that remote system does?" | For keeping the vendor out; his caveat is pre-mortem 4 |
| B | Winters (sells the O'Reilly book; one firm's practice), Manshreck & Wright, *Software Engineering at Google*, ch. 11 and 13 | "small tests aren't allowed to access the network or disk."; "If using a real implementation is not feasible within a test, the best option is often to use a fake in its place."; "Stubbing leaks implementation details of your code into your test." | Shapes the choice: real stage code over a fake store, before a stub of the caller |

No source opened compares a stub of the caller with a fake of the data store in those terms; the nearest is the
last row's ordering. Decided on the PEP and on Spadini; the two B sources shaped it.

## Reconciliation

Code: the stage runs through the data layer and the harness isolates one caller at a time. Vault: CL-894 names a
lock leak and an unknown caller; CL-551's cell says the world was re-isolated. Research: keep the network out, and
prefer a fake of the dependency to a stub of its caller. They disagree in two places. The register is stale on the
size (a lock leak; the measurement is a vendor fetch) because the fence sees only writes. And CL-551's "EVERY
module-level path the loop derived" was true of the loop module and unbuilt one layer down.

## Measured

Measured on this tree (wt-A3 at a319bb65, 2026-11-20), store: the write fence's refusal record for one drive of
the unmodified gate. 11 refusals, one `os.mkdir` of `data/cache` and ten `*_cc_daily.csv.rwlock` opens, all from
`_publish` at `market_data.py:1025`, reached only after `fetch_ohlcv` returned. Derived from data: ten vendor
fetches a drive in a worktree, four drives a gate run. In the live tree, 354 `*_CC_daily.csv` exist, so the read
path is taken there. The plant `test_plant_the_regime_stage_stays_inside_the_world` failed on a319bb65 with those
eleven paths before any gate edit.

## Break-test before adopting

- Reused holdout, hindsight labels, small N a cell, uncounted trials: none apply; no statistic is estimated.
- Cost differences: none; the planted series carry no cost.
- A settled ruling it re-opens: none. CL-204 (a run never rewrites the committed artifact) and CL-233 (the strict
  fence stays the gate's default) are untouched. The gate's four plants and five invariants are unchanged.
- An existing module it duplicates: `governance/suite_net_guard.py` refuses the network for the release suite. It
  arms once a process and cannot be disarmed, which would deny the network to whatever runs after a drive in the
  same process (`mc_f06_trial_slots`, `mc_f09_loop_record`, a test session). The gate's tripwire has that module's
  shape and is armed by state. Not reused, and said so at the site.
- What breaks: planting through `market_data._publish` would have appended a vintage row stamped with the wall
  clock, a planted input differing between two worlds. Fixed by writing the pair directly in the published shape.

## Simulation

No figure, threshold or policy moves, so no new Monte Carlo is owed. The gate is itself the estate's simulation
of this path and its run is the proof; see the dated result below.

**Agreement:** the fence's record, the stack traces and the research agree that the RED was the harness, and that
the repair belongs at the layer. They DISAGREE with the register on what leaked: the row says a lock was opened,
the measurement says series were fetched from the vendor, and no leg of I5 could have said so.

## R-CL894-1, self-resolved, PROVISIONAL (addendum 718's route; Hussain confirms or overrules through amos-assistant)

**What moved.** The gate's WORLD gains inputs: `build_world` plants ten daily cache pairs (the regime universe,
read from `scripts.regime_loop.PAIRS`, each series from the gate's own `series_for`) under `<world>/data/cache`,
and `drive` re-points `market_data.CACHE` there for the length of the drive. The regime-proposal stage therefore
runs inside the world on planted series, and the counts of recorded calls and compared ledgers change; the new
figures are in the dated result below.

**What did not.** I1 to I4, the four plants, the seed handling, every threshold, `_normalise` (the gate's one
tolerance), the universe `build_world` writes, `series_for`, and the strict write fence. I5 gains a leg and loses
none.

**The reading.** Harness isolation of the kind CL-551 made (it pinned two producers and re-pointed every module
path, eng, no ruling), on an MC harness under `scripts/`, not a scenario of vault `02-scenarios/`, so ARCH-06
46.3 does not govern it. Chosen a priori on that precedent; not ruled.

**The break-test: no earlier GREEN covered a defined regime input.** Two cases, both measured on this tree,
2026-11-20.
- A tree WITHOUT the cache files (a session worktree): the stage fetched from the vendor mid-gate. The stack in
  "Route" shows the refused write at `market_data.py:1025`, after `fetch_ohlcv` returned. The input was that
  day's vendor answer.
- A tree WITH the files (the live tree): `research/measure_cl894_old_gate_regime_input.py` reproduces the old
  drive's shape on temporary folders (cache outside the fenced world, file present). The stage's own loader
  returns `missing: ["BTC-USD"]`, state `READ_FAILED`, "PermissionError: write fence (CL-85): open outside the
  allowed roots refused: ...btc-usd_cc_daily.csv.rwlock". The input was nothing.
The 252 calls and 40 ledgers the row quotes were therefore compared over a stage that had either live data or
none. The planted world is the first defined one.

**The rejected alternative.** Pin `regime_proposals.sweep_once` as a recorded call, as CL-551 pinned the two
producers. It adds no input and turns this RED green. Rejected: it removes the stage's real code from the no-op
proof, and it is a fourth hand-kept pin where three were already missed (Differential (a); Spadini et al. 2019).

**What overturns it.** A ruling that a gate's world is part of the check, so that a planted input is a change to
the check under R3. Then the plant and the re-point come out by dated edit, `sweep_once` is pinned instead, and
the network leg of I5 stays (it adds no input).

## Dated result, 2026-11-20 (the gate's own runs on the built code, wt-A3, base a319bb65)

Measured on this tree, records kept under `artifacts/mc_cl894/`.

- Fixed seed 20261007, `--twice --all-plants`: **GREEN, a no-op on 228 recorded calls and 62 ledgers; 6 of 6
  plants RAN and were caught.** I5 HOLDS (no write outside the world, no unmediated child, no untracked estate
  read, no reach for the network). B3: digest 4d94d64774419476 both runs, STABLE. Paths reached: 9 of 19.
  Record: `noop_gate_seed20261007_twice_all_plants.json`.
- Fresh seed 131936 (the run's UTC start, HHMMSS), baseline: **GREEN, 226 calls and 58 ledgers**, I5 HOLDS,
  8 of 19 paths. Record: `noop_gate_fresh_seed131936.json`.
- The regime stage ran in every drive: its log line reads "series missing []" and "considered: 1".
- The ledger count, 40 in the row and 62 here, is accounted for exactly: ten planted `.provenance.json` and one
  `data/health/lineage.jsonl` (the trusted-prefix reads of the ten series), in each of two modes, 22 in all.
- The call count, 252 in the row (HEAD 52cb439c, 2026-11-19) and 228 here, is NOT attributed. The stage logs one
  line whether it reads or fails, and in this worktree the re-point cannot change the loop's `exists()` checks
  (no world symbol has a file in either folder), so by reading the code the fall is from commits between the two
  heads; that is an inference, not a measurement, because re-running the old gate here would fetch from the vendor.
- Two plants, `live-write` and `live-read`, now list an I3 difference first (`data/health/lineage.jsonl`: 10 lines
  before, 0 after) and their I5 lines after it. The planted arm ends before the sweep-end stage, so the stage's
  lineage rows are absent there. Both are still caught on I5 by name, as before.
- Tests: `tests/test_cl894_noop_gate_data_layer.py`, 8 collected, 8 passed; the plant
  `test_plant_the_regime_stage_stays_inside_the_world` failed on a319bb65 before the edit. Focused set
  (test-select-4, direct): 44 collected, 44 passed.

The research's scenarios, checked against the build: network refused inside the harness (covered, the new I5
leg); a fake of the store rather than a stub of the caller (covered, the planted cache); the double drifting from
the real store (Fowler's caveat; covered only by the test's `missing == []` assertion, stated in pre-mortem 4);
native code and children outside the hook (PEP 578; NOT covered, a stated limit).
