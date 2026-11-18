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
