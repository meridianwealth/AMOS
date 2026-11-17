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
MAX_HUNKS = 60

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
    for tag, i1, i2, j1, j2 in ops[:MAX_HUNKS]:
        # a line still present as often as HEAD holds it was MOVED, not dropped
        dropped = [k for k in range(i1, i2)
                   if h[k].strip() and in_new[h[k]] < in_head[h[k]]]
        if not dropped:
            continue
        intro = _blame(repo, head, path, dropped[0] + 1, dropped[-1] + 1)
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
    return hits, len(ops) > MAX_HUNKS


# ---------------------------------------------------------------------------
# CL-238 — the working tree after a blob commit
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SyncResult:
    path: str
    state: str     # CURRENT | MERGED | CONFLICT | UNVERIFIED | RACED | ABSENT | UNREADABLE | LOCKED
    detail: str = ""


def _added(base: List[str], side: List[str]) -> collections.Counter:
    c: collections.Counter = collections.Counter()
    for tag, _i1, _i2, j1, j2 in difflib.SequenceMatcher(
            None, base, side, autojunk=False).get_opcodes():
        if tag in ("insert", "replace"):
            c.update(ln for ln in side[j1:j2] if ln.strip())
    return c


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
                  committed_raw: Optional[bytes] = None) -> SyncResult:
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
    return SyncResult(path, how)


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
    already carries is inherited and never refused."""
    head_src = _tree_sources(repo, expected)
    head_gr = show(repo, expected, GATE_REPORT)
    if head_gr is None or not census_relevant(planned):
        return []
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
