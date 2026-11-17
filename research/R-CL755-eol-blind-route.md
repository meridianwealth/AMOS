# R-CL755 — the commit route reads bytes, not CR-folded text (F21-GOVERNANCE-TOOLING, CL-755)

Session A5, worktree wt-A5, 2026-11-17. Measured at HEAD ebd07830 (the working
line after `tools/worktree.py sync`).

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/safe_commit.py`
reads every path with CRLF folded to LF before any guard runs:

    def show(repo, commit, path): ... return r.stdout.replace("\r\n", "\n") ...
    def blob_text(repo, sha): return git(repo, "cat-file", "blob", sha).stdout.replace("\r\n", "\n")

so the line-drop guard, the stale-base guard, `lost_lines` and the `+a -r`
count all compare CR-blind. 660b60e5 (session A5) committed a ledger blob built
with `tr -d '\r'` and the route printed `MILESTONE_LEDGER.md  +1 -0`; git
records 103,730 insertions and 103,728 deletions.

1. Our own data: `git show 660b60e5^:MILESTONE_LEDGER.md` has 103,727 CR and
   `660b60e5:` 0 CR (the vault row, measured). It answers nothing about WHY the
   guards passed it.
2. The failing thing's own docstring: `plan` says the blob guard refuses "a
   line BOTH HEAD and the working tree carry that the blob drops". A line whose
   terminator changes is not "dropped" in folded text. **The docstring
   describes a text guard and makes no claim about bytes. Step 2 answers the
   claim: the route was built CR-blind, and the defect is a gap, not a
   regression.**
3. Provenance and scope: CL-103 (the stager's superset proof) and CL-238 (the
   merge-forward) were scoped to LINES. Neither claims byte fidelity.
4. Consumers: every session's commit; the shared tree's working copy
   (`commit_guard.sync_worktree` via `bring_shared_path`).

**Step 2 answered.** The second claim (the merge-forward) routes the same way:
`commit_guard.sync_worktree`'s docstring promises "keeps every line both sides
added", by multiset over `ln.strip()` lines. It says nothing of terminators or
blank lines, and it writes `merged.replace("\n", "\r\n") if crlf else merged`.

## 2. Differential

- **G1: the route compares folded text** (the row's hypothesis). Separating
  evidence: the census below finds 9 EOL rewrites in 691 routed path changes,
  all of them printed as small line counts.
- **G2: the blob was built wrong and the route is fine** (a builder error, not
  a route gap). Separated by 393c3618 (amos-assistant, a working-tree ledger
  commit, no blob, no `tr`), which re-terminated 103,051 lines LF -> CRLF
  unseen. The defect is not in one builder's tool.
- **G3: the merge-forward, not the commit, rewrote the shared copy.** Both are
  true, and they are separate mechanisms. A replay of the merge-forward on
  git's own bytes (4db40ed0 -> 660b60e5) added 212 CR to the working copy:
  the majority-ending re-encode. A second defect turned up during the replay:
  `merge-file` output was folded AGAIN (`_text`), so a lone-CR blank line
  `\r\r\n` (text `\r` after the first fold) came back as an empty line.

## 3. Gap (R3)

**Missing:** any reading of a commit's or a merge-forward's effect on BYTES.
**Today, in its absence:** a whole-file EOL rewrite of an append-only record
lands through the one route built to stop rewrites, reported as `+1 -0`. The
merge-forward re-terminates every LF line of a mixed-ending file to CRLF, and
collapses lone-CR lines. Working-tree commits then carry that drift into HEAD
(the six 1–71-line rewrites below).

**What the mechanism does that the check does not require:** it prints the
byte change of every path (bytes, CR count, lines re-terminated) on every
commit, dry runs included, so a committer SEES the byte change even where it
is allowed. The merge-forward keeps each line's own terminator rather than
merely refusing, so the shared copy stops drifting at the source. The
superset proof counts blank and lone-CR lines that the older check skipped.

## 4. Classification

Governance tooling (the commit route). Not money, not a venue order, not the
universe or compliance, not a §51/§46.3 amendment, not an external send. No
NEW NUMBER in a decision path: the rule is "any kept line re-terminated is
refused unless named", a zero tolerance chosen a priori (R1): an append-only
record has no legitimate silent EOL change, so no threshold can be tuned
against it. **Not an append-only rewrite:** the build changes no record. The
QUESTION of which EOL form the ledger should carry IS one (HALT class 5). It
is surfaced, not taken: amos-assistant asked for the four-step note before it
goes to Hussain, after CL-755.

## 5. Pre-mortem

Assume this failed in a month. Why?
- **False refusals stop routine ledger notes.** A working copy that has
  drifted (the shared tree's copy drifted twice on 11-17) is refused until it
  is healed. Mitigation: the refusal names the remedy (HEAD bytes plus your
  lines), `--allow-eol-rewrite PATH` makes a deliberate act possible, and the
  merge-forward no longer causes drift. Residual: an EDITOR that writes CRLF
  into an LF-majority mixed file still trips it, and that is correct.
- **autocrlf converts and the guard misfires on every CRLF working copy.**
  Measured no: `hash-object --path` gave the HEAD sha for both the ledger (CR
  stored) and `dispatcher.py` (LF stored, CRLF on disk). The comparison is
  blob to blob, after git's own filter.
- **Performance on the ledger.** An untrimmed diff did not finish a 400-commit
  replay in 590 s. `align` trims the common head and tail first, and the
  replay then finished.
- **The proof refuses a legitimate merge.** The tail piece of a file without a
  final newline may gain one (it is held to its text); a line the commit
  removed may go (counted per text from base -> committed). Both are planted.

## 6. Research (graded; quotes read from the primary pages)

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | git-config(1) `core.safecrlf`, normative (git 2.53 local docs) | "committing a file followed by checking out the same file should yield the original file in the work tree. If this is not the case ... Git will reject the file." | Git's own invariant is byte round-trip. The route must not be weaker than git about its own record. FOR refusing. |
| A | gitattributes(5) `text=auto`, normative | "If it is text and the file was not already in Git with CRLF endings, line endings are converted ... Otherwise, no conversion is done on checkin or checkout." | Explains why the ledger (stored with CR) is never normalised by the filter, so a CR-stripped blob is stored as given. |
| A | gitattributes(5), normative | "Line endings are normalized to LF in the index every time the file is checked in" (`text` set); and "the text files containing CRLFs should be normalized" | **AGAINST** preserving mixed endings: git recommends normalising, which would make every EOL question vanish. Not taken HERE: normalising the ledger is a wholesale rewrite of an append-only record (HALT class 5), Hussain's to rule. Recorded for the EOL-form note. |
| A | git-merge-file(1), normative | the exit is "the number of conflicts"; the merge is line-based with no EOL model | the merge reads bytes as given, so the caller owns folding exactly once |
| B | the 2026-10-17 CL-238 note (research/R-F21-commit-route.md) | the merge-forward verified "by multiset" | shaped the proof; extended from text multisets to RAW lines |

## 7. Reconciliation

- **Code** (what runs): every comparison folds CR; the merge-forward
  re-encodes to the majority ending and folds merge output twice.
- **Vault** (what was ruled): CL-103/CL-238 rule LINE supersets for an
  append-only record. "Append-only" (S6) is a byte promise in spirit.
- **Research**: git itself holds byte round-trip (safecrlf) and recommends
  normalisation.
- **Why they disagree:** an unbuilt intent. The superset rules were written
  in the line vocabulary of `difflib` and never extended to terminators. The
  research disagrees with preservation only because normalisation is a
  repository-level act that this estate cannot take silently. That is the
  EOL-form question, deferred.

## 8. Measured on this tree

- Census, own leg: `byte_change` over the last 400 route commits on the working
  line (git's record, read-only): 691 modified text paths, **9 re-terminate
  kept lines, all MILESTONE_LEDGER.md**: 660b60e5 (103,725), 6fc9e308
  (103,725, the repair), 393c3618 (103,051, LF -> CRLF, amos-assistant
  2026-11-16 18:42Z), 513b23c6 (71), e0f96f52 (35), and four of 1 line each
  (7ed71b49, cbefb20d, 61821c88, e44a4864). Every one printed as a small
  `+a -r`. The ledger carried 42–70 CR before 393c3618.
- **Correction to the CL-755 row's framing, from the census:** the row says
  660b60e5 stripped "103,727 CRLF endings" from the ledger, which is true of
  its parent. But the ledger was LF-majority until 393c3618 one session
  earlier, so the "repair" 6fc9e308 restored 393c3618's CRLF form, not the
  original. Neither is a ruling on which form is right.
- Merge-forward replay (`sync_worktree` on `git cat-file --filters` bytes,
  4db40ed0 -> 660b60e5 -> 6fc9e308 -> eaeb0668). HEAD code: CR 103,727 ->
  103,939 (+212 drift) on the first merge. Fixed code: 103,730, 103,731,
  103,732, i.e. one CR per added CRLF line and nothing else. The CL-616
  QUALIFICATION note is kept throughout.
- The shared tree on 2026-11-17 ~11:00Z: 103,938 CR against HEAD's 103,727,
  with the QUALIFICATION note absent. amos-assistant resynced it to HEAD at
  11:28Z and reported it had drifted again on endings only, which matches the
  +212 mechanism. Why the note itself went missing is not reproduced from a
  clean start. It is covered regardless: the raw-line superset proof refuses
  any write that loses a working-copy line the commit did not remove.

## 9. Simulation (replay)

No figure or threshold moves (§4), so no `mc_` gate. The replay legs in §8 are
the simulation: the census over git's own record, and the merge-forward over
git's own bytes, both with the HEAD code and with the fix. Scenario coverage
against the research: safecrlf's round-trip (covered: a path's bytes are
compared blob to blob). text=auto's no-conversion for CR-stored files
(covered: the ledger is compared as stored). Normalisation (deliberately
allowed through `--allow-eol-rewrite`, named in the message).

## 10. Plants

`tests/test_cl755_eol_guards.py`, 13 tests: 12 RED on HEAD ebd07830's three
source files, 1 twin GREEN on HEAD (`test_twin_head_bytes_plus_my_line_lands`).
All 13 pass on the fix. The plants are: the CR-stripped blob refused; a working-tree
EOL rewrite refused; a named rewrite lands and says so; the merge-forward keeps
each line's ending; a lone-CR line survives; a clean copy comes to HEAD byte
for byte; the proof refuses a lost blank line; a commit-removed line may go;
and the incident replayed on git's record (103,727 -> 0 CR, 103,725 lines).

## 11. Break test (step 14)

- Reused holdout / hindsight labels: the census is git's record, read once
  and not tuned against. The rule has no parameter to fit.
- Small N: 9 hits in 691. The rule is zero-tolerance, not estimated from them.
- Uncounted trials: one design (refuse plus a named override), one alternative
  considered and rejected (warn only: it is what the `+1 -0` already was).
- Cost differences: none (governance tooling).
- A settled ruling it re-opens: none. CL-103/CL-238 are extended, not changed.
  The EOL form of the ledger is NOT decided here.
- **A source that argues the other way, from inside the estate:** CL-110's
  `AppendOnlyMonitor` (research/R-I58-append-only-monitor.md,
  `scripts/mc_append_only_monitor.py`) was built to read an EOL flip GREEN,
  and counts RED on one as a false alarm. Its grounds (its own B row): "a byte
  comparison across that boundary measures the tool, not the record", which
  is the autocrlf checkout boundary. That is a READER's tolerance of how a
  working copy is checked out. This build governs a WRITE that changes the
  record's stored bytes. Different objects, both stand: the monitor is not
  touched. The concrete harm that separates them was measured:
  `git blame -L 100,100 HEAD -- MILESTONE_LEDGER.md` now names 6fc9e308 (the
  repair) for a line written months earlier. A whole-file EOL rewrite moves
  every line's attribution to the rewriting commit, and blame is what
  `commit_guard.revert_evidence` (S1/S2) and every history reader stand on.
- An existing module it duplicates: `tools/stage_ledger.py`'s CL-103 superset
  proof is line-level. `byte_change` sits beside the line guards in the one
  route (capability_inventory --check "line ending" / "eol": nothing in
  adaptive_apex/ reads terminators).

**Agreement:** code, vault and research agree that the route must not rewrite
an append-only record silently. They DISAGREE on the ledger's right EOL form:
git says normalise, S6 says never rewrite wholesale. That disagreement is the
deferred question, not this build.
