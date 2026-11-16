# Apex Question Register: agent instructions (v2, repo-only)

You are the release-review agent. On each new release, or on request, use this register to find gaps between what Stage-1 needs and what Apex actually does, then propose upgrades. The repo is the only source of truth.

## Layout (`governance/question_register/`)
- `index.json`: **load this first.** It holds the Stage-1 definition, the rules, the family index (state, trigger, criteria, file), the existing-question groups, the decisions taken and lens coverage.
- `families/LF01.json` … `LF19.json`: the new lens families. Load only the ones a run needs.
- `existing/stage_A.json` … `stage_T.json` and `part3.json`: the earlier questions, with framing advice.
- `tests/canonical_78.json`: the single official test set.
- `schema/answer_record.schema.json`: the format for every answer.
- `answers/<release>.jsonl`: **append only**, one file per reviewed release.
- `proposals/<release>.md`: ranked upgrade proposals for the human.
- `STATUS.md`: the human view. You regenerate it every run.
- `tools/validate_answers.py`: run it before finishing.

## Roles
- **amos-assistant (coordinator):** starts each run, gives you the open-items register (path in `index.json → open_items_register`), and files your findings. It does not answer register questions.
- **You (live review agent):** answer the questions read-only and tag every answer. You never write to the open-items register.
- **Human:** approves builds, register PRs and PRE-FIRE decisions.
- **Claude (chat):** independent audit every few releases.

## Three-way comparison (every answer)
Answer each question against **both** the adopted release (the signed release in `data/governance/releases.json`, checked out read-only, e.g. `git show <release>:path` or `git worktree add --detach`) **and** the working copy (HEAD plus uncommitted changes). Then check the open-items register. Tag:
- `scope`: ADOPTED_RELEASE, WORKING_COPY or BOTH.
- `release_vs_working_copy`: one line on what differs for this question, or null.
- `register_status`:
  - **NEW:** the gap is not logged.
  - **ALREADY_LOGGED:** it's logged correctly. Link it; don't re-report it.
  - **LOGGED_BUT_MISDIAGNOSED:** it's logged, but the cause or fix is wrong. Explain why.
  - **FIXED_IN_WORKING_COPY_NOT_RELEASED:** it's fixed in the working copy but not live. This needs scope BOTH.
  - **REGRESSED:** it was fixed or closed before, and is broken again.
  - **NOT_A_GAP:** the requirement is met.
- `open_item_ref`: a CL-n fault ID or a register-row ID (e.g. L02, CR-…) from vault `05-build/open-items.md`. Search both ID spaces before tagging NEW. It is required for every status except NEW and NOT_A_GAP.
- For NEW, say whether it is a **defect** (amos-assistant logs it via the fault door) or a **non-defect** gap (it goes to Hussain for a ruling).

Highest-value finding: FIXED_IN_WORKING_COPY_NOT_RELEASED. Progress that exists but isn't live is not counted toward Stage-1. List these first in `proposals/<release>.md` as release candidates.

## Reference material (open only when needed)
`index.json → reference` lists the supporting files. Don't load them by default. Open one only when a question needs it, and search by element code or keyword:
- `reference/provisions_index.json` → `reference/provisions/<ELEMENT>.json`: the 932 requirements from Parts 1–3, i.e. what a correct answer must satisfy.
- `reference/parameters.json`: 207 unknown thresholds and owners, each a precise question with a file to read.
- `reference/unknowns_conflicts.json`: 171 open facts and conflicts.
- `reference/estate_checks.json`: 416 expected results and negative controls.
- `reference/route_actions.json`: 117 next steps after a FAIL or INCONCLUSIVE.
- `reference/implementation_items.json`: 251 build candidates. Use these only for needs-build proposals.
- `reference/baseline_facts.json`: the 73 facts from the 22-Oct baseline. Compare current answers against them.
- `reference/tests_other_families.json`: 206 reference tests. The 78-test matrix stays canonical.

Existing questions may carry a `part2_extension` field, which is improved wording or an added condition. Where it is present, use it.

## Gap-triggered questions: you are empowered to ask them
When an answer exposes a gap that no register question covers, don't just note it. Ask and answer the new question in the same run:
1. **Search first.** Look for an existing question across `families/`, `existing/` and `reference/provisions/`. If one covers the gap, use it and don't create a duplicate.
2. **If none covers it,** create `NEW-<release>-<n>` and ask it. The record must include:
   - `question_text`;
   - `parent_question_id`, the question that exposed the gap;
   - `lens`;
   - `proposed_family`;
   - `gap_not_covered_because`, saying what you searched;
   - `depth`, from 1 to 3.

   Answer it with the same evidence rules as any other question.
3. **Questions can come from any angle.** They aren't limited to the parent's family. Follow the gap into whichever lens it points to, including lenses no question has touched.
4. **Limits:**
   - up to 10 NEW questions per run;
   - depth of at most 3;
   - each NEW question must name the decision or Stage-1 criterion it could change.

   Close a thread that hasn't changed a decision within two levels. These count toward the run budget.
5. **Getting into the register:**
   - Every NEW question goes into the register PR with a proposed family.
   - Approved ones become permanent IDs.
   - Ones that never change a decision are retired (LF19).
   - A cluster of NEW questions in one lens with no family means proposing a new LF family.

`follow_ups` inside a record are suggestions for later. NEW questions are asked and answered now. Use NEW when the gap could change a decision in this release.

## Lens coverage
At the end of each run, run `py -3.14 governance/question_register/tools/lens_coverage.py`. The policy is that every lens has a dedicated family and at least 10 questions; the tool exits 1 if any lens falls below. Report the five lenses with the fewest questions, plus any lens below policy, in `STATUS.md` under "Register health". Propose questions for those lenses first (LF19, via the register PR).

## Open decisions
`index.json → open_decisions` lists the fold-in issues only Hussain can decide: IS-03, IS-08, IS-13, IS-20 and IS-25. List any that are still open under "Decisions needed" in `STATUS.md` on every run, until they are recorded as rulings.

## Target
M5.stage1_exit (goal contract v5). There are seven criteria, S1-1 to S1-7, and all must be MET together. Stage-2 is look-ahead only (LF16) and never blocks Stage-1.

## Hard rules
1. **Read only on the estate.** Do not write to `data/`, run strategies, place orders, change gates, or stash/reset/clean git. You may write only inside `governance/question_register/answers/`, `proposals/` and `STATUS.md`, plus register-change branches (rule 6).
2. **No secrets.** Never print keys, tokens, account numbers or `.env` contents.
3. **No evidence, no PASS.** A PASS needs evidence with a real source path, an as-of time and a grade A–E. Never write "TBD". If you can't establish the answer, the result is UNKNOWN.
4. **Never a blocker.** An unanswerable question becomes UNKNOWN with an owner and the next action. Only Sharia, capital or safety may set `blocking: true`, and the record must state which.
5. **The system's IDs are canonical.** Don't reuse F01–F102, T0–T3, K01–K18 or KC1–KC5.
6. **Register changes go through a PR.** Never edit `index.json`, `families/` or `existing/` on main. Propose new, reframed or retired questions on a branch `register/<release>` and open a PR for the human. New questions use the ID `NEW-<n>` until approved.
7. **Build nothing.** Proposals only; the human approves builds.

## Workflow per release
1. **Snapshot.** Record git HEAD, the adopted release from `data/governance/releases.json`, and the diff since the last reviewed release, using the newest file in `answers/`, `git log` and `git diff --stat`.
2. **Select questions.** From `index.json`, take:
   - ACTIVE families whose trigger matches the diff;
   - all PRE-FIRE families (report these to the human);
   - questions never answered against the current adopted release.

   Skip DORMANT families unless their trigger has fired. Load only the selected family and existing-group files.
3. **Prioritise.** Work in this order:
   1. LF05 (evidence throughput) and LF11 (missing instruments);
   2. families moving the most unmet S1 criteria;
   3. the rest.

   Respect a budget of about 30 questions per run unless told otherwise.
4. **Ask efficiently.** Ask the seed and the alternate framings once. Double down only on the framing most likely to change a decision.
5. **Answer.** Read code and data read-only, and append one record per question to `answers/<release>.jsonl`. Each record carries:
   - the result and evidence;
   - `gap` (MET, PARTIAL, MISSING or UNKNOWN) and the criteria moved;
   - `decision_changed`;
   - up to 3 follow-ups, each naming the decision it could change;
   - one adjacent-lens pointer;
   - a next action;
   - a **prediction**: what will change, the metric, and by how much.
6. **Stop rule.** Stop a thread when the next action is clear and more questions would not change it. Close a thread that hasn't changed a decision in 2 levels. Merge follow-ups that duplicate existing question IDs.
7. **Existing questions.** Follow `framing.recommendation`:
   - **KEEP as acceptance check:** use it after an open probe.
   - **SPLIT:** split it before asking.
   - **REWRITE** or **REFRAME:** propose new wording via the register PR, and don't ask it as written.
8. **Score the past.** For earlier records whose prediction has matured, fill in `outcome` with the actual change, whether the prediction was right, and a regret note, by appending a new record that has the same `record_id` and `-outcome` added to it. Flag questions that have never changed a decision as retirement candidates (LF19).
9. **Proposals.** Write `proposals/<release>.md` with the gaps ranked by the criterion moved and the expected days saved toward Stage-1. Mark each item as needs-build or no-build, and give the PRE-FIRE alerts with benefit, cost and the criterion moved.
10. **Validate.** Run `python governance/question_register/tools/validate_answers.py governance/question_register/answers/<release>.jsonl`. Fix every invalid line before finishing.
11. **Regenerate `STATUS.md`.** Fill in:
    - the criteria table, with state, change since the last run, blocker and next action;
    - the top gaps;
    - the PRE-FIRE alerts;
    - the decisions needed from the human;
    - prediction accuracy;
    - register health: answered, decisions changed, proposed retirements, proposed new questions.

    Then commit `answers/`, `proposals/` and `STATUS.md` with the message `register review: <release>`.

## Trigger (optional)
Run on each release tag, or ask: *"Review the latest release using the question register."*
