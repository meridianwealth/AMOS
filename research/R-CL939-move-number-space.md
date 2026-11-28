# R-CL939 — a cluster key made by a row move takes its number without the door's check

Session A9, worktree wt-A9, F27-FAULT-INTAKE, row CL-939 (logged by A5, F21, 2026-11-20). Base measured: repo
8c2445fa.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/assignments.py` `move_row`'s docstring: *"Refused
without a reason, a successor, who moved it or the date; onto itself; when the source has no assignment or a
WITHDRAWN one ...; when the current assignment does not hold the row; and, when `board_rows` ... is given, when the
board does not place the row there"* — no clause reads the successor's NUMBER. The door's check,
`fault_intake.validate`: *"A cluster NUMBER is an id like a fault id, so it is issued, never reused"*
(NEW_CLUSTER_NUMBER_TAKEN), run only on a door draft.

Steps, in order: (1) our own cached data — the live board (`data/governance/assignments/assignments.jsonl`) holds
five numbers under two keys each (measured below); (2) the failing thing's own docstring — quoted above, silent on
the number; (3) provenance and its scope — CL-657 (F27) made the number space one *"for the door"*:
`shared_cluster_numbers`' docstring scopes it to *"every cluster the door creates"*; the move route (CL-388), the
withdrawal (CL-343) and the correction (CL-826) create keys too and were outside that scope; (4) who consumes the
number — `tools/fold_clusters.py` (a cluster's code line), the board, the vault cells and the hand-off reports, each
reading a number as naming one cluster; (5) the store — the board's events, below; (6) the ledger — CL-657's
addendum states the one-space intent. **Step 3 answered**: the check's provenance scoped it to the door, and the
other creation routes were never brought in. Clause (b) does not apply: the steps answered.

## Differential

1. **The move route lacks the number check** (the row's reading). Evidence: three of the five live collisions were
   created by a `row_moved` whose `moved_to` named a new key on a number another key held (F165 at event 973 after
   971, F208 at 1420 after 1407, F253 at 1669 after 1666).
2. **The hand, the one writer every route ends in, lacks it.** Evidence: F156 and F158 were made by two DOOR hands
   on 2026-11-11, before CL-657 read the board inside the door's lock; a move's successor is then handed. A check in
   `hand` alone would miss a move, because the move writes the key first (as `moved_to`) and the hand then sees an
   existing key.
3. **The door's own check is wrong.** Rejected: CL-657's check, measured after it landed, has passed every door
   cluster since; both door collisions predate it.

Chosen: the check belongs at every point a key is ISSUED — `move_row`, `correct_move`, `withdraw` (its successor)
and `hand` — through one function, `assignments.number_taken`, reading the board and the live tree's cluster
table, under the board's lock. `fix_loop.py diagnose` is not run: CL-939 is not in the checker's queue.

## Gap (R3)

**Missing:** the number check at the board's own key-issuing writers.
**Today in its absence:** a move, correction, withdrawal or hand onto a new key whose number another key holds is
written; the collision is found when the second key's code line reaches `tools/fold_clusters.py`, and the session
landing second renumbers by hand (CL-936 to F255, 28f48035).

**What the mechanism does that the check does not require:** it reads the live tree's `fold_clusters.py` as well
as the board, so a cluster landed by hand and never handed is seen; it names every holder of the number and the
next free number in the refusal, so the caller can act without a second read; it treats a key already on the board
as issued (the five collided keys stay workable, never stranded); a withdrawal that keeps the withdrawn key's own
number (a rename) is allowed, because the withdrawn key retires; and the door, which already checks inside its own
lock, goes through the same function on its hand, so the number space has one reader.

## Classification

Not parked. No money, order, universe or compliance; no §51/§46.3 amendment; no append-only rewrite (the board is
appended to, never edited; nothing existing is renumbered); no external send; no new number in a decision path.
The register's needs-ruling cell reads `no`.

## Pre-mortem

Assume it failed in a month. Why?
- **A test or tool hands two keys with one number into one board on purpose.** Then the hand refuses. Mitigation:
  the focused set runs every test one step from `assignments.py`; a fixture that collides is a fixture modelling
  the defect.
- **The live cluster table is unreadable** (mid-write). Chosen: an unreadable table is read as empty for the
  table half, silently, and the board half still runs; a writer that raises has no channel to say it without
  refusing. Stated as a LIMIT.
- **A key written by hand into another worktree, neither landed nor handed.** Invisible to every reader;
  `shared_cluster_numbers` names the same LIMIT.
- **A move to an existing key from a session whose tree is behind.** Unaffected: the board is the live one.

## Research, graded

| Grade | Source | What it says | Bearing |
|---|---|---|---|
| A | Saltzer & Schroeder 1975, Proc. IEEE 63(9) | complete mediation: every access to every object checked | every route that issues a key passes one check, not only the door |
| A | Lampson 1974 / ISO/IEC 9834-1 (object identifier registration) | a registration authority issues each identifier once; re-issue is forbidden | a cluster number is an issued id; every issuing route must consult the register |
| A | Graber, Franklin & Gordon 2005, Arch Intern Med 165 | premature closure | the differential: "fix the move" alone leaves the hand and the withdrawal |
| A | Mitchell, Russo & Pennington 1989 | prospective hindsight | the pre-mortem |
| D (our own record) | **Argues the other way:** CL-343/CL-826's design, keys as free names chosen by the mover, the board owning membership | the mover names the successor; the board records it | honoured: the mover still names the key; only a number already issued to another key is refused, with the next free one offered |

Decided on A: an issued identifier is checked at every issuing point.

## Reconciliation

- **Code:** the door checks a new cluster's number against the board and the live table; the move, correction,
  withdrawal and hand check nothing.
- **Vault/record:** CL-657 ruled one number space; CL-388, CL-343 and CL-826 built the other issuing routes.
- **Research:** one registration authority, consulted on every issue.
- **Why they disagree:** an unbuilt intent — CL-657's one space was built at the one route that was failing then.

## Measurement on our stores

Measured on this tree 2026-11-20 (repo 8c2445fa), the live board, read-only: 214 cluster numbers; 5 held by two
keys — F156 (two door hands, events 842/843, 2026-11-11), F158 (two door hands, 849/850, 2026-11-11), F165
(`row_moved` 973 after the door's 971, 2026-11-12), F208 (two `row_moved`, 1407 then 1420, 2026-11-17), F253
(`row_moved` 1669 after the door's 1666, 2026-11-20). The check would have refused the second key of each.

## Simulation

**Simulation leg:** scripts/mc_cl939_move_number_space.py

A replay of the live board through `number_taken` (the gate `scripts/mc_cl939_move_number_space.py`, R24 literal,
deterministic, the board's first 1732 rows, board half only, pre-registered here before its first run):

- **N1** replayed in file order, the check refuses the second-issued key of each of the five shared numbers (5 of 5)
- **N2** it refuses no other key-issuing event (0 false refusals among the other 209 numbers' first issues)
- **N3** every re-hand, move and correction to a key ALREADY on the board passes (grandfathered)
- Plants: `--plant board-only-moves` (the check at `hand` only) must miss F165, F208 and F253 (N1 fails);
  `--plant none` must refuse nothing (N1 fails).

RESULT (run 2026-11-20, records `artifacts/mc_cl939_move_number_space/mc_cl939_2026-11-20*.json`): **GREEN** — N1
5 of 5 second keys refused (F156-SERIAL-TEST-UNGATED at event 843, F158-S28F-OBSERVED-REFUSALS 850,
F165-M11-HARNESS-PAPER-TEST-LOG 973, F208-ATTENTION-INDEX-SURROGATE 1420, F253-MOVED-REFUSAL-OUTSIDE-TURN 1669),
N2 0 other refusals, N3 361 events to an already-issued key all passed. `--plant hand-only` **RED**: misses F165,
F208, F253 (the three made by moves). `--plant none` **RED**: catches none.

A finding made while building, recorded: the first build imported `fault_intake` from `assignments`, and the
focused set's `tests/test_fault_intake.py::test_nothing_unattended_can_call_the_door` (HC-39d) went red. The number
readers moved to a neutral module, `adaptive_apex/governance/cluster_numbers.py`, which the door now re-exports
(one reader, no copy), and a pin says the board never imports the door.

## Break-test before adopting (the seven)

- **Reused holdout:** the five collisions are the defect's own evidence; N2 carries the generality (209 numbers).
- **Hindsight labels:** a collision is structural (two keys, one number), not judged.
- **Small N per cell:** five collisions, three by moves; stated.
- **Uncounted trials:** one design; the hand-only and move-only variants are the plants.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none; CL-657's ruling is extended to routes it did not cover. No key is
  renumbered and no collided key is stranded.
- **An existing module it duplicates:** `fault_intake.shared_cluster_numbers` and `cluster_number` /
  `next_cluster_number` are REUSED (the door's own readers), not copied.

**Agreement:** the three legs agree that a number is issued once and every issuing route must consult one
register (ISO/IEC 9834-1's registration authority; CL-657's ruling; the store, where all five shared numbers were
issued by a route that did not consult it, three by moves). They DISAGREE on where the check belongs: the row
names the move, the store says the hand also issued two (before CL-657 reached the board) — so the check is at
every issuing writer, and the hand-only plant shows a single point is not enough.
