"""What the commit route proves about the BYTES it lands, beyond HEAD not moving.

F21 `GOVERNANCE-TOOLING`, second fold (2026-10-17): CL-238, CL-241, CL-275 and
CL-302. `adaptive_apex/governance/safe_commit.py` proves the branch did not move
(a compare-and-swap on the ref) and, when it is given a base, that no line a
commit since that base added is lost. Four gaps were measured around it; this
module holds the four mechanisms, each a pure function of git's own record,
and `safe_commit` / `tools/safe_commit.py` call them. Research note
`research/R-F21-commit-route.md`; gate `scripts/mc_f21_commit_route.py`.

**THE GAPS, NAMED BEFORE THE BUILD (R3).**

  * CL-302 — a path committed from the working tree is read at COMMIT time,
    so text a peer appended after the committer's dry run travels unseen
    (b1aa9a2 carried 22 lines of another session's CLAUDE.md pointer with its
    placeholder unfilled). Today nothing binds the commit to what was
    reviewed. -> `PINS`: the dry run records the blob of every path; the real
    run refuses a path whose bytes differ from the pin, and a path in
    `PIN_REQUIRED` (the shared write set) committed from the working tree
    without a pin. A time-of-check-to-time-of-use window closed by validating
    exactly what was checked (Kung & Robinson's validation phase).
  * CL-238 — a HEAD-plus-mine blob commit never touches the working tree, so
    the shared file is left without the committed lines, and a later commit
    of that file from the working tree reverts them. Today the route refuses
    that only when the committer supplies a base. -> `revert_evidence`: a line
    HEAD carries that the new content drops is refused when git's own record
    shows the working copy never saw it (S1: the commit that introduced it is
    NEWER than the file's last write) or that the new text IS the text that
    commit replaced (S2), unless the committer names the reverted commit.
    And `sync_worktree`: after a blob commit, the committed change is merged
    into the working-tree file by a three-way merge — written only when the
    merge is clean, keeps every line both sides added, and the file did not
    change while it ran; otherwise it is left and the reason reported.
  * CL-275 — the in-place census runs only in the test suite, on TRACKED
    files, so a gate with an undeclared write site turns it red for every
    session the moment it lands. -> `census_regressions`: the same census,
    with the COMMIT's own copy of `gate_report` (so a declaration in the same
    commit counts), on HEAD's tree and on the commit's tree; refuses only what
    the commit makes WORSE than HEAD, never a red it inherits.
  * CL-241 — no tool commits the vault; the route is per-repository already,
    and `tools/safe_commit.py --repo` points it at another one. Nothing here.

**WHAT IT DOES NOT DO, stated.** A pin binds the commit to the dry run; it
cannot make the committer read the dry run (the dry run prints the lines a
shared file adds). S1 is sound only as far as the file's mtime is: a tool
that sets an mtime backwards hides a revert from S1 (S2 still reads the
text). A pure DELETION of a line whose commit is older than the file's last
write carries no S1 or S2 signature and passes — a revert and a deliberate
deletion are indistinguishable there, so the route holds rather than guesses.
A three-way merge that is textually clean can be semantically wrong (Mens
2002); the sync writes a working copy, never a commit, and the next commit's
own diff is what a committer reads.
"""
from __future__ import annotations

import collections
import contextlib
import difflib
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
import types
from dataclasses import asdict, dataclass
from typing import Dict, Iterable, List, Optional, Tuple

#: The shared write set (`tools/fold_clusters.py --protocol`, and CLAUDE.md's
#: own append region): files every fold appends to, so a peer's uncommitted
#: lines sit in them. Committed FROM THE WORKING TREE, each needs a dry-run pin
#: (CL-302). A HEAD-plus-mine `--blob` is the committer's own file and needs
#: none. The ledger is not here: its own proof names every travelling addendum
#: and refuses one without its seams (`ledger_stage.prove_stageable`).
#: Chosen a priori from the protocol's list; the vault register is the same
#: set's second member, spelled as the vault's repo-relative path.
PIN_REQUIRED = frozenset((
    "CLAUDE.md",
    "STRATEGY_HISTORY.md",
    "tests/test_one_register.py",
    "adaptive_apex/governance/id_registry.py",
    "adaptive_apex/health/benchmark.py",
    "tools/fold_clusters.py",
    "05-build/open-items.md",
))

#: S1's margin, in seconds. Git's own racy-git rule does not trust a file
#: whose mtime is not strictly older than the event it is compared with
#: (A, normative: git's technical/racy-git.txt); a commit within this margin
#: of the file's last write is not S1 evidence. Chosen a priori: two seconds
#: covers FAT's two-second mtime granularity, the coarsest a Windows tool here
#: can produce; the measured live instance sat 55 s past its file's write.
S1_MARGIN_S = 2.0

#: Files whose lines another proof already accounts for (no revert check).
REVERT_EXEMPT = frozenset(("MILESTONE_LEDGER.md",))

#: At most this many changed hunks of one file are blamed. Chosen a priori:
#: the largest commit replayed (300 commits, 886 file modifications) changed
#: fewer hunks than this in every file the S2 signature flagged; a file past
#: it is reported as truncated, never as clean.
#: *(Retired 2026-12-23, F345 / CL-1634, session A13: the bound existed to cap
#: one `git blame` per hunk. Every hunk's range now goes to ONE blame per file
#: (`_blame_ranges`), whose cost is set by the oldest line it must attribute,
#: not by the number of ranges -- measured on the vault register: five ranges
#: one call at a time 34.4 s in sum, the same five in one call 26.7 s, the
#: whole file 28.5 s, research/R-CL1634-one-blame-per-file.md section 3. So no
#: hunk is left unread; None says so, and `revert_evidence` never truncates.)*
MAX_HUNKS = None

#: Ranges per blame call. Chosen a priori: Windows caps a command line at
#: 32,767 characters and one "-L lo,hi" costs at most 20 with seven-digit
#: line numbers, so 1,000 ranges stay under two-thirds of it; a file with more
#: changed hunks than this is blamed in that many calls, still never truncated.
BLAME_RANGES_PER_CALL = 1000

_SAFE = re.compile(r"[^A-Za-z0-9_.-]")


def _git(repo: str, *args: str, inp: Optional[bytes] = None,
         env: Optional[dict] = None) -> subprocess.CompletedProcess:
    e = dict(os.environ)
    e.pop("GIT_INDEX_FILE", None)
    e.update(env or {})
    return subprocess.run(["git", *args], cwd=repo, capture_output=True,
                          input=inp, env=e)


def _text(b: bytes) -> str:
    return b.decode("utf-8", "replace").replace("\r\n", "\n")


def show(repo: str, commit: str, path: str) -> Optional[str]:
    r = _git(repo, "show", f"{commit}:{path}")
    return _text(r.stdout) if r.returncode == 0 else None


# ---------------------------------------------------------------------------
# CL-238 — revert evidence
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RevertHit:
    path: str
    commit: str               # the commit that introduced the dropped line
    committed_at: int         # its committer time (epoch seconds)
    signature: str            # "S1" newer than the file | "S2" prior text | "UNSYNCED"
    line: str                 # the first dropped line of the hunk, trimmed

    def describe(self) -> str:
        why = {"S1": "committed after this file was last written, so the working "
                     "copy never held it",
               "S2": "the new text is the text that commit replaced",
               "UNSYNCED": "the route recorded that this commit's lines never "
                           "reached the working tree"}[self.signature]
        return (f"{self.path}: would REVERT {self.commit[:9]} ({why}), e.g. "
                f"{self.line[:70]!r}")


def _blame(repo: str, commit: str, path: str, lo: int, hi: int) -> Dict[str, int]:
    """{introducing commit: committer time} for lines lo..hi (1-based) of
    `path` at `commit`."""
    r = _git(repo, "blame", "--porcelain", "-L", f"{lo},{hi}", commit, "--", path)
    out: Dict[str, int] = {}
    cur = None
    for ln in _text(r.stdout).split("\n"):
        parts = ln.split(" ")
        if len(parts) >= 3 and len(parts[0]) == 40 and all(
                c in "0123456789abcdef" for c in parts[0]):
            cur = parts[0]
            out.setdefault(cur, 0)
        elif ln.startswith("committer-time ") and cur:
            out[cur] = int(ln.split()[1])
    return {c: t for c, t in out.items() if not c.startswith("0000000")}


def _blame_ranges(repo: str, commit: str, path: str,
                  ranges: Iterable[Tuple[int, int]]) -> Dict[Tuple[int, int], Dict[str, int]]:
    """`_blame` for many (lo, hi) ranges (1-based, inclusive) of one file in
    ONE `git blame` per BLAME_RANGES_PER_CALL ranges (F345 / CL-1634): {range:
    {introducing commit: committer time}}, the same reading `_blame` gives per
    range. A blame walks history until every line in its ranges is attributed,
    so its cost is the oldest line's walk, paid once, not once per range.
    Porcelain names each line's FINAL line number in its header, and a
    commit's `committer-time` only at its first appearance in the output, so
    lines are mapped back to their range by number and times are read over
    the whole output. A failed blame reads as no commits for its ranges, as
    `_blame` does."""
    want = sorted(set(ranges))
    res: Dict[Tuple[int, int], Dict[str, int]] = {r: {} for r in want}
    for k in range(0, len(want), BLAME_RANGES_PER_CALL):
        chunk = want[k:k + BLAME_RANGES_PER_CALL]
        args = ["blame", "--porcelain"]
        for lo, hi in chunk:
            args += ["-L", f"{lo},{hi}"]
        r = _git(repo, *args, commit, "--", path)
        if r.returncode != 0:
            continue
        line_of: Dict[int, str] = {}
        times: Dict[str, int] = {}
        cur = None
        for ln in _text(r.stdout).split("\n"):
            parts = ln.split(" ")
            if len(parts) >= 3 and len(parts[0]) == 40 and all(
                    c in "0123456789abcdef" for c in parts[0]):
                cur = parts[0]
                times.setdefault(cur, 0)
                line_of[int(parts[2])] = cur
            elif ln.startswith("committer-time ") and cur:
                times[cur] = int(ln.split()[1])
        for lo, hi in chunk:
            got: Dict[str, int] = {}
            for n in range(lo, hi + 1):
                c = line_of.get(n)
                if c and not c.startswith("0000000"):
                    got[c] = times[c]
            res[(lo, hi)] = got
    return res


def revert_evidence(repo: str, head: str, path: str, head_txt: Optional[str],
                    new_txt: Optional[str], mtime: Optional[float] = None,
                    allow: Iterable[str] = ()) -> Tuple[List[RevertHit], bool]:
    """Lines of `path` at `head` that `new_txt` drops, where git's record says
    the drop is a REVERT of a commit rather than an edit: S1 (only with the
    working copy's `mtime`): the introducing commit is newer than the file's
    last write; S2: the hunk's replacement text is, line for line, text the
    introducing commit's parent held. A commit whose sha starts with one of
    `allow` is acknowledged and not reported. Returns (hits, truncated)."""
    if path in REVERT_EXEMPT or head_txt is None or new_txt is None:
        return [], False
    h = head_txt.split("\n")
    n = new_txt.split("\n")
    in_new = collections.Counter(n)
    in_head = collections.Counter(h)
    h_set = set(h)
    ops = [o for o in difflib.SequenceMatcher(None, h, n, autojunk=False).get_opcodes()
           if o[0] in ("replace", "delete")]
    allow = tuple(a.lower() for a in allow if a)
    hits: List[RevertHit] = []
    prior: Dict[str, set] = {}
    # a line still present as often as HEAD holds it was MOVED, not dropped
    hunks = []
    for tag, i1, i2, j1, j2 in ops:
        dropped = [k for k in range(i1, i2)
                   if h[k].strip() and in_new[h[k]] < in_head[h[k]]]
        if dropped:
            hunks.append((tag, j1, j2, dropped))
    # F345 / CL-1634: every hunk's range in one blame of the file, not one each
    blamed = _blame_ranges(repo, head, path,
                           [(d[0] + 1, d[-1] + 1) for _t, _j1, _j2, d in hunks])
    for tag, j1, j2, dropped in hunks:
        intro = blamed[(dropped[0] + 1, dropped[-1] + 1)]
        repl = ([ln for ln in n[j1:j2] if ln.strip() and ln not in h_set]
                if tag == "replace" else [])
        for c, t in sorted(intro.items(), key=lambda kv: kv[1]):
            if allow and c.lower().startswith(allow):
                continue
            sig = None
            if mtime is not None and t > mtime + S1_MARGIN_S:
                sig = "S1"
            elif repl:
                if c not in prior:
                    prior[c] = set((show(repo, c + "^", path) or "").split("\n"))
                if all(ln in prior[c] for ln in repl):
                    sig = "S2"
            if sig:
                hits.append(RevertHit(path, c, t, sig, h[dropped[0]].strip()))
                break
    return hits, False


# ---------------------------------------------------------------------------
# CL-238 — the working tree after a blob commit
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SyncResult:
    path: str
    state: str     # CURRENT | MERGED | CONFLICT | UNVERIFIED | RACED | ABSENT | UNREADABLE | LOCKED
    detail: str = ""


def _added(base: List[str], side: List[str]) -> collections.Counter:
    """The non-blank lines `side` inserted against `base`, by multiset.

    F119 / CL-737 D2: the common head and tail are trimmed in O(n) first and
    only the middle goes to `SequenceMatcher` (CL-755's `safe_commit.align`
    technique), so a mid-file difference in an 8 MB ledger no longer aligns the
    whole file. Its semantics on the middle are unchanged; the gate measured the
    trimmed and untrimmed forms equal on 2,512 of 2,512 pairs (H7, note §17)."""
    lo, n_b, n_s = 0, len(base), len(side)
    while lo < n_b and lo < n_s and base[lo] == side[lo]:
        lo += 1
    hi = 0
    while hi < n_b - lo and hi < n_s - lo and base[n_b - 1 - hi] == side[n_s - 1 - hi]:
        hi += 1
    mid_s = side[lo:n_s - hi]
    c: collections.Counter = collections.Counter()
    for tag, _i1, _i2, j1, j2 in difflib.SequenceMatcher(
            None, base[lo:n_b - hi], mid_s, autojunk=False).get_opcodes():
        if tag in ("insert", "replace"):
            c.update(ln for ln in mid_s[j1:j2] if ln.strip())
    return c


#: F119 / CL-737 D1: the base walk's bound, in commits of the path. Derived
#: from data: the busiest day since 2026-10-15 carried 106 ledger commits
#: (2026-11-13), so 120 covers a copy left behind for a full busiest day
#: (research note §14.3).
BASE_WALK_K = 120
#: K1: stop after this many walked commits without a strictly closer base.
#: Chosen a priori (note §16); H8 measured K1's base equal to the full walk's.
BASE_WALK_STOP = 20
#: D3: RACED is redone from the new bytes at most this many times. Chosen a
#: priori (note §14.2): one redo absorbs one stray write; a second write inside
#: a seconds-long window is an active writer that must not be fought.
SYNC_REDO = 2


def _blob_id(repo: str, commit: str, path: str) -> str:
    return _text(_git(repo, "rev-parse", "--verify", "-q", f"{commit}:{path}").stdout).strip()


def _nb(text: str) -> collections.Counter:
    return collections.Counter(ln for ln in text.split("\n") if ln.strip())


def closest_base(repo: str, path: str, parent: str, parent_txt: str, ours_txt: str,
                 k: int = BASE_WALK_K, stop: Optional[int] = BASE_WALK_STOP,
                 hold=None) -> Tuple[Optional[str], Optional[int], int]:
    """F119 / CL-737 D1: (sha, distance, walked) — the commit C, from `parent`
    back along `path`'s history (at most `k`), whose non-blank line multiset is
    CLOSEST to the copy, sum over lines |copy[l] - C[l]|; ties go to the newer.

    The distance is kept incrementally from `parent_txt` (the text at `parent`):
    each walked commit's own `-U0` diff touches only its lines, so no version is
    read whole. The walk is STREAMED and the reader stops when K1 stops (after
    `stop` commits with no strictly closer base, or at distance 0): git's diff
    generation is the cost, ~70 ms a commit on the 8 MB ledger, and reading all
    `k` before stopping took 8.5 s where the streamed walk took 1.5 s (note §18).
    (None, None, 0) when git cannot walk `parent`.

    F119 / CL-1564: `hold(sha, added)` is asked before the walk moves past a
    commit (`added`: the non-blank lines that commit added, by multiset); True
    stops the walk there, so no base older than that commit is a candidate.
    `_sync_once` holds at a commit the copy is RECORDED to have received whose
    lacking line the copy has edited in place (`_edit_hold`)."""
    ours = _nb(ours_txt)
    counts = _nb(parent_txt)
    dist = sum(abs(ours[ln] - counts[ln]) for ln in set(ours) | set(counts))
    best: Optional[str] = None
    best_d: Optional[int] = None
    since = walked = 0
    e = dict(os.environ)
    e.pop("GIT_INDEX_FILE", None)
    try:
        pr = subprocess.Popen(["git", "log", "-p", "-U0", "--no-color", "--no-ext-diff",
                               "--format=@@COMMIT %H", f"-{k}", parent, "--", path],
                              cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=e)
    except OSError:
        return None, None, 0
    cur: Optional[Tuple[collections.Counter, collections.Counter]] = None
    cur_sha = ""
    in_header = False

    def undo(add: collections.Counter, rem: collections.Counter) -> None:
        nonlocal dist
        for ln in set(add) | set(rem):               # move to the commit's parent
            was = abs(ours[ln] - counts[ln])
            counts[ln] += rem[ln] - add[ln]
            dist += abs(ours[ln] - counts[ln]) - was
    try:
        for raw in pr.stdout:
            ln = raw.decode("utf-8", "replace").rstrip("\n")
            ln = ln[:-1] if ln.endswith("\r") else ln
            if ln.startswith("@@COMMIT "):
                if cur is not None:
                    if hold is not None and hold(cur_sha, cur[0]):
                        break                    # CL-1564: no base older than cur_sha
                    undo(*cur)
                cur_sha = ln.split()[1]
                walked += 1
                if best_d is None or dist < best_d:
                    best, best_d, since = ln.split()[1], dist, 0
                else:
                    since += 1
                    if stop and since >= stop:
                        break
                if best_d == 0:
                    break
                cur, in_header = (collections.Counter(), collections.Counter()), False
            elif cur is None:
                continue
            elif ln.startswith("diff --git "):
                in_header = True
            elif ln.startswith("@@ "):
                in_header = False
            elif in_header or ln.startswith("\\"):
                continue
            elif ln.startswith("+") and ln[1:].strip():
                cur[0][ln[1:]] += 1
            elif ln.startswith("-") and ln[1:].strip():
                cur[1][ln[1:]] += 1
    finally:
        pr.kill()
        pr.wait()
    return best, best_d, walked


#: F21 / CL-453 (2026-11-13): the files whose appenders ALWAYS take the
#: `<path>.lock` sidecar (`locked_append.append_line`, the ledger's block and
#: note writers). Any other file is locked only when its sidecar already
#: exists, so a merge-forward leaves no lock file beside an ordinary source.
ALWAYS_LOCKED = ("MILESTONE_LEDGER.md",)
#: The ledger appenders' own bound (chosen a priori, research note §10).
SYNC_LOCK_TIMEOUT_S = 60.0


class _NoLock(Exception):
    pass


@contextlib.contextmanager
def sidecar_lock(full: str, timeout: float = SYNC_LOCK_TIMEOUT_S, poll: float = 0.002):
    """The appenders' own OS lock on `<full>.lock`, held for the block.
    Raises `_NoLock` when it is not had in `timeout`; never proceeds unlocked."""
    from adaptive_apex.governance.locked_append import _lock, _unlock
    deadline = time.monotonic() + timeout
    with open(full + ".lock", "a+b") as lk:
        while True:
            try:
                _lock(lk)
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise _NoLock(full)
                time.sleep(poll)
        try:
            yield
        finally:
            _unlock(lk)


def _wants_lock(full: str) -> bool:
    return os.path.basename(full) in ALWAYS_LOCKED or os.path.isfile(full + ".lock")


def sync_worktree(repo: str, path: str, base_txt: Optional[str],
                  committed_txt: str, *,
                  lock_timeout: float = SYNC_LOCK_TIMEOUT_S,
                  committed_raw: Optional[bytes] = None,
                  history: Optional[Tuple[str, str]] = None,
                  redo: int = SYNC_REDO) -> SyncResult:
    """Merge a landed commit into the working-tree copy (`_sync_once`), with
    F119 / CL-737's repair of a copy left BEHIND HEAD.

    THE GAP (research/R-CL737-shared-ledger-copy-behind-head.md §14, §15).
    The merge's base was always the landing's own parent. A copy that had
    missed an earlier landing therefore read that landing's lines as its own
    deletions: it CONFLICTed on every later landing, and where the missed
    change was a strike, a deletion or a mid-file note it merged clean WITHOUT
    it (MERGED_UNION) and said nothing. A writer during the ~60 s merge left it
    RACED. Readers of the shared ledger then read a ledger that was not HEAD's.

      D1  `history` = (repo, the landing's parent): the base is the commit on
          that path's history CLOSEST to the copy (`closest_base`), on every
          sync, so a behind copy merges against what it actually holds and
          receives every change it missed. Without `history`, today's base.
      D3  a RACED result is redone from the new bytes at most `redo` times.
          REDO-ONLY, no lock around the merge: the pre-registered gate's walk
          ceiling (H6b) failed, and its overturn says so (note §18).

    Every proof `_sync_once` runs is unchanged and runs on the result: no
    conflict is written, the commit's and the copy's added lines are all kept,
    the raw-line superset holds, and the final compare-and-rename is locked."""
    r = _sync_once(repo, path, base_txt, committed_txt, lock_timeout=lock_timeout,
                   committed_raw=committed_raw, history=history)
    for _ in range(max(0, redo)):
        if r.state != "RACED":
            break
        r = _sync_once(repo, path, base_txt, committed_txt, lock_timeout=lock_timeout,
                       committed_raw=committed_raw, history=history)
    # F119 / CL-1564: the route's own record of what the copy RECEIVED. Both
    # shipped callers pass history=(repo, "<landing>^"), so the landing is
    # read from it; any other form records nothing and the walk runs as before.
    if (history is not None and r.state in SYNCED_STATES
            and isinstance(history[1], str) and history[1].endswith("^")):
        landing = _text(_git(history[0], "rev-parse", "--verify", "-q",
                             f"{history[1][:-1]}^{{commit}}").stdout).strip()
        if landing:
            try:
                record_synced(repo, path, landing)
            except OSError:
                pass        # the record only narrows the walk; without it, D1 as before
    return r


def _sync_once(repo: str, path: str, base_txt: Optional[str],
               committed_txt: str, *,
               lock_timeout: float = SYNC_LOCK_TIMEOUT_S,
               committed_raw: Optional[bytes] = None,
               history: Optional[Tuple[str, str]] = None) -> SyncResult:
    """Merge a landed blob commit (`base_txt` -> `committed_txt`) into the
    working-tree file, keeping whatever the file holds that the commit did
    not touch (another session's uncommitted lines). `git merge-file`'s exit
    status is the number of conflicts; a conflict is never written. A clean
    result is written only if it carries every line the commit added AND
    every line the working copy added (by multiset), and only if the file is
    byte-identical to what was read when the merge began.

    F21 / CL-820: `committed_raw` is the committed path as git checks it out
    (`safe_commit._checkout_bytes`). A line the merge brings in from the commit
    takes ITS ending from those bytes, so the copy agrees with HEAD on every line
    it did not hold before. Without it, such a line took the copy's majority
    ending, and the shared ledger read 103 lines re-terminated against HEAD
    (7d45fd94, 2026-11-17), which the zero-tolerance EOL guard then refuses."""
    from adaptive_apex.runtime import durable_replace as DR
    full = os.path.join(repo, path)
    if not os.path.isfile(full):
        return SyncResult(path, "ABSENT", "no working-tree file")
    with open(full, "rb") as fh:
        before = fh.read()
    try:
        raw = before.decode("utf-8")
    except UnicodeDecodeError:
        return SyncResult(path, "UNREADABLE", "not UTF-8; left as it is")
    crlf = raw.count("\r\n") > raw.count("\n") // 2 and "\r\n" in raw
    ours = raw.replace("\r\n", "\n")
    if ours == committed_txt:
        return SyncResult(path, "CURRENT")
    base = base_txt if base_txt is not None else ""
    note = ""
    if history is not None and base_txt is not None:
        # F119 / CL-737 D1: the base the copy actually holds, not the parent's
        h_repo, parent = history
        psha = _text(_git(h_repo, "rev-parse", "--verify", "-q", f"{parent}^{{commit}}").stdout).strip()
        if psha:
            sha, dist, walked = closest_base(h_repo, path, psha, base, ours,
                                             hold=_edit_hold(repo, path, base, ours))
            # the walk's first commit is the path's last change at or before the
            # parent: the parent's own BLOB under another commit sha, so no other
            # base. Compared by blob id, not text: the route reads its texts in
            # universal-newline mode (a lone-CR line splits), `show` does not, so
            # equal content read unequal on the ledger (eb36bc1b's own landing).
            if sha and sha != psha and _blob_id(h_repo, sha, path) != _blob_id(h_repo, psha, path):
                older = show(h_repo, sha, path)
                if older is not None:
                    base = older
                    note = (f"base {sha[:9]}, the commit closest to the copy (distance "
                            f"{dist}, {walked} walked), not the landing's parent")
    tmp = tempfile.mkdtemp(prefix="commit_guard_sync_")
    try:
        names = {}
        for k, txt in (("ours", ours), ("base", base), ("theirs", committed_txt)):
            names[k] = os.path.join(tmp, k)
            with open(names[k], "w", encoding="utf-8", newline="\n") as fh:
                fh.write(txt)
        labels = ("-L", "working tree", "-L", "old HEAD", "-L", "committed")
        files = (names["ours"], names["base"], names["theirs"])
        r = _git(repo, "merge-file", "-p", *labels, *files)
        if r.returncode < 0 or r.returncode > 127:
            return SyncResult(path, "UNVERIFIED", f"git merge-file failed ({r.returncode})")
        how = "MERGED"
        if r.returncode > 0:
            # Two sessions INSERTING at the same point (two appends at the end
            # is the common case) is a textual conflict and no value conflict.
            # Read hunk by hunk from diff3 markers: a hunk is resolved as ours
            # then theirs ONLY when its base section is EMPTY (both sides
            # purely inserted). A hunk where either side changed a base line
            # stays a conflict — a whole-file multiset check alone accepted
            # two different edits of one line, kept side by side (the plant in
            # tests/test_commit_guard.py). The result must still be exactly
            # base + both insertions - both removals.
            d3 = _git(repo, "merge-file", "-p", "--diff3", *labels, *files)
            # CL-755: the inputs are already CR-folded; folding the output
            # again turned a lone-CR line (text "\r") into an empty one
            merged = _insertion_only_union(d3.stdout.decode("utf-8", "replace"))
            if merged is None or not _exact_combination(base, ours, committed_txt, merged):
                return SyncResult(path, "CONFLICT",
                                  f"{r.returncode} conflicting hunk(s) that are not "
                                  "insertions on both sides; the working copy is left "
                                  "as it was")
            how = "MERGED_UNION"
        else:
            merged = r.stdout.decode("utf-8", "replace")     # CL-755: no second fold
            # F119 / CL-1027: a NOVEL line (the base holds none) that each side
            # inserted ONCE, at different points, is one line both sides landed,
            # not two: git keeps both copies with no conflict (measured, CL-1025:
            # a register row twice in the vault copy, reported MERGED). The
            # commit's position is kept (HEAD is the record); the copy's own is
            # dropped by merging again without it, and the result names it. A
            # novel line either side inserted more than once is ambiguous: no
            # copy is dropped by guess, and the copy is left as it was.
            single, ambiguous = _both_landed(base, ours, committed_txt)
            mc = collections.Counter(merged.split("\n"))
            twice = [ln for ln in single if mc[ln] > 1]
            unsure = [ln for ln, k in ambiguous.items() if mc[ln] > k]
            if unsure:
                return SyncResult(path, "UNVERIFIED",
                                  f"a line both sides inserted is held {mc[unsure[0]]} times, "
                                  f"more than either side put it, e.g. {unsure[0][:60]!r}; "
                                  "which copy is the record is ambiguous; left as it was")
            if twice:
                drop = set(twice)
                # the same private temp-file write as above (store_write_census
                # declares it NOT_RUN by its line text), a new file in `tmp`
                for k, txt in (("ours_once", "\n".join(
                        ln for ln in ours.split("\n") if ln not in drop)),):
                    names[k] = os.path.join(tmp, k)
                    with open(names[k], "w", encoding="utf-8", newline="\n") as fh:
                        fh.write(txt)
                r2 = _git(repo, "merge-file", "-p", *labels,
                          names["ours_once"], names["base"], names["theirs"])
                merged = r2.stdout.decode("utf-8", "replace")
                m2 = collections.Counter(merged.split("\n"))
                if r2.returncode != 0 or any(m2[ln] != 1 for ln in twice):
                    return SyncResult(path, "UNVERIFIED",
                                      f"the working copy holds {len(twice)} line(s) the commit "
                                      f"also landed at another point, e.g. {twice[0][:60]!r}, "
                                      "and the merge without its copy did not hold each once; "
                                      "left as it was")
                note = "; ".join(x for x in (note, (
                    f"{len(twice)} line(s) the working copy held at another point than "
                    f"the commit kept once, at the commit's: "
                    + ", ".join(repr(ln[:60]) for ln in twice[:3]))) if x)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    b_lines, m = base.split("\n"), collections.Counter(merged.split("\n"))
    for side, name in ((committed_txt, "the commit"), (ours, "the working copy")):
        need = _added(b_lines, side.split("\n"))
        short = [ln for ln, k in need.items() if m[ln] < k]
        if short:
            return SyncResult(path, "UNVERIFIED",
                              f"the clean merge drops a line {name} added, e.g. "
                              f"{short[0][:60]!r}; left as it was")
    # F21 / CL-755: the result is written with each kept line's OWN terminator
    # (before this the whole file was re-encoded to the majority ending, which
    # re-terminated 212 LF lines of the mixed-ending ledger in one merge, as
    # measured on 4db40ed0 -> 660b60e5), and it must be a RAW-line superset of
    # the working copy it replaces, less only what the commit removed — blank
    # and lone-CR lines included, which the check above skips.
    out_bytes, lost = _encode_preserving(before, ours, merged, base, committed_txt, crlf,
                                     committed_raw=committed_raw)
    if lost:
        return SyncResult(path, "UNVERIFIED",
                          f"the merge would lose {lost[0]} line(s) of the working copy "
                          f"that the commit did not remove, e.g. {lost[1][:60]!r}; "
                          "left as it was")
    # CL-453: the final compare, the write and the rename are ONE step against
    # the file's appenders. Before this the compare held no lock, so a line
    # appended under `<path>.lock` between it and the rename was replaced away
    # while the result read MERGED (measured: research note §9).
    try:
        with (sidecar_lock(full, lock_timeout) if _wants_lock(full)
              else contextlib.nullcontext()):
            with open(full, "rb") as fh:
                if fh.read() != before:
                    return SyncResult(path, "RACED", "the file changed during the merge; "
                                      "left as the other writer made it")
            fd, tmpf = tempfile.mkstemp(prefix=".sync_", dir=os.path.dirname(full) or ".")
            with os.fdopen(fd, "wb") as fh:
                fh.write(out_bytes)
            DR.replace(tmpf, full)
    except _NoLock:
        return SyncResult(path, "LOCKED", f"the append lock on {path} was not had in "
                          f"{lock_timeout:g} s; left as it was, nothing written unlocked")
    return SyncResult(path, how, note)


def _encode_preserving(before: bytes, ours: str, merged: str, base: str,
                       committed: str, crlf: bool, *,
                       committed_raw: Optional[bytes] = None) -> Tuple[bytes, Optional[Tuple[int, str]]]:
    """F21 / CL-755: (the bytes to write, None) or (b"", (count, example)).

    Each merged line aligned to an unchanged line of the working copy keeps
    that line's raw terminator. A line the merge brought in takes the ending
    the COMMIT gave it, read from `committed_raw` (F21 / CL-820); only with no
    committed bytes, or for a line neither side holds, does it take the file's
    majority ending (what CL-755 shipped for every merged-in line). Then the
    proof: every raw line of `before` (text AND terminator) is in the result as
    often as before, except as many lines of a text as the commit removed from
    `base` — counted over every line, blank ones included."""
    from adaptive_apex.governance import safe_commit as SC
    o_text, o_ends = SC.raw_lines(before)
    m_text = merged.split("\n")
    dominant = b"\r\n" if crlf else b"\n"
    ends = [dominant] * len(m_text)
    if committed_raw is not None:
        c_text, c_ends = SC.raw_lines(committed_raw)
        # aligned on line TEXT, not required to equal `committed` whole: the
        # route reads its committed text in universal-newline mode, where a
        # lone-CR line splits in two, so an exact compare would never hold on
        # the ledger. A line with no text match takes no ending from here.
        for i0, j0, k_n in SC.align(c_text, m_text)[0]:
            for k in range(k_n):
                if c_ends[i0 + k]:
                    ends[j0 + k] = c_ends[i0 + k]
    for i0, j0, k_n in SC.align(o_text, m_text)[0]:
        for k in range(k_n):
            if o_ends[i0 + k]:
                ends[j0 + k] = o_ends[i0 + k]
    ends[-1] = b""
    m_raw = [t.encode("utf-8") + e for t, e in zip(m_text, ends)]
    # the working copy's unterminated last piece may gain an ending when the
    # commit appends after it: it is held to its TEXT, every other line to bytes
    o_raw = [t.encode("utf-8") + e for t, e in zip(o_text[:-1], o_ends[:-1])]
    if o_text[-1] and o_text[-1] not in m_text:
        o_raw.append(o_text[-1].encode("utf-8") + b"\x00unterminated")
    b_lines, c_lines = base.split("\n"), committed.split("\n")
    removed: collections.Counter = collections.Counter()
    pos = 0
    for i0, _j0, k_n in SC.align(b_lines, c_lines)[0] + [(len(b_lines), 0, 0)]:
        removed.update(b_lines[pos:i0])
        pos = i0 + k_n
    have = collections.Counter(m_raw)
    short: collections.Counter = collections.Counter()
    first: Dict[str, str] = {}
    for raw, k in collections.Counter(o_raw).items():
        if have[raw] < k:
            t = raw.decode("utf-8", "replace").rstrip("\n")
            t = t[:-1] if raw.endswith(b"\r\n") else t
            short[t] += k - have[raw]
            first.setdefault(t, raw.decode("utf-8", "replace"))
    lost = {t: n - removed[t] for t, n in short.items() if n > removed[t]}
    if lost:
        t = next(iter(lost))
        return b"", (sum(lost.values()), first[t])
    return b"".join(m_raw), None


def _insertion_only_union(diff3: str) -> Optional[str]:
    """Resolve `git merge-file --diff3` output when every conflict hunk has an
    EMPTY base section (ours then theirs); None when any hunk changed a base
    line, or the markers do not parse. Markers are git's own: seven `<`, `|`,
    `=`, `>` at the start of a line."""
    out: List[str] = []
    state, ours, base, theirs = None, [], [], []
    for ln in diff3.split("\n"):
        if state is None and ln.startswith("<<<<<<< "):
            state, ours, base, theirs = "ours", [], [], []
        elif state == "ours" and ln.startswith("||||||| "):
            state = "base"
        elif state == "base" and ln == "=======":
            state = "theirs"
        elif state == "theirs" and ln.startswith(">>>>>>> "):
            if any(b.strip() for b in base):
                return None
            out += ours + theirs
            state = None
        elif state == "ours":
            ours.append(ln)
        elif state == "base":
            base.append(ln)
        elif state == "theirs":
            theirs.append(ln)
        else:
            out.append(ln)
    return None if state is not None else "\n".join(out)


def _both_landed(base: str, ours: str, theirs: str
                 ) -> Tuple[List[str], collections.Counter]:
    """F119 / CL-1027: the non-blank lines the base does not hold and BOTH
    sides insert. (single, ambiguous): `single` lists those each side holds
    exactly once, one line both sides landed; `ambiguous` maps the rest to the
    most copies either side holds. A line the base already holds is neither:
    two inserted copies of a line that exists may be two real blocks (a code
    fence, a table rule), and the route does not guess (research note §4)."""
    b = base.split("\n")
    in_base = collections.Counter(ln for ln in b if ln.strip())
    o, t = ours.split("\n"), theirs.split("\n")
    ao, at = _added(b, o), _added(b, t)
    co, ct = collections.Counter(o), collections.Counter(t)
    single: List[str] = []
    ambiguous: collections.Counter = collections.Counter()
    for ln in ao:
        if not at[ln] or in_base[ln]:
            continue
        if co[ln] == 1 and ct[ln] == 1:
            single.append(ln)
        else:
            ambiguous[ln] = max(co[ln], ct[ln])
    return single, ambiguous


def _removed(base: List[str], side: List[str]) -> collections.Counter:
    return _added(side, base)


def _exact_combination(base: str, ours: str, theirs: str, merged: str) -> bool:
    """The merged multiset of non-blank lines equals base plus what each side
    inserted minus what each side removed — and a line both sides inserted
    identically is counted once, as git counts an identical change."""
    b, o, t = base.split("\n"), ours.split("\n"), theirs.split("\n")
    ao, at = _added(b, o), _added(b, t)
    ro, rt = _removed(b, o), _removed(b, t)
    want = collections.Counter(ln for ln in b if ln.strip())
    want.update(ao)
    want.update(at - ao)            # identical insertions on both sides once
    want.subtract(ro | rt)          # a line both removed is removed once
    want = +want
    got = collections.Counter(ln for ln in merged.split("\n") if ln.strip())
    return got == want


# ---------------------------------------------------------------------------
# CL-238 — what the route KNOWS the working tree lacks
# ---------------------------------------------------------------------------

def _stale_file(repo: str, path: str) -> str:
    gd = _text(_git(repo, "rev-parse", "--git-dir").stdout).strip()
    gd = gd if os.path.isabs(gd) else os.path.join(repo, gd)
    return os.path.join(gd, "safe_commit_stale",
                        hashlib.sha1(path.encode("utf-8")).hexdigest()[:16] + ".json")


def record_unsynced(repo: str, path: str, commit: str, lines: Iterable[str]) -> None:
    """After a blob commit the sync could not merge: the committed lines the
    working tree does not hold, under the commit that landed them. A later
    working-tree commit that drops one is a revert the route itself recorded."""
    lines = [ln for ln in lines if ln.strip()]
    if not lines:
        return
    f = _stale_file(repo, path)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    rec = {"path": path, "entries": []}
    if os.path.isfile(f):
        try:
            with open(f, encoding="utf-8") as fh:
                rec = json.load(fh)
        except (OSError, ValueError):
            pass
    rec["entries"].append({"commit": commit, "lines": lines})
    with open(f, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=1)


#: the sync states that left the working copy holding the commit
SYNCED_STATES = ("CURRENT", "MERGED", "MERGED_UNION")


# ---------------------------------------------------------------------------
# F119 / CL-1564 — what the route KNOWS the working copy received
# ---------------------------------------------------------------------------

#: How many synced landings the record keeps per path. Derived from the walk:
#: `closest_base` never looks past BASE_WALK_K commits of the path, so an
#: older entry could never be consulted.
SYNCED_KEEP = BASE_WALK_K


def _synced_file(repo: str, path: str) -> str:
    return _stale_file(repo, path)[:-len(".json")] + ".synced.json"


def read_synced(repo: str, path: str) -> set:
    """The landings whose merge-forward left `repo`'s copy of `path` holding
    them (a state in SYNCED_STATES), as the route recorded them; empty when
    there is no record or it does not parse."""
    f = _synced_file(repo, path)
    try:
        with open(f, encoding="utf-8") as fh:
            rec = json.load(fh)
        return set(rec.get("commits", []))
    except (OSError, ValueError, AttributeError):
        return set()


def record_synced(repo: str, path: str, commit: str) -> None:
    """Append `commit` to the path's synced record (newest last, at most
    SYNCED_KEEP), written whole and kill-safe."""
    from adaptive_apex.runtime import durable_replace as DR
    f = _synced_file(repo, path)
    commits = []
    try:
        with open(f, encoding="utf-8") as fh:
            commits = list(json.load(fh).get("commits", []))
    except (OSError, ValueError, AttributeError):
        commits = []
    commits = [c for c in commits if c != commit] + [commit]
    os.makedirs(os.path.dirname(f), exist_ok=True)
    DR.write_json(f, {"path": path, "commits": commits[-SYNCED_KEEP:]}, indent=1)


def _replaced_lines(parent_txt: str, ours_txt: str) -> set:
    """The non-blank lines of the parent that sit in a REPLACED region of the
    copy: aligned against the copy, a gap in the parent faced by a non-empty
    gap in the copy. A line the copy lacks with nothing in its place is not
    in this set."""
    from adaptive_apex.governance import safe_commit as SC
    p, o = parent_txt.split("\n"), ours_txt.split("\n")
    out: set = set()
    pi = pj = 0
    for i0, j0, k_n in SC.align(p, o)[0] + [(len(p), len(o), 0)]:
        if i0 > pi and j0 > pj:
            out.update(ln for ln in p[pi:i0] if ln.strip())
        pi, pj = i0 + k_n, j0 + k_n
    return out


def _edit_hold(repo: str, path: str, parent_txt: str, ours_txt: str):
    """F119 / CL-1564: the `hold` for `closest_base`. The walk may not move
    past a commit C when (1) the route recorded C as synced into this copy
    and (2) a line C added is lacking from the copy with another line in its
    place: the copy received C and a peer edited C's line, which CL-737 D1's
    distance scores as C never received (an edit costs 2 at C, 1 before it).
    A commit the route never synced, or a lacking line with nothing in its
    place (a stale writer's revert or a deletion: the bytes cannot tell them
    apart), leaves the walk as it was. None when there is no record."""
    synced = read_synced(repo, path)
    if not synced:
        return None
    have, at_parent = _nb(ours_txt), _nb(parent_txt)
    replaced: List[set] = []

    def hold(sha: str, added: collections.Counter) -> bool:
        if sha not in synced:
            return False
        lacking = [ln for ln in added if have[ln] < at_parent[ln]]
        if not lacking:
            return False
        if not replaced:
            replaced.append(_replaced_lines(parent_txt, ours_txt))
        return any(ln in replaced[0] for ln in lacking)
    return hold


def record_lacking(repo: str, path: str, commit: str, head_txt: Optional[str],
                   committed_txt: str) -> int:
    """After a sync that did not land (not in `SYNCED_STATES`): record, under
    `commit`, every line the commit added that `repo`'s working copy of `path`
    lacks (`record_unsynced`), and return how many. One place for both landing
    paths: the in-tree blob landing (`tools/safe_commit.py`) and, F119 / CL-737
    D4, a worktree landing's SHARED tree (`safe_commit.after_worktree_landing`),
    which before this recorded nothing, so a still-behind shared copy could be
    committed back over the landing without the route's UNSYNCED refusal."""
    full = os.path.join(repo, path)
    wt = ""
    if os.path.isfile(full):
        with open(full, encoding="utf-8", errors="replace") as fh:
            wt = fh.read()
    have = set(wt.replace("\r\n", "\n").split("\n"))
    lacking = [ln for ln in _added((head_txt or "").split("\n"), committed_txt.split("\n"))
               if ln not in have]
    record_unsynced(repo, path, commit, lacking)
    return len([ln for ln in lacking if ln.strip()])


def unsynced_hits(repo: str, path: str, new_txt: Optional[str],
                  allow: Iterable[str] = (), head_txt: Optional[str] = None
                  ) -> List[RevertHit]:
    """Recorded committed lines `new_txt` lacks (a revert the route recorded),
    and prune the record of every line the working tree now holds — and, given
    `head_txt` (CL-309), of every line HEAD no longer carries: a later commit
    removed it, so dropping it again is no revert of the recorded one. The
    caller reads this for WORKING-TREE commits only: a HEAD-plus-mine blob is
    built on the current HEAD, saw the line, and drops it on purpose."""
    f = _stale_file(repo, path)
    if new_txt is None or not os.path.isfile(f):
        return []
    try:
        with open(f, encoding="utf-8") as fh:
            rec = json.load(fh)
    except (OSError, ValueError):
        return []
    full = os.path.join(repo, path)
    wt = set()
    if os.path.isfile(full):
        with open(full, encoding="utf-8", errors="replace") as fh:
            wt = set(fh.read().replace("\r\n", "\n").split("\n"))
    have = set(new_txt.split("\n"))
    at_head = set(head_txt.split("\n")) if head_txt is not None else None
    allow = tuple(a.lower() for a in allow if a)
    hits, keep = [], []
    for e in rec.get("entries", []):
        missing = [ln for ln in e["lines"] if ln not in wt
                   and (at_head is None or ln in at_head)]
        if at_head is not None:
            e = {"commit": e["commit"], "lines": [ln for ln in e["lines"] if ln in at_head]}
        if missing:
            keep.append({"commit": e["commit"], "lines": missing})
        dropped = [ln for ln in e["lines"] if ln not in have]
        if dropped and not (allow and e["commit"].lower().startswith(allow)):
            hits.append(RevertHit(path, e["commit"], 0, "UNSYNCED", dropped[0].strip()))
    if keep:
        rec["entries"] = keep
        with open(f, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=1)
    else:
        try:
            os.remove(f)
        except OSError:
            pass
    return hits


# ---------------------------------------------------------------------------
# CL-302 — the dry-run pin
# ---------------------------------------------------------------------------

def pin_file(repo: str, session: Optional[str]) -> str:
    """The pin lives in the repository's git directory: never tracked, never a
    store under `data/`, and per repository, so a vault dry run pins the
    vault."""
    gd = _text(_git(repo, "rev-parse", "--git-dir").stdout).strip()
    gd = gd if os.path.isabs(gd) else os.path.join(repo, gd)
    return os.path.join(gd, "safe_commit_pins",
                        _SAFE.sub("_", session or "no-session") + ".json")


def write_pin(repo: str, session: Optional[str], expected: str,
              entries: Dict[str, Optional[str]]) -> str:
    """Record the blob (None = a deletion) each path WOULD commit."""
    p = pin_file(repo, session)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump({"session": session, "head": expected, "paths": entries}, fh,
                  indent=1, sort_keys=True)
    return p


def read_pin(repo: str, session: Optional[str]) -> Optional[dict]:
    p = pin_file(repo, session)
    if not os.path.isfile(p):
        return None
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def clear_pin(repo: str, session: Optional[str]) -> None:
    try:
        os.remove(pin_file(repo, session))
    except OSError:
        pass


def _blob(repo: str, sha: Optional[str]) -> str:
    if not sha:
        return ""
    return _text(_git(repo, "cat-file", "blob", sha).stdout)


def pin_reasons(repo: str, session: Optional[str],
                planned: Dict[str, Tuple[str, Optional[str]]]) -> List[str]:
    """Refusals for a real run. `planned` is {path: (source, blob sha or
    None)}. With a pin: any path whose blob differs from the pin, or that the
    pin does not hold, is refused with the lines it gained. Without one: a
    `PIN_REQUIRED` path committed from the working tree is refused."""
    pin = read_pin(repo, session)
    out: List[str] = []
    for path, (source, sha) in sorted(planned.items()):
        if pin is None:
            if source == "worktree" and path in PIN_REQUIRED:
                out.append(f"{path}: a shared-write-set file committed from the "
                           "working tree needs a dry run first (--dry-run, read the "
                           "lines it prints, then commit) — or pass it as a "
                           "HEAD-plus-mine --blob")
            continue
        pinned = pin.get("paths", {})
        if path not in pinned:
            out.append(f"{path}: not in your dry run — dry-run again with every path")
            continue
        if pinned[path] != sha:
            was, now = _blob(repo, pinned[path]).split("\n"), _blob(repo, sha).split("\n")
            gained = [ln for ln in _added(was, now)]
            lost = [ln for ln in _added(now, was)]
            out.append(f"{path}: CHANGED since your dry run (+{len(gained)} -{len(lost)} "
                       f"line(s)), e.g. {(gained or lost or [''])[0][:70]!r} — "
                       "read it, then dry-run again")
    return out


def shared_lines_report(head_txt: Optional[str], new_txt: Optional[str],
                        limit: int = 12) -> List[str]:
    """The lines a shared file ADDS, for the dry run to print: the review the
    pin binds the commit to."""
    add = _added((head_txt or "").split("\n"), (new_txt or "").split("\n"))
    lines = list(add.elements())
    out = [f"      + {ln[:110]}" for ln in lines[:limit]]
    if len(lines) > limit:
        out.append(f"      ... and {len(lines) - limit} more added line(s)")
    return out


# ---------------------------------------------------------------------------
# CL-275 — the census, before landing
# ---------------------------------------------------------------------------

GATE_REPORT = "adaptive_apex/governance/gate_report.py"
_OUT_OF_SCOPE = ("tests/", "legend/", "legacy/", "artifacts/")


def census_relevant(paths: Iterable[str]) -> bool:
    return any(p == GATE_REPORT or (p.endswith(".py") and not p.startswith(_OUT_OF_SCOPE))
               for p in paths)


def _tree_sources(repo: str, commit: str) -> Dict[str, str]:
    names = [n for n in _text(_git(repo, "ls-tree", "-r", "--name-only", commit).stdout).split("\n")
             if n.endswith(".py") and not n.startswith(_OUT_OF_SCOPE)]
    if not names:
        return {}
    r = _git(repo, "cat-file", "--batch",
             inp="".join(f"{commit}:{n}\n" for n in names).encode("utf-8"))
    out, buf, i = {}, r.stdout, 0
    for n in names:
        nl = buf.index(b"\n", i)
        head = buf[i:nl].split()
        i = nl + 1
        if len(head) < 3 or head[1] == b"missing":
            continue
        size = int(head[2])
        out[n] = _text(buf[i:i + size])
        i += size + 1
    return out


def _load_gate_report(text: str, repo: str) -> types.ModuleType:
    """A copy of `gate_report` from `text`, so the census is read with the
    declarations of the tree it judges (a declaration in the same commit
    counts). `__file__` is the repository's own path, so its REPO resolves."""
    mod = types.ModuleType("gate_report_at_" + hashlib.sha1(text.encode()).hexdigest()[:10])
    mod.__file__ = os.path.join(repo, *GATE_REPORT.split("/"))
    exec(compile(text, mod.__file__, "exec"), mod.__dict__)
    return mod


def _violations(mod: types.ModuleType, sources: Dict[str, str], repo: str) -> set:
    out = set()
    rw = set(mod.record_writers(repo, sources=sources))
    out |= {("record_writers", "new", x) for x in rw - mod.LEGACY_RECORD_WRITERS}
    out |= {("record_writers", "stale", x) for x in mod.LEGACY_RECORD_WRITERS - rw}
    rr = set(mod.redirect_records(repo, sources=sources))
    out |= {("redirect_records", "new", x) for x in rr - mod.LEGACY_REDIRECT_RECORDS}
    out |= {("redirect_records", "stale", x) for x in mod.LEGACY_REDIRECT_RECORDS - rr}
    try:
        ip = set(mod.in_place_writers(repo, sources=sources))
    except TypeError:                     # a gate_report from before CL-275
        ip = None
    if ip is not None:
        out.add(("in_place_writers", "ran", ""))
        out |= {("in_place_writers", "new", x) for x in ip - mod.LEGACY_IN_PLACE}
        out |= {("in_place_writers", "stale", x) for x in mod.LEGACY_IN_PLACE - ip}
    return out


def census_regressions(repo: str, expected: str,
                       planned: Dict[str, Optional[str]]) -> List[str]:
    """Refusals: census findings the commit's tree has and HEAD's does not.
    `planned` is {path: new text, or None for a deletion}. Every finding HEAD
    already carries is inherited and never refused.

    F232 / CL-874: every census finding is a function of ONE file's text and
    `gate_report`'s declarations (`record_writers`, `redirect_records` and
    `in_place_writers` each judge one source at a time), so when the commit
    leaves `gate_report` alone, `after - before` can differ only on the
    commit's own files. Both sides are then read on those files alone (about
    1 s, where the whole tree twice took 43 s inside the landing turn).
    Findings on every other file appear identically on both sides and cancel,
    which the whole-tree reading also did. A commit that changes `gate_report`
    still reads the whole tree, because its declarations judge every file."""
    head_gr = show(repo, expected, GATE_REPORT)
    if head_gr is None or not census_relevant(planned):
        return []
    if GATE_REPORT in planned:
        head_src = _tree_sources(repo, expected)
    else:
        head_src = {}
        for p in planned:
            if p.endswith(".py") and not p.startswith(_OUT_OF_SCOPE):
                txt = show(repo, expected, p)
                if txt is not None:
                    head_src[p] = txt
    new_src = dict(head_src)
    for p, txt in planned.items():
        if not p.endswith(".py") or p.startswith(_OUT_OF_SCOPE):
            continue
        if txt is None:
            new_src.pop(p, None)
        else:
            new_src[p] = txt
    new_gr = planned.get(GATE_REPORT, head_gr)
    if new_gr is None:
        return [f"{GATE_REPORT}: deleted — the census has no owner"]
    try:
        before = _violations(_load_gate_report(head_gr, repo), head_src, repo)
    except Exception as exc:                                  # noqa: BLE001
        before = {("census", "unreadable at HEAD", type(exc).__name__)}
    try:
        after = _violations(_load_gate_report(new_gr, repo), new_src, repo)
    except Exception as exc:                                  # noqa: BLE001
        return [f"{GATE_REPORT}: the commit's census does not run "
                f"({type(exc).__name__}: {exc})"]
    # a census that ran on only ONE tree (HEAD's gate_report predates
    # `in_place_writers(sources=)`) compares nothing: like with like, or the
    # whole inherited backlog reads as new (found by running this on itself)
    ran = ("in_place_writers", "ran", "")
    if (ran in before) != (ran in after):
        before = {v for v in before if v[0] != "in_place_writers"}
        after = {v for v in after if v[0] != "in_place_writers"}
    before.discard(ran)
    after.discard(ran)
    out = []
    for census, kind, name in sorted(after - before):
        if kind == "new":
            out.append(f"{name}: a NEW {census} finding — route its write through "
                       "gate_report.write_record, or read each site and declare it in "
                       "NON_RECORD_SITES in this same commit")
        else:
            out.append(f"{name}: no longer a {census} finding — remove it from that "
                       "census's LEGACY set in this same commit")
    return out


def to_json(obj) -> str:
    return json.dumps(asdict(obj), sort_keys=True)
