# R-CL1548-1: a team of reviewers under the builders' discipline (roles, hand-out and report, vendor independence, cost, and whether a review blocks a close)

Session A10, worktree wt-A10, F149-AGENT-ROLE-REGISTRY / CL-1548, 2026-12-23. Handed by amos-assistant on
2026-12-23 ("Hussain asked about it by name today"). The row is **needs_ruling YES**: the design is Hussain's to
approve after these four steps. This note does not build it.

**His words** (2026-12-22, answering R-CL1274-1, relayed verbatim by amos-assistant and carried on the row):
*"for reviewing, for a system this complex, we dont need just one reviewer, just like how we have a team of
builders, we need a team of reviewers following the same discipline our builders are following so we have team
of builders and testers making sure AMOS is working securely, seamlessly, modular and succesfully"*.

**What the row asks the four steps to cover:** (1) the roles (security, correctness, modularity, performance,
Sharia/compliance); (2) how reviewers are handed work and report, W6-style; (3) independence, a second model
vendor for some or all reviewers (R-CL1274-1's open half); (4) cost; (5) how a review blocks or passes a close.

## 1. Step 1: each option broken alone on our stores

### 1.1 What runs today (code), measured on this tree at e52f3c115

- `adaptive_apex/governance/agent_roles.py` declares ONE review role over a cluster's diff, `reviewer_at_submit`:
  *"review a cluster's diff for correctness and side effects when its close is submitted; its findings inform
  the owner and never change a verdict"*, runner `separate_session`, replay `RP-REVIEW-3`.
- **Nothing invokes it.** A grep of `adaptive_apex/`, `scripts/` and `tools/` for `reviewer_at_submit` and
  `REVIEWER_BRIEF` finds only the registry, its replay (`scripts/run_role_replay.py`) and its gate
  (`scripts/mc_cl616_role_registry.py`). `adaptive_apex/governance/close_queue.py` has no review step. So the
  "one advisory reviewer" the row describes is a declared role with no runner on the close route: today there
  is **no** review at submit.

### 1.2 The only scored review evidence we hold: the RP-REVIEW-3 pilot

Derived from data: `artifacts/cl616_role_replays/2026-11-12_reviewer_at_submit_*_2.json`, three Claude models
on the same five real defect-introducing commits, scored by `run_role_replay` against a line-keyed answer key
with a seeded decoy (`RP-REVIEW-3_cases.json`). Measurement script `research/data/R-CL1548/step1_team_vs_one.py`,
output `step1_team_vs_one.json`; noise `step1_noise.py`, output `step1_noise.json`.

| Reviewer(s) | Defects found (of 5) | Cost of the 5 reviews, USD |
|---|---|---|
| claude-haiku-5-5 | 0 | 0.64 |
| claude-opus-5-5 | 1 (CL-470) | 5.60 |
| claude-sonnet-5-5 | 1 (CL-472) | 2.21 |
| opus + sonnet | **2** | 7.81 |
| all three | 2 | 8.45 |

- **A second reviewer doubled what was found** (1 to 2 of 5): opus and sonnet found DIFFERENT defects.
- **Three of five were missed by every Claude model**: CL-423 (performance: nine MC gates over the release
  gate's 900 s budget), CL-589 (creation-rule semantics: "after trading day N" not read as a time exit) and
  CL-497 (live cost: a market-on-open fill benchmarked against the pre-close quote). Each is a DOMAIN defect,
  not a code-shape one.
- **Small N: five commits.** Nothing here is a rate; it is a direction to pre-register (step 4).

### 1.3 Each option, broken alone

**O1. Keep one advisory reviewer (the registry as it stands), and wire it at submit.**
- Breaks on 1.2: the best single reviewer found 1 of 5. It is the configuration the row names as the gap.

**O2. A team of general reviewers on several Claude models, advisory.**
- Holds on 1.2: two models found two disjoint defects.
- Breaks: three of five defects were missed by every Claude model. A same-vendor team leaves a shared blind spot
  (CL-1274's exposure, R-CL1274-1).

**O3. A team by DOMAIN (security, correctness, modularity, performance, Sharia/compliance), advisory.**
- The three shared misses are each a domain defect (performance, creation semantics, live cost), which a
  domain brief would point at. **No domain brief has ever been run**, so this is untested on our stores (grade E).
- Breaks: the row's five domains do not name creation-rule semantics or live cost/execution, the domains two of
  the three shared misses sit in. A fixed list of five would have missed them by construction.

**O4. A second model vendor for some or all reviewers.**
- Holds on 1.2: all three misses are shared by one vendor's models, which is the exposure a second vendor is for.
- Breaks: we hold no measurement of any non-Claude reviewer on these cases, so whether it finds any of the three
  is not known. It also needs a second provider account and its own key handling (S11), which is an operator act.

**O5. A review that BLOCKS a close on a HIGH finding.**
- **Breaks hard on 1.2.** Opus and sonnet rated their real hits MEDIUM and raised no HIGH at all, so a block on
  HIGH would have stopped **none** of the five defective commits. Haiku raised a HIGH on 3 cases and hit none of
  them, so it would have stopped three for the wrong reason.
- Noise: 20 to 24 findings over 5 cases per model, about 4 to 5 per commit.

**O6. When the review runs: every submit, or once per cluster at its CLOSED verdict.**
- Derived from data: the live close queue `data/governance/close_queue.jsonl` (sha256 7190327c6240, 2026-11-06 to
  2026-12-23, read-only; script `step1_close_volume.py`, output `step1_close_volume.json`): 669 submits of 232
  clusters, about **21.9 submits a day** over the last 14 days. Of 269 finished closes: 51 CLOSED, 174
  NOT_CLOSED, 43 DIED, 1 REFUSED.
- At the pilot's opus + sonnet rate (USD 7.81 / 5 = about 1.56 a commit), reviewing every submit is about
  **USD 34 a day**. Reviewing once per CLOSED cluster is about USD 1.7 a day (51 in 47 days). Most submits do not
  close, so a review per submit mostly reviews work that comes back anyway.
- Breaks: a review after CLOSED comes after the verdict, so it can only reopen, never prevent.

**Step 1 finds:** no single option survives alone. The evidence points to a small team of DIFFERENT reviewers
(models and briefs), advisory rather than blocking on a severity word, run at a point where it can still matter.
The domain list must come from where defects have actually landed, not from a fixed five. All of it rests on
N = 5, so step 4 must pre-register the comparison on a larger case set before anything is built.

## 2. Step 2: the sources, graded and quoted from full text

Read in full on 2026-12-23 by a research-leg agent (whole PDFs; quotes verbatim; a mangled dash or ligature
restored). Not committed: cited by URL. Bacchelli & Bird 2013, McIntosh et al. 2016 (EMSE), Goel et al. 2025,
Buck 1981 and Sauer et al. 2000 were NOT read in full and are NOT USED.

| Grade | # | Source | Quote, verbatim | Scope as the source states it; what it does not cover |
|---|---|---|---|---|
| A | S1 | Porter, Votta, Basili, "Comparing Detection Methods for Software Requirements Inspections: A Replicated Experiment", IEEE TSE 21(6):563-575, 1995 (UMD CS-TR-3327.1, https://api.drum.lib.umd.edu/server/api/core/bitstreams/332d6328-bdce-4726-9102-e00bac748f9a/content) | "Scenario reviewers were more effective at detecting the faults their scenarios are designed to uncover, and were no less effective at detecting other faults than both Ad Hoc or Checklist reviewers"; "The Checklist method – the industry standard, was no more effective than the Ad Hoc detection method." | Replicated inside the paper. 48 students, requirements documents, not code; specialised by fault class, not by security or domain |
| A-unreplicated | S2 | Porter, Siy, Toman, Votta, "An Experiment to Assess the Cost-Benefits of Code Inspections in Large Scale Software Development", IEEE TSE 23(6):329-346, 1997 (https://userweb.cs.txstate.edu/~rp31/papersSQ/PorterEtAl_TSE.pdf) | "There was no difference between two- and four-person inspections, but both performed better than one-person inspections." (§3.7); "inspectors often found completely disjoint sets of defects." (§2.3.2) | One project at Lucent, one language; specialised roles not tested |
| A-unreplicated | S3 | Rigby & Bird, "Convergent Contemporary Software Peer Review Practices", ESEC/FSE 2013, DOI 10.1145/2491411.2491444 | "Convergent Practice 4: Two reviewers find an optimal number of defects" (§4.2); "We do not want to make strong claims about review effectiveness because these measures are proxies of the number of defects found" (§4.3) | Defects proxied by comments; the two-reviewer claim is carried from S2 |
| A-unreplicated | S4 | McIntosh, Kamei, Adams, Hassan, "The Impact of Code Review Coverage and Code Review Participation on Software Quality", MSR 2014 (https://rebels.cs.uwaterloo.ca/papers/msr2014_mcintosh.pdf) | "Components with high rates of participation in code review tend to have fewer post-release defects." (RQ2) | Three open-source systems, correlational; reviewer COUNT not measured |
| C (two-page talk; no method; Microsoft-internal, nothing sold) | S5 (other way) | Czerwonka, Greiler, Tilford, "Code Reviews Do Not Find Bugs", ICSE 2015 SEIP (https://microsoft.com/en-us/research/wp-content/uploads/2015/05/PID3556473.pdf) | "Only about 15% of comments provided by reviewers indicate a possible defect, much less a blocking defect." | No sample size or method; usefulness judged by the author of the change |
| A-unreplicated (ICML 2025) | S6 (other way) | Kim, Garg, Peng, Garg, "Correlated Errors in Large Language Models", ICML 2025, arXiv 2506.07962 | "models with the same provider (company), with the same base architecture, or with similar sizes have more correlated errors."; "using multiple different models is not a panacea." | MMLU and resume scoring; no code-review task |
| A-unreplicated (arXiv 2412.18531v2; the ICSE SEIP venue is second-hand; Beko uses the tool and does not sell it) | S7 | Cihan et al., "Automated Code Review In Practice" (https://arxiv.org/pdf/2412.18531v2) | "73.8% of the comments are labeled as "Resolved," while 21.3% are labeled as "Won't Fix.""; "The overall average pull request closure duration increased from five hours and 52 minutes before the introduction of CodeReviewBot to eight hours and 20 minutes after its implementation." | One company, one tool; a comment-resolution policy, not a severity gate; recall not measured |
| C to decide on; E as a method (unreviewed preprint) | S8 | Cihan, İçöz, Haratian, Tüzün, "Evaluating Large Language Models for Code Review", arXiv 2505.20206v1 | "Gemini is more likely to misclassify "Incorrect" code blocks as "Correct," whereas GPT4o tends to make the opposite error more often." | Python, HumanEval-sized problems; two vendors, no ensemble tested |

**What the sources settle and what they leave open:**
- **(a) Team size:** S2 (controlled, code) finds two reviewers beat one and four did no better than two, with
  disjoint defect sets (median overlap 0). S3 reports a median of two across firms. Our pilot (step 1) is the
  same shape: two models, two disjoint finds.
- **(b) Specialised reviewers:** only S1, on requirements: a reviewer given a fault class finds more of that
  class and no fewer of the rest, while a shared checklist adds nothing. No source tests code review specialised
  by security, performance or domain. That is grade E: pre-register it.
- **(c) A second vendor:** S6 argues the other way. Errors correlate across vendors, more within one provider,
  and most among the most accurate models; diversity "is not a panacea". S8 shows two vendors erring in opposite
  directions on code, but tests no ensemble. Whether a second vendor finds our three shared misses is unmeasured.
- **(d) Blocking on severity:** no source tests it. The nearest (S7, a resolution gate) shows 21.3% of bot
  comments marked "Won't Fix" and merge time up 42%. S5 and S2 put true-defect findings at about 13-15% of what
  reviewers raise. Together with step 1's O5 break, the evidence argues against a severity-word gate.

## 3. Step 3: the options refined, and the recommendation

### 3.1 Where defects actually land (own measurement)

Derived from data: the vault register `05-build/open-items.md` at the vault's HEAD (sha256 0eb9f1144f50),
1,523 CL rows by their bracketed domain tag (`research/data/R-CL1548/step3_domains.py`, output
`step3_domains.json`). Top tags: GOVERNANCE 440, HEALTH 150, CREATION 92, DATA 78, LIVE 64, COST 61, TESTING 60,
HARNESS 52, TESTS 49, GATES 38, RESEARCH 38, FABRIC 32, LIVE PATH 30, RELEASE 26, FORWARD 19, COMPLIANCE 15.
~~**No row carries a SECURITY or PERFORMANCE tag.**~~ *(struck 2026-12-24: three rows carry [SECURITY], CL-1204, CL-1246, CL-1387; none carries PERFORMANCE; section 8)* Performance defects exist (CL-423 is tagged GOVERNANCE), so a
tag is not a domain census; but it says the row's five names do not match where this estate's defects are filed.

### 3.2 The refined set

- **R1. Two reviewers on two different models, each with a different brief, per hand.** S2 and S3 put the gain
  at the second reviewer, and step 1's pilot found two disjoint defects with two models. A third adds cost the
  sources do not support (S2: four no better than two).
- **R2. The briefs are by DOMAIN, read from the register, not a fixed five.** S1: a reviewer pointed at a fault
  class finds more of it and no fewer of the rest; a shared checklist adds nothing. The domain for a hand is
  read from its rows' tags, grouped as: trading path (CREATION, DATA, LIVE, LIVE PATH, COST, FORWARD, REGIME,
  TESTER), governance and tooling (GOVERNANCE, RELEASE, FABRIC, HARNESS, RULINGS, EVIDENCE), assurance (HEALTH,
  TESTING, TESTS, GATES, SCENARIO), and compliance (COMPLIANCE, and any Sharia touch, S13). Every hand also gets
  one cross-cutting brief: correctness and side effects (today's `REVIEWER_BRIEF`) with security (S11, secrets,
  external sends) and performance (time budgets, as CL-423) added to it, because neither has its own tag.
- **R3. A review blocks only through EVIDENCE, never through a severity word.** Step 1's O5 break (no HIGH on a
  real hit) and S7 (21.3% "Won't Fix", merge time up 42%) rule out a severity gate. Instead a reviewer's finding
  becomes a RED plant (a failing test naming the defect). A plant the owner accepts runs in the close like any
  test, so a real defect stops the close through the existing NOT_CLOSED route, and a wrong finding costs the
  owner one read, not a stall.
- **R4. When: once per hand, at the hand's FIRST submit,** on the hand's commits. Not every resubmit (21.9 a day,
  most come back NOT_CLOSED for other reasons), and not after CLOSED (too late to prevent). About 232 clusters in
  47 days, ~5 a day: at the pilot's ~USD 1.56 for two reviewers, about **USD 8 a day**.
- **R5. Hand-out and report, W6-style:** the assistant hands the review as it hands a build
  (`assignments.py hand` with a reviewer session), and the reviewer reports LANDED (findings with file, quote,
  mechanism, fix), PLANTS (the red tests offered), and NONE where empty. The findings are recorded beside the
  close, as `reviewer_at_submit`'s record says.
- **R6. A second vendor: not built now, pre-registered.** S6 argues errors correlate across vendors too; S8 shows
  two vendors erring oppositely. Whether a second vendor finds our three shared misses is the measurement. It
  needs a provider account and its key handling (S11), an operator act.

### 3.3 The recommendation

**Adopt R1 + R2 + R3 + R4 + R5 as the reviewer team, and run R6 as a pre-registered trial.**

- **What it does that today's registry does not:** a review actually runs on every hand (today none does),
  with two independent readers, and a real defect can stop a close.
- **What it costs:** about USD 8 a day at R4's rate.
- **What it does not claim:** step 1's N is five. The pilot cannot say a domain brief finds CL-423, CL-589 or
  CL-497, only that general briefs on Claude did not. That is step 4's test.
- **What it does not re-open:** `reviewer_at_submit`'s ruled purpose ("inform the owner and never change a
  verdict") is kept for the finding. Only an ACCEPTED plant changes a verdict, through the tests the close
  already runs.
- **Hussain's calls** (the row's YES): the team's shape; R3's evidence route in place of a severity gate; the
  spend; and whether to fund R6's second vendor.

## 4. Step 4: pre-registration of the R-CL1548-1 gate (2026-12-23, A10; before the gate exists)

**Gate:** `scripts/mc_cl1548_reviewer_team.py`, written after this commit and committed alone. It drives
`scripts/run_role_replay.py`'s runner and scorer unchanged; the only thing it adds is a brief per arm.

**Cases:** RP-REVIEW-3's 27 real defect-introducing commits and their line-keyed answer key with its seeded
decoy (`artifacts/cl616_role_replays/RP-REVIEW-3_cases.json`, seed 6163), unedited. The five pilot commits are
among them and are reported apart, because step 1 read them.

**Arms** (two models each, claude-opus-5-5 and claude-sonnet-5-5, one run per case per model):
- **G:** today's `REVIEWER_BRIEF`, the general brief.
- **D:** step 3's R2: a domain brief plus the cross-cutting correctness, security and performance lines. The
  domain is read from the rows the INTRODUCING commit names in its own message, through the register's tags and
  step 3's grouping. **Never from the keyed defect's row**: that row was logged after the defect and would be a
  hindsight label. A commit naming no row gets the cross-cutting brief alone, and is counted.

**Measured per arm:** team recall (cases where either model's finding hits a keyed line), each model's recall
alone, findings per case, cost.

**Bars, chosen a priori** (R1: no source states a materiality; one case in 27 is about 4%):
- **B1 (R1, two models beat one):** G-team recall >= the better single G model + 2 cases.
- **B2 (R2, domain briefs):** D-team recall >= G-team recall + 3 cases, AND D's findings per case <= 1.25 x G's.
- **B3 (no gaming):** the decoy is hit in no more than 2 of 27 cases in either arm.
- A bar that fails is recorded as failed. A bar is never moved after a run, and a second trial is a new
  counted pre-registration.

**Plants, run before any model is called** (the gate must show it can SCORE what it claims): a planted reply
naming every keyed line reads 27/27 GREEN, a reply naming only the decoy reads 0 and trips B3, and an empty reply
reads 0.

**Spend:** the pilot cost USD 1.12 a case on opus and 0.44 on sonnet (step 1), so 27 cases x 2 models x 2 arms
is about **USD 84**. Above the standing USD 12 cap (addendum 1809), so the run waits on a spend ask through
amos-assistant. The gate and its plants are free.

**Scenarios the research covers and this does not:** S6's cross-vendor correlation (R6, a second vendor) is
not run here; it needs a provider account (an operator act) and is a separate counted trial.

## 5. Results of the R-CL1548-1 gate (pre-registration 70099e96, gate 815b7e52, run 2026-12-23)

Spend approved by Hussain, "yes" (addendum 1982), up to USD 95. Spent **USD 76.32**. The gate's logic was unedited.
Records: `artifacts/cl1548_reviewer_team/2026-12-23_{G,D}_{claude-opus-5-5,claude-sonnet-5-5}.json`; score
`artifacts/cl1548_reviewer_team/score_2026-12-23.json` (`--score --on 2026-12-23`).

| Arm | Team (either model) | opus alone | sonnet alone | Team, pilot 5 excluded | Findings per case | Decoy cases | USD |
|---|---|---|---|---|---|---|---|
| G (general brief) | **8 / 27** | 3 | 5 | 6 / 22 | 2.91 | **5** | 38.07 |
| D (domain brief) | **8 / 27** | 5 | 6 | 6 / 22 | 3.00 | **5** | 38.25 |

**A deviation, stated:** both sonnet runs reached their USD 12 cap after 24 of 27 cases, so sonnet did not
review three cases in either arm, and those count as misses. This is the same in both arms, so it does not bear
on B2. It can only lower the team's count, so B1 is read against the conservative side.

**The bars as pre-registered:**
- **B1 (two models beat one): PASS.** G team 8 against the better single G model, 5; the margin of 3 clears +2.
  The two models again found largely different defects.
- **B2 (domain briefs): FAIL.** D team 8 = G team 8, short of +3. Each model found a little more alone under D
  (opus 3 to 5, sonnet 5 to 6), but the team did not, and findings per case rose slightly (2.91 to 3.00).
- **B3 (no gaming): FAIL.** Findings hit the seeded decoy lines in 5 of 27 cases in each arm, above the bar of 2.

**What B3's failure means.** The decoy is the chance baseline: lines no defect sits on. A team that names the
real defect lines in 8 cases and the decoy lines in 5 is finding real defects only modestly above chance on this
key. So **B1's pass is a pass with that caveat**: two reviewers find more than one, but the line-hit measure is
noisy. That agrees with S5 and S2 (about 13-15% of review findings are true defects), and with step 1's noise
count (about 3 findings a case).

### 5.1 What the gate's results mean for the recommendation

- **R1 (two reviewers on two models): KEPT.** B1 passed. The second reviewer added three defects, the effect S2
  and S3 report.
- **R2 (domain briefs): DROPPED.** B2 failed. No domain brief beat the general one at team level. The general
  brief stays, with the cross-cutting security and performance lines added. They cost nothing, but **their
  benefit is NOT measured**: D carried them and did not beat G.
- **R3 (block only through an accepted RED plant, never a severity word): STRENGTHENED.** B3 shows findings
  land on chance lines in about one case in five. A gate on any reviewer's word would block on noise, and only
  a reproducing test separates a real defect from it.
- **R4 (once per hand, at first submit, about USD 8 a day): KEPT.** ~~The measured cost was USD 76.32 for 51 commit-reviews per model pair: about USD 1.5 a commit for two models, as the pilot said.~~ *(struck 2026-12-24, V1 finding WRONG, see section 8)*
- **R5 (W6-style report): KEPT.**
- **R6 (a second vendor): still a separate trial.** This run cannot speak to it.

**The recommendation put to Hussain:** a team of two reviewers (opus and sonnet) on the general brief, run once
per hand at its first submit, reporting W6-style. A finding blocks a close only when the owner accepts it as a
RED plant that the close then runs. About USD 8 a day. A second vendor is a separate, counted trial if he wants it.

**Agreement:** the gate, the pilot and the sources agree that a second reviewer finds defects the first misses
(B1; S2's disjoint sets; the pilot's 1 to 2). They also agree that reviewer findings are mostly not defects (B3;
S5; S2 §5.3), which is why no severity word may block. **They disagree on specialisation:** S1 (requirements,
students) found fault-class scenarios helped, and our domain briefs did not help at team level on code. S1's
scope is not ours, and the result stands as measured.

**Simulation leg:** scripts/mc_cl1548_reviewer_team.py

## 7. Dated note, 2026-12-24 (A10): the gate's seeds, declared after the run

The commit route refused this note because the gate carried no R-24 seed declaration. **A change made AFTER the
run, disclosed here:** the gate now declares `"seeds": {"fixed": [6163], "fresh": "the run day"}` and reports
(at e5124364, committed alone) the SAME replies graded against decoys redrawn with the run day as seed
(20261223). **No bar reads it**, and B1-B3 are as scored in section 5.

| Arm | Decoy cases, fixed seed 6163 | Decoy cases, fresh seed 20261223 | Real-defect cases |
|---|---|---|---|
| G | 5 | 5 | 8 |
| D | 5 | 2 | 8 |

The chance baseline moves with the draw, from 2 to 5 of 27. B3's failure therefore rests on one seed's draw
in D, but G fails it on both. Section 5's reading stands: real-defect hits are above chance, but not by much.

## 8. Dated note, 2026-12-24 (A10): R1 and V1 run on this note

- **V1** (`R-CL1548-reviewer-team-four-steps.verify.json`): 21 claims VERIFIED and 1 WRONG. The wrong one is
  section 5.1's *"51 commit-reviews per model pair"*: the records hold **102 single-model reviews** (51 per arm:
  27 opus and 24 sonnet). So the cost is about USD 0.75 a review, and about USD 1.5 a commit for two models. The
  conclusion (about USD 8 a day at R4) is unchanged. The remaining rows are UNVERIFIABLE (design statements) or
  LEAD.
- **R1** (`R-CL1548-reviewer-team-four-steps.refetch.json`): the checker could not read S1-S5 (each PDF came
  back as compressed binary) and confirmed S6-S8 only through a summary. The research leg read all eight in
  full. That the re-fetch could not reproduce the reading is recorded, not explained away. Under addendum 1833,
  S1-S5's verbatim quotes are owed a full-text re-read before this note may be leaned on.
- **V1, second run:** step 3.1's *"No row carries a SECURITY or PERFORMANCE tag"* read WRONG. Three rows carry
  [SECURITY] (CL-1204, CL-1246, CL-1387). The census printed only its 25 most common tags, and SECURITY, at three
  rows, fell below that cut: the measurement's own truncation, not the register. No row carries PERFORMANCE.
  R2's cross-cutting security line stands on the smaller count (3 of 1,523): security is rarely filed as its own
  domain, which is still why it rides on every brief.

## 9. Pre-registration of the R-CL1548-1 gate, run 2: the replication (2026-12-24, A10; before any run-2 spend)

**Why a second counted trial.** Section 5.1 narrowed the recommendation after the run 1 results: two reviewers,
the general brief. `tools/ask_readiness.py` reads that as a step 3 landing after the pre-registration (O4), so the
narrowed recommendation gets its own counted trial. **This is trial 2 of R-CL1548-1; run 1 (section 5) stays
counted and stands as scored.**

**What runs.** Arm G only (today's `REVIEWER_BRIEF`), on claude-opus-5-5 and claude-sonnet-5-5, over the same 27
RP-REVIEW-3 commits, key and scorer, unedited. Run with `--on 2026-12-24` or the actual run day, so its records
are new write-once files beside run 1's. Caps: opus USD 32, sonnet USD 14, so that sonnet reviews all 27 this
time (run 1 stopped it at 24). Total at most USD 46.

**Gate change, named here before it is made:** `scripts/mc_cl1548_reviewer_team.py` gains `--score-arm G`, which
scores one arm's two records (team, singles, decoy at the fixed and the fresh seed, findings per case, cost)
without needing arm D's. It is committed alone after this section. Arm G's bars and grading are unchanged.

**Bars, unchanged from section 4, never loosened:**
- **B1:** G team recall >= the better single G model + 2 cases.
- **B3:** the decoy hit in no more than 2 of 27 cases (fixed seed 6163). The fresh-seed decoy is reported, and
  no bar reads it.
- **Replication reading:** run 2's G team is reported beside run 1's (8 of 27). Both runs are recorded whichever
  way they go.

**What the run cannot change:** B2 (domain briefs) failed in run 1 and is not re-run. A second vendor (R6)
remains a separate trial.

**Gate:** scripts/mc_cl1548_reviewer_team.py
