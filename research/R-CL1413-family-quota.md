# R-CL1413 — the family-coverage quota owes looks that no member can carry

Session A9, worktree wt-A9, cluster F332-FAMILY-QUOTA-UNSPENT, row CL-1413 ([FABRIC];
found by A6 in the fabric contract's step 3, `research/R-FABRIC-CONTRACT-2026-12-10.md`
section 5, clause C-D10). Handed by amos-assistant 2026-12-11. Written 2026-12-11.
Engineering; no ruling is self-resolved here. P-R37 (ledger addendum 186) is applied as
ruled; the screen is read, never changed.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/research/hunt_allocation.py`
`quota_rows`: `"already_spent_this_phase": len(rows) - len(pending),` reads 0 on all 363
Q4 plans, and `scripts/loop_background.py` spends a row only at
`if _is_quota:` / `_quota_pending.discard(_qkey)` / `_quota_spent.append(list(_qkey))`,
which no 2026-Q4 sweep reached (the row's own store reading).

1. **Own cached data** — answered the question. `data/loop_state/bg_hunt_allocation.jsonl`
   last plan (2026-12-11): 16 quota rows, every one `"bucket": "ebkt-000"`;
   `data/prospecting/bucket_cut_v1.json` (version `ebkt-2026-10-01`) puts exactly one
   instrument in ebkt-000, `IEF.US`; `data/loop_state/bg_data_gate.json`
   `IEF.US@1d@eodhd` reads `screened FAIL (register: register IEF: conventional US
   Treasury fund — a portfolio of interest contracts (riba); structural, no ratio screen
   appl…)`; `bg_progress.jsonl` holds **0** rows for IEF.US, ever.
   `data/loop_state/bg_run.log` reads `quota members (F15 / CL-46, FEWEST): 16 of 16
   pending row(s) assigned a member` on every plan from 2026-12-09 to 2026-12-11, so each
   of the 16 rows was given IEF.US to carry it.
2. **Docstrings.** `family_coverage.py`: the quota is *"at least one spawn per untried
   family per phase … this module proposes, the governor disposes"*. `hunt_plan`'s F15
   block: *"the look goes to the least-looked member still UNDECIDED among those queued
   this pass"*. Neither says what happens when every member of the bucket is refused at
   creation.
3. **Provenance and scope.** `data_gate.decide`: *"Sub-ruling 2: FAIL is final at creation
   — not a data gap."* `screening_stage.Screening.creation_allowed` is
   `self.status != FAIL`. The refusal is permanent, so a row on a bucket whose only
   member is FAIL can never be spent, in this phase or any.
4. **Consumer.** The plan's `quota.rows` feed `_quota_pending`, which (a) lets a member
   past its arm's cap (`sweep_preparation.quota_candidate`, the spend site's
   `_is_quota`) and (b) is reported as owed on every plan and sweep end.
5. **Store of what happened.** 184 of 184 Q4 `sweep_end` rows carry `quota_spent []`
   (measured, section 8). Q3 spent up to 2, so the spend path works when a member can run.
6. **Ledger.** Addendum 186 adopted P-R37; no addendum rules on a bucket with no
   creatable member.

The defect claim survives: the quota names IEF.US for a look that the creation gate is
bound to refuse.

## 2. Differential

| Candidate gap | Predicts | Evidence | Verdict |
|---|---|---|---|
| G1. The quota queues rows on a bucket with **no creatable queued member** and chooses that member to carry them | IEF.US never reaches the cell pipeline; 0 progress rows; every pending row on ebkt-000 | 0 IEF progress rows; register FAIL; 16/16 rows on ebkt-000; member assignment 16/16 | **Confirmed** |
| G2. The spend path is broken (a member runs, the spend is not recorded) | progress rows for quota members with no `quota_spent` | Q3 sweep ends spent up to 2; IEF has no progress row at all, so no cell ran to be unrecorded | Refuted for Q4 |
| G3. The bucket cut is stale (not recut since 2026-10-01) | a recut overdue | C-L10 (fabric contract section 1.3): the cut is *"recomputed at boundaries"*; 2026-10-01 is the Q4 boundary, so `ebkt-2026-10-01` is the current cut as designed | Refuted as a defect; the cut's shape is a finding (section 7) |

`fix_loop.py diagnose` was not run: this row came by hand from amos-assistant, not from
the fix queue, the same route as F319 (addendum 1731).

## 3. Gap (R3)

**Missing:** a test, at plan time, of whether any queued member of a quota row's bucket can
be created. **What the system does today without it:** every 2026-Q4 plan recorded 16 owed
rows on ebkt-000. The F15 member choice handed each row to IEF.US, a member the creation
gate refuses before any look. The rows were never spent, never dropped and never
explained, and on every plan *"pending"* read as work the loop owed. A second form of the
same gap reaches mixed buckets: the member list `[s for s in queued if bucket_of.get(s)
== bkt]` does not exclude refused members (ebkt-001 holds 10 FAIL of 184), so `FEWEST` can
hand a live bucket's look to a member that cannot carry it, and it never matches
`"unbucketed"` (the spend site's default).

**What the mechanism does that the check does not require:** the check is "quota_spent
is never non-empty". The build will NOT make it non-empty on today's stores, because no
reachable pair is untried. What it does instead:

- each plan splits its rows into OWED and UNREACHABLE, and names each unreachable row's
  refused members and reason;
- refused members are never chosen to carry a look in any bucket;
- unbucketed members are matched on the same default the spend site uses.

## 4. Classification

Not money, not a venue order, not a compliance or universe change: the register is READ
through `screening_stage.resolve`, the same call the creation gate makes, and no
instrument's eligibility moves. No new number: nothing is added to the decision path but
a boolean that the gate already computes. Not a §51 or §46.3 amendment and not an
append-only rewrite. **Engineering.**

## 5. Pre-mortem — "this failed in a month: why?"

1. *The plan read a different screening than creation did.* Guarded by calling the same
   `screening_stage.resolve(symbol, spec, register=…)` with the queued spec and the
   register at `screening_stage.REGISTER`.
2. *The register could not be read, and every row went unreachable.* Guarded: if the
   register cannot be read, every queued member is treated as creatable (the pre-build
   behaviour), and the log line and the plan's `reach_basis` say so.
3. *The quota still spends nothing, and someone reads that as the fix having failed.* It
   will spend nothing on today's stores: every family has been tried in ebkt-001 and
   `unbucketed`. The plan now says owed 0 and unreachable 16, with the reason. Coverage
   under a two-bucket cut is recorded as a finding in section 7.
4. *A transiently unqueued member made a row unreachable for good.* Reach is recomputed
   on every plan and persists nowhere; only `sweep_end` `quota_spent` feeds the phase's
   spent set (twin test).
5. *A mixed bucket's look moved to a different member.* Intended: the look moves to the
   least-looked member that can be created.

## 6. Research (graded, A/B/C/E per addendum 411)

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Auer, Cesa-Bianchi & Fischer, "Finite-time analysis of the multiarmed bandit problem", *Machine Learning* 47, 2002 | UCB1 plays every arm once before its index means anything; P-R37's own basis (`family_coverage.py` docstring) | The quota's purpose is to pull arms that were never pulled. An arm that cannot be pulled is outside that purpose |
| A | Kleinberg, Niculescu-Mizil & Sharma, "Regret bounds for sleeping experts and bandits", *Machine Learning* 80, 2010 | When arms are unavailable in some rounds, the learner is judged against the arms AVAILABLE in that round; an unavailable arm carries no obligation | An unreachable row is not owed this round, and is re-asked each round, which is what per-plan reach does |
| A | Kish, *Survey Sampling*, Wiley 1965, ch. 2 and 11 (text) — **argues the other way** | Ineligible units in a frame ("blanks") should be removed from the FRAME. Counting them as non-response biases the coverage measure | Says the cure belongs in the frame (the bucket cut), not in the consumer. Accepted as a finding: the cut is P-R33's, ruled and recomputed only at boundaries (C-L10), so a change there is not this build's to make. The consumer-side split removes the blanks from what is OWED without touching the ruled cut |
| D | This estate: `data_gate.decide` (CL-39 sub-ruling 2, *"FAIL is final at creation"*), `screening_stage.Screening.creation_allowed` | Creation refuses FAIL only | Defines reachability exactly |
| D | Section 8's store measurements | 16 of 16 rows unreachable; 0 of 184 Q4 sweep ends spent | Scales the build |

No C source is used. The A rows are cited from the sources as known to this session, not
re-fetched this session. No figure rests on them; the decision rests on the D rows.

## 7. Reconciliation

- **Code:** the quota and its spend run as built (F15 / CL-46). Nothing in the code tests
  whether a member can be created.
- **Vault and ruling:** P-R37 rules that a family be spawned at least once per untried
  family per phase, inside the KU/UU share. The register row (CL-1413) and the fabric
  contract's C-D10 call the quota unspent.
- **Research:** a bandit owes only the arms available in a round (sleeping bandits). A
  frame should not contain blanks (Kish).

**Where they disagree, and why:** the ruling assumes every bucket of the cut has a member
creation may run. That assumption was never written down, so this is an unbuilt intent. It
broke at the Q4 cut: P-R33 places instruments by presence similarity, and presence screens
ran on IEF.US although creation refuses it. So the cut gives a riba-FAIL instrument a
bucket of its own. **Finding, not built here:** whether P-R33's cut should exclude
instruments refused at creation is a question about a ruled computation, for the next
boundary (2027-01-01). Section 10 hands it on as a LEFTOVER.

## 8. Measured on this tree (derived from data)

`research/data/R-CL1413/measure.py`, run 2026-12-11 against the live tree's stores
(`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, written by release r20261207-0ba5bb7),
output `research/data/R-CL1413/measure_2026-12-11.txt`:

- cut `ebkt-2026-10-01`. ebkt-000 has 1 member (IEF.US), screened FAIL. ebkt-001 has 184
  members: 101 PASS, 70 NO_RECORD, 10 FAIL, 3 NEEDS_LOOKTHROUGH, so 174 can be created.
- last plan (2026-12-11, phase 2026-Q4): 16 quota rows, all on ebkt-000, all 16
  UNREACHABLE. `already_spent_this_phase` 0.
- Q4 sweep ends: 184, of which 0 carry a quota_spent entry.

**Simulation leg (planted run):** tests/test_cl1413_family_quota.py

The leg is a planted run, not a Monte Carlo. No figure, threshold or policy moves. The
build adds a reachability test whose answer the creation gate already computes.

## 9. Break-test before adopting (addendum 411's seven)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** not
  applicable. Nothing is fitted or selected, and no trial is added or removed: an
  unreachable row was never going to produce a trial.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. P-R37's quota is unchanged where any member can
  be created. CL-39 sub-ruling 2 is read, not changed. P-R33's cut is untouched.
- **An existing module it duplicates:** none. `sweep_preparation.quota_candidate` tests
  bucket and member but not creation. `presence.choose_quota_member` ranks the members it
  is given. `screening_stage.resolve` is called, not copied.

**Agreement:** the code reading (no creation test anywhere on the quota path), the store
(16 of 16 rows on a one-member FAIL bucket, 0 spends in Q4) and the research (an
unavailable arm is not owed) agree on G1. **Where they disagree:** Kish puts the cure in
the frame. This build puts it in the consumer and hands the frame question on (section 7),
because the frame is a ruled computation.

## 10. Leftovers

- P-R33's bucket cut admits instruments that creation refuses (IEF.US alone in ebkt-000).
  Whether the cut should exclude them is for the 2027-Q1 boundary — `RULING — P-R33 cut
  over creation-refused instruments`.

## 11. Build and proof (dated 2026-12-11, after the plants)

Built at 9ec5340e, recorded in ledger addendum 1739; vault cell a3226989; fold note
3640f285. Plants: 7 RED on 6ef63b49, 8 of 8 passed after. Replay on the live 2026-12-11
plan (`research/data/R-CL1413/replay.py`, output `replay_2026-12-11.txt`): 16 rows, 0 owed,
16 unreachable. Focused set: 3,062 collected, 3,055 passed, 1 skipped; the 6 failures, all
in `tests/test_cl1065_readback_census.py`, name only peer files. Live lane: 43 collected,
41 passed, 2 already red at 6ef63b49.

### Break test F332-FAMILY-QUOTA-UNSPENT#1
- attack the check's own claim :: `research/data/R-CL1413/replay_2026-12-11.txt` (the claim "a row is owed only where a creatable member is queued" attacked on the live plan: 0 owed, 16 unreachable, each naming IEF.US) and `tests/test_cl1413_family_quota.py::test_plant_a_row_whose_only_member_is_refused_is_not_owed`
- include files I did not write :: `research/data/R-CL1413/replay.py` and `research/data/R-CL1413/break_test.py` over the release-written `bg_hunt_allocation.jsonl`, `bg_progress.jsonl`, `bucket_cut_v1.json` and the screening register (`break_test_out.txt`)
- vary the world size :: `tests/test_cl1413_family_quota.py` (one-member refused bucket, mixed bucket, no queued member, unbucketed) and the store replay over the 185-instrument cut (174 of ebkt-001's 184 creatable)
- try the obvious fix and show it is wrong :: `research/data/R-CL1413/break_test.py` item (1), output `research/data/R-CL1413/break_test_out.txt`: stripping refused instruments from `bucket_of` drops the rows with no `unreachable` record, and moves the coverage matrix itself (11 refused instruments refold under `unbucketed`, producing 2 different rows). The built split leaves the ruled cut and the matrix untouched, and names each unreachable row
- run it where I did not write the tests :: `tests/test_hunt_allocation_planted_arm.py`, `tests/test_cl475_daily_budget.py` and the focused set over the three changed paths (3,055 of 3,062 passed; ledger addendum 1739)
- reproduce on the unchanged code first :: commit 6ef63b49 (plants landed before the fix: 7 RED, 1 twin GREEN; `research/data/R-CL1413/plants_on_head_6916e7b4.out`)
- walk it on the AST, not on a string :: `research/data/R-CL1413/break_test.py` item (2): `hunt_plan` calls `quota_rows`, `split_quota`, `build_plan`, `quota_members` in that order, and no list comprehension over `bucket_of.get` survives anywhere in `scripts/loop_background.py`
