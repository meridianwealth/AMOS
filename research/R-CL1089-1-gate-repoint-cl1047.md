# R-CL1089-1 — re-point mc_cl406 I4 and mc_cl413 S7 to CL-1047's verified row tokens (§46.3 repair; F203 / CL-1089)

Session A2, worktree wt-A2, 2026-12-05. CL-1089 was handed to A2 by amos-assistant (inherited from F203; A5
bisected both reds to 934635d0, whose parent 4e01f529 is GREEN). The route and the decision, reported to the
assistant before this note: the gates' pinned expectations are stale against a DELIBERATE change, not a reader
regression.

**Four-step: step 1 of 4**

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
