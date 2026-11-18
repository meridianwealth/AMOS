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

---

## 12. Dated addition, 2026-11-17 ~17:40Z: STEP 1 of four, each option broken ALONE

*amos-assistant routed CL-737 to a build ahead of CL-767 (message of 2026-11-17: "Take CL-737 through the four steps and build it (O1 contained merge base + O5, and record_unsynced on the worktree path) BEFORE CL-767 ... On A3's f1e56c93 landing state: read it as part of step 1"). The four steps are: break each option alone; fetch and quote sources at the breaks; refine and restate; then a pre-registered simulation committed before its first run. Each step is its own commit. This section is step 1.*

### 12.1 The open fact, read: A3's landing most likely RACED

A3 cannot give the printed line: "I piped both ledger landings ... through grep for COMMITTED/REFUSED/Nothing only, so the line for the shared tree's MILESTONE_LEDGER.md was discarded unread. I won't guess it." (A3 to the assistant, 2026-11-16). This is the trap in the memory note "Keep safe_commit output".

The shared-file watcher's copy index answers it instead: `data/governance/shared_watch/ledger/index.jsonl` in the live tree, one row per content change, recorded at 1 s polling.

| Copy at (Z) | bytes | lines | Reading |
|---|---|---|---|
| 18:34:52 | 9,188,313 | 103,121 | after my 690782cd (MERGED) |
| 18:41:33 | **9,190,213** | **103,123** | **byte-equal to `git cat-file --filters d5efdabe:MILESTONE_LEDGER.md`** (9,190,213 bytes, 103,123 CRLF lines). The copy was CURRENT when A3 landed |
| (18:44:53) | — | — | A3 lands f1e56c93 (+36 lines, addendum 1251). The shared-copy sync starts |
| 18:45:53 | 9,191,902 | **103,125** | **+2 lines, not +36**: the assistant's note (e44a4864 commits exactly +2). The ONLY change between 18:41:33 and 18:48 |
| 18:48:52 | 9,195,679 | 103,161 | = 103,123 + 36 + 2: the copy is now HEAD at e44a4864 (the hand repair) |

**Timing, measured on this tree today.** `sync_worktree` for A3's exact landing (base d5efdabe, commit f1e56c93, copy = d5efdabe's bytes) returns MERGED in **62.0 s**. Of that, one `_added` (difflib `SequenceMatcher` over 103k lines) takes **31.6 s**, and it runs twice. The pre-CL-755 code (`4d7969bf^`) also returns MERGED on the same inputs. So the sync code itself was not the seed.

**Inference (D, our own measurement; not a printed line):**
- The copy was equal to the sync's base when it started. That rules out CONFLICT: the replay merges.
- The sync wrote nothing, or a +36 copy would exist.
- The one other write landed at 18:45:53, inside the window 18:44:53 + 62 s = 18:45:55.
- The sync compares the file with what it read 62 s earlier, finds it changed, and returns **RACED**: "left as the other writer made it".
- LOCKED would need the append lock held for 60 s, and no appender holds it that long.

**This widens the gap (R3: a gap misidentified is the finding).** The cascade has a SEED as well as a PROPAGATION:

- **S (seed).** The sync is slow: ~62 s on the ledger, quadratic-ish in its line count, and growing as the ledger grows. Any append in that window makes it RACED, and RACED leaves the copy behind. The census holds 11 RACED of 332.
- **P (propagation).** Once the copy is behind, every later sync merges with the wrong base and CONFLICTs (§5), until a hand repair.

An option that fixes P alone still repairs at the next landing. An option that fixes S alone still leaves CONFLICT seeds (a peer's real edit of a base line) to propagate. **Both are owed.**

### 12.2 The options, now seven, each broken alone

Each option was tried against the seven-item checklist and the pre-mortem (§7). "Breaks" names what breaks it. "Survives as" says what is left after the fix, or "dropped".

**O1 — contained base.** Merge with base = the newest commit on the path's history whose lines the copy holds.
- **B1.1 — membership by set.**
  - Measured over the last 150 ledger commits (`b12.py`, Appendix C): a SET test ("every line the commit added is somewhere in the copy") is fooled by **1 of 150** commits, a commit whose added lines all already occur elsewhere.
  - A MULTISET test with the commit's FULL counts (`copy[l] >= C[l]` for each line `l` C added) cannot be fooled by the parent: the parent holds `C[l] - k` copies by construction.
  - **Fix:** the full-count multiset.
- **B1.2 — a wrong base fails SAFE, never silently.**
  - Base too new (the copy lacks a line the base has): the copy reads as a deletion, giving CONFLICT, which is today's state and no loss.
  - Base too old: the commit's changes between that base and the true sync point are already in the copy, and diff3 takes an identical change on both sides as no conflict.
  - Either way, `_exact_combination` and the raw-line superset check (`_encode_preserving`) still guard the write.
  - **Not a break:** it is the reason O1 is safe to adopt.
- **B1.3 — cost.** Each candidate merge is ~62 s on the ledger, so a walk that MERGES per candidate is out.
  - **Fix:** choose the candidate by the multiset test (one `git show` and one Counter per candidate, milliseconds), then run ONE merge.
  - The walk bound K is a figure owed under R1 (step 3). It sits outside a decision path.
- **B1.4 — a struck line (pre-mortem 2).**
  - A commit after the copy's true point strikes line L into ~~L~~.
  - The contained base holds L, the copy holds L, the commit holds ~~L~~. That is one-sided, so the strike applies. Correct.
  - A peer's UNCOMMITTED strike of the same L, where the commit also changes L, gives a real conflict, refused. Correct.
  - **Not a break.**
- **B1.5 — it does nothing for the seed S.** O1 repairs at the NEXT landing, so the copy is still behind between landings, where record_ruling reads it. At ~100 ledger landings a day the gap is minutes. **Not fatal, but not alone.**
- **B1.6 — duplicates a module?** No. It is a base choice inside `sync_worktree`.
- **B1.7 — reopens a ruling?** No. CL-238's merge-forward and its proofs are unchanged.
- **Survives as:** a full-count multiset over candidate commits, then one merge.

**O2 — record the sync point, and re-sync from it.**
- **B2.1 — the record can lie.** A hand repair, Obsidian, or `git show HEAD:... > MILESTONE_LEDGER.md` (A3's own habit, 12.1) changes the copy without touching the record. A stale record names a wrong base: safe by B1.2, but it must then be VALIDATED, and the validation is O1's containment test. So O2 is O1 plus state that can drift.
- **B2.2 — trigger.** "Re-sync at the next landing of ANY path" puts a 62 s ledger merge on every landing, including non-ledger ones.
- **Survives as:** nothing separate. **Dropped:** O1 is O2 with the record derived from the copy each time, which cannot drift (jj records it, R3; we can compute it).

**O3 — refuse the landing when the shared sync would not be clean.**
- **B3.1:** one behind copy then blocks EVERY peer's ledger landing until a hand repair. The cost moves from one note to all landings.
- **B3.2:** the prediction runs before `update-ref` and goes stale within the 62 s window (the S race).
- **Dropped:** it cannot be made honest. The ref moves before the shared copy can be written, and refusing in advance trades a stale copy for a blocked estate.

**O4 — readers read HEAD.**
- **B4.1:** per consumer. `record_ruling`, `verify_citations`, the dated-note tools, `ledger_stage` and the tests that read the NEWEST addendum each need it. The list is open-ended, and the copy is still what writers append to, so the cascade continues.
- **Dropped** as a fix. `close_queue` keeps its HEAD read as defence.

**O5 — the worktree path records unsynced lines.**
- **B5.1 — where the record lives.** `_stale_file(repo, path)` resolves `git rev-parse --git-dir` of the repo it is given. From a worktree that is `.git/worktrees/wt-X`, which the shared tree's commits never read. **Fix:** record under the SHARED tree (`main`), which is where `unsynced_hits` is read for its working-tree commits.
- **B5.2 — cost.** `record_unsynced` needs `_added` (31.6 s) on a non-clean sync only. Acceptable, and paid only on failure.
- **B5.3 — redundancy with CL-103.** `ledger_stage` already refuses a whole-ledger commit missing a HEAD line. For the LEDGER, O5 adds the commit that landed the lines to the refusal's text. For OTHER shared paths (the vault is its own repo; `CLAUDE.md`, `POINTERS.md`), it is the only guard.
- **Survives as:** recording under `main`.

**O6 (new, from 12.1) — make the sync fast, so the race window shrinks.**
- Replace the two `difflib.SequenceMatcher` passes in `_added` with a linear count: lines added = the multiset difference, side minus base, which is what the callers compare against. Or use `git diff --numstat`-class tooling.
- **B6.1 — is the multiset difference the same set as `_added`?** `_added` counts insert and replace lines from an alignment. A multiset difference misses a line moved within the file, which counts as added in an alignment but not by count. Every caller asks "does the merge keep every line this side added?". A moved line is still present by count, so the count test is the SAFER reading of that question. To be shown on real bytes in step 4.
- **B6.2 — the race is shrunk, not removed.** A write inside a sub-second window is still RACED. That is why O7 exists.
- **Survives**, pending step 4's equivalence check.

**O7 (new) — on RACED, redo the merge from the new bytes.**
- Re-read the copy and merge again, bounded to N attempts.
- **B7.1 — livelock.** With an appender writing every few seconds and a 62 s merge, every attempt races. That is the S finding again. O7 is honest only with O6.
- **B7.2 — duplicates?** `locked_append` serialises appenders but not this read-merge-compare. No duplicate.
- **Survives** with O6. The bound N is chosen a priori in step 3.

### 12.3 Where step 1 leaves the build

- **O1 + O5 (routed) stand**, with three fixes: the full-count multiset (B1.1), choosing the candidate before merging (B1.3), and recording under `main` (B5.1).
- **Step 1 adds O6 + O7 for the seed.** Without them, O1 repairs at the next landing while the window that made A3's sync RACE grows with the ledger.
- **O2, O3 and O4 are dropped**, each for the reason above.
- Step 2 fetches and quotes sources at B1.2, B1.3 (base choice in the literature), B6.1 (multiset against alignment) and B7.1 (optimistic retry and livelock).

### Appendix C — step 1's scripts, verbatim

`b12.py` (output: "150 commits: set test fooled 1, multiset test fooled 1". The multiset line there tests the PARENT's count against the ADDED count, `par[l] >= k`. That is the mis-specified test B1.1 replaces with the commit's full count, under which the parent cannot pass.)

```python
"""B1.2: of the last N ledger commits, how many add ONLY lines (non-blank, CR-folded) that the
parent already carries (so a set test 'copy holds the added lines' passes WITHOUT the commit),
and how many under a multiset test (count of each added line in copy >= count in the commit)?"""
import subprocess, collections, sys
R = r"C:/dev/AdaptiveApex/wt-A10"; N = int(sys.argv[1])
def g(*a): return subprocess.run(["git","-C",R,*a],capture_output=True).stdout.decode("utf-8","replace")
shas = g("log","--format=%H",f"-{N}","--","MILESTONE_LEDGER.md").split()
set_fool = ms_fool = 0
for c in shas:
    par = collections.Counter(l for l in g("show",f"{c}^:MILESTONE_LEDGER.md").replace("\r\n","\n").split("\n") if l.strip())
    cur = collections.Counter(l for l in g("show",f"{c}:MILESTONE_LEDGER.md").replace("\r\n","\n").split("\n") if l.strip())
    added = cur - par
    if not added: continue
    if all(par[l] > 0 for l in added): set_fool += 1
    if all(par[l] >= k for l, k in added.items()): ms_fool += 1
print(f"{len(shas)} commits: set test fooled {set_fool}, multiset test fooled {ms_fool}")
```

`timing.py` (output: "_added once: 31.6 s", "sync_worktree: MERGED in 62.0 s")

```python
"""Wall time of today's sync_worktree for A3's landing (d5efdabe -> f1e56c93) into a copy equal to d5efdabe, split by phase."""
import os, subprocess, sys, tempfile, time
R = r"C:/dev/AdaptiveApex/wt-A10"; sys.path.insert(0, R)
from adaptive_apex.governance import commit_guard as CG
def show(rev): return subprocess.run(["git","-C",R,"show",f"{rev}:MILESTONE_LEDGER.md"],capture_output=True).stdout.decode("utf-8").replace("\r\n","\n")
def raw(rev): return subprocess.run(["git","-C",R,"cat-file","--filters",f"{rev}:MILESTONE_LEDGER.md"],capture_output=True).stdout
base, theirs, copy = show("d5efdabe"), show("f1e56c93"), raw("d5efdabe")
t = time.perf_counter(); CG._added(base.split("\n"), theirs.split("\n")); print(f"_added once: {time.perf_counter()-t:.1f} s", flush=True)
d = tempfile.mkdtemp(); subprocess.run(["git","init","-q",d]); open(os.path.join(d,"MILESTONE_LEDGER.md"),"wb").write(copy)
t = time.perf_counter(); r = CG.sync_worktree(d, "MILESTONE_LEDGER.md", base, theirs, lock_timeout=5)
print(f"sync_worktree: {r.state} in {time.perf_counter()-t:.1f} s", flush=True)
```

`seed.py` (output: "copy bytes 9190213 CRLF 103123 LF 103123 lone CR 0", "pre-CL-755 -> MERGED", "today -> MERGED". Its argument is `git show 4d7969bf^:adaptive_apex/governance/commit_guard.py` saved to a file.)

```python
"""Seed of the 2026-11-16 18:44Z run: A3's landing d5efdabe -> f1e56c93 into a shared copy
equal to d5efdabe's checkout bytes (the ledger as 393c3618 left it), under the sync code
BEFORE CL-755 (4d7969bf^) and under today's."""
import importlib.util, os, subprocess, sys, tempfile
R = r"C:/dev/AdaptiveApex/wt-A10"; sys.path.insert(0, R)
from adaptive_apex.governance import commit_guard as NEW
spec = importlib.util.spec_from_file_location("old_cg", sys.argv[1]); OLD = importlib.util.module_from_spec(spec); sys.modules["old_cg"] = OLD; spec.loader.exec_module(OLD)
def show(rev): return subprocess.run(["git","-C",R,"show",f"{rev}:MILESTONE_LEDGER.md"],capture_output=True).stdout.decode("utf-8").replace("\r\n","\n")
def raw(rev): return subprocess.run(["git","-C",R,"cat-file","--filters",f"{rev}:MILESTONE_LEDGER.md"],capture_output=True).stdout
base, theirs, copy = show("d5efdabe"), show("f1e56c93"), raw("d5efdabe")
print("copy bytes", len(copy), "CRLF", copy.count(b"\r\n"), "LF", copy.count(b"\n"), "lone CR", copy.count(b"\r")-copy.count(b"\r\n"), flush=True)
for name, mod in (("pre-CL-755", OLD), ("today", NEW)):
    d = tempfile.mkdtemp(); subprocess.run(["git","init","-q",d])
    open(os.path.join(d,"MILESTONE_LEDGER.md"),"wb").write(copy)
    r = mod.sync_worktree(d, "MILESTONE_LEDGER.md", base, theirs, lock_timeout=5)
    print(f"{name:11s} -> {r.state}  {r.detail[:110]}", flush=True)
```

---

## 13. Dated addition, 2026-11-17 ~18:00Z: STEP 2 of four, sources fetched and quoted at each break

| Break | Source | Grade | Quoted | What it changes |
|---|---|---|---|---|
| B1.2, base choice | git-merge-base(1), git-scm.com/docs/git-merge-base | B (primary docs; the git project sells nothing) | "git merge-base finds the best common ancestor(s) between two commits to use in a three-way merge. One common ancestor is *better* than another common ancestor if the latter is an ancestor of the former." On the fork-point case: "B0^..D is **not** the range of commits you would want to replay ... (it includes B0, which is not what you wrote ...)" | **Supports O1's rule.** The right base is the BEST (newest) ancestor both sides share. The landing's parent is not an ancestor of a behind copy's content: the copy never held it. The newest commit the copy fully holds is the copy's best common ancestor with HEAD. The fork-point passage is git's own statement that a base that is too old replays changes that are "not what you wrote". In O1's case those changes already sit on both sides, which is identical-change territory (B1.2, and R1 below) |
| B1.2, safety of an identical change | Khanna, Kunal & Pierce 2007 (R1 in §8), §3 and Fig. 1 | A | the algorithm "examines what has changed in each chunk and decides what changes can be propagated ... the second chunk is changed only in A (by inserting 4,5), so this change can be propagated" | Only chunks that changed on BOTH sides DIFFERENTLY conflict. A change both sides already carry is propagated, not refused. This confirms the "base too old" leg of B1.2 |
| B1.3 and B6.1, cost | Python 3 docs, `difflib`, "The difflib algorithm" | B (primary documentation; the PSF sells nothing) | "`difflib`'s algorithm is quadratic time for the worst case and has expected-case behavior dependent in a complicated way on how many elements the sequences have in common". On the junk heuristic: "if the second input sequence is at least 200 items long, items that account for more than 1% it are considered junk". The route sets `autojunk=False` | **Explains the 31.6 s.** With autojunk off, 103k-line inputs whose blank and rule lines repeat thousands of times are the "complicated" case. Every pass grows with the ledger |
| B6.1, the alternative | Myers, "An O(ND) Difference Algorithm and Its Variations", *Algorithmica* 1 (1986) 251–266 | A (peer-reviewed; the algorithm behind git's own diff) | abstract, as listed by the Leipzig DBS record (the PDF host refused connection; secondary for the WORDING, primary for the result): "a simple O(ND) time and space algorithm ... where N is the sum of the lengths of A and B and D is the size of the minimum edit script"; "expected running time is O(N + D²)" | A landing adds tens of lines to a 103k-line file, so D is small and Myers is near-linear. `git merge-file` already runs it. **But B6.1's chosen fix is the multiset count, not Myers:** "does the result keep every line each side added?" is a COUNT question. A line moved inside the file is still kept by count. The count is O(N) with no alignment |
| B7.1, livelock | Kung & Robinson, "On Optimistic Methods for Concurrency Control", *ACM TODS* 6(2), 1981, §3 and §6 | A (peer-reviewed; the founding paper of optimistic concurrency) | "what should be done in the case in which validation repeatedly fails? ... If the concurrency control detects a "starving" transaction (this could be detected by keeping track of the number of times validation for a given transaction fails), the transaction can be restarted, but without releasing the critical section semaphore. This is equivalent to write-locking the entire database, and the "starving" transaction will run to completion." And §6: "in an optimistic approach, the major difficulty is starvation, which can be solved by using locking." | **Reshapes O7.** Do not retry without bound: after the bound, redo the merge HOLDING the lock. The ledger's lock is the appenders' own `<path>.lock`, which every `locked_append` writer takes, so they wait instead of racing. Honest only when the merge is short compared with the appenders' 60 s bound (`SYNC_LOCK_TIMEOUT_S`). That is O6's job |
| B5.1, where the record lives | git-worktree(1), local Git for Windows docs | B (primary docs) | "git worktree add /path/other/test-next next creates the linked worktree in /path/other/test-next and also creates a $GIT_DIR/worktrees/test-next directory ... Within a linked worktree, $GIT_DIR is set to point to this private directory" | Confirms B5.1. A record written from a worktree with `_stale_file(worktree, ...)` lands where the shared tree's commits never look. Write it with the SHARED tree's root |

**The source that argues the other way, at the breaks.** Kung & Robinson's own conclusion is that optimistic methods suit only "systems where transaction conflict is highly unlikely". The census measured 11 RACED and 59 CONFLICT out of 332 (§5), so contention on the ledger copy is NOT unlikely. Read straight, the paper argues for pessimistic locking of the whole sync from the start, not for retrying. Step 3 weighs it: with O6 making the merge short, holding the appenders' lock for the whole read-merge-write costs an appender a short wait. That is K&R's locking remedy, taken as the first move rather than the last.

---

## 14. Dated addition, 2026-11-17 ~18:20Z: STEP 3 of four, refined and restated

### 14.1 The gap, restated

After a landing, the shared copy of a synced path can be left behind HEAD in two ways:

- **Seed.** The sync takes ~62 s on the ledger and races any appender in that window (RACED). A peer's real edit of a base line also leaves it behind (CONFLICT).
- **Propagation.** Once the copy is behind, every later sync merges against the landing's own parent. That is the wrong base, so it CONFLICTs until someone repairs the copy by hand.

Without the fix, the copy stays behind. Readers (`record_ruling`, the dated-note tools) read a ledger that is not the committed one. The next shared-tree writer is refused and must hand-build a blob and re-sync under the lock.

### 14.2 The design, restated: four parts, each traced to its break and source

**D1, the propagation fix (from O1; B1.1–B1.4; git-merge-base and Khanna et al).**

When the merge with the landing's parent as base returns CONFLICT, walk the path's history back from that parent, newest first, bounded by K. Take the NEWEST commit C for which, for every non-blank line l that C added against C^, `ours[l] >= count_C[l]`. That commit is the copy's best common ancestor with HEAD. Merge again with C's text as base. Every existing proof still runs unchanged on the result: the diff3 hunk rule, `_exact_combination`, the added-lines check, `_encode_preserving`'s raw-line superset, and the locked compare.

- No such C within K: CONFLICT, as today.
- `count_C` is exact without reading C whole. Start from the committed text's counts and subtract, commit by commit, what each walked commit added and removed (its `git diff -U0`). This is the B1.3 fix: milliseconds per candidate, one merge in total.
- The walk runs only on CONFLICT, so the clean path costs nothing.

**D2, the seed fix (from O6; B6.1; the difflib docs, Myers, CL-755).**

`_added` and `_removed` align with the common head and tail trimmed in O(n) first, using CL-755's `safe_commit.align` technique. Only the middle goes to `SequenceMatcher`. Its semantics on the middle are unchanged, so the multiset rewrite B6.1 considered is NOT taken. That is one less reading to defend: an existing technique is reused rather than a second definition of "added" introduced.

- A landing appends at the end, so its middle is a few lines.
- A copy with a peer's uncommitted strike mid-file has a long middle. Step 4 measures that cost.

**D3, the race fix (from O7; B7.1; Kung & Robinson §3 and §6).**

For a file whose appenders take `<path>.lock` (`_wants_lock`: the ledger always), the WHOLE read, merge and write of the sync runs under that lock. Locked appenders wait for it and no longer race it. This is K&R's locking remedy, made affordable by D2.

- A writer that takes no lock (Obsidian, a hand `write_text`) can still race. Redo the sync from the new bytes at most N = 2 times, then return RACED as today. N = 2 is chosen a priori: one redo absorbs one stray write, and a second write inside a seconds-long window means an active unlocked writer that must not be fought.
- The lock is held for the sync's duration, which must stay well under the appenders' 60 s bound (`SYNC_LOCK_TIMEOUT_S`). Step 4 measures it, and the pre-registration (§15) states the ceiling.

**D4, the guard (from O5; B5.1; git-worktree).**

`after_worktree_landing` records the committed lines a non-clean shared sync could not write, with `record_unsynced` keyed to the SHARED tree's root, exactly as the in-tree path does. The shared tree's next working-tree commit that drops one is then refused as UNSYNCED. A later D1 repair prunes the record, through `unsynced_hits`' existing pruning.

### 14.3 Figures, each with its basis (R1)

- **K = 120 ledger commits** (the base-walk bound): derived from data. The busiest day since 2026-10-15 carried 106 ledger commits (2026-11-13; 105 on 2026-11-16). The longest measured non-clean run spans 25 ledger commits (2026-11-03, 12:00–17:15). So 120 covers a copy left behind for a full busiest day. Outside any decision path.
- **N = 2 redos on RACED**: chosen a priori (above).
- **No other new figure.** The 60 s lock bound is the appenders' own, unchanged.

### 14.4 What the mechanism does that the check does not require (R3)

The row's check is "the shared ledger copy is not behind HEAD when the next writer reads it". The mechanism goes further:

- it repairs ANY blob-synced shared path, not only the ledger;
- it repairs at that path's next landing, with no command to run;
- it removes the race window for every locked appender;
- it makes a still-behind copy refuse loudly, through D4, on the worktree path too.

### 14.5 Dropped, with reasons (for the record)

- **O2** (record the sync point): its record can drift; D1 derives the same base from the copy instead.
- **O3** (refuse the landing): one stale copy would block every landing.
- **O4** (readers read HEAD): per consumer, and it leaves the cascade in place.
- **The multiset `_added`**: superseded by D2's trimmed alignment, which keeps the semantics unchanged.

---

## 15. Dated addition, 2026-11-17 ~18:45Z: a break found while pre-registering step 4. The propagation is also SILENT. D1 is restated (a correction to step 3), and step 4 is re-pre-registered after this

**How it was found.** Writing plant S6 (a behind copy that still holds a line the missed commit struck or deleted) showed that D1, which ran "only on CONFLICT", never runs in that case. The first merge does not conflict.

**Reproduced with today's `sync_worktree`.** Script and verbatim output are in Appendix D.

- B0 = 60 unique lines.
- C1 = B0 changed mid-file.
- C2 = C1 + an appended block.
- The copy = B0 + a peer's line, so it missed C1. The landing is C1 → C2.

| Missed change in C1 | Today's state | Is the missed change in the copy after the sync? |
|---|---|---|
| line 10 struck | **MERGED_UNION** | **no**: the line stays unstruck |
| line 10 deleted | **MERGED_UNION** | **no**: the deleted line is still there |
| a dated note inserted after line 20 | **MERGED_UNION** | **no**: the note is absent |
| an appended addendum (§5's case) | CONFLICT | no; the copy is left as it was |

**What this means (R4 clause (a); R3: "a gap larger than the build").**

- Against the landing's parent as base, a missed mid-file change reads as the COPY's own edit, so diff3 keeps it. The merge reports clean, and every proof passes, because each proves only that the merge kept what the two inputs held.
- The copy then reads MERGED while it lacks a committed strike or note, or holds a committed deletion.
- Today's CONFLICT case at least leaves the copy visibly unchanged. This case moves it forward around the missed change.
- **Consequences:**
  - readers read an unstruck line as live text;
  - a later whole-ledger commit from the shared tree is refused by CL-103 when a struck form is missing;
  - but a resurrected DELETED line is a line HEAD lacks, which CL-103 does not refuse. That commit would re-add it to HEAD. The ledger is append-only and deletions are rare. The vault register, also synced through this route, does delete rows.
- §5's census counts only states and cannot see this. Its 70-of-332 is a floor for "copy not current".

**D1, restated (this corrects 14.2's D1).**

- On EVERY sync, the base is the commit C, among the path's last K commits from the landing's parent, whose non-blank line multiset is CLOSEST to the copy: the minimum of `sum over l of |copy[l] - C[l]|`, with ties going to the newer commit.
- Peer edits add the same amount to every candidate. A missed commit's changes add to every candidate at or after it, and to none before. So the minimum falls on the copy's true sync point.
- When the copy is current, the parent wins strictly: every older candidate also differs by the parent's own changes. Nothing changes on the healthy path except the walk's cost.
- The distance is maintained incrementally: one full count of the parent, then each walked commit's `-U0` diff touches only its own lines.
- This replaces 14.2's "added lines held, removed lines not held" test. That test cannot see a deleted line unless it also scores what the copy holds BEYOND C, and the distance scores both.

**Measured cost of the walk on the real ledger (Appendix D, `walkcost.py`).**

- One `git diff -U0` per commit: 3.53 s for 30 commits.
- One `git log -p -U0` over the last 120 ledger commits: **7.87 s** and 56 MB of output. Most of that comes from the whole-file line-ending rewrites (393c3618 and its kind), each of which reads as a change of every line.
- One full count of the ledger: 0.11 s.

**Decision owed by the re-pre-registration.** At K = 120, the walk alone costs ~8 s on every sync, held under D3's lock. Two ways to bound it are to be pre-registered and simulated, not chosen here:

- **K1:** walk while the running minimum improves, and stop after a chunk of 20 commits without improvement. This is cheap and covers the measured runs (longest 25 commits). It is a heuristic. A missed commit deeper than the stop leaves today's behaviour in place, which is no worse than today.
- **K2:** skip commits whose diff exceeds a size bound (the EOL rewrites). If CL-755's census is right that these commits change line endings only, their pre- and post-texts are equal once CR-folded, so the folded distance does not change across them, and skipping them is exact. **Not yet measured here; step 4 measures it** before K2 is relied on.

**What step 4 must now include.**

- **Scenarios:** S6 widened to all four rows of the table above (strike, delete, mid-note, append), each behind by 1 and by 5 landings.
- **Gate:** H2 counts a case only when the missed change is PRESENT after the sync, not when the state is clean.
- **Plant:** today's arm on S6 is the plant, and it must read RED, as the table shows it does.
- **Pre-registration:** `scripts/mc_cl737.py` (written, NOT run, not committed) is revised for the restated D1, then committed with this section's pre-registration before its first run.

### Appendix D: section 15 scripts, verbatim

`silent.py`. Output, verbatim: strike -> MERGED_UNION, missed change present: False; delete -> MERGED_UNION, False; mid-note -> MERGED_UNION, False; append -> CONFLICT, False. The new block and the peer line were kept in the three merged cases.

```python
"""Does TODAY's sync silently revert a missed mid-file change when the copy is behind?
B0 = 60 numbered lines. C1 = B0 with line 10 struck (s) / deleted (d) / a note inserted after line 20 (n).
C2 = C1 + an appended block. The copy = B0 + a peer's line (it missed C1). Landing C1 -> C2."""
import os, subprocess, sys, tempfile
sys.path.insert(0, r"C:/dev/AdaptiveApex/wt-A10")
from adaptive_apex.governance import commit_guard as CG
B0 = "\n".join(f"line {i:02d} of an old addendum, text that is unique" for i in range(60)) + "\n"
L = "line 10 of an old addendum, text that is unique"
for kind, c1 in (("strike", B0.replace(L, "~~" + L + "~~")),
                 ("delete", B0.replace(L + "\n", "")),
                 ("mid-note", B0.replace("line 20 of an old addendum, text that is unique\n",
                                         "line 20 of an old addendum, text that is unique\nA DATED NOTE INSIDE AN OLD BLOCK\n")),
                 ("append", B0 + "ADDENDUM 1251 BODY\n")):
    c2 = c1 + "THE LANDING'S NEW BLOCK\n"
    d = tempfile.mkdtemp(); subprocess.run(["git", "init", "-q", d])
    open(os.path.join(d, "MILESTONE_LEDGER.md"), "w", newline="\n").write(B0 + "A PEER'S LINE\n")
    r = CG.sync_worktree(d, "MILESTONE_LEDGER.md", c1, c2, lock_timeout=5)
    after = open(os.path.join(d, "MILESTONE_LEDGER.md")).read()
    missed = {"strike": "~~" + L + "~~" in after, "delete": L not in after,
              "mid-note": "A DATED NOTE INSIDE" in after, "append": "ADDENDUM 1251" in after}[kind]
    print(f"{kind:9s} -> {r.state:12s} missed change present after sync: {missed}; new block: {'NEW BLOCK' in after}; peer kept: {'PEER' in after}")
```

`walkcost.py`. Output, verbatim: "30 diffs: 3.53 s", "one git log -p -U0 over 120 commits: 7.87 s, 56224995 bytes", "show + Counter of the full text: 0.11 s".

```python
"""Cost of D1's walk on the real ledger: one `git diff -U0 C^ C` per ledger commit, and the Counter of one full text."""
import subprocess, time, collections
R = r"C:/dev/AdaptiveApex/wt-A10"
shas = subprocess.run(["git","-C",R,"log","--format=%H","-120","bd8da1e2","--","MILESTONE_LEDGER.md"],capture_output=True,text=True).stdout.split()
t = time.perf_counter()
for c in shas[:30]:
    subprocess.run(["git","-C",R,"diff","-U0","--no-color",f"{c}^",c,"--","MILESTONE_LEDGER.md"],capture_output=True)
print(f"30 diffs: {time.perf_counter()-t:.2f} s")
t = time.perf_counter()
out = subprocess.run(["git","-C",R,"log","-p","-U0","--no-color","--format=@@COMMIT %H","-120","bd8da1e2","--","MILESTONE_LEDGER.md"],capture_output=True).stdout
print(f"one git log -p -U0 over 120 commits: {time.perf_counter()-t:.2f} s, {len(out)} bytes")
t = time.perf_counter()
txt = subprocess.run(["git","-C",R,"show","bd8da1e2:MILESTONE_LEDGER.md"],capture_output=True).stdout.decode("utf-8")
c = collections.Counter(l for l in txt.split("\n") if l.strip())
print(f"show + Counter of the full text: {time.perf_counter()-t:.2f} s")
```

---

## 16. Dated addition, 2026-11-17 ~19:20Z: STEP 4 of four, PRE-REGISTERED. The simulation is committed with this section BEFORE its first run

**The script.** `scripts/mc_cl737.py`, committed in the same commit as this section and never run before it. It has been compile-checked only. Its docstring and R24 literal carry the decision rule, restated here so the results can cite this commit's hash.

**The world.** Real ledger history. Per seed, a window of W = 20 consecutive ledger commits is drawn from the 400 before bd8da1e2. Each version is cut to its tail (the window's common head less 1,500 lines). The versions are committed in order into a throwaway repository, so D1's walk runs on real git. Seeds 7, 11 and 737, plus one fresh seed, 31117.

**The arms.**
- **TODAY:** `commit_guard.sync_worktree` as shipped.
- **NEW:** the prototype of the restated D1, plus D2 and D3.
  - D1: the base closest to the copy by multiset distance, on every sync, walked from the landing's parent. K = 120. K1 stops after 20 commits without a closer base.
  - D2: `_added` with its head and tail trimmed.
  - D3: the whole sync under `<path>.lock`, with at most 2 redos on RACED.
- After the build, `--shipped` re-runs the same gate with the shipped function as NEW.

**The scenarios.** S0 (current), S1 (behind 1), S2 (behind 5), S4 (a peer's strike), S5 (a real conflict), S3L and S3U (a locked and an unlocked writer during the merge), and S6, which is §15's table: strike, delete, mid-note and append, each behind by 1 and by 5.

**The decision rule, every seed.**
- **H1 [hard]:** NEW loses no line and writes no conflict marker.
- **H2:** NEW holds every committed line in ≥ 95% of S1 and S2 cases. It also holds the missed change in EVERY S6 case.
- **H3:** NEW is byte-equal to TODAY on S0 and S4.
- **H4 [hard]:** S5 leaves the copy unchanged under both arms.
- **H5:** NEW holds the committed lines, the peer's line and the injected line in ≥ 95% of S3L and S3U cases.
- **H6 (`--timing`, full ledger bytes):** NEW takes ≤ 10 s with the copy current and ≤ 10 s with the copy behind by one.
- **H6b:** the K1 walk on the real ledger history takes ≤ 5 s. The full K = 120 walk is REPORTED, with the count of line-ending-only commits among the 120; that count is K2's premise.
- **H7:** the trimmed and untrimmed `_added` agree on ≥ 99% of the pairs computed, with each difference printed.
- **H8:** K1's base equals the full walk's base in ≥ 99% of syncs.
- **Plants (RED):** TODAY reads behind on S1, S2 and S3L, and holds the missed change in NO S6 case.

**Overturn conditions, pre-registered.**
- **H1 or H4 fails:** D1 and D3 are not built as designed; return to step 1.
- **H8 fails:** K1 is dropped. Either the full walk is built, if H6 still holds, or K2 is taken, if the line-ending-only count shows its premise.
- **H6 or H6b fails:** D3 builds redo-only (no whole-sync lock), and the walk bound is revisited.
- **H7 fails:** D2 is not built, and D3 builds redo-only.
- **A plant reads GREEN:** the scenario does not measure what it claims. It is repaired by a dated correction here before any verdict is read.

**Figures** (each basis as in the script, R1):
- W = 20, KEEP = 1,500, NPOOL = 400 and STOP = 20: chosen a priori.
- K = 120: derived from data (§14.3).
- REDO = 2: chosen a priori (§14.2).
- The 10 s and 5 s ceilings: chosen a priori, as a sixth and a twelfth of the appenders' 60 s lock bound.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| B | git-merge-base(1), git-scm.com/docs/git-merge-base (line 492) |
| A | Khanna, Kunal & Pierce 2007 (R1 in §8), §3 and Fig. 1 (line 493) |
| B | Python 3 docs, `difflib`, "The difflib algorithm" (line 494) |
| A | Myers, "An O(ND) Difference Algorithm and Its Variations", *Algorithmica* 1 (1986) 251–266 (line 495) |
| A | Kung & Robinson, "On Optimistic Methods for Concurrency Control", *ACM TODS* 6(2), 1981, §3 and §6 (line 496) |
| B | git-worktree(1), local Git for Windows docs (line 497) |

## 17. Dated addition, 2026-11-18 ~15:30Z: STEP 4, the FIRST RUN of the pre-registered gate (800bc5ee) read RED on H1 alone. The cause is the gate's own accounting, not a lost line. A correction is committed with this section BEFORE the re-run

**The run.** `py -3.14 scripts/mc_cl737.py --seed 31117` on the script exactly as committed at 800bc5ee (seeds 7, 11, 737, 31117), started 2026-11-18 ~14:35Z, the prototype arm over `commit_guard` as of 800bc5ee (before 9d83837d's CL-820 endings, which the gate does not score: it compares CR-folded text). Record: `artifacts/gate/mc_cl737.json`, verdict RED, kept as the first record.

**What it read, per pre-registered gate:**

| Gate | Seed 7 | Seed 11 | Seed 737 | Seed 31117 |
|---|---|---|---|---|
| H1 [hard] lost lines / markers | **15** / 0 | 0 / 0 | 0 / 0 | **4** / 0 |
| H2 S1.new, S2.new holds all | 15/15, 15/15 | 15/15, 15/15 | 15/15, 15/15 | 15/15, 15/15 |
| H2 every S6 case, NEW | 8/8 | 8/8 | 8/8 | 8/8 |
| H3 S0 + S4 byte-equal | 30/30 | 30/30 | 30/30 | 30/30 |
| H4 [hard] S5 unchanged, both arms | 15/15 | 15/15 | 15/15 | 15/15 |
| H5 S3L.new, S3U.new holds all | 15/15, 15/15 | 15/15, 15/15 | 15/15, 15/15 | 15/15, 15/15 |
| H7 trimmed = untrimmed `_added` | 2,512 pairs over all seeds, 0 differences ||||
| H8 K1 = full walk | no failure listed ||||
| Plants: TODAY on S1, S2, S3L | CONFLICT / CONFLICT / RACED, behind 15/15 each, every seed ||||
| Plants: TODAY on S6 | the missed change absent in every case, every seed (8/8 RED) ||||

The only failures printed: `FAIL: seed 7: H1 lost 15 line(s), 0 marker(s)` and `FAIL: seed 31117: H1 lost 4 line(s), 0 marker(s)`.

**The diagnosis (R4, routed: step 2, the failing thing's own docstring, then step 5, the record of what happened).** A diagnostic (scratch, not the gate) re-ran seeds 7 and 31117 and recorded each line H1 counted. **All 19** have the same shape: the copy held it once, the landing's base (`texts[i]`) held it 0 times, the commit held it 0 times, the result 0 times. Each is a LEFTOVERS line that a landing the copy had MISSED rewrote (for example `LEFTOVERS: the funnel's fixed 4 MB tail ...` with its tag struck in a later version). They are committed removals the behind copy had not received, and applying them is the repair H2 scores.

**Why the gate counted them.** H1's docstring says a lost line is one the copy held "that the landing did not remove". `run_seed` passed `texts[i]` (the landing's base) as the removal base for EVERY case. That is right for S0 and S4, where the copy was cut from `texts[i]`. For S1 and S2 the copy was cut from `texts[i-1]` and `texts[i-5]`, so a removal by a landing between those and `texts[i]` was invisible to the accounting. S6 already scored it the right way: its removal base is `b0`, the version the copy was cut from. **A contradiction between two scorings of one gate, S1/S2 against S6, is the finding (R4 clause (a)).**

**The correction, committed with this section, before the re-run.**
- H1 scores each case against the version its copy was cut from: S0 and S4 `texts[i]`, S1 `texts[i-1]`, S2 `texts[i-5]`, S6 unchanged (`b0`). No threshold, scenario or other gate moves.
- **New H1 plants, so the corrected accounting is shown to still CATCH a loss:** on every NEW result of S1 and S2, (a) the peer's line removed, and (b) one line that the copy's version, the commit AND the copy all hold removed. Each must count as lost on every seed (`peer_caught`, `kept_caught`); a miss fails the verdict.
- Unit check before committing (not the gate): a three-line version, a commit that removed its first line and appended one, the copy with a peer line; the repair dropping the history-removed line counts 0 lost, and both plants are caught.

**Is this changing the check to fit the build (R3)?** No build exists yet; the prototype was not touched. The correction makes S1/S2 use the scoring S6 already used, and it ADDS plants that the old H1 lacked; it can only fail more often on a real loss, not less. The decision rule, the thresholds and the overturn conditions in §16 are unchanged.

**The overturn rule, applied honestly.** §16: "H1 or H4 fails: D1 and D3 are not built as designed; return to step 1." As read at 800bc5ee, H1 failed. The failure is shown to be the gate's accounting, so the overturn is NOT taken on it; that is a self-resolved reading and goes to amos-assistant as a provisional with this break-test. If the corrected re-run fails H1 or its plants, the overturn stands as written.

**Next.** Re-run the corrected gate on seeds 7, 11, 737 and 31117, then `--timing` (H6, H6b), citing this section's commit, as §18.

## 18. Dated addition, 2026-11-18 ~15:40Z: STEP 4, the CORRECTED gate (4ecdf9ea) is GREEN on every seed; H6 PASSES; H6b FAILS, and its pre-registered overturn is APPLIED: D3 builds redo-only. The walk bound is revisited by MEASUREMENT: a streamed walk that stops when K1 stops

**The run.** `py -3.14 scripts/mc_cl737.py --seed 31117`, exactly as committed at 4ecdf9ea, seeds 7, 11, 737 and 31117, then `--timing`. Record: `artifacts/gate/mc_cl737_run2_4ecdf9ea.json` (kept through `gate_report keep`; the first record, RED, stands beside it).

| Gate | Seed 7 | Seed 11 | Seed 737 | Seed 31117 |
|---|---|---|---|---|
| H1 [hard] lost / markers | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| H1 plants caught (peer, kept) | 30, 30 | 30, 30 | 30, 30 | 30, 30 |
| H2, H3, H4, H5, H8 | as in section 17, no failure printed ||||
| H7 | 2,512 pairs, 0 differences ||||

`VERDICT: GREEN`, with no failures listed.

**Timing (`--timing`, full ledger bytes):**
- **H6 PASS.** The new arm took 1.1 s with the copy current (A3's landing P->A, MERGED) and 1.5 s with the copy behind by one (A->B, MERGED), against a 10 s ceiling.
- **H6b FAIL.** The K1 walk took **8.5 s** against a 5 s ceiling. It walked 21 commits and found base 393c36184 at distance 0. The full K = 120 walk took 8.6 s and chose the same base. **Line-ending-only commits among the 120: 0**, so K2's premise does not hold and K2 is not taken.

**The overturn, applied as pre-registered (section 16): "H6 or H6b fails: D3 builds redo-only (no whole-sync lock), and the walk bound is revisited."**
- **D3 builds REDO-ONLY.** The read, merge and write are not wrapped in the lock. The existing locked compare-and-rename (CL-453) stays, and a RACED result is redone from the new bytes at most REDO = 2 times.
- This reverses no measurement. A locked appender that lands during a merge now causes a redo rather than a wait. H5 under the redo-only form is re-scored by `--shipped` after the build.

**The walk bound, revisited: a measurement, not a change to the gate.** K1 at 8.5 s and the full walk at 8.6 s are nearly equal, so the stop saved nothing. Read on the script: `walk_diffs` runs ONE `git log -p -U0 -120` and reads it whole before K1's stop is applied. Measured 2026-11-18 on this tree by a scratch script: `git log -p -U0 --format=@@COMMIT %H -120 d5efdabe -- MILESTONE_LEDGER.md`, streamed and killed after N commits, two repeats each:

| Stop after | Seconds |
|---|---|
| 1 | 0.21, 0.21 |
| 21 (K1's walk here) | 1.49, 1.53 |
| 120 | 9.27, 8.47 |

`rev-list -120` alone took 0.23 s. The cost is git producing each commit's diff, about 70 ms each on the 8 MB ledger. **So the build STREAMS the walk and stops reading when K1 stops.** On this case that is ~1.5 s, under the 5 s ceiling. The worst case, a copy whose closest base is near the K bound, still costs ~9 s. That cost is **outside any lock**, since D3 is now redo-only, and it falls after the landing has committed. K = 120 and STOP = 20 are unchanged. H6b is re-measured on the SHIPPED function, recorded, and not re-gated (section 16's ceiling stands as the test).

**What gets built (restated after the overturn):**
- **D1.** On every sync with a `history` (repo, landing parent), the base is the commit closest to the copy by multiset distance, ties to the newer. It is walked from the parent by a STREAMED `git log -p -U0`, at most K = 120 commits, and stops after STOP = 20 without a closer one. With no history, the base is today's.
- **D2.** The trimmed `_added`.
- **D3.** Redo on RACED, at most 2 times. No outer lock.
- **D4.** `record_unsynced` on the worktree landing path, keyed to the shared tree.
- **CL-820** (`committed_raw`, 9d83837d) is kept through every path.

**Provisional (self-resolved, to amos-assistant with this break-test):** section 17's reading that H1's first RED was the gate's accounting, so the H1 overturn was not taken. The H6b overturn above IS taken.

## 19. Dated addition, 2026-11-18 ~16:30Z: the build (D1 streamed, D2, D3 redo-only, D4), and the first `--shipped` run: every NEW gate held; one PLANT read GREEN, repaired by the pre-registered route before any verdict is read

**Ruling recorded.** Section 17's reading (H1's first RED was the gate's own scoring) is CONFIRMED by Hussain, "recommendation taken for f87-1,58,722,737-h1", in ledger note abc46336.

**The first `--shipped` run** (seeds 7, 11, 737, 31117, the shipped `sync_worktree` with `history`), record `artifacts/gate/mc_cl737_shipped1_plant_green.json`:
- H1 lost 0 lines on every seed, and its plants were caught 30/30 each.
- S3L.new and S3U.new held all in 15/15 on every seed, under REDO-ONLY D3 (no lock around the merge). This is H5 re-scored, as section 18 required.
- The only failures: `plant S3L.today not RED (holds-all 1.0)` on all four seeds.

**Why the plant read GREEN.** The gate's TODAY arm calls `CG.sync_worktree`, which is now the BUILT function and redoes a RACED sync by default. Under `--shipped`, "today" was therefore no longer today. The S1, S2 and S6 plants stayed RED only because TODAY passes no `history`.

**Repair (section 16: "A plant reads GREEN: the scenario does not measure what it claims. It is repaired by a dated correction here before any verdict is read").** TODAY passes `redo=0` when the shipped signature has it, and no `history`. That is the pre-build sync exactly. No NEW gate, threshold or scenario moves. This section's commit carries the correction; the `--shipped` re-run cites it.

**H6b on the SHIPPED walk** (`commit_guard.closest_base`, streamed; scratch measurement on this tree's real ledger history, parent d5efdabe, while two other runs loaded the machine; two repeats each):

| Copy | Walked | Seconds |
|---|---|---|
| current | 1 (distance 0 stops it) | 0.24, 0.32 |
| 3 path-commits behind | 4 | 0.61, 0.66 |
| current + a peer's line | 21 | 1.74, 1.70 |

All are under the 5 s ceiling.

## 20. Dated addition, 2026-11-18 ~17:10Z: the `--shipped` re-run (7963516d) is GREEN; triangulation (step 15); what the mechanism does that the check does not require (R3)

**The run.** `py -3.14 scripts/mc_cl737.py --shipped --seed 31117` at 7963516d, on the BUILT `sync_worktree` (the build is uncommitted in wt-A10 at that moment and lands in the next commit). Record: `artifacts/gate/mc_cl737_shipped2_7963516d.json`. `VERDICT: GREEN` on seeds 7, 11, 737 and 31117:
- H1: 0 lost lines and 0 markers on every seed; H1 plants caught 30/30 each.
- H2: S1.new and S2.new held all lines 15/15 per seed; every S6 case was repaired.
- H3: byte-equal 30/30 per seed.
- H4: S5 unchanged 15/15 under both arms.
- H5 (redo-only): S3L.new and S3U.new held all lines 15/15 per seed.
- Plants: TODAY (`redo=0`, no history) read S1 and S2 behind 15/15 (mostly CONFLICT) and S3L/S3U RACED 15/15. S6 was RED in every case.

**Focused set** (`tools/suite_time.py focused --run`, FIX_DRILL's 2026-11-16 rule), over the changed paths: commit_guard.py, safe_commit.py, tools/safe_commit.py, store_write_census.py, the new test file, tests/test_commit_guard.py and the gate. Result: **focused: 526 collected, 526 passed.** The first focused run (before the two test-side repairs below) read 523 passed and 3 failed, each traced here:
- `test_commit_guard::test_a_working_copy_that_changes_during_the_merge_is_left`: D3 deliberately redoes. Its racer rewrites the same bytes on every merge, so the redo landed MERGED. That test pins the one attempt's guard, so it now runs with `redo=0`, edited by function identity. tests/test_commit_guard.py: 18 collected before and after.
- Two `test_f98_store_writes` tests: the census's declared site moved with the code from `sync_worktree` to `_sync_once`, with the same write and the same callers. The `DECLARED_SITES` key was moved.

### Triangulation (step 15)

The three legs:
- **Code** (what runs): `commit_guard.sync_worktree` before this build merged against the landing's own parent only.
- **Vault** (what was ruled): ARCH-06 section 28's release flow, row CL-737, and P-737-H1 confirmed (abc46336).
- **Research** (what is known): section 8's sources. git-merge-base defines a merge's base as the BEST COMMON ANCESTOR, never the newest parent. Kung & Robinson give redo-on-validation-failure as optimistic concurrency's remedy. Khanna et al. show diff3's result depends on the base chosen.

**Agreement:**
- All three legs agree that the defect is the base: the code used the parent, while the record and the research both say the base is what the two sides share. The measurement agrees too: TODAY's plants were RED on every behind and missed-change case.
- They DISAGREED on D3 (the lock). The research (K&R section 6) favours the lock once it is affordable. Our own measurement (H6b, section 18) found the prototype's walk too slow to hold under a lock, and the pre-registered overturn chose redo-only. The shipped streamed walk later measured 0.24 to 1.74 s, so the lock may now be affordable. That is RECORDED, not acted on: adopting it would re-open a pre-registered overturn and needs its own pre-registration.
- They also disagreed on H1's first reading: the gate's own scoring against its S6 scoring. That was resolved in section 17 and ruled in abc46336.

### What the mechanism does that the check does not require (R3)

The check is that the shared ledger copy is level with HEAD when the next writer reads it. The mechanism goes further:
- it repairs ANY synced path, not only the ledger;
- it repairs at the next landing, with no command to run, from any depth up to K = 120 commits;
- it applies a MISSED strike, deletion or note that today's clean union merge dropped silently;
- it absorbs one or two stray writes with no lock;
- on the worktree path, it records what a still-behind shared copy lacks, so the route refuses a commit that would drop it (D4).

**Drill steps not run, and why.** `fix_loop.py prove`, the contract and the blind read (steps 11, 16 and 18) were not run. CL-737 is a fold row with no fix-loop row: `fix_loop.py show CL-737` reads "held by None", and `fix_loop.py queue` shows 0. The plants and twins were run directly: tests/test_cl737_shared_copy_sync.py, 12 tests. On the code before the build, the 4 RED plants failed and the D2 and D4 twins passed; on the build, all 12 passed.
