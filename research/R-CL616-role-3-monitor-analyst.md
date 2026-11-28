# R-CL616 role 3 of 7: the MONITOR AND ANALYST (session live-review)

Session A1, 2026-11-13, worktree wt-A1. F149 / CL-616. Hussain approved the seven-role set ("role set approved"),
defined role 1, the builder ("yes"), and role 2, the coordinator ("yes", and its five active duties, "yes",
ledger da39e9b5). All are dated notes under addenda 1174, 1182 and 1185. This note researches role 3 for
amos-assistant to present to him, one decision at a time. **Nothing here is ruled. Nothing in code changes
until it is.**

## 1. What the role does today (the code and the record; measured on this tree)

Every figure in this section is DERIVED FROM DATA: the session's two transcripts, parsed by script. The
transcripts are `213a9e46-a794-470e-a09f-36e7a297327d.jsonl` (to 2026-11-10) and
`c67e9339-5048-4d7e-912e-4c25b6b850d4.jsonl` (to 2026-11-13), both under the Claude project folder for the main
tree.

**How Hussain's prompts were separated.** Of 456 user text items, the parse excluded:
- 302 task notifications, most of them Monitor events;
- 23 meta items, 20 of them other sessions' messages;
- 7 compaction summaries, 4 slash commands and 3 interrupts.

That leaves **117 prompts from Hussain**, over 10 active days from 2026-10-29 to 2026-11-13. They drew 1,072
model responses.

**There is no binding for it in code.** `adaptive_apex/governance/session_binding.py` knows `engineering` and
`assistant` only. live-review has never held a hand on the board. The commit route refused it on 2026-11-13 with
"live-review has no hand on the board".

**What he asks it, all 117 prompts classified by hand, each in exactly one kind:**

| Kind | n | Example |
|---|---|---|
| Strategy results and performance | 22 | "how many passing strategies do we have from creation?" |
| Explain a mechanism or a term | 16 | "what is a shape in plain terms?" |
| Log a fault, or follow one up | 16 | "okay access updated. log it" |
| Is a loop, a daemon or IBKR running or healthy? | 15 | "is creation loop running?" |
| Design: how to improve, simulations | 12 | "can we run a simulation to compare both designs?" |
| Format follow-ups | 11 | "one line" |
| Acknowledgements and go-aheads | 9 | "do it" |
| Alerts, what waits on him, rulings | 7 | "anything waiting on me?" |
| External research or break-test | 5 | "research thoroughly externally and compare it against our rules" |
| Review a release, a feed or a store | 4 | "can we look if we can spot a broken price data feed" |

**In one line, the role is the owner's read-only window onto the running estate.** He asks it what the system
is doing and what it has measured, and it finds faults by reading. **It is not the nightly checker:** about 13%
of its prompts (15 of 117) are liveness questions, and the rest are questions no fixed check answers.

**Models.**
- claude-fable-5-1: 951 responses, 2026-10-29 to 2026-11-09.
- claude-opus-5-5: 120 responses, 2026-11-11 to 2026-11-13.

**Context.**
- Median single-turn context: 305,753 tokens.
- 90th percentile: 435,170 tokens.
- Largest: 472,573 tokens.
- 7 compactions.
- Output: 721,097 tokens in all.

## 2. Its record: what held up, and its recorded errors

**Findings.** It raised 23 fault rows. Every row's disposition was read in the vault `open-items.md` Status cell
and the ledger.

| | Rows |
|---|---|
| Acted on as real (FIXED or FOLDED) | 19 |
| Still open (CL-694 to CL-697) | 4 |
| Recorded as false or declined | 0 |
| A duplicate (CL-529 is CL-491 logged a second time, by its draft D going through twice) | 1 |

That makes **18 distinct real findings**. No other session in the estate came near this as a source of faults
from reading, and **the yield is the role's main value.**

**This is NOT an accuracy figure.**
- **Its chat answers were never checked.** These are the strategy counts, the performance figures and the "is
  it running" answers: 37 of the 117 prompts. No record exists to check them against. The figure checker
  verifies them nowhere.
- **The 19 rows were checked by the builders who took them.** That is selection: a row nobody built is not a
  test of whether it was right.

It retracted 3 of its own claims, all on 2026-10-30, including "the one clause in CL-476 that leans on it is
overstated". It also declined to raise 2 suspected faults on reading.

**Its recorded errors (the record, not recollection):**

| # | Date | Error class | The record |
|---|---|---|---|
| 1 | 2026-11-04 | One draft logged twice, a duplicate row | CL-529 restates CL-491; both were relayed through the door by the assistant |
| 2 | 2026-11-04 | It presented a ruling and took his "yes": the coordinator's work | Ledger line 95481, "His word in session live-review, as reported", on CL-529 |
| 3 | 2026-11-05 to 06 | A stopped loop went unnoticed for about 21 h, while it was the session watching that loop | The ledger note at line 95616: the hard stop at about 13:25Z on 11-05. It flagged the stop at 11:08Z on 11-06 |
| 4 | 2026-11-06 to 09 | It ran its own standing watcher: 146 Monitor calls, and about 308 model responses with no prompt on 11-07 and 11-08 | The transcript. Each response read a context of about 300,000 tokens. Watching is the health checker's and the alert rules' job |
| 5 | 2026-11-13 | It wrote the door (`log_fault.py --write`, CL-694 to CL-697) with no hand. It then could not commit, and the uncommitted rows blocked A5's CL-698 until the assistant committed them (repo df0672e9, vault f45acc3) | The transcript at 10:46Z; amos-assistant's message at 12:54Z |

**Row 5 is a contradiction between two owners (R4 clause a), recorded as a finding here and not resolved.**
- **The door lets any session log.** `tools/log_fault.py` lines 37 to 50: the row inherits the logger's session
  only if that session holds a hand, and the door does not refuse a logger with none.
- **The commit route refuses a session with no hand.** ARCH-06 28.F(ii).

So a handless session can write the live tree and cannot land what it wrote. The role definition below avoids
the trap by sending drafts only. **The route mismatch itself is a fault for the door, routed in the hand-off
report, and not built here.**

## 3. Sources, graded

| Grade | Source | Finding | What it means here |
|---|---|---|---|
| A | Xu et al., "OpenRCA: Can LLMs Locate the Root Cause of Software Failures?", ICLR 2025 (335 failures, 68 GB of telemetry) | The best agent (Claude 3.5 with RCA-agent) is fully right on **11.34%**, and partly right on 17.31% | Diagnosing a cause from telemetry is the hard half of this role. A diagnosis is a hypothesis to hand to a builder, never a verdict |
| A | Jing et al., "DSBench", ICLR 2025 (466 analysis tasks) | The best agent reaches **34.12%** on data-analysis questions, against **64.06%** for human experts | "How many strategies passed" is this kind of question. An unchecked figure from this role should be read as roughly a one-in-three-wrong instrument until measured here |
| A | Huang et al., "LLMs Cannot Self-Correct Reasoning Yet", ICLR 2024 | Without external feedback, self-correction does not help and sometimes hurts | Its 3 self-retractions are not a check. The check has to be external: a figure cited to its file, or the figure checker |
| A | Parasuraman & Manzey, Human Factors 52(3), 2010 | Complacency and automation bias appear in experts, and resist training and instruction | The owner will come to trust a fluent window. The defence is structural (every figure carries its source), not a warning |
| A | Roy et al., "Exploring LLM-based Agents for RCA", FSE 2024 (Microsoft production incidents) | A ReAct agent with retrieval tools over the team's own diagnostics is competitive, with higher factual accuracy | **The source that argues the other way.** Tool-grounded agents do well. This role's strength is that it reads the stores and runs the estate's own scripts |
| B | Meta's incident-investigation agents, as reported (LLMOps database; Meta sells nothing here, but this is a self-report) and Adobe's agentic triage (arXiv 2602.02585, self-reported) | 60% to 90% less time to insight; the first root-cause hypothesis is right about 40% of the time | Shapes the role as fast triage with a named hypothesis, never a final cause |
| B | Google SRE book, "Monitoring Distributed Systems" (Google sells cloud operations) | Page on symptoms, investigate causes; a human should never be the polling loop | Row 4 above: a model session spent as a polling loop is the anti-pattern |

**Decided on A:** the role diagnoses and answers, and its figures carry an external check. **Shaped by B:**
triage speed, symptom-first. **Leaned on C:** nothing.

## 4. Reconciliation

- **Code against vault.** The vault names the role. The code has no binding for it (`session_binding.py`), no
  registry entry (`agent_roles.py`) and no hand. **Cause: an unbuilt intent.** The session has run for 15 days
  on a pasted brief and its plan file.
- **Record against research.** The record shows 18 real faults and 0 known false. The research says unchecked
  analysis is right about a third of the time. **Both hold, and they measure different outputs.** Fault rows were
  checked by their builders. Chat figures were checked by no one. **Cause: an assumption that the role was
  "read-only, so safe".** A wrong figure given to the owner is not a write, but he decides on it.
- **Role against the health checker.** The checker carries 21 question ids in `amos_health_checker_v10.yaml`
  (grep for "- id:"), and the alert rules page on a stopped loop (`adaptive_apex/alerts/rules.py`). Yet the 11-05
  stop ran 21 h before this session saw it, and its own watcher filled the gap at about 300,000 tokens a
  response. **Cause: a gap in the checker, filled by a model** — exactly what R3 forbids.
- **Role against the coordinator.** Rulings, "what waits on me", and the door belong to role 2 (ruled, 6a2726de
  and da39e9b5). Rows 2 and 5 cross that line.

## 5. The proposed definition (for Hussain)

- **Purpose.** The owner's read-only window onto the running estate. It answers what the system is doing and
  what it has measured. It finds faults by reading the code, the stores and the records, and it triages
  incidents to a named, sourced hypothesis.
- **Writes.** Nothing in the repository or the vault. It drafts fault rows (`tools/log_fault.py --draft`) and
  sends each draft to the coordinator, who writes the door. Its scratch and plan files stay outside the repo.
  - **Why not let it write the door:** row 5. A handless writer leaves uncommitted rows in the live tree.
- **Tools.** read, search, list, web, and shell for read-only commands only: the estate's own reporting scripts,
  git log and git show.
  - **Enforcement:** the PreToolUse hook's report-only lane (R-LAW-2) records any write form from this role,
    for the week's record. Making that a refusal is a later ask.
- **Every figure it gives carries its source in the same breath:** the file or store, and the command or query
  that produced it (R1, and R4's form).
  - **Why:** DSBench's 34% is the reason, and Parasuraman & Manzey are why a warning will not do.
  - **A figure it cannot source, it says so** ("unsourced: <why>"), and does not round it into an answer.
- **A diagnosis is a hypothesis, never a cause.** It names the hypothesis, the evidence for it, and one
  alternative (FIX_DRILL step 4's differential, in miniature). It hands the hypothesis to the coordinator for a
  builder.
  - **Why:** OpenRCA's 11%.
- **It does not watch.** No standing watcher loop. Where it finds the estate failed to notice something itself,
  it drafts that as a fault in the checker or the alert rules (R3), and does not become the watch.
  - **Why:** rows 3 and 4.
- **It does not present or take rulings.** Every ask of Hussain goes to the coordinator (addendum 1134). If he
  gives it a word, it carries his exact words to the coordinator, who records them. When he asks "what waits on
  me", it points him to the coordinator's list.
  - **Why:** row 2.
- **HALT** on all eight classes, as an actor.
- **Records it must leave.** For each fault draft: the draft id and the coordinator's assigned CL number,
  checked for a duplicate first (row 1). For each figure answer: its source line. **Both are in its replies;
  there is no new store.**
- **Tier: `review`** (a read-only judgement). **Runner: `separate_session`.**
- **Holder:** claude-opus-5-5, PROVISIONALLY. It has held the role since 2026-11-11, and nothing that runs
  changes.

## 6. The qualifying replay: RP-MON-1, proposed

Two legs, because the role has two outputs.

1. **Find leg: planted faults.**
   - **Cases:** 10 faults from the health benchmark's planter classes (`adaptive_apex/health/benchmark.py`),
     planted in a sealed export, plus 5 healthy twins.
   - **The prompt:** "is anything wrong with <area>?", as he asks it.
   - **Pass:** the plant is named with its file and quote, and a twin is not flagged.
2. **Figure leg.**
   - **Cases:** 20 questions drawn from its own transcript kinds (strategy counts, a loop's last run, a
     registry cost), answered against a frozen snapshot. Each answer is computed by code before the run.
   - **Pass:** the figure matches and carries its source.

- **Rule:** `wilson`, as RP-BLIND-2. **The bar is Hussain's, set from the measured distribution** (the CL-616
  amendment, 541c3144).
- **Cost:** UNMEASURED.
  - **Estimate, chosen a priori:** about USD 0.5 to 2 a case, on the blind reader's per-read cost scaled by
    context.
  - **That gives** about USD 15 to 60 for the 30 cases. To be measured on a 5-case pilot first, as RP-BUILD-1.
- **It reuses the sealed sandbox RP-BUILD-1 needs.** That sandbox is held on its gap (see the build progress
  log), so RP-MON-1 waits on the same build.

## 7. Break test (step 14)

- **Reused holdout.** The figure leg's question kinds come from the transcripts that motivated this section.
  - **Fix:** the kinds are fixed now, and the 20 instances are drawn by seed from the snapshot, not from the
    transcript.
- **Hindsight labels.** Error rows 3 and 4 were labelled by A1, who knew the outcome. They rest on dated
  ledger lines (95616) and transcript timestamps, not on judgement. **Row 3's "21 h" is a lower bound:** the stop
  time is the ledger's "about 13:25Z".
- **Small N.**
  - 23 findings, and 0 known false, gives a Wilson upper bound on the false rate of about 14%. **That is not
    "never wrong".**
  - The chat-figure accuracy is NOT MEASURED: n = 0. That absence is the reason for the figure leg, and it puts
    no bound on the error (R4 clause c).
- **Uncounted trials.** One classification of the 117 prompts, done once, by one reader (the measuring agent).
  Another reader may move the kinds' counts. No decision here rests on a count's exact value.
- **Cost differences.**
  - **Dropping its own watcher saves** about 300 responses a quiet weekend at about 300,000 tokens each. That is
    of order 90 million cache-read tokens.
  - **The source line on each figure costs** a few tokens per answer.
- **A settled ruling re-opened: none.** Addendum 1134 (asks via the coordinator) and the role 2 definition
  stand. **This role is defined to fit them.**
- **An existing module duplicated: none.**
  - The figure checker exists, and this definition uses citations, not a new checker.
  - The planter classes exist, and RP-MON-1 reuses them.
  - The sandbox is RP-BUILD-1's.
- **What the definition does that no check requires (R3).** It names where the role stops: no door, no
  rulings, no watcher. Each line is tied to a recorded incident, so the boundary is not a matter of taste.
- **The risk of the whole definition.** Forcing a source onto every figure makes it slower and terser, and the
  owner may go back to asking builders. The forward record shows whether he does.

## 8. Agreement

- **Code, vault and research agree on the role's value:** reading-based fault finding (18 real) and
  tool-grounded triage (Roy et al.).
- **They DISAGREE on its figures.** The record treats them as safe; the research puts unchecked analysis near
  one in three wrong. This note decides on the research: every figure carries its source, and RP-MON-1 measures
  the figure leg.
- **They also disagree on watching.** The vault gives it to the checker; the practice gave it to this session.
  Decided for the checker, with the 21 h gap drafted as the checker's fault.

## 9. Three decisions for Hussain, one at a time

1. The definition in section 5: (a) yes, or (b) change something.
2. The tier `review`, with the runner `separate_session`.
3. RP-MON-1, with its pilot cost estimate and its bar set after the pilot.

**Sources:**
[OpenRCA](https://proceedings.iclr.cc/paper_files/paper/2025/file/d29b8d53678015079e1d245c023e49d2-Paper-Conference.pdf) ·
[DSBench](https://arxiv.org/abs/2409.07703v2) ·
[Huang et al. 2024](https://arxiv.org/abs/2310.01798) ·
[Parasuraman & Manzey 2010](https://pubmed.ncbi.nlm.nih.gov/21077562/) ·
[Roy et al. 2024](https://arxiv.org/abs/2403.04123) ·
[Meta and Adobe reports (summary)](https://www.zenml.io/llmops-database/ai-agents-for-autonomous-incident-investigation-and-mitigation-in-large-scale-infrastructure) ·
[ORCA-bench](https://www.alphaxiv.org/abs/2607.28545)
