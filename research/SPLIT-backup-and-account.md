# The nightly backup and the second Windows account: two proposals, break-tested

Date: 2026-10-23. Session: adaptive-apex-oneclick-prod-18. Asked by Hussain through amos-assistant: *"research and break-test and propose to me so I can approve or advise changes"*. It covers F104-NO-BACKUP (CL-368) and F109-ADOPT-AUTHORITY (CL-367). **Research only. Nothing was built, pushed, created or re-permissioned.**

Labels: **MEASURED** = I ran it (command or script named; outputs under the scratchpad's `runs/` and `bk/`); **READ** = quoted from a file; **INFERRED** = reasoning.

Safety: every git experiment ran on synthetic repos or on `--mirror` clones in the scratchpad, with GIT_* removed and `GIT_CEILING_DIRECTORIES` set. The only network act was a read-only `git ls-remote` of both remotes (BatchMode SSH), which lists heads and pushes nothing. After each step the live repo's `core.worktree` was checked unset. No secret value was printed, read into this document or compared.

## 0. Two findings first, both for Hussain now

**F-1. Credentials are already in the pushed history.** (MEASURED, `bt/secret_scan.py` over a mirror of every ref, with textconv off)
- Commit `8e81ea73` (2026-07-28, "Baseline: 82 tests passing, pre-Milestone-1") added a `.env` file. Its variables are `KRAKEN_KEY`, `KRAKEN_SECRET`, `COINBASE_KEY`, `COINBASE_SECRET`, `IBKR_USER`, `IBKR_PASS` and `IBKR_GATEWAY_URL`. Names only; the values were not printed.
- The scan matched long, non-placeholder values on two key/secret lines.
- The file was deleted on 2026-08-05 (`fc01b82`), but deletion leaves history intact. `8e81ea73` is an ancestor of GitLab's current head `33d3740c` (`git merge-base --is-ancestor`), so **it is on the remote**.
- Whether the values are or were live is NOT established. Neither is the GitLab project's visibility.
- No other secret pattern exists anywhere in the repo's history (the full scan: 1 `.env` file, 2 assignment lines, nothing else). The vault's history is clean.
- **This exists today, with or without a nightly push.** The only remedy that works is to **rotate those credentials**. A history rewrite plus force-push cannot recall copies GitLab or any clone already holds, and it collides with "never force-push".

**F-2. A correction to the record (R4).** `research/SPLIT-breaktest.md` §9 Q1 and the CL-368 row say the branch is "597 commits ahead" of GitLab. That was true when measured, against a tracking ref last updated on 2026-10-03. **Someone pushed at 2026-10-22 13:06** (the reflog of `origin/m14/...` reads "update by push"). The branch is now **20 commits ahead, 0 behind** (`git rev-list --count 33d3740c..HEAD`, after `ls-remote`).
- Pushes in the window: 2026-10-02, 10-03 (twice), 10-22. They are manual and irregular.
- The vault is **266 commits ahead** of its remote (last push 2026-09-01).
- The evidence branch has never been pushed.

## 1. Proposal 1: the nightly backup (F104, CL-368)

### 1.1 What exists and what is at risk (MEASURED)

| Asset | Size | Where today | Off-machine copy |
|---|---|---|---|
| Repo history (all refs) | `.git` 672 MB; packed 201 MB; a mirror 652 MB | C: | GitLab, 20 commits behind |
| Vault history | `.git` 95 MB | C: | GitLab, 266 behind |
| Evidence branch `evidence/live-stores` | 39 commits | C: only | none |
| Live stores excluding `cache/` | 669 MB, 797 files | C: only | none |
| `data/cache` (vendor series) | 6.3 GB | C: only | refetchable from vendors (time and quota unmeasured) |
| `releases/` | 2.1 GB | C: only | rebuildable from a commit |
| Uncommitted working edits | 60 tracked files modified, 87 untracked (repo); 18 (vault) | C: only | none |
| `.env` | — | C: only | **must never leave** |

D: (7.4 TB) holds only system folders. No backup task exists, and File History (`fhsvc`) is stopped.

### 1.2 What may leave the machine, and what must not

- **Push to GitLab:** the trunk ref `m14/kc4-spa-and-library-backtesting` (repo) and `master` (vault). These are refs GitLab already holds, so a nightly push adds only new commits.
- **Do NOT push the evidence branch to GitLab.** It holds raw live-store copies, including `data/health/ibkr_cost_previews.jsonl`. That file carries IBKR-account-number-shaped strings (MEASURED, `git grep -lE '\b(DU|U)[0-9]{7,8}\b'`: 1 file on the evidence branch; 15 tracked files on trunk, which are already on GitLab and include `MILESTONE_LEDGER.md`, `STRATEGY_HISTORY.md` and `cost_registry.py`). It goes to D: only.
- **Never:** `.env` or `secrets/` (both gitignored, and none is tracked today: `git ls-files` shows no `.env`), and the live stores to any remote.
- **D: copy (local, not outward):** the non-cache stores, the evidence branch as a bundle, and the vault's working tree (its 18 uncommitted files are otherwise unbacked).

### 1.3 How a scheduled task authenticates (MEASURED and INFERRED)

- The remotes are SSH (`git@gitlab.com:meridian-wealth-group/amos.git` and `.../amos-vault.git`); `credential.helper` is `manager` (READ, git config).
- `~/.ssh` holds one key, `id_ed25519`.
- `git ls-remote` with `ssh -o BatchMode=yes` succeeded in 2 s from this session (MEASURED), so the key needs no interactive prompt here.
- A task as `info` (S4U) reads the same profile key (INFERRED: S4U runs with the user's local token, and SSH needs no Windows network credential).
- **Recommendation:** a GitLab **deploy key** with write access to these two projects only, used by the task through `GIT_SSH_COMMAND`, so the personal key is never the backup's credential. GitLab's protected-branch settings (force-push and deletion forbidden) apply server-side; their current state is UNVERIFIED.

### 1.4 The pre-push guard, break-tested (MEASURED, `bt/push_plants.py`)

All runs used synthetic repos and a local bare remote with `receive.denyNonFastForwards` and `receive.denyDeletes`.

| Case | Twin | Result |
|---|---|---|
| G4: a planted `KRAKEN_SECRET=<32 chars>` in the outgoing diff | an ordinary change | **refused** ("secret pattern added in the outgoing range"); twin PASS and pushed |
| G2: a **diverged** remote (it has a commit the local lacks) | fast-forward | **refused** by the guard; the plain push exited 1; the remote head was unchanged |
| a `--force` push against the bare remote | — | **refused** (exit 1) by `denyNonFastForwards` |
| G5: an **fb81af0-shaped poisoned commit**, a DESCENDANT that deletes 25 of 30 files with message "base" | an ordinary deletion of 1 of 30 | **git alone would accept it (a fast-forward)**; the guard refused it ("deletes 25 of 30 tracked files"); twin PASS |
| G5b: repo config carries `core.worktree` (CL-358's poisoning) | — | **refused** |
| G3: a missing object in the outgoing commit | — | **refused** (fsck) |

**The P3 result is the one that matters.** A nightly `git push` with no guard would have published fb81af0 automatically, because the poisoning produced a fast-forward. Git's own rules do not stop it; only a content guard does.

### 1.5 Restore drill (MEASURED)

- Synthetic: clone from the bare remote, tree equal to the known tree, 0.18 s.
- **Real:** clone of the trunk from the mirror into a fresh directory took **5.1 s** for the 1.5 GB working tree, and the tree equals the mirrored HEAD tree. Restoring the 669 MB non-cache store copy took **1.2 s**, with **0 files differing** (`diff -rq`).
- **What a git-only restore loses:** 60 + 87 working-copy files, 21,694 ignored live-store files, the vault's 18 uncommitted files, `.env`, and the 6.3 GB cache.
- With the D: copy, the loss is the cache, `.env` (by design, re-entered by hand) and anything changed since the last run.
- Warm-cache timings; cold-disk timings are unmeasured.

### 1.6 Failure modes and detection

| Failure | Behaviour |
|---|---|
| Remote down | no push; retry next night; the alarm fires after 26 h without a successful push |
| Non-fast-forward | refused (G2); P1 alert; a person resolves it; **never** force |
| Poisoned repo (fb81af0 shape, core.worktree) | refused (G5); P1 alert |
| Secret in the outgoing range | refused (G4); P0 alert |
| D: full or a partial copy | copy into a dated temp folder, verify the manifest digest, then rename; keep the last 7; check free space first |
| Silent no-run | the nightly writes a backup record (pushed head, remote head by `ls-remote` after the push, copy manifest digest); the watcher raises when there is no record for 26 h, **or when the remote head differs from the local head pushed** |

Restore: a monthly drill in the scratchpad (clone plus copy, tree-hash and manifest compare), recorded.

### 1.7 Ruling form

**Plain terms:** should a scheduled job copy the code and records off this disk every night, including a push to GitLab?

**Harm today:** one disk failure loses 669 MB of live stores, the evidence branch, the vault's last 266 commits and everything uncommitted. Pushes happen when someone remembers (4 in 30 days; the vault none in 52).

**Proposal, numbered:**
1. **Rotate the credentials exposed in `8e81ea73` first** (Kraken, Coinbase, IBKR), whatever is decided below.
2. A nightly task, as `info`, after the health nightly:
   - pushes ONLY the repo trunk ref and the vault `master` to their configured GitLab remotes, through the guard G1 to G5;
   - never `--force` and never a delete;
   - uses a deploy key.
3. In the same task, a copy to D:\AMOS-backup\<date>: the non-cache stores, an evidence-branch bundle, a vault working-tree copy and a manifest digest. Keep 7.
4. A backup record, and two watcher alarms: no backup for 26 h; remote head differs from the pushed head.
5. A monthly restore drill, recorded.

**Break-test:** §1.4 and §1.5. All four plants were refused, every twin passed, and the restore reproduced the known tree.

**Known gaps:**
- GitLab's server-side branch protection is unverified.
- The deploy key does not exist yet.
- Cold-disk timings are unmeasured.
- A D: copy shares the machine, so it does not survive theft, fire or a controller failure; only the push is off-site, and the stores never go off-site under this proposal.

**Options:**
- (A) the standing nightly push of the named refs plus the D: copy (recommended);
- (B) the D: copy only, with pushes by command;
- (C) the status quo.

**Recommendation:** (A), with item 1 first.

**One question:** rule (A), (B) or (C), and confirm the credential rotation?

## 2. Proposal 2: the second Windows account (F109, CL-367)

### 2.1 What it would enforce, and what it breaks

Today every AMOS task (Loop Manager, Nightly, Watcher, Bridge) runs as `info`, S4U, Limited. Every session runs as `info` too (MEASURED, `Get-ScheduledTask` principals; `whoami`). A write-deny ACL refuses the same user (MEASURED, §3 of `research/SPLIT-breaktest.md`), so an ACL cannot separate sessions from the loops while both are `info`.

A service account (say `amos-svc`) owning `releases/`, the live `data/` and `data/governance/releases.json`, with sessions as `info` given read-only access, **would enforce**:
- who may adopt or roll back (the state file and the `current` junction);
- that no session or test writes a live store.

**It would break, or require first** (MEASURED unless marked):

| What | Evidence | Consequence |
|---|---|---|
| **The interpreter is a per-user install** under `C:\Users\info\AppData\Local\Python\pythoncore-3.14-64`; `xdist` lives in `info`'s Roaming user site | `sys.base_prefix`, `find_spec` | `amos-svc` needs its own Python, or ACL access into `info`'s profile, which defeats the separation |
| **The environment does not match its own requirements**: `hmmlearn` and `reportlab` are listed in `requirements.txt` but NOT installed | `find_spec` | a fresh install for `amos-svc` would differ from today's, so **F108 (environment pins) must land first** |
| The nightly runs the **working copy's uncommitted code** | task XML | if it ran as `amos-svc` from the working copy, any session could edit code that `amos-svc` executes: a privilege bypass. It must run from the release first (F107 / G11) |
| The nightly, watcher and bridge write `data/health` | task actions | all three would move to `amos-svc` |
| Session tools write under `data/`: at least 4 of 32 `tools/*.py` (`breadth`, `data_gaps`, `evidence_snapshot`, `register_order`), plus the assignments ledger under `data/governance` written by the fault door, plus the mc gates' records | grep, approximate | they fail read-only, so **F106 (sealed suite and gates) must land first**, and the assignments ledger needs a session-writable home |
| Store floors and evidence snapshots live under the repo's `.git` | `store_floor.py` docstring (READ) | `amos-svc` needs `.git` write while sessions also commit there: shared write, no separation |
| The kill switch must stay writable by the operator | design | an explicit write grant on that file for `info`, or a signed command through the executor |
| The IBKR Client Portal gateway listens on localhost | INFERRED from the gateway's design | any local process of any account can call it; **an account split does not protect the broker session** |
| `.env` | — | moves to `amos-svc`'s profile; sessions lose the live keys (intended) |

### 2.2 Migration, and the 12 loops at cutover (INFERRED)

Reversible steps:
1. Create `amos-svc` with "log on as a batch job".
2. Give it its own pinned Python (after F108).
3. Grant it full access to `releases/` and `data/`, and keep `info` at full access at first (no behaviour change).
4. Move the four tasks to `amos-svc`, one at a time, Loop Manager last. Stopping and starting goes through `daemon_manager` (stop, then ensure); the 12 loops restart once, with a checkpoint first (F105 / step 5).
5. Only then reduce `info` to read-only on the live paths, except the kill switch.

Rollback at any step: re-own to `info` and point the tasks back.

**Not break-tested.** Creating a throwaway account needs administrator rights and alters the machine's real account database, which the brief forbids. The ACL behaviour was measured for the same user only.

### 2.3 Ruling form

**Plain terms:** should the loops run under their own Windows account, so that sessions physically cannot adopt a release or write live data?

**Harm today (residual if no):** any session, or a script it runs, can adopt or roll back the live code, edit a release stamp to read PASS, or write a live store. That is agreed against, not prevented. CL-358 is the measured instance of a harness writing where it should not.

**Options:**
- **(A) Do not create it now.** Keep authority agreed-not-enforced, with three cheap compensations:
  - (i) `adopt` refuses unless `--by` resolves to a ruling or ticket id (`tools/rulings_tickets.py`);
  - (ii) the gate verdict is recorded in the live state at build, as a stamp digest, and `adopt` refuses a stamp whose digest differs;
  - (iii) the nightly lists every adopt or rollback with no matching ruling.
  - Residual: a session that ignores the tools can still act; it is detected the next night, not prevented.
- **(B) A partial ACL**: `amos-svc` owns only `releases/` and `data/governance/releases.json`. It enforces adoption authority but leaves data writable. It needs the Python and F108 work; a smaller blast radius than (C).
- **(C) The full split**: loops, nightly, watcher and bridge as `amos-svc`, sessions read-only. It needs F106, F107 and F108 first, and still leaves the IBKR gateway and the kill switch as stated exceptions.

**Recommendation:**
- (A) now (the compensations are small and testable);
- (B) once F108 and F107 have landed, re-proposed with a throwaway-account break-test run by an elevated operator;
- (C) only if (B)'s break-test shows the data side is still reached by sessions after F106.

**Known gap:** none of (B) or (C) was executed. Their breaks are measured preconditions, not observed failures.

**One question:** rule (A), (B) or (C), and if (A), which of compensations (i) to (iii)?
