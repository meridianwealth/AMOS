# R-CL1657 — Q41.C1's absent-ledger SKIPPED names its input (F20 / CL-1657)

Session A11, worktree wt-A11, 2026-12-24. Base 27fb869b4. Row logged by A5 (measured at
fcff959c in wt-A5, live lane).

## 1. Route (R4)

**The claim, with its file and quote:** `adaptive_apex/health/promotion_judge_check.py`
`correct`, the `rec.verdicts is None` branch returned SKIPPED with *"10 construction cases: all
agree with the ruled table; the verdict ledger is absent, so the trace and the records cannot be
read"*; `tests/test_health_monitors.py` `test_every_waiting_monitor_names_its_input` asserts
*"waiting on" in r.detail or "UNMEASURED" in r.detail*.

1. Our own data: `tests/live_state_tests.json` already records the failure reason verbatim
   (`Q41.C1 skipped without naming its input`), basis "measured".
2. The failing thing's own docstring/siblings: the file's other three SKIPPED paths
   (`alive`, `grounded`, `productive`) say *"UNMEASURED — waiting on: verdict ledger"*. **Step 2
   answers**: a contradiction between two owners (the test contract and this one branch) IS the
   finding (clause (a)); the branch is the odd one out of four in its own file.

## 2. Differential

* **G1 — the branch's wording breaks the contract** (the row's reading). Evidence: re-run in
  wt-A11 (no `data/tester/telemetry.jsonl`): on HEAD's code the four named tests fail, the first
  with the Q41.C1 message (`research/cl1657/live_lane_before_head.txt`).
* **G2 — the store should never be absent, so the fault is the environment.** Separating
  evidence: the release twin's base side passed and its head side failed on the same estate copy
  (the row's open question), and a worktree carries no live store by §28.F. The absence is a
  legitimate state of every worktree and sealed copy; whatever makes it absent, a SKIPPED must
  name its wait. G2 explains the trigger, not the defect.

G1 stands; G2's trigger stays an open question (LEFTOVERS).

## 3. Gap

**What is missing:** the absent-ledger SKIPPED names its input. **What the system does today:**
the suite and any reader of the receipt read it as a silent skip; the release gate counts four
new failures from it, one reason r20261223-7f9cd1f cannot be presented.

**What the mechanism does that the check does not require:** it names the store path
(`data/tester/telemetry.jsonl`) as well as the words, keeps the construction-case result in the
detail (the plant still decides: a broken judge on an absent ledger reads RED), and leaves the
`store=absent` inputs note unchanged for the readers that parse it.

## 4. Classification

None of the delegation interval's stops; a wording change in a health detail. No number. No
ruling owed.

## 5. Pre-mortem

1. *A reader parsed the old wording.* Searched: `grep -rn "verdict ledger is absent"` over
   `tests/ scripts/ adaptive_apex/` — only `tests/live_state_tests.json`'s recorded failure
   reason (a measurement record, not a parser).
2. *The four tests still fail in a worktree.* They do, on a different reason (evaluation counts
   need the live stores: `assert 43 >= 50`), pre-existing and lane-owned; the Q41.C1 reason is
   gone (`research/cl1657/live_lane_after.txt`). Compared by reason, not by name.

## 6. Research, graded

| Grade | Source | What it says | Bears on |
|---|---|---|---|
| A | Chromik J et al., *Computational approaches to alleviate alarm fatigue in intensive care medicine: A systematic literature review*, Front Digit Health 4:843747, 2022 — full text of the body, read by CL-1671's research leg (research/R-CL1671-replay-reading.md §6) | *"Classifying alarms by clinical relevance (actionable or non-actionable) is an important next step"* | a SKIPPED that names its wait is classed (not actionable here, waiting on X); an unnamed one cannot be |
| A (argues the other way) | Ancker JS et al., BMC Med Inform Decis Mak 17:36, 2017, doi:10.1186/s12911-017-0430-8 — full text, read by CL-1671's research leg | *"no evidence of an effect of workload per se, or of desensitization over time for a newly deployed alert"* | wording of a quiet state does not move alarm burden either way; the change is about classification, not volume |

## 7. Reconciliation

**Code:** one branch of four in its own file lacks the wording. **Vault/record:** the monitor
contract (every waiting monitor names its input) is pinned by three test files. **Research:** a
state must be classed to be acted on. All three agree; cause: an **unbuilt intent** (the
contract existed, this branch predated or missed it).

## 8. Own measurement

**Measured on this tree, store named:** wt-A11 with `data/tester/telemetry.jsonl` absent,
`AMOS_SUITE_LANE=live`: before (HEAD code) 4 failed, every one on Q41.C1; after, 1 passed,
3 failed on evaluation counts only (`research/cl1657/live_lane_before_head.txt`,
`live_lane_after.txt`).

## 9. Simulation leg

**Simulation leg (planted run):** `tests/test_cl1657_q41_named_skip.py`, 3 nodes: the plant
(absent ledger names its input) RED on HEAD's code, both twins GREEN
(`research/cl1657/plants_on_head.txt`); after, 3 passed. No figure moves; no `mc_` gate owed.

## 10. Break-test

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: none. A settled
ruling re-opened: none. An existing module duplicated: none (the wording is the file's own).

**Agreement:** code, record and research agree; they DISAGREE only on whether the absence is the
fault (G2), and the build fixes the naming while leaving the trigger question open.

## LEFTOVERS

* R4 clause (b), surviving: why the release twin's head side read the ledger absent while its
  base side did not, on one estate copy. Checked this session: `tools/release.py`
  `ARTIFACT_COPY_CAP` applies to `artifacts/` only; `benchmark.make_estate_copy` copies `data/`
  whole from the stores root (`_ignore` drops only `NEVER_COPIED`, `.env*`, `~$*` and intraday
  bars). Not established; the fix makes the outcome right whichever side reads it absent.
