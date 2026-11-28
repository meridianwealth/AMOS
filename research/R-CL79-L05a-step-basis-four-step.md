# R-CL79-L05a — the ±1-step basis for the KC1/KC2 difference-scale arms: the four steps

Session A8, worktree wt-A8. Cluster F02-GATES-THAT-CANNOT-FAIL, row CL-79. CL-79's
only open residue is ruling **L05.a** (ledger addendum 589 §9; raised again at
addendum 672 and in the RULINGS line of the fold summary at ledger line ~81433;
re-clustered to F02 by addendum 1288 under Hussain's "yes", ledger note
f33d2db7). No disposition of L05.a exists on the record (ledger searched for
"L05.a", "L05 (a)" and "step basis", 2026-11-19).

The question as raised: *"which ±1-step basis do the KC1/KC2 difference-scale
arms use? Today 354 + 342 records read ABSENT"* (addendum 672's list, basis
`adaptive_apex/reporting/l_emitter.py` *"ABSENT, not zero"*).

Method: Hussain's four steps, in strict order, one commit each (break-test
every option on the stores; graded sources quoted from full text; refine with a
recommendation; pre-register before any code, then simulate).

## Step 1 — break-test every option on the stores (2026-11-19)

### What the step is a step OF

`l_emitter.door_replay` publishes, per door, how many judged rows would pass
*"at threshold ± one step"*, and every line ends *"a threshold change is a
ruling, not a dial"* (`l_emitter._door_rows`). So the replay is a sensitivity
of the VERDICT to the RULED THRESHOLD. For KC1 the ruled threshold is
`KC1_GATE = 1.0` and for KC2 it is `KC2_FLOOR = 0.50`
(`adaptive_apex/strategy_testing/kill_criteria.py`, lines 128-129). The step
is `DOOR_STEP`'s 0.05 *"of the risk ratio"* / *"of the return ratio"*, an a
priori C8b figure.

### What the difference arms read (the code, quoted)

`kill_criteria.kc1_comparison`, the sign-crossed arm:

> `_decided(BRANCH_SIGN_CROSSED, strategy_rmdd, bh_rmdd, ">", "return_over_maxdd", ...)`
> *"comparator return-per-maxDD ... is non-positive, so §6 compares by
> DIFFERENCE (addendum 130) ... the 1.25x multiple is meaningless across signs"*

`kill_criteria.kc2_comparison`, the negative-comparator arm:

> `_decided(BRANCH_SIGN_CROSSED, strategy_total, 0.0, ">=", "return", ...)`
> *"§6's ratified negative arm asks only that the strategy not lose money"*

**Neither expression reads `KC1_GATE` or `KC2_FLOOR`.** Addendum 130 (the
ruling, 2026-08-28): *"a losing comparator is compared by difference"*, with
KC2's own ratified posture. So moving the ruled gate by one step changes the
verdict of NO record on these arms; what changes it is the comparator's own
figure, which is not a dial. The one difference-scale branch that DOES read a
gate is KC2's `BRANCH_RETURN_FLOOR` (threshold `KC2_FLOOR * bh_total`, scale
`return`), the floating-point fallback; for it a step of the floor is exactly
`0.05 * bh_total = 0.05 * threshold / KC2_FLOOR` in its own units, derived from
the rule, no new number.

### The store (measured on this tree's live stores, read-only)

`research/data/R-CL79-L05a/step1_breaktest.py` over
`data/loop_state/bg_failures.jsonl` (sha256 prefix 640dfea4892bd5b5) and
`bg_passes.jsonl` (a4759651543b1045), 2026-11-19 ~11:30Z; output
`research/data/R-CL79-L05a/step1_out.json`. Records that declare a comparison
(written since L05): **1,317 KC1 and 1,317 KC2** (run_on 2026-10-02 to
2026-11-18). Of these:

| | KC1 | KC2 |
|---|---|---|
| on a difference-scale arm, with a pair | **107** (8.1%) | **110** (8.4%) |
| …whose pair replays the stored state | 107 / 107 | 110 / 110 |
| `BRANCH_RETURN_FLOOR` rows | — | 0 |
| value exactly equal to threshold | 0 | 3 (a total return of exactly 0 against a losing comparator: passes `>= 0`) |

The 354 + 342 of the question are the 2026-10-05 LEGACY count; legacy rows
are read under the door's own table (L05 (b)) and are not what this ruling
moves. The records the ruling governs today are the 217 above.

### Each option, broken

**A — ABSENT stays (as built).** Honest about having no step, but it reports
as *unknown* a quantity the rule makes *exactly known*: none of the 217 can
flip on a step of the gate, by the expressions quoted above. ABSENT is the
estate's word for a measurement that cannot be made (R4 clause (c)'s sense);
here nothing needs measuring. Broken on **misreporting a known zero as an
absence**, and on a quieter cost: the published denominator silently drops
~8% of each KC door's rows.

**B — INVARIANT: the arm does not read the gate, so the step moves none of
them.** On the store: 217 records counted at their stored state in
`pass_now`, `pass_looser` and `pass_tighter` alike, with the reason printed.
Matches the rule by construction. Break-tests:
  * *Does it hide a real sensitivity?* The verdict IS sensitive to the
    comparator's figure, which is data, not a ruling; the replay's own words
    say it reports a dial. Not broken, but the line must SAY the arm reads no
    dial rather than fold the rows in silently, or a reader takes 217 rows as
    robust when they are merely outside the question.
  * *Does it pre-empt a future ruling?* If Hussain re-rules the gate (say to
    1.05), the code as written leaves the difference arm at "any better", and
    he would then have to rule whether the arm gains a margin. B reports what
    the code would DO, and must say that a gate ruling does not reach these
    arms unless it says so. **Partly broken: B is right only while the
    replay states this limit.** Fixable in the text; carried to step 3.
  * *Small N?* 107 and 110 rows. The claim is structural, not statistical; N
    does not enter.

**C — the ratio step carried into native units: threshold ± 0.05·|bh|.**
On the store: KC1 computable on 107 (the threshold IS `bh_rmdd`); **KC2
computable on 0 of 110**, because the record's threshold is the fixed 0.0
and `bh_total` is not on the record (only in the reason's prose). Flips
measured: 0 of 107 on KC1. **Broken twice:** (1) it invents a margin
(`bh + 0.05|bh|`) for an arm addendum 130 ruled has none, so it reports a
sensitivity to a rule that does not exist, the defect CL-79 is about
(a figure on a pair the verdict was not judged by); (2) it cannot be replayed
from the record alone for KC2, against C8b's purpose (*"computable from the
record alone"*, `door_records()` docstring). That it flips 0 today is luck of
the store, not a property: a record within 5% of its comparator would flip.

**D — an absolute step of 0.05 in the arm's own unit.** On the store: flips
**2 of 107 KC1 and 21 of 110 KC2**, among them the 3 zero-return rows. **Broken:**
a NEW NUMBER (0.05 return-per-maxDD, 0.05 = 5 points of total return) with no
basis, in a path whose own line says a threshold change is a ruling; it moves
23 published counts on a dial nobody holds. S10 and R1 both refuse it as an a
priori figure without a reasoning that survives: the step on the ratio arm is
a fraction of a ratio; there is no reason the same digits mean anything on a
return.

**C′ — the ratio arm's inequality applied blind to the sign: value > (gate ±
0.05)·bh.** Flips 0 on the store. **Broken in direction**, not count: with
bh ≤ 0 a HIGHER gate gives a LOWER bar, so "looser" and "tighter" swap. This
is the exact *"1.25x multiple is meaningless across signs"* defect addendum
130 repaired. Dropped.

### New option surfaced by the break-test

**B′ — B, plus the one branch that reads a gate (`BRANCH_RETURN_FLOOR`) stepped
in its own units by the rule's own algebra** (step = 0.05·threshold/KC2_FLOOR).
Zero such rows today, but the branch exists and B alone would mis-report it
as invariant. Carried to step 3.

### Step-1 standing

A: broken (a known zero reported as unknown). B: holds, with a stated-limit
fix. C, D, C′: broken, C′ dropped. B′: the refinement to take into step 2.
Today's store cannot separate B from C on KC1 (both 0 flips): **the
separating evidence has to come from planted near-boundary worlds**, which
is what the step-4 simulation is for, with the rule itself re-run at the
shifted gate as the oracle.

## Step 2 — graded sources, quoted (2026-11-19)

Gathered by a research leg (read-only, web) and re-read here. **Depth is
stated per row and it is the limit of this step:** the Primer (Saltelli et al.
2008), *Sensitivity Analysis in Practice* (2004), the full text of Saltelli &
Annoni (2010), Bishop, Fienberg & Holland (1975) and Agresti could NOT be
reached (PDFs undecodable, 403 or 404); nothing below is quoted from memory.

| Grade | Source | Depth | Quote (verbatim) | Bears on |
|---|---|---|---|---|
| A | Iooss, B. & Lemaître, P., "A review on global sensitivity analysis methods", arXiv:1404.2405 (review chapter; venue not re-verified) | full text (HTML), §1-§2 | §1: *"This deterministic approach consists in calculating or estimating the partial derivatives of the model at a specific point."* §2: *"the so-called "One At a Time" (OAT) design, where each input is varied while fixing the others"* | Local sensitivity to an input is the derivative at a point. A ±1 step of the gate is OAT on one input. **That a parameter absent from an arm's expression has zero derivative there is OUR inference**, not the source's words. Supports B as a statement about the local measure |
| B | EU JRC SAMO group, "Sensitivity analysis: methods" (Saltelli's former unit; sells nothing commercial, promotes its own global methods over OAT) | full page | *"Local SA is usually carried out by computing partial derivatives of the output functions"*; *"the OAT methods have a limitation in that they do not enable estimation of interactions among factors"* | Same definition (shapes B); the limit B must carry: the measure is local and blind to interactions |
| A | Saltelli, A. & Annoni, P. (2010), "How to avoid a perfunctory sensitivity analysis", Env. Modelling & Software 25(12):1508-1517 | **abstract only** | *"The most popular SA practice seen in the literature is that of 'one-factor-at-a-time' (OAT)."* *"While the shortcomings of OAT are known from the statistical literature, its widespread use among modellers raises concern on the quality of the associated sensitivity analyses."* | **ARGUES THE OTHER WAY**, against OAT reporting as such. It cuts against EVERY option equally (the replay is OAT by design), and against B specifically in one place: "unmoved by a step of g" says nothing about how close a record is to the ARM SWITCH (comparator ≤ 0) |
| A | Saltelli, A. et al. (2019), "Why so many published sensitivity analyses are false", Env. Modelling & Software 114:29-39 | **abstract only** | *"most UA and SA still explore the input space; moving along mono-dimensional corridors which leave the space of variation of the input factors mostly unscathed."* | **ARGUES THE OTHER WAY**: a ±1-step table must be labelled the sensitivity to the ruled gate ALONE, never "the" sensitivity of the door |
| E | Sharifi Far, Papathomas & King, "Parameter Redundancy and the Existence of MLEs in Log-Linear Models", arXiv:1902.10009 (venue not verified, so not graded A) | full text (HTML), §1 | *"If the expectation and variance of a cell count are zero, then the entry is a structural zero."* *"A sampling zero is an observed zero entry to a cell with positive expectation."* | A zero fixed by construction is a different object from an observed zero, and from a missing value. **The analogy to "the gate cannot enter this arm" is ours.** Against A (ABSENT) |
| B | SAS Institute, SAS/STAT User's Guide, PROC CATMOD, "Structural and Sampling Zeros" (sells SAS/STAT) | full page | *"the diagonal cells of the table are structural zeros"*; the DATA step *"replaces the structural zeros with missing values"*, with MISSING=STRUCTURAL to *"remove these zeros from the analysis"* | **Mixed, partly the other way**: practice stores a structural zero AS missing, then DECLARES it structural. The encoding resembles A; the declared reason is what keeps it from reading as unknown, i.e. B with the reason printed |
| C | Junker, B. (1998), CMU 36-402 lecture notes, "Fixed and Random Zeroes" | full page | *"A Fixed Zero, comes about when the cell in the cross-classification is not possible."* | Context only; never leaned on |

**No source was found that supports translating a step of a parameter into a
branch where the parameter does not appear (C, D).** Searched as recorded by
the leg ("sensitivity analysis discontinuous piecewise model threshold switch
...", two further queries). Absence of a source is not a finding against C or
D on its own; their step-1 breaks stand on the code and the store.

### What step 2 changes

1. **B is supported at A depth only as an inference** (derivative of an
   expression with respect to a symbol it does not contain is zero). The
   inference is elementary, but it is ours, and it is stated as ours.
2. **The contrary sources do not favour A, C or D; they bound B.** Saltelli &
   Annoni (2010) and Saltelli et al. (2019) say a one-parameter step is a
   narrow corridor. For B that means two obligations, carried to step 3:
   (i) the line must name what it measures (the verdict's sensitivity to the
   RULED GATE only) and (ii) the difference-arm records are invariant to the
   gate but NOT to the arm switch, so the line must not imply they are
   robust.
3. **SAS's practice is a live alternative form of B**: keep the records out
   of the stepped denominator (as A does today) but print them as a declared
   STRUCTURAL zero ("these N rows do not read the gate: a step moves none of
   them") instead of "ABSENT". Call it **B-s** (separate count) against
   **B-f** (folded into pass_looser / pass_tighter at their state). Carried to
   step 3.

**Agreement:** (as of step 2) the store (step 1: 217 records, all replaying,
none able to move on a gate step by the code's own expressions) and the
graded sources (local sensitivity is a derivative; OAT is a narrow corridor;
a structural zero is not a missing value) agree that A misreports a known
zero and that C and D have no basis; they DISAGREE on nothing measured, but
the contrary sources narrow what B may claim. The simulation leg is owed by
step 4.

## Step 3 — refine, and the recommendation (2026-11-19)

### The forms left standing, broken against each other

**B-f (fold the difference-arm records into pass_looser / pass_tighter at
their state).** Broken by step 2's contrary sources: folding 217 records that
CANNOT move into the stepped counts makes the door look more robust to the
gate than the records that can move are, and nothing on the line says which
is which. It also moves every published KC looser/tighter figure by ~8%
without any record changing. **Dropped.**

**B-s (keep them out of the stepped counts; print them as a declared
structural count).** The published looser/tighter figures for ratio-arm rows
do not move; only the withheld rows' TEXT changes, from *"no ±1 step is taken
on them"* (an absence) to *"N rows on the difference arm do not read the gate:
a step of it moves none of them (addendum 130); their verdict turns on the
comparator's sign, which this line does not measure"*. That carries both
step-2 obligations (gate-only scope; no claim about the arm switch). SAS's
MISSING=STRUCTURAL is the same form in practice (B, step 2). **Holds.**

**B′ (step `BRANCH_RETURN_FLOOR` by the rule's algebra, threshold ±
0.05·threshold/KC2_FLOOR).** Broken on the record: the record does not carry
the floor it was written under, so dividing by TODAY's `KC2_FLOOR` mis-steps
every record written before a re-ruled floor. Not replayable from the record
alone. Zero such records exist (step 1). **Dropped: those rows stay ABSENT
with the reason, which is the honest state when the record cannot support the
step.**

### What makes B-s a mechanism and not a relabel (R3)

B-s's claim — *"the gate does not enter this arm"* — is true today only
because of how `kc1_comparison` and `kc2_comparison` are written. If a later
ruling gives the difference arm a margin tied to the gate, the claim silently
becomes false and the line would publish "a step moves none of them" over
records a step WOULD move. So the declaration must be OWNED by the rule and
PROVEN against it:

1. `kill_criteria` declares, beside the expressions, which branches of each
   KC door do not read that door's ruled gate (KC1 and KC2 `sign_crossed`).
   One owner, as L05 made `kc*_comparison` the one owner of the arms.
2. A test re-runs the SHIPPED `kc1_comparison` / `kc2_comparison` with
   `KC1_GATE` / `KC2_FLOOR` moved one step each way on worlds that land in
   each declared branch, and asserts no verdict moves; a plant that makes the
   arm read the gate must turn it RED. That is what the mechanism does that
   the check does not require: it notices when a RULING invalidates the
   declaration, not only when the code that prints it changes.
3. `l_emitter.door_replay` counts a record as structural only where its
   declared `branch` is in the owner's set; every other foreign-scale record
   stays `step_absent` exactly as today.

No threshold, gate, step or verdict moves. The 0.05 step itself stays the
C8b a priori figure it is; this ruling does not touch it.

### Recommendation

**R-CL79-1: adopt B-s.** The KC1 and KC2 difference-arm records (107 and 110
today) are reported as a DECLARED STRUCTURAL count — *"the gate does not
enter this arm; a step of it moves none of them"* — with the limit printed
(their verdict turns on the comparator's sign, which the line does not
measure), the declaration owned by `kill_criteria` and proven against the
shipped expressions with the gate moved; `BRANCH_RETURN_FLOOR` and every
no-comparison record stay ABSENT with the reason. No new number.

Recommended for the reason step 1 found and step 2 bounded: A reports a
known zero as unknown; C, C′ and D publish a sensitivity to a margin addendum
130 ruled does not exist; B-f overstates robustness. The step-4 simulation
must still be passed before this goes to Hussain, and a recommendation that
fails its pre-registered bar is withdrawn, not re-worded.

## Step 4 — PRE-REGISTRATION (2026-11-19, committed before any simulation code)

**Hypothesis.** On records produced by the SHIPPED `kc1_comparison` and
`kc2_comparison`, the ±1-step prediction of option B-s agrees with an ORACLE
on every record it covers, and covers every difference-arm record; options
A, C, C′ and D each fail at least one of: coverage, agreement, direction.

**The oracle (no option's arithmetic in it).** For each world (strategy leg
s, comparator leg b) the oracle re-runs the shipped comparison with the
module's ruled gate moved: `KC1_GATE` 1.0 → 0.95 and 1.05, `KC2_FLOOR` 0.50 →
0.45 and 0.55 (DOOR_STEP's 0.05, "looser" = the lower bar for these `>`/`>=`
doors), set at the module attribute and restored in a finally block. The
oracle's verdicts at gate−step and gate+step are the truth for "looser" and
"tighter".

**The worlds.** Seed 20261119 (fixed) and one fresh seed passed by `--seed`.
N = 20,000 worlds per door. Legs drawn so that, per door, at least 25% land
on `sign_crossed` and at least 1,000 sign-crossed worlds lie within 5% of
the comparator (|s − b| ≤ 0.05·|b|), so a translated step CAN flip them; the
rest on the ratio arm, including worlds within one step of the gate. Both
legs negative are included (KC1's positive-ratio sign-crossed case, the
14-of-354 trap of addendum 589).

**The arms scored (the record each predicts from is the shipped
`as_record()` output: value, threshold, comparison, scale, branch).**
  * A: no prediction on any record whose scale is not the door's step scale.
  * B-s: on a record whose branch is in the declared gate-free set, looser =
    tighter = its stored verdict; ratio-arm records stepped as today
    (`door_replay`'s arithmetic); others no prediction.
  * C: difference-arm threshold ± 0.05·|threshold|.
  * C′: difference-arm bar (gate ± 0.05)·threshold, sign-blind.
  * D: difference-arm threshold ± 0.05.

**Metrics, per arm per door.** coverage = difference-arm records with a
prediction / difference-arm records; disagreements = covered records whose
predicted looser or tighter verdict differs from the oracle's.

**The bar (a priori, stated before running; reasoning: the claim is
structural, so the bar is exactness, not a rate).**
  * PASS for B-s: disagreements = 0 on both doors, both seeds, all records
    (ratio arm included); difference-arm coverage = 100%.
  * A: expected coverage 0% (recorded; A fails only on coverage).
  * C, C′, D: each expected disagreements ≥ 1 on at least one door on the
    fixed seed; if any of them shows 0 disagreements on both doors and both
    seeds, that is RECORDED as a finding against step 1's break and the
    recommendation is re-opened, not defended.
  * VOID if the world generator fails its own quotas (≥25% sign-crossed,
    ≥1,000 near-comparator sign-crossed per door) — the run is reported
    VOID and not scored.

**Plants (each must turn the gate RED).**
  1. `--plant-margin`: the KC1 sign-crossed arm is made to read the gate
     (bar b + (KC1_GATE − 1)·|b|) at the module attribute: the declaration
     guard (oracle moves a verdict on a declared gate-free branch) must read
     RED, and B-s must show disagreements ≥ 1.
  2. `--plant-fold-all`: B-s's gate-free set widened to every non-ratio
     record including `return_floor` worlds forced by a flag: RED only if
     such worlds exist, so the plant also forces 100 `return_floor` worlds
     through a monkeypatched comparison; expect disagreements ≥ 1.
  3. `--plant-sign-blind`: B-s's ratio-arm stepping replaced by C′'s
     arithmetic on every record: disagreements ≥ 1.

**Green twin:** the same worlds, the same seed, no flag: B-s passes the bar.

**What would make me withdraw R-CL79-1:** B-s fails the bar on either seed;
a plant stays GREEN (the gate cannot see the failure it claims to); or the
VOID condition holds twice.

The gate is `scripts/mc_cl79_l05a_step_basis.py` with an `R24` literal;
artifacts `artifacts/mc_cl79_l05a_step_basis_<date>[_seedN].json`.

## Step 4 — RESULTS (2026-11-19, against the pre-registration at 7dc858f4)

`scripts/mc_cl79_l05a_step_basis.py --all --write`, seed 20261119 (fixed) and
seed 777001 (fresh); artifacts `artifacts/mc_cl79_l05a_step_basis_2026-11-19.json`
and `..._2026-11-19_seed777001.json`. 20,000 worlds per door per run. Quotas
met on both seeds (sign-crossed 8,091 / 7,977 and 8,016 / 7,991; within 5% of
the comparator 4,158 / 4,014 and 4,040 / 4,062): **not VOID.**

Twin (no plant), difference-arm coverage / disagreements with the oracle:

| arm | KC1 fixed | KC2 fixed | KC1 fresh | KC2 fresh |
|---|---|---|---|---|
| A | 0% / 0 | 0% / 0 | 0% / 0 | 0% / 0 |
| **B-s** | **100% / 0** | **100% / 0** | **100% / 0** | **100% / 0** |
| C | 100% / 4,158 | 100% / 0 | 100% / 4,040 | 100% / 0 |
| C′ | 100% / 4,158 | 100% / 0 | 100% / 4,040 | 100% / 0 |
| D | 100% / 3,517 | 100% / 1,127 | 100% / 3,431 | 100% / 1,129 |

Declaration guard (the oracle moves a verdict on a declared gate-free
branch): 0 on both doors, both seeds.

**B-s PASSES the bar on both seeds.** A fails on coverage (0%), C, C′ and D
each disagree on KC1 (and D on KC2), exactly as step 1 broke them.

Plants, both seeds, each RED as registered:
  * `--plant-margin`: guard moves 4,158 / 4,040; B-s disagrees on all of them.
    **And C disagrees on NONE**: C is exactly right for a rule in which the
    difference arm carries a gate-tied margin — the rule addendum 130 ruled
    does not exist. That is the cleanest statement of why C is wrong today
    and what it would take to make it right (a ruling, not a reporting
    choice).
  * `--plant-fold-all`: 100 forced `return_floor` worlds; B-s disagrees on 20
    and 18 of them. B′'s drop stands: folding that branch is wrong.
  * `--plant-sign-blind`: B-s disagrees 4,158 / 3,354 and 4,040 / 3,292.

**Two things the run shows that the registration did not ask.** (1) C and C′
read 0 disagreements on KC2 only because KC2's sign-crossed threshold is the
fixed 0.0, so their "step" is zero: on KC2 they coincide with B-s by accident
of the threshold, not by reading the rule. (2) The fold-all plant disagrees on
only ~20% of its 100 forced worlds, because most forced worlds lie far from the
floor; a plant's power is about the worlds it lands in, which is why the
margin plant (built on the near-comparator worlds) is the decisive one.

**Agreement:** the three legs agree. Store (step 1): 217 difference-arm
records, all replaying, none able to move on a gate step by the code. Sources
(step 2): local sensitivity is a derivative, a structural zero is not a
missing value; the contrary sources bound what B may claim. Simulation (step
4): B-s agrees with an oracle that re-runs the shipped rule at the moved gate
on every record, on two seeds, and every plant that breaks it is seen. Where
they DISAGREE: nowhere on B-s; the contrary sources' point (the arm switch is
not measured) is carried as a printed limit, not resolved.

**R-CL79-1 stands as recommended in step 3: B-s.** Sent to amos-assistant as
the ask; nothing is built until it is ruled.

## Sent back 2026-11-19 (amos-assistant, before presenting): two corrections, in order

The ask R-CL79-1 was SENT BACK on two grounds, the CL-851 ground among them:
(1) `scripts/mc_cl79_l05a_step_basis.py` landed IN the results commit
00771e76, so nothing proves the gate was fixed before the run that scored it;
(2) the A sources were read at abstract depth only. **The step-4 RESULTS
section above is therefore NOT the evidence for the ask.** It stays in place
(this note is corrected by appending), and the evidence is the re-run below.

### Correction 1 — step 2's sources (2026-11-19)

* **Saltelli & Annoni (2010) is NOT USED.** Its full text could not be reached
  (the JRC repository record JRC60144 carries no file; ScienceDirect 403; no
  other open copy found). Its row in the step-2 table is withdrawn as evidence;
  nothing in steps 3-4 rests on it.
* **Saltelli et al. (2019) is now read in FULL** (arXiv:1711.11359, the
  36-page preprint of Env. Modelling & Software 114:29-39; downloaded and read
  2026-11-19). It reproduces the 2010 paper's geometric argument in its own
  §1.4. Quoted from the full text:
  * §1.3: *"In an OAT (for moving One factor At a Time) approach to SA, e.g.
    using partial derivatives Sj = ∂Y/∂Xj, one computes the effect of the
    variation of a factor when all others are kept constant at the central
    (nominal) value."*
  * §1.4: *"moving factors OAT in ten dimensions leaves over 99.75% of the
    input space unexplored ... and the reason why an OAT SA is perfunctory,
    unless the model is proven to be linear."*
  * §1.5: *"We have also called OAT approaches where the factors are moved by
    a finite step xi – provided that only one factor is moved."*
  * §3.2: *"If all models were linear, an OAT or derivative based approach
    would be adequate. This is because, in the linear case, the partial
    derivative of the output with respect to a given input is the same
    anywhere in the input space. Therefore, the partial derivative is a
    complete representation of sensitivity. In the nonlinear case, the partial
    derivative is not constant across the input space, so derivatives must be
    repeatedly sampled in different locations"*
  * §5 (conclusions): *"OAT fails elementary considerations of experimental
    design and does not properly explore the space of the input factors."*

  | Grade | Source | Depth | Bears on |
  |---|---|---|---|
  | A | Saltelli, Aleksankina, Becker, Fennell, Ferretti, Holst, Li, Wu (2019), "Why so many published sensitivity analyses are false", Env. Modelling & Software 114:29-39 (arXiv:1711.11359) | **full text** | ARGUES THE OTHER WAY on OAT in general. The ±1-step replay IS a finite-step OAT by §1.5's own definition. Read in full, §3.2 also states the condition under which OAT is adequate: the derivative is the same everywhere in the input space. On a difference arm the derivative of the verdict with respect to the gate is identically zero at EVERY point of that arm, not only at a nominal point, so within the arm the one-step reading is complete. It is not complete across the arm SWITCH (the comparator's sign), which is a second input; B-s prints that limit. This is our reading of §3.2 applied to a piecewise rule, and is stated as ours. |

* The step-2 graded A row that remains at full text is Iooss & Lemaître
  (HTML, §1-§2). With Saltelli et al. 2019 now at full text, the contrary
  source is read in full.

### Correction 2 — the gate PINNED before a fresh run (2026-11-19)

The gate is frozen AS IT STANDS at 00771e76, unchanged:
`scripts/mc_cl79_l05a_step_basis.py`, git blob
**6269cd3e38d40692001b1e215413497f648d552e** (this commit cites it; the
working copy hashes to the same blob). The re-run uses **two seeds never run
before: 31415926 and 27182818**, declared here before running. The bar,
arms, quotas, plants and withdrawal conditions are those pre-registered at
7dc858f4, unchanged. The results go in a SEPARATE later commit, and the run
first checks that the gate's blob is the one pinned here. If the reading
changes, that is the finding.

### Correction 1a — two section labels in Correction 1 were wrong (2026-11-19)

Checked against the PDF's own headings: the quote attributed to ~~§1.3~~ is in
**§1.1** ("The problem setting and study objectives"), and the one attributed to
~~§5 (conclusions)~~ is in the unnumbered **"Conclusions"** section. The quoted
words are unchanged.

### RE-RUN RESULTS on the pinned gate (2026-11-19) — the evidence for the ask

Before running, the gate's working copy and its HEAD blob were both checked
equal to the pinned blob **6269cd3e** (cff8423f). Then
`--all --write --seed 31415926` and `--seed 27182818` were run. Artifacts:
`artifacts/mc_cl79_l05a_step_basis_2026-11-19_seed31415926.json` and
`..._seed27182818.json`. Console logs are in
`research/data/R-CL79-L05a/rerun_seed*.log`. Quotas were met on both seeds
(sign-crossed 7,996 / 8,031 and 8,079 / 8,037; near-comparator 4,077 / 4,085
and 4,049 / 4,076), so the run is **not VOID**.

The twin (no plant). Each cell is difference-arm coverage / disagreements
with the oracle:

| arm | KC1 s=31415926 | KC2 s=31415926 | KC1 s=27182818 | KC2 s=27182818 |
|---|---|---|---|---|
| A | 0% / 0 | 0% / 0 | 0% / 0 | 0% / 0 |
| **B-s** | **100% / 0** | **100% / 0** | **100% / 0** | **100% / 0** |
| C | 100% / 4,077 | 100% / 0 | 100% / 4,049 | 100% / 0 |
| C′ | 100% / 4,077 | 100% / 0 | 100% / 4,049 | 100% / 0 |
| D | 100% / 3,444 | 100% / 1,183 | 100% / 3,425 | 100% / 1,130 |

The guard moved 0 verdicts on both seeds. Each plant read RED on both seeds:

| plant | effect, s=31415926 | effect, s=27182818 |
|---|---|---|
| margin | guard 4,077, B-s disagrees 4,077 (C 0) | guard 4,049, B-s disagrees 4,049 (C 0) |
| fold-all | B-s disagrees 24 of 100 forced | B-s disagrees 17 of 100 forced |
| sign-blind | B-s disagrees 4,077 and 3,400 | B-s disagrees 4,049 and 3,292 |

VERDICT PASS on both seeds. **The reading is unchanged from 00771e76**: B-s
passes the pre-registered bar, A fails on coverage, C / C′ / D disagree, and
every plant is seen.

**Agreement:** (re-stated on the re-run) the store (step 1), the sources
(step 2, Saltelli et al. 2019 now in full text and Saltelli & Annoni 2010 not
used) and the simulation on the pinned gate with unused seeds agree on B-s.
The one place they do not fully agree is carried as a printed limit: the
contrary source's point is that the arm switch is a second input, which no
one-step reading measures.

**R-CL79-1 stands: B-s.**

## Build — R-CL79-1 RULED B-s (Hussain, "yes for cl79-1", ledger note 5a50f593), 2026-11-19

**The gap (R3).** Today the publisher reports the KC1/KC2 difference-arm
records as WITHHELD. It counts them in `step_absent`, and the line says "no ±1
step is taken on them". That is the line's word for "we cannot know". But the
rule makes the answer exact: the gate does not enter these arms. Nothing in
the estate declares which arms are gate-free, so nothing would notice if a
ruling made one of them read the gate.

**Built:**
* `kill_criteria.GATE_FREE_BRANCHES`, owned by the rule beside its
  expressions. KC1 and KC2 `sign_crossed` are declared gate-free.
  `BRANCH_RETURN_FLOOR` is deliberately NOT declared, because it reads the
  floor.
* `l_emitter.door_replay` counts a record on a declared gate-free branch in
  `structural`, with `structural_pass`. It does not count it in `step_absent`,
  and it never folds it into the stepped figures.
* `l_emitter._door_rows` prints the count with its reason and its limit:
  *"N rows on a difference arm do not read the gate: a step of it moves none
  of them (k pass at every step; addendum 130, R-CL79-1); their verdict turns
  on the comparator's sign, which this line does not measure"*.

**What the mechanism does that the check does not require.**
`tests/test_cl79_door_step_structural.py` re-runs the SHIPPED
`kc1_comparison` / `kc2_comparison` with the gate moved one step each way, on
a grid that reaches every declared branch. A later ruling that gives a
difference arm a gate-tied margin turns it RED (the plant
`test_plant_an_arm_that_reads_the_gate_is_seen`). The declaration is
therefore held to the rule, not to the printer.

**Plants and twins.** The new test file has 11 tests. On HEAD 9 failed (the
plants) and 2 passed (the twins: ratio-arm stepping unchanged, and the guard is
not vacuous). With the fix, 11 of 11 pass.

**Two pre-existing pins and one gate invariant were changed. Each encoded the
behaviour this ruling replaces (the addendum-589 §10 precedent). They were
edited by function identity, with the old assertion struck and a dated note.**
* `tests/test_door_record_self_stating.py`:
  `test_the_publisher_reads_the_declared_comparison_not_a_table` and
  `test_the_publishers_counts_account_for_every_row`. Both failed first on the
  fix. Each now asserts `structural`, and still asserts no digit on the wrong
  scale. The file had 23 tests collected before the edit and 23 after.
* `scripts/mc_door_record.py` `check_consumer` (I7). It failed first (CLEAN:
  *"183 records are on a foreign scale, the publisher withheld 0"*). The
  foreign records now split into gate-free records, matched against
  `structural`, and the rest, matched against `step_absent`. The gate reads
  GREEN on seeds 20261005 and 4242, and all eight plants are still RED,
  including `--plant-consumer-computes` (I7). The committed
  `artifacts/mc_door_record.json` is NOT rewritten, because artifacts are
  append-only; these runs went to C:/t.

**Unchanged:** every threshold, gate, the 0.05 step and every verdict. The
2,192 legacy records are still read under the door's own table (L05 (b)).

**Focused set** (the 15 test files that touch door_replay, kill_criteria or
the KC comparisons, plus the new file and the R-24 tests). Before: 235
collected, 234 passed, 1 skipped. After: 259 collected, 258 passed, 1
skipped. Gate census: `test_artifact_records`, `test_cl255_census_reach`,
`test_cl699_hermetic_aux` and `test_r24_two_way` gave 76 passed.
