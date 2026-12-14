# R-CL1457: a standing red that no row owns is named and never drafted (F74-STANDING-REDS-UNOWNED)

- **Session:** A6, worktree wt-A6, 2026-12-14.
- **Row:** CL-1457 (K12, F74), logged by A6 through the door (vault c4bec687, door lines 909ada6c), from A9's F257 / CL-1223 step 1 (7d9fb5c0, `research/R-CL946-close-queue-backlog.md` section 43), which amos-assistant handed to F74.
- **Read at:** HEAD 909ada6c.

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim:** a standing red that no row owns is named and never drafted, so R-F91-7's excuse route has no input, and the same reds fail close after close.

**File and quote:**
- `adaptive_apex/governance/red_routing.py` `summary`: *"UNOWNED red: ... no carried, accepted, declaring or own OPEN row (log it through tools/log_fault.py, or name its path in an OPEN row's Where cell)"*. That is advice, and no draft is written.
- `tools/close_queue.py` `peer_drafts`: *"Write the exact-node fault draft each PEER red owes"*. The PEER label is the only one drafted.

**Step 1 (our own data):** the claim survives, measured below.

**Step 2 (the docstrings):** `red_cause`: *"a PEER label is a draft of that row, never the row"*. `red_routing`: *"It changes no verdict, excuses nothing and carries nothing"*. Neither docstring declares the UNKNOWN or UNOWNED gap, so clause (b) applies: silence is not an explanation.

**Step 6 (the ledger):** R-F91-7 was RATIFIED 2026-10-19 (under addendum 785). It excuses a red only through an exact-node OPEN row whose cluster has an OPEN holder other than the closer, and the row must be logged by someone other than the closer (`handoff_check.judge_excuse`: `NOT_EXACT`, `OWN_ROW`, `NO_HOLDER`, `HOLDER_IS_CLOSER`, `LOGGER_IS_CLOSER`). **That rule bounds every option below: none may excuse a red by itself.**

**The step that answered:** step 1. The route exists and is ratified, but nothing feeds it.

### 1.1 Measured on this tree (live close record, read-only)

Derived from data: `data/governance/close_queue.jsonl` in the live tree, through `close_queue.fold`. The scripts are `research/data/R-CL1457/step1_unknown_reds.py` (output `.txt` and `.json`) and the door row's `research/data/R-CL1223-routing-measure.txt`.

- **Cause labels over every close run on record: 983.** UNKNOWN 711, ENV 200, PEER 59, OWN 13.
- **PEER reds are drafted:** 59 drafts were written (`<job>-peerN.json`), and 55 of them name a file that some register row names. So the drafted route does reach the register.
- **UNKNOWN reds are not drafted:** 711 readings over **258 distinct reds**, of which 133 are test nodes and 125 are gates. Every file still exists.
  - **68** are named EXACTLY in an OPEN row today. For these the excuse failed on a holder or logger rule, not on a missing row.
  - **190 have no exact OPEN row.** 110 have their FILE named in some OPEN row, which is A9's NOT_EXACT class.
  - **164 recur in two or more closes, and 35 in five or more.** These are standing, not one-off.
  - **241 of 258** files have a last commit carrying a `Commit-Session` trailer (A5 52, A1 40, A6 16, A7 14, prod-2f 14; 17 carry none). That names who last TOUCHED the file, not who turned it red.
- A9's reading of the same record since 2026-11-25: 138 unowned T red readings in 38 NOT_CLOSED closes. 99 had no row naming the file, 35 were NOT_EXACT, 2 NO_HOLDER and 2 HOLDER_IS_CLOSER. Since the audit, 0 of 28 closes CLOSED.

### 1.2 R-CL1457-1, the options, each broken alone

**O1. The close writes a draft per UNKNOWN red, as it does per PEER red** (`close_queue.peer_drafts` extended to UNKNOWN).
- *Breaks:* the draft lands in front of the CLOSER, who cannot excuse with it (`LOGGER_IS_CLOSER`, `HOLDER_IS_CLOSER`), so the act lands on the wrong session.
- *Breaks:* it is one draft per close, not per red. The 711 readings would make 711 drafts for 258 reds, the same node drafted up to 13 times (`mc_cl242_sitting_reach`, `mc_cl607_heavy_gates`, `mc_cl132_sitting_route`, `mc_cl460_label_drift`).
- *Holds:* the shape is proven. 55 of 59 PEER drafts reached the register.

**O2. One draft per distinct standing red, in one queue, logged by a session that is not the closer** (the drafts keyed by node, deduplicated across closes and promotions; `red_routing`'s UNOWNED and the close's UNKNOWN both feed it; amos-assistant, which routes owners and closes nothing, logs).
- *Breaks:* the owner. UNKNOWN means no turn was located, so the draft cannot name who broke it. The last-commit session (241 of 258) names who last touched the file, which is a candidate, not a finding. The draft must say so and leave the cluster to the logger, as the door's `assign_to` already requires.
- *Breaks:* churn. A red that goes green before it is logged leaves a stale draft. It must be withdrawn when the node next reads green.
- *Holds:* R-F91-7 is untouched. The logger is never the closer, the holder must be OPEN, and the excuse stays exact-node.

**O3. The tool logs the row itself**, assigning an owner, so the excuse becomes available automatically.
- *Breaks:* it re-opens R-F91-7 (RATIFIED). An automatically logged and automatically held row would excuse any standing red with no session's judgement, which is A9's D1 (a base reading) in another form. **A settled ruling it re-opens (break-test item 6). It cannot be self-resolved, so it is dropped as a build.**

**O4. Owner by a declared key only** (`red_routing`'s CARRIED, ACCEPTED, DECLARED and OWN ROW), drafting nothing else.
- *Breaks:* this is today's behaviour, and 190 of 258 have no such key. It is the gap itself.

**O5. A nightly census to amos-assistant, names only** (no draft).
- *Breaks:* it has been tried. `red_routing`'s UNOWNED findings reach the receipt nightly, and 0 of 28 closes CLOSED since the audit. A name with no draft has not become a row.

**Step-1 reading:** O2 is the only option that survives all breaks, with two repairs stated in its own breaks: the owner field is a declared candidate, and a stale draft is withdrawn. O1's proven shape (`peer_draft`) is reused for the draft itself. O3 is dropped. Steps 2 and 3 grade the sources at the breaks (flaky or stale-red handling, owner assignment for unattributed failures) and settle the recommendation.

## 2. Step 2 — the sources at each break, graded, and the stores re-read

Read by a research-leg agent on 2026-12-14. Depth is stated for each source, and figures read second-hand are flagged. Micco 2016, Lam et al. ISSTA 2019 and Memon et al. 2017 could not be read in that run, so they are not used.

| Grade | Source | Finding, with scope | Depth | Break |
|---|---|---|---|---|
| B | Microsoft 1ES, "Improving developer productivity via flaky test management" (2022), https://devblogs.microsoft.com/engineering-at-microsoft/improving-developer-productivity-via-flaky-test-management/ (now 404; read through the mirror https://nk-ty.github.io/blog/2022/02/21/transelate-improving-developer-productivity-via-flaky-test-management.html). Microsoft sells Azure DevOps flaky-test features | "If no owner is explicitly specified for the test, we use a heuristic of identifying the owner as the developer who made recent frequent changes to the test"; bugs close "if they are not flaky over a certain period". No error rate for the heuristic. Flaky tests only | full, second-hand | owner, staleness |
| B | GitHub engineering, "Reducing flaky builds by 18x", https://blog.github.com/engineering/engineering-principles/reducing-flaky-builds-by-18x/. GitHub sells Actions/CI | issues "automatically opened and assigned to the people who most recently modified either the test files or associated code". No accuracy figure, and the 18x is confounded with added retries | full | owner |
| B | Uber, "Flaky tests overhaul", https://www.uber.com/gb/en/blog/flaky-tests-overhaul/. Uber sells no CI product | files "to the owning team"; "When FSM enters a stable or deleted state, the associated JIRA ticket is closed"; "One ticket per group of similar tests to reduce noise"; ownership across repositories unresolved | full | owner, dedup, staleness |
| B | Atlassian engineering, flaky-test tool, https://www.atlassian.com/blog/atlassian-engineering/taming-test-flakiness-how-we-built-a-scalable-tool-to-detect-and-manage-flaky-tests. Atlassian sells Jira/Bitbucket | "the code ownership system identifies its owners"; out of quarantine after "a configured period" healthy | full | owner, staleness |
| B | Meta engineering, "Probabilistic flakiness" (2020), https://engineering.fb.com/2020/12/10/developer-tools/probabilistic-flakiness/ | "we create a ticket for the declared owner of the test" | full | owner |
| A | Anvik, Hiew & Murphy 2006, "Who should fix this bug?", ICSE, doi:10.1145/1134285.1134457 | recommending a fixer from report text: 57% to 64% precision on Eclipse and Firefox, about 6% on gcc | snippet, second-hand | owner |
| B | GitLab quality epic 259, https://gitlab.com/groups/gitlab-org/quality/-/epics/259 (**argues the other way**). GitLab sells CI/CD | "Quarantine MRs are being created automatically, but not being followed up on"; "it is unclear who is the owner"; quarantined tests more than doubled in a year | full | dedup, follow-up |
| A | Ancker et al. 2017, BMC Med Inform Decis Mak 17:36, doi:10.1186/s12911-017-0430-8 (**argues the other way**) | acceptance falls as alerts repeat, "particularly more repeated alerts". Clinical, so the transfer to software is unproven | abstract | dedup |
| E | NOT USED: no source found | no source reports how accurate last-author or most-frequent-modifier ownership is for a red whose cause is unknown | — | owner |

### 2.1 The stores, re-read at the breaks (2026-12-14, live tree, read-only)

- **Owner, measured (D), answering the E row.** `research/data/R-CL1457/step2_owner_candidate.py` uses the 28 distinct PEER reds whose culprit commit and session the close located. **The last commit on the red's file names the culprit's session 0 times in 28, and the most frequent session over the file's last 10 commits also 0 in 28.** Spot-checked: the session formats match the trailers, and none of the culprit commits touches the red file. The reds are census-type tests (`test_f98_store_writes`, `test_r24_proposal_legs`, `test_protocol_lens`) turned red by commits elsewhere. **On our record, the industry fallback (B) is wrong every time. File history may not even be offered as a candidate owner.**
- **Dedup and staleness, measured (D).** `research/data/R-CL1457/step2_overlap.py`: the last 8 failed promotions carried 221 distinct failing nodes, and red_routing reads 93 of them UNOWNED. Of the close's 258 distinct UNKNOWN reds, **121 do not fail in any of those 8 nightlies**: gone since, or red only in a close's environment. 37 are UNOWNED in the promotion AND UNKNOWN in closes, which is the standing set by two independent readings.
- **The declared-owner analogue we already hold:** red_routing's DECLARED key, an OPEN row naming the node's path. 110 of the 258 have their FILE named in an OPEN row (NOT_EXACT), so a row naming the file is the nearest thing this estate has to a code-ownership record (Atlassian and Meta, B).

## 3. Step 3 — the options refined, and the recommendation

### 3.1 R-CL1457-1: RECOMMEND O2, refined by step 2 (PROVISIONAL, self-resolved)

**One draft per standing red, written to one queue, never logged by a closer.**

1. **Which reds are drafted: two independent readings.** A node is drafted only when it is UNOWNED in the newest failed promotion (`red_routing.route`) AND either UNKNOWN in at least one close or red in two consecutive failed promotions (red_routing's AGE >= 2). A red seen only in one close's environment is not drafted. This uses the 121-of-258 measurement (2.1); no new number is introduced, and AGE is red_routing's own field.
2. **One draft per node**, keyed by the node id, rewritten in place when it is read again. It is never one per close, because repeats are what wear alerts out (Ancker, A; Uber's "one ticket per group", B).
3. **The draft's shape is `red_cause.peer_draft`'s** (proven: 55 of 59 PEER drafts reached the register). The cells the door makes a session decide stay `<decide>`.
   - **The owner cell never names a session from file history.** That is wrong 0 times in 28 on our record (2.1, refuting the industry fallback for this estate).
   - It names the OPEN rows, and their clusters, whose cells name the red's FILE, as CANDIDATES for triage, labelled as such (a declared-owner analogue, B).
   - Where none exist it says `<decide: no row names this file>`.
4. **Withdrawal, not first-green deletion.** A draft is marked WITHDRAWN, never deleted, when its node is absent from the newest failed promotion's failing set AND from every close finished since the draft was written. It is redrafted if the node reds again. Not on the first green run, as Microsoft, Uber and Atlassian (B) all wait for a stable period. Our stable period is "a full nightly with no reading", the store's own cadence, so no new number.
5. **Who logs:** the queue is read out on the nightly receipt as one line (`DRAFTED n standing red(s): <path>`) and handed to amos-assistant, which routes owners and closes nothing. It logs through the door with `assign_to`. **The tool logs nothing.** R-F91-7's `LOGGER_IS_CLOSER` and `HOLDER_IS_CLOSER` stand untouched, and a draft is evidence, never an excuse.

**Why PROVISIONAL:** it changes no verdict and adds no number. What it does change is who is asked to log rows, a routing act that the assistant owns (addendum 1134 places asks with amos-assistant). That is self-resolved under Hussain's standing rule that a ruling never parks a build, and routed to amos-assistant with this note.

### 3.2 The seven break-test items, against the recommendation

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** not applicable; there is no estimator and no trial. The owner measurement's N is 28, stated beside it. 0 of 28 refutes the heuristic, which is what it is used for here; it proves nothing about any other owner rule.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. R-F91-7 excuses exactly as before, and O3 (the tool logs) was dropped for re-opening it.
- **An existing module it duplicates:** none. It reuses `red_routing.route` and `red_cause.peer_draft`'s shape, and adds the queue and the withdrawal. `capability_inventory --check draft` is to be run at build time and recorded.
- **What would make it dishonest:** a draft read as an excuse, or an owner guessed from history. Both are excluded by construction, and both are planted below.

**Agreement:** the code (`peer_draft` reaches the register), the ruling (R-F91-7 keeps the excuse exact-node and away from the closer) and the industry sources (one tracked item per failing test, closed after a stable period) agree on the shape. They DISAGREE on the owner: every industry source falls back to file history, and our record refutes that 0 times in 28. The build follows the record and names only declared candidates.

## 4. Step 4 — pre-registration (committed before the gate script and before any code)

**Simulation leg:** scripts/mc_cl1457_standing_drafts.py

The gate is committed ALONE, after this section and before any build code or scored run. Fixed seeds 20261215 and 1457, plus one fresh seed at run time, named in the results. Every invariant is exact, and one miss is RED. Materiality: one draft read as an excuse, one owner named from file history, or one node drafted twice is the defect itself, so no tolerance is meaningful.

**What exists, checked at step 4:**
- `capability_inventory --check draft` names `tools/data_gaps.py` (`draft_for`, door drafts for data gaps), `governance/red_cause.py` (`peer_draft`), `governance/fault_intake.py` (the door) and `health/receipt_findings.py`. The last keys a standing health RED as one finding, the same keying-on-the-defect principle as here.
- None of them drafts a standing UNOWNED or UNKNOWN red. This build reuses `red_routing.route`, `red_routing.declared_by` and `peer_draft`'s cell shape.

**A scope change against 3.1, stated here before any code:** the drafts are written by a TOOL that amos-assistant runs (`tools/standing_drafts.py`), not by the nightly receipt. Putting a store write in the promotion's standing loop brings in the F98 and CL-544 loop censuses and a release. The receipt line is left to a later row, which this build's addendum will name. Everything else in 3.1 stands.

**The interfaces the build will expose, named now so the gate is written against them:**
- `adaptive_apex/governance/standing_drafts.py`, PURE: no clock, no git, no store write.
  - `select(routes, close_unknown) -> list[Draft]`. `routes` is `red_routing.route`'s output for the newest failed promotion. `close_unknown` maps a node to the number of closes that read it UNKNOWN. A node is drafted iff its route key is UNOWNED AND (`close_unknown.get(node, 0) >= 1` or `route.age >= 2`). A `Draft` carries `node`, `path`, `kind`, `age`, `closes` and `candidates`.
  - `candidates(path, open_rows) -> tuple[str, ...]`: the OPEN rows whose declaring cells name the red's FILE path (`red_routing.declared_by` on the path), sorted. It never derives anything from git.
  - `door_draft(d) -> dict`: the door's JSON, in `peer_draft`'s cell shape. Its `owner_module`, `where`, `fault_class`, `class_comment`, `cluster` and `why` cells are `<decide...>`. The `today` cell names the candidates, each labelled CANDIDATE, or says that no row names the file.
  - `current(events) -> dict[node, state]`, where state is DRAFTED or WITHDRAWN.
  - `advance(events, drafted, seen, *, on) -> list[event]`: the NEW events only. A node in `drafted` that is not currently DRAFTED gets DRAFTED. A node currently DRAFTED that is absent from `seen` gets WITHDRAWN. `seen` is the newest failed promotion's failing set together with every node read red by a close finished since that draft's DRAFTED event. Events are appended and never removed.
- `tools/standing_drafts.py`: `run --live <tree>` reads the newest failed promotion (`data/governance/promotion_acts.jsonl`), the close record (`data/governance/close_queue.jsonl`) and the open rows. It appends the new events to `data/governance/standing_drafts.jsonl`, writes each DRAFTED node's door JSON to `data/governance/standing_drafts/<slug>.json` (rewritten in place), and prints one line per draft with its `log_fault.py --draft` command. It logs nothing.

**The invariants.**
- **M1, the live record, read-only.** `select` on the newest failed promotion and the live close record. Exact, with 0 violations:
  - every drafted node is UNOWNED in that promotion and (UNKNOWN in at least one close, or age >= 2);
  - no drafted node is named exactly in an OPEN row;
  - every UNOWNED node meeting the condition is drafted.
  - The count is REPORTED, not predicted: step 2's 37 was read over 8 promotions, not the newest one.
- **M2, no owner from history.** In every planted world and on the live record, no `door_draft` cell carries a session name (`A\d+`, `adaptive-apex-oneclick-prod-*`, `amos-assistant`), and every candidate is an OPEN row whose cells name the file.
- **M3, one per node.** Planted worlds: 1 to 40 nodes, each read by 1 to 15 closes over 1 to 6 promotions. The DRAFTED events per node number at most 1 between any two of its WITHDRAWN events, and `current` holds each node once.
- **M4, withdrawal.** Planted timelines in which a node reds, goes absent, then reds again:
  - it is WITHDRAWN only when absent from the newest promotion AND every later close;
  - it is DRAFTED again when it reds again;
  - no event is ever removed (the event list only grows).
- **M5, nothing excuses or logs.** By AST, `standing_drafts.py` and `tools/standing_drafts.py` import neither `fault_intake`'s writer nor `log_fault`, and do not call `handoff_check`. A node with only a draft is still refused by `handoff_check.judge_excuse` (no row, so `NOT_EXACT` on an empty row text).
- **M6, the gate's own plants.** Each must turn the named invariant RED, or the gate cannot tell the built rule from that error:
  - (a) an owner filled from the file's last commit session turns M2 RED;
  - (b) one draft per close turns M3 RED;
  - (c) withdrawal on the first absent promotion while a later close still reads the node turns M4 RED;
  - (d) a deleted entry instead of a WITHDRAWN event turns M4 RED.

**Plants and twins in the test file** (`tests/test_cl1457_standing_drafts.py`), each plant RED on HEAD before the build:
- P1: an UNOWNED node that one close read UNKNOWN is drafted, with door JSON whose owner cells are `<decide...>`. TWIN: an OWNED node (DECLARED) is not drafted.
- P2: a node read in 5 closes is drafted once. TWIN: an UNOWNED node of age 1 that no close read is not drafted.
- P3: a DRAFTED node absent from the next promotion and from every later close is WITHDRAWN, and its DRAFTED event remains. TWIN: still read by a later close, so it stays DRAFTED.
- P4: the candidates are exactly the OPEN rows naming the file. TWIN: with no such row, the draft says so and names no one.

## 5. Step 4c — results, against the pre-registration at 5c591db7

The gate `scripts/mc_cl1457_standing_drafts.py` was committed alone at 2137241f. It read RED there ("the build is not landed"). It was run on the build in wt-A6, synced to 1f6bbd56, with `adaptive_apex/governance/standing_drafts.py` and `tools/standing_drafts.py` in place. Record: `artifacts/mc_cl1457_standing_drafts/run_2026-12-15.json` (fixed seeds 20261215 and 1457); a fresh seed of 88123 was run as well.

- **Verdict: GREEN on all three seeds, 0 failures.**
- **M1 (live):** the newest failed promotion has 104 failing nodes, 30 of them UNOWNED. **24 are drafted.** `select`'s condition holds both ways, and no drafted node is named exactly in an OPEN row. Step 2 read 37 over 8 promotions; the count was reported, not predicted.
- **M2:** no draft cell names a session, on the live record or in 200 worlds per seed, and every candidate is an OPEN row naming the file.
- **M3 and M4:** one DRAFTED per node between withdrawals; withdrawn only when nothing reads the node red; redrafted when it reds again; the event list only grows. All hold in 200 worlds per seed.
- **M5:** neither the module nor the tool imports the door's writer, `log_fault` or `handoff_check`. `judge_excuse` refuses a node that only a draft names.
- **M6:** all four plants turned their invariant RED on every seed: (a) an owner from history fails M2, (b) one draft per close fails M3, (c) withdrawal on the first absent promotion fails M4, (d) deletion fails M4.

**Scenario coverage against the research:**
- one tracked item per failing test (Uber, B) is M3;
- closure only after a stable period (Microsoft, Uber, Atlassian, B) is M4, with our period being a full nightly plus the closes since;
- a declared owner first (Meta, Atlassian, B) is `candidates`;
- the follow-up gap GitLab names (B, against) is answered by the logger being a named session (amos-assistant), with the door's `assign_to` required.
- Not covered, and stated: grouping similar tests into one ticket (Uber). Each node is drafted on its own.

**The tool on the live record** (`tools/standing_drafts.py run --dry-run --on 2026-12-15T02:00:00Z`): 24 drafted, each listed with its door command. They include `scripts/mc_cl242_sitting_reach.py` (TIMEOUT, 23 nights, 13 closes), `scripts/mc_cl1073_backup_told.py` (RED, 9 nights, 2 closes), and this session's own `scripts/mc_cl1263_manager_acts.py` (TIMEOUT, 3 nights). CL-1263 reads FIXED, so no OPEN row owns that gate's red, which is correct.

**Plants in `tests/test_cl1457_standing_drafts.py`:** 8 collected, 8 passed on the build. On an export of 2137241f all 8 fail: the 4 plants as intended, and the 4 twins too, because the module they import is absent.

**Agreement:** the code (`peer_draft` reaches the register), the ruling (R-F91-7: the excuse is exact-node, and the logger and holder are not the closer) and the research (one item per failing test, closed after a stable period) agree on the built shape. They disagree on the owner: every industry source falls back to file history, and our record refutes that 0 times in 28. The build names declared candidates only. The gate's M2 makes a session name in a draft RED.
