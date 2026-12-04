# R-CL995 — why `mc_cl132_sitting_route.py` has read RED since 2026-11-21 (F35, CL-995)

Session A2, worktree wt-A2, 2026-12-04. Base `f6fbd2ca`.

## Route (R4)

The claim, with its file and quote. Vault `05-build/open-items.md`, CL-995:
*"`scripts/mc_cl132_sitting_route.py` has read RED in every nightly promotion since seq 15"*. The
gate's verdict line: *"RED: 8 of 8 plants RED; shipped reader MISROUTES"*.

- Step 1, our own data. The gate was re-run here at f6fbd2ca (`--run-on 2026-12-04`, artifact to the
  scratchpad).
  - The RED is the **L2 leg alone**, on label set LS1:
    `L2 real LS1 (pinned), shipped: n=92 asked-wrongly=0 hidden=1 watch-missed=0 ['CL-76']`.
  - LS2 (n=102) and all three L1 seeds (n=4000 each) read 0 / 0 / 0.
  - Every plant's L2 line carries `LS1:CL-76`.
- Step 2, the failing thing's own docstring: `rulings._fault_rows`, F46 / CL-788. The rows are *"split
  by `id_registry._cells` ... a row at `FAULT_LOG_HEADER`'s width is yielded, any other is NAMED ...
  never routed and never silent"*. `_fault_log_items` then asks all such rows as ONE item,
  `UNREADABLE-fault-log`.
- Measured on LS1's pinned inputs (vault 599d6ce, ledger cut at 642):
  - `_fault_rows` names three rows misshaped: CL-15 (12 cells), **CL-76 (14 cells)** and CL-77
    (14 cells).
  - The shipped reader asks CL-76 inside `UNREADABLE-fault-log` (*"repair the rows: CL-15 (line 17),
    CL-76 (line 78), CL-77 (line 79)"*).
  - The gate's score reads `{it.id for it in _fault_log_items(...)}` and finds no item `CL-76`, so it
    scores the row HIDDEN.
  - The gate's own split, `ln.split(" | ")`, still yields 10 or more cells for that row and labels it.
- Step 5, the store of what happened: the change is eb369cb2 (2026-11-20, F46 / CL-788, BUILT as
  PROVISIONAL R-F46-1 refinement 1c, under ledger 0766b79b). The first RED promotion is seq 15,
  2026-11-21. Step 5 answered.
- The live register: `_fault_rows(DEFAULT_VAULT)` names **no** misshaped row (1073 rows). The shipped
  reader routes today's log by id.

## Differential

1. **The shipped reader misroutes a live row** (what the verdict line says). Rejected. The live log has
   no misshaped row, and on LS1 the row IS asked, as a repair item, by the CL-788 route.
2. **The gate's oracle scores by item id**, and a CL-788 repair item has a different id. Confirmed by
   the measurement above.
3. **LS1's label is wrong** (rejected). CL-76's cell at 599d6ce reads PROVISIONAL (self-resolved,
   awaiting his confirm), which `QUEUED_CLASSES` still asks. The label was right for the text it
   judged.

By R4 clause (a), **the contradiction between two owners IS the finding**. CL-132's gate says a row the
label set holds must be asked as its own item. CL-788's reader says a row it cannot split is asked as a
repair, by id, inside one item. Neither owner is wrong about its own rule, and the rules contradict on
bytes that only an older register holds.

## Gap (R3)

**Missing:** a gate oracle that knows CL-788's route: a row the shipped reader NAMES as misshaped is
asked, though not under its own id. **Today, in its absence:** the gate reads RED nightly, the
promotion FAILs on it with no owner, and its verdict line claims a misroute that the live log does not
have.

## Classification

**A change to a check.** R3: *"Where the check appears wrong, that is §46.3's repair route or §51's
amendment route, each with its own evidence and its own ruling, and never taken in the same act as a
build."* So this note asks a ruling, **R-CL995-1**. No code in this cluster's builds moved the gate.

## Recommendation (R-CL995-1)

**Option A (recommended).** The L2 score reads the shipped reader's misshaped names. A labelled row
that `_fault_rows` names misshaped on the set's pinned inputs is LISTED as `MISSHAPED-AT-PIN` (asked as
a repair), and never scored hidden or asked. This mirrors CL-460's DRIFTED and UNMEASURED: listed,
never scored.
- Every plant stays RED on its own legs: L1 for seven, and L2's LS2:CL-105 for `quote_read_as_claim`
  (measured above, `asked=1`).
- Only the L2 hidden count on LS1 drops, 1 to 0.
- **Break-test:** a reader that NAMED every row misshaped would hide everything while the gate reads
  GREEN. So the gate must also hold a plant, `misshape_everything`, which names every row misshaped and
  must read RED on L1, where generated rows are well-formed by construction.

**Option B.** A new label set, LS3, at a commit after the register was repaired. This is append-only
and allowed (CL-460), but LS1 still reads RED. Rejected alone.

**Option C.** Leave it RED and add an `accepted_reds` entry naming the LS1 clause. This keeps the gate
honest and unchanged, but the promotion carries a standing red. Acceptable as the interim.

**Not built in this context.** Under the standing rule (a ruling never parks a build), Option A's
provisional build is OWED. It needs its own four-step note, with a pre-registration before the gate
change and a claim on `scripts/mc_cl132_sitting_route.py`. It is carried as STILL OPEN in F35's
hand-off, not dropped. The gate is unchanged and the row stays OPEN.

## Research, graded

| Grade | Source | Finding used |
|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz, Yoo, *The Oracle Problem in Software Testing: A Survey*, IEEE TSE 41(5), 2015 | An oracle encodes the specified behaviour at the time it was written, and goes stale when the specification moves. Its s5.3 is already this gate's basis for append-only label sets (CL-460). **It argues the other way, too:** a changed oracle can hide a real regression, which is why Option A needs the `misshape_everything` plant. |

**Simulation leg:** scripts/mc_cl132_sitting_route.py, re-run at f6fbd2ca with `--run-on 2026-12-04` (RED on L2 LS1:CL-76 alone; the L1 legs and LS2 read 0 / 0 / 0). No new plant: this note asks a ruling and builds nothing.

## Agreement

**Agreement:** the code (the shipped reader asks a misshaped row as a repair, by id) and the vault (CL-788 ruled that route, R-F46-1, provisional) agree, and the live register shows no misroute. The research (a stale oracle) explains the gate. They DISAGREE with the gate's verdict line, which says the shipped reader MISROUTES: on the live log it does not, and on LS1's pinned bytes it asks the row under another id. Which owner yields is R-CL995-1's question.
