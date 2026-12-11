# R-CL1428 — the evidence snapshot's object writes into the live repository retry a held file

Session A4, worktree wt-A4, F58-TRACKED-LIVE-STORES / CL-1428, 2026-12-11. Built on
aacea3af. Research, build and proof in one note.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/evidence_snapshot.py`
`_git` (aacea3af) makes one `subprocess.run` and raises
`SnapshotError(f"git {' '.join(args[:3])}: ...")` on any non-zero exit. Measured on the
live tree on 2026-12-11: `tools/evidence_snapshot.py take --addendum 1700` raised
"git hash-object -w --stdin: error: unable to write file
.git/objects/f8/721b4c..: Permission denied".

- Step 1, our own data: the same session saw the same text four times, from three
  writers:
  - the whole take for addendum 1700 (live tree);
  - safe_commit's write-tree for that addendum (live tree);
  - 2 focused-set setup errors under xdist;
  - 1 retry in CL-1423's pack measurement (a scratch repository).
  Every re-run passed.
- Step 2, the docstring: `_git` has none. The module's docstring says a refused
  `update-ref` rebuilds once, and says nothing of object writes.
- Step 3, provenance and scope: CL-550 (F118, a7f181ff, addendum 1275) built
  `git_env.run_scratch` for exactly this text. Its comment says *"NEVER for the code under
  test's own git: a fault there is the verdict"*. That scope is a harness's scratch
  repositories, so the live writer was left out deliberately for tests. Nothing says
  the live evidence writer should fail on a held file.
- Step 6, the ledger: CL-550 and CL-1041 were read at amos-assistant's routing. Neither
  covers a live-tree production write. CL-1041 is the pytest temp folder.

**Answered at step 3.** The claim survives: the retry exists, scoped away from this
writer.

## 2. Differential

| Candidate | Evidence | Verdict |
|---|---|---|
| D1. A held file (a scanner, an indexer, or a peer git reading the object directory) refuses a write for a moment | the same text in 4 places in one session, every re-run passes. Four git.exe processes were live at a retry. CL-550's own measurement (Git for Windows retries a held file only about 71 ms, compat/mingw.c) | **The working reading.** Cause NOT located, said. |
| D2. A permissions or ACL fault on the object directory | `ls -ld .git/objects/f8`: drwxr-xr-x, owned by this user. The re-run wrote into the same tree | rejected |
| D3. A real git fault (a corrupt object, a full disk) | the re-runs succeed. A real fault would not clear in seconds | rejected, and a retry must not mask it. Twin 4: a non-held-file failure is never retried |

## 3. Gap (R3)

**Missing:** a bounded retry, on the held-file signature, for the evidence snapshot's
content-addressed writes into the live repository. **Today, in its absence:** a
whole take fails outright on the first refusal. Since CL-1203 (5e400287) the nightly
takes one when the weekly is due. A refusal turns ARCH.evidence_snapshot to ERROR and
costs that night's whole capture. A whole take writes the most objects (CL-1423: about
4,038 more), so it is the take most exposed to the refusal.

## 4. Classification

No money, venue, universe or compliance. No amendment. No external send. **No new
number:** the waits are `git_env.SCRATCH_RETRY_DELAYS_S` (0.5, 1, 2, 4 s), reused. The
marks are `git_env.TRANSIENT_MARKS`, reused. No append-only record is rewritten.

## 5. Pre-mortem: "it failed in a month — why?"

1. **A retry masked a real fault.** Only TRANSIENT_MARKS texts are retried, at most 4
   times. Anything else raises at once (twin 4). Spent retries raise with git's own text
   (twin 3).
2. **A retry let two writers both land.** `update-ref` is never retried (twin 5). Its
   compare-and-swap refusal still reads `_Moved`, and `take` rebuilds on the new
   parent as before.
3. **A retried write recorded different bytes.** It cannot: objects are named by their
   content, so the same input writes the same object. The private index is this take's
   alone.
4. **The nightly ran long.** At most 7.5 s per call, only on a refusal. A whole take's
   calls are mostly reads.
5. **safe_commit still fails on the same text.** Yes, deliberately not built here.
   safe_commit is attended: the author sees the refusal and re-runs, as this session
   did twice. Said in the addendum.

## 6. Sources

| Grade | # | Source | Quote | Scope |
|---|---|---|---|---|
| A | 1 | git-hash-object documentation. https://git-scm.com/docs/git-hash-object | "Computes the object ID value for an object with specified type with the contents of the named file" | The name is a function of the content, so a repeated write is idempotent. |
| A | 2 | git-update-ref documentation. https://git-scm.com/docs/git-update-ref | updates "only if its current value is <old-oid>" | A refused update-ref is information, so it is never retried blindly. |
| B | 3 | Git for Windows source, compat/mingw.c (`retry_ask_yes_no`, `delay[] = { 0, 1, 10, 20, 40 }`), as read for CL-550 in `research/R-CL550-627-scratch-git-retry.md` (the Git for Windows project, open source; nothing sold) | git's own retry on a held file lasts about 71 ms | Why git itself does not ride out a held file longer. |

Research on record, not repeated: `research/R-CL550-627-scratch-git-retry.md` (the held-file
mechanism, the marks, the delays). **The source arguing the other way** is that note's
own line, "NEVER for the code under test's own git: a fault there is the verdict". It
holds for tests judging code. Here the writer is production, and its verdict is the
snapshot, which a held file says nothing about.

## 7. Reconciliation

The code retries scratch git and not live git. The ledger (addendum 1275) ruled the
scratch retry and was silent on live writers. The research (sources 1-2) says object
writes are idempotent and a ref update is not. They disagree because of an **unbuilt
intent**: CL-550 was scoped to the failures it was found on (gates), and the live
writer's exposure grew only with CL-1203 and CL-1423 (whole takes weekly, 4,038 more
objects).

## 8. Measured

Measured on this tree and the live tree on 2026-12-11 (section 1, step 1): 4 occurrences
of the text in one session, every re-run passing. The cause is not located.

**Simulation leg (planted run):** tests/test_cl1428_live_object_write_retry.py

## 9. Break-test

- Reused holdout, hindsight labels, small N per cell, uncounted trials: not statistical. N/A.
- Cost differences: at most 7.5 s per refused call.
- A settled ruling it re-opens: none. CL-550's scope stays as ruled for scratch git. This
  is a separate, narrower retry for content-addressed writes.
- An existing module it duplicates: it reuses `git_env.is_transient` and the delays,
  rather than re-implementing them. It does not call `run_scratch`, whose exception and
  docstring are a harness's.

**What the mechanism does that the check does not require (R3):** every retry is printed
with git's own text, so the nightly's log shows how often the live store refuses. That
is the measurement CL-1428's unlocated cause needs.

**Agreement:** the code reproduces the failure (2 plants RED on aacea3af), our stores
show it 4 times in one session, and the research (A: idempotent object writes, CAS ref
updates) agrees that a bounded retry on object writes and none on update-ref is sound.
**Disagreement:** CL-550's "never for the code under test" line, which is read here as
scoped to tests, said in section 6.

## 10. Proof

- `tests/test_cl1428_live_object_write_retry.py`: 5 collected. On aacea3af, the 2 plants fail and the 3 twins pass. After the build, 5/5.
- Together with the CL-1423 and CL-1203 plants: 16/16.
- Focused (`tools/suite_time.py focused --paths <2> --scanners --run`): 1,005 collected, 1,005 passed.
- Live lane: 4 collected, 4 passed.
- Raw output: `research/cl1428/focused_raw.txt`.
