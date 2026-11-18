# R-CL842: the carried-set tool required one checkout's line ending

F118 / CL-842, session A7, worktree wt-A7, 2026-11-18. This is my own defect: I built `tools/carried.py` under
CL-753 (e0ba364c).

## Route

The defect claim. `tools/carried.py:32-41` at 761b8044 says
`return (json.dumps(doc, indent=1) + "\n").replace("\n", "\r\n").encode("utf-8")`, and
`load` refuses with `if _dump(doc) != raw: raise SystemExit("REFUSED: ... does not round-trip in its own format")`.

1. Our own cached data (step 1) answered it. `git ls-files --eol config/promotion_carried.json` reads as follows:
   - in wt-A7: `i/lf w/crlf`;
   - in the live tree at the same hour: `i/lf w/mixed`, with 7,549 bytes, 26 LF and 1 CRLF (line 25, `"seeded"`).

   On a CRLF checkout `carried.py stale` exits 0, so the refusal depends on the checkout and not on the file.
   The sealed lane's export takes `core.autocrlf` explicitly (`sealed_suite.py:232-241`), but the promotion's
   seq 13 and 14 list the round-trip node among their new failures (the register row's own measurement).
2. The tool's own docstring said "The file is written in its own format (1-space indent, CRLF)". That was the
   writer's checkout, stated as the format. Clause (a) applies: the owner of the bytes, git (`i/lf`), and the
   tool's docstring contradict each other, and that contradiction is the finding.

## Differential

- **G1: the tool's format contract is wrong.** It names a line ending that git does not keep.
  - Evidence for: `i/lf` in the index. The checkout differs per tree (CRLF, LF, mixed), and the tool passes only in the CRLF one.
- **G2: the repository should pin the file CRLF**, with `.gitattributes` `config/promotion_carried.json eol=crlf`.
  - Evidence against: no other config file is pinned, and nothing in the repo has `.gitattributes`. The promotion export and the live tree would each need re-checkouts, which the CL-167 rule forbids in the live tree (a checkout that rewrites files).
  - It would also make one file's line ending a repository rule in order to satisfy one tool's assumption.
- **G3: the live tree's mixed copy is the fault, and the fix is to re-normalise the working file.**
  - Evidence against: the export reads LF and fails too, so a mixed copy is not needed to reproduce the refusal.
  - Re-normalising the live copy fixes one tree for one day.

The evidence separates them: the LF export fails with no mixed file involved, which rules out G3. G2 would move
the repository to match the tool. G1 moves the tool to match the repository.

## Gap

What is missing: a format check that is independent of the checkout. Today, in its absence, `carried.py` refuses
in every LF or mixed working copy. That includes the live tree, where promotions and carries are acted on. The
documented route to retire a stale carry (CL-753) therefore cannot run there, and the round-trip node is red in
every promotion.

## Classification

This is engineering tooling. It involves no money, no venue order, no universe or compliance change, no §51 or
§46.3 amendment, no append-only rewrite, no external send, and no new number in a decision path. It is not parked.

## Pre-mortem

"This fix failed in a month: why?"

- (i) A future editor writes CRLF-only bytes with a different indent. The drift test catches that, because the
  check runs on normalised bytes and still refuses indent drift.
- (ii) An LF write into a CRLF worktree makes git report the file as modified. This does not happen: under
  `core.autocrlf=true` git normalises on add, and the content compares equal unless entries changed.
- (iii) A lone CR inside a JSON string survives normalisation. JSON forbids a raw control character in a string
  (RFC 8259 §7), so `json.loads` refuses that first.

## Research (graded)

| Source | Claim | Grade |
|---|---|---|
| git-config(1), `core.autocrlf` | "true" is the same as `text=auto` on all files with `core.eol=crlf`: the line ending is converted on checkout, and the index holds LF | A (primary, the tool's own specification) |
| gitattributes(5), `text` / `eol` | the repository keeps LF in the index, and the working-tree line ending is a per-checkout conversion | A (primary) |
| RFC 8259 §2 | CR and LF are insignificant whitespace between JSON tokens, so a line ending carries no JSON meaning | A (standard) |
| GitHub Docs, "Configuring Git to handle line endings" | **argues the other way**: pin line endings per path in `.gitattributes`, so every checkout holds the same bytes (G2) | B (GitHub sells the hosting whose diffs this tidies) |

## Reconciliation

- **Code.** The tool requires CRLF, and git holds LF.
- **Vault and record.** CL-753's ruling and research (R-CL753-carried-follows-fold.md) make the tool the fix route
  for stale carries, and say nothing about line endings. The CRLF requirement was therefore an unbuilt assumption,
  not a ruled one.
- **Research.** It says the line ending belongs to the checkout (A).
- **Why they disagreed.** This is the "stale document" kind of disagreement: the docstring recorded the writer's
  own checkout as a format.
- **Where the B source disagrees.** Pinning per path (G2) is sound for files that people diff, but it would change
  the repository and every checkout to satisfy one tool. The A sources say a parser need not care, and the tool
  is that parser.

## Own measurement

Measured on this tree and the live tree, 2026-11-18 (git ls-files --eol, and byte counts of the working file, as
under Route). Plants run on HEAD 761b8044's `tools/carried.py`: 3 of 4 new nodes FAILED
(`test_cl842_an_lf_checkout_loads`, `..._crlf_and_mixed_checkouts_load_too`, `..._a_write_emits_the_bytes_git_stores`);
the drift twin passed on both. With the fix: 10 collected, 10 passed (before: 6 collected, 6 passed).

## Simulation

Not owed. No figure, threshold or policy moves. The change is an encoding contract, and the plants cover every
checkout state measured: LF, CRLF and mixed.

## Break-test

- **Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences.** None apply: there is
  no statistic.
- **A settled ruling it re-opens.** None. CL-753's ruling made the tool the route, and this keeps it so.
- **An existing module it duplicates.** `health/benchmark._dump_like` detects a store's line ending, but it writes
  that ending back. Here the write is LF and only the check normalises. Writing LF is simpler, and it is the bytes
  git stores. That function is a row-store writer, not this file's writer, so nothing is duplicated.

## What the mechanism does that the check does not require

The round-trip test needs only that one checkout loads. The mechanism goes further:

- it defines the file's format as git's normalised bytes, so every checkout reads the same (live, export,
  worktree, mixed);
- it still refuses a real format drift;
- its writes emit what git stores, so the tool cannot create a mixed copy of its own.

**Agreement:** code (index LF), research (A: a line ending is the checkout's) and measurement (the refusal tracks
the checkout, not the file) agree on G1. They disagree with the tool's own docstring, which is now corrected by a
dated note.
