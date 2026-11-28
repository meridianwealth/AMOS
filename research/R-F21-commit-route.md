# R-F21 — the commit route's bytes: pin, revert evidence, working-tree sync, pre-landing census, the vault, and one block written twice

*F21 `GOVERNANCE-TOOLING`, second fold, session prod-49, 2026-10-17. Rows CL-155, CL-238, CL-241,
CL-275, CL-302 (and CL-303, CL-304, logged by this fold). Code: `adaptive_apex/governance/commit_guard.py`
(new), `adaptive_apex/governance/safe_commit.py`, `tools/safe_commit.py`,
`adaptive_apex/governance/gate_report.py` (`in_place_writers(sources=)`; declarations). Tests:
`tests/test_commit_guard.py` (17), `tests/test_addendum_citations_are_quote_verified.py` (+1). Gate:
`scripts/mc_f21_commit_route.py`, record `artifacts/mc_f21_commit_route_2026-10-17/`. Also the
SR 11-7 independence record that row L11's done-when asks of engineering (§9), after Hussain ratified
R-F21-1 (ledger addendum 775).*

## 1. Route (R4) — each defect claim with its file and quote, and the step that answered

- **CL-302.** `tools/safe_commit.py` read a from-worktree path at commit time: `sha = git(repo,
  "hash-object", "-w", f"--path={p}", full)` inside `plan`, which the real run calls afresh, so the dry
  run's review bound nothing. Step 2 (the module's own docstring: *"content comes from the working
  tree"*) answered: the behaviour is as written, so the claim SURVIVES as a defect. Measured instance:
  b1aa9a2 (`git show b1aa9a2 -- CLAUDE.md`, 29 added lines, 22 of them another session's with `{N}`).
- **CL-238.** `adaptive_apex/governance/safe_commit.py` docstring: *"never stashes, never touches the
  working tree"*, and `lost_lines` runs only `if base_sha is not None and base_sha != expected`. Step 2
  answered as for CL-302: written behaviour, surviving claim. Live instances measured today (§5).
- **CL-241.** `tools/safe_commit.py` line 117 at HEAD: `repo = str(repo or REPO)`, with no CLI option. Step 2.
- **CL-275.** `adaptive_apex/governance/gate_report.py` `in_place_writers`: *"TRACKED `scripts/mc_*.py`
  gates"* read by `git ls-files`, so a builder's working-tree run cannot see its own new gate (CL-156,
  by design). Step 5 (the store of what happened, git history) answered with two fresh instances:
  110bc40 and 81d65f1, both carrying `Commit-Route: safe_commit`, both turning the census tests red.
- **CL-155.** `tests/test_addendum_citations_are_quote_verified.py`: `new = duplicated -
  DUPLICATED_ADDENDUM_NUMBERS`, and 535 is not in the set. Step 6 (the ledger) answered why: the two
  copies differ by one trailing blank line; `git log -S` puts the first copy in 9c740b1 (04:42, a note
  on 536 carrying the G32 block as a travelling addendum) and the second in c7088f7 (04:59, the G32
  session's own HEAD-plus-slice stage) — CL-103's mechanism, since refused by `ledger_stage`.

## 2. Differential — at least two candidate gaps each, and what separated them

| row | candidate A | candidate B | what separated them |
|---|---|---|---|
| CL-302 | the committer did not read the diff | the route commits bytes nobody reviewed | the dry run printed `+7 -0`; the commit landed `+29`: the review was done and was of different bytes (B) |
| CL-238 | sessions commit stale copies carelessly | the route leaves the tree stale and then accepts its revert | the measured stale copies match no commit's version and lack exactly the lines blob commits added (B); 4 of 886 replayed file modifications were accidental reverts that each needed a "Restore" commit (§5) |
| CL-275 | the census is too strict | it runs only after landing | both live findings are genuine undeclared sites, refused by the same predicate run before landing (B) |
| CL-155 | a number issued twice (a collision, like 316/454) | one block appended twice | copies identical but for one blank line (B) — so the 316/454 blanket grandfathering would be the wrong shape |

## 3. Gap (R3) — what is missing, what the system does today, and what each mechanism does beyond its check

- **Missing: a binding between what a committer reviewed and what lands.** Today: whatever is on disk
  at the instant of `hash-object`. Built: the dry-run PIN; it also refuses a path the dry run did not
  hold, and it makes the review step obligatory for the shared write set — beyond what CL-302's single
  CLAUDE.md instance requires.
- **Missing: any knowledge, in the route, of which committed lines the working tree never received.**
  Today: none without a base. Built: revert evidence from git's own record (S1, S2), the route's own
  record of unsynced lines (UNSYNCED), and the working-tree merge after a blob commit. The merge goes
  beyond any check: it removes the stale state at its source.
- **Missing: the census before landing.** Today: red after landing, for everyone. Built: the same
  predicate, with the commit's own declarations, on HEAD's and the commit's trees, refusing only the
  difference — and it reads all three censuses, not only the one the row names.
- **Missing: a route for the vault.** Built: `--repo`.
- **Missing: a duplicate that is held to being a duplicate.** Built: the re-append identity check.

## 4. Classification (the delegation interval)

No money, venue order, universe or compliance act; no §51/§46.3 amendment; nothing rewritten in an
append-only file (`safe_commit.py`'s docstring sentence is struck in place, not deleted); no external
send. It changes the procedure every session lands its work through — not a HALT class, but a
governance-procedure change, so every policy choice is a SELF-RESOLVED PROVISIONAL sent to
amos-assistant (§10). No new number enters a decision path; the two numbers introduced (S1's 2 s
margin, `MAX_HUNKS` 60) carry their R1 basis in the code.

## 5. Measured on this tree (D)

- **Live stale copies, 2026-10-17:** `tests/test_one_register.py` on disk (mtime 17:18:26 on 10-16)
  drops one line HEAD's 4fefcef (17:19:21) wrote — S1 fires, S2 does not. The vault register's working
  copy holds the CL-289 and CL-292 Status cells as OPEN against HEAD's FOLDED/FIXED — S2 fires (the
  text is what e5f5803 and 39d5649 replaced), S1 does not (the file was re-saved later). Each signature
  alone catches some; together 3 of 3.
- **Replay of S2 over 300 commits / 886 file modifications (this repository):** 10 flagged; all 10 are
  real reverts. 4 accidental (8482b47 on three files, 3ac1d95 — each later named "reverted by
  accident" by a restoring commit); 6 deliberate (the two restores, cf3a9a7 moving a rule, a regenerated
  view). Precision for "this commit reverts committed text" 10/10; the deliberate share needs one
  `--allow-revert` flag (0.7% of file modifications).
- **Census replay:** run before landing on their own trees, 110bc40 and 81d65f1 are each refused naming
  exactly the file that turned the suite red (~20 s per commit touching code). Run on THIS fold's own
  files, it refused them twice before they landed: once for an inherited finding read as new (a census
  that ran on one tree only — fixed: like with like), once for my own undeclared sites (declared).
- **Vault:** 100 commits since 2026-10-09, 1 carrying the route trailer (CL-304).
- **Baseline suite:** 9,323 collected, 9,302 passed, 13 failed, 8 skipped (one deselected, 3/3 serially).

## 6. Research (graded; quotes read from source — `scratchpad/lit_f21.md` carries the full table)

| G | Source | Finding | Used how |
|---|---|---|---|
| A | Bishop & Dilger 1996, *Computing Systems* 9(2) p.132 | "A TOCTTOU flaw occurs when a program checks for a particular characteristic of an object, and then takes some action that assumes the characteristic still holds when in fact it does not." | CL-302 is this: check = dry run, use = commit |
| A | Kung & Robinson 1981, ACM TODS 6(2) p.215 | read, validation and write phases; "If validation does fail, the transaction will be backed up and start over" | the pin is the read set, the commit-time compare the validation; a refusal means re-review, never a silent re-pin |
| A | Kung & Robinson 1981, §7 p.224 | "in an optimistic approach, the major difficulty is starvation, which can be solved by using locking" | AGAINST: refusals on hot files measured (§7); the claims ledger is the lock |
| A | git-update-ref(1), normative | the ref changes only "after verifying that the current value of the <ref> matches <old-oid>" | the existing CAS validates HEAD only; the pin is the missing second read set |
| A | git-merge-file(1), normative | exit "negative on error, and the number of conflicts otherwise ... If the merge was clean, the exit value is 0" | write back only on 0, or on the insertion-only union |
| A | Khanna, Kunal & Pierce 2007, FSTTCS | diff3 "is not idempotent", "not stable"; well-separated edits can still conflict | AGAINST a trusted merge: one merge per commit, base the exact old-HEAD blob, verified by multiset; never re-run |
| A | Shen et al. 2021 (arXiv 2102.11307) §7 | "text-based merge can produce higher-order conflicts by silently integrating semantically conflicting edits" | AGAINST: "clean" gates a write to a working copy, never a claim; my own plant reproduced it (§7) |
| A | git racy-git technical note, normative | git does not trust an mtime that equals an event's time | AGAINST S1 alone: margin of 2 s; S2 the primary evidence; kept S1 anyway (§8) |
| A | git-blame(1), normative | "does not tell you anything about lines which have been deleted" | blame HEAD's version for a dropped line, as built |
| A | Sadowski et al. 2015 (Tricorder, ICSE) §III-D and fn 2 | results "on changed lines by default"; a deletion can raise a finding on an unchanged line | the delta is whole tree against whole tree, as built |
| A | Sadowski et al. 2018, CACM 61(4) pp.61, 65–66 | the bug dashboard "saw little use"; showing only new warnings "sometimes miscategorized issues as new"; Google blocks only after the existing issues are fixed | FOR moving the census into the workflow; AGAINST delta-blocking over a non-zero baseline — kept the suite test as the backstop and keyed findings by file |
| A | Johnson et al. 2013, ICSE (abstract) | "false positives ... are barriers to use" | never refuse an inherited finding |
| A | githooks(5), normative | pre-commit "can be bypassed with the --no-verify option" | AGAINST treating the route as enforcement: the suite and the nightly stay |
| A | RFC 8141 §5, normative | a name is "never reassigned to a different resource" | 535 is not renumbered and neither copy deleted |
| A | RFC 6962 §2.1.2 and §7.3, normative | append-only is prefix equality; the violation is "two different, conflicting views" | grandfather 535 only while its copies cannot diverge |
| B | Karpov, PVS-Studio (sells an analyser), Habr 2020 | a new-only baseline leaves the debt unaddressed | the baseline here is the LEGACY sets, which only shrink by their own tests |

Not read from source, shaping nothing: Mens 2002 (IEEE TSE) and Brun et al. 2011 — **CITED AND NOT QUOTED**.

## 7. Simulation and break test — `scripts/mc_f21_commit_route.py`

Three sessions, one shared append-region file, 14 actions per world, real git in throwaway
repositories; OLD (the route at 81d65f1) against NEW on the same seeded stream. Rates are CHOSEN A
PRIORI (no store records how often a session writes only a scratch blob); the shapes are the measured ones.

| seeds | route | worlds | lost lines (worlds) | unreviewed peer lines | stale at end | commits | refused (false) |
|---|---|---|---|---|---|---|---|
| 7, 11 | OLD | 60 | 42 (24) | 39 | 51 | 230 | 0 |
| 7, 11 | NEW | 60 | **0 (0)** | **0** | 25 | 205 | 54 (7) |
| 20261017 (fresh) | OLD | 30 | 16 (12) | 16 | 24 | 110 | 0 |
| 20261017 (fresh) | NEW | 30 | **0 (0)** | **0** | 13 | 102 | 25 (4) |

GREEN, five invariants, 5 of 5 plants RUN and RED, each with its twin GREEN; two runs on the fixed
seeds byte-identical (sha1 `1ebb3dfbd320`). Sync on the fixed seeds: 55 MERGED, 18 MERGED_UNION,
53 CONFLICT, 6 CURRENT. **The price:** 0.26 refusals per landed commit, 3.4% of commits false-refused
(pre-registered bound 10%), and fewer commits landed inside a 14-action world (205 against 230)
because a refused session lands later. Pre-registered experiment (the literature's E): two appends at
the end of a file always conflicted as a plain merge — the reason the insertion-only union exists.

**Break-test findings, each fixed before adoption (the drill's step 14):**
1. **A whole-file multiset check accepted a wrong clean union** — two different edits of ONE line kept
   side by side (`rule one, peer` and `rule one, mine`); the arithmetic balanced exactly. Found by my
   own plant, the literature's warning made concrete. Fixed: union per hunk, only where diff3's base
   section is empty.
2. **The first NEW route still lost a line** (1 in 6 smoke worlds): a blob commit's sync CONFLICTED, a
   later edit refreshed the file's mtime, and the drop was a pure deletion — invisible to S1 and S2.
   Fixed: the route records what it could not merge (UNSYNCED). After the fix: 0 in 90 worlds.
3. **A dry run that reported any refusal wrote no pin**, so a deliberate revert could never be pinned
   and then named. Fixed: the dry run pins what it showed, whatever else it reports.
4. **The census read an inherited backlog as new** when one tree's `gate_report` predated
   `sources=` (found running the guard on this fold's own commit). Fixed: like with like.
5. Two test designs of mine were wrong (a blob that also replaced a line the tree carried; a
   repo-relative declaration the old census cannot read). The second is a real inconsistency — CL-303.

Pre-adoption checklist: reused holdout — none (no fitted quantity); hindsight labels — the replay's
adjudication used each commit's own later "Restore" message, written by the sessions at the time;
small N — the live stale instances are 3, stated as such; uncounted trials — the 5 break findings above
are all the redesigns; cost differences — none; a settled ruling re-opened — ruling 3 under addendum
665 adopted the route and is extended, not re-opened; an existing module duplicated — none
(`in_place_writers` gained `sources` rather than being copied, and the inventory found no merge-back or pin).

## 8. Reconciliation — code, vault, research

- **Code vs vault.** The vault's protocol already told sessions to "build a HEAD-plus-mine copy"; the
  code then left the working copy without those lines. The vault was right about the commit and silent
  about the tree; the code's docstring called the silence a guarantee. Struck, dated.
- **Research vs build, S1.** The literature (racy-git) says an mtime should not refuse on its own. Kept
  anyway, with a 2 s margin and `--allow-revert`, because S1 was the ONLY signature on one of the three
  live instances, and an S1 refusal needs a commit stamped after the file's last write whose line the
  file lacks — impossible for a file that saw the commit, unless a tool set its mtime backwards. The
  divergence is R-F21-4, provisional.
- **Research vs build, the census.** Google blocks at zero inherited debt; this blocks on the delta over
  a non-zero one. Reconciled by keeping the suite's shrink-only ratchet as the thing that drives the
  debt down, and the route as the thing that stops it growing. R-F21-5.

## 9. Pre-mortem — "this failed in a month: why?"

Sessions route around the pin by passing everything as `--blob` (fine: a blob is the committer's own
bytes); refusals annoy sessions into `git commit` (seen by the nightly, which for the vault is CL-304);
the union merge writes something odd into a working copy on repetitive text (Khanna) — the multiset
and per-hunk checks bound it, and it never commits; the census costs ~20 s per code commit and someone
removes it — the suite still catches after landing.

## 10. Independence in SR 11-7's sense — the record row L11 asks of engineering

R-F21-1 is RATIFIED (ledger addendum 775: no new reader; the same-model review declared NOT
independent; planted faults as the substitute). The estate's checks, classified by who BUILT the check
and who could have a stake in its verdict:

| check | independent of the builder? | why |
|---|---|---|
| unit tests, mc_ gates, the health checker and its benchmark | **No** | written by the same agent that writes the code they judge; method diversity (planted faults) only |
| a peer engineering session's review | **No** | same model family; catches slips, not shared blind spots (Knight & Leveson 1986; Panickssery et al. 2024) |
| amos-assistant's reading of hand-offs | **No** (not claimed) | a different model family since 2026-10-16, but a reader of the agent's own reports inside the same estate; addendum 775 notes this and does not claim it |
| venue and broker records (fills, fee tiers, IBKR previews) | **Yes, as evidence** | written by the counterparty, not the agent; they validate a figure, not a judgement |
| published sources quoted from source | **Yes, as evidence** | written outside the estate; they validate a method, never this code |
| Hussain's rulings and questions | **Yes** | the owner did not build the work; his questions caught two misreadings (561, 567) |
| git's own record (blame, CAS, history) | **Yes, as evidence** | mechanical and outside the agent's judgement; it does not judge correctness |

Nothing in the first three rows may be described as independent validation.

## 11. Provisionals (self-resolved, break-tested, sent to amos-assistant)

R-F21-2 the pin for the shared write set; R-F21-3 the route writes the working tree after a blob
commit (merge, union per hunk, or a record); R-F21-4 S1 refuses alone, with a margin; R-F21-5 the
census refuses only the delta; R-F21-6 535 grandfathered by identity. Each is IN FORCE, AWAITING
PRESENTATION (addendum 718).

## 12. Limits

A pin cannot make anyone read the dry run. A pure deletion of a line older than the file's last write,
by a commit the route did not land (a hand commit, or one before this fold), carries no signature and
passes. The UNSYNCED record lives in one clone's git directory. The census costs ~20 s per commit
touching code. A union merge can place lines oddly on repetitive text; it writes a working copy only.

**Agreement:** the three legs AGREE that the route must bind what lands to what was reviewed and must
know what the working tree lacks — the literature (Bishop & Dilger, Kung & Robinson) names the flaw, the
measurement on our own stores finds it live three times and in 4 accidental reverts, and the
simulation shows 0 lost and 0 unreviewed lines in 90 worlds against 58 and 55 on the old route. They
DISAGREE in two places, both carried as provisionals: the literature says an mtime should not refuse
alone and our live instance had no other signature (R-F21-4); the literature blocks only at zero debt
and the estate has non-zero debt (R-F21-5). The literature's warning that a clean merge can be wrong was
CONFIRMED by our own plant before adoption, and shaped the per-hunk rule.
