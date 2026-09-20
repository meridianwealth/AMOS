# R-Q1 — why `L.tasks` read empty, and what waits on Hussain that it could not say

*2026-09-20, sixth session. Addendum 21 row F2 (Q1, B-026): a DIAGNOSIS that
became a small build. Research → break-test → MC → build.*

## 1. What exists (measured, not recalled)

**The key's only source was change control.** `l_emitter._tasks()` (docstring:
*"What waits on Hussain's SIGNATURE — not everything open"*) reads
`_cr_counts()` — the charter's `contract/changes/*.md` whose status line is
PROPOSED or SPEC SILENT — and returns `[]` when both are empty. The contract
shape (CR-013) is the closed triple `{do, wy, t}` with
`additionalProperties: false`.

**It was empty when B-026 measured it (2026-09-18) because every CR was
signed.** CR-001 … CR-030 were signed on 2026-09-16 (ledger addendum 263–280,
"CRs signed"); the first new draft, CR-031, was proposed on 2026-09-19. Since
then the key has carried one row — *"Sign or amend N draft CR(s)"* — twelve on
2026-09-20's live emit (seq 7264), thirteen after CR-043. So `L.tasks` was
never *always* empty: it is empty exactly when change control has nothing
awaiting a signature.

**The page's decision queue never reads it anyway.** `adPending()` admits a
task only when it carries `del` / `add` (a real diff — the B-043 / B-044
rule); the emitted triple carries neither, so an emitted task can never
become a "pending decision". The per-CR decisions reach the page through
`L.inbox` (one item per PROPOSED CR with TODAY / IF SIGNED — the same fact in
a per-item shape); `tasks` renders only on the home page's guide card
(`guide()`: *DO THIS NOW · i of N · t*) and its "Then" list. The two keys are
consistent by construction: both derive from `_cr_counts()`.

**What waits on Hussain that neither key could say.** The health estate's
closure chain (`data/health/closure_chain.jsonl`, 394 rows, one per work
order, 393 joinable to `work_orders.jsonl` by `order_id`) carries the
runbook's fix class per order — the v10 master's `runbooks.fix_classes`:
**I input from Hussain (envelope, pin, ruling, sign-off)** · D data · R
re-run / re-rule within existing rules · C code change (Claude Code) · G new
ruling; *"I, D, R resolvable from the page; C and G are the ≤ 20 %"*.
Measured on 2026-09-20: R 229 · G 144 · D 12 · C 8 · **I 1** — and the one
class-I order, `WO-2026-09-09-0003` (finding `F-MECH-CORRECT-Q2.C1`, REVIEW
DEBT: 358 instruments admitted pending review, function screen or
lookthrough owed; AMBER persisted nine run days), is OPEN, severity 5.0, and
has waited eleven days on nobody's list. The work-order rows themselves carry
no `fix_class` and no `owner` (every row None): only the chain says whose it
is.

## 2. The gap, named

`tasks` answered one question — *is a CR unsigned?* — and was silent on the
other record the estate keeps of Hussain's own work: an open order whose
runbook says the fix is his input. In its absence a review-debt order that
the health checker had escalated to class I sat OPEN for eleven days while
the home page's guide card said *"All done. Nothing needs you."*

## 3. Alternatives weighed

1. **Leave the key as the CR line and answer Q1 as prose.** Closes the
   question, leaves the class-I order invisible. **Rejected** — the record
   exists and is joinable; the gap is a wire, not a mystery.
2. **Emit every OPEN work order as a task.** 440 rows, 229 of them re-runs and
   144 new-ruling drafts for Claude Code — the queue would read "yours" over
   the operator's and Claude Code's work. **Rejected** — class I only; D and R
   are page-resolvable acts (the executor's commands), C and G are the
   backend track's. The MC plant is exactly this alternative.
3. **Change the contract shape to carry `src` / `id` / `class`.** Cleaner, but
   `contract/` is read-only and the triple is a closed CR; the source and ids
   travel in the words today. A richer shape is a CR for Hussain
   (recorded, not proposed — the words suffice for one row).
4. **Take the class from the FIRST chain row.** The chain reclassifies
   (the class-I row's own history reads *"RECLASSIFIED R → I"*); the newest
   row per order decides, in ledger order.
5. **Fold closed orders too.** A closed order waits on nobody. OPEN only.

## 4. Proposal (built)

**OneClick `adaptive_apex/reporting/owner_tasks.py`** — `newest_by_order`,
`input_tasks(chain, orders)` → the contract triple for each OPEN order whose
newest chain row is class I (`do`: *Give your input on <order> — <finding>:
<the chain's first evidence line>*; `wy`: the class, the order's state and
the two source files; `t`: *a ruling*); `project(root)`. `_tasks(root)`
composes these beside the CR tasks; `SECTION_SOURCES["tasks"]` names both
stores. Pins +4 (`tests/test_owner_tasks.py`); MC gate
`scripts/mc_owner_tasks.py` (I1 class-I-and-open only, I2 the triple, I3
absent; 300 worlds GREEN; `--plant-any-class` RED in 203 of 300).

**Charter:** no page change — the guide card already renders `L.tasks[GIX]`
as served. Sweep +2 (a planted class-I task renders with its cost word; an
empty list claims nothing). CLAUDE.md pointer row.

## 5. What the mechanism does that no check requires (R3)

An order the health checker escalates to *input from Hussain* reaches the
home page's guide card the next emit, with the finding's own words and a
source to check them against, and leaves it when the order closes or the
chain reclassifies — the guide card can no longer say *nothing needs you*
while the estate's own record says one thing does.

## 6. Recorded, not built

- A richer task shape (`src`, `id`, `class`) — a CR for Hussain; the words
  carry them today.
- `guide()`'s "All done" card carries *"Next check: Friday 17:00."* — a
  literal on the home page, the F13 class (build order addendum 22).
- `gDo()` signs the task's sentence as an input; for a class-I order the
  ruling itself still lands where rulings land (the ledger); the signature is
  a record that it was seen, not the ruling.
- Q1's premise in the register ("always empty") is corrected by this note;
  the guard B-016/B-026 wrote stands.
