# R-F242 — the register's order generator: a declared cycle is NAMED (CL-902, first half)

Session A1, worktree wt-A1, 2026-11-20 (date -u). Cluster F242-REGISTER-ORDER-STARTABLE-BLOCKER, row CL-902 (K05, tier 2).

**Scope, stated first.** CL-902 holds two things. This note and its build cover ONE: a declared cycle is broken silently instead of being named. The other, which row a named blocker HOLDS when its cell opens with a not-blocked literal, moves the Order column Hussain's dispatch reads. It is his, it goes to him through amos-assistant by the four steps in a separate note, and this build changes neither `ready()` nor `blockers_of` nor any register cell.

## Route (R4, in order)

**The claim, with its file and its quote.** `tools/register_order.py` `plan`, at tree 31d02c64:

> `# Everything left is held by something outside the declared graph.`
> `# Emitting them in Seq order is honest: the tool cannot see what`
> `# holds them, and pretending to an order would be a false claim.`
> `frontier = sorted(remaining, key=lambda r: r.seq)[:1]`

The comment is false, and nothing anywhere names a cycle.

1. **Our own data.** Vault commit 2c59517e holds the register on which `test_a_row_comes_AFTER_every_live_row_it_declares_as_a_blocker` failed on 2026-11-20 with "L28 is ordered before its live blocker L32". L28 and L32 named each other. This step answered: the cycle was real, on real bytes, and the only signal was a test message that names a symptom.
2. **The failing thing's own docstring.** The module says "It reads only DECLARED blockers" and nothing about rows that declare each other. Silence (R4 clause (b)): the claim survives.
3. **Provenance and scope.** The fallback dates from the tool's first build; no ruling scopes it.
4. **Who consumes the value.** The Order column is read by sessions, by `tools/fold_clusters.py` and by the dispatcher. The test reads `plan`'s live blockers.
5. **The store.** Vault history: the L28 cell was reworded by hand at 99a4e93 after a session traced the red test back to the cells.
6. **The ledger.** No disposition on cycles in the register order (grep of `MILESTONE_LEDGER.md` for "register_order" with "cycle": none).
7. External research: below.

## Check what exists

`tools/capability_inventory.py --check cycle`: 124 modules match on the word, every one a loop cycle or an order life cycle. A grep of `tools/`, `scripts/` and `adaptive_apex/` for `graphlib`, `TopologicalSorter`, `CycleError`, `tarjan`, `strongly_connected` and `def *cycle*(`: no dependency-cycle detector anywhere. The standard library's `graphlib.TopologicalSorter` was considered and not used: it raises on the first cycle it meets and reports that one loop, so it cannot list every knot or every member, and it would refuse where this tool must still emit an order.

## Differential

Two candidate gaps, and what separates them.

- **G1: the fallback is wrong and should pick a different row.** If so, a cycle between blocked cells would get a better order from a smarter break.
- **G2: no order is right, and what is missing is the NAME.** If so, any break is arbitrary and the defect is the silence.

**What separates them.** In a cycle every order puts at least one row before a row it waits on, so no break satisfies the order test: G1 cannot be made true. And the 2026-11-20 pair never reached the fallback at all: both cells opened with a not-blocked literal, `ready` let both into the frontier, and the sort key split them. A better fallback would not have fired. G2 is the gap.

A third reading was checked and dropped: that an empty frontier can also mean "held by something outside the declared graph", as the comment said. A row held by something it does not name has no declared blocker, so `live_blockers` is empty for it and it is ready. An empty frontier means every remaining row waits on another remaining row, and a finite graph in that state has a cycle. Pinned by `test_an_EMPTY_frontier_is_always_a_declared_cycle`.

## Gap

**Missing:** anything that finds rows whose `Blocked on` cells name each other and says so.
**Today, in its absence:** the pair gets an arbitrary order (the sort key, or `Seq`), `--write` followed by `--check` reads OK, and the suite goes red with a message that sends the reader to the generator. The person who can fix it, whoever words the cell, is never told which cells.

## Classification

Inside the delegation interval. No money, no venue order, no universe or compliance change, no amendment, no append-only rewrite, no external send, no new number in a decision path. One policy moves and is a PROVISIONAL for Hussain's confirm, below: `--check` reads 1 on a cycle.

## Pre-mortem

Assume this failed in a month. Why?

1. **The detector misses a knot or invents one.** Guarded by an oracle that shares no code with it (plain reachability), on fixed seeds in the test and a fresh seed in the measurement, and by three mutants the comparison must catch.
2. **`--check` going red on a cycle reddens every session's suite for one badly worded cell.** True, and it was already true: the order test is red on any cycle. What changes is that the message now names the rows and says the fix is a cell. Stated as the provisional.
3. **It names prose cross-references as cycles.** It will, exactly as far as `blockers_of` reads prose as blockers. That is the other half of CL-902 and it is not decided here. Whatever Hussain rules there, this reads `analyse`, so it follows the ruling without a change.
4. **A handle the Seq pattern cannot read hides a cycle.** Measured below: D9, H2 and Z3 are invisible to `_SEQ_RE`. A separate fault, logged through the door, not fixed here.
5. **The naming quietly moved the order.** Measured: 0 Order cells differ between the tool at git HEAD and the built tool on the live register, and `test_naming_a_cycle_does_NOT_move_the_order` pins the fallback's pick.

## Research, graded

Every row below is cited from knowledge and was NOT re-fetched in this session. That is a stated limit of this note: the mechanism is textbook and the decision rests on the measurement, not on these.

| Grade | Source | What it gives | Used for |
|---|---|---|---|
| A | Tarjan, "Depth-first search and linear graph algorithms", SIAM J. Comput. 1(2), 1972 | strongly connected components in linear time | the detector |
| A | Kahn, "Topological sorting of large networks", CACM 5(11), 1962 | emit the rows with no unmet predecessor; if rows remain and none is free, the graph has a cycle | why an empty frontier IS a cycle |
| B | Python documentation, `graphlib.TopologicalSorter` and `CycleError` (the vendor's own documentation; nothing sold) | the standard library raises and reports one detected cycle | why it is not reused |
| B | POSIX `tsort`, and GNU make's "Circular ... dependency dropped" (a specification and a tool's manual; nothing sold) | both NAME the loop on stderr and still emit an order | the shape adopted: name and continue |
| A | **The other way:** Eades, Lin and Smyth, "A fast and effective heuristic for the feedback arc set problem", Inf. Process. Lett. 47, 1993 | a cycle can be RESOLVED automatically by dropping a small set of edges | considered, not adopted |
| C | **The other way:** build tools that REFUSE on a cycle (Bazel, Cargo); behaviour recalled, no document read | a cycle should stop the tool | considered for `--write`, not adopted |

**Why not the feedback arc set.** An automatic break chooses which declared blocker to ignore. In this register an edge is a person's word in a cell, and half of them may be prose. Dropping one silently is the defect this row logs, done better.
**Why not a refusal.** Refusing `--write` on a cycle leaves the column stale as well as knotted, and reddens two tests for one cause. `--check` is the place a cycle reads red.

## Reconciliation

- **Code (what runs):** breaks a cycle with no word; the fallback comment misdescribes when it fires.
- **Vault (what was intended and ruled):** `05-build/open-items.md` says of the order "a row that cannot start is a re-ordering, not a halt — record the undeclared dependency in the row". Nothing rules on rows that declare each other. The CL-902 row itself asks for the cycle to be "named".
- **Research (what is known):** a cycle has no valid order; the honest tools name it.
- **Why code and research disagree:** an unbuilt intent. The first build handled "nothing is free" as an unknown outside hold and never met the case where both cells open with a not-blocked literal.

## Measured on our stores

`py -3.14 research/measure_f242_cycles.py`, read-only, run 2026-11-20 at tree 31d02c64 and vault cc96dae. Derived from data: the vault register `05-build/open-items.md`, live and at two vault commits read through `git show`.

| Reading | Result |
|---|---|
| Live register | 276 rows, 46 live, declared cycles: none |
| Order cells, tool at git HEAD against the built tool, live register | equal (0 of 276 differ) |
| Vault 2c59517e, the bytes the order test failed on | declared cycles: `L28 -> L32 -> L28` |
| Vault 99a4e93, after the cell was reworded | declared cycles: none |

So on the one real cycle this estate has had, the built tool names the pair the test could only describe.

**Found on the way, measured on the same register:** `_SEQ_RE` is `[A-Z]{1,3}\d{2,3}[a-z]?`, and three rows carry a one-digit handle it cannot read: D9 (live), H2 (live), Z3 (settled). Z3 is named in the `Blocked on` cells of D9 and G39; no cell names D9 or H2. Nothing moves today because Z3 is settled. It is a separate fault and goes through the door.

## Simulation

No figure and no threshold moves, so there is no `mc_` gate with an `R24` literal. What moves is a detector and one exit code, and they are simulated where they live:

- **Fixed seeds, in the suite:** `test_the_knots_match_plain_reachability_on_random_registers`, seeds 20261120, 902 and 242, 300 registers each of 14 rows, mixed settled rows and not-blocked literals; the knots must equal plain reachability's and every printed path must be a real loop.
- **Fresh seed, in the measurement:** seed 410720892, 2,000 registers of 2 to 29 rows, 1,009 with a knot, 0 disagreements.
- **Plants RED, healthy green:** a two-row cycle planted on a COPY of the live bytes is named and `--check` reads 1; its twin, one name only on the same bytes, adds no cycle and reads 0. Both failed on HEAD before the build (17 of 19 new tests failed there; the two that passed are the twin that expects no change and the pin that the order does not move).
- **Mutants:** three broken copies of the detector are caught by the same comparison on 42, 88 and 47 of 300 registers.

**Scenarios the research covers, checked against the build:** more than one knot (named, in `Seq` order); a knot holding more than one loop (shortest path printed, every member listed); a self-reference (not a cycle); a settled row in the loop (not a cycle). Not covered and stated: a cycle through a handle `_SEQ_RE` cannot read.

## Break-test before adopting

| Item | Reading |
|---|---|
| Reused holdout | none: no fit, no selection |
| Hindsight labels | the L28 and L32 replay is hindsight by construction; it is reported as a replay of a known event, and the random registers carry the forward evidence |
| Small N per cell | one real cycle exists in the estate's history. Stated; the oracle runs carry the count |
| Uncounted trials | one detector design was built; no variant was tried and discarded |
| Cost differences | none |
| A settled ruling it re-opens | none found. It does not touch the order rule that waits on Hussain |
| An existing module it duplicates | none in the estate; `graphlib` considered, reasons above |

## Triangulation

**Agreement:** research (a cycle has no valid order, name it), the store (the 2c59517e bytes, where the pair is now named) and the simulation (0 disagreements with reachability) agree. **Where they disagree:** the research offers two other policies, resolve automatically or refuse outright, and this build adopts neither; and the store says the live register has no cycle today, so the build's value is the next one, not a present red.

## What the mechanism does that the check does not require (R3)

The order test needs only one pair out of order to go red. The mechanism finds EVERY knot, lists every member of a knot larger than its shortest loop, prints who waits on whom, holds for cells that open with a not-blocked literal, and says where the fix is. It also corrects the fallback's false account of itself.

## Provisional, self-resolved, for Hussain's confirm through amos-assistant

**R-CL902-1.** `tools/register_order.py --check` reads 1 on a declared cycle even when the Order column is current, and `--write` is not refused. Basis, chosen a priori with the reasoning: the suite is already red on any cycle through the order test, so a green `--check` beside it is two owners disagreeing; making `--check` red with the rows named makes them agree. Break-test: the live-bytes plant and twin above. Effect today: none, the live register declares no cycle. To reverse it: drop the `or knots` in `check_column`; the naming stays.

## Still open in CL-902

The order rule. Measured earlier this day at tree 01dca984 and vault cf6447e (276 rows, 48 live; to be re-measured in the four-step note, since the register has moved): five live rows open with a not-blocked literal and name a live row (Y07, L04, L09, L14, L28). Three options go to Hussain, each to be broken on the live register in its own commit: A, a named live row holds a row whatever its literal says; B, a cell that opens with a not-blocked literal declares no blocker; C, a register-format rule for how a cell DECLARES a blocker as against mentioning a row.

## CL-928, built the same day: a one-digit `Seq` handle

**Route.** `tools/register_order.py`: *"_SEQ_RE = re.compile(r"\b([A-Z]{1,3}\d{2,3}[a-z]?)\b")"*. Step 1 (our data) answered: three rows of the live register carry a one-digit handle, D9 (live), H2 (live), Z3 (settled), and the pattern cannot read them.

**Differential.** (a) The pattern is too narrow: widen it. (b) The register should not carry one-digit handles: renumber them. (b) is refused by the tool's own docstring, *"`Seq` never moves"*, because the handles are cited elsewhere. (a) is the gap.

**Gap.** Missing: any way for a cell to declare a one-digit row as its blocker. Today a cell that waits on D9, H2 or Z3 by its handle declares nothing; the row is ordered as if free, `--freed` cannot report it, and a cycle through it is not named.

**Classification.** Inside delegation. No new number in a decision path; the rule "a token counts only when it IS a row's Seq" is unchanged.

**Pre-mortem.** A one-digit word that is not a row (R1, S6, G1) is read as a blocker. It is not: `blockers_of` keeps a token only when it is in `by_seq`, pinned by `test_TWIN_a_one_digit_word_that_is_NO_row_declares_nothing`. A one-digit row named in prose as a mention becomes an edge: true, and the same question as R-CL902-2.

**Measured on this tree** (vault ba9643d3-era working copy, 276 rows), the pattern widened: 2 new declared edges, D9 and G39 to Z3, both to a SETTLED row, so 0 new live edges, 0 Order cells move, no cycle. `--check` reads OK on the built tool.

**Simulation.** None: no figure, threshold or policy moves.

**Proof.** `tests/test_register_order_seq_handles.py`, 9 tests: 5 failed on HEAD (the plants, including a row planted on a COPY of the live bytes to wait on a live one-digit row) and 4 passed (the twins, including the same live-bytes cell naming no row); all 9 pass on the fix. Focused set: 133 collected, 132 passed, 1 skipped.

**Agreement:** the store (three rows the pattern cannot read) and the code (the pattern's two-digit floor) agree; nothing disagrees. The same pattern in `adaptive_apex/alerts/rulings.py` is a different mechanism (it never checks a token is a row) and is logged as CL-933, not fixed here.

## CL-933, built the same day: the rulings sitting names a register row only when it is one

**Route.** `adaptive_apex/alerts/rulings.py` `_fault_log_items`: *"links = re.findall(r"\b[A-Z]{1,3}\d{2,3}[a-z]?\b", reg)"*, printed by `record_text` as *"bears on register rows: "*. Step 1 (our data) answered: on the live vault, 37 fault items queued for the sitting carried 5 links, 2 of them ruling ids (R33, R35), not register rows.

**Differential.** (a) The pattern is too narrow, as in CL-928: widening it alone would show MORE non-rows (R1, S6). (b) Nothing checks a token is a row. The evidence separates them: R33 and R35 match the old pattern and are not rows. (b) is the gap; (a) rides on it.

**Gap.** Missing: a check that a "register row" shown to Hussain is one. Today any Seq-shaped token is called a row, and a one-digit row is never read.

**Built.** `_seq_tokens` (register_order's own pattern, so CL-928's one-digit reading is shared, not copied) and `_register_seqs` (the register's Seq handles through `tools/register_order.py` `parse`; an empty set when the vault holds no register table). A link is a token that is a Seq, kept in first-seen order, duplicates dropped. `frees` is unchanged.

**What it does that the check does not require (R3).** It reads the register the sitting reads, so a row renamed, added or settled moves the links with it, and it drops duplicates the old list repeated.

**Measured after.** Live vault, 36 fault items queued: 3 links, 0 that are not register rows. **Proof:** `tests/test_cl933_rulings_register_links.py`, 5 tests, 3 failed on the base and 2 passed; 5 pass on the fix. Focused set, loop census added (the module is in a standing loop's reach): 409 collected, 409 passed.

**Agreement:** the store (two non-rows shown) and the code (no check against the register) agree; nothing disagrees.
