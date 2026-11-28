# R-CL463: the F109 gate's REAL arm judges the text it was hand-read on, and LISTS what moved since

Session A4, worktree wt-A4, 2026-11-11. Cluster F109-ADOPT-AUTHORITY, row CL-463 (the last open row).
Build method: ledger addendum 411. Fix drill: `FIX_DRILL.md`.

## 1. Route (R4)

**The claim, with its file and quote.** `scripts/mc_f109_adopt_authority.py`, the REAL arm's negatives:
*"NEGATIVES = ("R-F42-3", "R-CL244-9", "R-CL378-1", "R-CL378-2", "R-CL378-3", "R-CL378-4", "R-F108-1")"*, and M4:
*"all(v != AA.AUTHORISED and v != AA.UNBOUND for v in real["negatives"].values())"*. The row says M4 read RED
because five of the seven were RATIFIED after they were chosen, and `adopt_authority.resolve` then read them
UNBOUND, *"resolves to a ruling that does not name this release"* (`adaptive_apex/governance/adopt_authority.py`, the
UNBOUND constant).

* Step 1, our own data: re-run on this tree (section 6). At HEAD fedf5b7b the gate already reads the ledger at
  a pinned commit, so the row's RED no longer reproduces.
* Step 2, the failing thing's own docstring: the gate says *"REAL the committed ledger: the 72 ids read by hand
  resolve as rulings; the named negatives do not"*. It was hand-read on 2026-10-26, so it is valid for THAT text.
* Step 5, the store that records what happened: `git log -S REAL_LEDGER_AT` names 7c635cb4 (F118, session
  prod-f7, 2026-11-04), *"sec 46.3 REPAIR ... arm_real reads the ledger at the gate's last commit b05b0862"*,
  predicted first in `artifacts/f118_f100_f109_repair_prediction_2026-11-04.md`.
* Step 6, the ledger: CL-463's own row is still OPEN. No addendum folds it. The F118 repair landed against F118's
  rows, never against CL-463.

**Step that answered:** 5. The false RED was repaired by F118's pin. **Clause (b) applies to what remains:** the
routing explains the RED and nothing else. The gap below survives it.

## 2. Differential

Three candidate gaps, and the evidence that separates them:

1. **The negatives were badly chosen** (the row's first suggestion: choose ids the record cannot ratify).
   Evidence against: with the pin, what the record does LATER cannot reach M4. Struck or never-issued ids test
   less, not more. Section 6's mutant leg shows the provisionals are the ids that kill the mutant M4 exists for.
2. **M4 reads UNBOUND wrongly** (the row's second suggestion: read UNBOUND as a refusal). Refuted by
   measurement (section 6): with UNBOUND accepted, a resolver that rules every mentioned id passes M4 on all
   seven negatives. That is the regression class the arm is there to catch.
3. **The pinned oracle is silent about drift, and crashes on a pin it cannot read** (ADOPTED). Evidence for:
   the F118 repair copied CL-460's pin and left out its other two halves. Measured on this tree: with the pin
   unreadable, `arm_real` raises CalledProcessError and the gate prints no verdict. The five ratified ids move
   UNRESOLVED to UNBOUND at HEAD, and the gate says nothing about it.

4. **Found while building, inside this diff (the leftovers rule, addendum 700): the real arm reads live state from
   the wrong root.** `arm_real` read *"LR.release_state(REPO).get("history")"*. From a linked worktree, which ARCH-06
   §28.F now gives every session, `REPO` is the worktree, its `data/` holds no release state, and M4 read RED on
   `live_first_act` None. That is a false RED with the same shape as CL-463, unrelated to the negatives.
   `live_root.py` is *"the ONE answer to where is the live tree"* (CLAUDE.md). Measured on wt-A4: the history was
   empty through `REPO` and held the adopt of r20261017-556c49d through `LR.live_root(REPO)`.

## 3. Gap (R3)

**What is missing.** The CL-460 shape, which the estate already settled for pinned oracles (`scripts/mc_cl132_sitting_route.py`,
`research/R-CL460-gate-label-drift.md` section 3), has three parts: pin the judged text, LIST the live drift without
scoring it, and read UNMEASURED on a pin nobody can show. F109's gate has the first part only.

**What the system does today in its absence.** (a) A pin the repository cannot show raises an exception. The gate
then has no verdict at all, and the release gate reads that as a crash, not as UNMEASURED. That can happen in a
checkout without the history, a shallow clone, or a pin rewritten away. (b) The ids M4 judges move under the live
record, and no reader is told. The next person to look at M4 meets the same surprise CL-463 recorded, and has no
listing to tell a record that moved from a resolver that broke.

**What the mechanism does that the check does not require.** CL-463 asks only that M4 stop reading RED on a
correct resolver. The build also: (i) names every negative whose reading on the committed HEAD ledger differs from
its pinned reading, with both readings; (ii) reads UNMEASURED, exit 2, on an unreadable pin and never GREEN;
(iii) records the pinned commit in the arm's output, so a record states which text it judged; (iv) reads the live
adopt history through `live_root`, so the arm means the same thing from a worktree, a release and the main tree,
and reads UNMEASURED, named, when no live history exists anywhere.

## 4. Classification

None of the delegation interval's STOP classes. No money, venue order, universe, compliance, §51 or §46.3
amendment of a scenario, append-only rewrite, external send, or new number in a decision path. The gate is a
check on governance code. The M4 expression's logic and the NEGATIVES tuple are unchanged. M4 moves into a named
function, `m4_holds`, so a test can show the listing is never scored. The verdict gains one state, UNMEASURED,
the estate's settled reading (CL-460). It is a gate repair recorded with its prediction (section 7) **before** the
change, under R-F118-1's reading of §46.3 (RATIFIED, addendum 939). It is not a scenario edit.

## 5. Pre-mortem

Assume this fix has failed in a month. Why?

1. **The pinned commit is lost** (history rewrite, a release run without git). This now reads UNMEASURED, exit 2,
   and the listing says why. That is the intended failure.
2. **The listing grows and nobody reads it.** It is listed, never scored, by design (CL-460). Its reader is the
   next session that re-points the pin, which has to re-hand-read the negatives anyway. Accepted: LIMIT.
3. **A resolver regression that only shows on text written after the pin.** The pinned arm cannot see it. The
   WORLDS arm (M1, the provisional, struck and working-copy scenarios) and the nightly's `HC.release.authority`
   both read live shapes. Recorded as a LIMIT.
4. **The `struck` mutant (struck text read as live)** is killed by no reading of the real arm, because no negative
   is a ruling only in struck text. Measured (section 6). The WORLDS arm's `struck` scenario covers it. Adding a
   struck negative is a NEW oracle set (Barr's ∆D) and a change to M4, so it is not taken in this act: LIMIT.

## 6. The measurement (own data)

Measured on this tree, wt-A4 synced to fedf5b7b, 2026-11-11. The script is in the scratchpad (`cl463_mutants.py`)
and its output is recorded in `artifacts/mc_f109_adopt_authority/cl463_mutants_2026-11-11.json`.

* **Base crash, measured:** with the base gate's `REAL_LEDGER_AT` set to forty zeros, `arm_real()` raised
  `CalledProcessError`.
* **Drift, derived from data:** the ledger at b05b0862 against the committed HEAD ledger. R-CL378-1..4 and
  R-F108-1 read UNRESOLVED at the pin and UNBOUND at HEAD. R-F42-3 and R-CL244-9 read UNRESOLVED at both.
  R-CL244-10 reads AUTHORISED at 791 at both.
* **The base gate from a worktree, measured:** the full gate at fedf5b7b (with no change), run with no arguments in
  wt-A4, read **RED (4 of 5 invariants; 400 worlds over 2 seeds)**. M1, M2, M3 and M5 held, and M4 was false only
  because `live_first_act` was null. All seven negatives read UNRESOLVED on the pin, and R-CL244-10 read AUTHORISED
  at 791. Record: `artifacts/mc_f109_adopt_authority/cl463_before_wtA4_2026-11-11.json`. So the gate CL-463 asked
  to stop reading RED was RED again for any session in its own worktree.
* **Mutation leg (DeMillo, Lipton & Sayward 1978; Jia & Harman 2011):** three readings of the real arm, scored on
  whether they KILL each resolver mutant:

| Mutant | D: pinned, UNBOUND fails (adopted) | B: UNBOUND accepted | A: re-pointed to HEAD, five dropped |
|---|---|---|---|
| none (healthy) | passes | passes | passes |
| every mentioned id rules (a provisional read as a ruling) | **KILLED** (all 7 UNBOUND) | **SURVIVES** | KILLED (2 left, both UNBOUND) |
| struck text kept | survives | survives | survives |

B lets through exactly the regression the arm exists for. A kills it today, but it rests on R-F42-3 and R-CL244-9
staying unratified, and addendum 791 records R-CL244-9 as *"NOT ruled: he asked what the probe is for"*. So A
would re-red the day it is ruled, which is CL-463 again. D is immune by construction.

## 7. The §46.3 record: prediction BEFORE the change

**Predicted:** the full gate, run with no arguments after the change: **GREEN, 5 of 5 invariants, 400 worlds over 2
seeds**. This is the same verdict the F118 repair predicted and measured on 2026-11-04. The real arm lists the five
ratified negatives as moved and scores none of them. The WORLDS and ALT arms are untouched, so their counts equal
the run at HEAD before the change (the background run started at the beginning of this session).

**Measured after the change** (wt-A4, the same argv): **GREEN (5 of 5 invariants; 400 worlds over 2 seeds)**, as
predicted. The per-scenario counts and misses of both seeds are identical to the run before the change. Only the
example rows differ, because they carry temp paths. The real arm judged b05b0862, read the live history through
`live_root` (the main tree) as AUTHORISED, and listed R-CL378-1..4 and R-F108-1 as moved UNRESOLVED to UNBOUND,
scoring none of them. Record: `artifacts/mc_f109_adopt_authority/cl463_after_wtA4_2026-11-11.json`.

## 8. Sources (graded)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz & Yoo, *The Oracle Problem in Software Testing: A Survey*, IEEE TSE 41(5), 2015, section 5.3, as quoted from the read copy in `research/R-CL460-gate-label-drift.md` section 2 | a regression oracle is valid for the behaviour it was built on, and is AUGMENTED for new behaviour (D(i+1) = D(i) ∪ ∆D), not edited | **DECIDES** that the pin stands and the negatives are not edited in place |
| A | DeMillo, Lipton & Sayward, *Hints on Test Data Selection: Help for the Practicing Programmer*, IEEE Computer 11(4), 1978; Jia & Harman, *An Analysis and Survey of the Development of Mutation Testing*, IEEE TSE 37(5), 2011. **CITED AND NOT QUOTED** (read from memory of the papers, not from a copy this session) | a test set is adequate to the degree it distinguishes the program from its mutants | **DECIDES** the comparison in section 6: an oracle reading that lets a planted defect survive is weaker |
| A | Luo, Hariri, Eloussi & Marinov, *An Empirical Analysis of Flaky Tests*, FSE 2014. **CITED AND NOT QUOTED** | verdicts that depend on state outside the test's control are a leading root cause of flaky outcomes | shapes the diagnosis: the base M4 depended on a live ledger it did not control |
| B | Sculley et al., *Hidden Technical Debt in Machine Learning Systems*, NeurIPS 2015, "Unstable Data Dependencies", as quoted in R-CL460 section 2; practitioners at a firm selling ML infrastructure | freeze a versioned copy of an unstable input, and name the staleness cost | shapes the listing: the staleness cost is paid by SAYING what moved |
| B | Jest documentation, *Snapshot Testing*, "Updating Snapshots" (Meta, selling the tool), as quoted in R-CL460 section 2 | on an intentional change, regenerate the snapshot | **THE SOURCE THAT ARGUES THE OTHER WAY.** It is option A in section 6. It is rejected here because the regenerated oracle re-reds on the next ratification, and the regeneration comes from the record that moved, never from an independent reading |
| E | pre-registered here | how often the pin must be re-pointed: the listing's length at each re-point | measured going forward, never scored |

## 9. Reconciliation

**The code** (fedf5b7b) pins the text and crashes on a missing pin. **The vault** (CL-463's row) offers two repairs,
choose un-ratifiable negatives or read UNBOUND as a refusal, and says a change to what M4 pre-registered is a gate
repair under its own evidence. **The research** (Barr; mutation adequacy) says to keep the oracle valid on its own
inputs and judge readings by the mutants they kill.

They disagree on the vault's two repairs, and the reason is found: **the vault's options were written on
2026-10-29, before F118's pin landed on 2026-11-04.** That is a stale document, not an error. With the pin, neither
option is needed. The second one is refuted by measurement (section 6, B). The reconciled picture is CL-460's
three-part shape, of which F118 built one part.

## 10. Simulation leg

No figure, threshold or policy moves, so no new Monte Carlo gate is owed (drill step 13). The gate itself is the
simulation, and its WORLDS and ALT arms are unchanged. The mutation leg in section 6 is the measurement that
chooses the reading. **Scenario check:** the research covered three scenarios: a correct resolver on a moved
record (listed, section 6), a broken resolver (killed under D), and an oracle input that cannot be read
(UNMEASURED). All three are pinned in `tests/test_cl463_f109_pinned_real.py`.

## 11. Break-test before adopting (the seven items)

* **Reused holdout:** none. The pinned text is the one the negatives were hand-read on, and nothing was tuned on it.
* **Hindsight labels:** the five ratified ids are NOT relabelled. They stay negatives at their pin, which is
  exactly the hindsight this design refuses.
* **Small N per cell:** seven negatives, one positive, one live act. The arm is a check of named cases, not a
  rate, and claims no rate.
* **Uncounted trials:** three readings tried (A, B, D), all reported in section 6.
* **Cost differences:** none. The listing adds one `git show` of HEAD's ledger.
* **A settled ruling it re-opens:** none. R-F118-1 (addendum 939) governs §46.3 repairs and is followed. Addendum
  874's option A is unaffected.
* **An existing module it duplicates:** the CL-460 machinery lives in `scripts/mc_cl132_sitting_route.py` as
  gate-local code over a VAULT label set, and has no shared helper (`tools/capability_inventory.py --check pinned`,
  71 modules, none a pinned-oracle helper). This build reuses `adopt_authority.committed_ledger` for HEAD and adds
  no module.

## 12. Triangulation

**Agreement:** the code (the pin, F118), the vault's intent (CL-463: stop the false RED, and record a change to
M4 as a repair) and the research (Barr's oracle validity; mutation adequacy) agree that the pinned, strict
reading stands. They DISAGREE only on the vault's two pre-pin options. The measured mutant leg (B lets the
provisional-as-ruling mutant survive) and the stale date of the options settle it.
