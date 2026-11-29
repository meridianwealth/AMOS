# R-CL616-6: role 6 (the verifier), decisions 1, 3 and 4, the four steps run fresh

F149 / CL-616. Session A10, worktree wt-A10, 2026-11-29. **Status: research. Nothing is built.**

**Four-step: step 1 of 4**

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
