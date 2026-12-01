# R-CL1009 — the vault commit route reads the register's schema (F46 / CL-1009)

Session A11, worktree wt-A11, 2026-12-01. Row CL-1009, logged by A4 (vault c9bb98b5, corrected c6039155), joined F46-REGISTER-SHAPE-UNWATCHED by mechanism. Needs a ruling: no.

## 1. Route (R4)

**The claim, with its file and quote.** `tests/test_register_schema_conformance.py`, three nodes red at HEAD 72805209, as reproduced here: `test_every_row_built_today_is_one_line` *"AssertionError: [('CR-DATA-GATE', 134)]"*; `test_the_status_column_is_a_claim_from_a_declared_vocabulary` *"assert 7 <= 1"*; `test_a_built_claim_names_what_verified_it` *"AssertionError: CP-GATE-NORMALISE"*.

- Step 1 (own data): the vault's own history, replayed through the test's checks commit by commit (scratch script over `id_registry._parse_table_site`). Six rows broke on 2026-11-29: cf591cc HC-PERSIST-ASK (DONE), 89cb4f3 CR-TRUSTED-PREFIX (DONE), fe64619 CR-CROSS-ASSET-PANEL (FIXED; this session's own cell), 622fad1 HC-ZERO-TOLERANCE-RAISE (a struck `~~**OPEN` at the cell's start), ba9e597 CR-DATA-GATE (FIXED, and an Item of 134 characters on a row whose Status says BUILT), 7c54757 CP-GATE-NORMALISE (FIXED, and a BUILT claim with Verified by `—`). CR-EVIDENCE-IN-TREE (PARTLY BUILT) predates them all and is the ratchet's one allowed row.
- Step 2 (the failing thing's docstring): the test says the Status carries *"CLAIMS a row may make about itself"* from `STATUS_VOCABULARY`, which has no FIXED and no DONE, and that *"every new row conforms"*.
- Step 4 (consumers): every close whose T selection carries the test (F128 -256 read NOT_CLOSED on T, the three nodes UNKNOWN).
- The step that answered: 1 and 2. **The claim survives:** the cells break the declared schema, and nothing on the write path read it.

## 2. Differential

1. *The writers are wrong* (FIXED and DONE are the fault log's words, carried into the register's Status by habit): the history shows six sessions, three different writers, the same two words. Evidence for.
2. *The vocabulary is wrong* (FIXED and DONE should be claims): the test's docstring defines the column as claims and puts verdicts in `done_index`; widening it is a change to the check, R3 forbids it in a build act, and it is §46.3's route. Not taken.
3. *The route is the gap*: `safe_commit.plan` on the vault proves lines, pins, bytes and control bytes and reads no row against the schema; the test runs only inside suites, a day later, in someone else's close. Evidence: each of the six commits passed the route.

Separating evidence: 1 explains the content, 3 explains why it landed unseen. Both are this row; 2 is not.

## 3. Gap (R3)

**Missing:** a check of the register's declared schema at the moment a register cell is committed. **Today, in its absence:** a breach lands, and is first seen as an UNKNOWN red in an unrelated cluster's close.

**What the mechanism does that the check does not require:** the test ratchets two counts and is green while each stays under its baseline; the guard refuses any NEW offending row (the test's stated intent, "every new row conforms"), refuses a newly mis-shaped row (which the test meets only as an exception), and names the row and the check at the committer's own terminal.

## 4. Classification

Engineering. No money, venue order, universe, compliance, §51 or §46.3 amendment, external send or new number: the vocabulary and the 120-character limit are the test's own (one copy, pinned equal by `test_the_constants_equal_the_schema_tests_own`). The vault cells are written by strike, with the old word kept (S6).

## 5. Pre-mortem

Assume this failed in a month. (a) A writer went around the route (Obsidian, a plain `git commit` in the vault): the guard sees only routed commits; `HC.governance.commit_route` names unrouted ones, and the test still catches the content. (b) Someone needed a non-conforming Status for a governance-owned row: `--allow-register-schema ROW-ID` names it, and the message records it. (c) The test's constants moved and the module's did not: the pin test fails.

## 6. Research, graded

| Grade | Source | What it says, and its scope |
|---|---|---|
| A | Kung & Robinson 1981, "On optimistic methods for concurrency control", ACM TODS 6(2) | Validate a transaction's writes against the invariant at commit, not later; this route already uses it for pins (`commit_guard` docstring). Scope: validation at the write, which is where this check moves. |
| B | Git documentation, githooks(5), pre-commit (sells nothing; the tool's own manual) | A pre-commit check "can be bypassed with the --no-verify option"; a commit-time check only covers commits that go through it. Argues the other way: the route is not a guarantee, so the test stays. |
| E | This estate's census rule (`commit_guard.census_regressions`) | Refuse only what the commit makes worse than HEAD; never an inherited red. Taken as the guard's rule. |

## 7. Reconciliation

Code (the route reads no schema), vault (the schema is ruled in REG-37c and kept by the test) and research (validate at the write; the hook is not a guarantee) agree on where the check goes. They disagree on one thing: the vault's habit says FIXED/DONE, and the ruled schema says no. Why: the fault log's Status vocabulary (FIXED, DONE) differs from the register's, and sessions writing both carry one into the other. The ruled schema stands.

## 8. Own measurement

Measured on this tree: the vault history replay above (derived from data, the vault's own commits of 2026-11-25 to 2026-11-29). After the cell fix (vault 18d91c5a) the live register reads one offender, CR-EVIDENCE-IN-TREE, the baseline, and `tests/test_register_schema_conformance.py` is 7 passed.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1009_register_schema_route.py

No figure, threshold or policy moves (the constants are the test's), so no MC gate. The replay of the six real writes through `register_schema.regressions` stands in: `tests/test_cl1009_register_schema_route.py::test_replay_each_2026_11_29_write_is_refused`, six of six refused.

## 10. Plants and break-test

Plants in `tests/test_cl1009_register_schema_route.py`: three RED plants (a closing word outside the vocabulary; a BUILT row with a long Item and no verifier; a struck word at the start), the allow and mis-shape tests, all five RED on HEAD's `safe_commit.py`; the GREEN twin (the same close in the declared form) and the inherited-breach test green on both. Break-test: no holdout, no labels, no fitting, no trials, no cost; no settled ruling re-opened (the schema is applied as ruled); no module duplicated (`register_shape` reads the table's shape for alarms, not row claims; the test stays the content check).

**Agreement:** code, vault and research agree the check belongs at the write; they disagree only on the closing word, and the ruled schema wins over habit (section 7).

## 11. CL-1014 — the Order column on the same route (2026-12-01)

**Route.** CL-1014 (vault, logged by A2): `tests/test_register_order_is_derived.py` read red, *"I30: Status says settled=True but Order says done=False"*. Step 1 (own data): the drift was MINE. Vault 18d91c5, this note's own cell fix, rewrote I30's DONE as CLOSED. `tools/register.py` `SETTLED_STATUS` holds CLOSED and not DONE, so the row became settled and its Order cell did not follow. amos-assistant regenerated it by hand at a43649ca (40 cells). I60/I61 drifted the same way at a2502085 (2026-11-18). Step 2 (the test's docstring): the column *"must never be fixed by editing the column, which is the stored copy"*; `tools/register_order.py --write` derives it.

**Differential.** (1) The writer forgot `--write`: true each time, and it will recur, because nothing on the route asks. (2) The column should not be stored: that would re-open the ruling that put it in the register (addendum of 2026-10-02, `Order` after `Seq`); not taken. (3) The route is the gap: it reads the schema (CL-1009) but not the derived column.

**Gap.** Nothing on the vault route compares the written Order column with its derivation. `register_schema.order_drift` asks `register_order.plan_write`, the tool's own derivation, never a copy, which Seqs it would rewrite. A Seq drifted in the commit and not at HEAD is refused as `order-derived`. The route REFUSES and does not regenerate, because it lands only bytes the committer reviewed (the CL-302 pin rule). What it does that the check does not require: the test reads the column at suite time, while the guard stops the drift at the write and names the Seqs.

**Classification.** Engineering; no figure, no ruling. **Pre-mortem:** a regenerated column renumbers every live row behind the one that settled (a2502085's replay is refused at L21, L24, X09 and others, not at I60/I61), so a committer may read the refusal as naming the wrong rows. The message says to regenerate, not to edit those cells.

**Simulation leg (planted run):** tests/test_cl1014_register_order_on_route.py

Plant: a settling Status with the Order unregenerated is refused. Twin: the same write after `plan_write` passes. Inherited drift passes. The real writes 18d91c5 (I30) and a2502085 are replayed and refused; both are RED on HEAD's module.

**Agreement:** code (the route ignores the column), vault (the column is derived and never hand-edited) and the tool (`plan_write` is the derivation) agree the check belongs at the write. They disagree only on DONE: the fault log's word is not a settled one, which is why a word fix moved the Order.
