# Ratchet over the seventeen-component design — result (2026-10-02)

Supersedes the "closes CL-nn" claims in
`health_checker_missing_checks_research_2026-10-02.md`. That file's literature
section stands; its design section does not.

## Method

Three legs plus my own verification.
1. RECORD: every component reconciled against `amos_health_checker_v10.yaml`,
   the health code and `MILESTONE_LEDGER.md`.
2. REVERSE: every "closes CL-nn" claim attacked — by reading the code, by
   running the real functions read-only, and for the record-based checks by a
   prototype run over the real stores (snapshot 2026-10-02 12:01 UTC).
3. INDEPENDENT: a reviewer on a different model, given the design only.
4. MINE: 15 load-bearing literature quotes checked against saved source text
   (15 found); both overhead probes re-run; the Windows `os.replace` behaviour
   measured; each reviewer's most consequential repo claims re-read or re-run.
   Marked [V] below where I verified it myself.

## Result on the claims

63 (check, fault) pairs were tested.

| Check | Pairs | Holds as designed | Already measured by hand | Only with a named addition | Fails / not catchable / claim wrong |
|---|---|---|---|---|---|
| B1 reach recorder | 5 | 3 | 0 | 2 | 0 |
| B2 read/write recorder | 3 | 0 | 0 | 2 | 1 |
| B3 design map + edges | 9 | 0 | 0 | 6 | 3 |
| B4 invariant miner | 8 | 3 | 0 | 3 | 2 |
| B5 two-owner agreement | 5 | 1 | 0 | 2 | 2 |
| B6 record contract | 5 | 0 | 0 | 4 | 1 |
| B7 planted truth | 17 | 0 | 7 | 3 | 7 |
| B8 influence test | 4 | 1 | 0 | 2 | 1 |
| B9 live-path simulator | 7 | 0 | 2 | 2 | 3 |
| **Total** | **63** | **8** | **9** | **26** | **20** |

All three B1 catches, and both conditional ones, are obtainable by STATIC
analysis; none needs the runtime recorder.

## Why claims failed

- The fault is not where the check looks. A constant that is a callee default
  (`w_form: str = "flat"`, `research/spawn.py:121`) is not a literal at a call
  site and is persisted nowhere. A file nobody opens (the aux series) emits no
  open event. A station that is reached and applies nothing
  (`rec["applied"] = False`, `research/creation_feedback.py:231`) reads WIRED.
- The harness does not drive the faulty code. `scripts/plant_strategies.py:56-58`:
  "The pilot, the screen and the toll gate before the judge are not exercised —
  this validates the JUDGE." Screen, window sizing, toll gate, data gate and
  spawn are inline in `main()`.
- Clean synthetic series cannot carry input faults (splice seams, unchanged
  closes, open candles).
- A pass-rate rule is blind where it matters: the full-strength leak moved the
  pass rate 10/18 to 10/18 (addendum 459); `drawdown_envelope` reads PASSED or
  CANNOT_EVALUATE and never FAILED (0 of 348 on plants; 0 of 5,155 live [V]).
- A binary influence test returns "influential" for a record that is nearly
  empty: removing the stamp priors moves 1,292 of 6,380 queue positions.
- The live-path harness drives `LiveBot`; the T2 order path
  (`scripts/t2_live_run.py:92-104` [V]) calls `adapter.submit_order` directly.

## Measured false-alarm cost (record replay)

- Invariant miner, blind over seven stores: 110 flags, 79 legitimately constant
  (72%). Generic "two fields always equal": 37 of 38 false. Ranked by a severity
  fixed before the run, CL-02, CL-03 and CL-55 came 1, 2, 3.
- "Value equals its own threshold": 1 flag, the right one, no declaration.
- Automatic two-owner pass (same-named field, discovered key): 3 disagreements,
  all CL-30, zero false alarms. 18 of 28 store pairs have no join key.
- Static reach: 394 distinct functions in the three loop closures cannot be
  entered even by name — the floor of a day-one "never seen" list; 64 modules
  are test-only, of which 2 map to a spec station.

## Design sentences contradicted by the record [V: quotes read in the ledger]

- "IDENTITY (tolerance zero)" — addendum 451: "comparing at zero tolerance raises 19.6 false alarms a world".
- "a declared maximum age" — addendum 423: "NO THRESHOLD IS INVENTED, BECAUSE NONE IS NEEDED"; staleness is counted in missing bars.
- "mapped explicitly to a code object" — addendum 465: "Route (2) is NOT taken. H35a stays unamended."
- "one permanently planted positive whose RED must appear every night" — H9 "no fixed golden set"; RED files at once and floors the checker's word.
- "Headline is the minimum across sections" — H44 "NO overall number".
- All seven "numbers needing a ruling" already have a convention on record except the dominant-share threshold.
- Verb for the seventeen: none is a clean BUILD; fourteen are WIRE or EXTEND of v10-ruled, already-coded items.
- Process: H36's proposed-component test and H68's five checks were run for none of them; parts are v11-class and queue behind `discipline_v10`.

## What survives

Small, verified, cheap:
1. Three-state door tally plus two rules: "value equals its own threshold" and "never FAILED over n". (CL-02, CL-03.)
2. Verdict replay: apply the door's rule to its persisted (value, threshold) and compare with the persisted state. (Found a new fault; CL-36's family.)
3. Blank-on-every-row for a field some consumer reads. (CL-55; `cluster_id`.)
4. Static function-level reach from the real entry points, after fixing the closure walker to follow `scripts.*`; plus the dispatch-table sibling rule (CL-11) and "defaulted parameter never passed by any production caller" (CL-56).
5. Newer-sibling check on every monitor input (the stale universe snapshot; the wrong regime-dial file).
6. Automatic two-owner comparison on shared keys only.
7. Read attestation — wire the existing `MonitorContext.truncated()` / `count_rows`.
8. Write boundary — including `health_root`, which is not joined to `root` (`monitors.py:60-77` [V]).
9. Frozen baseline, scoped to ALIVE only.
10. Wiring acts on things already built and ruled: the false-alarm path in `authority.py`, `honesty.record_external_discovery`, `data_vendors/freshness.py`, `harmony.reconcile`, `architecture.classify`.
11. Scheduling the existing planted judge harness weekly, with a fresh seed, a three-state tally and a level (not pass-rate) criterion — after its own leak is fixed.

Dropped or deferred: the runtime reach recorder; the audit-hook recorder; the
hand design map; generic pair equality; the permanent RED canary; the headline
minimum; a new live-path simulator (extend `order_race_harness` instead, and
note which path it does not cover); the influence test as a binary.

## Faults found in passing, not in the fault log

Verified by me in the code or stores:
1. Health monitors for components 1, 6 and 12 read a hard-coded `universe_u-2026-09-04.json` (`adaptive_apex/health/monitors.py:567, 694, 1701, 1792`); 32 daily files exist, newest 2026-10-02.
2. `cluster_id` is populated on 0 of 158,812 trial rows (`research/trial_registry.py:155`); read by `reporting/scorecard_writer.py:114`.
3. Door records do not replay their verdict: final pass S-BG-17971 stores `kc1_risk_gate` PASSED, value -810.30, threshold 1.0.
4. `scripts/plant_strategies.py:180-181` redirects `lb.POOL` and `lb.STATE`, but `scripts/loop_background.py:575` bound `LIVE_LAG` at import, so a planted run rewrites the real `data/loop_state/bg_regime_lag_live.json`.
5. `governance/import_closure.py:41` follows only `adaptive_apex.*`; `scripts/loop_background.py:53` imports `scripts.run_specifications`; the creation closure (86 files) omits it, so the daemon is not restarted when the rule engine changes.
6. Every spawn is frozen as tier `known_known`: `origin="mechanism-cited"` is a literal at `scripts/loop_background.py:1311` and `spawn._derive_tier` (`research/spawn.py:112-115`) returns on it first.
7. The hunt allocator's arm key keeps the vendor: `head, iv = head.split("@", 1)` (`research/hunt_allocation.py:111-112`) against a three-part `sym@interval@vendor` key.
8. `MonitorContext.health_root` defaults to a relative path not joined to `root`.

Reported by a reviewer, not re-checked by me:
9. The intraday cache holds the open bar (226 of 269 one-hour crypto files).
10. The Faber hypothesis is stamped as origin reference on 6,672 spawns of other shapes.
11. `bg_failures.jsonl` omits 423 early judgements; 27 held-out batches registered and never resolved.

Errors in the fault log itself:
- CL-19: `main()` is 615 lines; 1,496 is the file length [V].
- CL-13: the inversion is not reproduced by the driven judge (0 of 24 nulls, addendum 454).
- CL-68: the 22.8% describes a significance test; the tester's gate is a precision criterion.
- CL-42: `spawn()` is called from five other scripts.
- CL-72 and CL-73 cite addendum 454 for connectivity; it is 452.
- Addendum 454's "KC3 recorded FAILED when it cannot be evaluated" is wrong: it was evaluated and failed, under a false reason text.

## Limits of this ratchet

- Four of the five reviewers ran on the same model family as the design's author; one on a different model.
- The 71 "constant by design" labels in the replay are a reviewer's reading, not proofs.
- The day-one noise figures are floors; the runtime entered-set was not measured.
- Detection latency was not measured; no check was run against history by date.
- The FAILS verdicts are reviewers' reads; I re-checked the ones listed [V] and the eight faults above, not all twenty.
- One literature source (the Google dead-code article) could not be opened by me.
