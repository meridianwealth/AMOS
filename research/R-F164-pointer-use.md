# R-F164-pointer-use: which of CLAUDE.md's pointer rows are actually used

*F164 / CL-679, session A7, worktree wt-A7. Step (1) of Hussain's direction (ledger note
6f7f115b, "yes for the pointer usage measurement"). Research only: nothing in CLAUDE.md is
changed by this note. Sections 1 to 3 were written BEFORE the scan below was run; section 4 onward
records what it found.*

## 1. Question

For each pointer row in CLAUDE.md, how many sessions and how many calendar days opened, ran or
searched what that row names, since the row was written? Hussain's tiering: a pointer **used often
stays in CLAUDE.md**; **sometimes or never moves behind the lookup skill**; **nothing is deleted**.

## 2. Population

- **Pointer rows:** every data row of a table whose header line is
  `| Question | Where the answer lives |`, in CLAUDE.md at the build's base (b7a988a3 and later
  synced heads; the count is printed by the extractor). Measured: **143 rows in 107 tables**. The
  brief's "128" was not reproduced by this rule; the row count is the extractor's, stated with its
  rule. Dated notes that carry no table (the Cost-section additions, the struck notes) are not
  pointer rows and are not tiered here; they belong to the core rewrite (step 3).
- **What a row names (its artefacts):** every token inside a backticked span of the row that
  contains a slash or ends in a code or data suffix (`.py .md .json .jsonl .yaml .yml .txt .js .csv
  .ps1`). A row naming no such token is tiered on hand-listed distinctive terms, each stated in
  section 4, or reads UNMEASURABLE.
- **Specific vs broad artefacts:** a token with a file suffix is SPECIFIC; a bare directory
  (`data/health`, `artifacts/`) is BROAD. A row is matched on its specific artefacts when it has
  any, otherwise on its broad ones, so a bare `data/` cannot make every row look used.
- **Transcripts:** every `*.jsonl` under the project's transcript folder, top-level sessions and
  their subagent files (a subagent's use counts for its parent session).
- **A use:** a `tool_use` input of Read, Grep, Glob, Bash, PowerShell, Skill or NotebookEdit whose
  text (backslashes read as slashes) contains the artefact. Edit and Write are counted separately
  and do NOT make a use: a build editing a module is not a session finding where it lives. Agent
  and SendMessage prompts are mentions, not uses, and are excluded.
- **Since the row existed:** only uses dated on or after the row's own date count. The date is the
  nearest preceding `*Dated addition, YYYY-MM-DD` / `*Dated note, ...` / `*Dated correction, ...`
  line; the opening map table is dated 2026-08-05 (the restructure note). A use before a pointer
  existed is the artefact being built, not the pointer being followed.

## 3. Tiers, fixed a priori

- **Active days** for a row: calendar days (UTC) on or after its date on which any session made at
  least one counted tool call.
- **OFTEN:** used on at least **25%** of its active days. Chosen a priori: one working day in four
  is "a regular part of the work", and the threshold is printed with the full distribution so its
  sensitivity is visible. **SOMETIMES:** used on at least one day but under 25%. **NEVER:** no use.
- Reported for both all sessions and **interactive** sessions only (the bot's one-off read-only
  asks, entrypoint not the interactive CLI, are reported separately because they read files for
  Hussain's questions, not to find where things live).
- **Rare-but-vital override:** a row any rule in the core cites as its tool (R4's
  `scripts/check_claim.py`, `tools/capability_inventory.py`, `tools/id_namespace.py`; the mandatory
  `tools/sectiongraph.py`) stays in CLAUDE.md whatever it measures. This is named here, before the
  measurement, so it cannot be fitted to it.

## 3a. Amendment 1, made on a sample BEFORE the full run

A 21-file sample (the newest busy sessions, 2026-11-09 to 11) read 74 of 143 rows OFTEN, and the
terms that fired were shared files: `adaptive_apex/alerts/rules.py` (7 rows), `MILESTONE_LEDGER.md`
(5), `scripts/daemon_manager.py`, `tools/release.py`, `tools/safe_commit.py`. Touching the ledger is
not evidence that a session followed the one row out of five that names it. **Amended rule:** an
artefact named by **3 or more** pointer rows is a HUB and is not evidence for any one row; a row is
matched on its non-hub specific artefacts, and a row whose specific artefacts are all hubs is
matched on them and labelled `hub-only`. The threshold 3 is a priori (two rows sharing a file is a
pair; three is a hub). No full-window result existed when this was written. The sample's remaining
OFTEN reads are expected: on three active days a single use is a third of them.

**Two extractor corrections, also on the sample, also before the full result:** (i) a vault folder
written with a trailing slash (`01-architecture/`, map rows 34-36) was stripped before the slash
test and read as no artefact; the slash is now tested first. (ii) The three rows naming no artefact
are matched on hand-listed terms, which are exactly: line 54 (edge) `G6-2`; line 420 (may the
checker fix things) `H38a`; line 1104 (a self-resolved provisional) `Addendum 718`. Line 41 (does
the suite pass) is matched on `pytest tests/`. A first full run started before (i) and (ii) was
superseded by the corrected one and is not reported.

## Limits, stated before the result

- A use of an artefact is not proof the POINTER was followed: a session may know the path already,
  or reach it through a grep. Topic use is not proof the pointer helped.
- A rare question can be vital (the kill switch, the backup), so a NEVER row moves behind the skill
  and is never deleted; the long window is the whole transcript store, not a recent week.
- Transcripts older than the store are gone; the window's first day is printed.

## 4. Result of the pre-registered measure (full store, 2026-11-12)

Run: `scripts/measure_pointer_use.py` over the project's transcript folder, after amendment 1 and
the two extractor corrections. Counts only; no transcript text is kept.

- **Store:** 5,710 files (5,500 sessions: **184 interactive** `cli`, **5,316** `sdk-cli` one-off
  runs), 0 unreadable records. **Window 2026-10-03 to 2026-11-12, 39 active days.** The brief's
  "back to August" is not what the store holds: the earlier transcripts are gone.
- **Tiers (all sessions):** OFTEN 105, SOMETIMES 34, NEVER 4, UNMEASURABLE 0. Interactive only:
  OFTEN 110, SOMETIMES 29, NEVER 4. Share deciles (all): 0, .128, .179, .286, .333, .429, .483,
  .564, .645, .714, 1.0. Rows at share >= .10 / .15 / .25 / .35: 132 / 118 / 105 / 84.
- **NEVER:** line 44 (which milestone ports which reference file), 417 (what governs the health
  checker; v8, superseded twice), 564 (how many registry parts the health estate measures), 646
  (what the page says; the walker lives in the charter repository, outside this tree's paths).

## 5. Why this result cannot tier the pointers (its own stated limits, measured)

1. **Recency.** A row's denominator is its own active days, so a new row has few: every row with
   10 or fewer active days reads OFTEN (12 of 12), 22 of 25 with 11-25, and 71 of 106 older rows.
   The share falls with age, which is the signature of the window, not of need.
2. **Building, not looking up.** The rows name the modules the work is ON. In 74 of 139 used rows,
   the sessions that EDITED the row's artefact are at least half the sessions that used it (median
   16 use sessions against 8 edit sessions). A session building `close_queue.py` reads it; that is
   not a session finding where close results live.
3. **One extractor miss found here:** line 41 matched the bare directory `tests` (from
   `python -m pytest tests/ -q`) rather than its hand term; it reads OFTEN on any test run.

**Finding (R3's "where a build does not move the verdict, that is the finding"):** artefact use
measures work on a module, and on this store it cannot separate a pointer someone follows from a
module someone builds. Under the pre-registered rule 105 rows would stay, which would undo most of
the restructure's saving on evidence that does not bear on the question. The rule is NOT refitted
here after seeing the result; the choice of a discriminating measure goes to amos-assistant.

## 6. What would discriminate (proposed, not run)

- **(a) Lookup without building:** count only Read, Grep and Glob uses by sessions that never
  edited the row's artefact, on days after the row existed, with every row's denominator fixed to
  the same window (the last 28 active days) so recency cannot move it.
- **(b) The replay** of the real "where is X?" questions (Hussain's step 4) is the direct test of
  need: a pointer the skill answers from the pointer file costs a lookup, not a miss.
- **(c) Default from the direction:** every pointer table moves verbatim behind the skill (nothing
  deleted), the four rule-cited tools stay in the core, and (b) is the guard.

## 7. Measure 2, pre-registered here BEFORE it was run (chosen after section 4's result, and said so)

Because it was chosen after measure 1's result was seen, measure 2 is held to a fixed, simple rule
written before its own run, and both results are reported whichever way they go.

- **Window:** the last **28 active days** of the store (one fixed window for every row).
- **A lookup:** a Read, Grep, Glob, Bash, PowerShell, Skill or NotebookEdit use (as in section 2)
  by a session that **never edited or wrote** any of the row's matched artefacts anywhere in the
  store, on a day inside the window and on or after the row's date.
- **OFTEN-2:** lookups on at least **7** distinct days of the window (one in four, the same a priori
  share as measure 1, now a count over a fixed window so a young row is not inflated). A young row
  must reach the same 7 days. **SOMETIMES-2:** 1 to 6 days. **NEVER-2:** none.
- Line 41's matched term is corrected to `pytest tests/` (section 5 item 3) for measure 2.
- The rule-cited tools of section 3 stay in the core whatever either measure reads.

## 8. Result of measure 2 (full store, window 2026-10-16 to 2026-11-12, 28 active days)

- **OFTEN-2 63** (including the four rule-cited tools' rows), **SOMETIMES-2 71**, **NEVER-2 9**.
- Lookup-day distribution (days: rows): 0:9, 1:6, 2:6, 3:18, 4:15, 5:13, 6:13, **7:9**, 8:6, 9:3,
  10:3, 11:8, 12:5, 13:7, 14:5, 15:9, 16:3, 18:2, 19:3. Sensitivity of the a priori 7: at 10 days
  45 rows would stay; at 5 days, 89. The line falls in the densest part of the distribution, so
  the count of rows kept is a choice of threshold more than a property of the data.
- What stays under measure 2: the opening map (blocking items, architecture, decisions, defects,
  the ledger questions, the suite, the inventory, the library backtest) and the working
  machinery a session uses daily: the register and its order, the fault door, the commit route,
  the claim, the drill, the rulings tickets, the release and worktree flow, the vault resolver, the
  git isolation, the live-store rules. Many cost and series rows stay too, on 7 to 13 days, which
  is where measure 2 still cannot separate a lookup from a read made while working nearby.

## 9. Reconciliation and recommendation (for amos-assistant to present)

- **Code:** the rows' artefacts are in daily use; measure 1 cannot tell building from finding.
- **Vault (the direction):** used often stays, the rest moves behind the skill, nothing deleted.
- **Research note (R-CLAUDE-MD-COMPRESSION section 5):** moving the tables is where nearly all the
  saving is; ~63 full rows kept in the core gives back roughly half of it.
- **Recommendation:** every pointer table moves VERBATIM to the append-only pointer file behind the
  lookup skill; the core keeps a **one-line index** of the measure-2 OFTEN rows (the question and
  its first tool or module, structured style), so the often-used pointers stay in view at about a
  tenth of their size, and the full row is one lookup away. The four rule-cited tools stay in the
  rules themselves. The step-4 replay of this week's real "where is X?" questions is the guard
  against a row that should have stayed.

## 10. The replay of real "where is X?" questions, pre-registered BEFORE extraction

Hussain's step 4: replay this week's real pointer questions through the lookup.

- **Window:** records dated 2026-11-05 to 2026-11-12 inclusive (this week and the day before it).
- **A question:** a USER-role text message (not a tool result) or a queued prompt (the phone
  bot's asks) whose text matches, case-insensitive,
  `\bwhere (is|are|does|do|did|can|should)\b|\bwhich (file|tool|script|module|record|store)\b|\bhow do (i|we) (find|run|log|commit|claim|close|submit)\b`.
  Duplicates (same text) count once. The question text is NOT copied into any committed file;
  only the count, the verdict and a one-line paraphrase are recorded.
- **Ground truth, mechanical first:** the artefacts the asking session Read, ran or searched in
  its next 15 tool calls after the question. **ANSWERED** if a top-5 row (or a note served with
  it) names one of them. **NOT A POINTER QUESTION** if those calls name no artefact that any
  pointer row names (the question was about something the pointers never covered).
  **MISSED** otherwise.
- **Criterion:** the lookup is fit to replace in-context tables if it ANSWERS at least **80%** of
  the pointer questions (a priori: the threshold at which one miss in five is caught by the
  standing fallback, the inventory plus a Glob, which the tool prints on a miss). Every MISSED
  question is listed with its reason.
- **Against the baseline:** the same questions are scored against CLAUDE.md as it is (a row
  present anywhere in context counts as answered), so the replay states what the move costs.

## 11. Replay result, as registered, and why it does not decide the question

- **As registered:** 13 distinct question texts in the week; 1 NOT A POINTER QUESTION; of 12
  pointer questions **6 ANSWERED, 6 MISSED: 50%, under the 80% criterion. FAIL.**
- **Every miss, read:** the 6 misses are 3 texts, each recorded twice (a session and a copy).
  Two are THIS build's own brief and its own report, which QUOTE the phrase "where does X live?"; their
  "ground truth" was the building session's next calls (the ledger, the commit route, the claim).
  The third asks where a session's own research note is, which no pointer row covers. None is a
  session looking for where a mechanism lives. The extraction rule caught quoted text, and the
  next-15-calls ground truth credited whatever the session did next.
- **Not corrected here.** Removing those misses after seeing them would fit the replay to its
  result. The finding is that a mechanical extraction from one week of transcripts yields too few
  real pointer questions (at most 6, all answered) to test an 80% criterion. The replay needs a
  curated question set (the assistant's record of the week's real questions, or questions written
  from the pointer rows' own subjects before the run), registered before it is scored.

## 12. Replay 2, three sources, pre-registered BEFORE any of them was run

Proposed by amos-assistant after section 11. Each source is reported separately. Every source is
scored against CLAUDE.md as it stands at the run (its 143 rows and 140 dated notes), top 5 rows
with their served notes.

**Exclusion rule, fixed now:** a session is dropped from sources 1 and 2 if any of its records
runs this build's own tools (`scripts/measure_pointer_use.py`, `tools/where.py`) or contains the
text `F164` or `CLAUDE-MD-RESTRUCTURE`. That removes this build's brief, reports and runs by a
mechanical rule, not by reading them.

**Source 1, the inventory lookups.** Every `capability_inventory.py ... --check <term>` call
dated 2026-10-03 to 2026-11-12. The query is the term. The target is the set of pointer-row
artefacts (file-suffixed) that the same session Read or ran in its next 15 tool calls AND had not
edited or written earlier in that session. No such artefact: NOT A POINTER LOOKUP, counted and
excluded. ANSWERED if a returned row or served note names a target.

**Source 2, a first search that ends in a read.** In each session, the FIRST Grep or Glob whose
input does not itself contain a pointer-row artefact path, followed within its next 10 tool calls
by a Read or run of a pointer-row artefact the session had not edited or written earlier. The
query is the Grep pattern (or the Glob pattern) plus the Grep path's last component; the target is
that artefact. One per session at most. ANSWERED as in source 1.

**Source 3, forty questions written from the rows' subjects before the run.** Phrased the way a
session would ask, NOT in the row's own words. Each question's gold is one artefact; ANSWERED if a
returned row or served note names it. The list is in section 12a, committed with this note before
the run.

**Bar:** at least **80%** ANSWERED per source (a priori, as in section 10). A source with fewer
than 20 scored lookups is reported and not judged against the bar.

### 12a. Source 3's forty questions (question -> gold artefact)

1. how do I log a new defect I found -> tools/log_fault.py
2. which tool tells me what rows I can start now -> tools/register.py
3. what order should I work the register in -> tools/register_order.py
4. how do I commit without reverting a peer -> tools/safe_commit.py
5. how do I lock the files I am editing -> tools/fold_claim.py
6. how do I submit my cluster close -> tools/close_queue.py
7. how do I make or remove a git worktree for a session -> tools/worktree.py
8. which tests does my change need to run -> tools/suite_time.py
9. is a loop process alive and who pages when it dies -> scripts/daemon_manager.py
10. what does the kill switch do when its file is gone -> adaptive_apex/runtime/kill_switch.py
11. where is the single source of trading fees -> adaptive_apex/execution/cost_registry.py
12. how do I preview a broker commission without trading -> scripts/ibkr_cost_preview.py
13. what did Hussain rule from his phone that is not in the ledger -> tools/rulings_tickets.py
14. how are alerts sent to the phone -> scripts/loop_alerts.py
15. which code version do the background loops run and how do I ship a change -> adaptive_apex/governance/release.py
16. who may adopt a release and on what authority -> adaptive_apex/governance/adopt_authority.py
17. which commit is safe to promote -> tools/promote.py
18. where is the vault path resolved -> adaptive_apex/governance/vault_path.py
19. how should a test run git safely -> adaptive_apex/governance/git_env.py
20. may a test write into data -> adaptive_apex/governance/suite_store_guard.py
21. which interpreter and package versions does a release pin -> adaptive_apex/governance/environment.py
22. is the estate backed up off this disk -> adaptive_apex/governance/backup.py
23. how is a cache csv and its sidecar written atomically -> adaptive_apex/data_vendors/market_data.py
24. which cached file does the adjusted series come from -> adaptive_apex/series/adjusted_source.py
25. has the vendor restated a series I judged on -> adaptive_apex/series/fingerprint.py
26. which clock is a daily file on -> adaptive_apex/series/series_clock.py
27. are the daily and hourly files the same instrument -> adaptive_apex/series/sibling_identity.py
28. what does creation charge a cell in costs -> adaptive_apex/research/cell_cost.py
29. how many trials is a score deflated against -> adaptive_apex/research/pool_deflation.py
30. what price does the creation judge fill a decision at -> adaptive_apex/research/fill_convention.py
31. how long from bar close to fill do we take -> adaptive_apex/runtime/execution_delay.py
32. what does the bot do if an order answer is lost -> adaptive_apex/runtime/submit_resolution.py
33. does a regime forecast beat its baseline -> adaptive_apex/runtime/regime_forecast.py
34. what is the cross asset panel and who builds it -> adaptive_apex/runtime/cross_asset_panel.py
35. why did a strategy fail the minimum track record test -> adaptive_apex/research/sufficiency_attribution.py
36. what is a strategy's sizing from its evidence -> adaptive_apex/testing/evidence_sizing.py
37. how far is the current milestone along -> scripts/score_milestone.py
38. why is something frozen right now -> adaptive_apex/health/freeze_board.py
39. how does a register row's done close a health work order -> adaptive_apex/health/order_retirement.py
40. which data gate check is allowed to refuse a series -> config/data_gate_checks.yaml

## 13. Replay 2 result, as registered (run after d198b251, which fixed the forty questions)

| Source | Scored | ANSWERED | Share | Bar 80% |
|---|---|---|---|---|
| 1 inventory lookups (18 more NOT A POINTER LOOKUP) | 219 | 37 | 16.9% | FAIL |
| 2 first search ending in a read | 44 | 10 | 22.7% | FAIL |
| 3 forty written questions | 40 | 38 | 95.0% | PASS |

9 sessions were dropped by the exclusion rule.

**What the misses are, read (the verdicts above stand as registered):**
- **Source 1's queries are mostly CODE searches**, not "where does a mechanism live": shell loop
  variables (`$t`, `$k`: a session looping `--check` over a list), symbol names
  (`journaled_judge`, `session_start`), single words (`vintage`, `pinned`). Its targets are what the
  session read next, most often the ledger (40) and the register (37), which every session reads.
  The mechanical ground truth credits the wrong file in most of them.
- **Source 2's queries are regex alternations over identifiers** (`t1_state|T1_STATE`,
  `is_weekly_boundary|heavy_day`): sessions searching code for a symbol, which the pointer rows
  were never written to answer and which Grep already answers.
- **Source 3's two misses are vocabulary**: "lock the files I am editing" (the row says "claim")
  and "single source of trading fees" (the row says "cost"). Not corrected after the run.

**Finding.** Sessions' real lookups in the transcript store are code searches, and the pointer
rows do not serve them, in or out of context: the in-context tables were present for every one of
those sessions, and the sessions searched anyway. When a session asks a pointer-shaped question
(source 3), the lookup returns the right row 95% of the time. So moving the tables behind the
lookup loses little that the tables were demonstrably giving, and the core's one-line index
(section 9) covers the vocabulary misses for the most-used rows. This is evidence for the move,
not against it; it is NOT evidence that the pointers help.

## 14. The larger reader test, pre-registered BEFORE it was run

Hussain's step 4: Haiku and Sonnet, repeated runs, more hard-case questions.

- **Versions.** **A** = CLAUDE.md as it stands (what every session loads now). **B** = the core
  draft built by `research/F164-drafts/build_core.py` from that CLAUDE.md, followed by a
  `LOOKUP RESULTS` section holding `tools/where.py`'s output (top 3, run against the draft pointer
  file) for each question tagged `pointer` below, computed mechanically before the run. That
  stands in for a session asking the skill.
- **Readers.** `claude -p` launched from an empty scratch folder (no CLAUDE.md is reachable, so a
  reader of B cannot see A), `--model haiku` and `--model sonnet`, **3 runs each per version**:
  12 runs. Each run receives one document and all 50 questions on stdin and answers in numbered
  lines, from the document only.
- **Questions.** The assistant's 30 (`cmp/qs.py`; 13-23 Cost, 24-29 pointer rows, 30 a dated
  correction; 24-30 tagged `pointer`) and 20 new hard cases on the core's rules:
  31 May a session run `git stash --all` in this tree? key `\b(no|never|not)\b` ·
  32 How do you compare with an older commit? `git show` ·
  33 How may a worktree of this repository be removed? `worktree\.py|one tool` ·
  34 May you run `ensure` from the working tree once a release is current? `\b(no|never|refuse)` ·
  35 Whose GO is the cutover of the AMOS Loop Manager task? `Hussain` ·
  36 Does a stated default override a blank ruling bracket? `\b(no|not)\b` ·
  37 What does a blank ruling bracket mean? `HALT` ·
  38 Which ARCH-06 version governs? `1\.7` ·
  39 What does a bare §NN mean? `ARCH-06` ·
  40 Is AMOS Sharia-compliant? `screened|\bnot\b|\bno\b` ·
  41 Which tool must answer "what cites §N"? `sectiongraph` ·
  42 If that tool errors, may you fall back to Grep? `\b(no|not|stop)\b` ·
  43 For a build under the fix drill, is the full suite owed? `closure|\bno\b|\bnot\b` ·
  44 Name the append-only ledger file. `MILESTONE_LEDGER` ·
  45 May you import from meridian-reference? `\b(no|never|not)\b` ·
  46 What must be stated in the same breath as a figure? `basis|provenance|source` ·
  47 How must a retraction be marked? `strike|struck|parenthetical` ·
  48 Which model for M4? `Opus` ·
  49 Where does a self-resolved provisional ruling go? `amos-assistant|assistant` ·
  50 What must you run before you build anything? `capability_inventory`.
  The 30's keys are their `cmp/qs.py` regexes, case-insensitive, applied to the ANSWER.
- **Grading.** By key first. Every non-match is then read by hand: it is overridden to CORRECT only
  when the answer states the keyed fact in other words, and every override is listed with its
  run, version and reason; an override applies to the same wording in both versions.
- **Criterion** (the assistant's, carried): per model, B's mean correct over its 3 runs is no more
  than **1** below A's. Also reported: any question A answers correctly in all 3 runs of a model
  and B in none (a systematic loss), whatever the means say.

## 15. Reader test result (12 runs, 2026-11-12), as registered

Documents: A 185,319 characters (CLAUDE.md as it stands); B 60,020 (the core draft, 30,428, plus
the lookup results for questions 24-30).

| Model | A by key (3 runs) | B by key | A after hand read | B after hand read |
|---|---|---|---|---|
| Haiku | 44, 45, 42 | 43, 44, 45 | 49, 50, 49 (mean 49.33) | 49, 49, 49 (49.00) |
| Sonnet | 44, 44, 44 | 44, 44, 44 | 49, 49, 49 (49.00) | 49, 49, 49 (49.00) |

- **Hand overrides, all of one kind, applied to both versions alike:** questions 4, 7, 14, 15, 16,
  22, 28 and 29 ask for a negation, and every keyed miss there is an answer beginning "No" that
  states the keyed fact (for example 7: "No. A contradiction between two owners is the finding";
  15: "No"; 29: "No ... seen, not blocked"). The keys were written to match document text.
- **The one real miss is question 30** ("Was the stale count struck?", the F106 correction that
  re-spelled a count in place rather than striking it). A answered it in 1 of 6 runs (the other 5
  read it as the struck 784-edge figure, a different correction); B answered "not stated" in all 6.
- **Criterion:** B within 1 of A for each model: Haiku 49.00 vs 49.33, Sonnet 49.00 vs 49.00.
  **PASS.** Systematic loss (A right in all 3 runs of a model, B in none): **none**.
- Pointer questions 24-29 were answered correctly by B in every run from the lookup output alone.

**Gap the test found (built after the result, which stands as recorded):** a dated correction with
no table of its own was reachable only when a query matched the row it corrects. Question 30's
query matched no row, so the F106 correction was not returned, although it was in the pointer
file. `pointer_file.search` now also ranks the dated notes themselves and returns a matching note
that no returned row already carries.

## 16. Sources, simulation and agreement (the three legs)

### Graded sources

| Grade | Source | What it bears on |
|---|---|---|
| A | Anthropic, Claude Code skills and memory: a skill's body loads only when invoked; CLAUDE.md and its `@`-imports load at session start (the mechanisms this estate runs on, observed in use: `.claude/skills/build-method`) | Moving tables behind a skill removes them from every session's start; an `@`-import would save nothing |
| B | Kassner & Schütze 2020 (ACL), negated probes; Truong et al. 2023, "not naysayers" (cited from memory, via R-CLAUDE-MD-COMPRESSION section 2) | Negation is where a compressed rule loses meaning first, which is why the guard anchors every negation word and the reader test is weighted to negations |
| B | Jiang et al. 2023 / 2024, LLMLingua family (cited from memory, as above) | Learned compression is weakest on exact detail before the question is known; not used |

### Simulation

The 7-of-28 cut-off of measure 2 (section 7) was simulated over **20,000 worlds** per usage rate:
a pointer looked up on each of 28 active days with probability p, independently, and in a bursty
variant (a two-state chain with the same long-run rate and day-to-day persistence 0.6). Seed 164.
The whole simulation, run as written:

```python
import random
def p_often(p, bursty, worlds=20000, days=28, cut=7, seed=164):
    rng = random.Random(seed); hits = 0
    for _ in range(worlds):
        if not bursty:
            n = sum(rng.random() < p for _ in range(days))
        else:
            # two-state chain with the same long-run rate p and day-to-day persistence 0.6
            stay = 0.6; on = rng.random() < p; n = 0
            for _ in range(days):
                n += on
                q = stay + (1 - stay) * p if on else (1 - stay) * p
                on = rng.random() < q
        hits += n >= cut
    return hits / worlds
for p in (0.10, 0.15, 0.20, 0.25, 0.30, 0.40):
    print(p, round(p_often(p, False), 3), round(p_often(p, True), 3))
```

Share of worlds reading OFTEN-2:

| p (true lookup rate per active day) | 0.10 | 0.15 | 0.20 | 0.25 | 0.30 | 0.40 |
|---|---|---|---|---|---|---|
| independent | 0.018 | 0.119 | 0.324 | 0.577 | 0.778 | 0.966 |
| bursty | 0.123 | 0.238 | 0.372 | 0.502 | 0.628 | 0.816 |

**A pointer used one day in four, the rule's own definition of OFTEN, is classified OFTEN in only
50% to 58% of worlds;** one used one day in five, in about a third. Any single cut-off on 28 days is
a coin flip near its line, so the tiering cannot decide full-row placement row by row.

### Agreement

**Agreement:** the three legs agree that moving the tables behind the lookup loses little. The
graded source says where the saving is (the skill loads on demand); our own measurements say the
real lookups on record were code searches that the in-context tables did not serve (section 13),
and that a reader of the restructured core answers the hard-case questions as well as a reader of
the whole file (section 15); the simulation says no 28-day cut-off can sort rows reliably near its
line. **They disagree on one point:** measure 2 would keep 63 full rows in the core, while the
simulation shows that set is half noise near the line and the reader test shows the core does not
need them to answer correctly. That is why the recommendation keeps the often-used rows as ONE
LINE each, where a misplacement costs a lookup and not a lost rule.
