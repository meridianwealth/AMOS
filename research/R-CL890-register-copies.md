# R-CL890 — the register is read in both copies, and a row they disagree on is named and decides nothing alone (F238)

Session A15, worktree wt-A15, 2026-11-20. Cluster F238-WC-HEAD-DISAGREE, row CL-890 (logged by A3 from the F29
phantom hand). Researched and first built on repo 74aece14, where the plants were seen RED; re-applied before
landing on 7da0dda9, beside A5's pooled skip (aa236f89, CL-911) and A10's close phases (9879c1c9, CL-891).
Vault HEAD at the first measurement: 095c27d3.

## 1. Route (R4)

**The claim, with its file and its quote.** `adaptive_apex/governance/dispatcher.py`, `read_world`, at 74aece14:

    with fc.one_read():
        live_rows = fc.open_rows()
        finished = fc.done_keys()

and `tools/fold_clusters.py`, `_index`: *"return build_index()"*, which
`adaptive_apex/governance/id_registry.py` documents as *"`build_index()` reads the WORKING COPY, which every
session's door writes uncommitted"*. `adaptive_apex/governance/handoff_check.py`: *"def live_open_rows() -> set:
return _tools_module("fold_clusters").open_rows()"*. So the hand and the close's checks R and B are decided by
the vault working copy alone, and no line of either compares it with the committed register.

The routing, in order:

1. **Our own data.** The register row's own evidence (vault `05-build/open-items.md`, CL-890): on 2026-11-19 the
   dispatcher handed F29-RESTATED-CACHES to A3 with rows ['CL-292']; vault HEAD 2d8a7a8 read CL-292 *"FIXED
   2026-10-16 in the same act as logged"*, the working copy read *"OPEN"*. The claim survives.
2. **The failing thing's own docstring.** `open_rows`: *"The fault rows still OPEN: no disposition, OR a Status
   cell reading OPEN."* It names no copy. `status_reads_open` calls the cell *"the register's own record of the
   row"*. Neither says the working copy may differ from the commit. Silence: the claim survives (clause b).
3. **Provenance and scope.** Reading the working copy is ruled: F100 / CL-342, ledger addendum 845, item 5 (the
   live tree stays live; `adaptive_apex/governance/vault_path.py`: *"live ... the copy Obsidian and every
   session's door write"*). The ruling covers WHERE live readers read. It says nothing about a cell there that
   the commit contradicts. So the working-copy read is not the defect; the missing comparison is.
4. **Who consumes it.** `dispatcher.read_world` (the hand), `handoff_check.verify` (checks R and B),
   `fold_clusters.done_keys`, the wave views. The first two decide; they are this build's.
5. **The store that records what happened.** The assignments board carries the F29#3 hand; `MILESTONE_LEDGER.md`
   carries the residue reported as a LIMIT twice (the row cites lines 85989 and 106273) and re-applied by two
   crash-recovery restores (lines 96694 and 100154).
6. **The ledger.** No ruling disposes CL-890; the row's ruling cell reads *"no"*.
7. External research: section 6.

**The step that answered:** step 3. The read is ruled and stays; what is missing is step (a) of R4 itself, two
owners of one cell disagreeing with no reader saying so.

## 2. Differential

Three candidate gaps, and what separates them.

| | Candidate gap | What it predicts | Evidence |
|---|---|---|---|
| G-A | the readers read the WRONG copy: the committed register is the record, read that | committed-only reading is never wrong | REFUTED by section 5: HEAD alone hands a phantom in 40 of 800 worlds, on every cell edit and door row not yet committed. It also re-opens addendum 845 item 5. |
| G-B | the working copy is right to read, but NOTHING COMPARES the copies, so a stale cell and a live one are the same to every reader | a comparison names CL-292 on 2026-11-19 and nothing on a day the copies agree | SUPPORTED: section 4 (0 disputes of 923 rows today; the row's own measurement, one of every CL row, on the day of the fault). |
| G-C | the crash-recovery restore is the defect: it writes old bytes over the working copy | fixing the restore prevents the residue | TRUE of the cause of that one residue, and not this row's: any old editor buffer, a formatter (CL-146) or a failed merge-forward (CL-737, CL-820) leaves the same bytes. A fix at one writer leaves the readers blind to the next. |

G-B is built. G-A is dropped on the simulation and on the ruling. G-C is a writer's row, not a reader's.

## 3. Gap

**Missing:** a reading of the register in both copies that names every fault row whose Status reads differently
in the working copy and at the vault's HEAD, and readers that act on it. **Today, without it:** a cell left in
the working copy reads as the register. The dispatcher hands the row's cluster as live work (a hand is a
session's whole window), the close reads `BAD R open row(s)` with no cause, and the residue stood a month after
being reported twice in prose.

**What the mechanism does that the check does not require.** The check (the F29 phantom) needs only "do not hand
a cluster whose open row HEAD reads FIXED". The build also:

- names the OTHER direction, a FIXED cell in the working copy over OPEN at HEAD, where the close would pass R on
  an uncommitted cell and the dispatcher would read the cluster done;
- names a row only one copy holds (a door row before its commit; a row a restore dropped);
- compares the cells of rows with NO disposition, which `open_rows` reads open in both copies whatever the
  cells say, and which the close's fold-note leg (`noted_rows`, CL-676) reads by the cell;
- prints every disputed row at every dispatch, for every cluster and not the batch's;
- says so when the committed copy cannot be read, and never reads that as agreement.

## 4. Own measurement (measured on this tree, derived from data: the live vault, 2026-11-20)

Store: the live vault's `05-build/` registers, working copy against `git show HEAD:`.

- Vault HEAD 095c27d3, 12:55Z: 923 active CL rows in each copy; 113 open in each; rows only in one copy: none;
  rows whose Status cell differs: none. Again at 1e452af5 (114 and 114) and f08e0ea9 (115 and 115): none.
- The same minute, `git diff -- 05-build/open-items.md` read 18 changed lines (rows CL-255 to CL-257 in a
  different order; CL-143 at 2,119 against 2,320 characters, CL-284 at 3,657 against 3,618). So the copies
  DIFFER IN BYTES every day while every Status reading agrees. A byte comparison would cry on each; the
  comparison is of the reading (`status_reads_open`).
- Cost: `register_copies()` on the live vault, both reads and the comparison: 3.36 s and 3.41 s (two runs),
  against one working-copy read today. It is paid once per dispatch and once per close.
- N of real disagreements on record: ONE (CL-292). The rate is not known from one; section 5 runs two rates.

## 5. Simulation leg — `scripts/mc_cl890_register_copies.py` (R24 literal; RED reproduced, GREEN held)

Pre-registered in the script's docstring before its first run. Worlds of 4-10 clusters; per row at most one of
four events (residue, in-flight edit, uncommitted door row, dropped row), with the truth planted. Three readers
pick through the shipped `dispatcher.pick_next`: WC (the code at 74aece14), HEAD alone, and BUILT (the shipped
`register_copies` and `pick_next(disputed=...)`).

| Run | Worlds (with an event) | WC phantom / read-done | HEAD phantom / read-done | BUILT phantom / read-done | BUILT held a truly open cluster |
|---|---|---|---|---|---|
| fixed seeds 890, 891, rate 0-0.15 (the first run) | 800 (767) | 44 / 380 | 40 / 355 | 0 / 0 | 738 worlds |
| fresh seed 20261120, rate 0-0.15, 1000 worlds | 1000 (966) | 40 / 428 | 31 / 436 | 0 / 0 | 913 |
| fixed seeds, rate 0-0.01, 2000 each | 4000 (1006) | 17 / 132 | 17 / 144 | 0 / 0 | 815 |
| fresh seed 20261120, rate 0-0.01, 2000 | 2000 (472) | 7 / 64 | 6 / 61 | 0 / 0 | 369 |

G1-G5 read ok in every run (exit 0). G4 is the RED: the working copy alone hands a phantom. Trials: five runs in
all (the four above and one repeat of the first after the option was added, same figures); none dropped.

**Changed after the first run, and said so:** at 0-0.15 only 33 of 800 worlds had no event, so the no-op gate G5
stood on few worlds. `--rate` was added and the gate run at 0-0.01 as well (2,994 no-event worlds). No gate,
world rule or reader moved.

**The price, stated.** BUILT holds a cluster back in most worlds that have a disagreement on a truly open
cluster. That is the design: the hold lasts until the two copies agree, which is one commit of a cell or one
restored row. Neither single-copy reader pays it, and each of them hands phantoms and reads open work done.

**Does it miss a scenario the research covers?** Dynamo's and Demers's routes resolve a disagreement by version
metadata. The simulation gives the reader none, as our two copies carry none. A reader with a trustworthy
"which is newer" would beat BUILT on the price; section 6 row 5 says why we do not have one.

## 6. Research, graded

Fetched and read by the research leg on 2026-11-20 unless marked. Scale: A peer-reviewed; B practitioner,
self-published (the interest named); C marketing or anecdote; E worth pre-registering.

| Grade | # | Source | Basis of the grade | What it says | Scope and limits |
|---|---|---|---|---|---|
| B | 1 | git-status(1), git-diff(1), the git project's documentation | B (the tool's own specification; nothing sold) | git reports HEAD, index and working tree apart; `git diff <commit>` *"to view the changes you have in your working tree relative to the named commit"*, `--exit-code` exits 1 on a difference | says a difference exists; silent on which side a consumer should trust |
| A | 2 | Saltzer & Schroeder, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), 1975, principle (b) fail-safe defaults | A (a design argument, not a measurement) | a mechanism that fails by refusing fails safe; one that fails by allowing is *"a failure which may go unnoticed"* | access control. Applying it to "do not hand on a disagreement" is our analogy. Gives no cost of refusing |
| A | 3 | Terry et al., "Session Guarantees for Weakly Consistent Replicated Data", PDIS 1994 | A | where a guarantee cannot be met the system *"informs the calling application that the guarantee cannot be met"* | per-session guarantees in Bayou. Does not rank replicas, and does not cover crash residue |
| A | 4 | Berenson et al., "A Critique of ANSI SQL Isolation Levels", SIGMOD 1995 | A, read at the abstract and one secondary reproduction only | a reader of committed data as of one instant sees no skewed state | transactions inside one engine. The read-skew wording is second-hand |
| A | 5 | DeCandia et al., "Dynamo", SOSP 2007 | mechanism A; its figure B (Amazon on its own service; it sells retail and cloud) | divergent versions are returned and *"the client must perform the reconciliation"*; 99.94% of requests saw one version over one day of one service | needs vector clocks to tell newer from concurrent. Our copies carry none. Built for a store that must never refuse a write |
| A | 6 | Demers et al., "Epidemic Algorithms for Replicated Database Maintenance", PODC 1987 (introduction read) | A | notification alone loses updates; a periodic comparison of contents is the backstop | assumes timestamps decide a difference |
| B | 7 | Argo CD documentation (it is sold with support by Akuity, Codefresh and Red Hat); Flux documentation (ControlPlane and others); Terraform's drift tutorial (HashiCorp) | B | divergence is a NAMED status (OutOfSync; a drift event; a refresh-only plan) and correction is opt-in; acting on unreconciled drift *"may unintentionally destroy or recreate resources"* | desired against live infrastructure. Argo CD concedes false OutOfSync readings and ships `ignoreDifferences`. No measurement |
| B | 8 | **The other way.** Vogels, "Eventually Consistent", 2008/2009 (Amazon's CTO; sells AWS stores) | B | *"Whether or not inconsistencies are acceptable depends on the client application"* | holds while propagation is closing the window. A restore's residue has nothing propagating |
| A | 9 | **The other way.** Bailis et al., "Probabilistically Bounded Staleness", PVLDB 5(8), 2012 (abstract; figures second-hand) | A | eventually consistent stores *"frequently return consistent data within tens of milliseconds"* | modelled quorum stores in normal operation; staleness is a function of time since the write. One trace in the same paper read 43.9% consistent |
| B | 10 | Kubernetes API concepts, resource versions (open source; sold managed by cloud vendors) | B | a stale cached read is offered as an explicit choice: *"Clients that cannot tolerate this should not use this semantic"* | a specification |
| E | 11 | No source measures how often a git working-copy cell disagrees with HEAD under concurrent writers | E | none found | the only figure is ours (section 4), and N is one |

Decided on A (rows 2 and 3: fail toward refusal, and report a guarantee that cannot be met); shaped by B (row 7:
a named status, correction left to a person; row 7's false positives are why the READING is compared and not the
bytes). Rows 8-10 argue the other way and hold where staleness closes by itself and the reader chose it; neither
is true of a residue. Not fetched and not relied on: Bailis & Ghodsi 2013.

## 7. Reconciliation

- **Code** (what runs): the dispatcher and the close read one copy, the working copy. `build_index_at` and
  `vault_path.committed_bytes` already read the committed register, for the ratchet pin and gate mode.
- **Vault** (what was ruled): addendum 845 (F100 / CL-342): live readers read the working copy; a gate reads a
  committed copy. R-CL335-1 (addendum 819): the ratchet reads a pinned commit. Nothing rules what a live reader
  does when the two differ.
- **Research** (what is known): no source defends silently picking one copy; the conservative choice is refusal,
  and it has an availability price.

Where they disagree, and why. The code reads one copy where the research says a disagreement is reported: an
**unbuilt intent**, since the estate built the committed reader for gates and never joined it to the live
readers. The research's stronger routes (reconcile by version) assume metadata we lack: an **assumption that does
not hold here**, so the build holds and names instead of choosing. No document is stale.

## 8. Classification

Engineering (the row: owner eng, ruling "no"). No money, no venue order, nothing in the universe or compliance,
no §51 or §46.3 amendment, no append-only rewrite, no external send, and no new number in a decision path: the
comparison has no threshold. One policy does move: the dispatcher now skips a cluster it would have handed. That
is self-resolved under addendum 718 and reported as PROVISIONAL **R-CL890-1**: *a cluster holding a disputed
row is not handed, for build or research, until the copies agree*. Basis: chosen a priori on Saltzer &
Schroeder's fail-safe default and tested in section 5 (0 phantoms against 44 and 40). The alternative for
Hussain: hand it with a warning line.

## 9. Pre-mortem — assume this failed in a month: why?

1. **The line is printed and nobody acts**, as the LIMIT in the ledger was read twice and left. Then a truly
   open cluster stays held. Mitigation: the hold itself needs no reader, the line carries the two remedies, and
   it repeats at every dispatch and in the close's R. LIMIT, stated: nothing pages amos-assistant; a nightly
   question would, and is not built here (LEFTOVERS).
2. **Transient disputes cry at every dispatch** (a door row or a cell in the minutes before its commit) and the
   line is learned to be ignored. Today's count is zero on three readings; the rate over a week is not measured.
3. **The git read fails or is slow** (a vault lock, a `GIT_DIR` in the environment: `build_index_at` runs git
   without the scrubbed environment). Then the reading is `unread`, named as UNVERIFIED, and the working copy
   decides as before: no worse than today, and said.
4. **A hermetic test now reads the live vault** through `read_world` or `verify`. `verify` reads the copies only
   when it reads the live register itself; ten neighbouring test files, 337 tests, pass unchanged.
5. **A close that passed yesterday reds today** on a FIXED cell nobody committed. That red is correct, and it
   names the row and the remedy.

## 10. Break-test before adopting

- Reused holdout: none; the simulation's worlds are generated, and the one real incident is not fitted to.
- Hindsight labels: the simulation's truth is planted before any reader runs. The real incident's truth (HEAD
  was right) is known only afterwards, which is why the build does not choose a side.
- Small N per cell: ONE real disagreement on record. Stated; no rate is claimed from it.
- Uncounted trials: five simulation runs, all listed in section 5.
- Cost differences: about 1.7 s more per dispatch and per close (section 4). No trading cost is touched.
- A settled ruling it re-opens: none. Addendum 845 item 5 stands (the working copy is still read); CL-676 stands
  (a noted row's cell is the same in both copies, so the close still passes before its fold); R-CL658-1 stands
  (nothing is handed outside the batch, and a disputed cluster is not named OUTSIDE either); the 2026-11-12
  tier ruling stands.
- An existing module it duplicates: `tools/capability_inventory.py --check` on "working copy", "open_rows",
  "register head", "dispatcher", "committed register": no module compares the copies. `build_index_at` is
  reused, not rewritten. The vault register was searched for the mechanism's words: CL-335, CL-342, CL-376 and
  CL-737 are neighbours (which copy a TEST or the nightly reads; a working copy behind HEAD); none is this row.

## 11. Built

- `tools/fold_clusters.py`: `register_copies`, `RegisterCopies`, `CopyDisagreement`, `vault_head_index`.
- `adaptive_apex/governance/dispatcher.py`: `copies_view` (a seam), `pick_next(disputed=...)`, `read_world`
  (a row open in either copy keeps its cluster unfinished; a disputed cluster is skipped by name),
  `Reading.disputes`, `dispute_lines` printed by `render` and `hand_on_submit`.
- `adaptive_apex/governance/handoff_check.py`: `register_copy_notes`; `verify` counts a disputed row open;
  `check_rows` names both readings and the remedy, and says UNVERIFIED when the commit cannot be read.
- `tests/test_cl890_register_copies.py`: 4 plants RED on 74aece14 (run against `git archive` of it), each with
  its twin; the git path end to end on a planted vault.

**Agreement:** the three legs agree that a single-copy reader is wrong in both directions: code (section 1 and
the plants), our own measurement (the CL-292 incident; bytes differ daily while readings agree) and the
literature (rows 2, 3, 7). They DISAGREE on what to do with a disagreement: Dynamo and Demers reconcile by
version, which our copies do not carry, and the other-way sources accept the stale read where staleness closes
unaided, which a residue does not. So the build names and holds and does not choose, and its price (a held
cluster until one commit) is measured in section 5, not argued away.

## 12. LEFTOVERS

- Nothing pages when a dispute stands for days; it is printed at each dispatch and each close. A nightly health
  question over `register_copies` would close that. Not built: a new health question carries its own checklist.
- `id_registry.build_index_at` runs git without the scrubbed environment, so a `GIT_DIR` set by a hook makes the
  committed read fail (named as UNVERIFIED here, never silent).
- The four other readers of `open_rows` (`done_keys`, the wave views, `tools/assignments.py`, the board view)
  still read the working copy alone. They print; they do not decide a hand or a close.
