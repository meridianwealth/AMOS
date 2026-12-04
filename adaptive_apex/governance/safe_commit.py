"""Commit EXPLICIT paths as HEAD-plus-mine, landed only if HEAD has not moved.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Every session in this tree commits
through ONE shared index. The break test (`scripts/mc_wave_claims.py
--git-proof`, case 2, in a throwaway repo) reproduced the failure exactly: a
session builds its HEAD-plus-mine blob from the OLD HEAD (say before a
25-minute suite), a peer commits the same file meanwhile, and the stale blob
goes in through `update-index --cacheinfo` + `git commit` — **ACCEPTED, and
the peer's committed edit is silently reverted.** Nothing in the estate stops
it: `tools/stage_ledger.py` proves the LEDGER only, and stages into the same
shared index.

**WHAT THIS DOES.**
  1. Reads the branch's current commit ONCE (`expected`).
  2. For each path, the content to commit is the WORKING-TREE file, or an
     explicit HEAD-plus-mine blob file (`blobs`), hashed with
     `git hash-object -w --path=` so it gets the same filters `git add` would.
  3. STALE-BASE REFUSALS, both directions of case 2:
       * an explicit blob REQUIRES the `base` it was built on; if the path
         changed between `base` and `expected`, it is refused — rebuild it;
       * an explicit blob that drops a line BOTH HEAD and the working tree
         carry is refused whatever `base` says — a base is the committer's
         word, and was once wrong in the session that built this;
       * any source, given a `base`: a line ADDED to the path by a commit
         since `base` that the new content no longer has is refused — that is
         the silent revert, caught by content.
  4. THE CLAIM CHECK: each `.py` path's change against `expected` is mapped to
     top-level names (`fold_claims.touched_symbols`) and
     `fold_claims.check_commit` refuses an edit outside the session's claim or
     inside another session's; a non-Python claimed file counts as touched
     whole.
  5. Lands it through a PRIVATE index (`GIT_INDEX_FILE` in a temp dir):
     `read-tree expected`, the blobs, `write-tree`, `commit-tree -p expected`,
     then `update-ref refs/heads/<branch> <new> <expected>` — a compare-and-
     swap, so **a HEAD that moved in the meantime REFUSES rather than
     reverts.**
  6. Re-syncs the SHARED index for the committed paths only
     (`git reset -q -- <paths>`), so they read clean against the new HEAD and
     no other session's staged or unstaged work is touched.

**HOOKS.** `update-ref` and `commit-tree` run no hooks. This repo has none
(checked 2026-10-09: `.git/hooks` holds only samples and `core.hooksPath` is
unset), but rather than skip silently the tool finds any `pre-commit`,
`commit-msg` or `post-commit` hook and RUNS it: pre-commit against the private
index, commit-msg on the message file (a non-zero exit refuses), post-commit
after landing. `commit.gpgsign` is honoured with `-S`.

**THE ROUTE TRAILER (2026-10-09, ruling 3 under ledger addendum 665).** Every
commit this route lands carries the trailer `ROUTE_TRAILER` (`with_route_trailer`),
placed at the START of the message's trailer block so a closing
`Co-Authored-By:` stays last. It is how a commit that did NOT come through this
route is SEEN afterwards (`adaptive_apex/health/commit_route.py`, nightly, in
shadow): a plain `git commit`, or a hand-built `commit-tree` + `update-ref`,
carries no trailer. It is a label, not a lock — anyone can type it — so it
makes a bypass visible and never makes one impossible; a hook was measured and
rejected for this (`research/R-SITTING-K4-AND-COMMIT-ROUTE.md`).

**WHAT IT DOES NOT DO.** It cannot tell a peer's uncommitted LINE inside a
working-tree file from yours — pass an explicit blob (`blobs`) for a shared
file, and read the diff it prints. It never stages anything else, never
~~stashes, never touches the working tree.~~ stashes.

*(Struck 2026-10-17, F21 / CL-238: "never touches the working tree" was the
defect, not a guarantee — a blob commit left the shared file without the
lines it committed, and the next working-tree commit reverted them. Three
further proofs now run, each in `commit_guard`: a line HEAD carries that the
new content drops is refused when git's record shows a REVERT (`plan`, via
`commit_guard.revert_evidence`; `allow_revert` names one deliberately), and
after a blob commit the working-tree file is three-way merged forward when the
merge is clean and verified (`commit_guard.sync_worktree`, called by
`tools/safe_commit.py`). The dry-run pin (CL-302) and the pre-landing census
(CL-275) are `tools/safe_commit.py`'s.)*
"""
from __future__ import annotations

import collections
import difflib
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from adaptive_apex.governance import fold_claims as FCL

HOOKS = ("pre-commit", "commit-msg", "post-commit")

#: The route label every commit landed here carries (see the module docstring).
ROUTE_TRAILER_KEY = "Commit-Route"
ROUTE_TRAILER_VALUE = "safe_commit"
ROUTE_TRAILER = f"{ROUTE_TRAILER_KEY}: {ROUTE_TRAILER_VALUE}"
#: F119 / CL-643: the session the route OBSERVED running the commit.
OBSERVED_TRAILER_KEY = "Session-Observed"
_TRAILER_LINE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*:\s")


def with_route_trailer(message: str) -> str:
    """`message` carrying `ROUTE_TRAILER` exactly once, at the start of its
    trailer block (the last paragraph, when every line of it is `Key: value`),
    or as a new last paragraph when it has none. Idempotent."""
    text = (message or "").replace("\r\n", "\n").rstrip("\n")
    if any(ln.strip() == ROUTE_TRAILER for ln in text.splitlines()):
        return text + "\n"
    paras = text.split("\n\n")
    last = paras[-1].splitlines() if paras else []
    if len(paras) > 1 and last and all(_TRAILER_LINE.match(ln) for ln in last):
        paras[-1] = "\n".join([ROUTE_TRAILER] + last)
        return "\n\n".join(paras) + "\n"
    return (text + "\n\n" if text else "") + ROUTE_TRAILER + "\n"


#: CL-350 (R-F91-2 as redesigned, R5, RULED addendum 829): the session that
#: landed the commit, from the route's required --session. The nightly reads
#: progress as the OWNER's by this trailer alone - a session named in prose is
#: not read. Like the route label it is typed, so it is DETECTED, not proved.
SESSION_TRAILER_KEY = "Commit-Session"


def with_session_trailer(message: str, session: Optional[str]) -> str:
    """`message` carrying `Commit-Session: <session>` once, as the last line of
    its trailer block (a new block when it has none); unchanged without a
    session, and when a session trailer is already there. Applied BEFORE
    `with_route_trailer`, which then puts the route label at the block's head."""
    if not session:
        return message
    text = (message or "").replace("\r\n", "\n").rstrip("\n")
    if any(ln.startswith(f"{SESSION_TRAILER_KEY}:") for ln in text.splitlines()):
        return text + "\n"
    line = f"{SESSION_TRAILER_KEY}: {session}"
    paras = text.split("\n\n")
    last = paras[-1].splitlines() if paras else []
    if len(paras) > 1 and last and all(_TRAILER_LINE.match(ln) for ln in last):
        paras[-1] = "\n".join(last + [line])
        return "\n\n".join(paras) + "\n"
    return (text + "\n\n" if text else "") + line + "\n"


def observed_trailer(session: Optional[str]) -> Optional[str]:
    """F119 / CL-643: `Session-Observed: <name> (<source>, pid N)` for the
    Claude Code session whose process tree runs this commit
    (`session_identity`), or None when no session is observed — an act from a
    plain terminal, or under pytest — so an absent trailer means UNOBSERVED.
    Beside `Commit-Session` (what was declared) it is what a reader of the
    history compares under ARCH-06 §28.F(iii)."""
    try:
        from adaptive_apex.governance import session_identity as SI
        r = SI.live_reading(session)
    except Exception:                       # noqa: BLE001 - the trailer never blocks a commit
        return None
    return r.trailer() if r.observed is not None else None


def with_observed_trailer(message: str, line: Optional[str]) -> str:
    """`message` carrying `line` once as the last line of its trailer block;
    unchanged without a line or when an observed trailer is already there."""
    if not line:
        return message
    text = (message or "").replace("\r\n", "\n").rstrip("\n")
    if any(ln.startswith(f"{OBSERVED_TRAILER_KEY}:") for ln in text.splitlines()):
        return text + "\n"
    paras = text.split("\n\n")
    last = paras[-1].splitlines() if paras else []
    if len(paras) > 1 and last and all(_TRAILER_LINE.match(ln) for ln in last):
        paras[-1] = "\n".join(last + [line])
        return "\n\n".join(paras) + "\n"
    return (text + "\n\n" if text else "") + line + "\n"


class Refused(Exception):
    """Nothing was committed; the message says why."""


def git(repo: str, *args: str, env: Optional[dict] = None, check: bool = True,
        text: bool = True) -> subprocess.CompletedProcess:
    e = dict(os.environ)
    e.update(env or {})
    r = subprocess.run(["git", *args], cwd=repo, capture_output=True,
                       text=text, encoding="utf-8" if text else None,
                       errors="replace" if text else None, env=e)
    if check and r.returncode != 0:
        raise Refused(f"git {' '.join(args)}: {(r.stderr or '').strip()}")
    return r


def branch_ref(repo: str) -> str:
    r = git(repo, "symbolic-ref", "-q", "HEAD", check=False)
    if r.returncode != 0 or not r.stdout.strip():
        raise Refused("HEAD is detached; this tool lands on a branch only")
    return r.stdout.strip()


def rev(repo: str, ref: str) -> str:
    return git(repo, "rev-parse", "--verify", ref + "^{commit}").stdout.strip()


def show(repo: str, commit: str, path: str) -> Optional[str]:
    r = git(repo, "show", f"{commit}:{path}", check=False)
    return r.stdout.replace("\r\n", "\n") if r.returncode == 0 else None


def blob_text(repo: str, sha: str) -> str:
    return git(repo, "cat-file", "blob", sha).stdout.replace("\r\n", "\n")


def raw_blob(repo: str, rev_or_sha: str) -> Optional[bytes]:
    """The object's bytes AS STORED (no CR normalisation), or None when absent.
    `rev_or_sha` is a blob sha or `commit:path`."""
    r = git(repo, "cat-file", "blob", rev_or_sha, check=False, text=False)
    return r.stdout if r.returncode == 0 else None


def raw_lines(b: bytes) -> Tuple[List[str], List[bytes]]:
    """CL-755: each line's TEXT exactly as `b.replace(CRLF, LF).split(LF)` gives
    it (so a lone-CR blank line `\\r\\r\\n` reads as text `\\r`, as every other
    guard here reads it), and each line's raw TERMINATOR: CRLF, LF, or empty for
    the last piece."""
    parts = b.split(b"\n")
    text, ends = [], []
    for i, piece in enumerate(parts):
        if i < len(parts) - 1 and piece.endswith(b"\r"):
            text.append(piece[:-1])
            ends.append(b"\r\n")
        else:
            text.append(piece)
            ends.append(b"\n" if i < len(parts) - 1 else b"")
    return [t.decode("utf-8", "replace") for t in text], ends


def align(h: List[str], n: List[str]) -> Tuple[List[Tuple[int, int, int]], int, int]:
    """CL-755: (equal blocks `(i, j, length)` in order, lines removed, lines
    added) of `h` -> `n`. The common head and tail are aligned in O(n) and only
    the middle is diffed, so a 100k-line ledger append diffs a few lines (the
    untrimmed diff did not finish a 400-commit replay in 590 s; trimmed, it did)."""
    lo = 0
    while lo < len(h) and lo < len(n) and h[lo] == n[lo]:
        lo += 1
    hi = 0
    while hi < len(h) - lo and hi < len(n) - lo and h[-1 - hi] == n[-1 - hi]:
        hi += 1
    equal = [(0, 0, lo)] if lo else []
    a = r_ = 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
            None, h[lo:len(h) - hi], n[lo:len(n) - hi], autojunk=False).get_opcodes():
        if tag == "equal":
            equal.append((lo + i1, lo + j1, i2 - i1))
        else:
            r_ += i2 - i1
            a += j2 - j1
    if hi:
        equal.append((len(h) - hi, len(n) - hi, hi))
    return equal, r_, a


@dataclass(frozen=True)
class ByteChange:
    """CL-755: what a commit does to one path's BYTES, beyond its line counts.
    `eol_lines` counts lines whose text the commit keeps but whose terminator it
    changes (CRLF <-> LF) — the change `+a -r` cannot show, because every line
    count in this module is read with CRLF folded to LF."""
    added: int
    removed: int
    eol_lines: int
    example: str
    bytes_head: int
    bytes_new: int
    cr_head: int
    cr_new: int

    def describe(self) -> str:
        return (f"bytes {self.bytes_head:,} -> {self.bytes_new:,}, "
                f"CR {self.cr_head:,} -> {self.cr_new:,}, "
                f"{self.eol_lines:,} unchanged line(s) re-terminated")


#: F192 / CL-736: the suffixes read as TEXT records by the control-byte guard.
#: Chosen a priori: the estate's own text formats, and nothing whose bytes are
#: binary by design (.png, .zip, .xlsx, .docx, .gz, .parquet); measured over
#: 8,732 tracked files at 43800e60, research/R-F192-ledger-nul-byte.md §5.
TEXT_SUFFIXES = (".md", ".py", ".txt", ".yaml", ".yml", ".json", ".jsonl", ".toml",
                 ".cfg", ".ini", ".csv", ".ps1", ".sh", ".bat", ".cmd", ".html",
                 ".js", ".css")
#: the bytes counted: C0 controls other than TAB (9), LF (10) and CR (13), and DEL
_CONTROL = frozenset(range(0, 32)) - {9, 10, 13} | {127}


@dataclass(frozen=True)
class ControlBytes:
    """F192 / CL-736: the raw control bytes one commit ADDS to a text path.
    `added` is {byte: how many more than HEAD}; `inherited` how many HEAD
    already carried there, named and never refused (the census rule)."""
    added: Dict[int, int]
    inherited: int
    example: str

    def describe(self) -> str:
        n = sum(self.added.values())
        kinds = ", ".join(f"0x{b:02x} x{k}" for b, k in sorted(self.added.items()))
        return f"adds {n} raw control byte(s) ({kinds}), e.g. {self.example}"


def control_byte_change(path: str, head_raw: Optional[bytes],
                        new_raw: Optional[bytes]) -> Optional[ControlBytes]:
    """What `head_raw` -> `new_raw` does to the raw control bytes of a TEXT
    path, or None when the path is not text or nothing is added and nothing
    inherited. Counted per byte value, so an edit that keeps HEAD's bytes and
    adds one more is still read as adding one; a removal is never refused."""
    if not path.lower().endswith(TEXT_SUFFIXES) or new_raw is None:
        return None
    head_c = collections.Counter(b for b in (head_raw or b"") if b in _CONTROL)
    new_c = collections.Counter(b for b in new_raw if b in _CONTROL)
    added = {b: k for b, k in (new_c - head_c).items()}
    inherited = sum((new_c & head_c).values())
    if not added and not inherited:
        return None
    ex = ""
    if added:
        seen = set(head_raw.split(b"\n")) if head_raw else set()
        for i, ln in enumerate(new_raw.split(b"\n"), 1):
            if ln not in seen and any(b in _CONTROL for b in ln):
                ex = f"line {i} {ln[:70].decode('utf-8', 'replace')!r}"
                break
    return ControlBytes(added, inherited, ex)


def byte_change(head_raw: Optional[bytes], new_raw: Optional[bytes]) -> ByteChange:
    """Line counts and the EOL rewrite of `head_raw` -> `new_raw`, from ONE
    alignment on line text. A line both sides end (neither is the file's
    unterminated last piece) whose text is kept and whose terminator differs is
    an EOL rewrite: git records it as a deletion and an insertion (660b60e5:
    103,730 insertions, 103,728 deletions) while a CR-folded count reads +1 -0."""
    h, he = raw_lines(head_raw or b"") if head_raw is not None else ([], [])
    n, ne = raw_lines(new_raw or b"") if new_raw is not None else ([], [])
    eol = 0
    ex = ""
    equal, r_, a = align(h, n)
    for i0, j0, k_n in equal:
        for k in range(k_n):
            x, y = he[i0 + k], ne[j0 + k]
            if x and y and x != y:
                eol += 1
                if not ex:
                    ex = f"line {i0 + k + 1} {h[i0 + k][:50]!r} ended {x!r}, now {y!r}"
    return ByteChange(a, r_, eol, ex, len(head_raw or b""), len(new_raw or b""),
                      (head_raw or b"").count(b"\r"), (new_raw or b"").count(b"\r"))


def mode_at(repo: str, commit: str, path: str) -> Optional[str]:
    out = git(repo, "ls-tree", commit, "--", path).stdout.strip()
    return out.split()[0] if out else None


def hooks_present(repo: str) -> Dict[str, str]:
    d = git(repo, "rev-parse", "--git-path", "hooks").stdout.strip()
    d = d if os.path.isabs(d) else os.path.join(repo, d)
    return {h: os.path.join(d, h) for h in HOOKS
            if os.path.isfile(os.path.join(d, h))}


def lost_lines(base: Optional[str], head: Optional[str], new: Optional[str]) -> List[str]:
    """Lines ADDED to a path between `base` and `head` that `new` no longer
    carries (by multiset): the silent revert, caught by content."""
    if head is None or base == head:
        return []
    b = (base or "").splitlines()
    h = head.splitlines()
    added = collections.Counter()
    # F232 / CL-874: the common head and tail are trimmed first (`align`'s
    # rule): a line in them is in both files, so it was not ADDED. Untrimmed,
    # this ran the whole ledger through difflib on every retry
    lo = 0
    while lo < len(b) and lo < len(h) and b[lo] == h[lo]:
        lo += 1
    hi = 0
    while hi < len(b) - lo and hi < len(h) - lo and b[-1 - hi] == h[-1 - hi]:
        hi += 1
    bm, hm = b[lo:len(b) - hi], h[lo:len(h) - hi]
    for tag, _i1, _i2, j1, j2 in difflib.SequenceMatcher(
            None, bm, hm, autojunk=False).get_opcodes():
        if tag in ("insert", "replace"):
            added.update(ln for ln in hm[j1:j2] if ln.strip())
    have = collections.Counter((new or "").splitlines())
    return [ln for ln, n in added.items() if have[ln] < n]


@dataclass
class PathPlan:
    path: str
    source: str               # "worktree" | "blob:<file>" | "delete"
    blob: Optional[str]       # None for a deletion
    mode: str
    added: int = 0
    removed: int = 0
    touched: Optional[List[str]] = None
    new: List[str] = field(default_factory=list)
    head_text: Optional[str] = None     # F21: the path at `expected`
    text: Optional[str] = None          # F21: what this plan commits (None = delete)
    bytes: Optional["ByteChange"] = None  # CL-755: the change read on bytes, not folded text


@dataclass
class Plan:
    branch: str
    expected: str
    paths: List[PathPlan]
    reasons: List[str]


def plan(repo: str, paths: List[str], *, blobs: Optional[Dict[str, str]] = None,
         base: Optional[str] = None, session: Optional[str] = None,
         claims_ledger: Optional[str] = None,
         untrack: Optional[List[str]] = None,
         allow_revert: Optional[List[str]] = None,
         estate: bool = True,
         allow_eol_rewrite: Optional[List[str]] = None,
         allow_control_byte: Optional[List[str]] = None,
         allow_register_schema: Optional[List[str]] = None,
         bases: Optional[Dict[str, str]] = None) -> Plan:
    """Everything decided BEFORE anything is written. `reasons` empty = ok.

    F192 / CL-1069 (2026-12-04): `bases` — {path: commit} a PER-PATH base
    that overrides `base` for that path. The route passes the working line's
    own head for a ledger it has just re-applied onto that head
    (`addendum_number.rebase`, proved on bytes): such a path was built on the
    line itself, so it is not stale and conflicts with nothing the line
    changed under a worktree (`worktree_landing_reasons` skips it).

    F58 / CL-167 (2026-10-12). `untrack`: tracked paths to take OUT of the
    tree while the file stays on disk (`git rm --cached`'s effect, on the
    private index) — the ruled act for the live stores, and only for a path
    `live_stores` puts in a class that leaves git. And the converse: a
    worktree or blob path in such a class is REFUSED, so no commit carries a
    live store back in after the act; a path no class rule claims under
    `data/` is refused until one does (`live_stores.classify` never
    defaults one).

    F21 (2026-10-17): `allow_revert` — commit shas (prefixes) whose lines this
    commit deliberately drops; any other REVERT git's record shows is refused
    (`commit_guard.revert_evidence`). `estate` False (another repository, the
    vault) skips the live-store classes, which describe this tree's `data/`.

    F21 / CL-755 (2026-11-17): every path's change is also read on BYTES
    (`byte_change`); a line whose text is kept and whose terminator changes is
    refused unless the path is in `allow_eol_rewrite`.

    F192 / CL-736 (2026-11-19): a raw control byte this commit ADDS to a text
    path (`control_byte_change`) is refused unless the path is in
    `allow_control_byte`; one HEAD already carries there is named, never
    refused.

    F46 / CL-1009 (2026-12-01): a commit of the vault register
    (`register_schema.REGISTER_PATH`) that adds a breach of the register's
    declared schema — a row HEAD's text did not break — is refused
    (`register_schema.regressions`), unless the row id is named in
    `allow_register_schema`. A breach HEAD already carries is inherited."""
    from adaptive_apex.governance import commit_guard as CG
    from adaptive_apex.governance import live_stores as LS
    from adaptive_apex.governance import register_schema as RS
    blobs ={FCL.norm_path(k): v for k, v in (blobs or {}).items()}
    untrack = [FCL.norm_path(u) for u in (untrack or [])]
    allow_eol = {FCL.norm_path(x) for x in (allow_eol_rewrite or [])}
    allow_ctl = {FCL.norm_path(x) for x in (allow_control_byte or [])}
    # F119 / CL-429 (ARCH-06 §28.F v1.7): from a LINKED worktree a landing goes
    # onto the WORKING LINE — the main tree's branch — never onto the tree's
    # own `s/<session>` branch, which only ever fast-forwards behind it
    main = working_tree_main(repo)
    branch = branch_ref(str(main)) if main is not None else branch_ref(repo)
    expected = rev(repo, branch)
    base_default = rev(repo, base) if base else None
    path_bases = {FCL.norm_path(k): rev(repo, v) for k, v in (bases or {}).items()}
    reasons: List[str] = []
    st = FCL.fold(FCL.load(claims_ledger)) if claims_ledger else FCL.State()
    out: List[PathPlan] = []
    paths = [FCL.norm_path(p) for p in paths]
    for u in sorted(set(untrack)):
        if not LS.leaves_git(u):
            reasons.append(f"{u}: --untrack is for a live store the CL-167 ruling "
                           f"takes out of git; its class is {LS.classify(u)}")
        elif mode_at(repo, expected, u) is None:
            reasons.append(f"{u}: not tracked at HEAD — nothing to untrack")
        elif u in paths or u in blobs:
            reasons.append(f"{u}: named both to commit and to untrack")
        else:
            out.append(PathPlan(u, "untrack", None, mode_at(repo, expected, u)))
    for p in sorted(set(paths) | set(blobs)):
        cls = LS.classify(p) if estate else "F-FIXTURE"
        if cls in LS.LEAVES and (p in blobs or os.path.isfile(os.path.join(repo, p))):
            reasons.append(f"{p}: a live store ({cls}) the CL-167 ruling takes out of git "
                           "— never commit it; D/E history is kept by "
                           "tools/evidence_snapshot.py, and --untrack removes a tracked one")
            continue
        if cls == LS.U:
            reasons.append(f"{p}: no live_stores class rule claims it — read its writer "
                           "and add the rule before committing it")
            continue
        full = os.path.join(repo, p)
        if os.path.isdir(full):
            reasons.append(f"{p}: a directory — name files explicitly")
            continue
        base_sha = path_bases.get(p, base_default)    # CL-1069: a per-path base
        head_txt = show(repo, expected, p)
        if p in blobs:
            if base_sha is None:
                reasons.append(f"{p}: an explicit blob needs --base, the "
                               "commit it was built on")
                continue
            if show(repo, base_sha, p) != head_txt:
                reasons.append(f"{p}: changed since your base {base_sha[:9]} "
                               f"(HEAD is {expected[:9]}) — your blob was built "
                               "on the old file; rebuild it on the current HEAD")
                continue
            sha = git(repo, "hash-object", "-w", f"--path={p}",
                      blobs[p]).stdout.strip()
            source = f"blob:{blobs[p]}"
            # A `--base` is the committer's word and can be wrong (it was,
            # once, in the session that built this: the current HEAD passed
            # for a blob built two hours earlier). A line BOTH HEAD and the
            # working tree carry that the blob drops is a revert nobody in
            # the tree intends — refuse it whatever the base says.
            if head_txt is not None and os.path.isfile(full):
                with open(full, encoding="utf-8", errors="replace") as fh:
                    tree_lines = collections.Counter(
                        fh.read().replace("\r\n", "\n").splitlines())
                have = collections.Counter(blob_text(repo, sha).splitlines())
                kept = collections.Counter(head_txt.splitlines()) & tree_lines
                dropped = [ln for ln, n in kept.items()
                           if ln.strip() and have[ln] < n]
                if dropped:
                    reasons.append(
                        f"{p}: the blob drops {len(dropped)} line(s) that HEAD "
                        f"AND the working tree both carry, e.g. "
                        f"{dropped[0][:70]!r} — it was built on an older HEAD; "
                        "rebuild it on the current one")
                    continue
        elif os.path.isfile(full):
            sha = git(repo, "hash-object", "-w", f"--path={p}", full).stdout.strip()
            source = "worktree"
        elif head_txt is not None:
            sha, source = None, "delete"
        else:
            reasons.append(f"{p}: neither on disk nor at HEAD")
            continue
        new_txt = blob_text(repo, sha) if sha else None
        if new_txt is not None and head_txt is not None and new_txt == head_txt:
            continue                                  # nothing to commit here
        # CL-755: the guards above and below read text with CRLF folded to LF,
        # so a blob that rewrites every line ending passed them as "+1 -0"
        # (660b60e5). Read the BYTES: a kept line whose terminator changes is
        # refused unless the path is named as a deliberate EOL rewrite.
        head_raw = raw_blob(repo, f"{expected}:{p}") if head_txt is not None else None
        new_raw = raw_blob(repo, sha) if sha else None
        bc = byte_change(head_raw, new_raw)
        # F192 / CL-736: one raw 0x00 in the ledger made grep and the session
        # Grep tool read every later addendum as binary; nothing here refused it
        cb = control_byte_change(p, head_raw, new_raw)
        if cb is not None and cb.added and p not in allow_ctl:
            reasons.append(
                f"{p}: {cb.describe()} — a text record holding one is read as "
                "binary by grep and ripgrep, which then return silent partial "
                "results. Write the escape (backslash-x and two hex digits) "
                "instead of the byte; if the byte is deliberate, name the path "
                "with --allow-control-byte")
        elif cb is not None and cb.inherited and not cb.added:
            print(f"  {p}: already carries {cb.inherited} raw control byte(s) at "
                  "HEAD; this commit adds none (named, not refused)")
        # F46 / CL-1009: six register Status cells of 2026-11-29 broke the
        # register's own schema test and landed through this route unread
        if p == RS.REGISTER_PATH and not estate:
            reasons += RS.regressions(head_txt, new_txt,
                                      allow=allow_register_schema or ())
        if bc.eol_lines and p not in allow_eol:
            reasons.append(
                f"{p}: re-terminates {bc.eol_lines:,} line(s) whose text it keeps "
                f"({bc.describe()}), e.g. {bc.example} — line counts fold CRLF to LF "
                "and cannot show this. Build the blob from HEAD's own bytes "
                f"(`git cat-file blob HEAD:{p}`) plus your lines, never through a "
                "line-ending filter; if the rewrite is deliberate, name the path "
                "with --allow-eol-rewrite")
        if base_sha is not None and base_sha != expected:
            lost = lost_lines(show(repo, base_sha, p), head_txt, new_txt)
            if lost:
                reasons.append(f"{p}: would REVERT {len(lost)} line(s) a commit "
                               f"since your base added, e.g. {lost[0][:70]!r}")
        if new_txt is not None and head_txt is not None:
            mt = os.path.getmtime(full) if source == "worktree" else None
            hits, truncated = CG.revert_evidence(repo, expected, p, head_txt, new_txt,
                                                 mtime=mt, allow=allow_revert or ())
            if source == "worktree":          # CL-309: the record is about the tree
                hits += [u for u in CG.unsynced_hits(repo, p, new_txt, allow=allow_revert or (),
                                                     head_txt=head_txt)
                         if u.commit not in {h.commit for h in hits}]
            reasons += [h.describe() + " — if deliberate, name it with "
                        f"--allow-revert {h.commit[:9]}" for h in hits]
            if truncated:
                print(f"  {p}: more than {CG.MAX_HUNKS} changed hunks; only the "
                      "first were read for reverts")
        # F232 / CL-874: the count goes through CL-755's trimmed `align`. The
        # untrimmed diff took 55 s of a ledger addendum's 59 s plan (104k lines),
        # inside the landing turn every other landing waits on
        _eq, r_, a = align((head_txt or "").splitlines(), (new_txt or "").splitlines())
        touched, new = None, set()
        if p.endswith(".py") and new_txt is not None:
            try:
                touched, new = FCL.touched_symbols(head_txt or "", new_txt)
            except SyntaxError:
                touched = None
        reasons += FCL.check_commit(st, session, p, touched, new)
        out.append(PathPlan(p, source, sha, mode_at(repo, expected, p) or "100644",
                            a, r_, sorted(touched) if touched is not None else None,
                            sorted(new), head_txt, new_txt, bc))
    if main is not None:
        # CL-1069: a path rebuilt on the working line's own head changed nothing the line did
        reasons += worktree_landing_reasons(repo, expected, [pp.path for pp in out
                                                             if path_bases.get(pp.path) != expected])
    if not out and not reasons:
        reasons.append("nothing to commit: every path equals HEAD")
    return Plan(branch, expected, out, reasons)


# ---------------------------------------------------------------------------
# F119 / CL-429 — landing FROM a worktree (ARCH-06 §28.F(ii) v1.7, addendum 932)
# ---------------------------------------------------------------------------
WORKTREE_CLAUSE = "ARCH-06 §28.F(ii) (v1.7, ledger addendum 932)"


def working_tree_main(repo: str):
    """The main working tree when `repo` is a LINKED worktree, else None."""
    from adaptive_apex.governance import live_root as _LR
    return _LR.main_tree_of(repo)


def _sessions_of(repo: str, rng: str, path: str) -> List[str]:
    out = git(repo, "log", "--format=%(trailers:key=Commit-Session,valueonly,separator=%x2C)",
              rng, "--", path, check=False).stdout
    names = sorted({s.strip() for line in out.splitlines() for s in line.split(",") if s.strip()})
    return names or ["a commit with no Commit-Session trailer"]


def worktree_landing_reasons(repo: str, expected: str, paths: List[str]) -> List[str]:
    """28.F(ii): "a landing that conflicts textually with the working head,
    which is refused and names the peer". Measured (research note part 4):
    git refuses to fast-forward a tree over ANY uncommitted change to a path
    the target changes, so the rule is the same here, and stricter than a
    textual conflict: a landed path the working line changed since the tree's
    own HEAD is refused, naming every session that changed it (from the
    commits' `Commit-Session` trailers), until `tools/worktree.py sync`
    brings the tree up. A tree whose branch carries commits of its own (made
    past the route) is refused outright: nothing it lands could be read
    against one base."""
    wt_head = rev(repo, "HEAD")
    if git(repo, "merge-base", "--is-ancestor", wt_head, expected, check=False).returncode != 0:
        return [f"REFUSED under {WORKTREE_CLAUSE}: this tree's HEAD {wt_head[:9]} is not on the working "
                f"line {expected[:9]} — its branch carries commits of its own; a session lands only "
                "through the route, so read them, move them onto the working line by the route, and "
                "re-create the tree"]
    out = []
    if wt_head == expected:
        return out
    for p in paths:
        if show(repo, wt_head, p) != show(repo, expected, p):
            who = _sessions_of(repo, f"{wt_head}..{expected}", p)
            out.append(f"REFUSED under {WORKTREE_CLAUSE}: {p} changed on the working line since this "
                       f"tree's base {wt_head[:9]}, by {', '.join(who)} — talk to them, then bring the "
                       "tree up with `tools/worktree.py sync` and land again")
    return out


def after_worktree_landing(repo: str, main, paths: List[str], new: str,
                           texts: Dict[str, tuple]) -> List[str]:
    """After a landing from a worktree: stage exactly the landed paths in
    the worktree and fast-forward it to the new commit (measured: git refuses
    the fast-forward over the same bytes UNSTAGED, and allows it staged,
    keeping every other uncommitted edit), then merge the landed paths
    forward into the SHARED tree's working copy, which the landing moved
    under it. Returns lines to print; never raises — the commit has landed."""
    from adaptive_apex.governance import commit_guard as CG
    lines = []
    r = git(repo, "add", "--", *paths, check=False)
    r2 = git(repo, "merge", "--ff-only", new, check=False) if r.returncode == 0 else r
    lines.append(f"  this tree: {'fast-forwarded to ' + new[:9] if r2.returncode == 0 else 'NOT fast-forwarded: ' + (r2.stderr or r2.stdout).strip()[:200]}")
    for p in paths:
        head_txt, text = texts.get(p, (None, None))
        state, detail = bring_shared_path(str(main), p, new, (head_txt, text))
        lines.append(f"  shared tree {p}: {state}{' - ' + detail if detail else ''}")
        # F119 / CL-737 D4: a merge-forward that did not land records what the
        # shared copy lacks, keyed to the SHARED tree, as the in-tree path does
        if state in _SYNC_NOT_LANDED and text is not None:
            try:
                n = CG.record_lacking(str(main), p, new, head_txt, text)
            except Exception as exc:                  # noqa: BLE001 - never raises: the commit landed
                lines.append(f"    NOT recorded ({exc!r})")
            else:
                if n:
                    lines.append(f"    recorded: {n} committed line(s) the shared copy lacks; "
                                 "a working-tree commit there dropping one is refused")
    err = sync_index(str(main), paths)
    if err:
        lines.append(f"  the shared tree's index was NOT re-synced ({err})")
    return lines


def _checkout_bytes(main: str, rev_path: str) -> Optional[bytes]:
    """The bytes git itself would check out for `rev:path` in `main` (its eol and
    smudge filters applied), or None when the object does not exist."""
    r = git(main, "cat-file", "--filters", rev_path, check=False, text=False)
    return r.stdout if r.returncode == 0 else None


def bring_shared_path(main: str, path: str, new: str, texts: tuple) -> Tuple[str, str]:
    """F140 / CL-598: bring ONE landed path into the shared tree's working copy.

    A landing from a worktree moves the branch the shared tree has checked out,
    and `sync_index` then points the shared index at the new commit. Before this,
    only a MODIFIED path was merged forward: a path the commit CREATED came back
    ABSENT (`commit_guard.sync_worktree` has nothing to merge into), so the shared
    tree read it as an unstaged deletion, and one `git add -A` there would have
    deleted it from the working line. Measured 2026-11-09: 23 committed files were
    missing from the shared tree that way.

      CREATED   the commit added the path and the shared tree has no file there:
                git's own checkout bytes are written, exclusively
      CURRENT   the shared copy already equals the commit
      PRESENT   the commit added the path and the shared tree already holds
                OTHER bytes there: left as it is, never overwritten
      REMOVED   the commit deleted the path and the shared copy is byte-identical
                to what the commit deleted: removed, so nothing is lost
      KEPT      the commit deleted the path and the shared copy differs from it:
                left as it is (now untracked), so no one's uncommitted edit is lost
      otherwise `commit_guard.sync_worktree`'s state for a modified path."""
    from adaptive_apex.governance import commit_guard as CG
    head_txt, text = texts
    full = os.path.join(main, path)
    after = _checkout_bytes(main, f"{new}:{path}")
    before = _checkout_bytes(main, f"{new}^:{path}")
    present = os.path.isfile(full)
    if after is not None and before is None:
        if not present:
            os.makedirs(os.path.dirname(full) or ".", exist_ok=True)
            try:
                fd = os.open(full, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0))
            except FileExistsError:
                return "PRESENT", "a file appeared while landing; left as it is"
            with os.fdopen(fd, "wb") as fh:
                fh.write(after)
            return "CREATED", ""
        with open(full, "rb") as fh:
            have = fh.read()
        if have == after:
            return "CURRENT", ""
        return "PRESENT", "the shared tree holds other bytes at this new path; left as it is"
    if after is None and before is not None:
        if not present:
            return "CURRENT", ""
        with open(full, "rb") as fh:
            have = fh.read()
        if have == before:
            os.remove(full)
            return "REMOVED", ""
        return "KEPT", "the shared copy differs from what the commit deleted; left as it is (untracked)"
    if text is None:
        return "SKIPPED", "no text to merge (binary or untracked source)"
    res = CG.sync_worktree(main, path, head_txt, text, committed_raw=after,   # CL-820
                           history=(main, f"{new}^"))                        # CL-737 D1
    return res.state, res.detail


#: F119 / CL-737 D4: `sync_worktree` states that left the shared copy without
#: the commit (CREATED/PRESENT/REMOVED/KEPT/SKIPPED are `bring_shared_path`'s
#: own and carry no merge to record).
_SYNC_NOT_LANDED = ("CONFLICT", "UNVERIFIED", "RACED", "LOCKED", "UNREADABLE")


def land(repo: str, p: Plan, message: str, session: Optional[str] = None) -> str:
    """Commit the plan and CAS the branch. Returns the new commit sha. With
    `session`, the commit carries `Commit-Session` (CL-350)."""
    if p.reasons:
        raise Refused("; ".join(p.reasons))
    hooks = hooks_present(repo)
    tmp = tempfile.mkdtemp(prefix="safe_commit_")
    try:
        env = {"GIT_INDEX_FILE": os.path.join(tmp, "index")}
        git(repo, "read-tree", p.expected, env=env)
        for pp in p.paths:
            if pp.blob is None:
                git(repo, "update-index", "--force-remove", "--", pp.path, env=env)
            else:
                git(repo, "update-index", "--add", "--cacheinfo",
                    f"{pp.mode},{pp.blob},{pp.path}", env=env)
        msg = os.path.join(tmp, "MSG")
        with open(msg, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(with_route_trailer(with_observed_trailer(with_session_trailer(message, session),
                                                              observed_trailer(session))))
        # `git hook run` executes a hook the way `git commit` would (on
        # Windows, through git's own shell), with the PRIVATE index in env.
        if "pre-commit" in hooks:
            r = git(repo, "hook", "run", "pre-commit", env=env, check=False)
            if r.returncode != 0:
                raise Refused(f"the pre-commit hook refused: {r.stderr.strip()}")
        if "commit-msg" in hooks:
            r = git(repo, "hook", "run", "commit-msg", "--", msg, env=env,
                    check=False)
            if r.returncode != 0:
                raise Refused(f"the commit-msg hook refused: {r.stderr.strip()}")
        tree = git(repo, "write-tree", env=env).stdout.strip()
        if tree == git(repo, "rev-parse", p.expected + "^{tree}").stdout.strip():
            raise Refused("nothing to commit: the tree equals HEAD's")
        sign = []
        if git(repo, "config", "--bool", "commit.gpgsign",
               check=False).stdout.strip() == "true":
            sign = ["-S"]
        new = git(repo, "commit-tree", tree, "-p", p.expected, *sign,
                  "-F", msg).stdout.strip()
        subject = message.splitlines()[0][:72] if message else ""
        r = git(repo, "update-ref", "-m", f"safe_commit: {subject}", p.branch,
                new, p.expected, check=False)
        if r.returncode != 0:
            raise Refused(f"{p.branch} MOVED since {p.expected[:9]} — nothing "
                          f"landed (commit {new[:9]} is unreferenced); re-run "
                          "on the new HEAD")
        if "post-commit" in hooks:
            git(repo, "hook", "run", "post-commit", check=False)
        return new
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def sync_index(repo: str, paths: List[str]) -> Optional[str]:
    """Point the SHARED index at the new HEAD for these paths only. Returns an
    error string when it could not (the commit has landed regardless)."""
    r = git(repo, "reset", "-q", "--", *paths, check=False)
    if r.returncode not in (0, 1):
        return (r.stderr or "").strip() or f"git reset exited {r.returncode}"
    return None


def changes_since(repo: str, path: str, since: Optional[str],
                  upto: Optional[str] = None) -> dict:
    """BUILD-START RE-VERIFY for one surface file, WHOLE — never scoped to the
    declared functions (the break test's I3 plant: a scoped re-verify lets
    stale research reach a build uncaught). What committed changes landed on
    `path` since `since` (the HEAD the research measured), which top-level
    names they touched, and which names the working tree touches beyond HEAD
    (a peer's uncommitted edit, or your own).

    `upto` (CL-836): the commit the COMMITTED changes are read up to, the live
    head for a tree behind it; a behind tree's own HEAD reports a peer's landed
    change as no change. The uncommitted names are still read against the
    tree's own HEAD, which is what its working files differ from."""
    head = rev(repo, "HEAD")
    head_txt = show(repo, head, path)
    end = rev(repo, upto) if upto else head
    end_txt = show(repo, end, path) if end != head else head_txt
    out = {"path": path, "commits": [], "committed": None, "uncommitted": None}
    if since:
        log = git(repo, "log", "--format=%h %s", f"{since}..{end}", "--",
                  path).stdout.strip()
        out["commits"] = [ln for ln in log.splitlines() if ln]
        old = show(repo, rev(repo, since), path)
        if old != end_txt:
            try:
                out["committed"] = sorted(FCL.touched_symbols(old or "",
                                                              end_txt or "")[0]) \
                    if path.endswith(".py") else ["(whole file)"]
            except SyntaxError:
                out["committed"] = ["(unparseable)"]
        else:
            out["committed"] = []
    full = os.path.join(repo, path)
    if os.path.isfile(full):
        with open(full, encoding="utf-8", errors="replace") as fh:
            wt = fh.read().replace("\r\n", "\n")
        if wt != (head_txt or ""):
            try:
                out["uncommitted"] = sorted(FCL.touched_symbols(
                    head_txt or "", wt)[0]) if path.endswith(".py") \
                    else ["(whole file)"]
            except SyntaxError:
                out["uncommitted"] = ["(unparseable)"]
        else:
            out["uncommitted"] = []
    return out
