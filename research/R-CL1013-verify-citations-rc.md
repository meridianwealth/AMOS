# R-CL1013 — the step-19 citation gate passes what the suite fails (F45 / CL-1013)

Session A10, worktree wt-A10, 2026-12-01. The row was logged by A11 (vault 07e9e998, door lines e2c667f7)
and handed to A10 by amos-assistant: *"take CL-1013 now through /build-method"*. It needs no ruling
(the row's own cell: `eng`, no).

## 1. Route (R4)

**The claim, with its file and quote.** `tools/verify_citations.py` `main` sets its exit code from the
quote verdict alone: `rc = rc or (0 if v.ok else 1)` (the `--number` path) and `if verdict.ok:` then
`return 0` (the newest path). The unresolvable citations are printed by `_show`, `print(f"  CITES FILES
A CLONE CANNOT CARRY: {', '.join(bad)}")`, and never reach the exit code. Meanwhile
`tests/test_addendum_citations_are_quote_verified.py` `test_every_code_path_the_newest_addendum_names_resolves`
asserts `assert not bad, f"addendum {head.number} cites missing files: {bad}"` on the same text.

- Step 1, our own data: reproduced on this tree at e2c667f7. `py -3.14 tools/verify_citations.py
  --number 1465` printed "Addendum 1465 — VERIFIED" and "CITES FILES A CLONE CANNOT CARRY:
  safe_commit.py", with rc 0.
- Step 2, the docstring: `unresolvable_paths` says it is *"Kept separate from `_code_paths`
  deliberately: a citation to a file that does not exist is a defect of its own"*. A defect of its
  own, and the CLI never made it fail.
- Step 4, the consumer: drill step 19 reads "`tools/verify_citations.py` PASS" before the ledger
  commit. The suite node reads the newest addendum in every close.
- **Answered at step 4 by clause (a):** two owners of one check contradict. That contradiction is the
  finding.

## 2. Check what exists (S3, S4)

- `tools/capability_inventory.py --check unresolvable`: no second gate for this.
- `adaptive_apex/governance/citation_check.py` already owns the judgement: `unresolvable_paths` and
  `path_states`, with its `refused` property. The fix reuses them; it adds no new judgement.
- `tests/test_r24_landing_check.py` `test_verify_citations_wires_the_report_without_gating` pins
  `rc = rc or (0 if v.ok else 1)` as present. The fix keeps that line and adds one after it.

## 3. Differential (step 4)

- **G1 (taken): the CLI drops a refused state from its exit code.** `main` alone. Evidence: the
  library already computes `refused`, and the suite node already fails on it.
- **G2: the verdict model is wrong, so `Verdict.ok` should include refused citations.** Rejected,
  for two reasons:
  - The suite keeps the two checks apart on purpose. The node's docstring says *"Kept separate from
    the gate on purpose: if an unresolvable path simply dropped out, a typo would remove the only
    evidence an addendum had"*.
  - `verify(...).ok` has another consumer (`scripts/mc_cl244_release_model.py`), whose meaning would
    move.
- **G3: the suite node is too strict.** For example, AMBIGUOUS should not be refused. Rejected:
  - That is CL-145's settled criterion (`citation_check.py`: *"A bare basename resolves among the
    code roots"*; ambiguity names two files, and a clone reader cannot tell which).
  - Changing the check to fit the build is what R3 forbids.

What separates G1 from G2: whether a second consumer reads `Verdict.ok`. One does, so G1.

## 4. Gap (R3)

**Missing:** a step-19 gate whose verdict equals the suite node's verdict on the same addendum.

**Today, in its absence:** an addendum with a bare or ambiguous `.py` name lands on "PASS". It then
reds `test_every_code_path_the_newest_addendum_names_resolves` in every other session's close, for as
long as it is the newest addendum. That is how F141's close failed on 1465, on 2026-12-01.

**What the mechanism does that the check does not require:**
- it reads the SAME function the suite node reads, so the two cannot drift again;
- it names each refused token with its state and the cure for that state ("write the full path",
  "fix or strike the citation", "cite a tracked file").

The plants only require rc 1.

## 5. Measured on our stores

Measured on this tree (e2c667f7, the live `MILESTONE_LEDGER.md`), with the scratch script
C:/t/a10/m1013.py.

- Of 1403 addenda, 60 passed the quote gate while citing a file a clone cannot carry. Each of them
  would have read PASS at step 19 and failed the suite node while it was newest.
- States of their refused tokens: 89 in all, 23 AMBIGUOUS, 66 MISSING, 0 IGNORED. An old MISSING is
  often a file that moved after the addendum was written. The ledger is a record, so these are not
  corrected here.
- Since addendum 1400, seven: 1404, 1416, 1422, 1442, 1446, 1465, 1466. 1442 is this session's own
  (F149, 2026-11-29). So the escape is not rare: in the last 66 addenda it happened about once in
  ten.
- The newest addendum at the build (`py -3.14 tools/verify_citations.py`, rc 0 after the fix) carries
  none, so today's closes are not red from this cause.

## 6. Classification (step 6)

None of the delegation interval applies:
- no money, venue order, universe or compliance;
- no §51 or §46.3 amendment;
- no append-only rewrite;
- no external send;
- no new number in a decision path.

The criterion is CL-145's, unchanged. Engineering; no ruling (the row: `eng`, no).

## 7. Pre-mortem (step 7)

*Assume this failed in a month. Why?*

- **(a) It refuses correct work.** Example: a new note cited in its own addendum is untracked until
  the commit. It does not: UNTRACKED is not `refused` (`citation_check.py`: *"UNTRACKED is named, not
  refused"*). The gate refuses exactly what the suite node fails, and no more
  (`test_the_gate_and_the_suite_node_agree_on_the_same_text`).
- **(b) `--number` on an OLD addendum now fails on a path that moved after it was written.** True,
  and right for a pre-commit gate. `--audit` stays the report and still exits 0
  (`test_audit_still_asserts_nothing`).
- **(c) A session runs the gate, sees FAIL and commits anyway.** Out of scope. The ledger stage in
  `safe_commit` is the place for a hard stop, and that is a separate row if it is wanted.
- **(d) A future edit splits the two checks again.** Pinned by the agreement test.

## 8. Research (step 8)

Not re-fetched for this row. The quotes below were fetched and quoted verbatim:
- the first three in research/R-F45-citation-artifacts-path.md (F45 / CL-145, 2026-10-08);
- the last two in research/R-CL883-hook-parked-viewer.md (2026-11-20).

| Grade | Source | Verbatim | Scope |
|---|---|---|---|
| A | Klein, Van de Sompel, Sanderson, Shankar et al. 2014, PLOS ONE 9(12):e115253 | "We find one out of five STM articles suffering from reference rot, meaning it is impossible to revisit the web context that surrounds them some time after their publication." | A citation a reader cannot follow is a defect. An ambiguous or missing path is that, for a clone. |
| A | Zittrain, Albert & Lessig 2014, Harvard Law Review Forum 127:176 | Perma.cc exists "to integrate the preservation of cited material with the act of citation" | The check belongs AT the act of citation: here, step 19, before the commit. |
| B | (argues the other way; Google's internal data, from the team that built the tools; sells nothing external) Sadowski, Aftandilian, Eagle, Miller-Cushon & Jaspan 2018, CACM 61(4) | a check should "produce no effective false positives (the analysis should never stop the build for correct code)" | A blocking check must refuse no correct work. That is met by construction: the gate refuses only what the suite already refuses. |
| A | (ICSE 2009) Juergens, Deissenboeck, Hummel, Wagner, "Do code clones matter?" | "inconsistent changes to clones are very frequent" | Two copies of one rule diverge. Here, one rule had two enforcers and only one enforced it. |
| A | (argues the other way, WCRE 2006) Kapser & Godfrey, "'Cloning Considered Harmful' Considered Harmful" | "we have found several situations where code duplication seems to be a reasonable or even beneficial design option." | Copies meant to diverge. A gate and the test of that gate are not meant to. |

**Decided on A, shaped by the B.** Klein and Zittrain place the check at the act of citation.
Sadowski's condition, no false refusals, holds because the refusal set equals the suite's.

## 9. Reconciliation (step 9)

- **Code** (what runs): the CLI's exit code reads the quote gate only.
- **Vault** (what was ruled): drill step 19 says "`tools/verify_citations.py` PASS" before the
  commit. CL-145 made AMBIGUOUS, MISSING and IGNORED refused.
- **Research:** check at the act of citation, and refuse no correct work.

Why code and vault disagree: **an unbuilt intent.** CL-145 built `refused` into the library and the
suite node, and the CLI kept printing it as a report.

## 10. Simulation leg (step 13)

Not applicable: no figure, threshold or policy moves. The refusal set is CL-145's, unchanged.

The input space is enumerable by state:
- SOUND gives rc 0;
- AMBIGUOUS gives rc 1;
- MISSING gives rc 1;
- IGNORED is refused by the same `refused` property, and is covered by `path_states`' own tests;
- UNTRACKED is not refused.

SOUND, AMBIGUOUS and MISSING are planted cases in `tests/test_cl1013_verify_citations_rc.py`, run
through the newest entry point (SOUND and AMBIGUOUS also through `--number`). There is nothing to sample, so there is no Monte Carlo.

**Simulation leg (planted run):** tests/test_cl1013_verify_citations_rc.py

## 11. Contract (step 11)

- **Goes quiet:** no addendum that reads PASS at step 19 reds
  `test_every_code_path_the_newest_addendum_names_resolves`. Due by the first landing after this
  build.
- **Must not move:** `--audit` exits 0. The R-24 legs stay report-only
  (`test_verify_citations_wires_the_report_without_gating`). A sound newest addendum still reads
  PASS. CL-1013 is not a row in `scripts/fix_loop.py` (*"only the checker opens rows"*), so the
  contract is recorded here.

## 12. Build (step 17)

`tools/verify_citations.py`:
- new `_refused_citations(addendum)`, which reads `unresolvable_paths` and names each token with its
  state and cure;
- `--number`: `rc = rc or (1 if _refused_citations(a) else 0)` after the unchanged quote line;
- newest: PASS only if `verdict.ok and not refused`.

## 13. Proof (step 18)

- Plants first: `tests/test_cl1013_verify_citations_rc.py`, 7 tests. On HEAD e2c667f7, 4 failed and
  3 passed (the twins and audit). Every failure was `assert 0 == 1`: rc 0 where 1 is due.
- After the fix: 7 passed. With `tests/test_r24_landing_check.py` and
  `tests/test_addendum_citations_are_quote_verified.py`: 28 collected, 28 passed.
- Live: `--number 1465` now rc 1, "safe_commit.py  AMBIGUOUS: write the full path". The newest
  addendum gives rc 0.

## 14. Break-test (step 14)

- **Reused holdout, hindsight labels, small N, uncounted trials:** no estimate is fitted; not
  applicable.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. CL-145's criterion is kept, and the struck-token rule
  (CL-581) is untouched, because `refused` excludes struck tokens.
- **An existing module it duplicates:** none. It calls `citation_check` and copies no judgement.

**Agreement:** code, vault and research agree that the citation check belongs at the act of citation
and must refuse exactly what the suite refuses. They disagreed only because CL-145's intent stopped
at the library. No leg disagrees with the build.
