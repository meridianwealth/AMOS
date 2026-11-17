# R-CL770: a register row reading OPEN counted as folded

Session A2, worktree wt-A2, cluster F91-SESSION-ACCOUNTABILITY. Date: 2026-11-17.
Routed by Hussain, "yes" (ledger note f33d2db7). Row CL-770 was logged by amos-assistant (vault bd905f26, repo 68c9cafd).

## Route (R4)

**The claim:** `tools/fold_clusters.py` `open_rows` decides openness from `CL_DISPOSITION` alone. The code read (fold_clusters.py, before this change):

    return {i.local for i in idx.issuances
            if i.prefix == "CL" and i.is_active
            and i.local not in CL_DISPOSITION}

The register's Status cell is never read.

- **Step 1, cached data.** Measured on the vault working copy and at vault commit bd905f26 (`id_registry.build_index` / `build_index_at`). 42 active CL rows have a disposition and a Status cell that reads OPEN once struck text is removed. Of these, 20 belong to no F-cluster. Those are exactly the twenty CL-770 names. The other 22 are owned by a cluster.
- **Step 2, docstring.** `open_rows` has none. `done_keys` says "Clusters whose every row is folded — DERIVED, never hand-maintained". Its folded set is the disposition set, so the derivation is only as good as the disposition.
- **Step 3, provenance and its scope.** Each of the twenty is disposed to an old summary row (CR-/HC-/GOV-): CR-PIT-REPLAY, CR-SCREEN-CORE, CR-PILOT-TRADE-UNIT and others. Ledger addendum 665 (2026-10-09) REOPENED several of those summary rows: "REOPENED by Hussain's ruling that a session finishes its row's full scope". The register row L03 shows a struck `~~BUILT~~`. The disposition was never revisited.
- **Step 4, consumers.** `open_rows` feeds `done_keys`, `open_in`, `coverage` (`--check`), `handoff_check.live_open_rows` (the close's leg R), `assignment_health`, the dispatcher's waves and `fold_claim`'s deferred clusters. All of them read the twenty as folded.
- **Answered at step 4. Clause (a) applies.** Two owners contradict each other: the disposition says folded and the Status cell says OPEN. The contradiction is the finding.

## Check what exists

Both readers already exist. `id_registry.Issuance.cell("Status")` reads the cell by header name and raises `RowShapeUnknown` on a mis-shaped row. `id_registry.build_index_at` reads the vault as committed (CL-335). No reader of "is this row finished" consulted the Status cell; I grepped every `open_rows(` caller. Nothing is duplicated.

## Differential

1. **G1, the reader:** `open_rows` ignores the Status cell, so any disposed row reads folded whatever the register says.
2. **G2, the dispositions:** the dispositions are stale, so the fix would be to delete the twenty from `CL_DISPOSITION`.

**What separates them.** Under G2 alone, the next reopened summary row would repeat the defect, because nothing reads the cell. Deleting dispositions would also move the unfolded ratchet (`unfolded_cl_ids`) by twenty. That ratchet counts recorded folds, and the folds were recorded. **The evidence favours G1:** a disposition records that a fold happened, and the Status cell records whether the row is finished today. Only the reader conflates the two.

## Gap (R3)

**Missing:** any reading of the register's Status cell when deciding that a fault row is folded.

**What the system does today without it:** it counts a row as folded when `CL_DISPOSITION` names it, even when the register says OPEN. Coverage reads OK while 20 rows are unowned. `done_keys` derives 159 clusters as DONE, 16 of which hold a row the register calls OPEN.

**What the mechanism does that the check does not require.** It reads a row as open when either source says so, for every reader of `open_rows`, not only `--check`. It is fail-closed on a Status cell nobody can read. It also catches future reopenings, because it reads the cell rather than a list of today's twenty.

## Classification (step 6)

None of these: money, a venue order, the universe, compliance, a §51 or §46.3 amendment, or an external send. There is no new number in a decision path. The register edits are Status cells in the strike-and-append form (S6) plus a dated note on each row, so this is not a rewrite. The re-clustering is covered by Hussain's "yes" (f33d2db7). **Not a stop.**

## Pre-mortem

Assume the fix failed within a month. Possible causes:

- **(a) A finished row with a malformed cell.** For example "OPEN ~~OPEN~~ BUILT", where the strike missed the first word, would reopen a closed cluster. Three such rows existed (CL-20, 84, 88), and they are corrected here.
- **(b) A fold that writes the disposition but never the cell.** Five rows existed (CL-572, 573, 643, 649, 656), and their cells are written here. A future fold that skips the cell now reads open and its close goes red, which is the intended, visible failure.
- **(c) A Status vocabulary other than OPEN that means open.** "OPEN-NOT-BLOCKING" starts with OPEN and so reads open. BLOCKED and DEFERRED appear only on non-CL rows today.
- **(d) A consumer surprised by clusters losing DONE.** This is real: 16 clusters lose their derived DONE. They are listed in the addendum.

## Research, graded

- **Data-quality literature: contradictory duplicated attributes are a consistency defect, not a tie to break.** Batini and Scannapieco, *Data and Information Quality* (Springer, 2016), on consistency across redundant representations. Grade A (peer-reviewed textbook, widely cited). It shapes the rule "open if either says open" over picking one owner.
- **Against.** A single source of truth argues for deleting one of the two fields rather than reading both. Kleppmann, *Designing Data-Intensive Applications* (2017), on derived data. Grade A. I rejected it here: the disposition is the ratchet's measured quantity and the Status cell is the human record. Both are load-bearing, and removing either is a governance act outside this row.
- **E, worth pre-registering:** whether a nightly check that pairs disposition with Status would have caught addendum 665's reopenings on the day. That is the HC follow-up, named below.

## Reconciliation

- **Code** (what runs): reads the disposition only.
- **Vault** (what was ruled): addendum 665 ruled that a row finishes its full scope, and the register cells record it.
- **Research** (what is known): duplicate attributes must be reconciled, not ranked.

**Why they disagree:** an unbuilt intent. Addendum 665 reopened summary rows in the vault, and no reader was changed to see it.

## Own measurement (on this tree, derived from data)

The store is the vault register, read by `id_registry.build_index` at the working copy and at bd905f26.

- Census: 42 rows are disposed and read OPEN; 20 of them are unowned.
- With the fix and before the cell corrections: `--check` lists UNCLUSTERED (20), exactly CL-770's list.
- After the cell corrections and the re-cluster: `--check` reads OK. Open faults go from 56 to 86 (56 + 30 still-open disposed rows). Derived DONE clusters go from 159 to 143.

### Per-row verdicts, read against the code at f33d2db7

Four read-only reads were each given one mechanism group. The key claims were re-read by me (pit_replay caller literal, `timing_skill` callers, loop pilot sizing, screen call, robustness_gate fallback, spawn basis, market_data pair write).

| Row | Verdict | Where now |
|---|---|---|
| CL-36 | FINISHED | Status FIXED |
| CL-61 | FINISHED for its own scope; L06's residues stay on L06 | Status FIXED |
| CL-81 | FINISHED | Status FIXED |
| CL-107 | FINISHED | Status FIXED |
| CL-22, CL-76 | open: the loop still screens `m_on > m_off`; 4 of 11 shapes uncovered | F08-HUNT-BY-SHAPE |
| CL-37, CL-38 | open: pilot sized in flips; no positions passed | F198-PILOT-TRADE-UNIT-WIRING (new) |
| CL-57, CL-58, CL-59 | open: universe half uncalled; `timing_skill` uncalled; basis a literal; fix date and map version unchecked | F199-PIT-REPLAY-PROOFS (new, tier 1) |
| CL-62, CL-83 | open: undetermined suffixes, legacy caches, companion sidecar | F43-TRUSTED-PREFIX-UNENFORCED |
| CL-79 | open on ruling L05.a only | F02-GATES-THAT-CANNOT-FAIL |
| CL-80 | open: side loops pass the literal origin | F05-SPAWN-ROUTE-AND-EDGE-MAP |
| CL-96 | open: no loop passes the reservation or the development span | F62-BOUNDARY-OWNER-CALLERS |
| CL-100 | open: no multi-writer census | F200-MULTI-WRITER-APPEND-CENSUS (new) |
| CL-105 | open: ruled (add. 718), build owed | F35-SITTING-RULING-ROUTE |
| CL-106 | open: per-pair rulings owed | F25-GOV-CITED-RULINGS |
| CL-114 | open: freeze board read by nothing | F201-FREEZE-BOARD-UNREAD (new) |

The register row of each open line carries its gap and says the re-cluster is under Hussain's word.

### Summary rows

The same check was run on the old summary rows (CR-, HC-, GOV-; register ids L-, D-, G-, I-, X-): their Status reads OPEN while no open CL row under them carries the work.

- **42 summary rows read OPEN.** 17 of them have no CL member at all, so nothing in the cluster system can own them: D9, D10, X01, X08, X09, X10, X11, X12, X14, I30, I32, I57, I60, I61, G36, L21, L98.
- **L06 (CR-CACHE-PAIR-WRITE)** joins them now that CL-61 is FIXED. Its residues (storage.py's tmp-and-replace, ruling L06.c) have no open CL row.
- **Outside the CL system entirely:** 9 CP rows and 4 M14 rows read OPEN.

All of these are reported. None is re-filed here.

## Simulation (step 13)

No figure, threshold or policy moves, so step 13 does not apply. The plant and its twin are the proof:

- **Plant:** at vault bd905f26, all twenty of CL-770's rows must be in `open_rows`. Run against HEAD's reader (a copy of HEAD's `fold_clusters.py`): 0 of 20, **RED**. With the fix: **GREEN**.
- **Twin:** CL-750, disposed and reading FIXED, stays folded. GREEN before and after.

## Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences:** not a statistical claim, so none of these applies.
- **A settled ruling it re-opens:** none. It enforces addendum 665's reopening rather than re-opening anything.
- **An existing module it duplicates:** none. It reuses `Issuance.cell` and `build_index_at`.
- **What breaks:** queued closes of clusters that now hold a row reading OPEN (F11, F21, F22, F27, F29, F43 and others) will red on leg R. That is correct under the rule. **It is named to amos-assistant, not hidden.**

## Agreement

**Agreement:** code, vault and research agree that a row the register calls OPEN is not finished. The disagreement was the reader alone.

**Where they still disagree:** the unfolded ratchet (`id_registry.unfolded_cl_ids`) still counts recorded dispositions, so the 30 disposed rows reading OPEN count as folded there. That is left as it is, deliberately: the ratchet measures recorded folds. Changing it moves the pinned literal by 30 and is a separate act. It is reported as a provisional.

**Not run:** `fix_loop.py take`, `diagnose` and `contract` refuse door rows ("not a live row in the queue"), as before for CL-701 and CL-750, so the drill's tool steps 4 and 11 are recorded in this note instead.
