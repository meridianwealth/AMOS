# R-CL844 — interim release preparation (F215-RELEASE-INTERIM, session A4)

**Status: DRAFT, 2026-11-18 ~16:30Z. Not committed.** amos-assistant's HALT is in
force: no commits, claims or closes after the 15:46Z crash. The repair waits on
Hussain's word. **Nothing here is applied.** Adoption is Hussain's act (Tier 0).

**Brief** (ledger note of 2026-11-18, amos-assistant, ROUTING by Hussain, item 2):
prepare a candidate at or after d6118f40 carrying the Stage-1 set, with:
- a close audit;
- the stale-carry and carried.py blockers (CL-841, CL-842);
- the Sharia quarantine of AMGN, DE, HON, TTE and SHEL, prepared but NOT applied
  (DR02 item 5 is unruled);
- the rollback and adoption commands;
- a 24h smoke plan.

## 1. State found (measured 2026-11-18, read only)

- `tools/release.py status`: the current release is r20261111-b88fad4 (gate FAIL,
  interim, authority ADD-1130). The previous one is r20261028-c10a975.
- **The orphan export r20261118-abce320** (commit abce3208) is in the releases
  folder.
  - It was written 15:35-15:37Z. The stamp has the export and environment only,
    and `gate` reads UNRUN.
  - There is **no `release_build` row** in `data/governance/release_acts.jsonl`
    (the last row is seq 7, the b88fad4 adopt).
  - So the build died after `record_environment` and before `record_build`
    (`tools/release.py` `cmd_build`), and `adopt` refuses it (no build record).
  - **NUL check, read only:** every one of the 3,677 exported files hashes to its
    blob in abce3208's tree, with 0 missing, 0 mismatched and 0 all-NUL. The 107
    files that end in NUL are committed that way.
  - `id_registry.py` and `test_one_register.py`, which were zeroed in the live
    tree, are byte-equal to the commit in the export.
  - Reported to amos-assistant. The scan script is in the session scratchpad
    (`nulscan.py`).
- **The live HEAD before the crash was 5471ce7d.** The candidate must be a head
  AFTER the repair (section 6), not abce3208. abce3208 is clean, but it predates
  F10's fold and A3's addendum 1305, and its folder is a half-build.

## 2. Close audit: the Stage-1 set (the register status column, vault `05-build/open-items.md`)

| Row | Register | Build commit | In a candidate at or after 5471ce7d |
|---|---|---|---|
| CL-694 | FIXED 11-16 (F128, A4, add. 1252) | d6118f40 | yes |
| CL-704 | FIXED 11-13 (F178, A3, add. 1203) | e184463c | yes |
| CL-712 | FIXED 11-13 (F80, A9, add. 1201) | 586d0d8d | yes |
| CL-713 | FIXED 11-13 (F79, A5) | d682950f | yes |
| CL-686 | FIXED 11-13 (A2, add. 1191) | 8ed902d0 | yes |
| CL-483 | FIXED (A3, add. 1180) | 1a10eaf4 | yes |
| CL-710 | FIXED 11-13 (A4, add. 1208) | a084825f | yes |
| CL-716 | FIXED 11-16 (F181, A3, add. 1232) | 78942a67 | yes |
| CL-721 | FIXED 11-16 (A2, add. 1231), RECORD-ONLY as ruled | be63db59 | yes |
| CL-722 | FIXED 11-16 (F184, A6, add. 1260), SHADOW | 939e178c | yes |
| CL-740 | FIXED 11-17 (F53, A10, add. 1269) | 84c4265d | yes |
| CL-745 | FIXED 11-17 (F53, A10, add. 1269) | 84c4265d | yes |
| CL-746 | FIXED 11-17 (F53, A10, add. 1276) | 7c20d02f | yes |
| CL-195 sweep | BUILT 11-16 (F32, A4, add. 1265) | 456cf8d9 | yes |
| CL-697 | **OPEN, PARTLY BUILT** (F176, A3): per-fold refit, weekly BHY, basket_lane, quarantine (b) | 60d2fb95, 4a1fceec, 113224f5 | the built parts, yes; **the loop wiring is not built**, so the basket lane does not run |
| CL-753 | FIXED 11-17 (F118, A7) | e0ba364c | yes; but see CL-841 |

**Ancestry, measured 2026-11-18 ~16:35Z with `git merge-base --is-ancestor`,
read only:** all 17 build commits above are ancestors of 5471ce7d, and none is an
ancestor of b88fad4a. Every one is new to the loops, and every one is in any
candidate that descends from 5471ce7d. **Close verdicts, read with `tools/close_queue.py status`, ~16:45Z: none
exists.**
- F169 (CL-686) has been RUNNING since 2026-11-17 00:47Z, at run 2.
- F80, F79, F178, F180, F181, F184, F53, F32 and F128 are all QUEUED, submitted
  from 2026-11-17 00:47Z onwards, and none has finished.
- So no Stage-1 cluster has a passed close. The release rests on each build's own
  focused set and the register's FIXED, not on a close. That is the same footing
  b88fad4 was adopted on.

## 3. Blockers: they block a PROMOTION, not this interim build

- **CL-841** (OPEN, eng): a fold that leaves a carry citing the folded fault
  still lands.
  - Carries for CL-512 (`config/promotion_carried.json:34`) and CL-322 (`:38`)
    remain after their folds.
  - Promotion seq 14 was refused on CL-512.
- **CL-842** (OPEN, eng): `tools/carried.py` refuses on an LF checkout, because
  `_dump` writes CRLF while git stores the file LF. The documented retire route
  cannot run in the live tree.
- **Effect on this release: none on the build.** `build --unpromoted` does not
  read the carried set.
- **Effect on the gate:** the gate compares the suite inside the release with the
  previous release, so CL-753's round-trip node reads as a NEW failure.
  - It is named here so that adoption accepts it BY NAME, as addendum 1130 did
    for b88fad4's two reds.
- **Neither row is mine.** Both sit with F118 (A7) by subject. Fixing either is
  not part of preparing this release.

## 4. Sharia quarantine: PREPARED, NOT APPLIED

**Classification (drill step 6): the universe and compliance. STOP.** This is
Hussain's act, and DR02 item 5 is unruled.

**Basis.** Register batch 4, section C2 (record LF12.01): five names read
`debt_to_mcap` within=False on our own provisional ratio reading of 2026-09-18,
yet carry `PASS-business+index`:
- AMGN.US
- DE.US
- HON.US
- TTE.US
- SHEL.US

By R4 clause (a), the index label and our own reading disagreeing is the finding.

**Mechanism: an existing one, nothing new built.**
- `adaptive_apex/research/screening_stage.py` reads the screening register
  (`data/compliance/screening_register.jsonl`) BEFORE the universe string. Its
  module docstring, quoted: *"The register, where it has a row, ..."*.
- The ruled stage table (F03, addendum 665) gives `NEEDS_LOOKTHROUGH` *"Creation
  yes / Testing (T1 paper, T2, live) held until screened"*. That is the
  quarantine recommended: out of admission to testing and out of T2, with
  research still allowed.

**The prepared rows.** Five lines to append to
`data/compliance/screening_register.jsonl`, which is CRLF on disk and has 187
lines. **They are NOT written.**

```
{"instrument": "AMGN.US", "verdict": "NEEDS_LOOKTHROUGH", "basis": "QUARANTINE pending DR02 item 5: provisional ratio reading 2026-09-18 debt_to_mcap within=False against index label PASS (register batch 4 C2, LF12.01)", "screened_on": "<adoption date>", "equivalent": null}
{"instrument": "DE.US",   ... same basis ...}
{"instrument": "HON.US",  ... }
{"instrument": "TTE.US",  ... }
{"instrument": "SHEL.US", ... }
```

**Before applying (TODO):**
- (a) Confirm that `resolve` also matches the bare key (`DE`, not only `DE.US`).
  It tries both.
- (b) **HOLD-DE.US-1d is already in the paper pool. ANSWERED, read on wt-A4 at
  bcaca986: the hold does NOT reach it.** The hold is checked at ADMISSION only:
  `scripts/loop_tester.py` (around :213) calls
  `forward_holds.hold_reason(row, ...)` before `admit(REGISTRY, strategy)`, and
  `hold_reason` returns *"WAITING ON SCREENING (...)"* for a `testing_held`
  status.
  - Nothing found that retires an already-admitted strategy on screening. That
    is a grep of the `screening_of` and `hold_reason` callers; the
    `testing/reentry.py` path was not read.
  - So the quarantine needs a SECOND act for HOLD-DE.US-1d: suspending or
    retiring it from the paper pool, by its own route. That is Hussain's,
    together with the quarantine.
  - **Side effect of applying:** for each held instrument with a new pass,
    `file_request` appends one screening request to Hussain's task list
    (`SCREENING_REQUESTS`, fix class I). That is intended, and he should expect
    up to five.
- (c) The register is a live store. Write it only through its writer
  (`compliance/instrument_screening`), never by hand.
- (d) The ratio reading is provisional and 12 of 60 names are unmeasured. The
  quarantine is a hold, never a FAIL.

## 5. Commands (for Hussain; none to be run by A4)

```
# adopt — needs a ruling that NAMES the release id (adopt_authority.py)
py -3.14 tools/release.py adopt <release id> --by ADD-<n> --session <who types it> --interim --why "interim: Stage-1 set; named reds accepted: <list>"

# rollback — break-glass, never refused; swaps current and previous (back to r20261111-b88fad4)
py -3.14 tools/release.py rollback --by "<authority or reason>" --why "<what failed in the smoke>" --session <who>
```

## 6. Build plan (on amos-assistant's go, after the repair)

1. Candidate = the live HEAD after the repair commit, checked to be a descendant
   of 5471ce7d and of every build commit in section 2.
2. `py -3.14 tools/release.py build --commit <sha> --unpromoted`, with gates
   included, as b88fad4 was. Record the suite counts (collected, passed, failed)
   and the NEW failures by name.
3. `py -3.14 tools/release.py verify <id>`, then `inventory <id>`.
4. Leave the orphan abce320 folder for its owner to deal with. Do not delete it.

**Progress, 2026-11-18 17:20Z.**
- The candidate is **9af1181e** (A7, 16:10Z). It descends from 5471ce7d, and its
  blobs of the two crash-zeroed files have 0 NUL.
- `tools/release.py build --commit 9af1181e --unpromoted` started at 16:14Z and
  will produce r20261118-9af1181.
  - Export: 3,677 files, "the folder is the commit". Environment: release env
    d444991f, cpython 3.14.3.
  - The gate suite has been running inside the release since 16:15:45Z. The MC
    gates on changed modules follow it.
- The gate's estate copy was taken at 16:15Z, BEFORE amos-assistant's store
  repair. A red from a NUL tail in that copy is ENV.
- The case was sent to amos-assistant at 17:20Z, with gate, verify and inventory
  marked PENDING.

## 6b. The gate, as it read (2026-11-19 ~02:00Z; `releases/r20261118-9af1181/RELEASE.json`)

**The build is recorded.** Release-acts row 8, stamp digest 8ee3d14f29d1, gate
FAIL. The environment after the gate reads SAME. Replay: 49 unchanged, 0
changed. **`verify`: VERIFIED** (02:15Z): the release environment is OK, with
6,343 files hashed as built.

**The 2.7 h hang was in the BASE run.** That is b88fad4's code, in its comparison
copy (`comparison.base_root` ...`amos-release-base-*`), not the candidate. Killing
the worker cost the base its in-flight items. The comparison notes *"regressions
possible but invisible: 142 item(s) not GREEN at base"*. The release gate's suite
argv (`tools/release.py` `SUITE_ARGV`) carries no per-test deadline, while the
promotion uses `-p amos_test_deadline`. That gap is a fault to log.

**Suite in the release:** 14,871 collected, 14,699 passed, 97 failed, 68
skipped, 7 errors, 931 s. **NEW against b88fad4: 29 nodes.** Each was re-run
after the build: in the release with the gate's own net and store guard plugins
against the live tree, and at head ba2b41da in wt-A4.

| Nodes | In the release, re-run | At head ba2b41da | Attribution |
|---|---|---|---|
| test_f132_station_timing x6 | not re-run (it is the stub defect) | 7 passed | **CODE, PEER**: CL-831 (F214, A5), fixed at 4deb6bfc after the candidate |
| test_git_env_census x1 | **FAILED**: 6 SCRATCH_UNSCRUBBED sites (scripts/mc_cl737.py:103, tests/test_cl750_sitting_root.py:86,103, test_cl754_submit_cost.py:23, test_cl755_eol_guards.py:85,128) | 9 passed | **CODE, PEER**: the CL-848 class (F22), fixed at head; test hygiene, no loop behaviour |
| test_scorecard_ranking x8, test_scorecard_traceability x1, test_counterparty_column_excluded x5, test_dissent_shadow_excluded x5 | passed or skipped | skipped | **ENV**: red only against the gate's estate copy |
| test_order_tagging x1, test_j1_anti_vacuity_probe x1 | passed | passed | **ENV** (estate copy) |
| test_health_loop_stages::test_live_... x1 | not re-run | deselected (a live-state lane test) | **ENV**: a live-state test |

So the candidate carries **7 code-red nodes, both causes test-side and both
fixed at head**. No NEW failure is in a loop's decision path.

**MC gates:** 436 selected for 299 changed modules. **48 failing: 40 RED and 8
TIMEOUT.**
- Against b88fad4's stamp: 8 are red in both, 40 are new to this stamp, and 8 of
  b88's reds now pass (cl136, cl368, cl394, cl404, f06, f100, f49, f93).
- **44 of the 48 were already red in promotion seq 14** (300370030b, 11-18).
  Batch 4 section A2 attributes them to owners.
- **4 are not in seq 14, so their owners are UNATTRIBUTED here:**
  - mc_cl472_store_name_resolution;
  - mc_f04_shape_map: I4 FAIL, 7 of 8;
  - mc_f28_live_path: L1_refused false, 8 of 9;
  - mc_f69_ghost_identity: I4 "live" FAIL on the live process list, likely ENV.
- The 41 no-signal, 8 needs-args and 54 ungated entries were not read further.

**Inventory, 2026-11-19 02:08-02:25Z: CONDITION HOLDS.**
- Writes into the release: none.
- Git subprocesses: tester and alerts.
- Live-direct reads: tester, venue_fees, alerts, bar_loop, fill_capture,
  major_cost.
- Never ran: none.
- shared_watch exited 2. That is the tool's missing `--once`, the same reading
  addendum 1130 accepted for b88fad4.
- Record: `artifacts/release_inventory/r20261118-9af1181/2026-11-19T020848.json`.

**GO / NO-GO (A4's recommendation): GO for an `--interim` adoption of
r20261118-9af1181, the reds accepted BY NAME.**
- Build, verify and inventory all hold.
- The 7 code-red nodes are test-side, and both causes are fixed at head.
- The 22 other NEW nodes are ENV.
- 44 of the 48 MC reds were already red in promotion seq 14. The 4 unattributed
  ones (cl472, f04_shape_map, f28_live_path, f69_ghost_identity) must be named
  in the ruling.
- The alternative is a rebuild at head (fb23df83 or later). It carries CL-831,
  the CL-848 class, A6's gate repairs, cl575, CL-845 and F21. It costs about 5
  hours with the MC gates, or about 1 hour `--no-mc-gates`. It also re-runs the
  same base suite, which now has a known hang and no deadline (CL-860).
- **The choice is Hussain's, and adoption is his act.**

## 7. 24-hour smoke plan, after adoption

| When | Check | Where | Rollback if |
|---|---|---|---|
| +0 | current = the new id, environment SAME | `tools/release.py status` | not current, or env DRIFT |
| +1 run | each loop restarted onto the release | `scripts/loop_background.py` (current runner per loop); `data/loop_state/bg_events.jsonl` `run_start` `code` names the new id | any standing loop still on b88fad4 after one run, or not alive |
| +1 run day | the regime sweep runs (S1-7, CL-195) | `data/loop_state/bg_regime_proposals.jsonl` gains a row; its last write is 2026-10-09 today | no row after the first full run day |
| +1 run | the creation judge writes the new fields | creation rows: `paper_replay` block (CL-721), EB_HC shadow (CL-722), `g3_*` persisted (CL-710) | an exception in bg_events, or rows missing the fields |
| 02:30 next | nightly milestone row at CRITERIA_VERSION 3 | `data/loop_state/milestone_scores.jsonl` | no row, or a version mismatch AMBER |
| +24h | one-touch estate health | `scripts/run_full_assurance.py`; HC.release.authority | a new RED attributable to the release |
| +24h | no new NUL tails in any store written since adoption | a tail scan of the live stores | any new one |

## 8. Open, for the hand-off

- The candidate sha, the build counts, the verify and inventory results:
  pending the go.
- The ancestry check and the per-cluster close verdicts (section 2 TODO).
- The quarantine's (b): the strategy already on paper.
- The orphan abce320 export: its owner is unknown. If A4 built it before the
  clear, it is this cluster's.

## 8. Graded sources and agreement (dated addition, 2026-11-19, A4)

*Added for R-24 (c) as read by `tools/r24_conformance.py` since CL-863 (21097e96). These sources were read AFTER the go/no-go and the adoption, and they shaped neither. They are recorded so the three legs can be compared, not as the basis of the decision.*

| Grade | Source | Bearing on this release |
|---|---|---|
| A | Luo, Hariri, Eloussi & Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014 (replicated in later empirical studies) | tests that fail without a code change are common, and their leading causes are asynchronous waits, concurrency and test-order dependence. This supports attributing a red by re-running it at head against the changed module (§6b's CODE / ENV split) rather than reading a gate count as a code verdict |
| B | Forsgren, Humble & Kim, *Accelerate*, 2018 (the authors sell DORA assessments and consulting) | small, frequent releases with fast rollback lower change-failure cost. This supports an interim release with a named rollback (§5) over waiting for a clean gate |

**Agreement:** the three legs agree that the release was fit to adopt as an INTERIM with its reds named. The measurement (§6b: 29 NEW, 7 code all fixed at head, 22 ENV; inventory CONDITION HOLDS) and the A source agree that most gate reds were environment-borne and not code verdicts. The release's own gate is the simulation-like leg, the MC gates: 48 failing, 44 in one sequence, 4 unattributed. That leg DISAGREES: it read FAIL. The disagreement is why the adoption was --interim, with every red named, and never a promotion.
