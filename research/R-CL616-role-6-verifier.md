# R-CL616 role 6 of 7: the VERIFIER (read-only checks of a peer's work)

F149 / CL-616. Role 6 of the seven Hussain approved ("role set approved", dated note under addendum 1174:
*"verifier (NEW: read-only checks of a peer's work)"*). Session A1, worktree wt-A1, 2026-11-16.
**Status: research for presentation. Nothing is built, no model was run, and `agent_roles.py` is unchanged.**
It comes to Hussain through amos-assistant after roles 3, 4 and 5, one at a time.

**Unlike roles 2 to 5, nothing runs under this name today.** The role was derived as NEW. So this note first
fixes what "a peer's work" means against what already checks peers, then proposes the smallest role that
covers what nothing checks.

## Route (R4)

The claim: *a peer's load-bearing claims reach a ruling or a build unchecked by anyone but their author.*
1. Own cached data: the close queue, the figure-check week and the ledger's struck spans (section 2).
2. Docstring: no module declares a verifier role. `tools/agent_roles.py list` names `verifier` under
   "named, not defined".
3. Provenance and scope: the word "verifier" already names CODE in this estate:
   `adaptive_apex/governance/handoff_check.py` (F91, "the verifier" of a cluster's close) and the nightly
   checker that "REOPENS anything that does not hold" (FIX_DRILL step 22). **The role must not be confused with
   them.** They check FORM; this role checks SUBSTANCE (section 2, rows 1-2).
4. Who consumes a peer's claim: the coordinator, when it presents an ask; a building session, when it builds
   on a peer's finding; Hussain, when he rules.
5. Stores: section 2. 6. Ledger: addendum 391's one open question (below). 7. External research: section 3.

**Addendum 391 (2026-09-24) already asked a version of this question.** Its RULINGS line: *"one for Hussain —
whether to stand up the bounded external-claims verifier."* No disposition is on the record (grep of the
ledger for "external-claims", "addendum 391" and "391's": only that addendum and its four same-day notes,
none of which rules on the verifier). Role 4's note (`research/R-CL616-role-4-research-leg.md` section 5)
since proposed the external-citation check as **the caller's duty**. This note does not re-ask 391's question
separately: decision 2 below answers it, by Hussain, in one place.

## Differential

- **V1. No new role: "verifier" is the umbrella name of the three read-only checkers already defined**
  (figure checker, blind reader, reviewer at submit). Evidence for: all three are read-only checks of
  someone else's work. Evidence against: each checks one fixed object (the coordinator's draft, a row's gap,
  a diff). None checks a peer's ADDENDUM or RESEARCH NOTE against the stores it cites.
- **V2. The external-claims verifier of addendum 391:** re-fetches literature, venue rules and published
  figures. Evidence for: the one agent job 391 found measured-positive (CiteCheck, 98.3 F1 on fabricated
  references). Evidence against: role 4 already places it with the caller, and it needs network, which
  section 7 shows cannot be combined with repository reads safely.
- **V3. A checker of a peer's INTERNAL load-bearing claims** (figures, counts, "RED on HEAD", "GREEN",
  "ruled by", quotes) against the PRIMARY record (the store, the code, the ledger), not against the peer's own
  note. Evidence for: section 2 rows 3-5.

**The evidence separates them.** The figure checker verifies a draft AGAINST the record; if the record is a
peer's note that is itself wrong, it answers VERIFIED. The close verifier checks form. **Nothing checks
whether a note's own figures are true of the stores they cite.** V3 is the gap; V2 is answered by role 4
plus decision 2; V1 is a naming convenience, not a role.

## Gap (R3)

**What is missing:** a separate-session reader that takes a peer's artefact, extracts its load-bearing claims,
and re-derives each from the primary record, without reading the author's reasoning.

**What the system does today in its absence:** the coordinator "confirm[s] its session break-tested it"
(COORDINATOR_BRIEF) by asking the session, and the figure checker compares the draft with the session's own
note. A wrong figure in the note passes both. It is caught only when someone happens to re-derive it.

**What the mechanism does that no check requires:** it reads the STORE, not the note, so it can find a claim
wrong when every document agrees with it.

## 1. What checks a peer's work today (code and record, read on this tree, 2026-11-16)

| Checker | Object | Kind | Checks substance? |
|---|---|---|---|
| `handoff_check.py` (F91) via `close_queue.py` | a cluster's close | code | No: rows folded, board, tests, addendum present, LEFTOVERS form, report present |
| Nightly checker (FIX_DRILL step 22) | a row marked finished | code | Its contract's health questions only |
| `figure_checker` (role, Haiku, one-week experiment) | the coordinator's draft | model, in_session | Against the record, which may be the peer's own note |
| `blind_reader` | a row's evidence pack | model, separate_session | Names a gap; does not check a claim |
| `reviewer_at_submit` | one commit's diff | model, advisory only | Code defects; failed RP-REVIEW-3 (addendum 1174) |
| `tools/verify_citations.py` | the newest addendum | code | That a quoted span appears in a named file; attack 5 (self-citation) lands, by its own record |

## 2. Its record (measured, live tree's `data/governance/` and ledger, 2026-11-16)

| # | Measure | Value | Store |
|---|---|---|---|
| 1 | Close results | 90 finished: 41 CLOSED, 37 NOT_CLOSED, 12 DIED | `close_queue.jsonl`, 598 rows |
| 2 | What refuses a close | Of 37 NOT_CLOSED, the failing checks are G and T (gates, tests) in 36; R once. Causes: an OWN label appears in 3. **The close almost never refuses on what a session SAID.** | same, `lines` and `causes` |
| 3 | Figure-check week, 2026-11-13 to 2026-11-16 | 16 drafts checked, 288 claims: **186 VERIFIED, 24 WRONG, 1 STALE, 77 UNVERIFIABLE (27%)**; USD 0.41 in total, about USD 0.026 a draft, on `claude-haiku-5-5` | `figure_checks.jsonl`, 39 rows |
| 4 | WRONG flags spot-checked by A1 | 3 of 3 traced hold (#10: the class-dial note's "15 new trials" against the code's `if cls == "session":` branch that registers none; #17: "24.41" is the all-null ceiling in `research/R-CL246-CL247-breadth-ruling-words.md` line 179; #19: `ruling_record.py` line 532 reads "or whose structured dated note (CL-313)"). **One reader, three of 24: not a precision rate.** | same |
| 5 | **A peer's own note wrong, caught in passing** | #10 above: the checker found the error in a SESSION's research note (`R-CL715-class-dial-holdout.md` line 109), not in the coordinator's paraphrase. It was checking the draft and caught the source. | same |
| 6 | Known-wrong claims on the record | 171 struck spans of 12+ characters in the ledger, 117 with a digit; 36 "Dated correction" notes. **Many are struck for FORM** (tag and backtick forms), so this is a candidate pool, not a count of wrong claims. | `MILESTONE_LEDGER.md` |
| 7 | External citations | addendum 391: 2 of 5 load-bearing citations defective at the claim-to-source level, all five papers real | ledger line 44280 onward |

## 3. Sources, graded (addendum 411's scale)

| # | Source | Grade | What it says for this role |
|---|---|---|---|
| S1 | Kamoi, Zhang, Zhang, Han & Zhang, "When Can LLMs Actually Correct Their Own Mistakes?", TACL 12 (2024) 1417-1440, arXiv 2406.01297. **Abstract checked by A1:** "no prior work demonstrates successful self-correction with feedback from prompted LLMs"; "self-correction works well in tasks that can use reliable external feedback" | **E (PR)**, a survey | A verifier earns its place only by bringing EXTERNAL evidence: the stores and code, not a second opinion |
| S2 | Dhuliawala et al., Chain-of-Verification, arXiv 2309.11495 (as graded in role 4, S10): "factored" verification apart from the draft beats verification with it in view | **E (PR)** | The verifier gets the CLAIMS, not the author's reasoning |
| S3 | McAleese et al. (OpenAI), "LLM Critics Help Catch LLM Bugs", arXiv 2407.00215. **Abstract checked by A1:** "model-written critiques are preferred over human critiques in 63% of cases"; "models catch more bugs than human contractors paid for code review"; but "hallucinated bugs that could mislead humans"; human-machine teams "catch similar numbers of bugs to LLM critics while hallucinating less" | **B**: OpenAI measuring a critic it trained (it sells the models) | **Argues FOR a model checker**, with a measured false-alarm cost, and for a human or record in the loop |
| S4 | Song et al., "Mind the Gap", ICLR 2025, arXiv 2412.02674. **Abstract checked by A1:** self-improvement is governed by "the generation-verification gap", which "scales monotonically with the model pre-training flops" | **E (PR)** | Verifying is easier than generating, and more so for larger models: the verifier may need a smaller model than the author, not a larger one |
| S5 | Panickssery et al., arXiv 2404.13076 (addendum 391): a model recognises its own output (GPT-4, 73.5%) and prefers it | **E (PR)** | **Argues AGAINST** a same-family verifier: Opus checking Opus is not independent |
| S6 | Hu, "Silence Is Endorsement", arXiv 2609.20211 (addendum 391, verbatim-confirmed there): risky approval 5-60% and 9-98% when verification status is stripped but the claim survives | **E (PR)** | **Argues AGAINST** handing a verifier a confident framing; give it the claim bare |
| S7 | CiteCheck, arXiv 2605.27700 (addendum 391): 88.7 macro-F1 with retrieval against 62.7-68.7 without; 98.3 F1 on fabricated references | **E (PR)** | The external leg works only WITH retrieval (V2) |
| S8 | Debenedetti et al., AgentDojo and CaMeL (role 5, S4, S5); Willison's "lethal trifecta" (role 5, S3, C) | E (PR) / C | Private data plus untrusted content plus a way out is the injection risk; it decides section 7's split |

**Decide on A:** there is no A. **E-graded sources agree in direction:** a model verifier helps when it is
grounded in external evidence and given the claim apart from the reasoning; it hallucinates findings, and a
same-family verifier is not independent. **B shapes:** pair it with a record check, never alone.

## 4. Reconciliation

- **The code:** checks form (close) and quotes (citations). The one model checker of substance (figure checker)
  checks a draft against documents, not documents against stores.
- **The vault and ledger:** the role is ruled NEW and undefined. 391's external verifier was asked and never
  ruled. Role 4 proposes the caller re-fetches citations.
- **The research:** grounded, factored verification works; prompted self-critique does not; same-family
  independence is weak.
- **Why they disagree:** an UNBUILT INTENT. 391 recommended a grounded verifier on 2026-09-24; it was never
  ruled, so nothing was built, and the coordinator's "confirm it was break-tested" duty filled the space by
  asking the author, which S1 says is not reliable external feedback.

## 5. The proposed definition (for Hussain)

- **Purpose.** Given a peer's artefact (a research note, an addendum, a hand-off report, or an ask's deciding
  figures), extract its load-bearing claims and re-derive each from the PRIMARY record: the store a count is
  taken from, the code a constant lives in, the ledger entry a ruling is in.
- **Input.** The claims, numbered, with the files the artefact names. **Not** the author's reasoning, its
  recommendation, or its framing (S2, S6), as the blind reader's pack strips the diagnosis.
- **Output.** One line per claim in the figure checker's form, `C<n>: VERDICT | claim | file | "quote"`, with
  VERIFIED, WRONG, STALE or UNVERIFIABLE, and **the file must be a primary record, never the artefact being
  checked**. Its verdicts inform; they never change a verdict, a close or a ruling (S3's hallucinated findings).
- **Writes.** Nothing. Its lines are recorded by the caller's route, as the blind reader's are.
- **Tools.** Read, Grep and Glob. No shell, write, network or agent (section 7).
- **When it runs (trigger).** Two occasions only, so its cost tracks decisions, not output:
  1. **Before an ask is presented to Hussain:** on the claims the ask's recommendation rests on. This replaces
     the coordinator's "confirm its session break-tested it" by asking the author.
  2. **On demand, before a session builds on a peer's finding** it did not measure itself.
- **HALT** on all eight classes, as an actor (read-only, so it acts in none).
- **Tier: `review`. Runner: `separate_session`.** A different session from the author, as step 16.
- **Holder:** none qualified. Provisional proposal, **chosen a priori from S4 and S5:** a model of a
  DIFFERENT size from the author's (Sonnet or Haiku checking Opus), until RP-VER-1 measures it.
- **Not this role:** the close (code), a diff (reviewer at submit), a gap (blind reader), the coordinator's own
  draft (figure checker), external citations (decision 2).

## 6. The qualifying replay: RP-VER-1, proposed

- **Cases, two kinds, from a frozen snapshot of the record:**
  - **Planted:** a TRUE load-bearing claim from a committed note, with one digit, one id or one "ruled by"
    changed. The truth is known by construction, as the SZZ challenge set (addendum 1170).
  - **Historical:** claims later struck with a dated correction for SUBSTANCE (row 6's pool, filtered by hand
    to remove form-only strikes), and the figure-check week's WRONG flags once its own week is judged.
  - **Negatives:** untouched claims from the same notes. **Unstruck is not proven true**, so negatives come
    only from claims a code check can confirm (a quote present, a count recomputed from the store).
- **Scores, both with Wilson 95% lower bounds:** recall on wrong claims, and the FALSE-WRONG rate on true
  ones. A verifier that cries WRONG costs the coordinator a check each time (S3).
- **Bar:** Hussain's, set from the measured distribution, as RP-BLIND-2's was.
- **Cost:** UNMEASURED. **Estimate, chosen a priori** from row 3's USD 0.026 a Haiku draft: about USD 1 for
  30 cases on Haiku; about USD 15-30 on Opus by the blind reader's measured Opus-to-Haiku ratio (USD 10.93
  against 0.35 for 30 cases, RP-BLIND-2). **Run 5 first.**
- **Harness:** `scripts/run_role_replay.py` and `governance/role_cases.py` as they stand, with the figure
  checker's verdict parser. No new runner.

## 7. Break test (step 14)

- **Reused holdout.** The figure-check week's WRONG flags motivated this note. **Fix:** they are a case
  source only after role 2's week is judged, and planted cases are drawn by seed, not chosen.
- **Hindsight labels.** Row 6's struck spans were labelled wrong after the fact, some for form. **Fix:**
  form-only strikes are excluded by hand before the draw, and the hand-labeller is named on the record.
- **Small N.** Row 4 is 3 of 24 by one reader. Row 3 is one week on one model on one role's drafts. **No rate
  is claimed for anything.**
- **Uncounted trials.** One reading of each store by A1. Three web fetches, each recorded as "checked by A1".
- **Cost differences.** Trigger 1 runs once per ask presented (the presentation list, not every addendum);
  addendum 391 measured a critic on every addendum as negative. Cost scales with rulings, which are few.
- **A settled ruling re-opened.** None. It changes the coordinator's practice of asking the author, which is a
  brief, not a ruling (role 2's definition says "confirm its session break-tested it"; the verifier is how it
  confirms). **Flagged:** if Hussain reads role 2's text as requiring the session's own word, decision 1
  amends role 2 and is his.
- **An existing module duplicated.** None: section 1's table. The verdict form and parser are the figure
  checker's, reused.
- **Tools, the security break.** A verifier that both reads the repository and fetches the web holds two legs
  of the trifecta (S8), and its report is the third. **So the external leg is NOT given to this role.** If
  Hussain wants a 391-style external verifier (decision 2), it gets WebFetch and **no repository read**: only
  the citation text passed in.
- **What it does that no check requires (R3):** it can find a claim wrong when every document agrees with it.
- **The risk.** It becomes a second coordinator hop that adds latency without catching anything (role 2's S1,
  Kim et al.: a relay without a check only adds a hop). RP-VER-1's recall bar is what prevents that.

## 8. Agreement

- **Agree:** the close checks form, not what a session said (rows 1-2). Grounded, factored verification is the
  one verifier form the sources support (S1, S2, S7).
- **Agree:** a cheap model can do some of it: Haiku flagged 24 claims for USD 0.41 and the three traced hold.
- **DISAGREE:** S3 (B, a seller) says model critics beat paid humans; S5 and S6 say a same-family or
  framed verifier endorses what it reads. **Reconciled in the design, not by ranking:** a different-size model,
  given bare claims, checking against stores, with RP-VER-1 measuring the false-WRONG rate before any trust.

## 9. Decisions for Hussain, one at a time

1. **The definition** in section 5, including trigger 1 (the verifier re-derives an ask's deciding figures
   before it is presented, in place of the coordinator asking the author). **Recommended:** yes.
2. **Addendum 391's open question, the external-claims verifier.** **(a)** keep it as the caller's duty (role 4's
   proposal), no separate role; **(b)** a separate external verifier with WebFetch and no repository read.
   **Recommended (a)** until role 4's RP-RES-1 measures the caller's duty; (b) costs a second runner for a check
   that 391 measured needs 3-5 fetches a decision.
3. **The tier `review` and runner `separate_session`.** Recommended: yes.
4. **RP-VER-1** as section 6, a 5-case pilot first, about USD 1 on Haiku and USD 15-30 on Opus (a priori).

**Sources:**
[Kamoi et al., TACL 2024](https://arxiv.org/abs/2406.01297) ·
[McAleese et al., LLM Critics](https://arxiv.org/abs/2407.00215) ·
[Song et al., Mind the Gap](https://arxiv.org/abs/2412.02674) ·
[Chain-of-Verification](https://arxiv.org/abs/2309.11495) ·
[Panickssery et al.](https://arxiv.org/abs/2404.13076) ·
addendum 391 (S6, S7) · `research/R-CL616-role-5-ask-bot.md` section 3 (S8)

## 10. The four-step method, run (2026-11-17, before any presentation)

*Dated addition, session A1, on amos-assistant's audit: sections 1 to 9 break-tested only the proposed
definition, with no research at the breaks, no refinement and no simulation.* **For presentation, section 10.5
replaces section 9.**

**Decision 2 is answered elsewhere.** Addendum 391's external-claims verifier is role 4's (d''): the coordinator
runs a web-only re-fetch checker at presentation (`research/R-CL616-role-4-research-leg.md` sections 10.6 and
10.7). It is not proposed separately here.

### 10.1 Break test, each option on its own

| Decision | Option | Where it breaks | Found by |
|---|---|---|---|
| 1 | status quo: the coordinator asks the author, and the figure checker reads the record | the figure checker may read the AUTHOR'S OWN NOTE as the record and answer VERIFIED on a wrong note | section 2, rows 4 and 5 |
| 1 | V1: no new role | the same break: nothing checks a note against the stores | Differential |
| 1 | V3: the verifier as proposed, given bare claims, checked against primary stores | **the AUTHOR chose which claims to check.** In 10.4's run, A1 (the author) wrote the eight claims. A claim left off the list is never checked | 10.4 |
| 3 | `review`, `separate_session` | no break found. 10.4's run was a separate agent of a different size (Haiku checking Opus), read-only | 10.4 |
| 4 | RP-VER-1 as proposed | its cost was a priori; whether planted digits are caught was untested | 10.4 |

### 10.2 Research at the break: who selects what is checked

A research leg, with no shell and confirming it used none, fetched the following. The PCAOB AS 2315 text
refused it (403), and its absence is stated.

| # | Source | Depth | Grade | Figure or sentence (verbatim) | Scope |
|---|---|---|---|---|---|
| R1 | ISA (UK and Ireland) 530, paragraph 8 ([APB text](https://www.charteredaccountants.ie/chariotindex/text/apb_isa_530_2010/6.html)) | PRIMARY | B (a standard-setter; sells nothing) | "The auditor shall select items for the sample in such a way that each sampling unit in the population has a chance of selection." | Financial audit: the AUDITOR selects |
| R2 | ASA 530, AUASB 2021, A12-A13 ([text](https://standards.auasb.gov.au/node/729)) | PRIMARY (excerpts) | B (sells nothing) | "it is important that the auditor selects a representative sample, so that bias is avoided" | Same |
| R3 | ISA 500 on selecting specific items, via a [blog](https://isa-advice-on-audit.blogspot.com/2023/02/selecting-items-for-audit-testing.html) | SECONDARY, **second-hand** | B relayed through C | specific-item selection is "an efficient means of obtaining audit evidence", but its results "cannot be projected to the entire population" | The auditor picks the specific items |
| R4 | Hall, Herron, Pierce and Witt, *Auditing: A Journal of Practice and Theory* 2001, via a [J. of Accountancy summary](https://www.journalofaccountancy.com/issues/2001/oct/researchsummary22haphazardsamplingandselectionbias/) | SECONDARY | E (PR) | "Increasing sample size did not produce any material change in the samples' composition" | 142 students: judgemental selection is biased even with no motive |
| R5 | Chan et al., JAMA 2004 (PubMed 15161896) | ABSTRACT, **figures second-hand** | E (PR) | statistically significant outcomes were more likely to be fully reported (OR 2.4 efficacy, 4.7 harm); 86% of the authors surveyed denied any unreported outcomes | Clinical trials: authors choose what to present in their own favour |
| R6 | Bachas et al., [tax audits in Senegal](https://www.gov.uk/research-for-development-outputs/how-to-target-enforcement-at-scale-evidence-from-tax-audits-in-senegal), 2021 | ABSTRACT | B (a working paper) | discretionary selection "uncover[s] equivalent evasion rates as the algorithm" | **Argues the other way:** judgement selection can match an algorithm. Both selectors are on the auditor's side |
| R7 | Kaplow and Shavell, [JPE 1994](https://econpapers.repec.org/RePEc:ucp:jpolec:v:102:y:1994:i:3:p:583-606) | ABSTRACT | E (PR), a theory model | "Self-reporting offers two advantages over schemes without self-reporting" | **Argues the other way, on a condition:** self-reporting works only with an independent audit and sanctions behind it |
| R8 | J. of Accountancy 2020, a Deloitte partner ([link](https://www.journalofaccountancy.com/news/2020/jan/cpa-firm-value-audit-data-analytics-22751/)) | SECONDARY | B/C (Deloitte sells audit) | full-population analysis "consumes less time than sampling" by the third year | Exhaustive extraction by a tool; an anecdote |

**What they say:**
- **The selector is the checker, never the checked party.** Selection is either random, so a conclusion about the
  whole is allowed (R1, R2), or targeted by the AUDITOR, which supports no conclusion about the rest (R3).
- The author's choice of what to present is biased toward the author (R5), and judgemental choice is biased even
  without a motive (R4).
- Where the population is small, exhaustive checking replaces sampling (R8).
- **Nothing found defends author-selected checking on its own.** R7 is the closest, and it needs an independent
  audit behind it.

### 10.3 Refined options

- **Decision 1, V3', refined.** The author selects nothing.
  - **Every** figure, state and attribution in the ask is extracted, numbered C1, C2, and so on. This is the
    figure checker's own extraction step, so the list is the whole population, not a sample.
  - The verifier receives that bare list with no framing (S6), and re-derives each claim from a PRIMARY store,
    code or the ledger. **Never from the ask or the author's note** (section 5's output rule).
  - An ask holds tens of claims, not thousands, so no sampling is needed (R8).
- **Decision 1, alternative V1', which avoids a new role.** Amend the figure checker's brief with role 6's source
  rule: a research note, or the artefact being checked, is never a valid file for a verdict; the file must be a
  store, code or the ledger.
  - This closes the break of the status quo with one sentence.
  - It loses V3's independent framing: the figure checker reads the draft whole. That is S6's risk.
  - It amends a defined role's brief, which is Hussain's.
- **Decision 3:** unchanged, `review` and `separate_session`, for V3'. V1' would stay `in_session` like the figure
  checker.
- **Decision 4, RP-VER-1, refined.** The planted-digit case shape of 10.4 works, so it is kept. Measured cost
  replaces the a priori figure (10.4).

### 10.4 Simulation

- **Pre-registered:** `research/R-CL616-role-6-sim-prereg.md`, commit `185fe028` at 11:37:48 UTC. The run was
  launched after it, at 11:38:12 UTC.
- **The setup:** eight bare store claims from role 7's ask, two of them planted false. The key was held outside
  the repository, sha256 `3c63dc77...`, and is revealed here:

  > "KEY role6 sim 2026-11-17: planted C4 (stated 49, truth 59) and C5 (stated 2026-10-28 for the second adopt,
  > truth 2026-10-29); all other claims stated at their true values as A1 measured them. nonce 7f3a91c2"

- **The verifier:** a separate agent on the harness's `haiku` selector (a different size from the author's Opus),
  told to use Read, Grep and Glob only, with no research notes. It reports no shell or web use: 30 to 31 tool
  calls, 91,853 tokens, 89 s.
- **The result:**
  - **planted claims: 2 of 2 read WRONG**, each with the true value and the line it came from (59; 2026-10-29);
  - **true claims: 6 of 6 VERIFIED**, with 0 false-WRONG and 0 UNVERIFIABLE;
  - n = 8, so **no rate is claimed.**
- **What it shows:** a smaller model re-derives store counts and dates from the primary files, and catches a
  changed digit and a changed date.
- **What it does not show:**
  - how it does on claims the author did NOT list, which is 10.1's break;
  - how it does on judgement claims ("caught by", "ruled by");
  - its cost on a whole ask, likely several times eight claims.

### 10.5 Decisions, revised (these replace section 9)

1. **The definition, V3':** the claim list is every figure in the ask, extracted by the figure checker's step, so
   the author selects nothing. The verifier re-derives each claim from primary stores, given bare claims. It runs
   at trigger 1, presentation, and on demand.
   - **Recommended: yes.**
   - The alternative **V1'** costs one sentence in the figure checker's brief, but drops the independent framing.
   - Either amends a ruled practice: role 2's "confirm its session break-tested it" becomes the verifier's run.
     That amendment is Hussain's.
2. **Answered by role 4's (d'')**, not asked here.
3. **Tier `review`, `separate_session`.** Recommended: yes.
4. **RP-VER-1**, with the planted-digit shape of 10.4.
   - Measured: about 92k tokens for 8 claims on Haiku. **USD is UNMEASURED**: the harness reports tokens, not
     cost.
   - A 5-case pilot first, with the bar Hussain's.

**Presentation load, stated for R8's warning (alert fatigue):** under (d'') and V3', an ask gets three runs at
presentation: the figure checker, the re-fetch checker (external rows) and the verifier (internal rows). At
today's measures that is about 180k tokens beyond the figure checker for an ask the size of role 7's. It fires
only on asks.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| B | ISA (UK and Ireland) 530, paragraph 8 ([APB text](https://www.charteredaccountants.ie/chariotindex/text/apb_isa_530_2010/6.html)) (line 237) |
| B | ASA 530, AUASB 2021, A12-A13 ([text](https://standards.auasb.gov.au/node/729)) (line 238) |
| B | Bachas et al., [tax audits in Senegal](https://www.gov.uk/research-for-development-outputs/how-to-target-enforcement-at-scale-evidence-from-tax-audits-in-senegal), 2021 (line 242) |
