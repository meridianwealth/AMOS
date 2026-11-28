# R-F66 — committed records under the artifacts folder: who may rewrite one, and who sees it

*F66 `ARTIFACT-RECORDS-UNGUARDED`, fault CL-205. Session `-eb`, 2026-10-12.*

**The gap (R3), named before the build.** CLAUDE.md: *"`artifacts/`, `MILESTONE_LEDGER.md`,
`STRATEGY_HISTORY.md` and this file are append-only. Correct in place, never rewrite wholesale."*
Nothing enforced that for the artifacts folder and nothing watched it. A gate wrote its committed record
with mode "w" on every run, so a re-run replaced the JSON an addendum cites with whatever that run
measured on whatever tree it ran on. The nightly `AppendOnlyMonitor` (`scripts/run_health_checker.py`
`run_arch_light`) snapshots five ledgers and no file under the folder. In the gap's absence, each loss
was found by reading, or not at all.

---

## 1. Station 1 — what the row said, and what is true (measured, derived from data)

All figures were measured on 2026-10-12 against HEAD `8fee97b`.

| Claim in CL-205 | Measured | Method |
|---|---|---|
| "most gates rewrite their committed record on every run" | **46** commits in all history modified or deleted a committed record under the folder. **26 lost a word, 1 deleted a record, 15 appended, 4 grew a JSON list.** The row states the defect's mechanism, not its incidence. | `git log --no-merges --no-renames --diff-filter=MD` over the folder, each change judged by prefix after line-ending normalisation, then by JSON list prefix. Two independent implementations agree: a scratch script, and `scripts/mc_f66_artifact_records.py`'s REPLAY arm against the shipped `committed_changes` (46 / 27 both). |
| 109 of 206 gates name the folder with no write flag | 207 `scripts/mc_*.py`, 143 name the folder; **124 still write a file in place after this act's migration** (137 before). The heuristic is wider than the row's because it counts `json.dump`, `write_text` and `write_bytes` as well. It is a LEAD, not a per-gate proof. | `gate_report.in_place_writers` |
| the nightly append-only receipts name five ledgers | confirmed: `run_arch_light` loops over `MILESTONE_LEDGER.md` and four `data/` stores | read |
| L13's record was modified a second time | confirmed STAT-ONLY again today: `artifacts/mc_loop_stage_noop.json` reads modified, `git diff` is empty and only line endings differ. The detector must normalise them or it raises a false alarm on every checkout. | `git diff`, `record_change` reads SAME |

**Where the 27 losses came from** (the census; every commit is an ancestor of `CENSUS_CUT = 8fee97b`):

- **12 in ONE plain commit**, `346b10c` "WIP: epitaxy pre-switch" (2026-10-08). A session committed the whole
  working tree before a branch switch, and that swept in every gate re-run lying on disk: `break_creation_relook`,
  three counterfactual 2026-09-19 files, the 2026-10-04 health re-score's two files, and six gate records
  (`mc_cost_model_false_negatives`, `mc_cost_sensitivity`, `mc_design_absence`, `mc_shadow_proposals`,
  `mc_tiered_cost_pass_rate`, `mc_two_log_register`). The same commit carried four appends, which kept their records.
- **9 re-runs committed in the writer's own later act:** `mc_f36_stage_report_notes`, `mc_size_verdict`,
  `mc_f01_selection_overfit`, `mc_cl132_sitting_route`, `mc_fault_intake`, `mc_orchestration`,
  `mc_f50_forward_judge`, and the 2026-10-03 health re-score's two files (`scripts/rescore_fault_log.py`). Its
  docstring says *"append-only directory; a re-run on another day is another directory"*. That is true across
  days and false within one.
- **`artifacts/r24_ratchet.json` three times.** Its own tool says *"A re-baseline is a dated commit, never a
  silent rewrite"*, so this is a designed rewrite. Two owners contradict each other, and under R4 (a) the
  contradiction is the finding (§5, R-F66-3).
- `artifacts/asset_class_proxies.csv` and `artifacts/gate/arch_sections.json` once each in August, and the
  F59 record **deleted** by 8482b47.

**A live instance, in the working tree today.** `artifacts/counterfactual/2026-10-08/` holds 91 committed
records that differ on disk: 80 deleted and 11 rewritten. 346b10c committed that folder while the weekly
counterfactual re-judge was still running. The writer then deleted its own working files (`scratch_pool_*`,
`isolation_*`) and rewrote `rows.jsonl` and `summary.json`. The writer
(`scripts/counterfactual_cost_rejudge.py:144`) keeps its scratch INSIDE the artifacts folder. That file is
exclusive to two other clusters, so it is named here and not changed (§6).

**What I nearly did myself, recorded.** While checking whether `mc_size_verdict.py` takes `--help`, I ran
it. It has no argument parser, so it ran the gate. `head` closed the pipe and the process died before
writing: `git status` and the new detector both show the record unchanged. Running a gate to inspect it is
exactly how its record gets rewritten.

## 2. R4 routing of the defect claim

1. **Cached data:** the git history *is* the store of what happened. Every committed version is a blob, so
   a loss is recoverable but not visible. 2. **Docstrings:** `gate_report.py` names the class and fixes one
   gate; `rescore_fault_log.py` claims append-only per day; `r24_conformance.py` designs a rewrite.
   3. **Scope:** the standing rule names the folder, not "records cited by an addendum". 4. **Consumers:**
   23 record names are read by other code. Every reader is a test or a fold script reading the COMMITTED
   record. No test ran a migrated gate and then read its live path. The only candidate,
   `tests/test_f50_forward_judge.py:276`, calls `t2_live_run.main()` with every path monkeypatched to
   `tmp_path`. 5. **Store:** §1. 6. **Ledger:** addendum 681 §7 logged CL-205 and fixed CL-204 alone.
   **Clause (b) does not apply:** the steps returned a measured defect, not silence.

## 3. Graded sources

Primary sources are quoted from the source itself, and one leg argues the other way.

| Grade | Source | What it says (quoted) | What it decides here |
|---|---|---|---|
| A | Crosby & Wallach, *Efficient Data Structures for Tamper-Evident Logging*, USENIX Security 2009 (PDF read and extracted) | tamper-evident logs are "kept honest by a number of auditors who will challenge the logger to prove its correct behavior… the log, as seen now, is consistent with how it was seen in the past"; "It's unnecessary for every auditor to audit every commitment, so long as some auditor audits every commitment"; a fork "will be caught … by a logger's inability to generate an incremental proof between commitments" | **Evidence exists only if an auditor checks every commitment.** Each git commit is a commitment, so the nightly must walk every commit, not compare tonight to last night (design D2 misses exactly the fork Crosby & Wallach describe: a commit-then-restore within a day). |
| A | RFC 9162, *Certificate Transparency 2.0* (IETF standards track; deployed) §2.1.4, §1.5, §8.2 | "Merkle consistency proofs prove the append-only property of the tree"; they verify "that the first m inputs D[0:m] are equal in both trees"; monitors "inspect every new entry" | The check is **prefix equality of the old record inside the new one**, the monitor's own rule. It is applied per commit. |
| A | Sandve et al., *Ten Simple Rules for Reproducible Computational Research*, PLoS Comp Biol 2013 | Rule 9: "statements are connected to underlying results already from the time the statements are initially formulated … a simple file path to detailed results"; Rule 5: "as long as the full process used to produce a given result is tracked, all intermediate data can also be regenerated" | An addendum connects its statement to a **path**, so the path's content must not move under it. |
| A | 17 CFR §240.17a-4(f)(2)(i) (SEC broker-dealer recordkeeping, amended 2022) | (B) "Preserve the records exclusively in a non-rewriteable, non-erasable format"; **or** (A) "a complete time-stamped audit trail" that permits "re-creation of the original record if it is modified or deleted" | **Argues the other way, and it shaped the design.** Prevention is not the only compliant form: an audit trail that recreates the original suffices. Git already recreates a committed original, so the gap is that nobody READ the trail. The detector is the (A) route. The writer guard narrows what reaches it. |
| A | Wilson et al., *Good enough practices in scientific computing*, PLoS Comp Biol 2017 | raw data: "faithful retention is essential … Consider changing file permissions to read-only"; but "Keeping intermediate data files and other results under version control is also not necessary if you can regenerate them from raw data and software" | **Argues the other way:** generated results are disposable when regenerable. Its precondition FAILS here. A gate run reads the live tree and stores, and CL-204 proved it: the re-run measured F06's change, not L13's. A cited gate record is not regenerable, so it is "raw" in Wilson's sense. |
| B | DVC documentation, `dvc repro` (maintained by Iterative, which sells DVC Studio) | "Stage outputs are deleted from the workspace before executing the stage commands that produce them (unless `persist: true`)"; outputs are "cached … and the hash values … updated in `dvc.lock`" | Practice the other way: overwrite the working file, keep versions by HASH. It works there because citations are by hash. Here addenda cite by path, which is why a path-keyed guard is needed. Shapes, does not decide. |

**Agreement:** the three legs agree that the record must not move silently under a citation, and that
a loss must be SEEN at every commitment. The graded sources (Crosby & Wallach; RFC 9162; 17a-4's audit-trail
route) say evidence is an auditor checking every commitment for prefix consistency. The measurement (§1:
27 losses in 46 committed changes, 12 in one commit, a live 91 in the working tree) says this estate
produced them without one. The simulation (`scripts/mc_f66_artifact_records.py`, §4) says the per-commit
design is the only one of four that misses nothing and raises nothing. They DISAGREE on prevention:
17a-4 and DVC show a regime without prevention can be honest, while Wilson's regenerability precondition
fails here. That is resolved by building both halves, with the detector as the guarantee and the writer
guard as the narrowing.

## 4. Break-test and simulation

**Design comparison** (`scripts/mc_f66_artifact_records.py`). Every world is a REAL throwaway git repo.
Ground truth comes from the OPERATIONS applied, never from the classifier under test. Two fixed seeds,
30 worlds each:

| Design | missed losses | false alarms | what it is |
|---|---|---|---|
| **D3 (built)** | **0 of 153** | **0 of 147** | every commit plus the working tree, judged by `record_change` |
| D0 naive byte prefix | 0 | **139 of 147** | the same walk without line-ending, list or correction rules |
| D1 working tree only | **138 of 153** | 0 | misses a loss once it is committed (346b10c's shape) |
| D2 nightly snapshot | **13 of 153** | 0 | misses a commit-then-restore within a day (Crosby & Wallach's fork) |

**Plants:** 5 of 5 AMBER (a committed rewrite; a same-day rewrite then restore; a writer's folder deleted
in one commit; an uncommitted rewrite; a markdown line lost), and every healthy twin GREEN. **Writer:**
eight processes race `write_record` on one new path. Exactly one creates the record, which is whole; seven
go to scratch; a differing re-run leaves its bytes. **Replay:** the live history yields 46 changes and
27 losses, agreeing with the independent re-derivation.

**Three of the gate's own checks were false on the first runs, each found by running it:**
1. D3 "missed 2". Both were the SIMULATOR's error: its markdown `drop` removed lines starting
   `the figure`, and after a strike that line starts `~~`, so the drop removed nothing and the record
   lost no word. D3 was right. Fixed in the simulator; the comment says so.
2. The invariant "each alternative fails somewhere in SIM" read RED because D2 never failed there. The
   simulator only reverted a loss BEFORE its commit, so it never produced D2's blind spot. Fixed by adding
   the operation, not by weakening the invariant: D2 then missed 13.
3. The r24 dated-record test failed: `2026-10-12-02.json` sorts before `2026-10-12.json`, because `-`
   is below `.`. "Newest by name" would have governed with the OLDER record. Every dated record now
   carries a two-digit sequence.

**Checked before adopting:** *reused holdout / hindsight labels:* the census cut is fixed at the build
commit, the replay's oracle is independent of `record_change`, and the plants were written before the
first run. *Small N:* 153 / 147 per two seeds, plus a fresh seed. *Uncounted trials:* four designs, all
reported. *Cost:* the receipt takes ~7 s nightly (46 changes; it grows with the folder's changes, not its
size). *A settled ruling it re-opens:* none; see R-F66-3 for why CL-131's route was not invoked.
*A module it duplicates:* none. `record_change` composes the monitor's own `_norm` and
`classify_text_change`, the git reading follows `commit_route.py`'s shape, and the writer extends
`gate_report.py`.

## 5. Decisions — self-resolved under the delegation of 2026-10-01 (addendum 477), PROVISIONAL

- **R-F66-1 (the rule's unit).** A finding is a COMMITTED record under the folder that loses a word: a
  rewrite or a deletion. An append, a line-ending change, a JSON list that only grows, and a struck or
  dated markdown correction keep the record. This is the ledger monitor's rule applied to the folder,
  plus the list case measured in §1. Untracked files have no commitment and are not read (201 today).
- **R-F66-2 (no sanctioned-rewrite route).** I considered and DROPPED a commit trailer that would
  sanction a declared rewrite. It would loosen a standing rule by engineering act. The rule's own
  sanctioned form (strike in place) is honoured for markdown, and a superseding gate run takes a NEW
  record (`gate_report keep`). Every loss after the cut is named.
- **R-F66-3 (the r24 ratchet).** I reconciled the two owners WITHOUT moving the store. The ratchet's own
  rule ("a dated commit") becomes literal: each re-baseline is a NEW dated record under
  `artifacts/r24_ratchet/`, `load_ratchet` reads the newest, and the old file stays frozen as the first
  record. CL-131's move-to-`data/` route was ruled for LIVE stores a liveness census must see, and it was
  not invoked.
- **R-F66-4 (the census cut).** `CENSUS_CUT = 8fee97b`, HEAD when the rule was first checked, was chosen
  a priori. Earlier would re-raise what is already recorded here; later would hide a loss.

*Dated note, 2026-10-12: R-F66-1..4 above are RATIFIED by Hussain ("provisional rulings are ratified", ledger addendum 688). The PROVISIONAL heading is left as history; nothing in the code changed.*

## 6. Limits, stated

The detector does not refuse. Only the 13 migrated gates and the two migrated writers refuse; the other
124 in-place gates are a backlog that may only shrink (`gate_report.LEGACY_IN_PLACE`, held by
`tests/test_artifact_records.py`), and the nightly sees any of them that rewrites a record. A merge
commit's own conflict resolution is not graded. The counterfactual writer's scratch-in-artifacts design is
the CAUSE of today's 91 and is NOT fixed: `scripts/counterfactual_cost_rejudge.py` belongs to two other
clusters. Whether the 2026-10-08 folder's committed mid-run state or its finished on-disk state should
stand is a disposition for that writer's owner, not this act. A plain `git commit -a` still sweeps in a
working-tree loss; the receipt names it the night before, and the next night names the commit.
