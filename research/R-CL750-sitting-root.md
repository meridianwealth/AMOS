# R-CL750 — the claim route and the board read the rulings sitting from a frozen copy of the ledger (F91 / CL-750)

Session A2, worktree wt-A2, 2026-11-17. The row was handed under batch B-4 (approved). It is a door row
(K05, logged by amos-assistant at b5ca0201). Built at base ebd07830. Research on record before this note:
none for CL-750. The nearest is CL-639's `adaptive_apex/governance/claim_readiness.py` docstring (the row
split this refusal prints).

## Route

The claim, with its file and quote: **a claim from a worktree is refused as "ruling-blocked" by a row the
live sitting already reads as RULED, and the refusal never says the tree is behind.** The quotes:

- `tools/fold_clusters.py` at ebd07830, `ruling_queue_ids`: `for i in RL.queue(str(REPO), vault)}`, where
  `REPO = Path(__file__).resolve().parents[1]` is the tree the code runs from.
- `tools/fold_claim.py` at ebd07830, `main`: `cells, held = _block_cells(hits, repo)`. `_block_cells` returns
  `RL._ledger_addenda(repo)`, the running tree's ledger again.
- The register row (vault `05-build/open-items.md`, CL-750): *"refused 'ruling-blocked by CL-694' while the
  same refusal read 'the sitting reads it RULED (ledger addendum 1250)'; wt-A4's HEAD dc1cb645 predated the
  note 82a29f34, and the claim went through after tools/worktree.py sync"*.

R4, in order:

1. **Own cached data.** The incident is reproduced on the record (see Own measurement). The ledger at
   dc1cb645 holds addenda up to 1247, while live holds up to 1269. Fed that ledger, `RL.queue` queues
   CL-718 and CL-736 (each RULED, citing an addendum the stale copy lacks) and misses ADD-1268.
2. **The failing thing's own docstring.** `ruling_queue_ids`: *"The ids the rulings sitting holds, read
   exactly as `--blockers` reads them."* `main`'s `--owed` block: *"The sitting's queue is the live record."*
   The function's stated purpose is the LIVE sitting. Its root argument is the code tree.
3. **Provenance and its scope.** `REPO` was correct when every reader ran in the one live tree. Two later
   rulings changed that scope without moving the reader: §28.F's worktrees (each holds its own HEAD's
   ledger) and CL-244's releases (each holds its build commit's ledger, frozen).
4. **Who consumes the value.** Four consumers: the claim refusal (`fold_claim.main`), the dispatcher
   (`adaptive_apex/governance/dispatcher.py:577`), assignment health's `waiting_on_ruling`
   (`adaptive_apex/health/assignment_health.py:500`), and the board's `--blockers` / `--owed` views. The
   dispatcher and assignment health run from the RELEASE. **This step answers it, and widens it:** the
   defect is not only a worktree's. The standing loops read a ledger frozen at the release's commit.
5. **The store that records what happened.** The sitting itself, `scripts/loop_alerts.py:44-47`:
   `_live_root_default()` returns `live_root(ROOT)`, and the daemon calls `RL.queue(root)` on it
   (`adaptive_apex/alerts/telegram.py:378`). The sitting reads the live root. Its four consumers do not.

Answered at step 4, confirmed at step 5. The claim survives as a contradiction between two owners
(clause (a)): the sitting and its consumers read different ledgers, and that contradiction is the finding.

## Differential

- **G1: the readers resolve the sitting at the code tree instead of the live root (the root reading).**
  Predicts that a release, which no session syncs, shows the same divergence. Measured: it does, and it
  is worse (below).
- **G2: the refusal's wording is the defect (the row's surface reading).** It does not name staleness or
  the sync route. It predicts a message fix is sufficient. Refuted by the release measurement: the
  dispatcher and assignment health print no refusal, yet they mis-read four rows and miss eighteen items.
  A message fix leaves them wrong.
- **G3: the session should have synced first, and the tool is right.** Refuted by the docstrings at step 2.
  The function claims to read the sitting, and the sitting is live. A claim's readiness is a question
  about now. A tree's age changes the code a build stands on, not whether he has ruled.

G1 stands. G2 is a symptom of G1, and its staleness note is still worth adding, because a behind tree also
builds on old code. G3 is refuted.

## Gap

**What is missing:** one root for "the rulings sitting" shared by the sitting and every reader of it. The
readers already use that root for the claims ledger (`fold_claim.main`: *"the claims ledger is the LIVE
tree's"*, F119 / CL-428), but not for the sitting.
**What the system does today in its absence:** each reader resolves the sitting at the tree its code runs
from. From a worktree behind master, a RULED row whose ruling-note postdates the tree reads as queued, so
the claim is refused, and the refusal's own clause (read from the live vault) says RULED. From the current
release (b88fad4, 2026-11-11), the dispatcher treats CL-656, CL-697, CL-718 and CL-736 as ruling-blocked,
and the sitting's eighteen newer ledger items are invisible to it. Nothing tells a session its tree is
behind.

## Classification

Not in the delegation interval. It touches no money, venue order, universe or compliance, and amends
nothing in §51 or §46.3. It rewrites nothing append-only, sends nothing externally, and adds no number to
a decision path: no new parameter, only the root a reader resolves. The register row reads "eng | no".
Engineering.

## Pre-mortem

Assume that in a month this proves wrong. Why?

1. **The live tree's ledger holds an uncommitted peer addendum that later fails to land**, so a claim is
   granted on a ruling that is not on the committed record. The sitting already reads that same working
   copy, so the claim and the sitting now agree, and a vanished addendum is a separate fault for both. The
   CL-103 superset proof makes a dropped addendum rare. Accepted, and stated here.
2. **A test runs `ruling_queue_ids` against the live estate.** Checked: every test that touches it stubs it
   (`test_cl707_deferred_board_view`, `test_f27_door_and_views`, `test_wave_claims`). The new tests stub
   `live_root` and `RL.queue`.
3. **`live_root` raises in a release with a broken stamp.** The readers already handle an unreadable sitting
   (`fold_claim` refuses, `dispatcher` records `err`, `assignment_health` treats it as empty). A raise from
   `live_root` goes down the same path. It is not silently swallowed into the code tree.
4. **The behind-note's git call hangs or fails.** It has a timeout. On failure it prints that the tree's
   position could not be read, never silence (R4(b)).

## Research (graded)

| Source | Grade | What it says | Used for |
|---|---|---|---|
| Terry, Demers, Petersen, Spreitzer, Theimer, Welch, "Session Guarantees for Weakly Consistent Replicated Data", PDIS 1994 | A (peer-reviewed; the guarantees are replicated across Bayou and later systems) | *Monotonic reads* and *read-your-writes*: a client that has seen a write must not later read a replica that lacks it. | The session saw RULED in the sitting, then read a replica (its tree's ledger) that lacked the ruling. That is exactly a monotonic-reads violation. The fix routes reads to the copy that holds every write. |
| Bailis, Venkataraman, Franklin, Hellerstein, Stoica, "Probabilistically Bounded Staleness for Practical Partial Quorums", PVLDB 5(8), 2012 | A (peer-reviewed; measured on production traces) | A read from a lagging replica is stale by an amount that can be bounded and must be stated. An unbounded lag is a correctness risk, not a performance detail. | The release's lag is unbounded: it lasts until the next adoption (six days here). That rules out "tolerate the lag" for the standing loops. |
| git-worktree(1), the git manual | A for git's own behaviour (it is the specification; nothing sold) | Each linked worktree has its own HEAD and index, so tracked files reflect that worktree's commit. | Establishes that a worktree's MILESTONE_LEDGER.md is a snapshot, by design. |
| **Arguing the other way:** Bazel documentation, "Hermeticity" | B (practitioner, self-published by Google, which sells Cloud Build and Remote Build Execution) | A build should read only declared, versioned inputs, so it is reproducible. Reading live state breaks reproducibility. | It applies to CODE behaviour, and the estate honours it there (CL-244 freezes code in a release). Readiness is not a build output. It asks "has he ruled, now?", and a reproducible wrong answer to that is still wrong. |
| **Arguing the other way (own record):** CL-244's release model, *"build a release from a COMMIT"* (CLAUDE.md, standing instruction) | D (our own ruling text) | Freeze what the standing loops run. | The release also freezes the ledger, but only as a by-product of being a git tree. The ruling freezes code. The live record already lives outside the release (`live_root`'s stamp names it, and the sitting reads it there). |

**Decide on A:** read the sitting where its writes land. Terry et al. say this directly, and Bailis et al.
rule out tolerating the release's lag. Hermeticity is honoured where it applies (code) and does not
reach a question about the present.

## Reconciliation

- **Code** (what runs): the sitting reads `live_root`. Its four consumers read the code tree.
- **Vault and ledger** (what was ruled): §28.F put sessions in worktrees, CL-244 put loops in releases,
  and F119 / CL-428 already moved the claims ledger to the live root for this reason. The docstrings say
  the readers read "the live record".
- **Research**: route reads to the replica that holds every write, or bound and declare the lag.
- **Why they disagree:** **an unbuilt intent.** CL-428 moved the claims ledger to `live_root` and left the
  sitting's root where it was. Each later move (worktrees, releases) widened the gap without changing the
  reader.

## Own measurement

Measured on this tree, derived from data: the live vault register, the live ledger at
C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod, wt-A4's ledger at dc1cb645 (via `git show`), and the
current release's ledger. Read only. The script is in Appendix A.

| Ledger the queue was fed | Newest addendum | Items | Wrongly queued (RULED live) | Missing (live items) |
|---|---|---|---|---|
| live tree | 1269 | 168 | — | — |
| wt-A2 just synced (ebd07830) | 1269 | 167 | none | WO-2026-09-09-0003 (a live data/ work order a worktree cannot see) |
| wt-A4 at dc1cb645 (the incident) | 1247 | 168 | CL-718, CL-736 | ADD-1268 |
| releases/current (b88fad4, 2026-11-11) | 1126 | 154 | CL-656, CL-697, CL-718, CL-736 | 18 ledger items: ADD-1127 … ADD-1268 |

CL-694, the incident's own row, no longer reproduces: it has since been ruled on later addenda. The
mechanism is shown on the rows that do reproduce. **The release row is the larger finding.** For six days
the dispatcher's readiness and assignment health's `waiting_on_ruling` have read four ruled rows as
blocked.

## Simulation

**No Monte Carlo is owed.** No figure, threshold or decision policy moves. The change is which copy of
the record a reader opens. The scenario check is the plants: the incident (a worktree behind the live
head), the release (a frozen ledger), and the healthy twin (a synced tree, where the verdict is unchanged).

## Break-test before adopting

- **Reused holdout / hindsight labels / small N / uncounted trials:** not applicable. No statistic is
  computed.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. It extends F119 / CL-428's own move (the claims ledger to the
  live root) to the sitting. CL-244 freezes code, and no code moves at runtime.
- **An existing module it duplicates:** none. It reuses `live_root` (the sitting's own resolver) and
  `live_root._git_head`. `tools/capability_inventory.py --check sitting` and `--check behind` list no
  staleness helper for trees. The `merge-base` helpers in `promotion.py` and `safe_commit.py` answer
  ancestry, not how far behind.

**Agreement:** the three legs agree on the fix. The code's own docstrings, the CL-428 precedent and the
replication literature all say to read the record where it is written. They disagree in time only: the
readers lagged two topology rulings. The one tension, hermeticity, resolves by scope: it governs code, not
a question about the present.

## What the mechanism does that the check does not require (R3)

The row's check is satisfied by one refusal not contradicting itself, plus a printed sync route. The
build goes further:

1. It moves the ONE resolver (`ruling_queue_ids`, plus the board's two inline readers onto
   `sitting_root()`). The dispatcher and assignment health, which run from the release and which the row
   never named, read the live sitting too.
2. The refusal's row clauses are read against the live ledger's addenda. The refusal's two halves now read
   one record.
3. Any claim from a tree behind the live head is told so, with the number of commits and the sync command,
   granted or refused. A behind tree builds on old code even when no ruling is involved.

## Appendix A — the measurement script (read-only)

```python
import sys; sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A2")
from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance.vault_path import vault_root
LIVE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
v = str(vault_root())
a = {i.id for i in RL.queue(sys.argv[1], v)}; b = {i.id for i in RL.queue(LIVE, v)}
print("stale", len(a), "live", len(b)); print("only stale", sorted(a - b)); print("only live", sorted(b - a))
print("held stale max", max(RL._ledger_addenda(sys.argv[1])), "live max", max(RL._ledger_addenda(LIVE)))
```

Run on a directory holding only `git show dc1cb645:MILESTONE_LEDGER.md`, and on
`C:\dev\AdaptiveApex\releases\current`.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Terry, Demers, Petersen, Spreitzer, Theimer, Welch, "Session Guarantees for Weakly Consistent Replicated Data", PDIS 1994 (line 100) |
| A | Bailis, Venkataraman, Franklin, Hellerstein, Stoica, "Probabilistically Bounded Staleness for Practical Partial Quorums", PVLDB 5(8), 2012 (line 101) |
| B | **Arguing the other way:** Bazel documentation, "Hermeticity" (line 103) |
