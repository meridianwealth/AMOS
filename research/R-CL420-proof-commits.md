# R-CL420 — the hand-off check and dangling proof commits

*Session adaptive-apex-oneclick-prod-18, 2026-10-28. Cluster F91-SESSION-ACCOUNTABILITY, row CL-420. The author of
addendum 925, the addendum the defect was found on.*

## 1. The gap, named before the build (R3)

Check A of `tools/handoff_check.py` (`adaptive_apex/governance/handoff_check.py` `check_addendum`) reads every hex
token of the closing addendum, keeps those that are commits of this repository, and fails on any that is not an
ancestor of HEAD. Its purpose is the CL-103 shape: an addendum that names a commit which never landed. A **proof
commit** is built through a private index with `git commit-tree` to prove a fold, in the sealed runner or a throwaway
worktree, before it lands. It sits on no ref by design. Only `evidence@<commit>` was exempt by form. So an addendum
that cited the proof its fold was measured at could never pass. The ledger is append-only, and the reader does not
skip struck text, so the addendum could not be corrected into passing either. Addendum 925 was the case:
`BAD A addendum 925 cites ['7acd139e', '93d4e619', 'd9e2930f'] not in HEAD's history`.

**What the system did in its absence:** the safer route (prove sealed, then land) was penalised against landing
unproved, and the only escape was to stop citing the proof. That escape deletes the evidence the check exists to
protect.

## 2. Measurements on our own stores

- **The three proofs (MEASURED, `git log -1 --format="%h %p %s"`):** each says of itself "F106 proof commit ...
  (dangling, never on a ref)". Each has its first parent in HEAD's history (`fbbb87c4`, `fbbb87c4`, `e06d997b`). None
  is on a ref (`git for-each-ref --contains`: 0) and none is in a reflog.
- **Replay over the whole ledger at HEAD (MEASURED, 882 addenda, old rule against new):** exactly one verdict
  changes, addendum 925, from FAIL to `addendum 925, 11 cited commit(s) at HEAD, 3 proof commit(s) off HEAD by
  design`. 269 pass under the old rule and 270 under the new.
- **What still reads stray (MEASURED):** 34 tokens across 38 addenda, all charter-repository commits (from 278 to
  442) and one evidence snapshot cited without its `evidence@` form (687). None declares itself a proof, and every one
  still fails. That is the twin: real off-line commits are untouched.

## 3. Sources, graded

| Grade | Source | What it says, and what it decides or shapes |
|---|---|---|
| A | git-interpret-trailers documentation | A trailer is a `key: value` line in a trailer block at the end of a commit message. **Decides** the machine-readable declaration: `Proof-Commit:`, read from the commit's own message |
| A | git-merge-base documentation (`--is-ancestor`) | The ancestry test the check already uses. **Shapes** the parent rule: a proof's first parent must be an ancestor of HEAD |
| A | git-gc documentation (`gc.pruneExpire`, default 2 weeks; `gc.auto`, about 6,700 loose objects) | **Contrary:** by git's own definition an unreachable commit is garbage, so citing one is citing something git will delete. This does not refute the exemption, but it bounds it: the evidence lasts about two weeks. Logged as CL-431, not fixed in this act (§6) |
| C | Addendum 777's finding (prod-e0) and `test_an_evidence_token_is_not_a_cited_code_commit` | The precedent: a commit that is off HEAD by design is exempted by its FORM, and a plain off-HEAD commit still fails |
| E | Chosen a priori | The declaration lives in the commit, never in the addendum's prose, so a session cannot exempt a lost commit by writing about it |

## 4. Reconciling code, vault and research

- **Code:** `check_addendum` takes `is_commit_f` and `is_ancestor_f` as seams, and `verify` wires the real ones.
- **Vault:** the CL-420 row names the gap, as here.
- **Research:** git provides the trailer convention.

Nothing disagrees. The one tension is the contrary A source, and §6 carries it.

## 5. The design, its break test and its simulation

**Rule.** A cited commit that is off HEAD's history is a proof, and exempt, only when both hold:
- (a) its OWN message declares it: a `Proof-Commit:` trailer, or the legacy subject words "proof commit" that the
  three existing proofs carry;
- (b) its first parent is an ancestor of HEAD.

A proof never stands in for a landing: an addendum citing only proofs still fails. Stubbed callers that pass
`is_commit_f` get no proof reader, so every existing test reads as before.

**What the mechanism does that the check does not require (R3):**
- it refuses a proof built on a foreign root;
- it refuses an addendum whose only evidence is proofs;
- it names the proofs in the verdict, so a reader sees "3 proof commit(s) off HEAD by design" and never mistakes it
  for the old silence.

**Break test (MEASURED, `tests/test_cl420_proof_commits.py` on a real scratch repository):** five commits per world:
- landed L;
- a subject-declared proof P;
- a trailer-declared proof T;
- a LOST code commit X, on no ref with an ordinary message (the case A exists for);
- a proof F on a foreign root.

Six named cases, plus **300 seeded addenda simulated** over random subsets (seed 420), each against the oracle "pass
exactly when L is cited and neither X nor F is": all agree. Three planted breakages of the fix, each run against the
file:

| plant | result |
|---|---|
| every off-HEAD commit read as a proof | 4 of 7 RED |
| the parent rule dropped | 3 of 7 RED |
| the landed commit no longer owed | 2 of 7 RED |

The source was restored byte-identical (sha1 4a24e154 before and after).

**Hindsight, small N, reused holdout:** the rule was written from one addendum, so the replay over all 882 is the
out-of-sample read. It moved nothing else. The laundering route that remains is a session deliberately labelling a
lost code commit "proof commit". That is an honest statement that it did not land, and the landed-commit rule still
requires a real landing beside it.

## 6. Known gaps

- **CL-431 (logged through the door, F91, OPEN):** proofs are unreachable, so `git gc` prunes them after
  `gc.pruneExpire` (two weeks by default). The token then reads as no commit, and the proof reader never runs. Pinning
  a proof under a ref keeps it, but `adaptive_apex/governance/repo_watch.py` reads a new commit on an unlisted ref as
  COMMIT_UNROUTED SUSPECT. The pin therefore needs that reader's rule too, which is outside this diff.
- The legacy subject match is case-insensitive, `\bproof commit\b`, read from the subject line only. A body
  mention never counts.

**Agreement:** the three legs agree. The graded A sources give the declaration form and the ancestry rule, the
measurement on our own ledger moves exactly the one addendum the row names, and the simulated worlds and plants agree
with the oracle. The contrary source bounds the evidence's lifetime and is carried as CL-431.

## 7. CL-431, built the same day: the pin (dated addition, 2026-10-28)

**The gap.** §6's first known gap: a proof is unreachable, so `git gc` prunes it after `gc.pruneExpire`, and a
citation of it then reads as no commit. No reader can tell that from any other hex string in the text.

**The design.**
- `adaptive_apex/governance/proof_commits.py` is the one owner of what declares a proof and of where it is kept.
  `handoff_check` and the repository watcher both import it.
- A proof is pinned at `refs/proofs/<full sha>` by `tools/pin_proof.py`. The pin is create-only (`update-ref` with
  an empty old value), and a commit that does not declare a proof is refused by name.
- Check A counts a proof only when it is PINNED. An UNPINNED proof fails by name, naming the tool, while it still
  exists to be pinned.
- `adaptive_apex/governance/repo_watch.py` carries ONE protected-refs table, agreed with prod-2f for F119:
  - for each prefix, how a created tip is recognised and whether the ref may move;
  - a proof pin and a promotion tag never move;
  - `live-ready` moves by fast-forward onto a commit another ref holds;
  - a delete stays REF_DELETED.
  This closes a second gap prod-2f measured: a forced promotion tag move read CLEAN, because its forward commit was
  routed.

**Measured** (`tests/test_cl431_proof_pins.py`, a real scratch repository): git's own `gc --prune=now`, with the
grace period brought forward, deletes an unpinned proof, which then reads NOT_A_COMMIT, and keeps its pinned twin.
The hand-off check reading the pruned citation passes silently. That is the fault, run, and the reason the pin is
owed before gc rather than detected after.

**Break test** (four plants, sources restored byte-identical):

| plant | result |
|---|---|
| the table bypassed | 8 failed |
| protected refs allowed to move | 1 failed |
| every created tip recognised | 5 failed |
| the unpinned refusal dropped | 1 failed |

One plant was first written wrong (it widened the counted set while the refusal still fired) and survived. It was
re-planted as the refusal removed, which is the break it was meant to be.

**Agreement:** the git-gc documentation's grace period (graded A, §3) is reproduced on our own scratch repository
by git itself, and the plants agree that each rule is load-bearing.
