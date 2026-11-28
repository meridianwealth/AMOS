# R-CL619 — the close starts the blind read (F149 / CL-619)

Session A1, 2026-11-11, worktree wt-A1. F149-AGENT-ROLE-REGISTRY was re-handed from
adaptive-apex-oneclick-prod-3d to A1 on Hussain's brief pasted at A1's terminal ("Take cluster
F149-AGENT-ROLE-REGISTRY"). amos-assistant recorded the re-hand and confirmed that CL-619 was held only on
F148 (addendum 1122's LEFTOVERS), and F148 is CLOSED.

Sections 1 to 7 are the PRE-REGISTRATION. They were committed before the gate's first run. Section 8 onwards
was written after.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/blind_read_runner.py`, its own docstring:
*"THE WIRING into the close runner (`adaptive_apex/governance/close_queue.py`) is NOT here: prod-6c owns that
area and is on F148, and the step is agreed through amos-assistant after F148 lands."*

- Step 1 (our own data). `data/health/fix_loop/reader_events.jsonl` has 17 rows, the newest dated
  2026-10-06. Every one was written by an in-session subagent (its `gap` text says *"same-model sub-agent
  reader"*).
- Step 2 (its own docstring) says the wiring is absent, as quoted above.
- Step 4 (who consumes). `grep -rln blind_read_runner adaptive_apex scripts tools tests` finds only
  `scripts/run_role_replay.py`, `scripts/mc_cl616_role_registry.py` and
  `tests/test_cl616_role_registry.py`. Measured 2026-11-11 on wt-A1 at 0ed2d5ce. No close, no hook and no
  loop reaches it.
- Step 5 (the record of what happened). `data/health/fix_loop/agent_events.jsonl` holds 13 rows, every
  one `progressed` on an `H-` hand row. `adaptive_apex/health/fix_loop.py` says of those rows: *"The drill's
  judgement verbs (diagnosed, contracted, proved, recorded) stay on the checker's FX rows ... a CL build
  has not got. Stated out of scope here, not silently absent."*
- Step 6 (the ledger). The CL-616 notes under addendum 1122 rule that the blind reader is ADVISORY ONLY
  until a model clears a Wilson 95% lower bound of 0.60 on about 30 history cases. No model does (Opus
  22/30, lower bound 0.556). CL-618 rules that a read agrees on the FILE, with the class recorded beside it.

The claim survives every step: the runner is reached by nothing that a build passes through.

## 2. Differential

- **G1, the runner has no caller.** The runner exists and nothing in the close starts it. This is the
  row's own wording.
- **G2, step 16 has no requirement or record for a CL build at all.** `fix_judgement.blind_required` ranks
  only the checker's FX queue (the top quarter of 69 engineering rows; 17 read `NO_DIAGNOSIS` and nobody
  builds them). `fix_judgement.reader_event` refuses any row that is not a live FX row, so a CL row's read
  has nowhere to be written. A caller alone would have nothing to write to.
- **G3, the read cannot be blind at close time.** By then the fix is committed and the register row names
  its file, so a reader on the live tree is shown the answer.

**What separates them.** G2 is tested by the store: `reader_event` raises for `CL-619`, because it is not a
live FX row. G3 is tested by `role_cases.resolve`, which already builds a blind case from a FIXED row: the
parent of the fix, stripped of the ledger, research/, tests/ and every .md file, with exclusion where the
id survives. That makes G3 a solved sub-problem, reused here and not rebuilt. **G1 and G2 are both true**,
and wiring G1 without G2 would turn a K03 into a write that raises.

## 3. Gap (R3)

**What is missing.** For the work that actually happens, CL rows closed through `tools/close_queue.py`,
nothing runs a separate-session blind read, nothing records one, and nothing grades one against the fix
that landed. **What the system does today:** step 16 is skipped, or done by an in-session subagent, which
the Claude Code docs place inside the caller's session (grade B, below), and which the CL-616 measurement
showed shares no independence that can be checked.

**What the mechanism does that the check does not require.**
1. Every read is graded against the fix's own files (R-CL616-3's answer), so each close produces a FRESH,
   out-of-sample qualification case for the reader role. The RP-BLIND-2 draw cannot supply these: it is
   finite and reused.
2. Every case the close cannot read blind is recorded with its reason (the id survives in the tree, the
   pack names an answer stem, the fix changes no Python, the row is not folded). A skipped read is visible.
3. The spend is bounded per read, per close and per day, and refuses to start when no model is ruled.

## 4. Classification (step 6)

- No money path, venue order, universe or compliance change, and no §51 or §46.3 amendment.
- No append-only rewrite: one new append-only store.
- No external send: the model run goes through the estate's one guarded door, `ask.guarded_run`.
- **Model spend is Hussain's** (every CL-616 spend was approved by him: USD 39 for the pilot, about USD 61
  held for the reviewer). So the build ships with NO model ruled (`READ_MODEL = None`). The wiring, the
  plan and the record all run, and a read is recorded `NOT_RUN: spend not ruled` with its estimated cost.
  That is R-CL619-1, raised to Hussain through amos-assistant. It is a blank bracket, not a provisional
  that spends.

## 5. Pre-mortem

Assume this failed in a month. Why?

1. **The reads ran and nobody looked.** Mitigation: the close report prints a `BLIND READ` line per row.
2. **The forward record was used to qualify a model by peeking at a running Wilson bound.** Mitigation:
   the tally is recorded and never assigns a role. A forward qualification needs a pre-registered block
   (R-CL619-2), and the simulation in section 8 measures the inflation.
3. **The fix itself was wrong, so the label was wrong (hindsight).** A reopened row's read graded PASS
   against a wrong fix is a wrong record. Mitigation: each read records its fix commit, and the tally
   reads a row's newest fix commit only.
4. **The read leaked the answer.** Mitigation: `role_cases.resolve`'s exclusions are reused unchanged, and
   the export is `git archive` of the parent (no .git), stripped by `role_cases.strip_this`.
5. **Cost ran away.** Mitigation: per-read USD cap (`blind_read_runner.RUN_BUDGET_USD`), a per-close cap on
   reads, a daily USD cap read from the store, and a hard refusal when the model is None.
6. **The runner process died mid-read.** Mitigation: the read runs detached from the close runner, its
   intent is written before the model starts, and an intent with no result is reported as `DIED`.

## 6. Research, graded

| Grade | Source | Finding | Weight here |
|---|---|---|---|
| A | Basili et al. 1996, "The empirical investigation of perspective-based reading", Empirical Software Engineering 1(2) | Readers given distinct perspectives find more defects as a team than unfocused readers; replicated (Laitenberger et al. 2001) | Why the read carries a perspective (already in `fix_judgement.PERSPECTIVES`) |
| A | Knight & Leveson 1986, "An experimental evaluation of the assumption of independence in multiversion programming", IEEE TSE 12(1) | **Against**: independently written versions fail together far more than independence predicts | A second reader is not an independent check by construction; this is why agreement stays advisory |
| A | Kim, Garg, Peng & Garg 2025, "Correlated Errors in Large Language Models", ICML (PMLR 267) | **Against**: across 350+ LLMs, models agree on about 60% of the cases where both err; more accurate models and models from one provider correlate more | A Claude reader checking a Claude builder is the high-correlation case. Agreement is weak evidence; DISAGREEMENT is the informative signal |
| A | Panickssery, Bowman & Feng 2024, "LLM Evaluators Recognize and Favor Their Own Generations", NeurIPS | Self-recognition causes self-preference | The reader must not see the builder's text: the pack is the row's `today` cell, redacted, and never the builder's diagnosis |
| A | Armitage, McPherson & Rowe 1969, "Repeated significance tests on accumulating data", JRSS A 132(2); Wald 1945 (SPRT) | Testing after every new observation inflates the false-positive rate well above nominal | The forward tally must never qualify by peeking (section 8 measures it on our bar) |
| A | Brown, Cai & DasGupta 2001, "Interval estimation for a binomial proportion", Statistical Science 16(2) | Wilson's interval keeps coverage at small n | The tally prints a Wilson bound beside k/n, with no assignment |
| B | Anthropic, Claude Code docs: sub-agents and headless mode (the vendor documents its own product) | A sub-agent's work returns only as a summary to the parent, inside the parent's session. `claude -p` is a separate process | Why the read is a separate `claude -p` session (already `blind_read_runner`) |
| E | This estate: forward reads at close as fresh qualification cases | Untested here | Pre-registered in section 7 as a simulation, not adopted as a qualifier |

**Reconciled view.** Agreement between two Claude models is weak evidence (Kim 2025, Knight & Leveson
1986). That is consistent with the ruling, which makes the reader advisory. The useful outputs are (a) a
disagreement surfaced to the owner and (b) a growing set of never-reused cases that a future,
pre-registered requalification can use.

## 7. Pre-registration (fixed before the gate's first run)

Gate: `scripts/mc_cl619_close_blind_read.py`, seeds 619 (fixed) and 6190 (fresh).

- **I1 (peeking inflates).** For a reader whose true rate equals the bar (p = 0.60), checking the Wilson
  lower bound after every forward read from n = 10 to n = 120 qualifies it in at least 3 times the
  fixed-block rate at n = 30. Materiality: the difference must exceed 4 binomial standard errors of the
  simulated proportion (4000 trials).
- **I2 (a fixed block has power).** A pre-registered fixed block of N forward reads, looked at once,
  keeps the false-qualification rate at p = 0.60 at or below 0.05. The smallest N in {30, 60, 100, 150}
  that gives the measured Opus point rate (22/30) at least 0.80 power is reported. If none does, the
  finding is that a forward block cannot qualify Opus at this bar, and that is reported as such.
- **I3 (wiring, plants).** RED plants: (P1) a close with a folded, readable row starts no read; (P2) a
  read with no model ruled spends (the injected runner is called); (P3) the record of a read omits its
  fix commit, or a read graded PASS names a file the fix did not change; (P4) the daily cap is exceeded;
  (P5) a pack carrying a diagnosis field reaches the runner. Each must read RED against a planted defect
  and GREEN on the shipped code.
- **I4 (blindness reused).** On the real register, every case the plan marks READABLE passes
  `role_cases.resolve`'s eligibility unchanged. The number of rows on the plan that are READABLE, EXCLUDED
  or NOT_FOLDED is reported for the closed clusters of 2026-11-10 and 2026-11-11.

A clause passes only as written. A clause that fails is reported failed, not re-worded.

## 8. Simulation and measurement (written after the gate's first run)

`scripts/mc_cl619_close_blind_read.py`, seeds 619 and 6190, every clause HOLDS
(`artifacts/cl619_close_blind_read/mc_619.json`, `mc_6190.json`).

- **I1, peeking inflates.** For a reader whose true rate is exactly the bar (0.60), checking the bound after
  every read from 10 to 120 qualifies it in 14.8% of 4,000 runs (seed 619; 14.7% on seed 6190). Looking
  once at a fixed block of 30 qualifies it in 1.72%. That is 8.6 times as often, and the gap is 23 standard
  errors. **So the forward record must never assign a role by a running bound.** `tally` assigns nothing,
  and `tools/blind_read.py status` says so on every line.
- **I2, the block size.** At the bar, the false-qualification rate is 1.7% to 2.7% for every block in
  {30, 60, 100, 150}. **At Opus's measured point rate (22/30 = 0.733), a 30-case block qualifies only
  27.5% of the time**, 60 cases 56.7%, 100 cases 80.8% and 150 cases 94.0%. The smallest block with 0.80
  power is 100. **Reading:** RP-BLIND-2's "no model qualifies" is what a 0.73 reader is expected to produce
  three times in four at n = 30. It is weak evidence that Opus is below the bar, and the ruled 30-case size
  is underpowered for the ruled bar. This is raised as R-CL619-2, not acted on.
- **I3, the wiring.** All five plants read red against their planted defect and green on the shipped code.
- **I4, blindness reused, on the real register.** For the nine hands closed on 2026-11-10 and 2026-11-11, the
  plan reads 26 rows: 16 READABLE, 8 EXCLUDED (the id survives in the stripped tree, the pack names an
  answer stem, or the fix does not change the named module) and 2 NOT_A_CASE. Every READABLE entry passes
  `role_cases.resolve` unchanged (0 mismatches). So about 8 readable rows a day at the recent close rate.
- **Cost, derived from the RP-BLIND-2 records** in `agent_roles.QUALIFICATIONS`: USD 0.36 a read on Opus
  (10.93 / 30), 0.18 on Sonnet (5.44 / 30) and 0.012 on Haiku (0.35 / 30). At about 8 readable rows a day
  and at most 2 reads per close, that is about USD 2.90 a day on Opus. A 100-read forward block would take
  about two weeks and cost about USD 36.

## 9. Break-test (step 14) of the proposal

The proposal: every finished close reads its readable rows blind in a separate session, records the grade,
spends nothing until a model is ruled, and later uses the forward reads as a requalification block.

1. **Reused holdout.** Forward reads are new cases, and `READ_FROM` keeps every RP-BLIND-2 case (all closed
   before 2026-11-11) out. **Broken edge:** a row read forward could later be drawn into a fresh history
   draw and counted twice. **Fixed in the proposal:** R-CL619-2 excludes forward-read rows from any later
   draw.
2. **Hindsight labels.** The label is the builder's own fix. A wrong fix makes a right reader read FAIL.
   `tally` reads each row's newest fix commit only, so a reopened and re-fixed row is re-labelled. What
   remains is stated as a limit.
3. **Small N per cell.** Per fault class the counts are tiny, so the tally is pooled. A pooled rate across
   classes is all the ruled bar asks for.
4. **Uncounted trials.** Every read is recorded: a crash is a FAIL, as R-CL616-4 rules for a turn-cap read,
   and every not-run and excluded row is recorded with its reason. Which rows are read is decided by hand
   order and the caps, never by a result.
5. **Cost differences.** The cost is recorded per read and model. The day's cap is computed from the
   record, not from an estimate.
6. **A settled ruling it re-opens.** The CL-616 ruling fixed about 30 cases and the bar 0.60. The block size
   in R-CL619-2 would change the first, so it is RAISED, not built. ADVISORY ONLY is unchanged: a read never
   moves a close's verdict. CL-618's agreement rule is reused through `agent_roles.grade_blind_read`, not
   restated.
7. **An existing module it duplicates.** The case, the blindness, the grade and the run are reused
   (`role_cases`, `agent_roles`, `blind_read_runner`). The one copy of the export moved into
   `blind_close.export_tree`, and `scripts/run_role_replay.py` now calls it. The store
   `fix_judgement.reader_event` was considered and not reused: it takes only live FX rows, and its verdicts
   gate `fix_loop.py prove`. Writing advisory CL reads there would let a non-qualified reader gate a proof.

**Scenarios the research covers, checked against the build.** Knight & Leveson 1986 and Kim 2025 (correlated
errors) are the reason agreement is weak evidence. The report words a read as AGREES or DISAGREES on the
file and never as a pass of the build. Panickssery 2024 (self-preference): the pack is the row's redacted
`today` cell and never the builder's diagnosis. **Limit:** that cell is often written by the session that
later builds the row. It is a description of the symptom, not of the fix, but a model reading text from its
own family is not excluded.

## 10. Agreement (step 15)

**Agreement:** code, vault and research agree that step 16 needs a separate session (the runner, the CL-616
ruling, the vendor docs, grade B) and that its result is advisory while no model clears the bar (the
ruling, Kim 2025, Knight & Leveson 1986). **They disagree in one place.** The vault's ruled 30-case block,
read against the measured Opus rate, has 27.5% power, so the ruling's "no model qualifies" cannot tell a
0.73 reader from a 0.55 one. The research (Brown, Cai & DasGupta 2001 on interval width; Armitage 1969
against peeking) supplies the fix: a larger block fixed in advance. That is R-CL619-2, for Hussain.

## 11. Rulings raised (through amos-assistant)

- **R-CL619-1 (blank bracket, model spend).** Which model the close's blind read runs on, if any. Options:
  (a) claude-opus-5-5, the best measured (about USD 0.36 a read, about USD 2.90 a day at the recent close
  rate, capped at USD 5 a day and 2 reads a close); (b) claude-sonnet-5-5 (about half the cost, 20/30
  measured); (c) claude-haiku-5-5 (about USD 0.10 a day, 16/30 measured); (d) none, the shipped state.
  **Recommendation: (a).** The reads are advisory either way. Only the strongest reader's forward record
  can plausibly reach the bar, and only it makes a disagreement worth the owner's look. Break test:
  section 9.
- **R-CL619-2 (the qualification block).** Requalify the blind reader on a fixed block of the first 100
  forward reads of one exact model id, looked at once when the block fills, with forward-read rows excluded
  from any later history draw. Power at Opus's measured rate is 0.81 against 0.28 at 30, and false
  qualification at the bar is 2.5%. **Recommendation: yes, after R-CL619-1 (a).** Until it is ruled,
  nothing reads the tally as a qualification.

## 12. What was built

- `adaptive_apex/governance/blind_close.py`: `plan`, `run_close`, `read_case`, `due`, `tally`, `died`,
  `report_lines`, `export_tree`, and the policy constants `READ_MODEL` (None), `MAX_READS_PER_CLOSE` (2),
  `DAILY_USD_CAP` (5.00) and `READ_FROM`.
- `tools/blind_read.py`: `plan`, `close` and `status`.
- `tools/close_queue.py`: the runner starts `tools/blind_read.py close JOB` detached for every close due a
  read, on every pass, once per runner. Under pytest or AMOS_NO_LIVE_CLAUDE it starts nothing. `report`
  prints the BLIND READ lines.
- `scripts/run_role_replay.py`: `export` delegates to the one copy.
- `adaptive_apex/governance/blind_read_runner.py`: its docstring names its caller.
- Tests: `tests/test_cl619_close_blind_read.py`. Gate: `scripts/mc_cl619_close_blind_read.py`.

## 13. Reconciliation (step 9)

- **Code (what runs).** A separate-session runner existed with no caller. The only blind-read store takes
  FX rows that nobody builds. Clusters close through `tools/close_queue.py`, which read nothing blind.
- **Vault (what was ruled and intended).** FIX_DRILL step 16 wants a different session's read. The CL-616
  rulings make the reader advisory until a model clears 0.60 on about 30 cases. CL-619 was held only until
  F148 landed.
- **Research (what is known).** A separate process is a separate session (vendor docs, B). Agreement between
  related models is weak evidence (A, against). A running bound must not be peeked at (A).
- **Why they disagreed.** The intent was unbuilt (the runner's own docstring deferred the wiring to after
  F148), and the store was designed before CL builds replaced FX-row builds (F148's own note says the
  judgement verbs stay on FX rows). Nothing in the literature is overturned. The one tension, a 30-case
  block against a 0.60 bar, is a sizing question the vault had no measurement for, and section 8 supplies
  it.

## 14. The rulings, built (2026-11-12)

- **R-CL619-1 RULED, "opus"** (dated note under addendum 1162). `blind_close.READ_MODEL` is
  `claude-opus-5-5`, with the caps unchanged (2 reads a close, USD 5 a day). The read stays advisory.
- **R-CL619-2 RULED, "yes but let's have a starting point with quick reads".**
  - `agent_roles.REPLAYS` gains RP-BLIND-3, the first `FORWARD_BLOCK_N` (100) forward reads of one exact
    model, at the same bar, 0.60. The blind reader's replay is now RP-BLIND-3.
  - `agent_roles.forward_block` reads the block as FILLING, with no verdict at any n below 100, or COMPLETE,
    with one look against the bar. Recording the look as a Qualification stays a session's act.
  - Beside the block it prints the QUICK READ: RP-BLIND-2's history result (Opus 22/30) and the first 30
    forward reads once they exist. It is marked informational, and it decides nothing.
  - Forward-read rows are excluded from any later history draw (`blind_close.forward_read_cls`, read by
    `scripts/run_role_replay.py`).
  - `tools/blind_read.py status` prints the block and the quick read.
