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
