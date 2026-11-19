# R-CL289 — the write fence's strict bytecode exemption: fixed on 2026-10-16, never recorded (F22; session A5, 2026-11-18)

## Route (R4)

**The claim, with its file and quote.** The vault row CL-289 reads OPEN: *"The write fence's STRICT mode
refuses the interpreter's own bytecode cache write: its `.pyc` exemption tests the final name, but CPython
writes `<name>.pyc.<id>` and may `mkdir` `__pycache__` first"*. It is the one row of F22 that
`tools/handoff_check.py F22-HARNESS-HYGIENE` names as open (R = BAD, HEAD f605079e).

- Step 2, the failing thing's own docstring: `adaptive_apex/research/write_fence.py` `_bytecode_write` says
  *"It now covers all three shapes, in both modes, counted under `bytecode`; it was briefly a
  coordination-only allowance (CL-290) and is now this one rule."*
- **Step 5 answered: the store that records what happened is git.**
  - At 0ab5bf60 (2026-10-16 16:13), the plant `test_a_first_compile_under_the_strict_fence_is_recorded_as_refused`
    asserted the gap: *"assert not rep["hermetic"]"*.
  - At cf3a9a79 (2026-10-16 16:31, *"CL-289 check repair (F22 third fold, its own act per R3)"*), it became
    `test_a_first_compile_under_the_strict_fence_is_counted_not_refused`, with the twin
    `test_the_bytecode_exemption_is_no_wider_than_cpythons_shapes`.
- Step 6, the ledger: addendum 775's LEFTOVERS record why the row still reads OPEN: *"stale working copies made
  before this fold (the vault's CL-289 and CL-292 cells ...) are left as they are"*. ~~The cell that said
  FIXED was a working-copy edit that never landed, and `CL_DISPOSITION["289"]` reads `"CR-HARNESS-HYGIENE"`
  (the cluster's carry), never `FOLDED_DONE`.~~ *(struck 2026-11-18, same session: wrong, see the dated
  correction at the end.)*

Clause (a): the code and git's record (fixed) disagree with the vault cell and the disposition (open). The
finding is that the record was never written, not that the defect is alive.

## Own measurement (D)

Measured on this tree, 2026-11-18, HEAD f605079e:
- `tests/test_counterfactual_fence.py` and `tests/test_write_fence.py`: 33 collected, 33 passed.
- Among them, the strict-mode plant imports a never-compiled module under the fence and reads hermetic,
  with `bytecode >= 1` and `refused == []`.
- Its twin refuses a `.pyc.<n>` outside `__pycache__`, a `.pyc.tmp` inside it, and any other mkdir.

## Gap, classification, research, simulation

- Gap: none in the code. ~~The gap is a bookkeeping one (the cell and the fold were never written), closed
  by writing them.~~ *(struck 2026-11-18: see the dated correction.)*
- Classification: an engineering record, so not parked.
- No research is owed for a recording act. No simulation either: no figure moves.

~~**Agreement:** code, tests and git's record agree that the defect is fixed. The vault cell and the
disposition disagree only because they were never written (the ledger names why).~~ *(struck 2026-11-18: see the dated correction.)*

## Dated correction, 2026-11-18, same session (A5): the record WAS written; the vault working copy is stale

The struck lines above, and the Agreement line's "never written", were read from the shared vault WORKING
COPY, not from its HEAD (R4 step 5 run on the wrong copy). The committed vault says CL-289 is FOLDED:
e5f5803 (2026-10-16, session prod-49, *"Register: CL-289 FOLDED as CR-HARNESS-HYGIENE (row L48, addendum
762; repo cf3a9a7 the check repair, e642268 the bookkeeping"*). `CR-HARNESS-HYGIENE` is a folded
disposition, the cluster's summary row.

Measured: the working copy's CL-289 line is byte for byte its text at e5f5803^ (the pre-fold OPEN), so it
is residue, as addendum 775's LEFTOVERS said. Since CL-770, `fold_clusters.open_rows` counts a row open
when its Status cell reads OPEN in the working copy, so the residue turned `handoff_check` R red for F22.
Repair: that ONE line of the working copy was restored to HEAD's text, through `durable_replace`, by a
script that refuses unless the line is exactly the pre-fold text. Nothing was committed: HEAD already
says FOLDED. After it, `handoff_check F22-HARNESS-HYGIENE` reads R ok and B ok.

The same residue stands for CL-292 (working copy OPEN, HEAD FIXED 2026-10-16 by 8020622). That is another
cluster's row, so it is reported to amos-assistant and not touched here.

**Agreement (replaces the line above):** code, tests, git's record and the committed vault agree that
CL-289 is fixed and folded. Only the vault working copy disagreed, as stale residue.

## Dated addition, 2026-11-19 (A5, at amos-assistant's relay of CL-863's R-24 (c) census): the source leg and the Agreement line in the checker's form

The note above had no graded source row. Its corrected agreement was spelled "Agreement (replaces the line above):", which the R-24 (c) reader does not take as an agreement line. Nothing above is changed.

| Grade | Source | Finding | Scope |
|---|---|---|---|
| B | CPython 3.14 `Lib/importlib/_bootstrap_external.py`, `_write_atomic`. Primary code, read 2026-11-19 on this machine's interpreter. Self-published by the Python Software Foundation, which sells nothing; graded B because it is code, not a peer-reviewed or replicated study. | `path_tmp = f'{path}.{id(path)}'` is opened `O_EXCL`, written, then `_os.replace(path_tmp, path)`. A bytecode write therefore first creates `<name>.pyc.<id>`, the exact shape the fence's exemption admits, and the strict-mode plant of cf3a9a79 exercises it. | CPython's source loader on this interpreter; another implementation's cache write is not covered |

The simulation leg is not applicable: no figure moves in a recording act.

**Agreement:** the code (`write_fence._bytecode_write`), the tests (33 collected, 33 passed, measured 2026-11-18), git's record (cf3a9a79, and the vault's e5f5803 FOLDED) and the primary source (CPython's `_write_atomic` writes `<name>.pyc.<id>`) agree that CL-289 is fixed and folded. Only the shared vault working copy disagreed, and it was stale residue.
