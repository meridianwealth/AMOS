# R-CL1524 — should a gate run whose fresh seed collapsed into a fixed one FAIL? (F345 / CL-1524, carrier of CL-1004's remaining work; session A13, 2026-12-23)

**Four-step: step 1 of 4**

The question. CL-1004's build (02b1e619, addendum 1467) records `fresh_collapsed` on a gate run whose run day makes the fresh seed equal a fixed one, and changes no verdict. Its LEFTOVERS line: *"whether a fresh_collapsed run should fail — `LIMIT — recorded not failed, and failing it would amend R-24's reading, a question for Hussain through amos-assistant`"*. R-24 (a), addendum 549: *"Every planted-control gate and every detector ... neither direction may regress between runs — and on one fresh seed."* CL-1524 carries that question.

## 1. Step 1 — each option broken ALONE on our stores

Measured on this tree, 2026-12-23. Derived from data: the census over `scripts/mc_*.py` at daf5ad00e, read with `adaptive_apex/governance/r24_seeds.py` (`r24_of_source`, `collision_days`), plus the live stores named below. The script is `research/data/R-CL1524/collision_census.py` and its output `research/data/R-CL1524/collision_census_2026-12-23.txt`.

- **How often a run actually collapses.**
  - The census: **599** R24 declarations, **134** with at least one collision day. By month: 2026-09 19, 2026-10 90, 2026-11 34, 2026-12 17.
  - **17 collision days fall on or after 2026-12-01**, the day CL-1004's annotation shipped. They are spread across 7 gates: `mc_cl106_cited_owners` (12-02), `mc_cl946_batched_close` (12-04), `mc_rcl616_7_stop_switch` (12-04), `mc_r_cl1091_1_census_trigger` (12-05), `mc_cl946_window_batch` (12-07), `mc_cl1348_absent_node` (12-21), and **`mc_f67_rule_forms` on every day from 12-21 to 12-31**. Its fixed list is `[20261221, ..., 20261240]` with a fresh seed of *"the run day as YYYYMMDD"* (A11, a6f10c97, 2026-12-21), so its fresh leg cannot run on any of those eleven days, today included.
  - **The annotation has never fired where it is read.** `fresh_collapsed` appears in no release record under `C:\dev\AdaptiveApex\releases` (the four releases since 2026-12-01, grep), and only three times in `data/governance/` (CL-1004's own handoff and two coordinator events quoting it).
  - So the defect recurs at the moment a gate is WRITTEN, and the run-time record catches it only when a release happens to run on the gate's collision day.

- **O1, keep it record-only (today).**
  - BREAKS: the gate's result still reads as if its fresh leg ran wherever the annotation is not read. Seven gates reproduced the pattern after the annotation shipped, so recording does not stop recurrence. No code reads `fresh_collapsed` to act on it: outside `release_gates.py`, which writes it, the name appears only in comments (`id_registry.py`, `r24_seeds.py`).
  - Not fixable within the option: a record nobody reads carries the same information as no record.

- **O2, FAIL a run carrying `fresh_collapsed`.**
  - BREAKS:
    - **(a) a correct gate goes RED for a scheduling accident.** `mc_f67_rule_forms` would read RED at any release or close run from 12-21 to 12-31 although every leg it did run passed. A RED gate blocks a release (`release_gates`), so a seed-list typo would block the code line for eleven days.
    - **(b) it fails late.** It fires at the release, weeks after the author's session has closed, and the fix (a new seed list) is a commit to a gate that was pre-registered and committed ALONE before its results (FIX_DRILL step 13). Changing it after the results re-opens a pre-registration.
    - **(c) it amends R-24's reading** (addendum 1467's own words), so it is Hussain's.
  - (a) and (b) are not fixed by this option alone.

- **O3, refuse the collision when the declaration is COMMITTED, for gates written after a cutover.**
  - `tools/r24_conformance.py` already reads every R24 literal at the commit route's note and gate admission. `collision_days` already lists the days. The check would refuse a NEW or changed declaration whose collision days include the commit day or any later day.
  - BREAKS:
    - **(a) it says nothing about a replay** of an old gate on a past collision day (`--run-on` a date in 2026-09 to 2026-11): those 134 declarations stay as they are. O1's annotation is still needed for them.
    - **(b) a gate whose fresh seed comes from the CLI** (`--seed-fresh`, `--seed`), handed a value equal to a fixed one, is not a declaration fact. The census cannot see it. That was CL-1004's G2 reason (`research/R-CL1004-fresh-seed-collision.md`, Differential).
    - **(c) it refuses 126 + 8 existing declarations** if applied without a cutover, and the ratchet test refuses that (`tests/test_r24_two_way.py`, R-CL1004 G2). A cutover list is the existing pattern (`tools/r24_conformance.py` `load_cutover`).
  - (a) and (b) are covered by keeping O1. (c) is fixed by the cutover.
  - Addendum 1467 named this as a LIMIT with its own trigger: *"a commit-time warning for a fixed seed equal to the writing day — `LIMIT — not built here, a future row if the record shows recurrences`"*. **The record now shows recurrences** (17 days across 7 gates since 2026-12-01).

- **O4, the runner substitutes a fresh seed that is not fixed.**
  - BREAKS: `release_gates.run_gates` hands each gate `--run-on`, and each gate derives its own fresh seed from it. The flag differs from gate to gate (`--seed`, `--seed-fresh`, the run day, an ordinal), so the runner cannot substitute one without knowing each gate's CLI. The census reads three spellings of the fresh leg, and a fourth would be silently missed. **Dropped.**

Steps 2 to 4 (graded sources from full text, the refined recommendation, a pre-registration and a gate) follow in their own commits.
