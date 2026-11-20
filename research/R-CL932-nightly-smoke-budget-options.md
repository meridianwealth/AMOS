# R-CL932 — what bounds the nightly smoke test's nightly, and on what basis (F118, session A7, 2026-11-20)

The row: CL-932 (F118, logged by A7 through the door at amos-assistant's word; vault fc2c7b5e, door
de73cbb7). `NIGHTLY_BUDGET_S = 1105` in `tests/test_health_nightly_smoke.py` was set as 3x one run of
368 s, which the durations store records as 2026-11-16's fastest, and nothing re-reads it against the
run times the suite records. CL-909 (27ace47f, addendum 1394) cut the nightly itself; this note decides
the bound. Nothing here is built and nothing is asked until step 3 recommends and step 4 has tested.

**Four-step: step 1 of 4**

## 1. Step 1 — each option, broken alone on our stores

### The question

What should bound the nightly subprocess inside `test_the_real_nightly_runs_clean_in_an_estate_copy`?
And on what basis, given three things measured in R-CL909: the run time varies about 2x with load; it
grows with the stores; and it is about 1.7x longer in a close's linked layout than in an unlinked worktree?

What constrains the answer (carried, not re-litigated):
- Addendum 984 (CL-423, RULED): a budget is three times a measured solo runtime, never widened to pass a
  particular run, and "the first TIMEOUT under a three-times budget re-opens this".
- R-CL720 / F140: a close already carries a per-test hang deadline of 3,600 s (`DEADLINE_S`), as a separate mechanism.
- CL-726 (addendum 1242): the real 02:30 nightly ends itself at its own scheduled limit. So this test's
  bound protects closes and suites, not the live task.

### Measured (derived from data, 2026-11-20; `research/measure_cl932_budget_options.py`)

The store is `data/governance/test_durations.jsonl` in the live tree, read-only: 481 rows for this test,
2026-11-04 to 2026-11-20. Three rows under 120 s are left out as skips (38-40 s).
- **Which rows are post-fix.** A row counts as post-fix only when its commit contains 27ace47f; time is
  not used. On that rule, **0 rows are post-fix**. Rows after the landing came from trees on older commits
  (977-1,262 s at ee572821, ead87605 and 31d02c64).
- **The commit label.** A row's commit is its tree's HEAD, so a run over uncommitted edits is labelled
  with the commit under them. A7's own focused run of the fix (354 s) reads as de73cbb7.
- **Whole test against nightly.** A row's seconds are the WHOLE test. The nightly part is estimated by
  taking out 90 s for the copy and the clone; that is the live-store layout's 73-92 s, chosen a priori as
  the larger. So the nightly estimates are low, and an exceedance count is a floor.

**Spread within a day** (pre-fix, whole test; day: n, min / median / max, max/min):
- 11-04: n 10, 455 / 861 / 907, 2.00
- 11-10: n 66, 365 / 847 / 885, 2.43
- 11-13: n 60, 374 / 608 / 901, 2.41
- 11-14: n 48, 440 / 456 / 529, 1.20
- 11-16: n 11, 368 / 531 / 771, 2.10
- 11-19: n 14, 583 / 941 / 1,208, 2.07
- 11-20: n 26, 354 / 994 / 1,337, 3.77

Over days with three or more rows, max/min has a median of 2.08 and a maximum of 3.77. Rows per day: median 18, minimum 1, maximum 71.

**Post-fix single runs** (R-CL909, nightly subprocess only):
- unlinked: 351 s;
- a copy of the live tree (the close's layout): 605.6 s.

### O1. Keep 1,105 s

- **Measured, pre-fix:** 12 of 478 rows (2.5%) have a nightly estimate over 1,105 s, all on 11-19 and 11-20.
- **The break.** In the close's layout the fixed nightly took 606 s once. A within-day spread of 2.08 (the
  median day) puts that day's slowest run near 1,260 s, over the budget. So timeouts in closes are reduced,
  not removed. It also stands on the one-run base this row names, and it holds only 1.8x of the
  live-layout run, not addendum 984's 3x.
- **Survives?** Only as "no change": it settles nothing CL-932 names.

### O2. 3x one measured solo run (addendum 984's rule, applied as written)

- **Measured.** The budget depends on which run is drawn. 3x a day's fastest nightly estimate ranges
  792-1,558 s across days, and 3x its median 1,097-2,712 s. Post-fix, the layout alone moves it: 3x 351 s
  is 1,053 s unlinked, and 3x 606 s is 1,817 s in the close's layout.
- **The break.** This is the mechanism CL-932 logged. One run from a distribution whose max/min is about 2
  sets a budget anywhere in a 2x range. Which run gets drawn, and in which layout, decides whether closes
  time out.
- **Survives only with two conditions:** state which layout the run is taken in (the close's), and state
  how many runs. That is O3's shape.

### O3. A budget from the distribution of recorded runs

The shape is Berndt, Baltes and Bach 2024's: mean + k·sd, with k from Cantelli's one-sided bound for a
stated tail probability p.

**Measured on the pre-fix rows** (nightly estimates):

| Sample | n | mean | sd | budget at p = 0.05 (k 4.36) | budget at p = 0.01 (k 9.95) |
|---|---|---|---|---|---|
| all days | 478 | 594 | 195 | 1,443 s | 2,531 s |
| 11-19 and 11-20 only | 40 | 890 | 234 | 1,910 s | 3,220 s |

No row exceeds either budget, so Cantelli is conservative here, as a distribution-free bound is.

**The breaks:**
- (a) **No post-fix distribution exists yet.** 0 rows. At a median of 18 rows a day, a sample of 30
  needs about two days of the estate's own runs.
- (b) **The store does not record the layout.** Linked and unlinked runs are mixed in one distribution,
  and R-CL909 measured the two 1.7x apart. The fitted budget is then set by whichever layout ran more.
- (c) **It absorbs a regression.** A budget re-fitted from runs that include a slowdown widens with it.
  That is the hiding the row's own "why" warns of, and Daly et al. 2020's point (graded in R-CL909).
- (d) **A test reading the live store at run time is a live-state test.** It cannot run in the hermetic
  lane (`tests/live_state_tests.json`). So the budget would have to be fitted once and written down, and
  that brings back a dated literal.

**Survives** as a way to DERIVE the literal, if (b) is fixed or the sample restricted to one layout, and
if (c) is answered by tracking the run time apart from the bound.

### O4. Keep 1,105 s and cut the nightly until 3x fits

- **Measured.** 3x within 1,105 s needs a nightly of 368 s or less. In the close's layout it is now 606 s,
  so about 238 s more would have to go. R-CL909's profile names import_closure (175 s), spec
  requirements (101 s) and the capability light pass (about 110 s). All of these were measured on the
  UNFIXED run in an UNLINKED copy; their size in the linked layout is UNMEASURED.
- **The breaks:**
  - It changes health-checker code beyond this row's mechanism.
  - The stores keep growing (Eck et al. 2019's named cause), so it re-opens with the data.
  - It still rests on one-run bases unless O3's derivation is used to check it.
- **Survives** as separate work, not as the bound.

### O5. The subprocess bound is a hang guard only, aligned with the close's per-test deadline

The run time is tracked apart from the bound.
- **Measured.** The slowest pre-fix row (1,337 s, whole test) is 0.37 of R-CL720's 3,600 s.
- **The breaks:**
  - (a) A run outside a close (a plain `pytest`) loads no per-test deadline, so the subprocess bound is
    its only bound. A hang then costs up to that bound before anything is said.
  - (b) The test stops detecting a slowed nightly at all, so a reader of the run time must exist, or the
    slowdown CL-909 found is found next time by a failed close again. The durations store has the data,
    and no reader compares this test's run time with its own history (CL-932's "Today").
  - (c) The bound becomes a number unrelated to any measurement of this test, which addendum 984's rule
    does not allow for a declared budget. Whether that rule governs this test at all, or only
    `release_gates.GATE_BUDGETS_S` (its text), is a SCOPE question. Step 2 must read the ruling for it,
    not assume.
- **Survives** if (b) is built and (c) is settled from the record.

### What step 1 leaves for the later steps

- **Step 2** reads the sources in full text: Berndt et al. 2024 for the derivation and its sample size;
  Luo et al. 2014 and Eck et al. 2019 for raising bounds; Daly et al. 2020 for tracking run time apart
  from a bound. It also reads addendum 984 and CL-597 (addendum 1255) for whether the 3x rule's scope
  includes test budgets.
- **Before step 3, the post-fix rows.** About two days of the estate's own runs give a post-fix
  distribution, tagged by layout if the store can be made to say it. The leaning in step 3 cannot be
  made on pre-fix rows.
- **Not yet broken, and owed to step 1 if step 3 proposes it:** recording each row's layout
  (linked/unlinked) in the durations store.

### Sources this step leans on (graded in R-CL909; re-read in full text in step 2)

| Grade | Source | Used here for |
|---|---|---|
| A | Eck, Palomba, Castelluccio, Bacchelli, ESEC/FSE 2019 | growth as the named cause of timeouts (O4's break) |
| B | Berndt, Baltes, Bach, ICSE-SEIP 2024 (SAP sells the database under test) | O3's shape (mean + k·sd) |
| B | Daly et al., ICPE 2020 (MongoDB Inc. sells a database) | O3(c) and O5(b): a static bound misses changes below it |

No simulation in step 1: the leg here is the replay of the durations store above, and the simulation is
step 4's, against a pre-registration.

**Agreement:** the store and the record agree that no one-run base is stable: the within-day spread is
about 2x and the layout moves a run 1.7x. They disagree on what governs. The record has a ruled 3x rule
whose scope may not include this test, and the store shows no layout, which the rule's "solo runtime"
needs. That disagreement is step 2's.
