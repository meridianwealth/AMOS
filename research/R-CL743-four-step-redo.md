# R-CL743 (redo): close CL-693 on its first read, or read again? The four steps, in strict order

Session A14, worktree wt-A14, 2026-11-19. Cluster F173-CUTOVER-MEASUREMENT, row CL-743, dispatched from
batch B-7 (Hussain, 2026-11-19: *"yes"*). Method: Hussain's four steps, strict order, one commit each.
1. Break-test EVERY option alone, on our stores.
2. Research at each break, graded, quoted from full text.
3. Refine, and state the recommendation with its reason.
4. Pre-register (committed before any code is written or run), then simulate.

## Why this is a redo, and what is carried

Session A4's note `research/R-CL743-cutover-close-or-second-read.md` (pre-registration 9708597c, result
b7d821a6, reconciliation 2a3d1d73) was held as NOT four-step ready (amos-assistant's queue,
2026-11-17/18). Against the order Hussain tightened on 2026-11-18, it falls short in five places:
- **(i) One commit.** Steps 1 to 4 landed in one commit (9708597c).
- **(ii) Not every option broken.** Step 1 broke two options (O1, O2). The three refined options (its R1
  to R3) and the option finally recommended (R2's harm arm joined to R3's reassurance arm, its section 5)
  were never broken on the stores.
- **(iii) Sources not read.** Its section 2 says the sources *"were not re-read in this session"*.
- **(iv) Recommendation late.** No recommendation was stated before the pre-registration. One was
  stated after the run, and its section 5 itself labels it *"not itself a pre-registered option"*.
- **(v) Artefact uncited.** The run record `artifacts/mc_cl743_second_read/run_2026-11-17.json` does not
  cite its pre-registration's hash.

**Carried, by section, and not re-argued:**
- the Route, Differential, Gap and Pre-mortem of that note;
- its own measurement of the 16-point floor;
- its O1 and O2 breaks (its section 1). They are re-measured below where the stores have moved.

**Not carried:** its sources (re-fetched in step 2 of this note), its simulation and its recommendation.

**Blind to the after window.** No after-window OUTCOME is computed anywhere in this note. Addendum 1239
already published the first read (42 after sessions). This note reads after-window COUNTS and SHAPE
only: how many sessions, on which days, on which model, how many submitted a close, how many closes have a
first outcome. It reads M2 values only for the before and placebo windows, which were already published.
That keeps step 4's pre-registration blind beyond what 1239 made public.

## Route (R4), restated for the redo

- **The claim:** CL-743's own cell in vault `05-build/open-items.md`: *"R-CL693-1 (...) was break-tested
  on the read, not on the closure, and the read could detect only changes of 19 to 27 points with M1
  resting on 3 closes"*.
- **Step 2, the source's text:** `research/R-F171-before-after-prereg.md` section 11.5 tests the read.
- **Step 6, the ledger:** addendum 1239 closes CL-693 on R-CL693-1, PROVISIONAL.
- **No disposition of CL-743 or R-CL743-1 is on the record.** Searched 2026-11-19: the ledger at d1a92fb1
  (`grep -a "CL-743\|R-CL743"`, no hit) and the vault register (row OPEN). R2: nothing to re-ask.

## Step 1 — break-test every option alone, on our stores (2026-11-19)

### The stores, measured on this tree

Measured 2026-11-19 ~12:00Z (the scripts print JSON, redirected to the files named; they write nothing themselves) with the shipped reader's own functions (`scripts/measure_cutover.py`):
- `research/data/R-CL743/step1_breaktest.py` writes `step1_out.json`;
- `research/data/R-CL743/step1b_shape.py` writes `step1b_out.json`.

The inputs:
- the saved transcripts under `~/.claude/projects/C--dev-AdaptiveApex*`;
- `data/governance/close_queue.jsonl` of the live tree;
- `data/governance/shell_refusals.jsonl` of the live tree;
- `git log` of this tree at 43800e60.

| | placebo_early (10-23..11-05) | before (11-06..11-12) | after (since the landing), COUNTS |
|---|---|---|---|
| builder sessions | 46 | 66 | **147** (11-13: 35, 11-16: 32, 11-17: 33, 11-18: 33, 11-19 so far: 14) |
| submitted a close (`close_queue.py submit`) | **1** | **54 (82%)** | **82 (56%)** |
| median hours / median tool calls / mean segments | 23.2 / 320 / 3.04 | 4.66 / 180 / 1.06 | 1.21 / 136 / 1.00 |
| model | n/a | 64 Opus 5.5, 2 Fable 5.1 | 146 Opus 5.5 |
| M1 closes with a first outcome | 1 | 43 | **17** (in 13 sessions); counted, not scored |
| `never handoff_check.py` | 2% | 36% | not read |
| `never log_fault.py` | 17% | 30% | not read |
| `never record_ruling.py` | 74% | 83% | not read |
| `never build-method` | 100% | 33% | not read |

**The before window, split by exposure.** `never handoff_check.py`:
- **24% of the 54 sessions that submitted a close;**
- **92% of the 12 that did not.**

The other two tools barely depend on it:
- `log_fault.py`: 30% against 33%;
- `record_ruling.py`: 85% against 75%.

**Drift since the landing** (`git log --since=2026-11-13T10:17Z` on the paths the M2 measures read):
- `tools/handoff_check.py`, `tools/log_fault.py`, `tools/record_ruling.py` and `tools/build_method.py`:
  one commit each, 1490f7b5 (11-18, CL-853). It is a UTF-8 console fix. `record_ruling.py` also has
  aeebc572 (11-13, CL-703).
- `tools/close_queue.py`: 4 commits.
- `tools/hooks`: 4 commits.
- `FIX_DRILL.md`: 3 commits.
- `CLAUDE.md`: 1 commit.

None of these changes how a step is invoked, so the M2 regexes still match. The process around the steps
did change in the after window. Each item below is a ledger-recorded ruling:
- one cluster per session (CL-692, 11-16);
- the dispatcher's hands;
- `/clear` before each new hand;
- the four-step send-backs (11-17/18).

**Projection** (derived from data: the pace of the three full days 11-16..11-18, 32 to 33 a day): about
**430 after sessions by the end of 2026-11-27**. Of those, the 42 of the first read are about 10%.

### The options

Every candidate is broken here, including the ones A4's note added in its refine step, the one it
recommended after its run, and two it never considered (O6, O7). Measured breaks are in **bold**.

**O1. Close now on the first read, wording corrected** (A4's R1: tokens ANSWERED; behaviour UNANSWERED AT
THIS POWER, with each measure's smallest detectable change; R-CL693-1's reopen triggers kept).
- *Breaks on M1.* Closes whether sessions close better with 17 scored closes on record and more arriving.
  The question F171 asked first is left unread. But under the shipped rule M1 can never read MOVED: its
  placebo window holds **1** close (`placebo_diff` needs 20 a side), so it reads NO PLACEBO at any n.
- *Breaks on the record it leaves.* **The first read's M2 values are themselves confounded by exposure,
  which 1239 does not say.** Whatever 1239's `handoff_check` -13 points meant, a shift in the share of
  sessions that submit moves it by itself (see O2). O1 must therefore correct more than the "no change"
  wording: it must name the confound.
- *Holds:* tokens (uncensored per-call -34%, 1239 D1). It costs nothing. It does not re-read.

**O2. A naive second read at 2026-11-27, same shipped rule** (A4's R2).
- *Breaks on the placebo, MEASURED, which A4's simulation drew wrongly.* A4's worlds drew the placebo
  window at the before window's own rate (no drift). On the stores the placebo differences are:
  - **`handoff_check` +34 points;**
  - **`build_method` -67;**
  - **`log_fault` +13;**
  - **`record_ruling` +9.**

  The shipped rule reads MOVED only if |diff| > |placebo|. So a harm on `handoff_check` must exceed **34
  points** to be seen, at any n, and `build_method` must exceed 67. The 0.64 "harm found at Delta 15" that
  A4's table gives R2 does not exist on these stores for `handoff_check`. The placebo measures a regime
  change, not noise: only 1 placebo session submitted a close, because `close_queue.py submit` landed on
  11-06 and the build-method skill landed on 11-11 (1239 D2).
- *Breaks on exposure, MEASURED.* `never handoff_check` is 24% among sessions that submit and 92% among
  those that do not. The share that submitted fell from **82% before to 56% after** (a shape count). At the
  before window's own conditional rates and the after window's mix, the per-session rate is expected to
  move from 36% to about **54%, +18 points, with no change in behaviour at all**
  (0.56 x 0.24 + 0.44 x 0.92; derived from data). The measure reads a change in who the sessions are as a
  change in what they do.
- *Breaks on multiplicity.* Two looks at an uncorrected 5% (A4's O2, carried).
- *Breaks on drift.* Four process rulings landed inside the after window (above). Each one changes which
  sessions exist, not only how a session behaves.
- *Breaks on the reused holdout.* About 10% of a 11-27 read is the 42 sessions already read and
  published. Small, but non-zero and known.

**O3. One final non-inferiority read at a 15-point margin** (A4's R3).
- *Breaks on exposure, decisively.* The +18-point mechanical shift on `handoff_check` exceeds the
  15-point margin before any behaviour enters. So **"not worse by more than 15" cannot be shown for
  `handoff_check` even if sessions follow the drill exactly as before.** A4's 0.72 "useful reassurance"
  holds only in worlds without the mix shift.
- *Breaks on the margin's basis.* The 15 points is "the smallest harm the design could approach", which
  is a fact about the design. It does not say what harm matters. Non-inferiority wants a margin from the
  question (ICH E9's clinical-relevance basis), and none was stated. To be researched in step 2.
- *Breaks on the floor.* The before window caps power at about **16 points** (at n_after = 10^6: 16.6
  for `handoff_check`, 15.8 for `log_fault`, 12.8 for `record_ruling`, 16.2 for `build_method`; derived
  from data). With a 15-point margin, the one-sided bound must land below 15 while its half-width alone
  is about 10 points (1.645 x sqrt(p(1-p)/66 + p(1-p)/430) at p = 0.36). The observed difference must
  then be under about 5 points.
- *Holds on multiplicity:* one look, pre-registered.

**O4. One final read judged two ways: harm by the shipped rule, no-harm by the 15-point margin** (A4's
recommendation, after its run).
- *Breaks on every O2 and O3 break together.* Its harm arm is O2's arm, which is blind under 34 points on
  `handoff_check`. Its reassurance arm is O3's, which the mix shift defeats. On the stores, for
  `handoff_check`, it reads "unanswered" whatever the sessions did.
- *Breaks on its provenance.* It was chosen after the simulation (A4's section 5 says so), so it is a
  forking-path choice (Gelman and Loken, to be quoted in step 2).

**O5. The same-build replay** (R-F171 section 6: k landed clusters rebuilt from their base, once on the old
CLAUDE.md and once on the core; k = 5, r = 2 gives 20 sessions).
- *Breaks on availability, MEASURED.* The sandbox it needs now exists in part: `low_integrity.py` (F149 /
  CL-616, RP-BUILD-1, 305a04be). Its own gate `scripts/mc_build_sandbox.py` **reads FAILS**: from LOW
  integrity the live .env and Claude's credentials file are READABLE and outbound TCP is OPEN
  (`research/R-CL616-builder-replay.md` section 6). *"No replay case may run while it does."* Closing it
  is an OS act, Hussain's (options (a), (b) or (c) in that note).
- *Breaks on cost.* About 0.9 billion cache-read tokens for 20 sessions (R-F171 section 6, derived from
  the before window). RP-BUILD-1's 5-case pilot was approved at USD 15 to 50.
- *Breaks on n.* 20 sessions, 10 an arm, detect only very large effects on a binary step. Its strength is
  attribution, not power.
- *Holds:* it is the only option that tests cause. It also reuses RP-BUILD-1's sandbox, which is not
  duplicated.

**O6. Read M2 conditional on exposure** (each step's skip rate among sessions that submitted a close; new,
from the break above). Pre-registered before any after-window value of it is seen.
- *Breaks on the placebo.* The placebo window has **1** submitting session, so a conditional placebo can
  never exist. It must read without the shipped rule's placebo leg. That is a change of the check, which
  R3 bars in a build act. Here it would be a newly pre-registered measure, said so and ruled, not a
  repair of the old one.
- *Breaks on the floor.* 54 submitting before-sessions at `handoff_check` 24% give a floor of
  2.8 x sqrt(0.24 x 0.76 / 54) = **16 points**. That is no better than O3's.
- *Breaks on forking paths.* It is a new measure proposed after the first read was published. The 1239
  values are unconditional, so the conditional values have not been seen. But the choice was prompted by
  data (the shape counts), and that must be said.
- *Breaks on "submit" as the exposure.* A session may submit and skip `handoff_check` because the close's
  own pre-check runs it (FIX_DRILL's 2026-11-06/11-10 additions: `handoff_check.py --no-tests`, then
  `close_queue.py submit`). The conditional rate is the skip rate of a step the drill orders. Step 2 must
  check the conditional set against the drill's text.
- *Holds:* it removes the +18-point mechanical shift that defeats O2, O3 and O4.

**O7. Pool the placebo window into the before window** (112 sessions; lowers the floor to 12.7 points on
`handoff_check`). New.
- *Breaks, MEASURED, and dropped.* The placebo window is a different regime:
  - `handoff_check` skip 2% against 36%;
  - 1 of 46 sessions submitted, against 54 of 66;
  - `build_method` 100% against 33%;
  - 3.04 segments against 1.06.

  Pooling would compare the after window with a mixture of two regimes, and the floor it buys is
  fictitious. **No fix makes it honest: dropped.**

### What step 1 found, before any research

1. **A4's simulation was wrong about the stores in two ways, both measured.** The placebo is a regime
   change (+34 points on `handoff_check`), not noise. The share of sessions that close fell from 82% to
   56%, which moves the per-session skip rate by about +18 points with no change in behaviour. A4's "R2
   finds a 15-point harm 64% of the time" and "R3 reassures 72% of the time" do not hold on these stores.
2. **The first read's M2 values carry the same exposure confound.** 1239 does not name it. That bears on
   the wording of R-CL693-1 whatever is chosen.
3. **No option gets below about 16 points on any M2 step**, by either the unconditional or the
   conditional route. The floor is the before window's size, and O7, the only way to widen it, is
   dishonest.
4. **The only causal test (O5) is blocked on an OS act that is Hussain's** and is already before him under
   RP-BUILD-1.
5. Options left for step 2: **O1**, **O3** and **O6** (each with its breaks to research); **O5** (as a
   dependency, not an act of this row); **O2** and **O4** (kept only as comparators). **O7** is dropped.
