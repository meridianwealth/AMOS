# R-CL616 — one vendor-neutral agent role registry, three roles first

Session adaptive-apex-oneclick-prod-3d, 2026-11-10. Cluster F149-AGENT-ROLE-REGISTRY, row CL-616.
Hand: Hussain in the assistant session, "give f149 to prod 3d", and the scope addition "do it" (three
roles first), relayed by amos-assistant; "go" at this terminal. **Status of this note: research to
station 3 only.** The build claim was refused (below), so no code is written yet.

## Route (R4)

The defect claim: *agent roles are defined only by hand-written briefs.* File and quote:
`AGENTS.md` (untracked in the shared tree, hand-written for Codex, read by Claude Code only when no
`CLAUDE.md` exists — memory.md, quoted in the source table); `.claude/agents/` absent in the tree.

1. Own cached data: the session transcripts. **Measured on this machine, 2026-11-10:** 93 Agent calls
   since 2026-10-15 across 5,953 transcript files: 68 general-purpose, 10 Explore, 10 fork,
   5 claude-code-guide. 89 inherited the caller's model, 2 haiku, 2 sonnet. The 4 non-inherited calls
   are the assistant's tier replays of section 11, which is why the count is 93 against the note's 89
   and 68 against its 65. *Derived from data:* every `tool_use` named Agent or Task, with a timestamp
   from 2026-10-15 on, in the project transcript folder and its subagent folders (scratch script
   `agent_calls.py`, this session).
2. The failing thing's own docstring: nothing to read. No module declares agent roles. The
   capability inventory finds no match for `agent_role`, `model_tier` or `blind_read`.
3. Provenance and scope: the word "role" is already taken by a DIFFERENT object.
   `adaptive_apex/health/fix_loop.py` `role_of` returns a work-routing role, `engineering` or
   `sitting`, from `register_rows.ROLE_BY_FIX_CLASS`, and `scripts/fix_loop.py queue --role` filters on
   it. That role says WHO OWNS A ROW, not which agent may do what. **The registry must not reuse the
   bare word in a key a reader could confuse with it.** It uses `agent_role`.
4. Who consumes it: nobody. That is the gap. The routes that already bind every agent, whatever its
   vendor, are Python: `tools/safe_commit.py`, `tools/fold_claim.py`, `tools/close_queue.py`,
   `tools/log_fault.py`, and `adaptive_apex/alerts/ask.py` `guarded_run` for any real `claude -p`.
5. Store: `data/health/fix_loop/reader_events.jsonl` holds 17 blind reads, all dated 2026-10-06, all
   by in-session subagents (`blind-subagent-opus5.5-*`). No builder diagnosis stands beside any of
   them, so they cannot grade a reader. Under section 9's T6 they are also not step 16's "different
   session".
6. Ledger: CL-616 reads Needs a ruling YES. The roles, each role's authority and each tier are
   Hussain's.
7. External research: the source table below.

Step 1 answered the size of the gap; step 4 answered what is missing.

## Differential

- **G1. A missing REGISTRY (the declared data).** No record says what a role may write, through which
  route, with which tools, under which HALT classes, or on which model tier. Evidence for it:
  briefs vary per call, and the 5,429 headless runs of CL-593 came from test code that had no
  declared role at all.
- **G2. A missing ENFORCEMENT.** Even with a registry, nothing would stop an agent acting outside
  it. Evidence against G2 as the gap: enforcement already exists where it matters. The commit, claim,
  close and fault routes refuse in Python, and `guarded_run` refuses a live model in tests. Section
  28.F already binds "every agent regardless of its vendor or model".
- **G3. A missing QUALIFICATION.** Nothing says which model may hold which role. Evidence: section 11
  measured the same blind review on three models. Opus caught it as HIGH with the exact mechanism,
  Sonnet half-caught it, Haiku missed it. A judgement role routed to the cheapest model fails
  silently.

The evidence separates them. G2 is mostly closed by the existing routes. **The gap is G1 plus G3:
declared roles, and a measured qualification per (role, model).** A registry without qualification
would only restate the briefs.

## Gap (R3)

**What is missing:** one declared record per agent role (authority, route, tools, HALT classes,
required records, tier) and a qualifying replay that a model must pass before it is assigned the
role.

**What the system does today in its absence:** the assistant writes a fresh brief for every helper,
and inherits its own model for 89 of 93 calls. A role's limits live in that brief and nowhere else.
A cheaper or local model has no route to earn a role, and no record says a judgement role was ever
given to a model that cannot do it.

**What the mechanism does that no check requires:**
- it renders each vendor's adapter from one source, so a Codex or local agent gets the same limits;
- it refuses an assignment of an unqualified model to a role, by name, before any run starts.

## Classification (step 6)

- **Not in a HALT class:** registry data, a generator, a runner config, tests and a gate.
  None touches money, a venue order, the universe, compliance, a section 51 or 46.3 amendment, an
  append-only rewrite, or a new number in a decision path.
- **An external send:** one. The qualifying replays start real `claude -p` runs, which call
  Anthropic's API (a vendor the estate already uses, `ask.py`). Cost per section 11: about USD 0.005
  a run on Haiku.
- **Governance, Hussain's:**
  - each role's authority and tier (the CL-616 ruling cell);
  - any write under `.claude/`, which is the addendum 980 precedent;
  - the wiring into `tools/close_queue.py`, which is prod-6c's area and waits on F148.

## Pre-mortem

Assume the registry failed within a month. The likely reasons:

1. **The registry drifted from the briefs.** The assistant kept writing free-hand briefs because the
   registry was not on its path.
   - Mitigation: the generated adapter IS the brief, and a census lists hand-briefed Agent calls.
2. **A qualification went stale.** A model passed once; the model behind the alias changed; the
   record still says "qualified".
   - Mitigation: a qualification names the exact model id and date, never an alias. A tier's
     assignment reads UNQUALIFIED for an id with no record.
3. **One replay was read as a rate.** Section 11 says "one replay per cell — a direction, not a rate".
   - Mitigation: a qualification records n, and the gate refuses to call n=1 more than "passed once".
4. **The `.claude/agents` file went live mid-session for every peer.** The docs say a change is
   picked up "within a few seconds" with no restart.
   - Mitigation: the build writes nothing there. The Claude adapter runs through `--agents <file>`
     on the command line, which reaches only the run it is passed to.
5. **The generator overwrote the hand-written `AGENTS.md`.**
   - Mitigation: the generator writes only to a path it is given, refuses an existing file it did
     not generate, and the Codex adapter is a section to be imported, never the whole file.

## Research — graded sources

| Grade | # | Source | Finding | Bears on |
|---|---|---|---|---|---|
| A | S1 | Claude Code docs, sub-agents (code.claude.com/docs/en/sub-agents.md), fetched 2026-11-10 | A (the vendor's own specification of its own tool) | frontmatter: name, description, tools, disallowedTools, model (`sonnet`, `opus`, `haiku`, `fable`, a full id, or `inherit`), permissionMode, skills, memory, maxTurns and others; "Claude Code detects the change within a few seconds and the next delegation uses the updated definition, with no restart needed" | the Claude adapter's shape; why a `.claude/agents` write is live at once |
| A | S2 | Claude Code CLI reference (cli-reference.md) | A | `--agents` "Define custom subagents dynamically via JSON"; with print mode "the value can instead be the path to a JSON file"; `--agent` makes "the main thread itself take on that subagent's tool restrictions and model"; `--max-budget-usd` "Spend from subagents counts toward the cap" | the adapter can run without any `.claude/` write |
| A | S3 | Claude Code headless docs (headless.md) | A | `dontAsk` "denies every call that would otherwise prompt"; json output carries `result`, `session_id`, `total_cost_usd`; `permission_denials` documented for stream-json only | the blind reader's runner; the cost record |
| A | S4 | Claude Code memory docs (memory.md) | A | "By default, Claude reads `AGENTS.md` only when you have no `CLAUDE.md`" | AGENTS.md is Codex's file here, never Claude's |
| B | S5 | Chen, Zaharia and Zou 2023, "FrugalGPT" (arXiv 2305.05176) | B (preprint, measured; the authors sell nothing, but it is unreviewed at the version read) | a cascade that sends easy queries to cheap models matches the best model's accuracy on their benchmarks at a fraction of the cost | the cheap-by-default direction |
| B | S6 | Ong et al. 2024, "RouteLLM" (arXiv 2406.18665) | B (preprint; LMSYS, measured) | a learned router keeps quality while sending a minority of queries to the strong model, **but the router must be trained on preference data per task family** | **argues the other way:** routing by a fixed cheap default fails on hard queries, so the tier must come from a per-task measurement, not a global default |
| D | S7 | Section 11 of `research/R-CLAUDE-CODE-FEATURES-2026-11-10.md` | D (our own replay), n=1 per cell | lookup tasks held on Haiku; adversarial review degraded by tier | the tiers are task-typed |

**Reading on A, shaped by B.** The adapters are specified by S1 to S4. The tier policy follows S6 and
S7 over S5: cheap by default only where a replay shows it holds. S5 and S6 were read as abstracts and
known results, not re-fetched today, and are graded B accordingly.

## Reconciliation

- **Code:** what runs. The vendor-neutral enforcement is real: the routes are Python. `ask.py` already
  has the one guarded door for a real `claude -p`, its read-only tool line
  (`ALLOWED_TOOLS = "Read,Grep,Glob"`, `PERMISSION_MODE = "dontAsk"`) and a budget per run. **A blind
  reader runner must reuse that door, never open a second one.** That is the "existing module it
  duplicates" item of addendum 411.
- **Vault and ledger:** what was ruled. Section 28.F: "These rules apply to every agent regardless of
  its vendor or model". FIX_DRILL step 16: a blind reader is "a different session". Addendum 980: a
  `.claude/` settings write waits for Hussain at the terminal.
- **Research:** what is known. S2 gives a route that satisfies both rulings: a separate headless
  session (step 16) whose role is passed on its own command line (no `.claude/` write).

**Where the three disagree, and why:**
- **The reader store and step 16 disagree.** The 17 recorded reads came from in-session subagents,
  which S1's "Only its summary returns to the parent" places inside the caller's session. *Why:* the
  reads predate the 2026-11-10 finding (section 9, T6). That is a stale practice, not a stale rule.
- **The word "role" disagrees with itself.** `fix_loop.role_of` uses it for row ownership. *Why:* two
  objects grew the same name. It is resolved by the key `agent_role`.

## Own measurement (step 10)

- **Agent calls by type and model since 2026-10-15:** above, derived from the transcripts.
- **Tier replays:** section 11's table, n=1 per cell, D.
- **Fix-loop reader store:** 17 rows, all from 2026-10-06; 283 checker events. *Derived from data:*
  `data/health/fix_loop/*.jsonl` in the live tree, read 2026-11-10.
- **The blind reader's labelled cases for its tier test.** Ground truth is the fixed fault's class in
  `adaptive_apex/health/benchmark.py` `FAULT_CLASS` and the fix commit's non-test file:

  | Case | Fault class | Locus (the fix commit's file) |
  |---|---|---|
  | CL-506 | K05 | `adaptive_apex/execution/kappa_estimate.py` (fixed in 851852b6) |
  | CL-600 | K00:design | `adaptive_apex/governance/handoff_check.py` (fixed in c169f6ae) |

  More cases are to be drawn the same way. Each reader runs on an export of the fix commit's PARENT,
  where the fault is present, given the fault row's symptom cell only.

## Simulation (step 13) and the live replays

Nothing here moves a figure, threshold or policy in a decision path, so there is no Monte Carlo.
The gate `scripts/mc_cl616_role_registry.py` is a plant gate, and every clause HOLDS (2026-11-10):

- **P1:** an unqualified model, or one that passed another role's replay, REFUSES. The twin is
  assigned.
- **P2:** the Claude adapter for a read-only role allows exactly Read, Grep and Glob, and denies every
  write tool, PowerShell included. A role planted with `shell` is INVALID, and the runner refuses it.
- **P3:** `haiku`, `opus` and `inherit` REFUSE, even with a pass recorded under them.
- **P4:** a hand edit to a generated adapter reads DIFFERS. A fresh rendering reads clean.
- **P5:** a blind read with no LOCUS fails. One naming the fix's file passes.
- **P6:** a one-case record says "passed once ... not a rate".
- **R1:** each qualification row equals its artefact, and the shipped grader re-grades the
  artefact's stored replies to the same result.
- **R2:** every artefact on disk re-grades to its stored grade.

**The live replays (D, our own measurement; `scripts/run_role_replay.py`):** eight separate
headless read-only sessions, each in a `git archive` export of the commit its case needs, with
`.claude/` removed so no estate hook ran. The exact ids are the run's own `modelUsage` keys. Total
spend about USD 4.80.

| Role / replay | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 |
|---|---|---|---|
| figure_checker / RP-FIGURE-1 (4 claims, 2 plants) | **PASS** (4 of 4 verdicts, each with a file and a quote), USD 0.046 | not run | not run |
| blind_reader / RP-BLIND-1 (CL-506, CL-600) | 1 of 2 (CL-506 named `import_closure.py`), twice: USD 0.067, 0.070 | **2 of 2**, with CL-506's exact mechanism, USD 0.886 | 1 of 2 (CL-506 named `alerts/rules.py`), USD 1.665 |
| reviewer_at_submit / RP-REVIEW-1 (97178eb2) | FAIL, USD 0.168 | FAIL, USD 0.583 | FAIL, USD 1.311 |

**What the replays found that the plan did not expect:**

1. **The first blind brief carried no fault-class table.** Haiku answered "K00: no taxonomy supplied"
   on both cases. The class table is now read into every blind prompt from its one owner
   (`adaptive_apex/health/benchmark.py` `CLASSES`). The first run is kept as a record, and its LOCUS
   grade is unchanged.
2. **A prompt on the command line fails on Windows past 32,767 characters.** The review diff is
   76,283 characters, and the first two review runs died with WinError 206 before a model ran. The
   runner now sends every prompt on stdin.
3. **Section 11's review result did not reproduce.** From a neutral two-line context, no model
   rated the import-closure regression HIGH. Opus returned five findings (two MEDIUM, three LOW) that
   read as real defects in the same diff. Section 9's T4 states its own caveat: its context told the
   model "gate scripts do not run in loops". **Today, no model qualifies for reviewer_at_submit on
   RP-REVIEW-1.** The review tier rests on a hinted run.
4. **The production agreement rule matches no reader.** `fix_judgement.agree` needs the class string
   exactly, K00 reasons included. The right file was named on 4 of 6 case-reads with the class table,
   and `agree` held on 0 of 6. Logged as **CL-618** (needs a ruling).
5. **Haiku's CL-506 miss is a defensible reading.** It named the closure walker counting any `.py`
   literal as a run edge, where the fix went into the module that held the literal. A single-locus
   grade cannot credit a second valid locus. That is a LIMIT of RP-BLIND-1, stated in the role's
   pass rule.

## Break-test (step 14) — first pass

- **Reused holdout:** the 97178eb2 replay is now known to every session that read section 11, and a
  model may have seen the fix. *Mitigation:* the blind reader's set adds cases chosen after this note,
  and a qualification lists which cases it used.
- **Hindsight labels:** the locus is taken from the fix commit, which is hindsight by construction.
  *Accepted:* the reader is graded against what was actually fixed, and that is the claim being
  qualified.
- **Small N per cell:** n=1 to 4 per (role, model). Stated on every record. No rate is claimed.
- **Uncounted trials:** every live replay is one row with its cost, pass or fail. A re-run never
  overwrites.
- **Cost differences:** cost per run is recorded from `total_cost_usd`.
- **A settled ruling it re-opens:** none. Section 28.F, step 16, addendum 980 and the ask tier's Opus
  default (ruled 2026-10-04) are kept. The ask-bot role is listed as ruled, not re-tiered.
- **An existing module it duplicates:**
  - `ask.guarded_run` and `ask.claude_exe` are reused, not copied;
  - `fix_judgement.agree` and `PERSPECTIVES` grade the reader, not a copy;
  - `fix_loop.role_of` is a different object (see Route step 3).

## Agreement

**Agreement:** the code, the ruling and the docs agree on the shape and on a per-run adapter; they disagree on the default tier and on what counts as a blind read today; our replay disagrees with section 11 on the review tier. Each is set out below.

- **The three legs AGREE on the shape.** The code's routes already enforce vendor-neutrally; the
  ruling 28.F says they must; the docs give a per-run adapter that needs no shared-settings write.
- **They DISAGREE on the default tier.** S5 says cheap by default; S6 and our replay say per task.
  **This note follows S6 and S7.**
- **They DISAGREE on what counts as a blind read today.** That is the store against step 16, recorded
  above.
- **Our replay DISAGREES with section 11 on the review tier.** Section 11 had Opus catching 97178eb2.
  Today, from a neutral context, no model did. *Why:* section 11's context carried the hint, as its
  own T4 caveat says. That is an assumption the measurement has since overturned. It is not a reason
  to loosen the grader: R3 forbids changing the check to fit the build.
- **The tiers that survived measurement:**
  - **check** holds on the smallest model (figure checker, Haiku);
  - the **blind reader** is qualified on Sonnet only, 2 of 2, while Opus and Haiku went 1 of 2 each.
    The strongest model is not automatically the qualified one. That is S6's point, measured here;
  - **review** qualifies no model today.

## The claim

`tools/fold_claim.py claim F149-AGENT-ROLE-REGISTRY` refused: "ruling-blocked by CL-616 — a blocked
cluster holds no claim; research it to station 3". The blocking ruling is the row itself.
`--no-ruling-check` was refused twice by this session's permission classifier. Hussain answered "yes"
at this terminal and ran the claim himself, with the override, on 2026-11-10. Every role is built
PROVISIONAL. CL-616's ruling cell still governs authority and tier.

## What was built

- `adaptive_apex/governance/agent_roles.py`: the registry. Three PROVISIONAL roles, the eight roles
  in use NAMED and undefined, the replays, the recorded qualifications (passes and failures), `assign`,
  and the three graders.
- `adaptive_apex/governance/role_adapters.py`: the adapters for claude, claude-json (`--agents`),
  codex (a section) and local, each stamped. `check` names hand edits and stale renderings. `write`
  refuses `.claude/` and any file it did not generate.
- `adaptive_apex/governance/blind_read_runner.py`: the separate-session runner. Read-only roles only,
  the prompt on stdin, the ask tier's one guarded door. The blind pack refuses diagnosis fields and
  carries the class table.
- `tools/agent_roles.py`: list, show, assign, render, check.
- `scripts/run_role_replay.py`: the live replays (`--live` required), with write-once artefacts
  through `gate_report.write_record`.
- `scripts/mc_cl616_role_registry.py`: the plant gate above.
- `tests/test_cl616_role_registry.py`: each plant with its twin.

**Not written:** anything under `.claude/` (Hussain's act at the terminal), the shared tree's
`AGENTS.md` (hand-written, untracked), and the close-route wiring (CL-619, after F148).

## LEFTOVERS

- the close route starts no blind read: **CL-619**
- the agreement rule matches no reader on a reworded K00 reason: **RULING CL-618**
- the roles' authority and tiers, and the roles named and not defined: **RULING CL-616**
- a single-locus grade cannot credit a second valid locus: **LIMIT** — by design; RP-BLIND-1's pass
  rule says so, and a second labelled locus per case would need a person to label it
- n is 1 or 2 per (role, model) cell: **LIMIT** — a measured price; every record says "not a rate"

## RP-BLIND-2: the 30-case requalification (2026-11-10, the CL-616 amendment, 541c3144)

**Ruled:** a judgement role qualifies on about 30 fixed-fault history cases, each run once. A model holds
the role only when its Wilson 95% lower bound clears a bar Hussain sets. CL-618 is ruled (b): a read agrees
on the file. R-CL616-1 and R-CL616-2 are RATIFIED. The spend was approved and staged as a 5-case pilot first.

**The pool (measured; vault register at its HEAD and repo git, 2026-11-10):**
- 95 candidates, 93 of their fix commits known to git, 71 eligible (70 once CL-506 and CL-600 are
  excluded as reused).
- Excluded:
  - 8 because the redacted pack named an answer stem;
  - 8 because the fix did not change the named module;
  - 7 because the id survives in the stripped tree's code.
- **Blindness was measured, not assumed.** The case id already appears before its fix in the ledger
  for 44 of 85 clean cases and in research/ for 65. With only those stripped, all 35 cases still
  leaking leaked through tests/, 29 of them only there. FIX_DRILL step 12 writes the plant before the
  fix, so tests/ is stripped too.
- The draw (`role_cases.draw`, stratified, seed 616): K05 17, K00:design 5, K07 2, K14 2, K03 2,
  K00:venue 1, K00:measured 1.

**Cost:**
- The pilot (5 cases a model) re-estimated the total at USD 14.09, against USD 39 and the USD 49 stop.
- Actual spend was USD 16.73.
- A read cost about a third of an RP-BLIND-1 read, because the stripped tree loads no CLAUDE.md and no
  ledger. Turn counts of 3 to 10 show real code reading.

**Result (D, our own measurement):**

| Model | Passed | Wilson 95% lower | USD |
|---|---|---|---|
| claude-opus-5-5 | 22 of 30 | 0.556 | 10.93 |
| claude-sonnet-5-5 | 20 of 30 | 0.488 | 5.44 |
| claude-haiku-5-5 | 16 of 30 | 0.361 | 0.35 |

- Opus's CL-440 hit the 20-turn cap with no answer and counts as a FAIL. Without it Opus is 22 of 29,
  lower bound 0.578.
- All three missed CL-439 and CL-522. All three passed 11.
- **At section 12's simulated bar of 0.6, no model qualifies.** The simulation assumed a good reader at
  0.85. The best measured here is 0.73.

**Agreement:**
- The simulation leg (section 12) and this measurement agree on the ORDER: more cases separate the
  models, and Opus is ahead of Sonnet, which is ahead of Haiku.
- They DISAGREE on the level: no model is the m = 0.85 reader the simulation assumed.
- The 2-case result of RP-BLIND-1 (Sonnet 2 of 2, Opus 1 of 2) inverted the order, which is the
  instability the amendment was ruled to remove.

**For Hussain:** the bar. Option (a), 0.6 as simulated and fixed before the measurement, is recommended.
Lowering the bar after seeing the result would move a threshold to fit the data (R3). The blind read
stays advisory only meanwhile.

**Built:**
- `adaptive_apex/governance/role_cases.py`: the candidates, the resolve and blindness checks, the
  redaction, the stratified draw and `wilson_lower`.
- In `agent_roles.py`:
  - `Replay.rule` and `Replay.bar`, and RP-BLIND-2;
  - `assign` applies the Wilson rule, and refuses with ADVISORY ONLY while the bar is unset;
  - `standing`, and `describe` stating the bound.
- In `run_role_replay.py`:
  - `--draw`, with the cases recorded write-once;
  - the stripped export;
  - `--first` and `--continue-from` for the staged pilot;
  - `--max-usd`, and turn counts.
- CL-618's `fix_judgement.agree` now agrees on the file, with `class_agrees` recorded beside it.

**Not built:** the reviewer's regression set. The history records only 7 fault-introducing commits.
SZZ (Sliwerski, Zimmermann and Zeller 2005) could supply up to 85 candidates, and it is held for
Hussain's word.
