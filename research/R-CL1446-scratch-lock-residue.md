# R-CL1446 — a scratch git retry removes the lock its own failed attempt left behind

Session A4, worktree wt-A4, F118-RELEASE-GATE-CLEARING / CL-1446, 2026-12-11. Built on
bcfe8c44. Research, build and proof in one note.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/git_env.py` (bcfe8c44)
`TRANSIENT_MARKS = ("Permission denied", "unable to write file", "unable to write new index
file", "couldn't set 'refs/")`. `run_scratch` retries only on those texts. The first full run of
`scripts/mc_cl1423_cache_walk.py` stopped on
`research/cl1423/gate_run_20261211_crash1.txt` line 56: "scratch git [... 'init', '-q', '-b',
'main'] exited 128 after 2 attempt(s), not transient: error: could not lock config file
C:/.../.git/config: File exists".

- Step 1, our own data: line 38 of the same log reads "SCRATCH GIT RETRY 1 of 4: [... 'init'
  ...] exited 128 on a held file". So attempt 1 failed on a held-file text and was retried.
  **Attempt 2 is the one that found `config.lock` already there.** The log does not keep
  attempt 1's stderr, because the retry line printed only argv.
- Step 2, the docstring: `TRANSIENT_MARKS` says *"`index.lock': File exists` is deliberately
  NOT here: it means a second git in the same repository, differential (b), which a retry would
  hide."*
- Step 3, provenance and scope: CL-550 (addendum 1275) built the retry and the marks from the
  texts it measured. Nobody had measured what git leaves behind when the held file is the lock
  itself.
- Step 4, the consumer: every gate and test that drives scratch git through `run_scratch`
  (15 files).

**Answered at step 1, with a correction to the row's reading.** The row (vault
`05-build/open-items.md`, CL-1446) calls the lock "a transient lock its retry exists to ride
out", and proposes adding "could not lock config file" to `TRANSIENT_MARKS`. The measurement in
section 8 shows the lock is **not** transient. It is residue that git's own failed attempt
left, and it stays until it is removed. Contradiction (a): the row and the measurement
disagree, and the measurement is what this build follows.

## 2. Differential

| Candidate | Evidence | Verdict |
|---|---|---|
| D1. Attempt 1 failed on a held lock, could not unlink it, and attempt 2 met that residue | M3: holding `config.lock` reproduces it 40 of 40 times. git prints "warning: unable to unlink '<abs>/.git/config.lock': Invalid argument" plus "could not write config file ..: Permission denied", and the retry gets the exact line-56 text. The crash log shows a retry of attempt 1 on a held-file text | **The reading.** |
| D2. A second git in the same fresh directory (CL-550's (b)) | the directory was the gate's own `mkdtemp`, handed to no other process. The crash came after a retry, not on a first attempt | rejected for this crash. Still the reading for a lock git did NOT name, which stays refused (twin) |
| D3. A transient lock that a longer wait would clear (the row's reading) | M1: a residue `config.lock` fails 3 of 3 attempts over 2 s. Removing it heals at once. Nothing in git removes it later (lockfile.h: cleanup is `atexit`/`rollback_lock_file`, in the process that took it) | rejected. Adding the mark would spend 4 retries (7.5 s) and still fail |

## 3. Gap (R3)

**Missing:** when git fails on a held file *and* cannot remove its own lock, nothing removes
that lock before the retry. **Today, in its absence:** CL-550's retry defeats itself. The retry
meets git's leftover lock, which reads as "File exists", which is not transient, so the call
raises at once. The gate crashes with no verdict ("not transient"), exactly what CL-550 was
built to end. The same holds for `index.lock`: CL-550 retries "unable to write new index
file", and M4 shows git can leave `index.lock` behind on that very failure.

**What the mechanism does that the check does not require.**
- It covers `index.lock` and any other lock git names, not only the config text CL-1446 was
  found on.
- It keeps CL-550's differential (b) intact, because a lock git did not name is never touched.
- Each retry line now carries git's own stderr, so the next residue is recorded instead of
  inferred, which is why step 1 had to infer this one.

## 4. Classification

No money, venue, universe or compliance. No §51 or §46.3 amendment. No external send. No
append-only record rewritten. **No new number:** the waits are `SCRATCH_RETRY_DELAYS_S`,
reused. Harness only: `run_scratch` is a harness's own scratch git, never the code under test
(CL-550's scope, unchanged).

## 5. Pre-mortem: "it failed in a month — why?"

1. **It removed another git's lock.** Only a `.lock` path git itself printed in an "unable to
   unlink" warning is removed. It must come from an attempt of this same call that failed on a
   held file. A lock present before the call is refused at once and kept (2 twins, one on real
   git).
2. **The holder never lets go.** Removal fails and the retries are spent. The call raises
   `transient=True`, which a gate reads as ERROR/ENV, never a crash read "not transient"
   (plant 5). The lock is left in place.
3. **git prints a relative path.** It is resolved against `-C` (itself against `cwd=`), else
   against `cwd=` (plant 3).
4. **git changes the warning's wording.** Then nothing is removed and behaviour falls back to
   today's: the call raises. The removal is never applied blindly.
5. **It hid a real fault.** A residue lock says nothing about the repository's content. git
   prints the same lock-cleanup warning `warn_if_unremovable` uses for every failed unlink.

## 6. Sources

| Grade | # | Source | Quote | Scope |
|---|---|---|---|---|
| A | 1 | git source, lockfile.h. https://raw.githubusercontent.com/git/git/master/lockfile.h | "If the program exits before `commit_lock_file()`, `commit_lock_file_to()`, or `rollback_lock_file()` is called, the tempfile module will close and remove the lockfile" | Only the process that took the lock removes it. When that removal fails, nothing removes it later (M1). |
| A | 2 | git source, wrapper.c. https://raw.githubusercontent.com/git/git/master/wrapper.c | `warning_errno("unable to %s '%s'", op, file);` in `warn_if_unremovable`, called by `unlink_or_warn` | The exact text read: git names the file it could not unlink. |
| B | 3 | git's own refusal text, measured here (M2): "Another git process seems to be running in this repository ... If it still fails, a git process may have crashed in this repository earlier: remove the file manually to continue." (the Git for Windows project, open source; nothing sold) | as quoted | **The source arguing the other way:** git never removes a lock it did not take itself, because it cannot tell whose the lock is. This build agrees and removes only the lock git has just said is its own. |

Research on record, not repeated: `research/R-CL550-627-scratch-git-retry.md` (the held-file
mechanism, the marks, the delays, differential (b)).

## 7. Reconciliation

- **The code** retries held-file texts, refuses "File exists", and never looks at what the
  failed attempt left behind.
- **The vault row** reads the lock as transient and proposes a new mark.
- **The research** (sources 1-2) says a lock outlives a failed unlink, and git names it when
  that happens.

The row disagrees with the code and the research because of an **untested assumption**: that
the lock was a holder's, not git's own residue. The code is missing a step because of an
**unbuilt intent**: CL-550 measured a held `.git/index`, whose lock was removable, and never a
held lock.

## 8. Measured

Measured on this machine, 2026-12-11, Git for Windows 2.53.0.windows.1, in scratch
directories under `%TEMP%`. The scripts are in the session scratchpad; the e2e script is
reproduced in Appendix A.

- **M1.** A `config.lock` left in place: `git init` fails 3 of 3 times over 2 s with "could
  not lock config file ..: File exists". After `os.remove(config.lock)` the next init succeeds
  and writes `config`.
- **M2.** A foreign `index.lock`: `git add` fails "Unable to create '...index.lock': File
  exists." and adds git's "remove the file manually" advice.
- **M3.** A thread holds `config.lock` (Python opens without FILE_SHARE_DELETE) while `git
  init` runs: 40 of 40 runs exit 128 with "warning: unable to unlink '<abs>/.git/config.lock':
  Invalid argument" / "error: could not write config file ..: Permission denied". The lock
  survives the run in 40 of 40, and a plain retry then fails with the line-56 text in 40 of 40.
- **M4.** The same holder on `index.lock` during `git add`: "warning: unable to unlink
  '<abs>/.git/index.lock'" / "fatal: unable to write new index file". The lock is left.
- **E2E** (`research/cl1446/e2e_real_git.txt`), 40 trials each: real git, `config.lock` held
  at the first attempt and released at the first retry's sleep.
  - HEAD bcfe8c44: 40 of 40 raise "attempts 2, not transient", the crash itself.
  - The build: 40 of 40 land, each with 1 retry and 1 residue removed, `config` written and no
    lock left.

**Simulation leg (planted run):** tests/test_cl1446_scratch_lock_residue.py

## 9. Break-test

- Reused holdout, hindsight labels, small N per cell, uncounted trials: not statistical, N/A.
- Cost differences: one `os.remove` per named lock. The waits are CL-550's.
- A settled ruling it re-opens: none. CL-550's differential (b) stays as ruled: a lock git did
  not name is refused at once. The row's proposed mark is NOT added (section 2, D3).
- An existing module it duplicates: `capability_inventory.py --check` was run for the residue
  terms (section 10) and found no lock-residue remover. `run_scratch` gains the step in place;
  `evidence_snapshot._git` (CL-1428) is a live writer and is not changed.

**Agreement:** the code reproduces the crash on real git (E2E: 40/40 on HEAD), our own log
shows the retry before it (crash1 line 38), and the research (A: lockfile.h, wrapper.c) says
the lock outlives a failed unlink and is named. All three agree on D1.
**Disagreement:** the vault row's "transient lock" reading, set aside by M1 and stated in the
addendum.

## 10. Proof

What exists, checked 2026-12-11:
- `py -3.14 tools/capability_inventory.py --check "lock residue"`: no module matches.
- `--check "unlink"`: matched only `scripts/mc_cl599_close_results.py`, on its docstring, which
  is not a lock remover.
- A Grep for `index.lock` / `config.lock` across `adaptive_apex/`, `tools/` and `scripts/`
  finds only `git_env.py`'s own comments.

- `tests/test_cl1446_scratch_lock_residue.py`: 8 collected.
  - On bcfe8c44, 6 fail and 2 pass. The 5 plants fail. The `.lock`-only twin fails because
    `own_lock_residue` does not exist yet. The 2 foreign-lock twins pass.
  - After the build, 8/8.
- With `tests/test_cl550_scratch_git.py`: 21/21.
- Focused (`tools/suite_time.py focused --paths <2> --scanners --run`): see the addendum.
  Raw output: `research/cl1446/focused_raw.txt`.

## Appendix A — the E2E script (scratchpad, reproduced here)

```python
import io, os, tempfile, threading, collections, sys
import importlib.util
if len(sys.argv) > 2:   # argv[2]: a copy of git_env.py from another commit (HEAD: git show HEAD:...)
    sp = importlib.util.spec_from_file_location("git_env_head", sys.argv[2]); git_env = importlib.util.module_from_spec(sp); sp.loader.exec_module(git_env)
else:
    from adaptive_apex.governance import git_env
N = int(sys.argv[1]); res = collections.Counter()
for i in range(N):
    d = tempfile.mkdtemp(prefix="cl1446_e2e_"); lk = d + "/.git/config.lock"; held = []; stop = threading.Event()
    def grab():
        while not stop.is_set():
            try: held.append(open(lk, "rb")); return
            except OSError: pass
    t = threading.Thread(target=grab); t.start()
    def sleep(s):
        stop.set(); t.join(); [h.close() for h in held]
    log = io.StringIO()
    try:
        r = git_env.run_scratch(["git", "-C", d, "init", "-q", "-b", "main"], env=git_env.scrubbed(), delays=(0.0,)*4, sleep=sleep, log=log)
        out = ("LANDED", r.returncode, log.getvalue().count("SCRATCH GIT RETRY"), log.getvalue().count("removed"), os.path.exists(d + "/.git/config"), os.path.exists(lk))
    except git_env.ScratchGitError as e:
        out = ("RAISED", e.attempts, e.transient)
    stop.set(); t.join(); [h.close() for h in held]
    res[out] += 1
for k, v in res.items(): print(v, k)
```
