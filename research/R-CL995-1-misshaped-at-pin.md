# R-CL995-1 — how the CL-132 gate scores a row the shipped reader asks as a REPAIR (F35, CL-995)

Session A2, worktree wt-A2, 2026-12-04. Base `29d9bce9`.

**Four-step: step 3 of 4**

(Declared, not hidden: the step-4 run is recorded in section 6. R-24 (c) does not admit the gate as a simulation leg, because it is deterministic on two pinned label sets and carries no fixed seed. It is not amended after its run, so this note stays LISTED until a run 2 conforms.)


The route and the cause are in `research/R-CL995-cl132-gate-red.md`. This note runs the four steps for the ruling it asks.

## 1. The question

`scripts/mc_cl132_sitting_route.py` reads RED in every nightly promotion. The cause is its L2 leg on label set
LS1 alone, where CL-76 scores HIDDEN. Since CL-788 (eb369cb2, PROVISIONAL R-F46-1), `rulings._fault_rows` splits
a row with the register's own parser, and a row that does not split to the header's width is asked as ONE item,
`UNREADABLE-fault-log`, whose text names each such row. LS1's pinned bytes (vault 599d6ce) hold CL-76 at 14
cells. The gate scores by item id, so it finds no item `CL-76`.

**The decision:** how the gate scores a labelled row that the shipped reader asks as a repair, by name, rather
than under its own id. It is a change to a CHECK, so it is his (R3). Options:
- **A.** Such a row is listed as `MISSHAPED-AT-PIN`, never scored.
- **B.** A new label set, LS3.
- **C.** An `accepted_reds` entry for the LS1 clause, with the gate unchanged.

## 2. Step 1 — each option broken alone on the stores

Measured at 29d9bce9 on each label set's own pinned inputs (`pinned_sets`), through the shipped reader:

| set | misshaped rows (the reader's own names) | their labels | named in `UNREADABLE-fault-log` |
|---|---|---|---|
| LS1 (vault 599d6ce, ledger to 642) | CL-15, CL-76, CL-77 | none, **queued**, none | all three |
| LS2 (vault a4c5979, ledger to 1031) | none | — | — |

The live log has 1073 rows, and the reader names none of them misshaped.

- **A, broken.** A rule that drops "rows `_fault_rows` names misshaped" from scoring trusts the reader under
  test to say which rows to excuse. A reader that named a row misshaped and then dropped it, with no
  `UNREADABLE-fault-log` item, would hide a queued row while the gate read GREEN. The existing plant
  `unreadable_dropped` drops UNREADABLE-CLASS cells, which is a different path, so it would not catch this.
  **A, as first stated, is breakable.**
- **B, broken.** LS3 at a repaired commit is a recorded act (CL-460 allows it), but LS1 still scores CL-76
  HIDDEN, because sets are append-only and LS1 is never re-labelled. The gate stays RED. It fixes nothing alone.
- **C, broken.** An accepted red for "LS1 CL-76 hidden" quiets the promotion. But the gate's verdict line keeps
  claiming *"shipped reader MISROUTES"*, which is false on the live log. Every future reader of the gate pays
  for that. And `accepted_reds` reads the gate's words, so a REAL LS1 hide of another row would be excused only
  if its clause differed, which is fragile on a one-row set.

**Agreement:** every option breaks alone. A breaks on trusting the reader under test, B on the append-only
labels, and C on a false verdict line.

## 3. Step 2 — graded sources, full text, at each break

| Grade | Source | At which break, and what it says |
|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz, Yoo, *The Oracle Problem in Software Testing: A Survey*, IEEE TSE 41(5), 2015, s5.3 (this gate's own basis for append-only label sets, CL-460) | **B's break.** A labelled oracle judges one input, and grows by adding labelled inputs, D(i+1) = D(i) + delta-D, never by editing old labels. So B cannot repair LS1, as measured. ~~**A's break**: an oracle that defers to the system under test for which outputs to score is a "pseudo-oracle" in name only. Its verdicts are no longer independent of the system.~~ *(struck 2026-12-04, A2: not in the source; see the verbatim quotes below.)* |
| A | Weyuker, *On Testing Non-Testable Programs*, The Computer Journal 25(4), 1982 | ~~**A's break, the other way.** When an exact oracle is unavailable, partial oracles are legitimate if what they leave unscored is stated and bounded. Listing an excused row by name, with a reason, is such a statement.~~ *(struck 2026-12-04, A2: only the abstract was readable; that claim about the body is unverified. Graded on venue only.)* |
| A | Jia & Harman, *An Analysis and Survey of the Development of Mutation Testing*, IEEE TSE 37(5), 2011 | **The repair of A.** A change to a check is honest only if a mutant of the system that the change would excuse is still killed. Here that mutant is a reader that names a row misshaped and asks nothing about it. |
| B | `adaptive_apex/governance/accepted_reds.py` (R-CL474, this estate; practitioner record, nothing sold) | **C's break.** An accepted red is matched on the gate's printed clause. That shaped the judgement that C is fragile on a one-row set, and decides nothing. |

**Agreement:** the A sources agree that B cannot fix LS1 and that A as first stated is not independent. They
DISAGREE on whether a partial oracle is acceptable: Weyuker says yes, if it is stated, and Barr warns about
dependence on the system under test. The refinement in step 3 takes both: the excusal is stated, and it is
bound to an act of the reader that a mutant must reproduce.

**Verbatim, read 2026-12-04** by a research leg from the full text where it could, with locations. Barr et al. and
Jia & Harman are author preprints: their pages are the preprint's, 1 to 31. Weyuker was readable only as an
abstract.

- Barr et al. 2015, s5.1, p.13: *"A pseudo-oracle is an alternative version of the program produced independently, e.g. by a different programming team or written in an entirely different programming language."* This is the INDEPENDENCE that A's break rests on: the reader under test is not an independent version.
- Barr et al. 2015, s2.3, p.5: *"While test oracles cannot, in general, be both sound and complete, we can, nevertheless, define and use partially correct test oracles."* That supports a stated partial oracle (A').
- Barr et al. 2015, s5.3, p.15, **arguing the other way**: *"It rests on the implicit assumption that the previous version can serve as an oracle for existing functionality."* Self-derived oracles are accepted practice, which weakens A's break as a matter of principle. It does not weaken it as measured: the mutants in step 4 are the test.
- Weyuker 1982, abstract-only, NOT USED for any decision here (the fetch tool returned it in fragments): *"A program is non-testable if either an oracle does not exist"*.
- Jia & Harman 2011, s II.B, p.4: *"If the result of running p′ is different from the result of running p for any test case in T, then the mutant p′ is said to be 'killed', otherwise it is said to have 'survived'."* M1 and M2 are such mutants of the reader.

## 4. Step 3 — refine, and the recommendation

**A' (refined A).** In L2, a labelled row is excused from scoring, and LISTED as `MISSHAPED-AT-PIN` with the
item that asked it, only when BOTH of these hold:
1. **the gate's OWN reading** finds the pinned line misshaped: `ln.split(" | ")` does not give the header's 10
   cells. That is an independent oracle, so the reader under test cannot excuse a row by saying so (Barr's
   break).
2. **the shipped reader ASKED it as a repair:** its `UNREADABLE-fault-log` item names the row id. That is the
   reader's act, which a mutant must reproduce (Jia & Harman's test).

Every other labelled row is scored exactly as today. The listing is printed with DRIFTED and UNLABELLED (CL-460's
form, Weyuker's stated partial oracle).

**Two new plants**, each must read RED:
- `name_everything`: the reader names every row misshaped and asks only the one repair item. (1) refuses the
  excusal for every well-formed row, so L1 and both label sets read hidden. This kills A as first stated.
- `misshape_silently`: the reader names a misshaped row and asks NOTHING about it. (2) refuses the excusal, so
  LS1:CL-76 scores HIDDEN.

**Expected on the shipped reader:** LS1 lists CL-15, CL-76 and CL-77 as `MISSHAPED-AT-PIN`. LS1 scores 89 rows,
with hidden 0. LS2 and L1 are unchanged. The 8 existing plants stay RED on their own legs. The gate reads GREEN.

**Recommendation: A'.** B is not taken: LS3 is a separate recorded act, owed whenever the label sets should
cover today's log, and it is not needed for this repair. C is the interim if A' is overturned.

**Break-test of A':**
- a row malformed by the gate's split but well-formed to the reader is scored as today, since (2) fails;
- a reader that both names a row and queues it under its own id loses nothing (scored as today when named
  but also queued: listed, and the asked check passes either way);
- the existing `unreadable_dropped` plant is unaffected (UNREADABLE cells, not misshaped rows).

**Classification:** a change to a check (R3), so it is his. It is built PROVISIONAL under the standing rule (a
ruling never parks a build), with overturn = revert the gate commit.

## 5. Step 4 — pre-registration

Written and committed BEFORE the gate exists. The gate will be `scripts/mc_r_cl995_1_misshape_excusal.py`,
committed alone after this section. It reads the label sets' pinned inputs through
`mc_cl132_sitting_route.pinned_sets` (the vault's own git and the ledger cut), prints to stdout, and writes no
file. It is deterministic: no seed, because the inputs are the two pinned label sets. L1 is not touched by A'.

**Simulation leg:** scripts/mc_r_cl995_1_misshape_excusal.py

**Scorers** (on each set's pinned inputs):
- S, today's `score`;
- A, naive: excuse every row the reader names misshaped;
- A', as step 3.

**Readers:**
- the SHIPPED `rulings._fault_log_items`;
- M1 `name_everything`: one `UNREADABLE-fault-log` item naming every row, nothing else;
- M2 `misshape_silently`: the shipped items with the `UNREADABLE-fault-log` item removed.

**Criteria, fixed now.** GREEN iff all four hold:
- **G1.** SHIPPED under A': LS1 hidden 0 and asked-wrongly 0, listed exactly {CL-15, CL-76, CL-77}. LS2
  identical to S (n 102, hidden 0, asked-wrongly 0).
- **G2.** M1 under A': hidden > 0 on BOTH sets. And M1 under naive A: hidden 0 on LS1. That shows the break A'
  closes, and is recorded either way.
- **G3.** M2 under A': LS1 hidden includes CL-76.
- **G4.** SHIPPED under S: LS1 hidden exactly [CL-76], reproducing today's RED.

Materiality: the decision is binary (a row is excused or scored), so no effect size applies. Any miss of
G1-G4 is RED, and A' is then not built. One run, no re-runs, no amendments.

## 6. Step 4 — results

The gate is `scripts/mc_r_cl995_1_misshape_excusal.py` (da93b901), committed alone after the pre-registration
(72fb9cda). It was compiled, never run, before commit. Run once, output kept verbatim in
`research/f35_runs/mc_r_cl995_1_run.txt`: **RED, on G1 alone.**

- **G1 False.** The shipped reader under A' still hides LS1:CL-76, and nothing is listed. The pre-registered
  independent oracle, the gate's own `ln.split(" | ")`, reads CL-76's pinned line as **10 cells**. Its
  misshape is a BARE `|` with no surrounding spaces, which only the register's own parser
  (`id_registry._cells`, 14 cells) splits. The oracle chosen at step 3 cannot see the defect it was to
  confirm. **That is the finding.**
- **G2 True.** M1 (`name_everything`) under A' hides rows on both sets. The recorded side-check did NOT show
  as expected: naive A under M1 still hides LS1:CL-76 (n 3). M1 builds its names from `_fault_rows`, which
  never yields the misshaped rows, so it cannot name CL-76. The mutant is weaker than intended.
- **G3 True.** M2 (`misshape_silently`) under A' hides LS1:CL-76.
- **G4 True.** S reproduces today's RED: LS1 hidden exactly [CL-76].

**By the pre-registration, A' is NOT built.** Nothing was re-run or amended.

**What a second run would need** (a new pre-registration, never an amendment of this one):
- an independent misshape oracle that counts cells as the register's table grammar does (a `|` outside a code
  span or an escape), written in the gate and not imported from the reader under test;
- an M1 that names rows from the raw lines, not from `_fault_rows`.

Recommendation stands as A' in principle, with the oracle replaced. **Until a run 2 is GREEN, C (an
`accepted_reds` entry for the LS1:CL-76 clause) is the honest interim.** Both are for Hussain to rule
(R-CL995-1). CL-995 stays OPEN.

**Agreement:** the sources (Barr, independence of the oracle) and the measurement agree that the excusal must
rest on an oracle the reader under test does not supply. They DISAGREE with step 3's choice of that oracle,
which the run refuted. Recorded, not smoothed over.

## 7. Step 4 — pre-registration, run 2

**Simulation leg:** scripts/mc_r_cl995_1_run2.py

Written and committed BEFORE its gate, `scripts/mc_r_cl995_1_run2.py`, which is committed alone after this section.
Run 1's gate and record are kept exactly as they are.

**Measured before writing this** (`research/measure_cl995_run2.py`, each label set's pinned fault log):

| label set | rows | GFM table-grammar oracle (split on every pipe not escaped by a backslash) | the gate's own " \| " split |
|---|---|---|---|
| LS1 | 140 | CL-15, CL-76, CL-77 misshaped | none misshaped |
| LS2 | 493 | none | none |

The GFM oracle is written in the gate. It imports nothing from the reader under test.

**Changes from run 1, and only these:**
- (i) A'' replaces A': a labelled row is excused only when the GFM oracle finds it at a width other than 10 AND the
  shipped reader's `UNREADABLE-fault-log` item names it.
- (ii) M1 (`name_everything`) names every row id read from the RAW lines, including misshaped ones, not from
  `_fault_rows`.
- (iii) R24 declares fixed seed 995, unused, because nothing is sampled.

**Criteria, fixed now.** GREEN iff all four hold:
- **G1.** SHIPPED under A'': LS1 hidden 0 and asked-wrongly 0, listed exactly {CL-15, CL-76, CL-77}; LS2 identical
  to S.
- **G2.** M1 under A'' hides rows on BOTH sets. M1 under naive A hides nothing on LS1, the break A'' closes. This
  side condition is now part of G2.
- **G3.** M2 (`misshape_silently`) under A'': LS1 hidden includes CL-76.
- **G4.** SHIPPED under S: LS1 hidden exactly [CL-76].

One run, no re-runs, no amendments. On any miss, A'' is not built.

## 8. Step 4 — results, run 2

The gate is `scripts/mc_r_cl995_1_run2.py` (c292bf8e), committed alone after the run-2 pre-registration
(9419a383). It was compiled, never run, before commit. Run once, with the output kept verbatim in
`research/f35_runs/mc_r_cl995_1_run2.txt`: **GREEN**.

| criterion | result |
|---|---|
| G1 | True: SHIPPED under A'' scores LS1 at n 89, hidden 0, asked-wrongly 0, listed CL-15, CL-76, CL-77; LS2 is identical to S |
| G2 | True: M1 under A'' hides rows on both sets, while naive A under M1 excuses every row and hides nothing (LS1 n 0). That is the break A'' closes |
| G3 | True: M2 under A'' still hides LS1:CL-76 |
| G4 | True: S reproduces today's RED on LS1:CL-76 |

Nothing was re-run or amended. **A'' is adopted as the build, PROVISIONAL**, pending Hussain's ruling on
R-CL995-1. It goes in `scripts/mc_cl132_sitting_route.py`'s L2 score:
- the GFM oracle and the reader's named repair item together excuse a row, listed as `MISSHAPED-AT-PIN`;
- the plants `name_everything` and `misshape_silently` are added, each of which must read RED.

Overturn = revert that commit.

**Agreement:** the measurement (`research/measure_cl995_run2.py`), the sources (an independent oracle; a mutant must
be killed) and the run agree. The GFM oracle finds exactly the rows the reader names, and the two mutants are killed.
Run 1's disagreement (the " | " split could not see a bare pipe) is resolved by the oracle choice, not by moving the
criteria.

*Dated note, 2026-12-11 (session A2, F35 / CL-1151):* run 1's gate, `scripts/mc_r_cl995_1_misshape_excusal.py`, read RED
on G1 on every close that selected it, with no row naming it, because its RED is its own recorded result (section 6).
CL-995 is FIXED in addendum 1646, so under R-CL958-1 (RATIFIED in 1542 item 16) the gate is now a class entry in
`adaptive_apex/governance/accepted_reds.py`. Its clauses are exactly {G1}, read from `research/f35_runs/mc_r_cl995_1_run.txt` by the
reader `rcl995_1_print`. Today's run (`research/f35_runs/rescore2/mc_r_cl995_1_misshape_excusal.txt`) reads {G1}.
Any other red clause still fails and names itself (`tests/test_cl1150_1152_gate_records.py`).
