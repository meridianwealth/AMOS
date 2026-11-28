# R-CL671 — a ruled convention version keeps the cell's scope, so the creation judge and the forward derive one point

Session A6, worktree wt-A6, 2026-11-12. Cluster F17-CREATION-FEEDBACK-CIRCUIT, row CL-671, handed by amos-assistant on Hussain's word under the tier rule (dated note under addendum 1169). Found by A3 in the CL-663 build (`research/R-CL663-params-provenance.md` §9).

## 1. Route (R4, in order)

The defect claim, with its file and quote. CL-671's row: *"A ruled convention version drops the cell's scope: `family_convention.convention` returns a ruled version's own candidate and grid in place of the book, while the scope injects a cell's params (ticker, leader, symbol) only into the book through `family_scope.apply_grid`"*. The code at `adaptive_apex/research/family_convention.py` `convention`: *"`return Convention(family, int(e["version"]), dict(e["candidate"]), tuple(dict(g) for g in e["grid"]), ...)`"*, which never reads `grids` when an entry exists.

1. **Our own cached data.** `config/family_conventions.yaml` reads `versions: {}`; `data/loop_state/bg_convention_revalidation.jsonl` holds 7 rows (6 QUIET, 1 SHORT), none a proposal. Nothing is wrong TODAY: the step that answers is not "explained", it is "latent".
2. **The failing thing's own docstring.** `convention`: *"`grids` is `run_specifications.GRIDS`, the one copy of the book"*. It says nothing of a cell's scope; `apply_grid`'s docstring says the scope is set on `rs.GRIDS`, which a version never reads. A contradiction between two owners (clause a): the finding.
3. **Provenance and its scope.** The revalidation step skips every F04 family (`scripts/loop_background.py`: *"a family whose candidate is scoped per cell has no one book point to check"*), so the circuit never PROPOSES a version for a scoped family. A version for one can still be written by hand into the record naming a ruling (`load_versions` accepts any `ADD-N`). The skip explains why none is proposed; it places no bound on what a hand-ruled one would do (clause c).
4. **Who consumes the value.** Three cell paths in the creation loop (the judge's sweep grid, the cell's candidate, the cross-rule pool's candidates) and, on the forward side, `averaged_position.derived_params`, which intake compares with the judged params (CL-663).
5. **The store of what happened.** No judged row was ever made on a v2; 97 judged rows sit on four scoped families (`bg_failures.jsonl`: opex_week 56, aux_extreme 22, volume_spike 17, lead_lag 2; newest 2026-11-11).
6. **The ledger.** CL-663's addendum ruled that the forward reads the convention VERSION and scopes it; the creation side was not touched there.
7. External research: §3.

The claim SURVIVES the routing.

## 2. Check what exists

`tools/capability_inventory.py --check` for *scoped convention*, *cell convention* and *convention scope*, run 2026-11-12: no module matches (not proof of absence, so the owners were read). Owners: `family_convention.convention` (versions), `family_scope.cell_params` (the scope, CL-486's one owner), `family_scope.apply_grid` / `scoped_candidate` / `scoped_grid` (the scope applied to the book), `averaged_position.convention_as_of` / `derived_params` (the forward, which already merges the scope into a v2: `return {**dict(conv.candidate), **dict(over or {})}`). Nothing combines version and scope for a CELL on the creation side; that is the gap.

## 3. Sources, graded

| Source | Grade | What it supports |
|---|---|---|
| Breck, Cai, Nielsen, Salib, Sculley, "Data Validation for Machine Learning", SysML 2019 | A | Training-serving skew from *"different code paths used for generation of training and serving data"* (quoted as `family_scope.cell_params` already quotes it). Here the "training" path is the creation judge and the "serving" path is the forward derivation: one function must produce both |
| Sculley et al., "Hidden Technical Debt in Machine Learning Systems", NeurIPS 2015 | A | Configuration debt: configuration should be easy to verify and its effective value visible. **The argument the other way**: an implicit merge of a scope into a ruled version makes the effective configuration differ from the text the ruling wrote (paraphrased, not quoted) |
| This estate's CL-486 build (`family_scope.cell_params` docstring) and CL-663 (`averaged_position.derived_params`) | D, our own record | The scope is a pure function of the cell with ONE owner, read by both paths; the forward already merges it into a v2 |

Decide on A. The Sculley argument is answered in §6 and §9: the merge is done by ONE named function whose result is recorded on the judged row (`candidate`), so the effective configuration is visible, and the scope keys (ticker, leader, series, symbol, interval) name the cell, never a tuning choice a ruling could have meant to set.

## 4. Differential

- **(A) The reader drops the scope.** A version, once ruled, replaces the book wholesale and the scope never reaches it. Evidence for: the shipped path measured on HEAD (§7) judges a planted v2 unscoped on 7 of 9 scoped families while the forward scopes it.
- **(B) The record admits a version it should refuse.** The circuit never proposes a version for a scoped family, so a scoped family's version could be refused at `load_versions`. Evidence against: the ruling bracket is Hussain's (a version names `ADD-N`); refusing a ruling is not engineering's call, and (B) leaves the cross-rule pool's mirror defect (below) untouched.
- **(C) The cross-rule pool's mirror.** `cross_rule_pool` reads an F04 family's candidate with `fs.scoped_candidate`, which reads the PRISTINE BOOK: a ruled v2 would be scoped but ignored. Same mechanism (version and scope combined in two places by two rules), so (A)'s fix must cover it.

Separating evidence: (A) and (C) are both reproduced on HEAD's own path; (B) is a policy choice with no measurement behind it. Chosen: (A), covering (C).

## 5. The gap (R3)

What is missing: ONE function that answers "which convention does THIS CELL judge" — the version in force with the cell's scope merged — read by every cell path.
What the system does today in its absence: the book is scoped by mutating `rs.GRIDS`, and the version reader ignores it; the cross-rule pool reads the scoped book and ignores the version. Each path is right at version 1 only.

What the mechanism does that the check does not require: it makes the creation side's cell convention a function of (family, cell, versions) read from the pristine book, so a scope left on `rs.GRIDS` by an earlier cell can no longer reach a later one through the convention call either (pinned by a twin), and the cross-rule pool reads the version too.

## 6. Classification

Not money, not a venue order, not the universe or compliance, not a §51/§46.3 amendment, not an append-only rewrite, no external send, and **no new number in a decision path**: every change is which dict a path reads. Nothing moves today (`versions: {}`, and at version 1 the new function returns exactly what each path read; twins). Proceed.

## 7. Measured on this tree (derived from data: the live stores and HEAD's code, read-only, 2026-11-12)

On HEAD 84ef6e46's shipped path (`apply_grid` with the cell's scope, then `convention(family, rs.GRIDS, versions)` as the judge calls it), with a planted v2 equal to the book's own candidate and grid on each family, cell ADBE.US:

| family | v1 scoped | v2 judged scoped | judge == forward |
|---|---|---|---|
| aux_trend | yes | yes | yes |
| lead_lag | yes | **no** | **no** |
| aux_extreme | yes | yes | yes |
| volume_spike | yes | **no** | **no** |
| low_vol_rank | yes | **no** | **no** |
| intraday_momentum | yes | **no** | **no** |
| opex_week | yes | **no** | **no** |
| nr7_close | yes | **no** | **no** |
| abnormal_drop | yes | **no** | **no** |

7 of 9 disagree, exactly the seven the row names; the two aux families agree only because their book already carries the series the scope sets. Live exposure today: zero (no version ruled).

## 8. Simulation leg

Not required. No figure, threshold or policy number moves; the change is an equality between two derivations, run as plants and twins in `tests/test_cl671_scoped_convention.py`.

## 9. Break test before adopting

- **Reused holdout / hindsight labels / small N / uncounted trials:** not touched; the judge's doors, pool and trial registration are unchanged. A version's grid is scoped point by point, so the sweep's variant ids (built from the params) name the cell, as v1's always did.
- **Cost differences:** none.
- **A settled ruling it re-opens:** R-CL50-1 (addendum 1075) says a later version exists only in `config/family_conventions.yaml` naming Hussain's ruling; unchanged. CL-663 / R-CL486-1: the forward's derivation is unchanged and is now matched by the creation side.
- **An existing module it duplicates:** none; the new function composes the two owners and copies neither (`cell_params` for the scope, `convention` for the version, the pristine book as `averaged_position.convention_as_of` already reads it).
- **What stays on the book, deliberately:** `cross_rule_pool`'s earlier-looks grid (`fs.scoped_grid(rs, fam, params)`, R-F08-2 limit (i)) measures the effective breadth of the LIBRARY's earlier looks, which were taken on the book's grid; a later version does not change what was looked at, so that read is not repointed. `form_record` is per family with no cell and stays unscoped. The source plant reads the three cell paths by function (`ast`), so it does not flag either.
- **A version that sets a scope key on purpose** (Sculley's point): the cell wins, as it does on the forward. A ruling cannot mean "judge every cell on SPY's volume"; it would be the defect.

## 10. Pre-mortem

Assume this failed in a month. Likely causes: a new cell path added to the loop that calls `_fc_record.convention(family, rs.GRIDS, ...)` again (pinned: a source test refuses that spelling in `scripts/loop_background.py`); or a new scoped family whose scope is not in `cell_params` (CL-486's own ownership, unchanged).

## 11. Results

Built: `family_convention.convention` takes `over` (a cell's scope, merged into the candidate and every grid point of the convention in force; without it the result is unchanged); `family_scope.cell_convention(rs, family, sym, interval, versions)` composes `cell_params` and `convention` over the pristine book; `scripts/loop_background.py` reads it at the judge's grid (`judge_survivor`), the cell's candidate (`run_cell_pipeline`) and every rule's candidate in the cross-rule pool (`cross_rule_pool`).

Plants and twins (`tests/test_cl671_scoped_convention.py`, 33 nodes): on the fix, a planted v2 is judged on the cell for all nine scoped families and equals the forward's `derived_params` for each; with no version every cell reads exactly the scoped book (`scoped_candidate` / `scoped_grid`) and every unscoped family reads `rs.GRIDS` unchanged; a scope left on `rs.GRIDS` by another cell does not reach this one. On HEAD's source the plant reads a bare `_fc_record.convention(` in all three cell functions and `fs.scoped_candidate(` in `cross_rule_pool`. The closure-set figures are in the addendum.

## 12. Reconciliation

The code ran the scope through a mutable global for the book and nowhere for a version; the vault (the CL-663 ruling) intended the forward to read the version with the scope; the research says one code path for both sides. Why they disagreed: an unbuilt intent — CL-663 built the forward half and A3 logged the creation half rather than widening that build.

**Agreement:** the three legs agree that one function must derive a cell's convention for both sides, and the measurement shows the defect on HEAD's own path with zero live exposure. They DISAGREE on one point, carried: Sculley's configuration-debt argument would prefer a ruled version to be applied exactly as written; it is answered by the cell keys never being a tuning choice, and by the effective candidate being recorded on every judged row.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Breck, Cai, Nielsen, Salib, Sculley, "Data Validation for Machine Learning", SysML 2019 (line 27) |
| A | Sculley et al., "Hidden Technical Debt in Machine Learning Systems", NeurIPS 2015 (line 28) |
