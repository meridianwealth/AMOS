# R-CL400 — the hand-off verifier's HEAD reading of a ruled live store

F91-SESSION-ACCOUNTABILITY, row CL-400 (logged by prod-8a, 2026-10-26, closing
F03; reached this session when F91 was re-handed). Session
adaptive-apex-oneclick-prod-18, 2026-10-26. Pre-registration
`artifacts/mc_f91_session_accountability/preregistration_addendum15.md`
(sha1 e0b2c282), written before any code; gate `scripts/mc_cl400_live_store_head.py`,
record `run_gate_cl400.json` beside it.

## Gap (R3, named before the build)

**Missing:** `handoff_check.files_at_head` had no notion of a file the
estate keeps OUT of git by ruling. It appended every existing untracked path
to `differ` ("untracked: not at HEAD").

**What the system does without it:** since the CL-167 ruling (2026-10-12) a
live store under `data/` is ignored by git by ruling, so no HEAD can ever
carry it. A cluster whose declared files name one reads T BAD — "not a
reading at HEAD" — however finished it is, and the only escape is editing the
cluster's files to suit the check, which R3 forbids.

**Measured on our own tree** (HEAD 3172344b, the live cluster table): 113
clusters, 8 of them naming 10 files under `data/`. 7 are ruled live stores —
`live_stores.leaves_git` true, `git check-ignore` exit 0, untracked, present
— and every one made its cluster's close unpassable (F03 is the one prod-8a
hit). The other 3 are W write-once files, tracked and unchanged, read
correctly already.

**What the mechanism does that the check does not require:** it NAMES each
store it leaves out on T's detail and in the verdict (`live_stores`), so a
reading that leans on live data says so; it refuses to leave out a tracked
store, an unignored one (CL-237 drift) or an ignored non-store; and a failing
ignore check can only make a file differ. A build scoped to the check would
have deleted one line.

## Sources, graded

| Grade | Source | What it says (verbatim) | Used for |
|---|---|---|---|
| A | git, `gitignore(5)`, the tool's own specification (git-scm.com/docs/gitignore); not a paper, graded A as the definitive statement of the behaviour, verified on our own repository below | "A gitignore file specifies intentionally untracked files that Git should ignore. Files already tracked by Git are not affected" | Condition 2 (untracked) is required beside condition 3: an ignore rule says nothing about a tracked file, so a tracked store is diffed as before. |
| A | git, `git-check-ignore(1)` (git-scm.com/docs/git-check-ignore), as above | "By default, tracked files are not shown at all since they are not subject to exclude rules"; exit status "0 One or more of the provided paths is ignored. 1 None of the provided paths are ignored. 128 A fatal error was encountered." | Only exit 0 reads ignored; 1 and 128 read NOT ignored, so an error can only make a file differ (plant P8). |
| A | Luo, Hariri, Eloussi, Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014 | Tests that depend on resources outside the code under test are a named root-cause category of non-deterministic outcomes. | The contrary view, answered below: leaving a live store out of the HEAD reading does not make a test that reads it deterministic. |

**Argues the other way.** Luo et al.: a reading that leans on live data is not
a pure function of the code at HEAD. That is true, and it is why the store is
NAMED rather than silently dropped, and why the estate already runs the tests
that read live stores in their own declared lane (CL-378,
`tests/live_state_tests.json`). The alternative — keep requiring the store to
equal HEAD — is unsatisfiable by ruling, so it blocks every such close without
making any reading more deterministic.

## Differential

- **D0 (HEAD):** every existing untracked path differs. Plant P1 RED on HEAD's
  own rule (read from b1557241 by the gate).
- **D-class (classifier only):** leave out whatever the CL-167 classifier
  says leaves git. Fails P2: a store the ruling names but git does NOT ignore
  is drift (CL-237) and would be hidden — the gate's `no_ignore_leg` mutant.
- **D-ignore (ignore only):** leave out whatever git ignores. Fails P4 and
  P5: an ignored code file or fixture would be hidden — the `no_class_leg`
  mutant.
- **D1 (the build):** all three — classifier, untracked, ignored. P1-P8 read
  as pre-registered; both mutants caught.

## Pre-mortem

"It goes wrong because…"
1. *a code file is gitignored by mistake* — it is not a ruled store, so it
   still differs (P4).
2. *a ruled store is still tracked* (the untrack act not done) — compared as
   before (P3).
3. *`.gitignore` lost the store's line* — not ignored, so it differs (P2) and
   the drift is visible, as CL-237 wants.
4. *git fails* — exit 128 reads not-ignored, so the file differs (P8).
5. *a close passes on live data nobody sees* — the store is named on T and in
   `live_stores`; the live-lane tests that read it are declared by CL-378.

## Route (R4)

Cached data first: the live cluster table and git's own answers on each of
the 10 files. The failing thing's docstring: "A file absent from both is
equal" — silent about a file the estate keeps out of git. Provenance and
scope: the CL-167 ruling and `live_stores.classify`, its one classifier.
Consumers: `_check_tests` (cluster files, and the selected test files — never
live stores) and the gate. The ledger: CL-167's ruling note. Then git's own
documentation. The defect claim survives each step; file and quote are in Gap.

## Reconciliation

Code (`files_at_head` diffs every untracked path), vault (CL-167 ruled live
stores out of git; CL-400 records the wall), research (an ignore rule governs
only untracked files; exit 0 alone means ignored) — they disagree because the
verifier (F91, 2026-10-17) predates nothing but was never reconciled with the
ruling it now meets: unbuilt intent, not a stale document. Reconciled: the
ruling's own classifier, git's own ignore answer and the untracked fact must
ALL agree before a file leaves the HEAD reading, and it is then named.

Agreement: the graded sources (git's specification of ignore and check-ignore), the measurement on our own stores (7 ruled stores ignored and untracked, 3 W files tracked, 8 clusters, HEAD 3172344b) and the simulation (scripts/mc_cl400_live_store_head.py, the exhaustive P1-P8 matrix on real repositories, both mutants caught) agree on D1; they disagree on nothing measured.

## Classification

A GOVERNANCE verifier defect (K05: two owners — the CL-167 ruling and the
verifier — of one question, "is this file at HEAD", disagree). Engineering;
`Needs a ruling` no. No provisional: the rule restates the existing ruling and
git's documented behaviour and decides nothing new.

## Limits

- The selected TEST files are still read by the old rule (a test file is code
  and never a live store); nothing here changes them.
- A live store whose cluster lists it is read LIVE, never at HEAD — named, not
  reproducible from the commit; CL-378's lanes carry that limit estate-wide.
