# R-CL1524 — should a gate run whose fresh seed collapsed into a fixed one FAIL? (F345 / CL-1524, carrier of CL-1004's remaining work; session A13, 2026-12-23)

**Four-step: step 4 of 4**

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

## 2. Step 2 — sources, quoted from full text

Read in full in this session by a read-only research leg (2026-12-23; rule 1833: no abstracts). Quotes came through a fetch tool that can cut long sentences, so a quote ending mid-sentence is the start of that sentence. The R1/V1 refetch runs on this note before it is presented.

| Grade | Source | Verbatim, scope | Bears on |
|---|---|---|---|
| A | Henderson et al., "Deep Reinforcement Learning that Matters", AAAI 2018, https://arxiv.org/html/1709.06560v3 | "the variance between runs is enough to create statistically different distributions just from varying random seeds." Deep RL on MuJoCo; 10 runs split into two groups of 5 seeds | Why the fresh leg matters: a result can hold on its seeds and not beyond them. Silent loss of the fresh leg is a real loss, not a formality |
| A | Agarwal et al., "Deep Reinforcement Learning at the Edge of the Statistical Precipice", https://arxiv.org/html/2108.13264 (read to character 100,000 of 118,497) | "This shows that there is a fairly large potential for drawing erroneous conclusions based on point estimates alone." Atari 100k, runs resampled at N = 3 to 20 | Same: few seeds mislead. Grade A rests on the NeurIPS 2021 venue, which the fetched page did not state |
| B | Picard, "torch.manual_seed(3407) is all you need", https://arxiv.org/html/2109.08203 (an academic's own measurement, self-published, selling nothing) | "I am inclined to believe that many results are overstated due to implicit seed selection." CIFAR-10 and ImageNet; the sentence is the author's belief, not a measurement | Shapes only: implicit seed selection is the risk R-24's fresh seed exists for |
| C | Center for Open Science, "Preregistration", https://www.cos.io/initiatives/prereg (COS runs the registry it promotes) | "What is not okay is updating the registration after results of the initial analyses are known to shift the analyses," and "it is important to transparently disclose any changes from the proposed plan." Human-subjects research | Against O2's repair route: O2's fix is to edit a gate's seed list after its results, which must at least be disclosed as a deviation. Not leaned on (C) |
| B/C | Error Prone (Google), "Criteria for new checks", https://errorprone.info/docs/criteria (Google's own tool spec, free; the 90% is a design target) | "False positives in `Severity.ERROR` checks on idiomatic code are high priority because they break builds." and "Developers should feel that we are pointing out an actual issue at least 90% of the time." | O3: a refusing check at write time is acceptable only where it is almost never wrong. A collision is a fact computed from the declaration, so this one cannot be wrong on its own terms |
| B | Lian et al., "Configuration Validation with Large Language Models", https://arxiv.org/html/2310.09690 (authors' own measurement, selling nothing). **ARGUES THE OTHER WAY** | "Ctest can detect a broader range of misconfigurations such as the environment-related issues that Ciri cannot." and "several injected misconfigurations silently fell back to default values and passed the test". Open-source system configurations | Against O3 ALONE: a write-time check misses what depends on the run environment. Our CLI-handed `--seed-fresh` collision is that kind (step 1, O3 break (b)), which is why O1's run-time record stays beside O3 |
| B | Kószó et al., "A Large-Scale Collection Of (Non-)Actionable Static Code Analysis Reports", https://arxiv.org/html/2511.10323v1 (self-published dataset, selling nothing). **ARGUES THE OTHER WAY on warnings** | alert fatigue is "a phenomenon where developers become desensitized to warnings, potentially overlooking critical issues." Open-source Java; 86.52% of warnings non-actionable on their data | Against annotation only (O1), and against an O3 that WARNS rather than refuses: a signal nobody must act on gets ignored, which step 1 measured (17 collision days across 7 gates after the annotation shipped) |
| C | Shore, "Fail Fast", https://www.jamesshore.com/v2/blog/2004/fail-fast (Shore sells agile consulting) | "'Fail Fast' means writing your software to fail immediately and visibly when an error occurs." | Both O2 and O3 over silent loss. Not leaned on (C) |

NOT USED (full text not readable this session; ask amos-assistant for a text copy if needed): Xu et al., "Early Detection of Configuration Errors to Reduce Failure Damage", OSDI 2016 (PDF unreadable; the most direct source on catching errors early versus at run time); Sadowski et al., "Lessons from Building Static Analysis Tools at Google", CACM 2018 (403); Nosek et al., "The preregistration revolution", PNAS 2018 (403/CAPTCHA); Willroth and Atherton, AMPPS 2024 (403; seen only second-hand in an APS Observer write-up, which is also not used); Shore's IEEE Software column (PDF unreadable); Imtiaz et al., ISSRE 2019 (search results only).

No source measures how often a date-like fixed seed collides with a run-day fresh seed. That figure is our own census (step 1, grade D).

## 3. Step 3 — options refined, and the recommendation

**Recommendation: do not FAIL a collapsed run (R-24's reading stays as it is). Build O3, a commit-time refusal of a colliding seed declaration for gates written from the cutover on, and keep O1's run-time record beside it.**

Reasons, on the step-1 measurements and the step-2 sources:
- **O2 is dropped.** It fails late, on a correct gate, for eleven days in `mc_f67`'s case. Its fix is an edit to a gate after its results, which the pre-registration discipline treats as a deviation to disclose, not a routine repair (COS, step 2, grade C, shaping only). It also amends R-24's reading.
- **O1 alone is dropped.** The record shipped on 2026-12-01 and seven gates repeated the pattern after it. A signal nobody must act on is ignored, and alert fatigue is measured (Kószó et al., step 2, B).
- **O3 catches the defect when the author is still in the session**, on a fact computed from the declaration: `r24_seeds.collision_days`, already built and tested. It cannot be wrong on its own terms, which is the bar a refusing check needs (Error Prone, step 2).
- **O1 stays** for what O3 cannot see. A run-environment collision, such as a `--seed-fresh` value handed at the CLI or a replay of an old gate on a past day, is caught only at run time (Lian et al., step 2, B, the source arguing the other way).

Refinements:
1. **The cutover is the declarations at the build commit.** The 134 existing declarations with a collision day are grandfathered by `load_cutover`'s existing pattern, and the ratchet test is not edited. A new or CHANGED declaration is checked.
2. **What refuses: a collision day on or after the commit day.** A collision day before the commit day can only be a replay, and O1 records it.
3. **`mc_f67_rule_forms` is NOT edited by this build.** It was pre-registered and committed alone before its results (A11, d11b17df / a6f10c97). Changing its seeds now would be a deviation, and that is A11's call with disclosure. It is reported to amos-assistant as a named collision on 2026-12-23 to 12-31, so any result it records in that window is read with its `fresh_collapsed` flag.
4. **No new number.** The check reads the declaration and the commit date only.

What this does NOT decide: whether R-24 should be read so that a collapsed run fails. Recommended: no. That reading stays Hussain's, and the build above changes no verdict, so it does not need that reading.

## 4. Step 4 — pre-registration (committed before any gate code)

The gate is `scripts/mc_cl1524_collision_guard.py`, committed ALONE after this section and before its results. It replays the recommended guard over the repository's own history and changes nothing.

The candidate guard is `refuse(decl, commit_day) = [d for d in r24_seeds.collision_days(decl) if d >= commit_day]`, non-empty meaning refuse. It lives in the gate only and is not the build.

- **History replayed:** for every `scripts/mc_*.py` at HEAD, each commit that touched it (`git log --format=%H %ad --date=short`). Read at that commit with `git show`, its R24 is parsed by `r24_seeds.r24_of_source`, and the guard is applied with that commit's date as `commit_day`.
- **P1 (plant, the defect):** `mc_f67_rule_forms.py` at a6f10c97 (2026-12-21) is REFUSED, naming 2026-12-21 to 2026-12-31.
- **P2 (plant):** a synthetic declaration with fixed `[20270105]`, fresh "the run day as YYYYMMDD", committed 2027-01-01, is REFUSED.
- **T1 (twin):** fixed `[1459, 14591]`, fresh "the run day as YYYYMMDD", is ADMITTED on any day.
- **T2 (twin, the replay):** fixed `[20261001]`, same fresh, committed 2026-12-23, is ADMITTED: its only collision day is in the past, which O1 records.
- **K1 (catch):** each of the 7 gates step 1 named with a collision day on or after 2026-12-01 is refused at the commit that wrote its colliding seeds. Count reported, gates named. PASS when 7 of 7.
- **K2 (false refusals):** every refusal the replay makes names a collision day that `collision_on(decl, day)` confirms for that day. PASS when every refusal confirms (zero tolerance: the guard must never refuse a declaration that cannot collide).
- **K3 (reach, reported, not failed):** across the whole history, the number of gate commits the guard would have refused, and the share of the 134 colliding declarations it would have caught at writing time. This decides nothing: the cutover grandfathers them.
- **Seeds:** the replay is deterministic. A bootstrap over the refused commits reports K3's share with a 95% interval on fixed seeds 1524 and 15241 and one fresh `--seed`, and decides nothing.
- **Materiality:** K1 or K2 failing on any one gate sends the recommendation back to step 3.

## 5. Results (gate 4b33f928, pre-registration e909d204)

**Simulation leg:** scripts/mc_cl1524_collision_guard.py

`py -3.14 scripts/mc_cl1524_collision_guard.py --seed 23122026` gave **VERDICT GREEN**. Record: `artifacts/mc_cl1524_collision_guard/run_2026-12-23.json`. Derived from data: every commit of every `scripts/mc_*.py` in this repository's history.

- **Plants and twins:**
  - P1 REFUSED: `mc_f67_rule_forms` at a6f10c97, collision days 2026-12-21 to 12-31.
  - P2 REFUSED.
  - T1 admitted on every day tried.
  - T2 (a past collision only) admitted.
- **K1 PASS, 7 of 7:** each gate with a collision day on or after 2026-12-01 is refused at the commit that wrote its seeds: `mc_cl106_cited_owners`, `mc_cl1348_absent_node`, `mc_cl946_batched_close`, `mc_cl946_window_batch`, `mc_f67_rule_forms`, `mc_r_cl1091_1_census_trigger` and `mc_rcl616_7_stop_switch`.
- **K2 PASS:** zero false refusals. Every refusal names a day `collision_on` confirms.
- **K3, reach (decides nothing):** 619 new or changed declarations replayed and 111 refused. ~~Of the 142 declarations that ever carried a collision day, **0.782** would have been caught at writing; bootstrap 95% 0.711 to 0.852 on every seed.~~ *(Corrected 2026-12-23, same session, by tools/verify_claims.py's WRONG verdict against the record:)* Of the 142 gates whose declaration ever carried a collision day, **0.782** (111) would have been caught at writing; bootstrap 95% 0.718 to 0.845 on seed 1524, and 0.711 to 0.852 on seed 15241 and on the fresh seed 23122026. The other 31 collide only on days before their commit, which only a replay reaches, and O1's record covers them.

**What the results add.** Most collisions are made at writing: in 78% of the gates that ever carried one, the colliding day was the writing day or after it. So a commit-time refusal removes most of the defect where it is made, and the run-time record is left with the replays. The recommendation stands as written in step 3.

**Agreement:** the three legs agree. The code: `collision_days` already computes the fact and `r24_conformance` already reads every declaration at the commit route. The record: addendum 1467's own LIMIT named a commit-time check "if the record shows recurrences", and step 1 measured 17. The research: refuse where the check cannot be wrong, and keep a run-time check for what depends on the run environment. They disagree on nothing the build decides. The one open question, whether R-24 should FAIL a collapsed run, is recommended NO and stays Hussain's; the build needs no answer to it.

**READY state:** read by `tools/ask_readiness.py` on this note at its results commit.

*Dated note, 2026-12-23 (session A6, F236 / CL-1524, appended; the note above is A13's and is unchanged):* the ruling ask this note's step 3 answers is **R-CL1524-1**: should a gate run whose fresh seed collapsed into a fixed one FAIL? Recommended NO. Its recommendation (O3 beside O1) was built PROVISIONAL at 021155402 under ledger addendum 1939; the ask goes to Hussain through amos-assistant.
