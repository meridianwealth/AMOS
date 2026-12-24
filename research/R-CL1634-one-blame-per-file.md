# R-CL1634 — the revert guard blames a file once per landing, not once per hunk

Session A13, 2026-12-23, F345-SETTLED-RESIDUAL-BACKLOG (hand #2), row CL-1634 (eng, no ruling).
Built on dd7a38ef8. Evidence under `research/cl1634/`.

## 1. Route (R4)

**The claim, with its file and quote.** A vault landing holds the estate's one landing turn for 25+
minutes because `adaptive_apex/governance/commit_guard.py` `revert_evidence` runs one blame per hunk:

    for tag, i1, i2, j1, j2 in ops[:MAX_HUNKS]:
        ...
        intro = _blame(repo, head, path, dropped[0] + 1, dropped[-1] + 1)

and `_blame` is `_git(repo, "blame", "--porcelain", "-L", f"{lo},{hi}", commit, "--", path)`.

1. Our own cached data: the row's own measurement (safe_commit pid 7648, landing 586a4db0 + 99
   declarations, one `git blame -L n,n` child per changed line, 15-20 s each) and section 3 below.
2. The failing thing's own docstring: `MAX_HUNKS` "At most this many changed hunks of one file are
   blamed ... a file past it is reported as truncated, never as clean". The bound is declared as a cost
   cap; nothing in the docstring says per-hunk calls are required for correctness.
3. Provenance and its scope: `MAX_HUNKS = 60` "Chosen a priori: the largest commit replayed (300
   commits, 886 file modifications) changed fewer hunks than this" — replayed on the code repo, not on
   the vault register, whose batched record work (declarations, status cells) routinely exceeds 60.
   Clause (c): the scope explains why 60 was thought enough, never that a 99-hunk landing is checked.
4. Consumer: `adaptive_apex/governance/safe_commit.py` line 587, inside the landing, for every path; on
   truncation it prints "only the first were read for reverts" and lands anyway.
5. Store of what happened: the row's measured pid trace; the live landing queue (A6 and others refused
   for the whole hold, amos-assistant's report 21:22:36Z).
6. Ledger: no ruling on the guard's cost; CL-238 built it (F21, `research/R-F21-commit-route.md`).

The step that answered: 1 and 3. The defect claim SURVIVES.

## 2. Check what exists

`tools/capability_inventory.py --check blame`: 10 modules. Read:
`governance/role_cases.py::_blame` already passes many `-L` ranges in ONE `git blame -w -M` call (the
SZZ reviewer cases) — the technique exists in the estate; its signature (counts per sha, `-w -M`) is not
the guard's (commit times, plain blame, per-range attribution), so it is a precedent, not a module to
import. `governance/done_index.py` caches a whole-file `blame -w -M` on disk by (commit, path)
(CL-1024); a landing's HEAD is new every landing, so that cache would miss every time here.

## 3. Measure on our stores

Vault register `05-build/open-items.md` at vault HEAD cc4cc5d (2479 lines, ~4 MB), this machine:

| blame | seconds |
|---|---|
| `-L 1265,1265` (a recent line) | 0.65 |
| `-L 1282,1282` | 0.7 |
| `-L 2100,2105` | 5.2 |
| `-L 300,300` (an old line) | 26.9 |
| `-L 2170,2170` | 0.8 |
| the five above, **one call each, summed** | **34.4** |
| the five above in **ONE** call | **26.7** |
| the **whole file**, one call | **28.5** |

Derived from data: a blame's cost is the walk to the OLDEST line in its ranges, paid once per call,
not per range. N scattered hunks on the register cost roughly N old-line walks today, and at most
one whole-file blame batched.

Replay of the real 99-cell landing (vault 41616521 over its parent 586a4db0), read-only,
`research/cl1634/replay_landing.py`: see section 10.

## 4. Differential

- **G1 — per-hunk calls (the claim).** Cost = sum over hunks. Predicts: batching collapses the cost to
  ~one walk. Evidence: section 3, sum 34.4 s vs one call 26.7 s; the full file 28.5 s bounds any batch.
- **G2 — blame is inherently slow on the register (history depth).** Cost = one walk of ~27 s
  regardless. Predicts: batching does not help a single-hunk landing. Evidence: the single old line
  alone costs 26.9 s. G2 is REAL but is the floor, not the 25-minute hold: it explains ~30 s, G1 the
  rest. A cache or `--incremental` cannot remove G2 inside a landing whose HEAD is new each time.
- **G3 — the 60-hunk truncation (a correctness gap the cost cap created).** Past 60 hunks the guard
  stops reading and lands; a revert in hunk 61+ passes unseen. Plant P2 reproduces it on HEAD.

Separating evidence: G1 vs G2 by the sum/one-call table; G3 by plant P2 on HEAD.

## 5. Gap (R3)

**Missing:** a way for the revert guard to read every changed hunk of a file at the cost of one
history walk. **Today, in its absence:** it pays one walk per hunk (25+ minutes for a 99-cell
landing, holding the landing turn every commit in the estate waits on), and to cap that cost it stops
reading after 60 hunks, so a larger landing is checked only in part and lands anyway.

**What the mechanism does that the check does not require:** it removes the truncation (every hunk is
read, in any landing size), so the guard's coverage no longer trades against its cost; the plant asks
only for the call count.

## 6. Classification

Not money, an order, the universe or compliance; no §51/§46.3 amendment; no append-only rewrite; no
external send. A number in a decision path? `MAX_HUNKS` is RETIRED (removed bound: coverage widens,
nothing newly passes); `BLAME_RANGES_PER_CALL = 1000` is chosen a priori from the Windows command-line
cap (32,767 characters; one `-L lo,hi` at most 20 characters with seven-digit lines) and changes
how many processes run, never what is read. Engineering, no ruling.

## 7. Pre-mortem

Assume it failed in a month. (a) The porcelain parse maps a line to the wrong range — guarded by T1,
which compares every range's batched reading with the per-range `_blame`. (b) `committer-time` appears
only at a sha's FIRST appearance in porcelain output; a batched parse that read times per range would
give 0 for a sha first seen in an earlier range — the parse reads times over the whole output (T1
exercises shas shared across ranges). (c) A file with thousands of hunks exceeds the command line —
chunked at 1,000 ranges. (d) One failed blame now voids every range (was: one) — a failed blame fails
the same way for every range of one path at one commit (path absent at HEAD), so nothing is lost that
the per-hunk loop read. (e) Overlapping ranges — git allows them (section 8); dropped-line ranges from
distinct opcodes never overlap anyway.

## 8. Research, graded

| Grade | # | Source | Finding |
|---|---|---|---|
| A | S1 | git-blame documentation, git 2.53.0 (installed `share/doc/git-doc/git-blame.html`), full text | "`-L <start>,<end>` ... Annotate only the line range given by <start>,<end> ... **May be specified multiple times. Overlapping ranges are allowed.**" One invocation over many ranges is supported behaviour, not a trick. |
| A | S2 | the same page, "THE PORCELAIN FORMAT" | each line's header carries "the line number of the line in the final file"; "two lines that are blamed to the same commit will both be shown, but the details for that commit will be shown only once". Hence map by final line number and read committer times over the whole output, never per range. |
| D (own measurement) | S3 | our own measurement, section 3 | the cost is the oldest-line walk per call: one call over five ranges 26.7 s vs 34.4 s summed. |
| D | S4 (argues the other way) | the same S3 table, single old line 26.9 s | batching cannot beat one history walk: a one-hunk landing touching an old row still costs ~27 s. The fix removes the multiplier, not the floor; G2 stays and is stated. |

Decided on A (S1, S2) for correctness and D for the cost model. No B or C source used.

## 9. Reconciliation

Code: per-hunk blame, cap 60. Vault: the register's bulk record work is ruled routine (F345 / CL-1459,
1,410 declarations) and landed in <20-cell pieces only to dodge this cost (CL-1634 row). Research: git
supports many ranges in one call. They disagree because the cap's provenance was measured on the code
repository (section 1 step 3) and never on the register — an assumption carried outside its scope.

## 10. Simulation / replay leg

**Simulation leg (planted run):** tests/test_cl1634_one_blame_per_file.py

No figure, threshold or policy in a decision path moves (section 6), so no `mc_` gate; the leg is a
replay on the shipped path. `research/cl1634/replay_landing.py 41616521 old|new` runs the HEAD
dd7a38ef8 guard and the built guard on the real 99-cell landing, `mtime=None` as the blob landing had.

- new: `replay_41616521_new.txt`
- old: `replay_41616521_old.txt`

(results in section 13)

## 11. Break-test before adopting

- reused holdout / hindsight labels / small N per cell: no labels or fitted figure; T1 compares every
  range against the oracle (the per-range blame) on a 7-commit history, 27 ranges.
- uncounted trials: one design, no variants tried.
- cost differences: the cost is the point; measured (sections 3, 13).
- a settled ruling it re-opens: none — CL-238's S1/S2 semantics are unchanged (18/18 of
  `tests/test_commit_guard.py` pass on the build).
- an existing module it duplicates: `role_cases._blame` does multi-range blame for a different reading
  (counts, `-w -M`); importing a research reviewer module into the commit route would couple the
  landing to it. Kept separate, cited as precedent.

## 12. Plants

`tests/test_cl1634_one_blame_per_file.py`: P1 (3 hunks -> 1 blame call), P2 (a revert in hunk 79 is
seen, not truncated), twins T1 (per-range equivalence) and T2 (70 honest hunks: no hit, whole, one
call). On HEAD dd7a38ef8: 4 collected, 4 failed (`research/cl1634/plants_on_head_dd7a38ef8.txt`). On the
build: 4/4, with `tests/test_commit_guard.py` 22/22 together.

## 13. Results and agreement

Replay of the real 99-cell landing (vault 41616521 over 586a4db0), same machine, read-only:

| guard | blame calls | seconds | truncated | hits |
|---|---|---|---|---|
| HEAD dd7a38ef8 (per hunk) | 60 | **1,701.0** (28 min) | **True** (hunks 61+ never read) | none |
| built (one per file) | 1 | **55.1** | False | none |

The old run reproduces the row's 25+ minute hold and its truncation on the very landing it names;
the built guard reads every hunk in ~3% of the time and reaches the same verdict on the 60 hunks both
read. (The old run shared the machine with the focused suite for part of its time, which inflates it
somewhat; the new run did not. The sum-vs-max table in section 3 is the uncontended measure.)

Focused set (`tools/suite_time.py focused --paths adaptive_apex/governance/commit_guard.py
tests/test_cl1634_one_blame_per_file.py --run`, 14 files incl. loop and store-write censuses):
focused: 168 collected, 164 passed, 4 failed — each failure a scratch-git setup error (`git init` /
`git add -A`: "failed to insert into database") under load, before any guard code; the 4 rerun alone:
4 collected, 4 passed (`research/cl1634/focused_build.txt`, `focused_rerun_4.txt`).

**Agreement:** the three legs agree — the code ran one walk per hunk and stopped at 60, git's normative
documentation supports many ranges in one call, and our store measures one call's cost as one walk
(26.7 s for five ranges, 55 s for the 99-cell landing against 1,701 s). Where they DISAGREE is the
floor: no leg offers a way below one history walk (~27-55 s on the register) inside a landing, so G2
stays open and is named, not claimed fixed. The 60-hunk provenance disagreed with the vault's own
workload (section 9), which is the defect's cause.

**Left, stated:** G2 (the one-walk floor on the register, ~30-55 s per vault landing touching an old
row) is not built against; it is history depth, and the landing's HEAD is new each time, so a
per-commit cache cannot hit. No row is logged for it: a ~1 minute floor does not starve the turn the
way 28 minutes did, and F232-COMMIT-STARVATION owns the turn's budget.
