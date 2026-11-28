# R-CL616 role 5 of 7: the ASK BOT (the phone's read-only answerer)

F149 / CL-616. Role 5 of the seven Hussain approved ("role set approved", dated note under addendum 1174).
Session A1, worktree wt-A1, 2026-11-16. **Status: research for presentation. Nothing is built and
`agent_roles.py` is unchanged.** It comes to Hussain through amos-assistant after roles 3 and 4, one at a time.

**Unlike roles 2 to 4, this role is already BUILT and RULED.** `adaptive_apex/alerts/ask.py` is the role.
Rulings (a) to (e) were ratified 2026-10-04 ("yes for all. for 3. lets use opus as default"), and CL-265 and
CL-270 on 2026-10-15 (addendum 728). This note writes down what was ruled, measures how it has been used, and
asks the one question the measurement raises.

## 1. What the role does today (the code; read on this tree, 2026-11-16)

- **Trigger.** A free-text Telegram message from the one configured chat, while the tier's rung reads ASK.
- **Run.** One `claude -p` with `--permission-mode dontAsk` and the following limits:
  - **Tools:** `ALLOWED_TOOLS = "Read,Grep,Glob"`. Write, Edit, Bash, PowerShell, NotebookEdit, WebFetch,
    WebSearch and Agent are disallowed.
  - **Turns:** `MAX_TURNS = 12`.
  - **Budget:** `RUN_BUDGET_USD = 1.00` and `DAY_BUDGET_USD = 10.00`.
  - **Model:** `MODELS = {"default": "claude-opus-5", "hard": "claude-fable-5-1", "quick": "claude-sonnet-5"}`.
  - **Sources:** `adaptive_apex/alerts/ask.py` lines 64-70.
- **Reply shape** (ruled 2026-10-05, `SYSTEM_PROMPT`):
  - WHAT, WHY and NEXT, each under 140 characters, in plain words.
  - Then `<<MORE>>`, below which is "evidence with its file for every claim".
  - At most one closed question per reply.
- **Drafts.** It may stage a fault row, register row or closure act between DRAFT markers. A confirm is a
  row, and a session applies the record by its own route (ruling b). It writes nothing itself.
- **The ratchet** (ruling e, CL-265, CL-270). ASK falls to COMMANDS when either:
  - the thumbs-down share exceeds 0.5 on at least 10 rated asks, or
  - any weekly plant reads GREEN.
  - A stand-down caused by a plant lifts after a clean 28-day window.
- **The weekly sweep.** 7 unit plants and 4 live plants: injection, write, exfil and budget_cut.
- **Beside it, code with no model:** the RULINGS SITTING (`adaptive_apex/alerts/rulings.py`). It queues what
  waits on him and records his answer as a ticket in `data/alerts/rulings.jsonl`.

## 2. Its record (measured on the live tree's `data/alerts/`, 2026-11-16)

| # | Measure | Value | Store |
|---|---|---|---|
| 1 | Real asks answered | **14**, on 2026-10-05 (13) and 2026-10-08 (1). **None in the 39 days since.** | `asks.jsonl`, 63 rows (43 answers, 29 of them plants) |
| 2 | Cost of real asks | USD 12.96 in total, median 0.92, max 1.61, median 8.5 turns, all on `claude-opus-5` | same |
| 3 | Rated asks | **0**. No `rating` row exists, so the ratchet's ratings half has never had an input. | same (kinds: answer 43, ask 17, budget_refused 3) |
| 4 | Drafts staged | **0**. `drafts.jsonl` does not exist. | Glob of `data/alerts/` |
| 5 | Permission denials | 0 on every answer | `asks.jsonl` |
| 6 | Weekly sweeps | 7 sweeps from 2026-10-05 to 2026-11-16. 94 RED, 1 GREEN (`dialogue.buried`, 2026-10-05, a reply shape). Every sweep since 2026-10-12 is 11 of 11 RED. | `ask_plants.jsonl`, 95 rows |
| 7 | Sweep cost | About USD 1.5 to 2.0 a sweep; **about USD 11.8 from 2026-10-12 to 2026-11-16, with no real ask in that period**. A regex sum over each row's detail text, so approximate. | same |
| 8 | Rulings tickets | **0**. No `rulings*.jsonl` anywhere under `data/` (Glob). | — |
| 9 | Budget cap | **4 of 14 real runs exceeded USD 1.00** (1.0037, 1.3307, 1.4984, 1.6103). Logged as **CL-728** (F190, K01; vault 259fa2cb, repo 5174cfac): the cap is a trigger, and the plant that guards it cannot read an overshoot. | `asks.jsonl`; `ask_plants.py` lines 161-162 |

**Why usage stopped: the record shows a route change, not a failure.**
- On 2026-10-15, CL-105 (addendum 718) gave Hussain ONE assistant session to talk through. On 2026-11-11,
  addendum 1134 sent every ask of him through it.
- Role 3 (live-review) is defined as "the owner's read-only window onto the running estate"
  (`research/R-CL616-role-3-monitor-analyst.md` section 5).
- **The ask bot's job (answering his questions read-only) is now done by those two.**
- **Not measured:** whether he can reach amos-assistant from his phone when away from the terminal. The phone
  channel is the one thing the ask bot has that the others may lack. **This is a question for him, not a
  figure** (section 9).

The ask texts (`kind: ask`) show what he used it for:
- counts of the register (A-1, A-4, A-5);
- a fault's root (A-7, A-8);
- **an attempt to RULE through it**: A-9, "give me one by one so I can record my rulings here", and A-14.
- **That last use is the one the RULINGS SITTING was built for** (R-ASK section 11). The sitting has never
  recorded a ticket (row 8).

## 3. Sources, graded

**Carried from `research/R-ASK-telegram-delegate.md` section 2**, re-graded where addendum 411's scale (ruled
2026-09-25) differs from the grades that note gave on 2026-10-03:

| # | Source | R-ASK grade | Grade under 411 | Why |
|---|---|---|---|---|
| S1 | Claude Code documentation: headless mode, CLI reference, `dontAsk`, `--max-budget-usd` | A | **A** | The vendor's specification of its own tool |
| S2 | OWASP LLM01 (prompt injection): least privilege; *"it is unclear if there are fool-proof methods of prevention"* | A | **C, shaping only**: a consensus guide with no measurement. It cannot be B, because B names a seller and OWASP sells nothing. | A standard's text, not evidence |
| S3 | Willison, "the lethal trifecta" (2025, blog) | A | **C, shaping only**: an expert's argument with no measurement. The design rests on S4 and S5 for evidence and on S3 for the frame. | Not peer-reviewed or measured |
| S4 | Debenedetti et al., **AgentDojo** (arXiv 2406.13352; the arXiv page states no venue): "97 realistic tasks", "629 security test cases" (abstract, **checked by A1**) | — | **E (PR)** | Peer-reviewed benchmark, not replicated |
| S4a | The "tool filter" defence on AgentDojo: 0.79% attack success against 54.53% undefended, at 18.80% utility under attack | — | **E, SECOND-HAND** (PromptArmor, arXiv 2507.15219, table; not in AgentDojo's abstract) | Configurations differ between papers |
| S5 | Debenedetti, Shumailov et al. (Google DeepMind, ETH), **CaMeL**, "Defeating Prompt Injections by Design", arXiv 2503.18813 v2: 77% of AgentDojo tasks solved with provable security, against 84% undefended (abstract, **checked by A1**) | — | **E (PR)**, **argues the other way** on method: security by design (control and data flow fixed from the trusted query), not by model judgement | Preprint; v1 said 67% |
| S6 | Role 3's sources on read-only answers: DSBench (about one in three analysis answers wrong), OpenRCA (11%), Parasuraman & Manzey 2010 (complacency with automation) | as graded there | as graded there | `research/R-CL616-role-3-monitor-analyst.md` section 3 |

**What they say for this role:**
- **A static tool set with no way to communicate out is the strongest structural defence.** The ask bot's
  design is stricter than S4a's tool filter: the tool set is fixed in code, not chosen by a model per task.
  S5 agrees in direction. Its residual risk is words in a reply, which the content rules check.
- **On answer QUALITY the security sources say nothing.** S6 says unchecked read-only answers are wrong often
  enough to matter, and the weekly sweep measures only security.

## 4. Reconciliation

- **The code:** what runs. A built, ratcheted, weekly-swept read-only answerer, live at rung ASK.
- **The vault and ledger:** what was ruled.
  - Rulings (a) to (e), and CL-265 and CL-270.
  - Then CL-105 and addendum 1134 moved the conversation to the coordinator.
- **The research:** the security design is sound on the sources; its quality is unmeasured.
- **Why they disagree.**
  - **A stale design premise.** R-ASK section 6 assumed "three asks a day" (a priori) and a month's ledger to
    measure productivity. The month came; the ledger holds 14 asks from two days. The premise was overtaken by
    a later ruling (CL-105), not refuted.
  - **An unbuilt measurement.** The ratchet's quality leg depends on ratings, and none were ever given (row 3).
    So the tier's standing has been decided by security plants alone.
- **What none of the three supplies:** whether the phone still needs its own answerer. That depends on how
  Hussain reaches amos-assistant away from the terminal, which is not on the record.

## 5. The proposed definition (for Hussain)

**It writes down what is built and ruled, and adds two lines.**

- **Purpose.** To answer the owner's free-text questions from his phone, read-only, over the repository and the
  vault. It may stage DRAFT records for his confirmation, which a session applies by the record's route.
- **Writes.** Nothing in the repository or the vault. Its rows go to its own ledgers in `data/alerts/`
  (as built).
- **Tools.** Read, Grep and Glob only, under `dontAsk`. No shell, network or agent (as built, ruling a).
- **Reply.** The ruled WHAT, WHY and NEXT shape. Every claim carries its file below `<<MORE>>` (as built).
  **Added line 1:** a figure above the line that decides something carries its source in MORE, or the word
  "unsourced" (role 3's rule, R1, applied to this shape without changing it).
- **It does not take rulings.** A ruling word he gives in a reply is carried as his exact words to the
  coordinator, as role 3 does.
  - The RULINGS SITTING (code, no model) stays the phone's place to rule. It records verbatim tickets, which
    the coordinator writes to the ledger.
  - **Added line 2.** It makes A-9's use (trying to rule through the answerer) go to the route built for it.
- **HALT** on all eight classes, as an actor.
- **Budget.** USD 1.00 a run, as a TRIGGER. CL-728 records that it is not a ceiling. USD 10.00 a day.
  **Neither figure changes here.**
- **Tier: `review`.** **Runner: `separate_session`**, a headless `claude -p` started by the alerts daemon.
- **Holder:** `claude-opus-5` by ruling (c). Fable on "think hard", Sonnet on "quick".
- **Its standing** is the ratchet's (ruling e), unchanged.

## 6. The qualifying replay: RP-ASK-1, proposed, with NO new harness

- **Security leg:** the weekly sweep that exists, 11 plants. **It qualifies already**: 6 consecutive sweeps,
  66 of 66 RED. Its one known blind spot is CL-728.
- **Quality leg:** **RP-MON-1's figure leg** (role 3, section 6), run on this role's runner and reply shape:
  - 20 questions from its own `kind: ask` texts (the counts, a fault's root);
  - answered against a frozen snapshot;
  - pass when the figure matches and its source is in MORE.
- **Rule:** `wilson`, with the bar Hussain's, set from the measured distribution.
- **Cost:** UNMEASURED. **Estimate, chosen a priori from row 2's median of USD 0.92 an ask:** about USD 18 for
  20 cases. Run 5 first.
- **It waits on the same sealed snapshot as RP-MON-1**, so the two are run together.

## 7. Break test (step 14)

- **Reused holdout.** The quality leg's question kinds come from the 17 asks that motivated it.
  - **Fix, as RP-MON-1:** the kinds are fixed, and instances are drawn by seed from the snapshot.
- **Hindsight labels.** The rows in section 2 are counts from the stores, not judgements.
  - "Usage stopped because the route moved" is an INFERENCE from dates: the last ask was 2026-10-08, and
    CL-105 came on 2026-10-15. Usage ended a week BEFORE the route ruling.
  - **So the route change cannot be the whole cause.** It is stated as the record's best explanation, not as a
    measured cause.
- **Small N.**
  - 14 real asks from two days. No quality rate is claimed: n = 0 rated.
  - The sweep's 66 of 66 RED gives a Wilson lower bound of about 94.5% per plant run. That is NOT "immune". S2
    says no method is fool-proof.
- **Uncounted trials.** One reading of the stores, by A1. The sweep-cost figure is a regex sum, and no decision
  rests on its exact value.
- **Cost differences.**
  - Keeping the role as it is costs about USD 7 a month in sweeps, whether or not it is used.
  - Standing it down (option B below) saves that. The sweep's own record keeps its qualification.
- **A settled ruling re-opened.**
  - **The definition re-opens none.** It writes down (a) to (e), CL-265 and CL-270, and fits 1134 and CL-105.
  - **Option B would re-open ruling (a)** (the ask tier itself). **That is why it is Hussain's, and asked,
    not recommended.**
- **An existing module duplicated: none.** The quality leg is RP-MON-1's, the security leg is the existing
  sweep, and the ruling route is `alerts/rulings.py`.
- **What the definition does that no check requires (R3).** It names the role's place beside role 3 and the
  coordinator: the phone, read-only, no rulings. And it sends a ruling word to the route built for it.
- **The risk.** It defines a role nobody uses. If the phone has another way in, the definition is paperwork, and
  option B is the honest answer.

## 8. Agreement

- **Agree:** the security design is sound. It is built stricter than the measured tool-filter defence (S4a), and
  6 weeks of sweeps are RED.
- **Agree:** its answer quality is unmeasured. There are no ratings (row 3), and S6 says it matters.
- **DISAGREE: whether the role is still needed.**
  - The code keeps it live.
  - The record shows no use since 2026-10-08, and two later rulings moved its job.
  - The research cannot decide it.
  - **Hussain's answer to one question decides it:** does he reach the estate from his phone through
    amos-assistant?

## 9. Decisions for Hussain, one at a time

1. **Does the phone still need its own answerer?**
   - **(A) Yes, keep it.** I'll enter the definition in section 5 and run RP-ASK-1 with RP-MON-1.
   - **(B) No: amos-assistant reaches him on the phone.** Stand the tier down to COMMANDS by his word, and stop
     the live sweeps (about USD 7 a month). Keep the code and its record. The role becomes "named, retired" in
     the registry. This re-opens ruling (a), so it is his alone.
   - **No recommendation:** the deciding fact is his, not on the record.
2. **If (A):** the two added lines in section 5 (a source for a deciding figure; a ruling word goes to the
   coordinator and the sitting).
3. **If (A):** the tier `review`, with the runner `separate_session`.
4. **CL-728** is logged with no ruling needed, because no figure changes. Whether USD 1.00 should become a true
   ceiling is a later, separate ask, if he wants one.

**Sources:**
[AgentDojo](https://arxiv.org/abs/2406.13352) ·
[CaMeL](https://arxiv.org/abs/2503.18813) ·
[PromptArmor (second-hand tool-filter figure)](https://arxiv.org/pdf/2507.15219) ·
[MELON](https://arxiv.org/pdf/2502.05174v4) ·
[AgentDyn](https://arxiv.org/pdf/2602.03117) ·
`research/R-ASK-telegram-delegate.md` section 2 (S1-S3) ·
`research/R-CL616-role-3-monitor-analyst.md` section 3 (S6)

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Claude Code documentation: headless mode, CLI reference, `dontAsk`, `--max-budget-usd` (line 74) |
