# R-CL472 — a store basename shared by two records, and a reader that could not tell them apart

Session adaptive-apex-oneclick-prod-2f, 2026-11-03. Cluster F104-NO-BACKUP,
row CL-472 (K10, Needs a ruling: no). Gate: `scripts/mc_cl472_store_name_resolution.py`.

## 1. The fault, re-verified (station 1)

The row says the backup record and the executor's runs ledger share the
basename runs.jsonl, so the loop-stage reader lists the executor projection's
bare runs.jsonl as ambiguous and the live loop-stage test fails.

Re-verified 2026-11-03 against the tree at HEAD d481aa8c. This is measured,
not recalled: `loop_stages.derive` on the live tree returns, for the tester
loop only, `adaptive_apex/reporting/runs_projection.py: runs.jsonl ->
['data/governance/backup/runs.jsonl', 'data/runs/runs.jsonl']`. The creation
and fabric loops read no ambiguity. The two names come from
`adaptive_apex/governance/backup.py` `RECORD_REL` and from
`adaptive_apex/reporting/runs_projection.py` `RUNS_BASENAME`. The projection
builds its directory as `os.path.join(root, "data", RUNS_DIRNAME)`. Because
`RUNS_DIRNAME` is a name and not a literal, the parser read the chain as
"data" alone, which names no directory, so the bare runs.jsonl had nothing to
resolve against.

## 2. Gap (R3, named before the build)

**What is missing.** The parser behind the loop-stage reader reads only
LITERAL path parts. Every module that names its directory through a module
constant is invisible to it. The estate's own convention is a module constant
such as `RUNS_DIRNAME`, `SNAPSHOT_BASENAME` or `REPORT_BASENAME`, so this is
the common idiom. The executor projection is just the first case to collide.

**What the system does today in its absence.** A second record reusing a
basename makes the reader drop the name into `ambiguous`, which no receipt
grades and no line prints. The only signal is a live test, which fails on
live state rather than on code.

**What the mechanism does that the check does not require.** The live test
needs only `ambiguous == []` today. The build goes further in five ways:

1. It folds every once-bound module string constant into path chains, for
   every store and every module, not only runs.jsonl.
2. It matches by whole path component: "data/reruns" no longer ends with
   "runs".
3. It treats a one-part join such as `os.path.join(d, NAME)` as a bare name,
   so it is neither matched to every store of that name nor dropped.
4. It breaks a chain at an unknown middle part instead of splicing its
   neighbours.
5. It resolves a chain only when exactly one store matches it.

It also names any remaining ambiguity on every DOUBLE_LOOP receipt's inputs
note and on the report line. The receipt colour is unchanged, so this is not
a new detector.

## 3. Sources, graded (station 5)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Wegman, M. N. and Zadeck, F. K., "Constant propagation with conditional branches", ACM TOPLAS 13(2), 1991, pp. 181-210 | Constant propagation is sound when a value's definitions reach the use, and is computed over the def-use graph | The build uses only the trivial single-definition case: a name bound ONCE in the whole module to a string literal. That needs no flow analysis. Any second binding disqualifies the name. |
| A | Kildall, G. A., "A unified approach to global program optimization", POPL 1973 | The lattice framework under constant propagation: a value with more than one reaching definition is "not a constant" (bottom) | A rebound name is bottom: it is left unknown, never guessed. |
| A | Salis, V. et al., "PyCG: Practical Call Graph Generation in Python", ICSE 2021, pp. 1646-1657, DOI 10.1109/ICSE43902.2021.00146 | Static name resolution for Python by assignment relations reaches about 99.2% precision but about 69.9% recall on the authors' benchmarks | It ARGUES THE OTHER WAY. Static resolution of Python names is incomplete by a large margin even in a dedicated tool, so a reader built on it must report what it cannot resolve rather than imply completeness. This shaped the decision to keep `ambiguous` and to surface it. |
| A | Livshits, B. et al., "In defense of soundiness: a manifesto", CACM 58(2), 2015, pp. 44-46, DOI 10.1145/2644805 | Practical whole-program analyses are knowingly unsound. The honest course is to state which constructs are not handled. | The handled constructs are stated in `path_literals`' docstring. Calls, f-strings, cross-module attributes and rebound names are unknown and declared as such. |

The secondary listings for PyCG's figures were checked on 2026-11-03 against
the ICSE 2021 programme page and the authors' PDF listing (spinellis.gr). The
figures are the abstract's averages. No per-project figure is relied on.

## 4. Differential

Four explanations were weighed for "the reader lists runs.jsonl as
ambiguous":

- (a) The backup record should not be named runs.jsonl. Renaming it is
  possible, but it moves a live store the ruled F104 build writes and
  `WATCH.backup` reads (`adaptive_apex/health/watcher.py` reads
  `RECORD_REL`). It also fixes this one name and leaves the reader blind to
  the next reuse.
- (b) The projection should spell its directory as a literal. That edits a
  module to suit a checker: the check accommodated, not the gap closed (R3).
- (c) The reader cannot see constant-named directories. **This is the
  cause.** It is confirmed by measurement in section 7: folding the
  constants resolves the name and changes no other attribution.
- (d) The live state changed, not the code. True as a trigger: the record
  was first written on 2026-10-28. It is not the cause, because the reader
  was already blind to the idiom.

## 5. Pre-mortem

How could this build be wrong?

- **Folding a name that is not constant would invent a directory.** It is
  guarded by the single-binding rule, which counts parameters, aliases,
  for and with targets, global and nonlocal, and every Store context.
  Plant P1 folds every top-level name and reads RED with 286 wrong worlds.
- **Making the reader stricter could lose an attribution the live nightly
  relies on.** It is guarded by gate invariants V5 and V7, which compare
  against the pre-fold parser on the live tree: zero lost.
- **The parser has a second consumer.** `adaptive_apex/health/component_implementation.py`
  `_names_store` uses it, and a resolver-only gate could not see that
  consumer. Gate AMENDMENT 2 adds V6 and V7. The effect, measured, is two
  links GAINED and none lost: `fix_loop.py` and `fix_judgement.py` read
  `data/health/harness_ledger.jsonl` by `os.path.join(health_root,
  "harness_ledger.jsonl")`, and the pre-fold parser counted neither.

## 6. Simulation and the gate's own amendments

`scripts/mc_cl472_store_name_resolution.py` runs 2,000 simulated worlds
(seed 472) over seven idioms, comparing the shipped resolver with the
pre-fold one pinned at b2eace58. The pre-registration is in its docstring.
The amendments, each made after a run and before GREEN, with its reason:

- **Run 1, RED, a finding about the resolver.** V1 read 30 WRONG, all in I7.
  A chain such as "x/runs.jsonl" that matches two stores was attributed to
  BOTH, so the pre-fold resolver silently over-attributed. Fixed in the
  resolver, not the gate: a chain resolves only on a unique match.
- **AMENDMENT 1, about the gate's own worlds.** I7's generator labelled a
  depth-1 target data/LEAF as the truth for a module naming
  data/<unknown>/LEAF, which was a mislabelled world. The target is now
  deepened. This accounts for V4's 7 worlds, which were in fact the
  pre-fold resolver being right for the wrong reason. No invariant was
  loosened.
- **AMENDMENT 2, a consumer the gate could not see.** With uniqueness in
  place, plant P3 (keep one-part chains) stopped firing on the loop-stage
  reader, because uniqueness subsumes it there. It still mattered for
  `component_implementation`. V6 and V7 were added and P3 re-pointed to V6,
  where it reads RED with 285 misses.

Final run, GREEN:

| Idiom | Shipped | Pre-fold |
|---|---|---|
| I1 literal | 286 CORRECT | 286 CORRECT |
| I2 constant (the live shape) | 286 CORRECT | 286 AMBIGUOUS |
| I3 helper | 286 CORRECT | 286 AMBIGUOUS |
| I4 rebound | 286 AMBIGUOUS | 286 AMBIGUOUS |
| I5 dynamic | 286 AMBIGUOUS | 286 AMBIGUOUS |
| I6 one-part | 285 AMBIGUOUS | 285 WRONG |
| I7 middle | 256 CORRECT, 29 AMBIGUOUS | 278 MISSED, 7 WRONG |

Totals: WRONG 0 (pre-fold 292); knowable-not-correct 0 (828);
unknowable-not-ambiguous 0 (314). V5 live: no ambiguity, no attribution
lost. V6: 0 misses (pre-fold 285). V7: 113 to 115 links, two gained, none
lost. Plants P1 to P5 all read RED.

## 7. Own measurement

Measured on the live tree 2026-11-03 with the derivation before and after
(scratch C:/t/f104/derive_before.json and derive_after.json):

- creation: 208 closure files, 20 own stores, reads fabric 7 and tester 7,
  ambiguity none. Unchanged.
- tester: 224 closure files, 20 own stores, reads creation 4 and fabric 3.
  Ambiguity went from one entry to none. The ONLY attribution change:
  `data/runs/runs.jsonl` gains `adaptive_apex/reporting/runs_projection.py`
  as a namer (shared, owned by no loop).
- fabric: 180 closure files, 17 own stores, reads creation 7 and tester 4,
  ambiguity none. Unchanged.

No stage 3 to 5 grade can move from this. The gained store is shared, not
owned, and no loop's own or cross reads changed.

## 8. Route (R4)

The defect claim is malformed without its file and quote, so both are given
here:

- File: `tests/test_health_loop_stages.py`
  `test_live_the_three_loops_derive_and_read_each_other`.
- Quote: `assert v["ambiguous"] == []`, failing with "runs.jsonl ->
  ['data/governance/backup/runs.jsonl', 'data/runs/runs.jsonl']".

Routing, in order:

- Step 1 (own data): the backup record exists, 1449 bytes, first row kind
  run.
- Step 2 (the docstring): `stores_named_by` says a duplicate is resolved by
  a directory chain "in the same file". The projection has one, but only
  through a constant.
- Step 3 (provenance): `RUNS_DIRNAME` is a priori and unruled, irrelevant
  to the value.
- Step 4 (consumers): the receipts and `component_implementation`.

The steps answered at step 2. Clause (b) does not apply, because the steps
did answer.

## 9. Reconciliation

- **Code:** what runs is a literal-only parser with two consumers. The
  second consumer was not named in the row.
- **Vault:** the row names one collision and "any future record that reuses
  a store's basename". F104's ruled build (addenda 863 and 864) fixed the
  backup record's path. Renaming it is not this row's to decide and is not
  needed.
- **Literature:** static name resolution in Python is precise but
  incomplete (PyCG). Analyses should be soundy and say what they skip
  (Livshits et al.).

These are reconciled, not ranked. Fold what is provably constant, as the
A-grade theory sanctions. Report everything else, as the incompleteness
literature demands. Leave the ruled store where it is.

Agreement: all three legs agree. The A sources sanction folding only
single-definition constants and require the rest to be reported. The own
measurement shows the fold resolves the one live ambiguity and changes no
other attribution. The 2,000-world simulation shows zero wrong attributions
against 292 for the pre-fold resolver. They DISAGREED once, in the first
gate run, where the simulation found an over-attribution no live store
exhibits; it was fixed in the resolver.

## 10. Classification

- K10, as the row says.
- No HALT class. No number in a decision path moves: the receipts' colours
  are unchanged and the change is to which modules are read as naming a
  store.
- No ruling is re-opened.
- No module duplicated. `tools/capability_inventory.py` was run with
  `--check path_literals` on 2026-11-03: one module, this one. The run with
  `--check "constant fold"` found none. A grep for constant readers found
  three neighbours, none of which does this job:
  - `adaptive_apex/governance/path_inventory.py` `module_path_constants`
    lists path-looking constants by regex, with no rebinding check, and
    returns expressions rather than values. It feeds the release
    inventory's static leg. That inventory's dynamic leg is the
    audit-hook trace the literature would call the complete-but-costly
    alternative, and it runs at release build, not nightly.
  - `git_env._const_strs` and the argv constants in
    `store_write_census.launched_scripts` serve other purposes.
  - `component_implementation` reuses this parser by design.
- Holdout, hindsight labels, small N per cell, uncounted trials and cost do
  not apply to a static reader. The trial count is one gate with two
  recorded amendments.

## 11. Known limits

- A path built in another module and imported by attribute (for example
  `_backup.RECORD_REL`) is not folded across modules.
- An f-string path is not folded.
- An unknown middle part is assumed to be possibly empty, so I7 is
  knowable only when the leaf directory is unique among the stores.

These read as ambiguous, never as resolved.

## 12. AMENDMENT 3 to the gate, dated 2026-12-24 (CL-1665, F104, session A9)

*Appended under section 6's rule that every change after the
pre-registration is recorded here with its reason. Sections 6 and 7 above
are left as written: their "V5 live: no ambiguity, no attribution lost" was
true of the 2026-11-03 live stores.*

**What was wrong.** V5 read every attribution the pre-fold resolver made as
truth, and it read the stores of the tree it ran in, not the live tree its
docstring names. On the live stores of 2026-12-24 it lost two pairs, and
both were the pre-fold resolver's own `str.endswith` misattributions:
`data/aux/breadth_pit/L.json` (ticker L's prices) to `l_emitter.py`, which
names the charter's `state/L.json`; and `data/aux/breadth_pit/vintages.jsonl`
to `aux_feeds.py`, which names `data/aux/vintages.jsonl`. So the gate read
RED in every close and release (whose `data/` is a junction onto the live
tree) and GREEN in every session worktree on the same code.

**The change.** V5 reads the stores from `live_root` (`stores_root`). A
dropped attribution is a CORRECTION, printed with its file, only on positive
evidence in the file against the store and none for it (`is_correction`);
anything else is LOST and RED. Plants P6 (the resolver drops every
chain-resolved attribution) and P7 (the parser drops every path chain) read
RED on V5. V1-V4, V6, V7 and P1-P5 are unchanged.

**Result.** GREEN on the live stores, with the two pairs above listed as
corrected and P6 and P7 firing. The full output is in
`research/data/R-CL1665/gate_after_amendment3.txt`, and the note is
`research/R-CL1665-v5-pre-fold-baseline.md`.
