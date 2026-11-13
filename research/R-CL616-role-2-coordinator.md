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
