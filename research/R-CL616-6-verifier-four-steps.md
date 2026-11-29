# R-CL616-6: role 6 (the verifier), decisions 1, 3 and 4, the four steps run fresh

F149 / CL-616. Session A10, worktree wt-A10, 2026-11-29. **Status: research. Nothing is built.**

**Four-step: step 2 of 4**

**Why a fresh note.** `research/R-CL616-role-6-verifier.md` (A1, 2026-11-16 to 11-17) ran the four steps in its
section 10, with a pre-registered simulation (185fe028, committed before the run). `tools/ask_readiness.py` reads
it NOT READY because it has no step headings and no results heading, and a late rename cannot cure the order
(CL-922). Under Hussain's direction 0766b79b the steps are run here fresh, one commit each. The A1 note is a
source. Decision 2 (the external-claims verifier) is answered by role 4's decision 2 and is carried in
`research/R-CL616-4-research-leg-four-steps.md`, not here.

**The open decisions** (ledger addendum 1358, read 2026-11-29; no CL-616 ruling after it; `tools/rulings_tickets.py`
lists none):
- **D1, the definition:** what checks an ask's internal claims (figures, states, attributions about our own
  estate) against the primary stores before Hussain reads it, and who chooses which claims are checked.
- **D3, the tier and runner.**
- **D4, the qualifying replay RP-VER-1.**

## 1. Step 1: break each option alone, on our stores

Measured on 2026-11-29 by session A10; each row names its store and method.

### 1.1 What the stores say

| # | Measure | Value | Store and method |
|---|---|---|---|
| M1 | Figure-check verdicts parsed from the one-week experiment (2026-11-13 to 11-20) | 731 verdict lines over 49 runs, about 15 claims a presentation | `data/governance/figure_checks.jsonl`, `checker_text`, lines matching `Cn: VERDICT \| claim \| file \|`; script `C:/t/a10/fc_files.py` (scratch) |
| M2 | Verdicts whose cited file is the author's OWN note | **249 of 731 (34%)**: 217 cite a `research/` note, 32 a session memory file. **175 of the 416 VERIFIED (42%) rest on such a note** | same, classed by the cited path |
| M3 | Verdicts citing a primary store, code or the ledger | 308 of 731: ledger 195, code 70, `data/` 43 | same |
| M4 | WRONG verdicts on author-note citations | 42 of 249 (17%): the checker found the presentation disagreeing with its own source note | same |
| M5 | Figure checks run since 2026-11-20 | **0** (window closed; **CL-989**, vault 874ce50c) | same store |
| M6 | The verifier simulation (A1, pre-registered 185fe028) | 8 author-chosen claims, 2 planted: 2 of 2 caught, 6 of 6 true verified, about 92k tokens on Haiku | the A1 note 10.4 |
| M7 | Who chose the claims in M6 | the author (A1) | the A1 note 10.1 |

### 1.2 D1, the definition

| Option | What it is | Where it breaks, alone | Found by |
|---|---|---|---|
| D1-0 | status quo: the coordinator asks the author, and the figure checker reads "the record" | **42% of its VERIFIED verdicts rest on the author's own note (M2).** A presentation that agrees with a wrong note reads VERIFIED. And since 2026-11-20 the figure checker does not run at all (M5) | M2, M5 |
| D1-V1 | no new role | the same break as D1-0: nothing checks a note against the stores | M2 |
| D1-V3 | a verifier given bare claims the AUTHOR lists, checked against primary stores | **the author chooses what is checked (M7).** A claim left off the list is never checked; the one simulation had the author pick all 8 | M6, M7 |
| D1-V3' | A1's refinement: the figure checker's extraction step lists EVERY claim; the verifier re-derives each from a primary store | **it is built on the figure checker's extraction, which has not run since 2026-11-20 (M5).** At about 15 claims a presentation (M1) and M6's about 92k tokens per 8 claims, it is roughly 170k tokens a presentation, an a priori scaling from one run, not a measurement | M1, M5, M6 |
| D1-V1' | A1's alternative: amend the figure checker's brief so a `research/` note or the checked artefact is never a valid source for a verdict | it closes M2's break in one sentence, but it **also rests on a checker that is not running (M5)**, and it keeps the checker reading the whole draft, the framing the bare-claims design exists to remove | M2, M5 |

**What survives step 1 for D1:** no option whole. D1-0 and D1-V1 break on the source rule (M2); D1-V3 on
selection (M7); D1-V3' and D1-V1' each repair one of those, and **both stand on a check that stopped running
nine days ago (M5).** The break shared by every option is that the presentation step itself is not running.

### 1.3 D3, the tier and runner

| Option | Where it breaks, alone | Found by |
|---|---|---|
| D3-1 `review`, `separate_session` | no break on the record: M6's run was a separate agent of a different size, read-only. It costs a headless run per presentation, the same shape as the figure check, which lapsed when its window closed (M5) | M5, M6 |
| D3-2 `check`, `in_session` (the figure checker's tier and runner) | the verifier would read in the presenter's context, where the draft and its framing sit; the bare-claims rule is the reason the role exists (the A1 note section 5, S6) | the A1 note section 5 |

**What survives step 1 for D3:** D3-1, with the figure check's lapse as its risk.

### 1.4 D4, the qualifying replay RP-VER-1

| Option | Where it breaks, alone | Found by |
|---|---|---|
| D4-1 RP-VER-1 as first proposed (the A1 note section 6) | cost a priori; planted-digit detection untested at proposal | the A1 note 10.1 |
| D4-2 RP-VER-1 with the planted-digit shape of M6 | **plants only digits and dates.** M4's real defects include attribution and state claims ("ruled", "ready to build"; the 2026-11-17 sample under CL-989), which M6 never planted. And the author held the key and chose the claims (M7) | M4, M6, M7 |
| D4-3 no replay | the role is never qualified; the holder stays provisional with no measured error rate | the A1 note section 5, "Holder" |

**What survives step 1 for D4:** none whole; D4-2's plant set is narrower than the defects the store shows.

### 1.5 What step 2 must answer

1. For D1: what audit practice says about the SOURCE an independent check may use (never the auditee's own
   working paper as the evidence), and about who selects what is checked.
2. For D1 and D3: how a recurring check is kept running after a trial window (the lapse in M5).
3. For D4: how a checker is qualified on the defect classes the store shows (attribution and state, not only
   digits), with a key the author does not hold.

## 2. Step 2: sources at the breaks, fetched and quoted

A research leg (the placed `research-leg` agent; it reports WebSearch, WebFetch, one Grep of `research/` and one
failed Read, with no shell) fetched these on 2026-11-29. Its quotes came through WebFetch's extracting model, so a
separate `web-fetch` agent re-fetched nine load-bearing quotes the same day, reading verbatim text. Its verdicts
are in the last column. PDFs (ISA 500 from the FRC, the IIA 2024 standards, Just et al. 2014, Duflo et al. 2013,
Papadakis et al. 2018) came back unreadable, and PCAOB AS 1105, AS 2315 and AS 15 returned 403. None of them is
used.

### 2.1 At D1's source rule: what an independent check may rely on

| Grade | Source | Depth | Figure and conditions | Verbatim | Scope | Re-fetch |
|---|---|---|---|---|---|---|
| B (a standard-setter; sells nothing) | AUASB, [ASA 500 Audit Evidence](https://standards.auasb.gov.au/node/299), A35 and paragraph 9 | PRIMARY | no figure; reliability ranked: independent outside sources, evidence obtained directly, documents | "Audit evidence obtained directly by the auditor (for example, observation of the application of a control) is more reliable than audit evidence obtained indirectly or by inference" | **argues partly the other way:** the entity's own information may be used once it is TESTED (paragraph 9, "When using information produced by the entity, the auditor shall evaluate whether the information is sufficiently reliable for the auditor's purposes") | VERIFIED, both |
| B (BDO sells audit and IT-audit services) | BDO, [IT audit considerations for information produced by the entity](https://www.bdo.com/insights/assurance/it-audit-considerations-for-information-produced-by-the-entity-ipe), 2026 | PRIMARY | trace from source to report and vouch from report back to the source | "Select items from the report and vouch back to source records to confirm accuracy" | guidance, not a measurement; strong controls reduce direct testing, never remove it | not re-fetched; shaping only |
| E (a preprint; one system, one author) | Canedo 2026, [Oracles That Cannot Fail](https://arxiv.org/html/2608.17214) | PRIMARY (first 100k of 146k characters) | air traffic simulator, 366 mutants; an oracle based on the system's own state detected 73.68% against 94.74% | "A test oracle that obtains its expected value from the system it is judging cannot fail." | software oracles; the closest parallel to a checker that cites the author's own note | VERIFIED (the extractor's summary had called it absent) |
| B (sells nothing; a National Academies report) | NASEM 2019, [Reproducibility and Replicability in Science](https://www.nationalacademies.org/read/25303/chapter/2) | PRIMARY (that chapter) | reproducing means re-running from the same data and code | "obtaining consistent computational results using the same input data, computational steps, methods, code" | studies, not presentations; says nothing on who checks | not re-fetched; shaping only |

### 2.2 At D1's selection: who chooses what is checked

| Grade | Source | Depth | Figure and conditions | Verbatim | Scope | Re-fetch |
|---|---|---|---|---|---|---|
| B (sells nothing) | AUASB, [ASA 500](https://standards.auasb.gov.au/node/299), A63 to A65 | PRIMARY | all items, specific items or a sample, each chosen BY THE AUDITOR; 100% examination fits small populations and automated, repetitive processes | "The judgemental selection of specific items is subject to non-sampling risk" | never says the audited party chooses | **UNFETCHABLE-TRUNCATED** (the verbatim read stopped near character 39,952 of 66,975, before A63) |
| B (sells nothing; J-PAL summarising research it is affiliated with) | J-PAL, [third-party audits in Gujarat](https://www.povertyactionlab.org/case-study/strengthening-third-party-audits-reduce-pollution?lang=pt-br), on Duflo, Greenstone, Pande and Ryan, QJE 2013 | SECONDARY; **figures second-hand** (the QJE PDF was unreadable) | randomly assigned, commonly paid, monitored auditors were "80 percent less likely to submit a false pollution reading" | "auditors were randomly assigned to industrial plants, paid from a common pool, monitored for accuracy, and paid a bonus for accurate reports" | four changes bundled, so who-selects cannot be separated; human auditors | VERIFIED |
| B (sells nothing; the author's own post on her paper) | Short, [Coming Clean and Cleaning Up](http://corpgov.law.harvard.edu/2008/06/27/coming-clean-and-cleaning-up-is-voluntary-disclosure-a-signal-of-effective-self-policing/), on Toffel and Short (J. Law & Econ. 2011) | SECONDARY | self-reporting helped only facilities with clean records | "We find no evidence of improvement among facilities with more problematic compliance histories." | **argues the other way, on a condition**; self-reported violations, not checked-party selection of claims | VERIFIED |

ASA 530 paragraph 8 was re-fetched by the leg and **agrees** with the A1 note's R1 and R2. The published Toffel
and Short abstract and the HKS abstract page are abstract-only, NOT USED.

### 2.3 At D1 and D3: a check that lapses when its window closes

| Grade | Source | Depth | Figure and conditions | Verbatim | Scope | Re-fetch |
|---|---|---|---|---|---|---|
| C (a consultancy author's practitioner essay, "some teams"; no measurement) | Hodgson 2017, [Feature Toggles](https://martinfowler.com/articles/feature-toggles.html) | PRIMARY | removal tasks, expiry dates and "time bombs" that fail a test after expiry | "which will fail a test (or even refuse to start an application!) if a feature flag is still around after its expiration date" | flags in code; no rates | **UNFETCHABLE-TRUNCATED**; shaping only |
| B (LaunchDarkly sells a feature-flag platform; its own spec) | LaunchDarkly, [flag statuses and lifecycle](https://launchdarkly.com/docs/home/flags/flag-status) | PRIMARY | "Ready to archive" after 30 days inactive and other rules; it SURFACES the decision and a person acts | "you must specifically archive a flag for it to be in this stage." | the decision is surfaced, not forced | not re-fetched |
| B (Uber engineering promoting its own open-source tool) | Uber, [Piranha](https://www.uber.com/blog/piranha/), 2020 | PRIMARY | about 2,000 stale flags removed; a weekly diff assigned to the flag's author | "developers don't always prioritize flag cleanup, so may not use it as frequently as needed." | no land rate | not re-fetched |
| B (an advocacy think tank; its author co-wrote the study) | Quandt 2026, [Economic Effects of Sunset Laws](https://www.archbridgeinstitute.org/the-economic-effects-of-sunset-laws/), on Jones and Quandt 2025 | SECONDARY; **figure second-hand** | forced reviews' gains come early, then fade | "the process became routine and less reforming" | **argues the other way on forcing reviews**: they decay into routine | not re-fetched; shaping only |

### 2.4 At D4: qualifying a checker on the defect classes that occur

| Grade | Source | Depth | Figure and conditions | Verbatim | Scope | Re-fetch |
|---|---|---|---|---|---|---|
| A (ICSE 2021, an industrial replication of Just et al. 2014; the leg read the arXiv text) | Petrovic, Ivankovic, Fraser and Just, [Does mutation testing improve testing practices?](https://arxiv.org/html/2103.07189v1) | PRIMARY | 1,043 of 1,502 high-priority bugs (about 70%) had a coupled planted fault; the uncoupled lacked an operator | "mutation testing would have reported a fault-coupled mutant in the bug-introducing change." | code; what is missed depends on the plant set | not re-fetched in this note (role 4's step 2 read the same paper) |
| E (a 2026 replicability preprint) | Zhao, Zhou and Cohen, [mutation scores of LLM-generated tests](https://arxiv.org/html/2607.22880) | PRIMARY (first 100k of 116k characters) | mutation score against real-bug detection: Pearson 0.475 to 0.511, weak within a model | "the usefulness of coverage and mutation is highly context-dependent" | **argues the other way**: a planted-fault score need not predict the real-fault score | not re-fetched |
| E (SIGIR 2024) | Venktesh et al., [QuanTemp](https://arxiv.org/html/2403.17169) | PRIMARY | macro-F1 by claim type: temporal 60.29, statistical 49.55, comparison 40.72 | "we observe comparison based numerical claims to be the hard as they are mostly compositional" | numerical claims; older NLI baselines | **UNFETCHABLE-TRUNCATED**; the figures are the leg's read only |
| E (ICLR 2024 per the authors) | Sharma et al., [Towards Understanding Sycophancy](https://arxiv.org/html/2310.13548) | PRIMARY (first 100k of 141k characters) | a user's wrong suggestion cut accuracy by up to 27% | "When a user presents an incorrect claim, AI assistants sometimes do not correct the user" | chat assistants, older models; the direction of the bias, not its size here | VERIFIED (the extractor's summary had called it partial) |
| E (preprint) | Li et al. 2024, [AttributionBench](https://arxiv.org/html/2402.15089) | PRIMARY | about 80% macro-F1 binary; most failures are insensitivity to numbers, dates, names | "even a fine-tuned GPT-3.5 only achieves around 80% macro-F1 under a binary classification formulation." | attribution to a web passage; not state claims such as "ruled" | role 4's step 2 re-fetch VERIFIED a sentence from the same section |

Not used: Just et al. 2014, FEVER and SciFact (not fetched in full).

### 2.5 What the two re-fetches of this work showed (our own runs, 2026-11-29)

- Across role 4's and role 6's re-fetches, 16 quotes: 11 VERIFIED, 0 ABSENT, 4 UNFETCHABLE (3 because the verbatim
  read stops near character 40,000 of a longer page), 1 summary-only.
- **The extractor's summary was wrong on 6 rows**: it called a quote absent or partial while the verbatim text
  held it (role 4: R1, R3, R4, R6; role 6: Q4, Q9).
- So a checker that reads through the extractor's summary will report false defects, and one that stops at
  40,000 characters cannot see a passage further in. Role 4's step 3 (D2-g) carries both as limits; step 4 must
  measure them.

### 2.6 What step 2 says at each break

- **D1, source:** audit standards rank evidence the checker obtains directly above the checked party's own
  documents, and allow the latter only once tested (ASA 500 A35 and paragraph 9, VERIFIED). An oracle that takes
  its expected value from what it judges cannot fail (Canedo, VERIFIED; one system). So a verdict that cites the
  author's note is at most a lead to the primary source, never the evidence.
- **D1, selection:** every standard fetched has the checker select, and names 100% testing for small or
  automated populations (ASA 500, re-fetch truncated). Checked-party choice of auditor went with false reports
  (Gujarat, second-hand, bundled). Self-reporting helped only where the record was clean (Short, VERIFIED).
- **D1 and D3, lapse:** practice surfaces or assigns the expiry decision; only a "time bomb" forces it (Hodgson,
  C). Forced reviews fade into routine (Quandt, advocate). Nothing measures how often the decision is skipped.
- **D4:** planted faults stand in for about 70% of real code faults (Petrovic, A), but the link is
  context-dependent (Zhao). Checker accuracy differs by claim type (QuanTemp), attribution checking sits near 80%
  (AttributionBench), and a checker moves toward a belief it is shown (Sharma, VERIFIED). So the plant set must
  span the claim types our store shows, and the checker must not see the author's framing.
