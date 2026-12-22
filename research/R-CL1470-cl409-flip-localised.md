# R-CL1470 — why `mc_cl409_g4_intraday` reads RED: localised to CL-966 (F118, session A4, 2026-12-21)

F118-RELEASE-GATE-CLEARING, row CL-1470. Research only; nothing is built and nothing about the gate is changed (R3).

~~Four-step: step 3 of 4~~ (struck 2026-12-21 at step 4: the note now carries all four steps)

## 1. Step 1 — the claim routed, measured on our stores, and every option broken alone

### 1.1 The claim, with its file and its quote (R4)

`MILESTONE_LEDGER.md` addendum 1789's residual, the door row CL-1470: *"`mc_cl409_g4_intraday` reads RED on every
commit from 4f6d0408 (2026-11-19) and GREEN on every commit up to bd2750b6 (2026-11-17), with its gate file unchanged:
a code change in that 417-commit window moved a g4 per-seed invariant or plant"*. Routed below: step 1 (our own data),
and then the code at each commit. The row's own window is wrong, and so is its guess at the clause.

### 1.2 Which clause is red (measured on this tree, HEAD 5dac6165, 2026-12-21)

One full run as committed: `research/cl1470/head_run_2026-12-21.txt` (38 min 50 s).
- **Every invariant (I1-I7, deterministic) and every plant (P-stamped, P-unrel, P-silent, P-edge) is TRUE on all
  three seeds.** Sections C and D and decision A pass.
- **The red is decision B:** `{"B1_HOLD_over_END": false, ... "adopted": "B-END", "build_matches_decision": false}`.
  B1 (`scripts/mc_cl409_g4_intraday.py` `decide_b`) requires B-END's permissive rate to exceed B-HOLD's by at least
  0.05 (two-proportion p < 0.01) **in every seed x k cell**. Five of six cells clear it. **Seed 4090, k = 4 reads B-END
  49 of 999 (0.0490) against B-HOLD 0 of 243: one permissive count short of the margin.** B1 is false, so the decision
  adopts B-END, the shipped build is B-HOLD, and the gate reads RED.

### 1.3 It is deterministic

`research/cl1470/b_seed_driver.py` runs section B alone. Seed 4090 under `PYTHONHASHSEED` 0 and 1 reads the same
49 / 999 (`research/cl1470/b4090_hash0.json`, `b4090_hash1.json`). Hash-ordered iteration is not the cause.

### 1.4 The commit that moved it (each commit's code exported by `git archive`, never checked out)

`research/cl1470/find_flip.py` exports `adaptive_apex`, `scripts`, `config` and `tools` at a commit into the
scratchpad and runs section B there.
- bd2750b6 (the row's last GREEN): **53 / 999**. 4f6d0408 (the row's "first RED"): **53 / 999**, so above the margin.
  HEAD 5dac6165: **49 / 999**.
- **The row's window is wrong.** 4f6d0408's recorded RED was a base-side close run on 2026-12-09
  (`data/governance/gate_verdicts.jsonl`, side `base`, source `close`). Its own code reads above the margin, and its
  descendant 784e31aa read GREEN on 2026-11-19.
- No commit in bd2750b6..4f6d0408 touches the gate's import closure (`research/cl1470/closure.py`, 17 files). Nine
  commits after 4f6d0408 do. Over those nine (`research/cl1470/flip_over.py`): aa0f2359 reads 53, and **1e488098 reads
  49, so it is the first below the margin.**
- **1e488098 is F14 / CL-966 BUILT (session A11):** *"a weekend-stamped RETURN of a weekday instrument is folded into
  the next weekday before a return join, never read as a shared trading day"*. It changes `adaptive_apex/stats/alignment.py`
  (`fold_weekday_returns`) and `adaptive_apex/research/tail_correlation.py`, which is the return join behind the judge's
  g4 correlation. The gate's synthetic worlds carry weekend-stamped returns for weekday members, so after CL-966 the
  daily join (B-END) is slightly less permissive.

### 1.5 What this is, and what it is not

- **It is a ruled build moving a gate pinned on the old shipped behaviour**, the class CL-1095 found (addendum 1789),
  at a one-count margin. B-HOLD, the shipped arm, still reads 0 permissive in every cell. What fell is B-END's excess
  over it, in one cell, by one count.
- **It is not a defect in CL-966, and not a broken invariant or plant.**
- **Nothing about the check may change to accommodate the build (R3).** Re-registering the gate's B section on the
  post-CL-966 join, or re-reading B1's margin, is the §46.3 route with its own evidence and ruling. It is owed as
  CL-1470's four steps and is not taken here.

### 1.6 The options, each broken alone

| Option | Broken by (measured above) | Standing |
|---|---|---|
| O1 leave the gate as pre-registered; it reads RED | The red is true to its own rule. But it holds every release build's gate at FAIL on a one-count crossing that a ruled build (CL-966) caused, while the shipped arm (B-HOLD) reads 0 permissive in every cell | stands, at the cost of a standing red no fix can clear |
| O2 re-register section B on the post-CL-966 join (a new pre-registration, the same margin, a fresh run) | It is a change to the check after the build moved it, so it is the §46.3 route with its own ruling. A re-run on the same seeds would be read knowing seed 4090 sits at the margin (a reused holdout) unless fresh seeds are declared | stands, only by §46.3 with fresh seeds |
| O3 carry the gate onto the shipped path as addendum 1789 did for CL-1095's three gates | Here no arm is mis-pinned. B-END, B-HOLD and B-SPLIT all run through the shipped join; what moved is the margin's outcome. Carrying it would mean changing the decision, not the path | broken: it does not fit this case |
| O4 revert or narrow CL-966 so B-END reads 53 again | It undoes a ruled build to turn a gate green, which R3 forbids outright | refuted |

**What step 1 leaves.** O1 or O2. Each is a ruling on a pre-registered gate, not engineering's call.

## 1b. Step 1 (returned to) — how near the margin the seeds sit, and two refined options broken alone

**Measured (derived from data; section B alone through `research/cl1470/b_seed_driver.py`, seeds 1-5, 200 worlds,
disjoint from every seed any re-registration will declare):** `research/cl1470/seeds1to5_aa0f2359.jsonl` (before
CL-966) and `research/cl1470/seeds1to5_head.jsonl` (HEAD). B1's k = 4 margin (B-END rate minus B-HOLD rate):

| Seed | before CL-966 (aa0f2359) | HEAD |
|---|---|---|
| 1 | 0.0841 | 0.0741 |
| 2 | 0.0681 | **0.0461 (fails)** |
| 3 | 0.0762 | 0.0773 |
| 4 | 0.0651 | 0.0591 |
| 5 | 0.0792 | 0.0691 |

k = 8 clears the margin on every seed both before and after (0.16-0.21). **Before CL-966, 0 of 5 seeds fail; at HEAD, 1
of 5, and 2 of the 8 post-CL-966 seeds read in all (4090 and 2).** On that rate, three fresh seeds would all pass about
0.42 of the time (0.75 cubed, a rough estimate on 8 seeds): **O2 as framed (fresh seeds, every cell) is close to a coin
toss.** The every-cell reading with about 240 B-HOLD draws a cell now sits at B-END's own post-CL-966 rate (about 0.06).

**Pooled over the eight post-CL-966 seeds** (the gate's three at HEAD from section 1.2 and seeds 1-5): k = 4, B-END
520 / 7,989 = 0.0651 against B-HOLD 4 / 1,979 = 0.0020, a margin of 0.0631, one-sided two-proportion p about 1e-29;
k = 8, 0.1724 against 0.0030, margin 0.1695, p about 3e-45. **The advantage B1 exists to establish, HOLD over END, holds
plainly after CL-966.**

| Option | Broken by | Standing |
|---|---|---|
| O5 re-register B1 POOLED over seeds per k, the same 0.05 margin and p < 0.01, on fresh seeds | Pooled, the margin is 0.0631 at k = 4: it clears 0.05 by 0.013, so it is not a knife edge but not wide either. Pooling drops the per-seed requirement, so a seed where HOLD lost would be averaged away; the per-seed rates are reported beside it to keep that visible. A change of the criterion's form, so §46.3 | stands |
| O6 drop the 0.05 margin; keep only p < 0.01 per cell | Removes the pre-registration's materiality floor; any HOLD advantage, however small, would pass. Weaker than the pre-registration in a way the evidence does not ask for | refuted |

## 2. Step 2 — the sources, fetched and quoted in full text

Fetched 2026-12-21 by a research leg of this session. Each source is quoted only from the text actually read; a source
read at abstract depth, or not fetched, is NOT USED.

| Grade | Source | Read | Verbatim | Bears on |
|---|---|---|---|---|
| A | Claesen, Gomes, Tuerlinckx & Vanpaemel 2021, "Comparing dream to reality: an assessment of adherence of the first generation of preregistered studies", *R. Soc. Open Sci.* 8(10):211037; https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8548785/fullTextXML | full text (peer-reviewed; replication not checked; n = 27 studies from one journal) | *"Two out of 27 preregistered studies contained no deviations from the preregistration plan."* and *"Nine studies disclosed none of the deviations."* | O2: deviations are the norm; the failure is an undisclosed one. A re-registration must name the old result beside the new |
| B | Lakens, D., *Improving Your Statistical Inferences*, ch. 13 §13.5 "Deviating from a Preregistration", https://lakens.github.io/statistical_inferences/13-prereg.html (an open textbook; nothing sold found) | full text of the section | *"It can also be justified to deviate from a preregistration if doing so increases the validity of the inference."* and *"Some deviations have no impact on the test severity, while others decrease the severity substantially"* | O2 is admissible only where it raises validity and its loss of severity is evaluated. **Argues the other way** on severity |
| C | OSF Help, "Preregistration", https://help.osf.io/article/145-preregistration (the registry operator's own policy) | full text (first 100k of ~107k characters) | *"The changes should be implemented only to reflect events outside your control or include unexpected anomalies."* | O1's side: amend only for events outside the registrant's control. CL-966 is such an event for this gate (another session's ruled build) |
| A | Dwork et al. 2015, "Generalization in Adaptive Data Analysis and Holdout Reuse", arXiv 1506.02629 | abstract-only; **NOT USED** | — | — |
| A | Nosek, Ebersole, DeHaven & Mellor 2018, "The preregistration revolution", *PNAS* 115(11) | abstract-only; **NOT USED** | — | — |
| A | Lakens 2024 (Collabra), Gelman & Loken, Simmons et al. 2011 | not fetched in full text; **NOT USED** | — | — |

### 2.1 What the sources add to step 1

- **O2 is a disclosed deviation, not a hidden one**, if it is taken: Claesen et al. measure undisclosed deviations as
  the failure, so a re-registration must carry round 1 (this red) beside its own result.
- **Lakens' severity test cuts both ways.** Re-running the same three seeds after seeing 49 is a deviation that lowers
  severity (the outcome on those seeds is known). Fresh seeds, declared before any run, keep it; the claim that fresh
  seeds avoid reuse is our reasoning, not a sourced finding (Dwork et al. were read only at abstract depth).
- **The source that argues against amending, OSF's policy, also admits this case:** CL-966 is an event outside the
  gate's control (a ruled build in another session), which is the condition it names for an update.
- No source read discusses deterministic simulation seeds or one-count margin misses; that part rests on step 1's
  measurement alone.

## 3. Step 3 — the options refined from the sources, broken again, and the recommendation

### 3.1 The options broken again with the sources

| Option | Step 1 and 1b (our stores) | Step 2 (sources) | Standing |
|---|---|---|---|
| O1 keep the gate as pre-registered; RED stands | true to its rule, but it holds every release gate at FAIL while the advantage it tests holds at p about 1e-29 pooled | OSF's policy admits an update for an event outside the registrant's control, which CL-966 is; Lakens: a deviation that raises validity can be justified | stands as the fallback |
| O2 re-register on fresh seeds, every-cell B1 unchanged | near a coin toss after CL-966 (2 of 8 seeds fail) | Lakens: a deviation must be evaluated for severity; a criterion that passes by luck has none | broken: it would turn the gate green or red by the seeds drawn |
| O3 carry onto the shipped path | no arm is mis-pinned | — | broken |
| O4 undo CL-966 | R3 forbids it | — | refuted |
| O5 re-register B1 pooled per k over fresh seeds, the same 0.05 margin and p < 0.01, per-seed rates reported | clears the margin by 0.013 at k = 4 pooled over eight seeds | Claesen et al.: the deviation must be disclosed, so round 1 (this red) is reported beside it; Lakens: its severity is evaluated (below) | stands |
| O6 drop the margin | weaker than the registration | — | refuted |

### 3.2 Break-test (addendum 411's seven), on O5

- **Reused holdout:** the gate's three seeds and seeds 1-5 are now seen; O5 is run only on fresh seeds declared in its
  pre-registration, and the seen seeds are reported, not scored.
- **Hindsight labels:** the pooled form is chosen after seeing that one cell fails. That is disclosed, and the
  pre-registration fixes the form and the margin before any fresh seed runs.
- **Small N per cell:** this is what O5 answers: about 240 B-HOLD draws a cell make the every-cell reading a lottery
  near the margin; pooling five fresh seeds gives about 1,200 a k.
- **Uncounted trials:** the readings so far (the gate's run, the two hash runs, seeds 1-5 on two commits) are listed in
  this note; none is scored by O5.
- **Cost differences:** none; it is a simulation gate.
- **A settled ruling it re-opens:** the gate's pre-registration (prereg sha1 7bfc5571) is a ruled record; O5 amends its
  decision B, which is exactly why it goes to Hussain by the §46.3 route.
- **An existing module it duplicates:** none; the test re-reads the shipped gate's own `run_b_seed` and pins its blob.

**Severity (Lakens), evaluated:** O5 keeps the 0.05 margin and the p < 0.01 bar; it loses only the every-cell
requirement. A planted world where HOLD is no better than END must still read "not over": the gate's own B-PLANT arm
reproduces B-END, so pooled B-PLANT against B-END is that plant.

### 3.3 Recommendation

**Re-register decision B's B1 in the pooled form, O5, by the §46.3 route: per k, B-END's permissive rate pooled over
fresh seeds exceeds B-HOLD's by at least 0.05 with a one-sided two-proportion p below 0.01, with each seed's rates
reported and round 1 (this red) reported beside it.** Reason, from steps 1, 1b and 2: CL-966, a ruled build, moved the
every-cell reading to a coin toss (2 of 8 seeds fail) while the advantage B1 exists to establish holds plainly pooled
(0.063, p about 1e-29); keeping the margin and the significance bar keeps the gate's severity, and disclosing the
deviation is what the sources ask. O1 (leave it red) is the fallback if he declines.

## 4. Step 4a — pre-registration (committed before the gate script exists)

Committed alone, before any gate code is written or run. The test's own gate will be `scripts/mc_rcl1470_1_pooled_b1.py`,
committed alone after this and before its run, writing `artifacts/mc_rcl1470_1_pooled_b1/run_2026-12-21.json`. The gate
under test is the existing `scripts/mc_cl409_g4_intraday.py` at blob `8c3ce08ab6ab2c9f325b02b8944185eaf9ed3bcc`; its
`run_b_seed` and `two_prop_p` are called unchanged, on this tree's code (HEAD, after CL-966).

**Question.** On fresh seeds, does the pooled reading O5 establish B-HOLD over B-END at both k, and can it see a world
where HOLD has no advantage?

**Seeds.** Fresh: 14701, 14702, 14703, 14704, 14705, 200 worlds each (the gate's own WORLDS), declared here before any
run. Fixed: none beyond these; the gate's three and seeds 1-5 are seen and are not scored.

**Reads, per k in (4, 8), pooled over the five seeds:**
- **O5 (the recommendation):** B-END's permissive count over its scored count, minus B-HOLD's, is at least 0.05, and
  `two_prop_p` (B-END against B-HOLD) is below 0.01.
- **Plant:** the same pooled test with B-PLANT in B-HOLD's place. B-PLANT is the gate's own arm that reproduces
  B-END (the gate's BP), so the test must read it NOT over B-END: a margin below 0.05, or p at least 0.01.
- **Reported, deciding nothing:** each seed's per-cell rates, the every-cell B1 reading on these seeds (how often O2
  would have failed), and B-SPLIT's B2 reading.

**Decision rule, fixed now.**
- **Plant FAILED** (B-PLANT read as over B-END at either k): no verdict.
- **O5 HOLDS:** the plant holds and O5 is met at both k. Then the recommendation stands: re-register B1 in the pooled
  form, to Hussain by the §46.3 route.
- **O5 FAILS:** the plant holds and O5 is not met at some k. Then the recommendation falls back to O1 (the RED stands),
  and the finding is that CL-966 shrank HOLD's advantage below the margin itself, not only in one cell.

**Prediction, written now:** the plant holds; O5 holds at both k, with the k = 4 pooled margin between 0.05 and 0.08;
the every-cell reading fails on at least one of the five seeds.

## Limits

- One seed x k cell decides. Whether other seeds sit at the margin was not read beyond the gate's three.
- The exported runs read the live cache where the code reaches for it (`series_clock._cache_dir` through `live_root`),
  as the release gate does. Exports and the tree agree at HEAD (49 both).

~~Simulation leg: scripts/mc_cl409_g4_intraday.py~~ (struck 2026-12-21: the gate under test, not this note's simulation leg; that is named below)

*Step-1 agreement, kept for the record (the note's Agreement line is at the end):* the gate's own record (decision B red, every invariant and plant green) and the exported runs (53 at
aa0f2359, 49 at 1e488098 and at HEAD) agree on the cause: CL-966's weekend-return fold moved one count across B1's
margin. They disagree with the door row's window (4f6d0408), which a base-side close record produced and which its
own code does not reproduce.

## 5. Step 4 results against the pre-registration at b71f19d1

Gate `scripts/mc_rcl1470_1_pooled_b1.py` at ae6e257a, committed alone after the pre-registration and run once as
committed; the gate under test `scripts/mc_cl409_g4_intraday.py` pinned at blob 8c3ce08a and checked by the run. Record
`artifacts/mc_rcl1470_1_pooled_b1/run_2026-12-21.json`; console `research/cl1470/gate_run_2026-12-21.txt`. Fresh seeds
14701-14705, 200 worlds each.

| Read | k = 4 | k = 8 |
|---|---|---|
| O5: B-END against B-HOLD, pooled | 339 / 4,992 against 2 / 1,240: margin **0.0663**, p 2.0e-20: **over** | 867 / 4,897 against 0 / 613: margin **0.1770**, p 3.8e-30: **over** |
| Plant: B-END against B-PLANT, pooled | margin 0.0000, p 0.50: **not over** | margin 0.0000, p 0.50: **not over** |

Per seed, k = 4 margins 0.0661, 0.0687, 0.0682, **0.0521**, 0.0762; k = 8 between 0.161 and 0.193. The every-cell
reading passes on all five fresh seeds (14704 by 0.0021).

**Verdict, by the rule fixed at b71f19d1: O5 HOLDS.** The plant held, and the pooled reading establishes B-HOLD over
B-END at both k with the margin and the significance bar of the original registration. The recommendation stands:
re-register B1 in the pooled form, to Hussain by the §46.3 route, with round 1 (seed 4090's one-count red) and the
seen seeds reported beside it.

**The prediction, checked.** The plant held and O5 held, as predicted, and the k = 4 pooled margin (0.0663) fell inside
the predicted 0.05-0.08. **Wrong:** I predicted the every-cell reading would fail on at least one of the five seeds; it
failed on none, and the nearest seed cleared by 0.0021. Over all thirteen post-CL-966 seeds read (the gate's three,
seeds 1-5 and these five), the every-cell reading fails on 2: about 0.15 a seed, so three seeds all pass about 0.6 of
the time. That is less of a coin toss than step 1b's eight-seed estimate (0.42) but still a gate that turns red by the
draw, which is the case for O5.

**Simulation leg:** scripts/mc_rcl1470_1_pooled_b1.py

**Agreement:**

- **Where the legs agree:** the gate's own record (every invariant and plant green; decision B red by one count), the
  exported runs (CL-966 moved seed 4090's k = 4 count 53 to 49) and the pooled test on fresh seeds (HOLD over END at
  0.066 and 0.177, plant not over) agree: the advantage decision B exists to establish holds after CL-966, and the red
  is the every-cell form reading a smaller post-CL-966 margin on about 240 draws a cell.
- **Where they disagree:** the door row's window (4f6d0408) disagrees with its own code (53). And OSF's policy, the
  source against amending, admits an update only for events outside the registrant's control; CL-966 is one, so it
  does not stand against O5 here, but it is why the re-registration is put to Hussain rather than taken.
- **Carried, not hidden:** pooling would average away a seed where HOLD lost; the per-seed margins are reported, and
  every one of the thirteen read is positive.

### 5.1 R-CL1470-1, as it goes to Hussain

**R-CL1470-1 (ASK, not self-resolved: a §46.3 amendment of a pre-registered gate): re-register
`scripts/mc_cl409_g4_intraday.py` decision B's B1 in the pooled form, per k over fresh seeds, the same 0.05 margin and
p < 0.01, each seed's margin reported, round 1 reported beside it.** Recommendation: **yes**. Fallback: O1, the gate
stays as registered and reads RED on every release build. Nothing is built until he rules.

*Dated note, 2026-12-22 (session A4; Hussain's standing rule, addendum 1833: a source counts only on its FULL text).* The
re-fetch record (17232239) read all three sources SUMMARY-ONLY. Each was re-read IN FULL today, downloaded raw into the
session scratchpad, never committed:
- Claesen et al. 2021, R. Soc. Open Sci. 8:211037: PMC8548785 full-text XML, 84,359 bytes, sha256 0680afd45877. Both quotes
  exact (Abstract; Results agree). Grade: A as written is "peer-reviewed and replicated"; the full text shows no
  replication, so it reads **A, peer-reviewed, NOT replicated** (the note's caveat stands, now as the grade).
  "A re-registration must name the old result beside the new" is PARTLY: the paper asks for disclosure (Rec. 4) and a
  planned-versus-reported sensitivity analysis (Rec. 5); "must" and "re-registration" are this note's reading.
- Lakens, *Improving Your Statistical Inferences* ch. 13, s.13.5: HTML 150,413 bytes, sha256 7c27158ab431 (source .qmd
  6abb780e006e agrees). Both quotes exact. ~~a criterion that passes by luck has none~~ (s.3.1 O2) is NOT in s.13.5: it is
  this note's own reasoning, not Lakens's. s.13.5 also says some deviations INCREASE severity, so "argues the other way on
  severity" reads "cuts both ways". Grade B unchanged (a free open textbook; nothing sold).
- OSF Help article 145 (its title is "Welcome to Registrations & Preregistrations!", updated 2026-12-21): HTML 141,612
  bytes, sha256 60740fc00586. The quote is exact. The paraphrase "admits an update only for events outside the
  registrant's control" drops the rule's second ground, "or include unexpected anomalies"; and "CL-966 is such an event" is
  this note's judgment, not the source's. Grade C unchanged (the operator's own rule, not marketing).
- **What moves:** no option, break or recommendation. O5's case rests on the measurement (section 5) and on Claesen's and
  Lakens's exact quotes, all read in full; the two over-attributions above are struck or re-labelled as this note's own.

*Dated note, 2026-12-22 (session A4): R-CL1470-1 RULED and BUILT.* Hussain ruled O5 ("3", `MILESTONE_LEDGER.md` addendum
1845 item (10)). Pre-registration amendment 8 (9fe7f58b) fixed the fresh seeds 14706-14710, the pooled B1, a pooled plant
B1-P and round 1 reported beside it, before any code or run. Built at 2638d22e: `decide_b(results, fresh=B_FRESH)` in
`scripts/mc_cl409_g4_intraday.py`; plants `tests/test_cl1470_pooled_b1.py` (8 RED on 9fe7f58b, 8 passed after). The gate
ran once in-tree, GREEN in 85 minutes loaded: pooled k = 4 margin 0.0703 (p 1.1e-21), k = 8 0.1721 (p 7.5e-31), plant
0.0000 at both k; round 1 false (seed 4090, k = 4 margin 0.049, as section 1 found); fresh seeds' k = 4 margins
0.055-0.083. The every-cell reading failed on none of the five fresh seeds (14707 nearest, by 0.005).
