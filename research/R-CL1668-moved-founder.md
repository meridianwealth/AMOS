# R-CL1668 — the CL-505 gate's live arm I5 kept a founder that had LEFT its cluster in the founding set it derives from git, so a correctly re-pointed `founded_on` read RED and a stale one read GREEN (F27)

Session A11, worktree wt-A11, 2026-12-24. Cluster F27-FAULT-INTAKE (hand held by A11). Row CL-1668, logged
by A5 (the gate's author, F21 / CL-981) and routed to A11 by amos-assistant (A15's note, 2026-12-24
~02:55Z: "the mc_cl505 row went to A11"). A register row, so `scripts/fix_loop.py take` does not apply; the
drill's sections are kept here, as for CL-1602 (addendum 1950).

## Route (R4)

**The claim, with its file and quote.** `scripts/mc_cl505_mechanism_reading.py`, `live_compare`:
`if not f or hist[:len(f)] != f:` then `mismatch[c.key] = [list(f), list(hist)]`, where `hist` comes from
`history_founding`, whose docstring reads *"Each cluster's rows at its formation commit, or at the last
commit that rewrote its mechanism text"*, and whose loop only ever resets on `if s is None or s[1] != mech`.
No commit in which a row leaves `rows` changes `hist`.

1. **Our own cached data.** The gate's own run at e776a1c19, `research/data/R-CL1668/head_run.out`:
   *"live: 328 clusters over 844 commits; mismatch 2 ... written-for-folded tool 29 oracle 28; I5 False;
   P6 RED True (160 clusters); door prefix accepted False"*, verdict RED. Matches A5's measurement in the row.
2. **The failing thing's own docstring** (above): the derivation is formation-or-rewrite only. Silent on a
   row leaving.
3. **Provenance and its scope.** CL-505's research (`research/R-CL505-cluster-mechanism-reading.md`) fixed
   the derivation before any move-out rule existed; the move-out rule is later (Hussain's standing rule,
   ledger addendum 1798, 2026-12-21: a kept-kind row moves out into its own parked cluster).
4. **Who consumes the value.** The gate's verdict only (I5, `prefix_accepted`); `founded_on` itself is
   consumed by `fold_clusters.mechanism_reading` / `mechanism_lines`, which this row does not touch.
5. **The store that records what happened.** `tools/fold_clusters.py` at HEAD, F85's note: *"CL-286, this
   cluster's founding row ... moved to F350-IBKR-US-FEED-ENTITLEMENT; founded_on re-pointed to CL-711, the
   first remaining row. The mechanism above still names the entitlement"*. F360 (split 249b4161, then CL-1524
   moved back to F345 at f0ab0dfc) carries founded_on CL-1525..1544 without 1524.
6. **The ledger.** Addendum 1798 carries the move rule; nothing rules that a moved founder stays a founder.

**Answered at step 5:** the map is correct by its own recorded rule; the gate's derivation predates the
rule. Clause (a): the two owners (the map's move-out rule, the gate's founding derivation) contradict, and
that contradiction is the finding.

## Differential

- **G1 — the gate's derivation ignores departures** (this row). Separating evidence: both mismatches are
  exactly a founder that left (F85: `[['711'], ['286']]`; F360: `[[1525..1544], [1524, 1525..1544]]`), and
  the tool-vs-oracle difference is F85 alone, which the oracle skips because it mismatched.
- **G2 — the map is wrong: a move-out must not touch founded_on.** Refuted at step 5: F85's note re-points
  by design, and the map's mechanism view reads `founded_on` as the rows the mechanism is FOR; a founder
  parked in another cluster is not one of this cluster's rows, so `mechanism_reading` could not read it.
- **G3 — a second defect, found by the plants: a STALE map reads GREEN.** On HEAD, a map that keeps a
  departed founder in `founded_on` matches the frozen `hist` and passes I5
  (`test_a_departed_founder_left_in_founded_on_still_reads_as_a_mismatch`, RED on HEAD). Same cause as G1,
  so one build closes both.

## Gap (R3)

- **Missing:** a replay of the founding set that follows a row LEAVING a cluster, as the map's move-out rule
  does.
- **What the system does today in its absence:** every move of a founding row reads as a broken map (RED on
  a correct map, F85 and F360 today, and every future addendum-1798 move), and a map that forgot to drop a
  moved founder reads GREEN. The gate's red stops meaning the map is wrong.

## Classification

Not money, not a venue order, not the universe or compliance, not a §51/§46.3 amendment, not an append-only
rewrite, not an external send. **A NEW NUMBER in a decision path?** No number moves: a gate's replay of git
history. The row says `needs_ruling: no`. Engineering.

## Pre-mortem

Assume this fix failed in a month. Why?
1. A mover re-points `founded_on` to ALL remaining rows rather than the first: covered, the re-pointed set
   is the remaining rows and `live_compare` accepts any non-empty prefix of it.
2. A departed founder REJOINS: it stays out of the founding set (a join never widens it), so a map that put
   it back in `founded_on` reads as a mismatch. No instance; a stated limit.
3. A move and a mechanism restatement in one commit: the rewrite branch wins and founds the cluster on the
   rows then held, which is A3's re-founding practice (F-cluster note of 2026-12-18, "founded_on moves from
   ("778",) to the rows that remain, and the mechanism is restated"). Covered by a twin.
4. A commit that drops a row by mistake and a later one that restores it: the founder is lost from the
   replay; the map would then read as a mismatch, which is a true flag of the history.

## Research (graded)

| Grade | Source | Read | Quote | Bears on |
|---|---|---|---|---|
| A | Buneman, Chapman & Cheney 2006, "Provenance Management in Curated Databases", SIGMOD 2006, pp. 539-550, doi 10.1145/1142473.1142534, http://homepages.inf.ed.ac.uk/opb/papers/sigmod2006.pdf | full text, 12 pages; peer-reviewed, replication not checked (a research-leg agent fetched it, 2026-12-24; each quote here re-found in the pypdf text by this session) | *"Only provenance links of data actually present in the output of a transaction are stored; no links corresponding to temporary data deleted or overwritten by the transaction are stored."* | current lineage follows only what is still present after a delete: a founder that left is not a founder of the cluster now. Scope: tree-shaped databases updated by insert/copy/delete as they happen, no move operation (a move is copy plus delete), no notion of a group founder |
| A | (against, same paper) the same, sections on naive and hierarchical provenance and on archiving | full text | *"For naïve and hierarchical provenance, deletion simply adds provenance records."*; *"We believe that both provenance recording and archiving are necessary"* | the other way: a deletion must not erase the history. Met here: the history is git and the map's notes, append-only and untouched; the replay only changes which rows the gate expects in `founded_on` NOW |
| E | the map's own move-out rule, ledger addendum 1798 (Hussain, 2026-12-21) and its applications in `tools/fold_clusters.py` (F85 note; A3's 2026-12-18 re-founding note) | full text of each note | *"founded_on re-pointed to CL-711, the first remaining row"*; *"founded_on moves from ("778",) to the rows that remain, and the mechanism is restated"* | what a correct map does when a founder leaves; the two practices differ (first remaining row vs all remaining rows with a restated mechanism) and both must read GREEN |
| E (against) | F14's 2026-12-21 note in `tools/fold_clusters.py` | full text | *"founded_on untouched (CL-1156 is not a founder of F14 or of this cluster)"* | the other way: a move-out that must NOT touch `founded_on`; covered, a non-founder leaving changes nothing in the replay |

Decided on the map's own rule (E rows), which the replay must follow exactly; the A source shapes it (current
lineage drops a deleted member, the history is kept elsewhere) and does not decide it. Not read: Cheney,
Chiticariu & Tan 2009 (Foundations and Trends in Databases) and Buneman, Khanna & Tan 2001 (ICDT), not
fetched, NOT USED.

## Reconciliation

The **code** (the gate) derived founders from formation or rewrite only; the **vault/ledger** (addendum
1798) added move-outs later and the map applied them; there is no external **research** leg. Why they
disagreed: an **unbuilt intent** — the gate was written (CL-505, CL-981) before the move-out rule existed,
and no one replayed the rule in it. The reconciled picture is the map's: a founder that leaves the cluster
leaves the founding set.

## Measured on this tree

Derived from data: the live map and the 844 commits of `tools/fold_clusters.py` at e776a1c19, read by the
gate itself.

- **Before** (`research/data/R-CL1668/head_run.out`): mismatch 2 (F85, F360), tool 29 vs oracle 28, I5 False,
  door prefix accepted False, verdict RED.
- **After** (`research/data/R-CL1668/build_run.out`, record `build_run.json`, seeds 11, 505 and 20261224,
  300 worlds): *"live: 328 clusters over 844 commits; mismatch 0, not in history []; written-for-folded
  tool 29 oracle 29; I5 True; P6 RED True (159 clusters); door prefix accepted True"*, plants P1-P4 RED,
  I6 hermetic, verdict GREEN. The seeded worlds' counts are unchanged from the HEAD run (the replay only
  touches the live arm); P6 reads 159 clusters, not 160, because a cluster whose founders left is no longer
  over-claimed by the planted all-rows map in the same way.

## Simulation

**Simulation leg (planted run):** tests/test_cl1668_moved_founder.py

The plants are the simulation of this reading: no figure, threshold or policy moves, so no new `scripts/mc_*`
gate; the existing gate is re-run whole. Six tests over planted git histories (`_git` replaced, no
repository read): RED plants F85's shape (sole founder moved, re-pointed), F360's shape (one founder of
many moved), the stale map (departed founder kept, must read mismatch), and a join after a re-point (must not
widen); GREEN twins no move, and a mechanism restated on the remaining rows. On e776a1c19 (HEAD): 4 failed,
2 passed (`research/data/R-CL1668/plants_head.out`). After: 6 passed, with `tests/test_cl505_mechanism_reading.py`
22 passed together (`plants_build.out`).

## Break test (before adopting)

- **Reused holdout / hindsight labels:** none; the replay reads each commit as committed, in order.
- **Small N per cell:** two live instances (F85, F360); the plants carry both shapes and four more.
- **Uncounted trials:** one design built.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none; addendum 1798's move rule is followed, not changed.
- **An existing module it duplicates:** `fault_intake` refuses a JOIN that moves `founded_on` (line 885,
  *"the join moved a cluster's founded_on"*); it has no move-out replay. No duplicate.

### Break test F27-FAULT-INTAKE#1
- attack the check's own claim :: `tests/test_cl1668_moved_founder.py::test_a_departed_founder_left_in_founded_on_still_reads_as_a_mismatch` (the gate claims a mismatch means the map is wrong; on HEAD a stale map passed, RED in `research/data/R-CL1668/plants_head.out`)
- include files I did not write :: `research/data/R-CL1668/build_run.out` (the live arm over all 844 commits of `tools/fold_clusters.py`, 328 clusters written by every session)
- vary the world size :: `research/data/R-CL1668/build_run.out` (300 worlds on seeds 11, 505 and 20261224, and the gate's own 30-world determinism re-run)
- try the obvious fix and show it is wrong :: `research/data/R-CL1668/obvious_fix.out` (the row's "founded_on minus departed rows" in `live_compare` alone, `research/data/R-CL1668/obvious_fix.py`: still 1 mismatch, F85 `[['711'], []]`, because every founder left and nothing remains to compare)
- run it where I did not write the tests :: `tests/test_cl505_mechanism_reading.py` (A5's, 16 passed with the fix, `research/data/R-CL1668/plants_build.out`)
- reproduce on the unchanged code first :: `research/data/R-CL1668/head_run.out` (RED at e776a1c19, mismatch 2)
- walk it on the AST, not on a string :: `scripts/mc_cl505_mechanism_reading.py` `history_founding` (each commit's `Cluster(...)` calls read with `ast.parse` and `ast.literal_eval`, unchanged by this build)

**Agreement:** the map's record and the gate's own plants agree that a departed founder leaves the founding
set; they disagree only where the gate predated the rule. Where they still disagree: a founder that rejoins
is not re-founded by the replay, and no record says whether it should be.

## Limits

- A rejoining founder is not restored to the founding set (pre-mortem 2); no instance.
- The replay trusts each commit's `rows` as written; a dropped-and-restored row is lost (pre-mortem 4).

## RULINGS

RULINGS: none yet; none needed. No figure, threshold or ruling moves.
