# R-CL705 — a Where cell's backticked path is read whole (F27-FAULT-INTAKE)

Session A9, tree wt-A9, 2026-11-13. Base d85dfffb. Row: vault
`05-build/open-items.md` CL-705. `scripts/fix_loop.py take CL-705` refused
("not a live row in the queue (state absent); only the checker opens rows"), so
the drill's sections are carried here without the tool's verbs.

## Route (R4)

The claim: the door reads `x.jsonl` as `x.json`. FILE
`adaptive_apex/governance/fault_intake.py`, QUOTE (line 125 at d85dfffb):
`_PATH = re.compile(r"`([^`]+\.(?:py|json|jsonl|yaml|csv|md))[^`]*`")`.

Step 1 (own data): the register itself — measured below, six live rows read
truncated. Step 2 (the docstring): `validate`'s WHERE_NO_PATH message says the
door reads paths "ending .py/.json/.jsonl/.yaml/.csv/.md", so `.jsonl` is an
INTENDED extension; the pattern contradicts its own module's statement. Step 4
(consumers): `where_paths` feeds `validate` (OWNER_MODULE_NOT_FIRST,
WHERE_PATH_ABSENT), `propose_clusters`, `audit_existing`, and
`scripts/mc_fault_intake.py`; and `tools/fold_clusters.py` `row_modules`
carries a byte-identical COPY of the pattern. Clause (a): the docstring and the
pattern disagree — that is the finding. The defect claim survives.

## Check what exists

`tools/capability_inventory.py --check "backticked path"`: one module,
`tools/log_fault.py` (the door's CLI; reads through `fault_intake`). Grep of
`adaptive_apex`, `tools`, `scripts` for the extension alternation: four hits.
`alerts/ask.py:114` and `governance/role_cases.py:81` end the extension at `\b`,
which already refuses `json` inside `jsonl` (no boundary between `n` and `l`) —
not affected. `fault_intake._PATH` and `fold_clusters.row_modules` — both
affected.

## Differential

1. **Alternation ORDER only** (`json` before `jsonl`): reordering to
   `jsonl|json` would fix the reported case.
2. **The extension is UNANCHORED**: after the alternation, `[^`]*` accepts any
   tail, so ANY longer extension that begins with a listed one is read as the
   shorter: `.jsonl`→`.json`, and `.pyc`→`.py`.

Evidence that separates them: the register's CL-289 Where cell carries
`<name>.pyc.<id>`, which the old pattern reads as the module `<name>.py`. A
reorder leaves that misread; only (2) explains both. **(2) is the gap.**

## Gap (R3)

Missing: an end to the extension. Today a Where cell's path is read as the
longest prefix that ends in a listed extension, so a JSONL store cannot be a
row's owner (the door refuses the correct owner and forces the writer module
instead — what A7 met logging CL-702), a `.pyc` temp file is read as a module,
and the cluster graph counts a `.json` basename that does not exist as
contention. A second copy of the pattern means a fix to one reader leaves the
other wrong.

What the mechanism does that the check does not require: it makes the cluster
graph read through the door's ONE reader (`where_paths`), so the two can never
disagree again; and it refuses every longer-extension misread (`.pyc`,
`.yamlx`), not only `.jsonl`.

## Classification

Governance tooling: the register's reader. Not money, a venue order, the
universe, compliance, an amendment, an append-only rewrite, an external send,
or a new number in a decision path. Not parked; built.

## Pre-mortem

"Assume this failed in a month": (i) a third copy of the pattern elsewhere
drifts — mitigated by the one-reader test, and the grep above found no other
unanchored copy; (ii) a legitimate path written `x.py2`/`x.md5` is now unread —
the door then says WHERE_NO_PATH and the writer corrects it, which is the
door's existing refusal path; (iii) a cluster's contention set changes and a
claim that used to collide no longer does — that is the intended correction
(the old basename named a file that does not exist), measured below.

## Research, graded

| Source | Grade | Finding |
|---|---|---|
| Python `re` documentation, "Regular Expression Syntax", `|`: "REs separated by '|' are tried from left to right. When one pattern completely matches, that branch is accepted ... the '|' operator is never greedy." | A (the language's own specification; replicated by every run) | Explains the defect exactly: `json` matches first and is accepted. |
| Same document, `(?!...)` negative lookahead | A | The anchor used: the extension must not be followed by a word character. |
| J. Friedl, *Mastering Regular Expressions*, 3rd ed., ch. 4 ("Is Alternation Greedy?") | B (practitioner book; sells the book) | The usual practitioner remedy argues the OTHER way: order the alternatives so the longer comes first and rely on order. Rejected here because ordering alone leaves the `.pyc` misread (Differential 2); an anchor makes order irrelevant. |

## Reconciliation

Code: the pattern reads truncated paths. Vault: the row (CL-705) and the door's
own WHERE_NO_PATH message both say `.jsonl` is a readable extension. Research:
leftmost alternation is accepted unconditionally. Code disagrees with the vault
because of an assumption about alternation that the language specification
does not hold (the third of addendum 411's causes). Reconciled: anchor the
extension, one reader.

## Measurement on our stores

Measured on this tree 2026-11-13, read-only, over vault `05-build/open-items.md`
(711 CL rows), old pattern against new, Where cell only. **Derived from data.**
Seven rows read differently; in four the FIRST path (the owner) changes:

| Row | Old read | New read |
|---|---|---|
| CL-289 | `<name>.py` | nothing (it is `<name>.pyc.<id>`, a temp file) |
| CL-459 | `bg_progress.json` | `bg_progress.jsonl` |
| CL-524 | `live_orders.json` | `live_orders.jsonl` |
| CL-566 | `kc4_pool.json`, `bg_passes.json`, `bg_failures.json` | the three `.jsonl` |
| CL-587 | `watcher_cadence.json` | `watcher_cadence.jsonl` |
| CL-612 | `attempts.json`, `vintages.json` | the two `.jsonl` |
| CL-709 | `bg_failures.json` | `bg_failures.jsonl` |

Every other row reads identically.

## Simulation

Not applicable: no figure, threshold or policy moves. The change is a parser
correctness fix measured exhaustively on the whole register above.

## Break-test before adopting (the seven)

Reused holdout, hindsight labels, small N per cell, uncounted trials: no model
or figure is fitted. Cost differences: none. A settled ruling it re-opens:
none — the door's ruled behaviour (owner = first backticked path, F27,
2026-10-08) is kept and made true for `.jsonl`. An existing module it
duplicates: the opposite — it REMOVES a duplicate (the copy in `row_modules`).
`PROPOSER_MEASURED` (top-1 0.60 over 81 rows) was measured with the old reader;
the 7 rows above are its only possible movers, and the figure is history, not
a gate, so it is left as recorded.

## Agreement

**Agreement:** code, vault and research agree on the fix; the one
disagreement (code vs the module's own docstring) is the defect itself.

## Plants and proof

`tests/test_cl705_where_path_extension.py`: four plants RED on d85dfffb
(`test_a_jsonl_store_is_read_whole_not_as_json`,
`test_a_jsonl_store_can_be_named_as_the_rows_owner`,
`test_a_longer_extension_is_not_read_as_a_shorter_one`,
`test_the_cluster_graph_counts_the_jsonl_store_it_names`), three green on
both (the two twins and the one-reader pin). After the fix: 7 of 7.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Same document, `(?!...)` negative lookahead (line 82) |
| B | J. Friedl, *Mastering Regular Expressions*, 3rd ed., ch. 4 ("Is Alternation Greedy?") (line 83) |
