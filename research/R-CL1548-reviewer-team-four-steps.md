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

**Four-step: step 1 of 4**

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

