# R-CL1089-1 — re-point mc_cl406 I4 and mc_cl413 S7 to CL-1047's verified row tokens (§46.3 repair; F203 / CL-1089)

Session A2, worktree wt-A2, 2026-12-05. CL-1089 was handed to A2 by amos-assistant (inherited from F203; A5
bisected both reds to 934635d0, whose parent 4e01f529 is GREEN). The route and the decision, reported to the
assistant before this note: the gates' pinned expectations are stale against a DELIBERATE change, not a reader
regression.


## 1. The question

934635d0 (CL-1047, session A2, 2026-12-03) changed `adaptive_apex/governance/adopt_authority.py` `_ruled_ids`:
*"the rows a kept sentence names (`CL-N`) are ruled ids in their own right"*. This is pinned by CL-1047's plants
(`tests/test_cl1047_ruled_ids.py`). Two gates pin the adopt index on a FROZEN ledger and went RED:
- `scripts/mc_cl406_adopt_negation.py` I4: *"the committed ledger's ruled index is identical under D0 and D1"*,
  except `RATIFIED_DELTA` (re-pointed 2026-10-28, R-CL413-1, ruled in ledger addendum 957);
- `scripts/mc_cl413_partial_scope.py` S7: *"addenda gain 619 620 622 623 820"*.

**The decision**, a change to a check (§46.3), so his. Options:
- **A.** Re-point I4's `RATIFIED_DELTA` and S7's expected gains to add CL-1047's verified row tokens, by list.
- **B.** Revert CL-1047's bare row tokens, emitting only ruling ids, with the gates unchanged.
- **C.** An `accepted_reds` entry for each gate's clause, with the gates unchanged.
- **D.** Re-point I4 to a RULE: every gained token must be a whole ruling the sitting's `ruled_rows` also reads.

## 2. Step 1 — each option broken alone on the stores

Measured at c038f925 with `research/measure_cl1089_tokens.py`, plus the gate's own record (re-run 2026-12-05).

**On mc_cl406's frozen ledger (6f199556):**
- `ids_only_D1` holds the ratified R-CL-15 and R-ECON-1 plus **53** bare CL row tokens;
- `ids_only_D0` = [], `ids_moved` = [], and `lost_count` 0.

**Of the 53**, 52 match `ruling_record.ruled_rows` at the same addendum. The 53rd, **CL-314 at 792**
(*"CL-314 RULED by Hussain, option (a), "okay fix accepted. apply and have the engineer break test it once
done.""*), is a real ruling in PLAIN quotes. `adopt_authority`'s long-standing plain-quote fallback (`_quote`)
binds it, and `ruled_rows` refuses it (CL-382). That divergence between the two readers predates CL-1047 and is
stated here, not repaired.

- **A, broken?** A list re-point is exact, and it must be re-done each time the reader legitimately gains, which
  is the cost CL-460's append-only label sets also carry. Not broken on the record: each of the 53 is verified
  above.
- **B, broken.** It breaks CL-1047's own plants (CL-790, CL-881 and CL-958 resolve to their ratifying line), and
  1542's eighteen ratified rows stop resolving. That is the defect CL-1047 fixed. It re-opens a fixed defect.
- **C, broken.** Both gates stay RED in every promotion, and F100's close stays blocked. An accepted red on I4
  would also excuse a FUTURE wrong gain whose clause reads the same.
- **D, broken.** CL-314 is a true ruling that `ruled_rows` refuses, so the rule would read RED on a correct gain.
  A rule plus an exception list is A in disguise.

**Agreement:** B and C break on the record. D breaks on CL-314. A survives, at the cost of a list.

## 3. Step 2 — graded sources, full text, at each break

Read in full on 2026-12-04 by a research leg, author preprints, pages being the preprint's (the same reading as
R-CL995-1 step 2):

| Grade | Source | At which break |
|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz, Yoo, *The Oracle Problem in Software Testing: A Survey*, IEEE TSE 41(5), 2015, read at https://web.eecs.umich.edu/~weimerw/2018-481/readings/testoracles.pdf | A and D: a re-pointed oracle is a partial oracle, stated |
| A | Jia & Harman, *An Analysis and Survey of the Development of Mutation Testing*, IEEE TSE 37(5), 2011, read at https://web.eecs.umich.edu/~weimerw/2020-481F/readings/mutation-testing.pdf | A: the re-pointed gate must still kill a wrong gain |

- Barr et al. 2015, s2.3, p.5: *"While test oracles cannot, in general, be both sound and complete, we can, nevertheless, define and use partially correct test oracles."* For A: a list re-point keeps I4 a sound oracle for every token NOT on the list. Any other gain is still RED.
- Barr et al. 2015, s5.3, p.15, **arguing the other way**: *"It rests on the implicit assumption that the previous version can serve as an oracle for existing functionality."* I4 IS that assumption (D0 as the oracle for D1). It is legitimate only while D1 is meant to agree with D0, and CL-1047 deliberately does not. So I4 must be re-pointed or it tests nothing true.
- Jia & Harman 2011, s II.B, p.4: *"If the result of running p′ is different from the result of running p for any test case in T, then the mutant p′ is said to be 'killed', otherwise it is said to have 'survived'."* For A's break-test: a mutant reader that gains ONE unverified token must still be killed by the re-pointed I4.

**Agreement:** the sources agree that a previous-version oracle must be re-pointed when the version deliberately
changes (Barr, s5.3), and that the re-pointed check must still kill a wrong change (Jia & Harman). That is A, with
a mutant in step 4.

## 4. Step 3 — refine, and the recommendation

**A, recommended, by list.** Two re-points, each a check's expectation moved by §46.3 with this note's evidence:

1. **mc_cl406 `RATIFIED_DELTA`.** `ids_only_D1` gains CL-1047's 53 row tokens (listed in section 5), each verified
   in step 1: 52 by `ruled_rows` at the same addendum, and CL-314 by reading 792. `addenda_changed` becomes the 61
   addenda the gate now measures. `ids_only_D0` and `ids_moved` stay empty: nothing is lost or moved.
2. **mc_cl413 S7.** Its adopt delta is a different comparison: CL-413's pre-fold module against the shipped
   reader, on 413's own frozen ledger. Re-run 2026-12-05, it measures:
   - gained ids: CL-02, CL-03, CL-26, R-CL-15, R-ECON-1;
   - changed: CL-335;
   - addenda gained: 619, 620, 622, 623, 820 (unchanged).

   The CL gains and the CL-335 move are **exactly** what S6 already ratifies for the sitting's `ruled_rows`
   (*"gains CL-26, CL-02, CL-03 and moves CL-335"*). After CL-1047, the adopt reader agrees with the sitting. S7
   is re-pointed to *"gains exactly the labelled R ids not already held, plus the CL rows S6 gains; changes only
   the CL row S6 moves; addenda gain 619 620 622 623 820"*. The re-point is BOUND to S6's own delta, not a
   second list.

**Stated, not repaired:** CL-314. The adopt reader binds a plain-quoted ruling, and `ruled_rows` refuses it
(CL-382). That divergence between the two readers predates CL-1047 and is its own question.

**What A does that the RED does not require.** It keeps both gates killing a WRONG gain. Any token outside the
list, any loss and any move are still RED, and S7 is tied to S6's sitting delta, so the adopt reader cannot drift
from the sitting unseen.

**Break-test, to pre-register:**
- a mutant reader that gains ONE unverified token reads RED under the re-pointed I4;
- a mutant whose adopt gains a CL row S6 does not gain reads RED under the re-pointed S7;
- every listed token is re-verified in the run.

**Recommendation: A.** It is built PROVISIONAL only on Hussain's word (a check change). The record says:
*"Where the check appears wrong, that is §46.3's repair route ... each with its own evidence and its own ruling,
and never taken in the same act as a build."* Overturn = revert the gate commit. F100's close waits on it.

## 5. Step 4 — pre-registration

**Simulation leg:** scripts/mc_r_cl1089_1_repoint.py

Written and committed BEFORE its gate, `scripts/mc_r_cl1089_1_repoint.py`, which is committed alone after this
section. The gate reads the two gates' frozen inputs through their own functions (`mc_cl406_adopt_negation.load_head`
and `arm_ledger`, `mc_cl413_partial_scope.run`). It changes neither gate, prints to stdout and writes nothing. R24
seed 1089 is fixed and passed to mc_cl413's synthetic leg, whose worlds are counted apart and not scored here.

**The re-pointed expectations, fixed now:**
- `TOKENS53` = ["CL-01", "CL-02", "CL-03", "CL-105", "CL-131", "CL-140", "CL-143", "CL-244", "CL-253", "CL-254", "CL-26", "CL-265", "CL-266", "CL-267", "CL-268", "CL-270", "CL-273", "CL-279", "CL-282", "CL-284", "CL-298", "CL-301", "CL-308", "CL-310", "CL-314", "CL-317", "CL-318", "CL-320", "CL-322", "CL-326", "CL-328", "CL-330", "CL-334", "CL-335", "CL-341", "CL-342", "CL-343", "CL-346", "CL-347", "CL-364", "CL-367", "CL-368", "CL-380", "CL-381", "CL-382", "CL-384", "CL-398", "CL-402", "CL-403", "CL-45", "CL-51", "CL-65", "CL-72"]
- `ADDENDA61` = [619, 620, 621, 622, 623, 624, 633, 642, 643, 718, 723, 724, 728, 729, 734, 737, 751, 759, 765, 767, 768, 779, 783, 792, 799, 807, 808, 809, 810, 813, 814, 815, 816, 819, 820, 821, 822, 830, 831, 834, 837, 838, 839, 841, 845, 851, 852, 854, 863, 864, 868, 870, 873, 874, 876, 882, 884, 886, 914, 920, 922]

**Criteria.** GREEN iff all four hold:
- **K1.** mc_cl406's ledger leg (D0 at PRE_FOLD against the shipped D1) equals exactly
  {ids_only_D0: [], ids_only_D1: ["R-CL-15", "R-ECON-1"] + TOKENS53, ids_moved: [], addenda_changed: ADDENDA61}.
- **K2, mutant.** The same leg with D1's `ruled_index` wrapped to add ONE unverified token (`CL-99999`, at addendum
  792) does NOT equal K1's expectation.
- **K3.** Every token in TOKENS53 except CL-314 is in `ruling_record.ruled_rows` (frozen ledger) at the same
  addendum as the adopt index. CL-314 resolves to 792, and its 792 segment carries his plain-quoted words
  ("okay fix accepted").
- **K4.** mc_cl413's run, at seed 1089:
  - adopt gains exactly (the labelled R ids not already held) ∪ (S6's sitting gains);
  - adopt changes exactly S6's sitting moves;
  - addenda gain is [619, 620, 622, 623, 820];
  - S6's sitting gains and moves are ["CL-02", "CL-03", "CL-26"] and ["CL-335"].

One run, no re-runs, no amendments. On any miss, A is not built.

## 6. Step 4 — results

The gate is `scripts/mc_r_cl1089_1_repoint.py` (1fb80af8), committed alone after the pre-registration (aedf72fa).
It was compiled, never run, before commit. Run once, with the output kept verbatim in
`research/f35_runs/mc_r_cl1089_1_run.txt`: **GREEN**.

| criterion | result |
|---|---|
| K1 | True: mc_cl406's ledger leg equals the re-pointed delta exactly (ids_only_D0 0, ids_only_D1 55 = 2 ratified + 53, ids_moved 0, addenda_changed 61) |
| K2 | True: a mutant gaining one unverified token (CL-99999) does not match, so the re-pointed I4 still kills a wrong gain |
| K3 | True: 52 tokens match `ruled_rows` at their addendum; CL-314 resolves to 792 on his plain-quoted words |
| K4 | True: mc_cl413's adopt gains CL-02, CL-03, CL-26, R-CL-15 and R-ECON-1 and changes CL-335. That equals the labelled R ids not already held (R-CL-15, R-ECON-1) plus S6's sitting gains (CL-02, CL-03, CL-26), and S6's move (CL-335). Addenda gain 619, 620, 622, 623, 820 |

Nothing was re-run or amended. **A is recommended to Hussain as R-CL1089-1.** The gate edits (re-pointed
`RATIFIED_DELTA` in `scripts/mc_cl406_adopt_negation.py`; S7 bound to S6 in `scripts/mc_cl413_partial_scope.py`)
are built only on his word, with this note as the evidence. That is §46.3, never in the same act as a build.

**Agreement:** step 1's measurement, the sources (re-point a previous-version oracle when the version deliberately
changes, and keep killing wrong changes) and the run agree. The one divergence, CL-314's plain quote, is the two
readers' older difference, stated in step 3 and not moved here.
