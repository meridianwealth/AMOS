# R-CL737 — the shared tree's ledger copy falls behind HEAD, and every later landing then fails to sync it

*2026-11-17. Session A10, worktree wt-A10. Cluster F119-S28-RELEASE-FLOW, row CL-737
(governance tooling; the row's ruling column reads `no`). Dispatched from batch B-4 (Hussain,
2026-11-17: "b-4 approve") as RESEARCH ONLY to station 3. The hold is the build order's, not a
ruling's. Nothing here is built and no claim is taken. Measured on HEAD bd8da1e2.*

Grades: **A** peer-reviewed and replicated · **B** practitioner-measured, self-published by a
seller (say what) · **C** marketing or anecdote · **E** worth pre-registering here.

---

## 1. Route (R4)

**The claim, with its file and quote.**

- `adaptive_apex/governance/commit_guard.py` `sync_worktree` returns `SyncResult(path, "CONFLICT", "... conflicting hunk(s) that are not insertions on both sides; the working copy is left as it was")`.
- `adaptive_apex/governance/safe_commit.py` `after_worktree_landing` turns that result into one printed line (`lines.append(f"  shared tree {p}: {state}...")`). Its docstring promises it "never raises — the commit has landed".
- Nothing later brings the copy up to HEAD.

| Step | What it returned |
|---|---|
| 1 our own cached data | **This step answered most of the claim.** Every Claude Code session transcript (`~/.claude/projects/*/*.jsonl`) holds the line the route printed about the sync. The census is in §5 |
| 2 the failing thing's docstring | `sync_worktree` says "a conflict is never written". That is right and deliberate. The docstring promises nothing about what happens next |
| 3 provenance and scope | CL-238 (F21, 2026-10-17) made the merge-forward for **blob commits in the shared tree**. CL-429 and CL-598 (F119) extended it to **landings from a worktree**. Neither scope covers a copy that is already behind |
| 4 who consumes the value | `tools/record_ruling.py:58` opens the working-copy `MILESTONE_LEDGER.md`. `adaptive_apex/governance/ledger_stage.py` (CL-103) refuses a whole-ledger commit that is missing a HEAD line; that is the refusal the row quotes. `tools/close_queue.py:19` already routes around the defect for one consumer: it reads "the committed head ... never in the shared tree, which a worktree landing can leave behind HEAD" |
| 5 the store of what happened | The transcripts (step 1). A3's own landing output for f1e56c93 is not in the surviving A3 transcript, which holds the hash only in later test text. **Which state that landing printed is still unread**, as the row says |
| 6 the ledger | Not needed. No ruling bears on re-syncing, and CL-238's merge-forward was ruled engineering |

**An asymmetry found at step 4.**

- The in-tree path (`tools/safe_commit.py`, in `main`, after `SC.sync_index`) calls `CG.record_unsynced` when the sync is not clean. A later working-tree commit that drops a recorded line is then refused as `UNSYNCED`.
- The worktree path (`after_worktree_landing`, then `bring_shared_path`) does **not** call it.
- Since 2026-11-09, most sessions land from a worktree.

## 2. Check what exists (S3, S4)

I ran `tools/capability_inventory.py --check` on these terms:

- `resync`, `stale copy`, `ledger copy`: no hits.
- `working copy`, `sync`, `drift`, `stale`: the relevant hits are `commit_guard`, `safe_commit`, `ledger_stage`, `locked_append`, `worktrees` and `shared_watch`.

I read each relevant hit:

- `governance/shared_watch.py` (F150 / CL-621) copies every change to the shared ledger. It pages when a copy LOSES lines against its previous copy. A copy that never GAINED a committed addendum has lost nothing, so the watcher cannot see this case.
- `tools/worktree.py sync` brings a WORKTREE up to the working line. It never touches the shared tree.
- Nothing compares the shared copy with HEAD except during a commit attempt.

**The absence, on record:** nothing re-syncs the shared copy after a non-clean sync. Nothing notices the copy is behind until a writer's commit is refused.

## 3. Differential (step 4)

**G1 — no re-sync, and the next sync uses the wrong base.**
- **Mechanism:** once the copy is behind, the next landing merges with base = that landing's own parent. Against that base, the copy shows a DELETION, so the merge conflicts again.
- **Predicts:** non-clean syncs come in runs, and a copy behind by one addendum conflicts even when no peer has edited it.
- **Evidence (§5):** P(non-clean | previous non-clean) = 29/70 = **41%**, against 40/261 = **15%** after a clean sync. The simulation conflicts with no peer edit.

**G2 — the merge misreads insertion-only landings as conflicts** (a CR or end-of-file artefact).
- **Predicts:** conflicts even when the copy is current.
- **Evidence:** the §5 simulation merges a current copy that carries a peer's append (`MERGED`, `MERGED_UNION`). G2 is not supported on these bytes. The one CR artefact that did exist was fixed by CL-755 (4d7969bf).

**G3 — the readers read the working copy instead of HEAD.**
- **Predicts:** fixing `record_ruling` alone would be enough.
- **Evidence:** the behind copy is also the copy every later sync merges into (G1). Fixing one consumer leaves the cascade in place. `close_queue` did exactly that, and the drift went on.

**G1 is the gap.** G3 is a real, secondary exposure, once per reader. The asymmetry in §1 is a third, smaller one.

## 4. Gap (R3)

**What is missing.** After a landing whose shared-copy sync is not clean:

1. nothing records which commit the copy last held;
2. nothing brings the copy up to HEAD;
3. every later landing merges with its own parent as base. The behind copy cannot match that base, so the merge conflicts and the copy stays behind.

**What the system does without it.** The copy stays behind until someone notices a refused commit. That person then:

1. builds a HEAD-plus-mine blob;
2. proves by hand that the copy holds no line HEAD lacks;
3. rewrites the copy to HEAD's bytes under the append lock.

This is the repair the row records at 2026-11-16 ~18:55Z. Until it happens, `record_ruling` and the dated-note tools read a ledger that is not the committed one.

**What the mechanism must do that the check does not require:**
- bring the copy up at the FIRST later chance (the next landing, or on demand), without waiting for a refused commit;
- keep every uncommitted peer line;
- work for every shared path the route syncs, not only the ledger.

## 5. Measured on our stores

**Census.** The script is in Appendix A. It reads every session transcript, takes tool output only, and keeps one row per landed commit, deduplicated by sha. **332** landings printed a ledger sync line between 2026-10-17T13:20Z and 2026-11-17T14:17Z.

| Path | State | n |
|---|---|---|
| in-tree landing (printed "working tree") | MERGED | 144 |
| worktree landing (printed "shared tree") | MERGED | 61 |
| in-tree | **CONFLICT** | **55** |
| in-tree | CURRENT | 53 |
| in-tree | **RACED** | **10** |
| worktree | **CONFLICT** | **4** |
| in-tree | MERGED_UNION | 2 |
| worktree | MERGED_UNION | 2 |
| worktree | **RACED** | **1** |

**70 of 332 landings (21%) left the shared copy as it was.**

**Persistence.**
- After a non-clean sync, the next was also non-clean in **29/70 (41%)**.
- After a clean sync, the next was non-clean in **40/261 (15%)**.

The runs show up by date:
- 2026-10-17, 13:20–15:25Z: five;
- 2026-10-26, 12:14–18:54Z: ten;
- 2026-11-03, 12:04–17:13Z: nine.

Persistence is 41% rather than 100% because the runs end when a session repairs the copy by hand.

**Limits of the census.**
- A landing whose transcript was compacted away is missing, so 332 is a floor.
- The census reads the ledger only. Other blob-synced paths are not counted.

**Simulation on real bytes.** The script is in Appendix B. It calls `CG.sync_worktree` itself on these ledger versions:
- P = f1e56c93^;
- A = f1e56c93 (addendum 1251);
- B = e44a4864.

| Shared copy | Landing | State |
|---|---|---|
| current (A + a peer's appended line) | A → B | MERGED |
| **behind (P + a peer's line)** | A → B | **CONFLICT** |
| **behind (P), no peer edit at all** | A → B | **CONFLICT** |
| current (P + a peer's line) | P → A (A3's own landing) | MERGED_UNION |

The simulation reproduces the row's 18:48Z refusal: a copy missing 1251 conflicts on the next landing even with no other writer. On a current copy, A3's own landing would have merged. So whatever started this run happened at or before 18:44Z, and it is still unread (§1, step 5).

## 6. Classification (step 6)

The fix touches none of the delegation interval's stop classes:
- no money, venue order, universe or compliance;
- no §51 or §46.3 amendment;
- no external send.

It writes the ledger's WORKING COPY. The ruled CL-238 merge-forward already does that, under the same lock. It never writes a commit, so the append-only rule is not engaged. Any figure it needs (§10) lies outside a decision path.

**Engineering, no ruling.** This agrees with the row's `no`.

## 7. Pre-mortem (step 7): "a month from now the fix has failed. Why?"

1. The automatic re-sync wrote a copy that lost a peer's uncommitted line. This is the 2026-11-10 emptying class; `shared_watch` exists because of it.
2. It chose a base that was too old, and a struck line came back as live text.
3. It raced an appender: either it took no lock, or it held the lock long enough that an appender gave up after 60 s.
4. It re-encoded line endings again (the CL-755 class).
5. It fixed the ledger only, and the same cascade went on in the vault register or `CLAUDE.md`.
6. It was a separate "resync" verb that nobody ran, so the drift moved somewhere else.

## 8. Research (step 8)

**R1 — Khanna, Kunal & Pierce, "A Formal Investigation of Diff3", FSTTCS 2007, LNCS 4855, pp. 485–496.**
- **Grade: A.** Peer-reviewed, and the formal reference for the algorithm `git merge-file` implements.
- **Quoted (§1 and §4.2):**
  - "a number of seemingly natural intuitions are incorrect in general"
  - "Fact 4.2.2. Diff3 is not idempotent"
  - "re-running diff3 after a partially conflicting run can have unexpected consequences"
- **Bearing:** retrying the same merge is not a re-sync, and a merge is only as good as its base. This argues against "retry until clean" and for choosing the right base.

**R2 — git-config(1), `receive.denyCurrentBranch`, the local Git for Windows docs.**
- **Grade: B.** The tool's primary documentation; the git project sells nothing.
- **Quoted:**
  - "Such a push is potentially dangerous because it brings the HEAD out of sync with the index and working tree. ... Defaults to "refuse"."
  - `updateInstead` "will refuse the push if the working tree or the index have any difference from the HEAD"
- **Bearing — this is the source that argues the other way.** Git's own answer to moving a checked-out branch under a dirty tree is to REFUSE the move. The estate lands under the shared tree on purpose (28.F), so it owes what git declines to do: either a correct merge forward or a recorded stale state.

**R3 — Jujutsu docs, "Working copy", section on stale working copies (docs.jj-vcs.dev).**
- **Grade: B.** Primary documentation of an open-source tool; its lead author is employed by Google, which sells nothing here.
- **Quoted:**
  - "If step 3 doesn't happen for some reason, the working copy is considered "stale"."
  - "the working copy (`.jj/working_copy/`) keeps track of which operation it was last updated to."
  - "use `jj workspace update-stale` to update the files in the working copy."
- **Bearing:** this is exactly the pattern the gap needs: record what the copy was last synced to, detect staleness against that record, and update from THAT base. Note that jj's update is a manual command, which is pre-mortem 6.

**Decide on A, let B shape.**
- From R1: the cascade is the predictable result of merging with a base the copy never held. The fix is the base, not a retry.
- From R2 and R3: the shape is a recorded sync point and an update from it.

## 9. Reconciliation (step 9)

**Code against vault: an unbuilt intent, not a stale document.** CL-238 (ruled) intends that "the working-tree file is three-way merged forward when the merge is clean and verified". The code does this, and it is right to refuse an unclean merge. The ruled intent never covered a copy that is ALREADY behind, and CL-238's own plant always starts from a current copy.

**Code against code: also an unbuilt intent.** The in-tree path records unsynced lines; the worktree path does not. Both come from one row's lineage, built three weeks apart (CL-238, then CL-429 / CL-598). The later path copied the merge but not the record.

**Code against research: an assumption overturned.** The code implicitly assumes "the next landing will merge it forward". R1 overturns that: diff3 with the landing's own parent as base cannot repair a copy that missed an earlier landing (§5, the third simulation row).

**Consumer against producer: a contradiction between two owners.** `close_queue` already knows the shared tree "can [be left] behind HEAD", and reads HEAD instead. One owner routed around a defect that another owner never closed. Under R4 clause (a), that contradiction IS the finding.

## 10. Options for the build (none adopted here; the build runs the four steps)

- **O1 — contained base.** On every sync, use as the merge base the NEWEST commit in the path's history whose added lines the copy holds in full, not the landing's parent. This is a stateless form of jj's recorded operation.
  - When the copy is current, nothing changes: the base is the parent.
  - When the copy is behind, both sides read as pure insertions and the merge succeeds.
- **O2 — record and re-sync.**
  - Record the commit each shared copy was last brought to, beside the existing unsynced record.
  - At the next landing of any path, re-run the sync from that recorded base.
  - Also offer an on-demand command that runs under the same lock.
- **O3 — refuse the landing** when the shared sync would not be clean (git's default, R2).
  - This stops every landing behind one stale copy.
  - It cannot be made honest after the fact, because the ref has already moved.
- **O4 — readers read HEAD.** Each reader reads HEAD plus the copy's uncommitted additions. This works one consumer at a time and leaves G1 in place (§3, G3).
- **O5 — the worktree path records unsynced lines**, as the in-tree path does. Small, and a guard only.

**Leaning, for the build to break-test: O1, with O5 alongside.** O1 covers four of the pre-mortem's risks:
- the NEXT landing repairs the copy automatically, so no command has to be remembered (pre-mortem 6);
- `_exact_combination` still proves nothing is lost (pre-mortem 1);
- it runs under the existing lock (pre-mortem 3);
- it applies to every shared path the route syncs, not only the ledger (pre-mortem 5).

**Owed at build time:**
- the bound on how far back the base search walks, a figure owed under R1 (it lies outside a decision path);
- the break-test O1 must survive, pre-mortem 2: a struck line that a behind copy still holds unstruck must not be read as the copy's own insertion.

## 11. Station 3 — where this stops

Research is complete to station 3:
- the route;
- the check of what exists;
- the differential;
- the gap;
- the classification;
- the pre-mortem;
- the graded research;
- the reconciliation;
- the measurement on our own stores.

**Still owed by the build:**
- the contract (step 11);
- the plants (step 12): RED is a copy behind by one landing that conflicts with no peer edit (§5, third row); its GREEN twin is §5's first row;
- the simulation and break-test of O1 against O2 (steps 13 and 14);
- the blind read, if the row's queue position requires one.

**Open fact:** the state A3's f1e56c93 landing printed. The row's author has asked A3.

---

## Appendix A — the census script, verbatim (run 2026-11-17, about 16:55Z)

```python
"""Census: per landed commit, the sync state the route printed for MILESTONE_LEDGER.md."""
import json, glob, os, re, sys, collections
root = os.path.expanduser("~/.claude/projects")
pat_c = re.compile(r"COMMITTED ([0-9a-f]{7,40}) on \S+( \(from the worktree [^)]*\))?")
pat_s = re.compile(r"(shared tree|working tree) MILESTONE_LEDGER\.md: ([A-Z_]+)(?: - ([^\n]*))?")
seen = {}
def texts(o):
    if isinstance(o, str): yield o
    elif isinstance(o, list):
        for x in o: yield from texts(x)
    elif isinstance(o, dict):
        for k, v in o.items():
            if k in ("content", "text", "stdout"): yield from texts(v)
for f in glob.glob(os.path.join(root, "*", "*.jsonl")):
    for line in open(f, encoding="utf-8", errors="replace"):
        if "MILESTONE_LEDGER.md:" not in line or "COMMITTED" not in line: continue
        try: d = json.loads(line)
        except ValueError: continue
        if d.get("type") != "user": continue   # tool results only
        for t in texts(d.get("message", {})):
            for blk in re.split(r"(?=COMMITTED [0-9a-f]{7,40} on )", t):
                m = pat_c.match(blk)
                if not m: continue
                s = pat_s.search(blk[:4000])
                if not s: continue
                sha = m.group(1)[:9]
                seen.setdefault(sha, (d.get("timestamp", "")[:16], s.group(1), s.group(2), (s.group(3) or "")[:90], os.path.basename(os.path.dirname(f))))
cnt = collections.Counter((v[1], v[2]) for v in seen.values())
print("landings with a ledger sync line:", len(seen))
for k, n in cnt.most_common(): print(f"  {k[0]:12s} {k[1]:13s} {n}")
print("non-clean:")
for sha, v in sorted(seen.items(), key=lambda x: x[1][0]):
    if v[2] not in ("MERGED", "CURRENT", "MERGED_UNION"):
        print("  ", sha, *v)
# Conditional: P(next sync non-clean | this one non-clean) vs base rate, in time order.
seq = [v[2] for _, v in sorted(seen.items(), key=lambda x: x[1][0])]
bad = lambda s: s not in ("MERGED", "CURRENT", "MERGED_UNION")
pairs = list(zip(seq, seq[1:]))
nb = [b for a, b in pairs if bad(a)]; ng = [b for a, b in pairs if not bad(a)]
print(f"base rate non-clean {sum(map(bad, seq))}/{len(seq)}")
print(f"after a non-clean: {sum(map(bad, nb))}/{len(nb)} non-clean; after a clean: {sum(map(bad, ng))}/{len(ng)}")
print("first:", min(v[0] for v in seen.values()), "last:", max(v[0] for v in seen.values()))
```

## Appendix B — the simulation script, verbatim (run 2026-11-17, about 16:58Z; took about 4 minutes on the 8 MB ledger)

```python
"""Does a shared copy already behind HEAD make the NEXT landing's sync CONFLICT?
Real ledger bytes: P = f1e56c93^ (before A3's 1251), A = f1e56c93 (1251), B = e44a4864 (the note).
Copy C1 = P + a peer's appended line (behind HEAD by 1251).  Copy C0 = A + the same line (current)."""
import os, subprocess, sys, tempfile
sys.path.insert(0, r"C:/dev/AdaptiveApex/wt-A10")
from adaptive_apex.governance import commit_guard as CG
R = r"C:/dev/AdaptiveApex/wt-A10"
def show(rev):
    return subprocess.run(["git", "-C", R, "show", f"{rev}:MILESTONE_LEDGER.md"], capture_output=True).stdout.decode("utf-8").replace("\r\n", "\n")
P, A, B = show("f1e56c93^"), show("f1e56c93"), show("e44a4864")
peer = "\nA PEER'S UNCOMMITTED DATED NOTE, appended at the end.\n"
for name, copy, base, theirs in (
        ("copy current (A+peer), landing A->B", A + peer, A, B),
        ("copy behind  (P+peer), landing A->B", P + peer, A, B),
        ("copy behind  (P), no peer edit, landing A->B", P, A, B),
        ("copy current (P+peer), landing P->A  [A3's own landing]", P + peer, P, A)):
    d = tempfile.mkdtemp(); subprocess.run(["git", "init", "-q", d])
    with open(os.path.join(d, "MILESTONE_LEDGER.md"), "wb") as fh: fh.write(copy.encode())
    r = CG.sync_worktree(d, "MILESTONE_LEDGER.md", base, theirs, lock_timeout=5)
    print(f"{name:58s} -> {r.state}  {r.detail[:70]}")
```

Output, verbatim:

```
copy current (A+peer), landing A->B                        -> MERGED
copy behind  (P+peer), landing A->B                        -> CONFLICT  1 conflicting hunk(s) that are not insertions on both sides; the worki
copy behind  (P), no peer edit, landing A->B               -> CONFLICT  1 conflicting hunk(s) that are not insertions on both sides; the worki
copy current (P+peer), landing P->A  [A3's own landing]    -> MERGED_UNION
```
