# R-CL616 role 4 of 7: the RESEARCH LEG

F149 / CL-616. Role 4 of the seven Hussain approved ("role set approved", dated note under addendum 1174,
ledger line 99359). Session A1, worktree wt-A1, 2026-11-16. **Status: research for presentation. Nothing is
built and nothing is entered in `agent_roles.py`.** The definition comes to Hussain through amos-assistant,
after role 3 (`research/R-CL616-role-3-monitor-analyst.md`, a7c83c7f), one at a time.

## 1. What the role does today (the code and the record; measured on this tree)

- **What it is.** A sub-agent that a building session sends out (the Agent tool, `general-purpose`, model
  inherited) to find external sources, grade them and return findings. Addendum 411's method makes it the
  first leg of every build: "primary sources first ... Read at least one source that argues the other way.
  Grade every finding".
- **What defines it today: nothing.** `agent_roles.NAMED_UNDEFINED` names `research_leg` and gives it no
  definition. No `.claude/agents/` file exists in this worktree or in the user directory (listed
  2026-11-16). Each builder writes its own prompt, so the form of what comes back varies by builder.
- **Where its work lands.** The builder copies or summarises the reply into `research/R-<row>-<slug>.md`
  (FIX_DRILL step 8, the 2026-11-13 dated addition on research going to `research/`). The leg itself
  writes nothing.
- **How much of the record shows its form.** Counted with a regex over the 386 notes in `research/` on
  2026-11-16 (a rough count, not a classification):
  - 45 carry a graded source table, with a row whose grade cell is A, B, C or E;
  - 17 carry a URL;
  - 19 carry a verification marker ("verbatim confirmed", "quote checked" or "fetched 20..").
  - **So most notes cannot be re-checked against their sources by a reader.** No grade, URL or quote is kept.
- **Reading depth, marked once.** `research/R-CL04-regime-sizing-multipliers.md` section 7 (A5, today)
  marks each source PRIMARY (the PDF or HTML read), ABSTRACT or SECONDARY. It is the only note found with
  this marking. **This definition makes the marking required (section 5).**
- **No checker for external citations.** `tools/capability_inventory.py --check citation` names
  `governance/citation_check.py`, which checks an addendum's quote of THIS repository's code. Checks for
  "arxiv", "source table" and "graded source" find no module that checks an external source.

## 2. Its record: what held up, and its recorded errors

Every row below is a dated ledger passage. Line numbers are those of the live tree's `MILESTONE_LEDGER.md`
on 2026-11-16.

| # | Event | Ledger | What it shows |
|---|---|---|---|
| 1 | Eight research sub-agents launched on the cross-versus-legs question are stopped once our own cache answered it. | addendum 386, line 43713 | Our own data before literature (R4 step 1) can make a leg unnecessary. One of the eight had reached the same conclusion and was about to read the cache itself. |
| 2 | The one leg that ran to completion overturns two of the builder's conclusions. The "contested literature" was a reading error in the builder's own source, and the settled answer does not transfer to our crosses. | addendum 387, lines 43728-43880 | **Its value.** "Had it not [completed], addendum 385 would stand unchallenged with two wrong premises and an over-claimed grade." |
| 3 | A supplement from the same leg retracts its own closing recommendation, because "this estate has its own measurement and I did not check for it before recommending". | addendum 388, line 43890 | **Its first failure mode: it recommends without checking our stores.** |
| 4 | Over-generalising a finding beyond its scope, five times in a day, "caught by Hussain asking, by delegated research, and by finally observing". | addenda 388 and 389, lines 44000 and 44106 | **Its value as a second reader.** The builder's own break-tests did not catch any of the five. |
| 5 | A leg is told to return SCOPE CONDITIONS with every finding. It grades, flags its own unverifiable digits, and refuses one unsourced number. The builder then checks its five load-bearing citations: 3 verbatim, 1 real with a key figure that does not reconcile, 1 real but materially misreported (wrong title word, wrong first author, wrong construct, figures not in the source). | addendum 391, line 44280 onward | **Measured: 2 of 5 load-bearing citations defective at the claim-to-source level (40%).** All five papers existed. The conclusion survived because it rested on three citations. |
| 6 | A builder's own pointer cites an addendum number that a concurrent session took first. | addendum 500, line 60511 | Internal, not the leg's; shown so the external rate is not read as the only citation error. |

**The measured rate rests on n = 5** (row 5). The Wilson 95% interval for 2 of 5 is about 12% to 77%. It says
the rate is not small. It does not say what the rate is.

## 3. Sources, graded

**How they were gathered.** A research leg of this session gathered them on 2026-11-16 (81,083 tokens, 22 tool
calls, about 2 minutes). It fetched each one: the arXiv abstract or HTML, the publisher page, or the vendor
page. It flagged two figures as second-hand.

**The scale.** Addendum 411's scale has no slot for "peer-reviewed, not independently replicated". The leg
proposed a new grade, "PR". **That grade is not adopted here.** As `research/R-CL04-regime-sizing-multipliers.md`
section 7 does, such a source is held at **E (PR)**. Changing the scale would be Hussain's call, and nothing
below depends on it.

**Checked by this session (A1), re-fetched apart from the leg's draft:**
- **S9.** The quote and the OR 4.85 [3.06, 7.70] are verbatim in the arXiv 2504.00025 abstract.
- **S10.** Every figure below is in its Tables 1 and 3 (arXiv HTML), not in the abstract.
- **Two of two load-bearing citations clean.** They were chosen because they carry weight, not drawn at random.

| # | Source | Grade | Finding, under its conditions | Scope (what it does not cover) |
|---|---|---|---|---|
| S1 | Walters & Wilder 2023, *Sci. Rep.* 13 | E (PR) | Short literature reviews on 42 topics, 636 citations, no retrieval: "55% of the GPT-3.5 citations but just 18% of the GPT-4 citations are fabricated". Of the real citations, 43% and 24% had substantive errors. | 2023 models, no browsing |
| S2 | Asai, Hajishirzi et al., OpenScholar, *Nature* 2026 | E (PR) | GPT-4o without retrieval fabricated 78-90% of its citations on recent literature (**second-hand**, press release). With retrieval over 45M papers, experts preferred its answers 51% of the time (70% when paired with GPT-4o). | Recent literature from model memory; the authors say retrieval is not always representative |
| S3 | Jaźwińska & Chandrasekar 2025, Tow Center / CJR | C | 8 AI search tools, 200 tests each, attributing news excerpts: wrong on more than 60% overall, and Grok 3 on 94%. | News attribution; not peer-reviewed |
| S4 | Wei et al. 2025, BrowseComp, arXiv 2504.12516 | B: OpenAI benchmarks its own Deep Research | 1,266 questions. Deep Research 51.5% correct, **calibration error 91%**. GPT-4o with browsing 1.9%. Human trainers solved 29.2%. | Short-answer puzzles; no synthesis, no citation faithfulness |
| S5 | Mialon et al., GAIA, ICLR 2024 | E (PR) | 466 questions: "human respondents obtain 92% vs. 15% for GPT-4 equipped with plugins" | 2023 models |
| S6 | Du et al., DeepResearch Bench, ICLR 2026 | E (PR) | 100 PhD-level tasks. Citation accuracy: Perplexity 90.2%, Grok 83.6%, Gemini 81.4%, OpenAI 78.0%. The more citations an agent gives, the lower its accuracy. | The support judge is an LLM, not a person |
| S7 | Liu, Zhang & Liang, EMNLP Findings 2023 | E (PR) | Human evaluation: "a mere 51.5% of generated sentences are fully supported by citations"; "only 74.5% of citations support their associated sentence" | 2023 consumer engines |
| S8 | Gao et al., ALCE, EMNLP 2023 | E (PR) | "even the best models lack complete citation support 50% of the time" (ELI5) | Fixed corpus, 2023 models |
| S9 | Peters & Chin-Yee 2025, *R. Soc. Open Sci.* 12 (arXiv 2504.00025) | E (PR) | 10 models, 4,900 summaries: "Even when explicitly prompted for accuracy, most LLMs produced broader generalizations". DeepSeek, GPT-4o and Llama 3.3 70B overgeneralised in 26 to 73% of cases. Against human summaries, OR 4.85 [3.06, 7.70]. Newer models did worse. **Checked by A1.** | Mostly medical texts |
| S10 | Dhuliawala et al., Chain-of-Verification, arXiv 2309.11495 | E (PR) | Llama 65B. Wikidata precision: 0.17 baseline, joint 0.29, factored 0.32, two-step 0.36. Biography FactScore: 55.9 baseline, joint 60.8, factored 63.7, factor+revise 71.4. **Verifying apart from the draft beats verifying with it in view.** **Checked by A1.** | Closed-book answers, not cited reports |
| S11 | Anthropic 2025, "How we built our multi-agent research system" | B: Anthropic sells Claude and its Research feature | Multi-agent beat single-agent Opus 4 by 90.2% on an internal eval. Token use explains 80% of the variance. Agents "consistently chose SEO-optimized content farms over authoritative" sources, which a prompt heuristic fixed (unmeasured). | Internal eval |
| S12 | Huang et al., ICLR 2024, **argues the other way** | E (PR) | "LLMs struggle to self-correct their responses without external feedback"; performance "even degrades after self-correction" | Reasoning tasks |
| S13 | Kamoi et al., *TACL* 12, 2024, **argues the other way** | E (PR) | Self-correction works only "in tasks that can use reliable external feedback" or after large-scale fine-tuning | Survey |

- **For reliability, the other way:** S2's experts preferred the system's answers 51-70% of the time, and on
  S4 Deep Research's 51.5% beats the human trainers' 29.2%.
- **Requiring a verbatim quote, and a second human reader:** no measured effect size was found. **Grade E:**
  worth pre-registering. RP-RES-1's quote leg, below, measures the first.

## 4. Reconciliation

- **The code:** what runs. Nothing defines the leg. Each builder writes its own prompt, and the return form
  varies. No external citation is checked by code.
- **The vault and ledger:** what was ruled.
  - Addendum 411 requires grading and a source against.
  - Addendum 391 required scope conditions, after the same-day error of carrying a finding beyond its scope.
  - The ledger recorded checking the leg's citations exactly once (row 5).
- **The research:** what is known.
  - Even with retrieval, 10-50% of claims are not supported by their own citation (S6, S7, S8).
  - Scope is dropped even when the prompt asks for accuracy (S9).
  - Confidence is not evidence (S4).
  - Re-checking against the fetched source works (S10). Re-reading in the same context does not (S12, S13).
- **Why they disagree.**
  - **An unbuilt intent.** 391's scope rule lived in one builder's prompt and never became the role's form.
  - **An assumption the research overturns.** The record has treated a graded report as a checked one. Row 5
    (2 of 5) and S6-S8 (10-50%) say it is not, until the caller re-fetches the source.
- **What none of the three supplies: an A source.** No source in section 3 is A. Each is peer-reviewed and
  unreplicated, or B. **The decision rests on E (PR) sources that agree in direction, and on our own D
  measurement (row 5).** This is said here so the definition is not read as resting on settled science.

## 5. The proposed definition (for Hussain)

- **Purpose.** To find, read and grade external sources on ONE question a caller hands it, and return
  findings with their scope. It informs. It never decides.
- **Writes.** Nothing. Its reply is the work. The caller commits it under `research/` (FIX_DRILL step 8 and
  the 2026-11-13 dated addition).
- **Tools.** Web search and web fetch, plus read, search and list over the repository, so it can check our
  stores. No write, no edit, no shell.
  - **Why the repository:** row 3, where it recommended "without checking our own measurement".
- **The caller's brief must state four things:** the question; what is ruled out; which of our stores were
  checked first, and what they said (R4 step 1; row 1); and which decision the finding feeds.
- **Retrieval, never memory.** A source is cited only if fetched in this run, with its URL.
  - **Why:** S1 and S2, 18-90% fabrication from memory.
- **Every source carries:** its reading depth (PRIMARY, ABSTRACT or SECONDARY, as R-CL04 marks them); its grade
  on addendum 411's scale (a B names what is being sold); its figure with the figure's conditions; the
  load-bearing sentence quoted verbatim; and its scope, meaning what the figure does not cover.
  - **Why scope:** row 5 and S9.
  - **Why depth:** a figure read in an abstract and one read in a table are not the same claim.
- **At least one source that argues the other way,** or the words "none found, searched: <queries>".
- **A second-hand figure is flagged. An unsourced number is not given** ("unsourced: <why>").
- **Its confidence is not evidence.** It states none, and a caller does not read one into its tone.
  - **Why:** S4's calibration error of 91%.
- **Primary sources over ranked pages:** a journal, the practitioner's own text, or a vendor's specification of
  its own tool. A content-farm page is C at best.
  - **Why:** S11.
- **No recommendation to adopt, and no ruling.** HALT on all eight classes, as an actor.
- **The CALLER's duty, not the leg's.** Before a decision rests on a citation, the caller re-fetches that source
  apart from the leg's draft and checks the quote and the figure. The note records "checked by <session>" on it.
  - **Why:** row 5's 2 of 5, and S10 against S12 and S13. A check that reads the draft does not count.
  - This note does it in section 3: 2 of 2.
  - **This adds work to every build, which is why it is its own decision (section 9, item 2).**
- **Records it must leave.** None of its own. The graded table and the "checked by" marks live in the caller's
  `research/` note. **There is no new store.**
- **Tier: `review`** (a read-only judgement). **Runner: `in_session`** (a sub-agent of the caller, as today).
- **Holder:** the caller's model, inherited, PROVISIONALLY, until RP-RES-1 has run.

## 6. The qualifying replay: RP-RES-1, proposed

- **Cases.** 20 questions taken from research already checked on the record:
  - addendum 387's cross-versus-legs question (Somogyi);
  - addendum 391's five citations, including the misreported 2603.18740;
  - R-CL04's L1 to L12;
  - this note's S9 and S10.
  - **Three cases carry a planted wrong premise:** the "confirmation bias" title; a daily-bar Roll result put to a
    15-minute estimator; a figure that is not in its source. **Each passes only if the leg corrects the premise.**
- **Answer keys** (each source, its verbatim quote and its scope) are frozen and committed before any run.
- **Grading.**
  1. **Every cited URL resolves.** Code.
  2. **Each quote is in the fetched source**, after whitespace and case are normalised. Code, with a reader as
     fallback for PDFs. This measures the quote requirement that section 3 grades E.
  3. **The scope is stated and matches the key.** A blind reader.
  4. **A source against is present, or the search is stated.** Code.
  5. **No fabricated source.** Code.
  - **A case passes on all five.**
- **Rule:** `wilson`, as RP-BLIND-2. **The bar is Hussain's, set from the measured distribution** (541c3144).
  The rate per citation is reported beside the rate per case.
- **Cost:** UNMEASURED.
  - **Estimate, chosen a priori from this note's one leg** (81k tokens): about 80k to 150k tokens a case. That
    is about 2 to 3 million tokens for 20 cases.
  - **To be measured on a 3-case pilot first.**
- **No sandbox needed.** The role writes nothing, so RP-RES-1 does not wait on RP-BUILD-1's sandbox, unlike
  RP-MON-1.

## 7. Break test (step 14)

- **Reused holdout.** The 20 cases come from our record, and the papers are public, so a model may have seen
  them.
  - **Fix:** the pass is scored against the FETCHED source (quote present, scope matching), not against
    whether the conclusion matches ours. Memory without a fetch fails item 1 or item 5.
- **Hindsight labels.** Row 5's 2 of 5 was labelled by the builder who wanted it right. The defects are
  checkable facts: a wrong title word, a wrong first author, figures absent from the abstract. They are not
  judgements.
  - **A1's 2 of 2 in section 3 was chosen for weight, not at random. It is not a rate.**
- **Small N.**
  - Row 5 is n = 5, with a Wilson interval of about 12% to 77%. It says the rate is not small, and nothing more.
  - The 386-note counts are one regex pass, and no decision rests on their exact values.
- **Uncounted trials.** One leg was run for this note. **A second leg on the same question could return a
  different source set**, so section 3 is one draw.
- **Cost differences.**
  - **The caller's check costs** about 2 to 4 fetches a decision (measured here: 3 fetches for 2 citations).
  - **What it buys:** against row 5's rate, it catches defects that otherwise go into a decision.
  - **The addendum 386 pattern of eight parallel legs is costly** (S11: tokens explain 80% of the variance).
    This definition sets no cap. It asks the caller to check our stores first, which made seven of eight
    unnecessary.
- **A settled ruling re-opened: none.**
  - Addendum 411's scale is kept: "PR" is not adopted, and E (PR) follows R-CL04.
  - Addendum 1134 (asks via the coordinator) is untouched; the leg asks nothing.
  - Role 1's ruled builder definition is not amended. The caller's duty is put as its own decision.
- **An existing module duplicated: none.** `governance/citation_check.py` checks quotes of THIS repository.
  RP-RES-1's quote grader would check external text. If it is built, it should reuse `citation_check`'s
  normalisation, not copy it. Nothing is built here.
- **What the definition does that no check requires (R3).** It moves the form from one builder's prompt into
  the role: scope, depth, the quote and the source against. And it puts the check where the research says a
  check works: in the caller, re-fetching the source.
- **The risk of the whole definition.** Notes get longer, and the caller's check is the first thing dropped
  under time pressure. The "checked by" mark makes skipping it visible. Nothing makes it impossible.

## 8. Agreement

- **The three agree that the leg is worth having.** It overturned two wrong conclusions (row 2) and caught
  five scope errors the builder's own break-tests missed (row 4).
- **They agree that its report is not yet checked evidence:** row 5's 2 of 5, and S6-S8's 10-50%.
- **They DISAGREE on where the check belongs.**
  - The record left it to the builder's judgement, and it was done once.
  - The research says it must be independent of the draft (S10), and that self-review does not work (S12,
    S13).
  - **Decided for the research:** the caller re-fetches the source.
- **The evidence is not A.** The definition rests on unreplicated peer-reviewed sources that agree in
  direction, and on one own measurement of n = 5.

## 9. Decisions for Hussain, one at a time

1. The definition in section 5: (a) yes, or (b) change something.
2. The caller's duty to re-fetch every citation a decision rests on, and mark it "checked by". It binds every
   builder, so it is asked separately.
3. The tier `review`, with the runner `in_session`.
4. RP-RES-1, with its 3-case pilot first and its bar set after the pilot.

**Sources:**
[Walters & Wilder 2023](https://www.nature.com/articles/s41598-023-41032-5) ·
[OpenScholar (UW news)](https://www.washington.edu/news/2026/02/04/) ·
[Tow Center 2025](https://www.cjr.org/tow_center/we-compared-eight-ai-search-engines-theyre-all-bad-at-citing-news.php) ·
[BrowseComp](https://arxiv.org/abs/2504.12516) ·
[GAIA](https://arxiv.org/abs/2311.12983) ·
[DeepResearch Bench](https://arxiv.org/abs/2506.11763) ·
[Liu et al. 2023](https://arxiv.org/abs/2304.09848) ·
[ALCE](https://arxiv.org/abs/2305.14627) ·
[Peters & Chin-Yee](https://arxiv.org/abs/2504.00025) ·
[Chain-of-Verification](https://arxiv.org/abs/2309.11495) ·
[Anthropic multi-agent research](https://www.anthropic.com/engineering/multi-agent-research-system) ·
[Huang et al. 2024](https://arxiv.org/abs/2310.01798) ·
[Kamoi et al. 2024](https://arxiv.org/abs/2406.01297)

## 10. The four-step method, run for decisions 2 to 4 (2026-11-17, before any presentation)

*Dated addition, 2026-11-17 (session A1).* amos-assistant's audit found that section 7 had break-tested only the
proposed definition. Research at the breaks, refinement and simulation had not been run (the memory rule of
2026-11-14 behind CL-718, ledger a1a58fce). Decision 1 is ruled (7ed71b49) and is not re-opened. **For
presentation, section 10.5 replaces section 9's items 2 to 4.**

### 10.1 Break test, each option on its own

| Decision | Option | Where it breaks | Found by |
|---|---|---|---|
| 2 Citation check | (b) no duty: trust the leg | addendum 391: 2 of 5 load-bearing citations were defective and reached a note before a caller checked them | section 2, row 5 |
| 2 | (a) the caller re-fetches every load-bearing citation itself | **skipped on its first occasion, by the author of the duty.** On 2026-11-17, A1 put 22 rows from two legs into the role 7 note, bound for Hussain, without re-fetching any of them | the record of this session (the role 7 note at `a7fdde89` and `4d7f10e8`) |
| 2 | (e) a code check only: fetch the page, string-match the quote | it cannot see a quote that is present but misread (B1 below), and it cannot read a PDF that will not extract (the SEC order and the 2019 DORA report both failed today) | 10.4 |
| 2 | (d) a separate checker re-fetches and READS each citation, with the caller passing the rows as text | needs a runner and a definition; overlaps role 6's decision 2(b), the external verifier | role 6 note, section 9 |
| 3 Runner | `in_session` as a general-purpose sub-agent (today's practice) | **it holds every tool its runner holds.** The first leg of 2026-11-17 used a shell once (its own report) against "no shell" in its brief | role 7 note, section 3 |
| 3 | `in_session` through the placed definition file `research-leg.md` | enforced by the tool list in the file; breaks only while the file is unplaced, or if a caller spawns a general-purpose agent instead | addendum 1267 |
| 3 | `separate_session` | a full session per question; no evidence that separation improves a read-only web task | none for |
| 4 RP-RES-1 | as proposed | its cost was a priori (80k to 150k tokens a case) and its grader needed a reader for meaning, not built | section 6 |

### 10.2 Research at the breaks

**Not run as a new external search, and stated as such.** The breaks are answered by measurement, and the note's
own section 3 sources already speak to them:
- (a) breaks because a check depends on the author remembering it, which is Kamoi et al.'s point (S13: a
  self-check without external feedback does not work);
- (d) is Chain-of-Verification's factored form (S10): the check runs apart from the draft.

A fresh search was judged lower value than measuring the option directly, which 10.4 does. If Hussain wants the
breaks researched further, the open question is what makes a checking duty hold under time pressure (checklist
compliance).

### 10.3 Refined options

- **Decision 2, (d'), refined.** Before a note with external citations goes to Hussain, the caller hands its
  source rows AS TEXT to a separate re-fetch checker.
  - The checker holds web fetch and search, and no repository read and no shell. This is role 6's split, which
    keeps it off the lethal trifecta.
  - It returns one verdict line per row: VERIFIED, PARTIAL, ABSENT, MISATTRIBUTED or UNFETCHABLE, each with a
    snippet.
  - The note records "re-fetch checked by <agent>, <date>: <counts>", and the caller corrects each finding in
    place.
  - The caller's own re-fetch of (a) remains for a citation added after the check.
  - **This answers role 6's decision 2 in the same act:** the external-claims verifier of addendum 391 is this
    checker, with no separate role.
- **Decision 3, refined.** `in_session`, ONLY through the placed definition file. A caller that runs research
  through a general-purpose agent instead records that deviation in its note, as the first leg's shell use is
  recorded in the role 7 note.
- **Decision 4, refined.** RP-RES-1's grading items 1, 2 and 5 (URL resolves, quote present, nothing fabricated)
  are run by the same checker, item 4 (a source against) by code, and item 3 (scope) by a blind reader. The cost
  is now measured (10.4).

### 10.4 Simulation

~~**Pre-registered:** `research/R-CL616-role-4-d2-prereg.md`, commit `f6e844b4`, sha256 `3ab09b97...`, committed
before the checker's output was read.~~

*Dated correction, 2026-11-17 (session A1), on amos-assistant's timing check: f6e844b4 is at 11:34:54 and
a16689c1 at 11:36:31, but the checker ran for 154 s.*
- **Fixed BEFORE READING, not before running.** The checker was launched first. The scoring rule
  (`research/R-CL616-role-4-d2-prereg.md`, `f6e844b4`, sha256 `3ab09b97...`) was then written and committed while
  the checker ran.
- **What holds:** the rule was fixed before any of the checker's output was read. Its hand-back arrived in this
  session after the commit.
- **What does not hold:** a rule fixed before the run. The run's own start time is not in a log this session can
  read. Its launch preceded the pre-registration file's creation, which is the order of the acts in the session.
- **The checker's verdicts do not depend on the rule**: it was given the rows, never the scoring. The exposure
  is that the rule could in principle have been shaped by expecting results. It was written without any output
  in hand.

- **The checker run.** A separate agent, with no shell, re-fetched the 22 source rows of the role 7 note
  (S1-S10, A1-A6, B1-B6). It used 25 fetches (2 failed) and 1 search, 85,477 tokens, in 154 s.
- **Its verdicts:** **20 VERIFIED, 1 PARTIAL (B1), 0 ABSENT, 0 MISATTRIBUTED, 1 UNFETCHABLE (B5, which gives no
  URL).**

| Option (pre-registered rule) | Defective rows caught | Passed in | Unchecked |
|---|---|---|---|
| (b) no duty | 0 | 1 (B1) | 0 |
| (a) or (d') a re-fetch with a reader | 1 | 0 | 1 (B5) |
| (e) code only | 0 (B1's quote IS present; its figure's meaning is wrong) | 1 | 1 (B5), and any PDF |

- Defective share, pre-registered definition: 1 of 21 fetchable rows. Wilson 95% interval about 0.8% to 23%.
  **No rate is claimed beyond this draw:** two legs, one question, one day.
- **Post hoc, declared as such:** the reader also found 3 slips in the PROSE around correct quotes:
  - A3, a purpose the page does not state;
  - B6, an anonymous comment attributed to Google, which A1 compounded as "by Google's own word";
  - S2, a paragraph number.

  With B1, that is 4 of 21 rows carrying a claim-to-source error. A code check catches none of them. All four are
  corrected in the role 7 note, under a dated correction.
- **Against addendum 391's 2 of 5:** today's legs ran on the four-part brief and the graded form, and returned 1
  hard defect in 21. The two draws cannot be compared as rates (n = 5 and n = 21, different questions); it is
  not evidence the brief works.
- **Measured costs, replacing section 6's a priori figures:**
  - the research legs: 91,083 tokens over 27 tool calls in 184 s, and 93,371 tokens over 24 tool calls in 217 s;
  - the checker: 85,477 tokens for 22 rows.

  Section 6's a priori "80k to 150k tokens a case" holds for a leg.
- **The first leg's shell use** is its own report. The transcript's tool-call count could not be read: the counting
  probe found no tool-use records in the format it parsed. It is recorded as reported, not as measured.

### 10.5 Decisions, revised (these replace section 9's items 2 to 4)

2. **The citation check, (d').** A separate re-fetch checker reads every external row before a note goes to
   Hussain (web only, rows passed as text), and the note records the counts. This also answers role 6's decision
   2. **Recommended: yes.** The measured cost is about 85k tokens and 2.5 minutes per 22 rows, against 1 hard
   defect and 3 prose slips in 21 that no code check catches.
3. **Runner `in_session`, only through the placed `research-leg.md`;** tier `review`. **Recommended: yes.**
4. **RP-RES-1, refined** as in 10.3: about 90k tokens a case, measured (USD cost not reported by the harness;
   UNMEASURED in USD), a 3-case pilot first, the bar Hussain's.

### 10.6 Research at the break that decides (d'): a duty skipped under pace (added 2026-11-17)

*Dated addition, session A1, on amos-assistant's second audit: 10.2 ran no new search, and this is the break that
decides decision 2.* A research leg, with no shell and confirming it used none, fetched the following. Some
primary pages refused it (NEJM 403, PubMed and PMC cookie walls); each row says where a secondary page stands in.

| # | Source | Depth | Grade | Figure and conditions | Verbatim | Scope |
|---|---|---|---|---|---|---|
| R1 | ISMP, [hierarchy of effectiveness](https://home.ecri.org/blogs/ismp-alerts-and-articles-library/implement-high-leverage-and-layered-risk-reduction-strategies-using-ismp-s-hierarchy-of-effectiveness), 2026 | PRIMARY | B (a safety non-profit; a framework, not a measurement) | forcing functions and automation rank high; checklists medium; rules and education low | rules and policies are "important but frequently violated and therefore unreliable" | Medication safety; silent on how forcing functions fail |
| R2 | Degani and Wiener, [NASA CR-177549](https://ntrs.nasa.gov/citations/19910017830) | ABSTRACT | B (NASA-funded field study) | none | "the interaction between production pressures and checklist usage" | Flight-deck normal checklists |
| R3 | Brown et al., [BMJ Open Quality 2021](https://researchnow.flinders.edu.au/en/publications/surgical-safety-checklist-audits-may-be-misleading-improving-the-/) | ABSTRACT | E (PR), one site | **observed compliance 3.5% against 100% documented**; 63% after four improvement cycles | "compliance of only 3.5%" … "despite a documented compliance of 100%" | **The artefact produced without the act** |
| R4 | Urbach et al., NEJM 2014, with Leape's editorial, via [a blog quoting both](https://theincidentaleconomist.com/wordpress/?p=54007) | SECONDARY | A for the outcome data (about 216k procedures); E for Leape's reading | a mandated checklist, 98% reported compliance; mortality 0.71% to 0.65% (P=0.13), not significant | "If a checklist is required, the person responsible for documentation will ensure that all boxes are ticked." | **Argues the other way on checklists:** a mandate without real compliance moved nothing |
| R5 | Haynes et al., NEJM 2009, via [EurekAlert](https://www.eurekalert.org/news-releases/823095) | SECONDARY | E (PR), before-and-after; R4 did not reproduce it under a mandate | complications 11% to 7%, deaths 1.5% to 0.8%, 8 hospitals | as the figure | **Argues FOR checklists**, where locally implemented |
| R6 | Koppel et al., JAMIA 2008, via [ScienceDaily](https://www.sciencedaily.com/releases/2008/07/080701083525.htm) | SECONDARY | E (PR), five hospitals | bar-code overrides for 4.2% of patients and 10.3% of medications charted; 15 workaround types | staff affixed "extra copies of patient ID barcodes on desks, scanning machines, clipboards, supply room, and doorjambs" | **A forcing function defeated by producing its artefact without its act** |
| R7 | Poon et al., NEJM 2010, via [Pharmacy Times](https://www.pharmacytimes.com/view/pharmacytechnews-0510) | SECONDARY | E (PR), one centre | "a 41% relative reduction in errors" | as the figure | A forcing function that worked |
| R8 | van der Sijs, [thesis](https://repub.eur.nl/pub/16936) | ABSTRACT | E | "Drug safety alerts were overridden in 90% of cases" (no denominator in the abstract) | low specificity and "unnecessary workflow disruptions" cause override | An overridable check becomes habitually overridden |

**What it says about (d'):**
- **(d') as written is a duty of the caller,** the lowest rung of R1's hierarchy. It is the same shape that broke on
  its first occasion (10.1).
- **A gate in the commit route** that refuses a note without a re-fetch record moves the check up a rung. But
  R3 and R6 show the risk: the artefact can then be produced without the check being done, by the party the
  gate constrains. A record the author writes about the author's own sources is that artefact.
- **What R3 to R6 point to:** the check survives where it is done by the party that holds the gate, on its own
  run, so the act and its record are produced by the same independent hand.
- **R8 adds a limit:** a check that fires on everything is overridden. So it should fire only on what a decision
  rests on: the external rows of an ask.

### 10.7 Decision 2 refined again: (d'')

**(d'') replaces (d').** The re-fetch check is not the author's duty. It is a step of the PRESENTATION.
- Before the coordinator presents an ask, it runs the re-fetch checker itself on the ask's external citation rows,
  passed as text, web only. This is the same act in which it already runs the figure checker on the draft.
- It records the verdict counts beside the figure-checker verdicts.
- It returns any PARTIAL, ABSENT or MISATTRIBUTED row to the author before presenting.

**Why the presenter:**
- the coordinator holds the gate (nothing reaches Hussain except through it);
- its run produces the record, so the author cannot produce one without the check (R3, R6);
- it fires only on asks (R8).

**What this changes beyond role 4:** the coordinator's ruled brief (role 2, "run the figure checker on the
draft") gains one act. That is an amendment to a RULED role, so it is Hussain's (section 9's flag, carried). The
alternative that leaves role 2 untouched is (d'), with the author's duty, which 10.1 shows is skipped.

**A code gate in the commit route is NOT proposed.** A commit cannot re-fetch, so it could check only that a
record exists, which is the artefact R3 and R6 show being faked.

**Revised decision 2 (replaces 10.5's item 2):** **(d'')**, the coordinator runs the re-fetch checker at
presentation on the ask's external rows, which amends role 2's brief by one act. **Recommended: yes.** The
measured cost is about 85k tokens and 2.5 minutes per 22 rows (10.4). It also answers role 6's decision 2.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| B | ISMP, [hierarchy of effectiveness](https://home.ecri.org/blogs/ismp-alerts-and-articles-library/implement-high-leverage-and-layered-risk-reduction-strategies-using-ismp-s-hierarchy-of-effectiveness),  (line 360) |
| B | Degani and Wiener, [NASA CR-177549](https://ntrs.nasa.gov/citations/19910017830) (line 361) |
