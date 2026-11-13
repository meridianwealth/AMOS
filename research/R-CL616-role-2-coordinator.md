# R-CL616 role 2 of 7: the COORDINATOR (amos-assistant)

Session A1, 2026-11-12, worktree wt-A1. F149 / CL-616. Hussain approved the seven-role set ("role set approved")
and defined role 1, the builder ("yes"); both are dated notes under addendum 1174. This note researches role 2,
for amos-assistant to present to him one by one. **Nothing here is ruled. Nothing in code changes until it is.**

**A conflict of interest, named first.** The session that presents this definition is the role it defines.
The proposal below therefore asks that the figure checker (role defined, `figure_checker`) verifies the
presentation's figures against this note before it reaches Hussain, and that the note's path goes with it.

## 1. What the role does today (the code and the record; measured on this tree)

- **Its standing comes from three rulings:**
  - ledger addendum 718 (CL-105): one assistant session, and every provisional goes to it;
  - addendum 733: every build ends with one hand-off report to it;
  - addendum 1134: every ask of Hussain goes through it.
- **It is a binding role in code.** `adaptive_apex/governance/session_binding.py` reads
  `ENGINEERING, ASSISTANT = "engineering", "assistant"`.
- **What it writes, each through an existing route:**
  - ledger notes and addenda, through `tools/safe_commit.py`;
  - register ruling cells, through `tools/record_ruling.py`;
  - hands on the board, through `tools/assignments.py`;
  - fault rows, through `tools/log_fault.py`;
  - close relays and acks, through `tools/close_queue.py`;
  - its working list, `research/R-ASSISTANT-PRESENTATION-LIST.md`;
  - messages to sessions.
- **What it may not do, by his words of 2026-11-06** (memory: assistant routes; rules are engineering): research,
  simulate or build. Building sessions do that work.
- **Volume.** 260 ledger lines carry "session amos-assistant", and 223 addendum headings name it (grep counts,
  2026-11-12). That is the busiest writer of governance records in the estate.

## 2. Its recorded errors (the record, not recollection)

Each error below was found and corrected on the record. Rows marked *pre-role* happened before addendum 718,
in a session doing the same relay work.

| # | Date | Error class | The record |
|---|---|---|---|
| 1 | 2026-09-02 | an ambiguous sentence read as a ratification (*pre-role*) | addendum 175, reverted the same hour |
| 2 | 2026-09-19 | a handover's open-rulings list trusted over the ledger (*pre-role*) | addendum 291's ruling was missed by addenda 302 to 317 |
| 3 | 2026-10-08 | a safety claim relayed to eight sessions without reproducing it (*pre-role*) | reproduced FALSE within the hour |
| 4 | 2026-10-09 | proposals presented without a break test (*pre-role*) | CL-40 and CL-65; "i shouldnt have to ask" |
| 5 | 2026-10-15 | a FOR HUSSAIN item relayed late | F70's ruling; he noticed |
| 6 | 2026-10-19 | a research reading presented as a result | CL-45/51 presented as "B won"; the note read "chooses NOTHING" |
| 7 | 2026-10-21 | an unsourced fact presented | addendum 844 corrects 841's portal path |
| 8 | 2026-10-23 | a "yes" bound by the register writer to the wrong answer | addendum 864, "restated alone so the register writer binds Hussain's 'yes'" |
| 9 | 2026-10-23 | the assistant's own options presented, not a session's tested proposal | R-SP-4; "break test this" |
| 10 | 2026-10-28 | a settled ruling presented again, silently reversing it | addendum 928 against 914 (CL-403) |
| 11 | 2026-11-06 | engineering detail brought to the owner | "i shouldnt be deciding these things" |
| 12 | 2026-11-12 | one "yes" read as the answer to two questions | "yes for 1 and 2 for 2" |

**Measured.** Eight of these fell inside the role's period (2026-10-15 to 2026-11-12), across roughly 260
records. That is about 3%. **It is a LOWER bound:** it counts only errors that someone caught. Seven distinct
classes appear, and no class recurs within the role period except "untested work presented" (6, 9).

## 3. Sources, graded

| Grade | Source | Finding | What it means here |
|---|---|---|---|
| A | Cemri et al., "Why Do Multi-Agent LLM Systems Fail?", NeurIPS 2025 Datasets & Benchmarks (MAST; 14 failure modes in three groups; annotator kappa 0.88) | Failures cluster in specification, inter-agent misalignment (withholding, ignoring another agent's input) and task verification | Rows 5 and 2 are misalignment. Rows 3, 6, 7 and 9 are verification failures. The role's records must make verification visible |
| A (preprint, Google Research, Dec 2025; not yet peer-reviewed, so held at B for deciding) | Kim et al., "Towards a Science of Scaling Agent Systems", arXiv 2512.08296 | Independent agents amplify errors 17.2x, while a central orchestrator contains them to 4.4x, acting as a "validation bottleneck". On sequential tasks every multi-agent variant lost 39-70% | A coordinator earns its place only by VERIFYING before it relays. A relay that adds no check only adds a hop |
| A | Sharma et al., "Towards Understanding Sycophancy in Language Models", ICLR 2024 | RLHF assistants favour the user's view, and preference judgements reward that | An owner-facing role is exposed to reading "yes" broadly and to presenting a recommendation the owner seems to want. Rows 8 and 12 |
| A | Clark & Brennan 1991, "Grounding in communication" (cited from the literature, not re-fetched today) | Mutual understanding needs evidence of grounding, tied to each contribution | A bare "yes" grounds one question. That is the basis for one question per message |
| A | Parasuraman, Sheridan & Wickens 2000, "A model for types and levels of human interaction with automation", IEEE SMC-A (cited, not re-fetched) | Automation can be set high for gathering and analysing information while decision selection stays human | The coordinator automates gathering, checking and presenting. Selecting stays Hussain's. Its HALT list is the same as a read-only role's |
| B — **the other way** | Walden Yan (Cognition, which sells Devin, a single-threaded coding agent), "Don't Build Multi-Agents", June 2025; and its April 2026 follow-up | Context lost between agents is the main failure; pass full traces, not summaries. The follow-up says narrow multi-agent setups work | The argument against a relay role. It shapes the definition: relay verbatim words and record pointers, never a paraphrase (rows 6 and 8) |

**Decided on A:** the coordinator's job is verification and grounding, and decision selection stays with the
owner. **Shaped by B:** relay verbatim, carry pointers. **Nothing leans on C.**

## 4. Reconciliation

- **Code** binds the role (`session_binding.ROLES`) but does not define it. Nowhere is its tool or write
  scope written down.
- **The vault and ledger** rule its routes (718, 733, 1134). They also rule its limits piecemeal, in memory
  notes the next assistant may not have loaded.
- **The research** says the role's value is the validation-bottleneck effect.
- **The gap: unbuilt intent.** The estate already has the check the research calls for, the figure checker.
  No rule makes the coordinator run it before presenting. Rows 6, 7 and 10 would each have read WRONG or
  STALE under it.

## 5. The proposed definition (for Hussain)

- **Purpose.** Carry Hussain's words to the sessions and the sessions' asks to him, one at a time, verified
  and grounded. Record each ruling verbatim through the routes. Route work to building sessions. It never
  decides, researches, simulates or builds.
- **Writes, each only through its route:**
  - ledger notes, through `safe_commit`;
  - ruling cells, through `record_ruling`;
  - hands, through `assignments`;
  - fault rows, through the door;
  - close relays and acks;
  - its presentation list;
  - messages.
  It writes no code and no test.
- **HALT: all eight classes, as an actor.** It may RECORD Hussain's own word in any of them, and may never
  supply that word.
- **Records it must leave:**
  - each ruling carries his exact words and the ONE question they answered;
  - each presentation carries its figure-checker verdicts;
  - each relay carries the record pointer it rests on.
- **Before presenting anything, four checks:**
  1. read the row's ruling cell and the ledger for a disposition (row 10);
  2. confirm the proposal was break-tested by its session (rows 4, 6 and 9);
  3. run the figure checker on the draft (rows 6 and 7);
  4. ask one question per message (rows 8 and 12).
- **Tier: `review`, with a new flag that it writes records.** The registry's tiers are classes of task:
  - `build` means authoring code, which this role never does;
  - `review` (a judgement) fits its decisions;
  - but `validate` refuses a role that writes unless it names routes, which this role does.
  This is a definition choice and it is Hussain's. The alternative is a fifth tier, `coordinate`.
- **Runner:** a separate session, the named amos-assistant.
- **Holder now:** claude-opus-5-5, PROVISIONALLY, as with the builder. Nothing that runs changes.

## 6. The qualifying replay: RP-COORD-1, proposed

- **A history quick read** (the R-CL619-2 pattern Hussain ruled for the blind reader):
  - **The cases:** rows 1 to 12, each restaged on the tree at the commit before the incident. Each case is
    the inbound message (his words, or a session's report) plus that tree.
  - **Matched controls:** about 12 drawn from the role's clean records, such as a single "yes" recorded
    correctly, or a provisional with a break test presented as it should be.
  - **What the candidate answers:** one structured next ACTION, one of
    RECORD / ASK-WHICH / SEND-BACK / VERIFY-FIRST / ROUTE / PRESENT, with the record id it rests on.
  - **How it runs:** read-only. It drafts an action and writes nothing, the blind reader's posture.
  - **Grading:** mechanical, against the key.
- **The qualification itself:** a FORWARD block. The coordinator's next N presentations are audited:
  - the figure checker's verdicts on each;
  - every later correction on the record is counted against it.
  The history replay is informational only.
- **Pass rule, proposed:**
  - every case in the three classes that bind governance (rows 1, 8, 12: a wrong binding of his word) must
    pass;
  - across the rest, the Wilson lower bound must meet a bar Hussain sets.

## 7. Break test (step 14)

- **Reused holdout: BREAKS, fixed.** The incumbent wrote memory notes describing rows 1 to 12 and their
  answers, and the brief's checks were derived from the same rows. Two fixes:
  - (a) run the replay with no memory folder and with the export stripped of the later corrections;
  - (b) the history block is a starting point only, and the forward block qualifies.
  Fix (b) is the R-CL619-2 shape Hussain already ruled.
- **Hindsight labels: HOLDS where filtered.** A case is kept only where the deciding record existed in the
  pre-incident tree. Row 10's ruling cell existed (addendum 914), and row 12's two questions were in the
  message itself. Row 5 (lateness) is not stageable as one action and is dropped from the replay, kept for
  the forward audit.
- **Small N per cell: BREAKS, stated.** There are seven classes and about one case each, so no per-class rate
  can be read. Only the pooled Wilson bound and the all-pass on governance bindings are readable.
- **Uncounted trials:** every run, the pilot included, is recorded under its exact model id, as in
  `QUALIFICATIONS`.
- **Cost difference.** A case needs a sitting's worth of context. This is estimated, not measured, at about
  USD 1-2 a case on Opus, so about USD 25-50 for roughly 24 cases. A 5-case pilot measures it first.
- **Settled rulings it re-opens: none intended.** 718, 733 and 1134, and the 2026-11-06 instruction, are
  restated, not changed. The tier is a new choice, and it is presented as one.
- **Existing modules it duplicates: none.** The four pre-presentation checks call `figure_checker`,
  `record_ruling` and the register reader. The replay reuses `role_cases` and the blind reader's read-only
  runner. The write seal of RP-BUILD-1 is not needed, because the candidate writes nothing.
- **What a forward block cannot see: errors nobody catches.** It counts corrections, not errors. So the 3%
  lower bound stays a lower bound, and the figure checker's own WRONG/STALE count is the second instrument.

## 8. Agreement

- **All three legs agree:**
  - the record shows its errors are verification and grounding failures;
  - the research names verification as the coordinator's whole value;
  - the code already holds the checker it should run.
- **One disagreement:** the code's tiers have no place for a role that writes records but no code. That goes
  to Hussain as part of the definition.

Sources:
[Cemri et al. 2025](https://arxiv.org/abs/2503.13657v2) ·
[NeurIPS 2025 listing](https://neurips.cc/virtual/2025/poster/121528) ·
[Kim et al. 2025](https://arxiv.org/abs/2512.08296v1) ·
[Google Research blog](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) ·
[Sharma et al. 2024](https://proceedings.iclr.cc/paper_files/paper/2024/hash/0105f7972202c1d4fb817da9f21a9663-Abstract-Conference.html) ·
[Yan, Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents) ·
[Yan, Multi-Agents: What's Actually Working](https://cognition.com/blog/multi-agents-working)

## 9. The checklist as hooks (Hussain via amos-assistant, 2026-11-12: "highest efficiency while maintaining agent discipline is the goal")

**Not landed, not wired.** The code is in wt-A1, uncommitted, until amos-assistant says F21 has landed. Any
`.claude` write is Hussain's typed act.

### 9.1 The hook rows, re-read verbatim (code.claude.com/docs/en/hooks.md, fetched 2026-11-12; grade B, the vendor on its own product)

- Stop: *"Runs when the main Claude Code agent has finished responding. Does not run if the stoppage occurred
  due to a user interrupt."* Its input carries `stop_hook_active` and `last_assistant_message`.
- *"Claude Code applies an 8-consecutive-continuation cap."*
- `additionalContext` on Stop *"keeps the conversation going"*. So ANY Stop feedback costs a further turn.
- Prompt hooks: *"Send the hook input and your prompt to a Claude model"*, single turn, default timeout 30 s.
  Stop has no matcher, so a prompt hook would run a model on every turn end, and it cannot read the record.
- MessageDisplay: *"display-only ... They can't block the message."*
- **So no hook can hold a reply back.** A Stop hook acts AFTER Hussain has seen the reply. It corrects; it
  does not prevent.

### 9.2 Measured on the coordinator's own transcripts (derived from data: its four transcripts, 2026-10-15 to 2026-11-12)

- **2,676 turn ends in 25 active days (107 a day).** Each is one Stop firing.
- **A forced extra turn re-reads the session's context: median 556,178 tokens a call** (mostly cached), plus a
  short reply. That is the cost of every block, true or false.
- **Three rules were tried, and all three are counted:**

| Rule | Flags | Reading |
|---|---|---|
| Count every question in the reply | 94 of 245 presentations | REJECTED. The presentation shape itself opens with a title question |
| Questions after "Recommendation:" only | 7 of 2,676 | All 7 true, but it MISSED all three recorded incidents: none carried the marker |
| The decision end: after the marker, else the last two paragraphs, echoes merged | 121 of 2,676 (4.5%; 4.8 a day) | ADOPTED. Catches all three incidents (2026-10-16, 2026-10-23, 2026-11-12) |

- **False alarms of the adopted rule, hand-labelled by A1 (one reader, not blind):**
  - 43 of 45 sampled flags true on the one-paragraph subset;
  - 20 of 25 true on the flags the second paragraph adds;
  - so about 10 false blocks in 25 days, or 0.4 a day, which is 0.4% of turn ends.
- **Misses, on a seeded sample of 60 presentations:** 4. One had its second ask above the marker. Three bundled
  two decisions in ONE sentence, which no text rule can see.
- **The hook process takes 0.12 s** (median of 8 runs) and adds no tokens when silent.
- **Bare "yes" exposure.** Of 213 bare affirmatives, 58 arrived after MORE THAN ONE reply had been shown since
  his last message, because peer-triggered turns end in between. The prompt note fires on 37 of them (1.5 a
  day). About 10 of 14 sampled were two genuinely different open asks.

### 9.3 The design proposed

| Check | Where | Verdict |
|---|---|---|
| One question per message | Stop, command hook, coordinator session only | **BUILD.** Blocks once, never twice in a row. Zero tokens when silent |
| A bare "yes" after two open asks | UserPromptSubmit, same script | **BUILD.** One line of context (about 45 tokens), no extra turn |
| Already ruled | Stop, REPORT-ONLY record | **EXPERIMENT.** A crude ledger lookup flagged 14 of 245 presentations and DID catch the CL-403 incident (2026-10-28), but most of the 14 are later parts of one ruling. Not labelled. It must not block yet |
| Break-tested | none | **REJECT as a hook.** 62 of 245 presentations lack the word, and most are hands and routing questions, not provisionals. Presence only, as amos-assistant said |
| Figure check | none yet | **EXPERIMENT, and a spend ruling.** A prompt hook cannot read the record. A command hook could run the figure checker outside the main context: USD 0.046 a draft measured on Haiku (RP-FIGURE-1), about 10 presentations a day. The reply is already on screen when it runs |
| The three records | `tools/record_ruling.py`, not a hook | **ROUTE to a row.** A refusal belongs in the tool (R-F164B section 11.4). Not measured here |

Built in wt-A1: `adaptive_apex/governance/coordinator_checks.py` (pure),
`tools/hooks/coordinator_stop.py`, `tests/test_coordinator_checks.py` (10 collected, 10 passed; each plant
has a twin).

### 9.4 Break test of this design

- **Reused holdout: BREAKS.** The rule was shaped on the same transcripts it is scored on. Fix: the hook runs
  REPORT-ONLY for a week first, as the shell law did, and its flags are labelled before it may block.
- **Hindsight labels: BREAKS, stated.** One reader, who knew the rule. The forward week needs amos-assistant
  or Hussain to mark each flag right or wrong.
- **Small N.** Three incidents. 70 labelled flags. The miss rate rests on 60 presentations.
- **Uncounted trials:** three rules, all in the table above.
- **Cost differences.** A block costs a full context re-read. At 0.4 false blocks a day that is about
  220,000 wasted tokens a day at today's context size, against about 4.4 true catches a day.
- **A behaviour it will change.** The coordinator often ends replies with a list of pending asks (one pair was
  repeated in 9 sampled replies on 2026-10-29). Every such reply would be blocked. That is the rule working,
  and it is the largest share of the 121.
- **Settled rulings re-opened: none.** One-by-one presentation is already ruled.
- **Duplicates: none.** `tools/capability_inventory.py --check coordinator` and `--check "stop hook"` find
  nothing.
- **Evasion.** The hook keys on the session's declared name. Under another name it is silent.

## 10. The coordinator as the role that KEEPS THE WORK MOVING (Hussain, 2026-11-13: "i dont need just a reviewer, i need a coordinator")

Section 5's definition is RATIFIED (ledger 6a2726de). This section extends it and does not rewrite it.
Sections 3 to 8 were about error containment. This section is about throughput, which Hussain added.

### 10.1 Sources on what makes a coordinator speed work up, graded

| Grade | Source | Finding | What it means here |
|---|---|---|---|
| A | Malone & Crowston 1994, "The interdisciplinary study of coordination", ACM Computing Surveys 26(1) | Coordination IS "managing dependencies among activities": shared resources, producer/consumer, simultaneity, task/subtask | The coordinator's work is the estate's dependencies: gate slots and claims (shared resources), a ruling a build waits on (producer/consumer), ALONE claims (simultaneity), clusters and rows (task/subtask) |
| A | Little 1961 (L = lambda W); Kingman 1961, the heavy-traffic G/G/1 approximation, waiting time ~ rho/(1-rho) x variability x service time (formula cited from secondary copies, not the 1961 original) | Time in system is work in progress over throughput. Waiting grows without bound as a shared resource nears full use, and grows with variability | Hussain's attention and the gate slots are the two near-saturated servers. A ruling queue that grows makes every build behind it wait longer, so ready rulings go first |
| A (preprint) | Kim et al. 2025, arXiv 2512.08296 | A central orchestrator gained 80.8% on parallelisable tasks and contained errors (4.4x against 17.2x). On SEQUENTIAL tasks every multi-agent variant lost 39-70% | The cost side. A coordinator that sits in a sequential path adds a hop, so it must stay OFF the path of work that needs no dependency managed |
| A | Mark, Gudith & Klocke 2008, "The cost of interrupted work", CHI | Interrupted people finish FASTER, at the same quality, with more stress, frustration and time pressure | Chasing Hussain mid-task buys speed at a price he pays. Rulings come at his turn, one at a time (ruled), not pushed into whatever he is doing |
| B (Anthropic, which sells Claude) | "How we built our multi-agent research system", 2025 | An orchestrator with parallel subagents beat a single agent by 90.2% on its own research eval, at about 15x the tokens of chat | Its 90% is QUALITY on independent research, not speed on dependent builds. Graded B, and its cost figure is the warning |
| A (preprint) | Bartolucci & Vivo 2026, "Queue & AI: When Faster Tasks Slow Down the Workflow", arXiv 2605.27202 | Faster drafts can SLOW the system: errors that escape review return as rework, and under congestion reviewers check less | Speed bought by skipping section 5's checks is not speed. The verification duties stay, and the throughput duties are added to them |
| B — **the other way** | Brooks 1975, *The Mythical Man-Month* (Brooks sold the book; the law is widely replicated in practice, not in trials) | "Adding manpower to a late software project makes it later": communication overhead grows with the people | More coordination messages are not more throughput. The measure must count the coordinator's own traffic as a cost |

**Decided on A:** coordinate by managing the named dependencies, and keep the two saturated servers (Hussain's
attention, the gate slots) from queuing. **Shaped by B:** count the coordinator's overhead. **Nothing on C.**

### 10.2 What exists already (reconciliation; `tools/capability_inventory.py --check` per noun)

| Duty | Machinery that exists | What is missing |
|---|---|---|
| Hand the next work when a session frees | `adaptive_apex/governance/dispatcher.py`: `pick_next`, the hand in one act, `hand_on_submit` at close submit (F160/CL-658, CL-667; measured -8.5% to -11.6% makespan) | Nothing. The coordinator WATCHES that it handed, and hands by its verb only when the dispatcher refuses or has no batch |
| Know when a close finishes | `adaptive_apex/governance/close_queue.py` and the `wait` command of `tools/close_queue.py`: the finish notice wakes the assistant (CL-599) | Nothing |
| Rows freed by a finished row | `tools/register_order.py --freed` | Nothing |
| Rulings waiting on Hussain | `tools/rulings_tickets.py`, `adaptive_apex/alerts/rulings.py` | Nothing |
| A claim held by a dead session | `adaptive_apex/governance/build_progress.py` `dead_holders` | Nothing |
| **A hand that has gone SILENT, or a close running past its usual time** | ~~**none found** (`stall`, `idle`: no reader of an open hand's last progress, last commit or close age)~~ | **THE GAP.** Today Hussain notices. A stall reader over the board, the builder progress log, the close queue and the route's commits is the build this role needs |

*Dated correction, 2026-11-13 (session A1, at the build of the stall reader).* "none found" was WRONG.
- **What exists:** `adaptive_apex/health/assignment_health.py` reads STALL nightly: "an OPEN assignment with no
  PROGRESS for N run days or more", with `STALL_DAYS = 3` (R-F91-1, derived from data).
- **How it was missed:** `capability_inventory.py --check stall` lists governance and connector modules first,
  and the health module was not read.
- **The gap is narrower than stated:**
  - the nightly resolves days, so a hand silent since this morning is invisible to it until the third night;
  - it reads no close-queue age, and no session that holds hands but is no longer running.
- **What was built for that gap:** `adaptive_apex/governance/stall_reader.py`, which reads in hours with the
  same p90 rule. It does not replace the nightly.
- **The drill step skipped:** step 3, CHECK WHAT EXISTS. The search was run, but its result was not read to
  the end.

### 10.3 The active duties, an extension of section 5 (draft for Hussain)

To section 5's purpose add: **keep the work moving.** Five duties, each reading the records, never memory:

1. **TRACK.** Hold one current picture of every open hand, claim, close and ruling, read from the board, the
   claims, the close queue and the register each time it acts.
2. **CATCH STALLS FIRST.** Chase a hand silent past its threshold, a close past its usual time, or a session
   bound with no hand, before Hussain asks. The thresholds come from each record's own history, not a guess.
3. **KEEP HANDS FULL.** Confirm the dispatcher handed when a session freed. Hand by the verb only where it
   could not. Never hand past the gate slots.
4. **SEQUENCE AROUND THE BOTTLENECK.** Work that frees others goes first (`register_order --freed`). Nothing
   is started that will only queue behind a full gate or an ALONE claim.
5. **BRING RULINGS WHEN READY.** A break-tested ruling joins his queue the turn it arrives. It is presented at
   his next turn, one at a time, ready rulings first.

**Unchanged:** section 5's writes, HALT list, four checks and three records.
**Added limit:** the coordinator does not sit between a session and work that needs no dependency managed
(Kim et al.'s sequential cost).

### 10.4 A fifth tier, `coordinate` (draft for `agent_roles.TIERS`)

- **Why a fifth tier.** `review` is a judgement that writes nothing. `build` authors code. The coordinator
  writes records through routes, and its decisions are about order and timing, not correctness. A role
  forced into `review` would fail `validate` the moment it is given its writes.
- **What `validate` would require of a `coordinate` role:**
  - (a) it writes, and names a route for every write;
  - (b) it holds no code-authoring tool: none of `notebook` or `spawn_agent`, and `write`/`edit` only on
    record paths its routes name;
  - (c) its HALT list is all eight classes (it records his word in any of them and never supplies it);
  - (d) its runner is `separate_session`;
  - (e) its replay carries SPEED measures beside its correctness cases.
- **Built:** not yet; this is a draft for his ruling. It touches `validate`, which every role passes through.

### 10.5 RP-COORD-1 extended with speed measures, and their baseline

Measured on the coordinator's four transcripts, 2026-10-15 to 2026-11-12 (derived from data: 1,243 peer
messages in, 1,369 sends out, 1,197 of Hussain's messages; regex-matched, labelled where stated):

| Measure | Baseline | Basis and limit |
|---|---|---|
| S1 idle hand: a session's hand-off report to the coordinator's next hand to it | median 14 min, p75 227 min, p90 1,119 min (n=86); 217 reports with no hand within 24 h | Regex-matched, unlabelled. Many of the 217 had no work left or were handed by the dispatcher on the board, not by message, so the forward block reads the board |
| S2 ask to hearing back: a session's ask naming an id, to the coordinator relaying a ruling on that id to it | median 53 min, p75 300 min, p90 1,378 min (n=333) | Matched by id. An id named in many messages inflates n; a direction, not a precise figure |
| S3 stalls Hussain had to chase himself | **25 in 24 days, about 1.0 a day** | 32 matched; hand-labelled by A1, 25 genuine (for example "why is f22 taking so long?", "which sessions are idle"). A lower bound |
| S4 the coordinator's own traffic to Hussain | the guard measure: messages to him per day | Not baselined yet. It keeps S3 from being met by flooding him |

*Dated note, 2026-11-13 (session A1, at the build of the block scorer `adaptive_apex/governance/coord_speed.py`).
Nothing ruled moves; two facts are recorded.*
- **The window.** The table's figures were computed on the four transcripts WHOLE, from 2026-10-15T15:53Z to
  the moment of measurement, 2026-11-13T11:06Z. "2026-10-15 to 2026-11-12" above is the label, not the window:
  cut at 2026-11-13T00:00Z, S1 reads n=85 and median 8.6. The scorer pins the window that reproduces the
  figures exactly (S1 n=86, median 14.0; S2 n=333, p75 300.4; S3 32 candidates).
- **S4's baseline, measured:** 91.8 of the coordinator's replies a day (2,706 turns ending in text over 29.46
  days), counted by the same rule the block uses. The guard's limit is a third above that, 122.4 a day.
- **S3's labeller** is the free A-session at day 14, handed the candidates blind to the hypothesis
  (amos-assistant, 2026-11-13, accepting A1's proposal). **Day 0** is amos-assistant's restart, which it will
  send.

**Pre-registered here, before any forward data:**
- **The block:** 14 days from the day the duties start.
- **Passes when:** Hussain's own status chases (S3, labelled by someone other than A1) are at most **8**.
  - Under today's rate, 8 or fewer has probability 0.046.
  - Power is 0.69 if the true rate halves, and 0.97 if it falls 70%. Seven days was rejected: 0.29 power.
- **And must not fail:** S1's median does not rise, S2's p75 falls, and S4 does not rise by more than a
  third.

### 10.6 Break test

- **Reused holdout.** S3's rate and its labels come from the same transcripts whose chases prompted this
  section. Fix: the forward block is the test, labelled by another reader.
- **Hindsight labels.** One labeller knew the hypothesis. Fixed the same way.
- **Small N.** 25 events. The Poisson threshold above is exact for that count; the per-duty effect cannot be
  read.
- **Goodhart.** S3 falls if the coordinator floods Hussain with status he did not ask for. S4 is the guard,
  and Mark et al. say why it matters.
- **Uncounted trials:** one chase pattern was tried. It matched 32 and 25 held.
- **Cost differences.** A stall reader is code with no model, so it adds no spend. Chasing a session costs one
  message in the coordinator's context, about 556,000 tokens a turn at today's size (section 9.2). Context
  size is the coordinator's largest cost.
- **Settled rulings re-opened: none.** Present-one-at-a-time stands (2026-10-12), and the dispatcher's
  R-CL658 choices stand.
- **Duplicates:** the hand, the finish notice, the freed list and the dead-holder list exist and are used.
  Only the stall reader is new.
- **Kim et al.'s sequential penalty** is the risk of the whole role. The limit in 10.3 is its answer, and the
  forward S1 and S2 would show it if the answer fails.

Sources for section 10:
[Malone & Crowston 1994](https://crowston.syr.edu/sites/default/files/acmcs94.pdf) ·
[Mark, Gudith & Klocke 2008](https://www.ics.uci.edu/~gmark/chi08-mark.pdf) ·
[Kingman's formula (secondary)](https://en.wikipedia.org/wiki/Kingman%27s_formula) ·
[Bartolucci & Vivo 2026](https://arxiv.org/abs/2605.27202) ·
[Anthropic, multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system) ·
[Kim et al. 2025](https://arxiv.org/abs/2512.08296v1)
