"""The QUALIFYING CASES for a judgement role, drawn from the estate's own fixed-fault history
(F149 / CL-616, the amended ruling under ledger addendum 1122, 541c3144).

THE RULING. A judgement role qualifies on about 30 cases drawn from the fixed-fault history, each run ONCE
at the commit before its fix, and a model holds the role only when the lower end of its Wilson 95% interval
clears a bar that Hussain sets from the measured result. Repeating the same few cases is not the
qualification (research/R-CLAUDE-CODE-FEATURES-2026-11-10.md section 12: Miller 2024, Brown, Cai and
DasGupta 2001).

A CASE is a register row that is FIXED, BUILT or DONE, carries its fix commit in its Status cell and names a
module in its Where cell, AND whose fix commit actually changed that module (measured 2026-11-10: 95 rows
qualify on the text, git knows 93 of the commits, 85 of those touch the named module). The answer is the set
of non-test Python files the fix commit changed, less the register's own bookkeeping.

BLINDNESS. The reader must not be able to read the answer. Measured with `git grep` at each fix's parent,
2026-11-10: the case's own id is already in MILESTONE_LEDGER.md for 44 of the 85, in research/ for 65 (a
pre-registration note carries the diagnosis before the fix lands), and in ordinary code for 7. So:
  * the reader's tree is a `git archive` of the PARENT (no .git, so no later commit), with `STRIP` removed:
    the ledger, research/, artifacts/, tests/, every Markdown file, the cluster table, the fault-class
    table and the disposition table. tests/ goes because FIX_DRILL step 12 writes the RED plant BEFORE the
    fix: measured 2026-11-10, every one of the 35 cases whose id survived the first strip set survived it
    in tests/, 29 of them only there;
  * a case whose id still appears in what remains is EXCLUDED, never redacted (redacting code would change
    what the reader is judging);
  * the pack is the row's "today" cell with every backticked span and path removed, and a case whose pack
    still names one of its answer files' stems is EXCLUDED.

THE DRAW is stratified by fault class: proportional, with every class holding two or more eligible cases
given at least one, largest remainder, then a seeded draw inside each class. The seed is recorded.

Pure apart from the injected `git` callable; no clock.
"""
from __future__ import annotations

import math
import random
import re
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

#: Removed from the reader's tree (a path, or a directory prefix ending in "/"). Every ".md" file is
#: removed as well (`strip_this`).
STRIP: Tuple[str, ...] = (
    "MILESTONE_LEDGER.md", "STRATEGY_HISTORY.md", "research/", "artifacts/", ".claude/", "tests/",
    "tools/fold_clusters.py", "tools/fold_pending/", "adaptive_apex/health/benchmark.py",
    "adaptive_apex/governance/id_registry.py",
)
#: Files a fix commit changes that are the register's bookkeeping, never the fix itself.
BOOKKEEPING = frozenset({"adaptive_apex/governance/id_registry.py", "adaptive_apex/health/benchmark.py",
                         "tools/fold_clusters.py"})
DONE_WORDS = re.compile(r"(FIXED|BUILT|DONE)\b")   # FOLDED_DONE counts: no leading boundary
_SHA = re.compile(r"\b[0-9a-f]{8,40}\b")
_MODULE = re.compile(r"`((?:adaptive_apex|scripts|tools)/[\w/]+\.py)")
_ROW = re.compile(r"^\| \*\*(CL-\d+)\*\* \|")
#: Wilson's z for a two-sided 95% interval.
Z95 = 1.959963984540054

Git = Callable[[Sequence[str]], Tuple[int, str]]


def strip_this(path: str) -> bool:
    p = path.replace("\\", "/")
    return p.endswith(".md") or any(p == s or (s.endswith("/") and p.startswith(s)) for s in STRIP)


def wilson_lower(k: int, n: int, z: float = Z95) -> float:
    """The lower end of the Wilson score interval for k successes in n (Brown, Cai and DasGupta 2001)."""
    if n <= 0:
        return 0.0
    p = k / n
    den = 1 + z * z / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (centre - half) / den)


def redact(text: str) -> str:
    """The pack text with every backticked span and path-like token removed."""
    t = re.sub(r"`[^`]*`", "[..]", text or "")
    t = re.sub(r"\b[\w.-]+/[\w./-]+\b", "[..]", t)
    t = re.sub(r"\b[\w-]+\.(?:py|json|jsonl|yaml|md|csv)\b", "[..]", t)
    return re.sub(r"\*\*|\s+", " ", t).strip()


@dataclass(frozen=True)
class Candidate:
    cl: str
    klass: str
    fix_commit: str
    where_module: str
    today: str


@dataclass(frozen=True)
class HistoryCase:
    cl: str
    klass: str
    fix_commit: str
    parent: str
    where_module: str
    loci: Tuple[str, ...]
    pack: str
    leaks: Tuple[str, ...] = ()
    eligible: bool = False
    why: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


def candidates(register_text: str, fault_class: Dict[str, str]) -> List[Candidate]:
    out = []
    for line in (register_text or "").splitlines():
        m = _ROW.match(line)
        if not m:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if len(cells) < 4:
            continue
        status = cells[-1]
        if not DONE_WORDS.search(status):
            continue
        sha = _SHA.search(status)
        mod = _MODULE.search(cells[2])
        if not (sha and mod):
            continue
        out.append(Candidate(m.group(1), fault_class.get(m.group(1), "?"), sha.group(0), mod.group(1), cells[3]))
    return out


def resolve(c: Candidate, git: Git) -> Optional[HistoryCase]:
    """The case, with its blindness checked; None when git does not know the fix commit."""
    rc, files = git(["show", "--name-only", "--format=", c.fix_commit])
    if rc != 0:
        return None
    changed = [f.strip().replace("\\", "/") for f in files.splitlines() if f.strip()]
    rc, parent = git(["rev-parse", c.fix_commit + "^"])
    if rc != 0:
        return None
    parent = parent.strip()
    loci = tuple(sorted(f for f in changed if f.endswith(".py") and not f.startswith("tests/")
                        and f not in BOOKKEEPING))
    pack = redact(c.today)
    base = dict(cl=c.cl, klass=c.klass, fix_commit=c.fix_commit, parent=parent,
                where_module=c.where_module, loci=loci, pack=pack)
    if c.where_module not in changed:
        return HistoryCase(**base, why="the fix commit does not change the named module")
    if not loci:
        return HistoryCase(**base, why="the fix changes no non-test Python file")
    rc, hits = git(["grep", "-l", "-w", c.cl, parent, "--", "."])
    leaks = tuple(sorted(h.split(":", 1)[1] for h in hits.splitlines() if ":" in h
                         and not strip_this(h.split(":", 1)[1])))
    if leaks:
        return HistoryCase(**base, leaks=leaks, why="the id survives in the reader's tree")
    low = pack.lower()
    stems = [s for s in (l.rsplit("/", 1)[-1][:-3].lower() for l in loci) if len(s) > 3 and s in low]
    if stems:
        return HistoryCase(**base, leaks=tuple(stems), why="the pack names an answer file's stem")
    if len(pack) < 40:
        return HistoryCase(**base, why="the pack is too thin to read once redacted")
    return HistoryCase(**base, eligible=True)


def draw(cases: Sequence[HistoryCase], n: int, seed: int) -> List[HistoryCase]:
    """A stratified draw of `n` eligible cases: proportional by class, at least one for every class holding
    two or more, largest remainder, then a seeded draw inside each class (sorted first, so the draw depends
    only on the seed and the pool)."""
    pool: Dict[str, List[HistoryCase]] = {}
    for c in sorted((c for c in cases if c.eligible), key=lambda c: c.cl):
        pool.setdefault(c.klass, []).append(c)
    total = sum(len(v) for v in pool.values())
    n = min(n, total)
    if n <= 0:
        return []
    quota = {k: (1 if len(v) >= 2 else 0) for k, v in pool.items()}
    left = n - sum(quota.values())
    if left < 0:
        raise ValueError(f"{n} cases cannot cover the {sum(quota.values())} classes that hold two or more")
    want = {k: len(v) / total * n for k, v in pool.items()}
    extra = {k: max(0.0, want[k] - quota[k]) for k in pool}
    base = {k: min(int(math.floor(extra[k])), len(pool[k]) - quota[k]) for k in pool}
    for k in pool:
        quota[k] += base[k]
    left = n - sum(quota.values())
    order = sorted(pool, key=lambda k: (-(extra[k] - base[k]), k))
    while left > 0:
        moved = False
        for k in order:
            if left and quota[k] < len(pool[k]):
                quota[k] += 1
                left -= 1
                moved = True
        if not moved:
            break
    rng = random.Random(seed)
    out: List[HistoryCase] = []
    for k in sorted(pool):
        out += rng.sample(pool[k], quota[k])
    return sorted(out, key=lambda c: c.cl)


# ------------------------------------------------------------------ the reviewer's cases: SZZ (CL-616)
#
# CL-616 RULED by Hussain, "a" (ledger note under addendum 1125, 0036a0c2): the reviewer's qualification
# cases come from SZZ (Sliwerski, Zimmermann and Zeller 2005, "When do changes induce fixes?", MSR): the
# lines a fix REMOVES or changes are blamed at the fix's parent, and the commits that wrote them are the
# candidate fault-introducing changes. Three conditions, as ruled:
#   * code-removing fixes only. A fix that only ADDS lines has nothing to blame (measured in the break-test
#     the ruling rests on: 0 of 1 recovered for an append-only fix), so it yields no case and says so;
#   * a bulk-commit filter. A candidate that changed more than `BULK_FILES` files is a sync, a re-render
#     or a WIP dump, not a change a reviewer is shown (the break-test's one wrong top candidate was one);
#   * every case with more than one candidate is HAND-CHECKED before it enters the set. `reviewer_set`
#     admits a multi-candidate case only through a recorded hand-check naming the commit, never by rank.
# The reviewer stays ADVISORY ONLY until a model qualifies; its qualification spend is Hussain's own ask.

#: A candidate that changed MORE than this many files is bulk. DERIVED FROM DATA: Tukey's far-out fence,
#: Q3 + 3 x IQR, over the files changed by every non-merge commit reachable from 67207523 (2,297 commits,
#: measured 2026-11-11: Q1 1, median 2, Q3 5, p95 18, p99 69, max 2,424), so 5 + 3 x 4 = 17.
BULK_FILES = 17

#: A removed line that carries no word, or is only an import, is not blamed: it survives any rewrite of the
#: work around it, so its author is not the change that introduced a fault. The same rule as
#: `done_index._TRIVIAL` (B-SZZ's measured false-survive mode), held equal by a test.
_TRIVIAL_LINE = re.compile(r"^\s*(?:$|[^\w]*$|import\s|from\s+\S+\s+import\s)")
_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@")
_FULL_SHA = re.compile(r"^[0-9a-f]{40}$")


@dataclass(frozen=True)
class ReviewerCase:
    """One fixed fault read for the reviewer: the candidates SZZ blames, and whether the case can enter."""
    cl: str
    klass: str
    fix_commit: str
    parent: str
    removed: Tuple[Tuple[str, int], ...] = ()          # (file at the parent, substantive lines removed)
    candidates: Tuple[Tuple[str, int], ...] = ()       # (commit, blamed lines), most lines first
    bulk: Tuple[Tuple[str, int], ...] = ()             # (commit, files it changed), dropped as bulk
    status: str = ""                                   # NO_REMOVAL / NONE / SINGLE / HAND_CHECK
    why: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


def removed_lines(fix_commit: str, loci: Sequence[str], git: Git) -> Dict[str, List[int]]:
    """Parent-side line numbers of the SUBSTANTIVE lines the fix removed or changed in `loci`, by the file's
    path at the parent. Whitespace-only changes are ignored (`-w`), and a file the fix created removes
    nothing."""
    if not loci:
        return {}
    rc, out = git(["show", "-U0", "-w", "--no-color", "--format=", fix_commit, "--", *loci])
    if rc != 0:
        return {}
    found: Dict[str, List[int]] = {}
    path: Optional[str] = None
    line_no = 0
    for row in out.splitlines():
        if row.startswith("--- "):
            src = row[4:].strip()
            path = None if src == "/dev/null" else (src[2:] if src.startswith("a/") else src)
            continue
        if row.startswith("+++ "):
            continue
        m = _HUNK.match(row)
        if m:
            line_no = int(m.group(1))
            continue
        if path and row.startswith("-"):
            if not _TRIVIAL_LINE.match(row[1:]):
                found.setdefault(path, []).append(line_no)
            line_no += 1
    return {k: v for k, v in found.items() if v}


def _blame(parent: str, path: str, lines: Sequence[int], git: Git) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    args = ["blame", "-w", "-M", "--porcelain"]
    for n in lines:
        args += ["-L", f"{n},{n}"]
    rc, out = git(args + [parent, "--", path])
    if rc != 0:
        return counts
    # Porcelain prints one header per blamed line: four fields for the first line of a group, three for
    # the rest, so every header is one line.
    for row in out.splitlines():
        parts = row.split(" ")
        if not row.startswith("\t") and _FULL_SHA.match(parts[0]) and len(parts) in (3, 4):
            counts[parts[0]] = counts.get(parts[0], 0) + 1
    return counts


def szz(case: HistoryCase, git: Git) -> ReviewerCase:
    """The SZZ reading of one resolved history case (`resolve`'s output, eligible or not: the reviewer
    reads the INTRODUCING change, not the tree before the fix, so the blind reader's exclusions do not
    apply here)."""
    base = dict(cl=case.cl, klass=case.klass, fix_commit=case.fix_commit, parent=case.parent)
    removed = removed_lines(case.fix_commit, case.loci, git)
    if not removed:
        return ReviewerCase(**base, status="NO_REMOVAL",
                            why="the fix removes no substantive line, so SZZ has nothing to blame")
    blamed: Dict[str, int] = {}
    for path, lines in sorted(removed.items()):
        for sha, n in _blame(case.parent, path, lines, git).items():
            blamed[sha] = blamed.get(sha, 0) + n
    kept, bulk = [], []
    for sha, n in blamed.items():
        rc, files = git(["show", "--name-only", "--format=", sha])
        size = len([f for f in files.splitlines() if f.strip()]) if rc == 0 else 0
        if size > BULK_FILES:
            bulk.append((sha, size))
        else:
            kept.append((sha, n))
    kept.sort(key=lambda t: (-t[1], t[0]))
    bulk.sort(key=lambda t: (-t[1], t[0]))
    base.update(removed=tuple(sorted((p, len(v)) for p, v in removed.items())),
                candidates=tuple(kept), bulk=tuple(bulk))
    if not kept:
        return ReviewerCase(**base, status="NONE",
                            why="every blamed commit is bulk" if bulk else "no removed line could be blamed")
    if len(kept) == 1 and not bulk:
        return ReviewerCase(**base, status="SINGLE")
    # More than one commit was BLAMED, so the case is multi-candidate even when the bulk filter left one:
    # measured 2026-11-11, four cases (CL-421, CL-424, CL-461, CL-584) kept a single small commit only
    # because a larger one was dropped, and nothing shows the small one is the cause. The filter ranks;
    # it never decides.
    return ReviewerCase(**base, status="HAND_CHECK",
                        why=f"{len(kept)} candidate(s) kept and {len(bulk)} dropped as bulk: a person names "
                            "the introducing commit before it enters")


def reviewer_set(cases: Sequence[ReviewerCase],
                 hand_checks: Dict[str, Optional[str]]) -> List[Tuple[str, Tuple[str, ...]]]:
    """(introducing commit, the fault ids it introduced) for every commit that may enter the reviewer's
    qualification set, one entry per COMMIT: several faults often share one fix and so one introducer, and
    counting the same diff twice would count one trial as two.

    A SINGLE case enters with its one candidate. A HAND_CHECK case enters ONLY through `hand_checks`, whose
    value is the commit a person named (it must be one of the case's candidates) or None for a case the
    person rejected; an unchecked HAND_CHECK case never enters, whatever its ranking. A hand-check naming a
    commit that is not a candidate raises: it is a different case, not this one."""
    out: List[Tuple[str, str]] = []
    for c in sorted(cases, key=lambda c: c.cl):
        if c.status == "SINGLE":
            out.append((c.cl, c.candidates[0][0]))
        elif c.status == "HAND_CHECK" and c.cl in hand_checks:
            chosen = hand_checks[c.cl]
            if chosen is None:
                continue
            shas = [s for s, _ in c.candidates]
            hits = [s for s in shas if s.startswith(chosen)]
            if len(hits) != 1:
                raise ValueError(f"{c.cl}: the hand-check names {chosen}, which is not exactly one of its "
                                 f"candidates {shas}")
            out.append((c.cl, hits[0]))
    merged: Dict[str, List[str]] = {}
    for cl, sha in out:
        merged.setdefault(sha, []).append(cl)
    return sorted((sha, tuple(cls)) for sha, cls in merged.items())


# ------------------------------------------------------------------ robust SZZ (CL-616, the spot-check ruling)
#
# CL-616 RULED by Hussain (dated note under addendum 1162): the seed-616 spot-check held 3 of 4 named introducers
# and failed CL-403. Blame was right (6763ef7b wrote the removed lines), but the bulk filter moved it out of the
# ranked list, and a commit whose own message defers the fault ("pending CL-403") ranked in its place. "use proper
# research, simulation and break testing to create a robust SZZ". research/R-CL616-robust-szz.md section 6 is the
# method. `szz` above stays as built, as the comparison arm of the gate.

#: Walk-past depth: how many cosmetic, late or deferring commits one line may be followed through. A priori:
#: the simulation's deepest chain is 1, and 5 bounds a pathological history without cutting a real one short.
WALK_DEPTH = 5
_DEFER_WORD = re.compile(r"\b(pending|defer\w*|kept|keep\w*|deliberately|until)\b", re.I)
_COMMENT_TAIL = re.compile(r"\s+#.*$")


def normal_form(line: str) -> str:
    """A line with whitespace and a trailing comment removed, and quote characters made one kind."""
    t = _COMMENT_TAIL.sub("", line or "")
    return re.sub(r"\s+", "", t).replace("'", '"')


def cosmetic_pair(old: str, new: str) -> bool:
    """Whether replacing `old` by `new` is cosmetic: equal normal forms, and a quote change only where neither
    line holds both kinds of quote (swapping quotes in a line holding both changes what the string says: the
    near-miss kind, research section 5, pre-mortem 2)."""
    if normal_form(old) != normal_form(new):
        return False
    def code(s):
        return _COMMENT_TAIL.sub("", s or "")
    if code(old).replace(" ", "") == code(new).replace(" ", ""):
        return True                                    # whitespace or a comment only
    return not any("'" in code(x) and '"' in code(x) for x in (old, new))


def removed_texts(fix_commit: str, loci: Sequence[str], git: Git) -> Dict[str, List[Tuple[int, str]]]:
    """`removed_lines` with each line's text: (parent-side line number, text) per file."""
    if not loci:
        return {}
    rc, out = git(["show", "-U0", "-w", "--no-color", "--format=", fix_commit, "--", *loci])
    if rc != 0:
        return {}
    found: Dict[str, List[Tuple[int, str]]] = {}
    path, line_no = None, 0
    for row in out.splitlines():
        if row.startswith("--- "):
            src = row[4:].strip()
            path = None if src == "/dev/null" else (src[2:] if src.startswith("a/") else src)
            continue
        if row.startswith("+++ "):
            continue
        m = _HUNK.match(row)
        if m:
            line_no = int(m.group(1))
            continue
        if path and row.startswith("-"):
            if not _TRIVIAL_LINE.match(row[1:]):
                found.setdefault(path, []).append((line_no, row[1:]))
            line_no += 1
    return {k: v for k, v in found.items() if v}


#: Lines of context blamed on each side of a removed line. git's copy and move detection judges a CHUNK, and
#: needs at least 40 alphanumeric characters for -C (its documented default): asked about one line, a short
#: line moved with its function is never followed (measured in the gate's MOVE kind). A priori: 5 lines on
#: each side covers a typical statement block; the answer kept is the asked line's alone.
BLAME_CONTEXT = 5


def _blame_lines(rev: str, path: str, lines: Sequence[int], git: Git,
                 copies: bool = True) -> List[Tuple[str, str, int, str]]:
    """(commit, path at that commit, line number there, text) per asked line. With `copies` (version 1) git's
    copy detection (-C -C) follows a line across files; version 2 blames within the file's own lineage (-M)
    and follows a cross-file MOVE explicitly (`_moved_from`), because -C cannot tell a move from a copy
    (research/R-CL616-szz-challenges.md section 1)."""
    rc, body = git(["show", f"{rev}:{path}"])
    if rc != 0:
        return []
    size = len(body.splitlines())
    want = set(lines)
    args = ["blame", "-w", "-M"] + (["-C", "-C"] if copies else []) + ["--line-porcelain"]
    for n in sorted(want):
        args += ["-L", f"{max(1, n - BLAME_CONTEXT)},{min(size, n + BLAME_CONTEXT)}"]
    rc, out = git(args + [rev, "--", path])
    if rc != 0:
        return []
    got, seen, cur = [], set(), None
    for row in out.splitlines():
        parts = row.split(" ")
        if not row.startswith("\t") and _FULL_SHA.match(parts[0]) and len(parts) in (3, 4):
            cur = {"sha": parts[0], "orig": int(parts[1]), "final": int(parts[2])}
        elif cur is not None and row.startswith("filename "):
            cur["path"] = row[len("filename "):]
        elif cur is not None and row.startswith("\t"):
            if cur["final"] in want and cur["final"] not in seen:
                seen.add(cur["final"])
                got.append((cur["sha"], cur.get("path", path), cur["orig"], row[1:]))
            cur = None
    return got


_HUNK2 = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def _replaced_line(sha: str, path: str, line: int, git: Git) -> Optional[Tuple[str, int, str]]:
    """The line commit `sha` REPLACED to write line `line` of `path`: (old path, old line number, old text),
    pairing the added and removed lines of one hunk by offset; None for a pure addition."""
    r = _replaced_in(sha, path, line, git, ["--", path])
    if r == "NEW_FILE":                                # created here, or renamed here: read the whole commit
        r = _replaced_in(sha, path, line, git, [])
    return None if r == "NEW_FILE" else r


def _replaced_in(sha: str, path: str, line: int, git: Git, spec: List[str]):
    rc, out = git(["show", "-U0", "-M", "--no-color", "--format=", sha, *spec])
    if rc != 0:
        return None
    old_path = new_path = None
    hunk = None

    def hit(h):
        if not h or h["new_path"] != path or not h["add"]:
            return None
        if not h["old_path"]:
            return ("ADD",) if h["n0"] <= line < h["n0"] + len(h["add"]) else None
        if not h["n0"] <= line < h["n0"] + len(h["add"]):
            return None
        if not h["rem"]:
            return ("ADD",)
        j = min(line - h["n0"], len(h["rem"]) - 1)
        return h["old_path"], h["o0"] + j, h["rem"][j]

    for row in out.splitlines():
        if row.startswith("diff --git"):
            r = hit(hunk)
            if r:
                return _resolved(hunk, r)
            hunk = None
            continue
        if row.startswith("--- "):
            src = row[4:].strip()
            old_path = None if src == "/dev/null" else (src[2:] if src.startswith("a/") else src)
            continue
        if row.startswith("+++ "):
            dst = row[4:].strip()
            new_path = None if dst == "/dev/null" else (dst[2:] if dst.startswith("b/") else dst)
            continue
        m = _HUNK2.match(row)
        if m:
            r = hit(hunk)
            if r:
                return _resolved(hunk, r)
            hunk = {"old_path": old_path, "new_path": new_path, "o0": int(m.group(1)), "n0": int(m.group(3)),
                    "add": [], "rem": []}
            continue
        if hunk is not None and row.startswith("+"):
            hunk["add"].append(row[1:])
        elif hunk is not None and row.startswith("-"):
            hunk["rem"].append(row[1:])
    r = hit(hunk)
    return _resolved(hunk, r) if r else None


def _resolved(hunk, r):
    """A hit in a hunk: the replaced line, None for a pure addition, or NEW_FILE when the file is new here."""
    if r == ("ADD",):
        return "NEW_FILE" if hunk["old_path"] is None else None
    return r


#: The method's version: 1 as built at dff0f91e; 2 adds lineage (L1), the refactoring rename (L2), evidence weight
#: (L3) and meta-changes (L4) (research/R-CL616-szz-challenges.md section 3).
ROBUST_VERSION = 2
#: L3: an automatic attribution needs at least this many removed lines blamed on its one candidate. A priori:
#: one line is the CL-245 shape (a path line, incidental to the mechanism); two is the smallest number that is
#: not one. The cost, cases held, is reported on the real record.
MIN_EVIDENCE_LINES = 2
#: L1: a move is certified by at least this many consecutive lines removed from one other file in the same order.
#: A priori: three lines is the smallest block that a one-line coincidence ("return y") cannot form on its own;
#: it replaces a length floor that the simulation showed rejects every short fault line (C2 at 2026-11-12).
MOVE_BLOCK = 3
_IDENT = re.compile(r"\b[A-Za-z_]\w*\b")
_KEYWORDS = frozenset("and as assert async await break class continue def del elif else except False finally for "
                      "from global if import in is lambda None nonlocal not or pass raise return True try while "
                      "with yield self".split())


def _diff_sides(sha: str, git: Git):
    """{path: (added [(new line, text)], removed [(old line, text)])} for one commit, in diff order."""
    rc, out = git(["show", "-U0", "--no-color", "--format=", sha])
    sides = {}
    if rc != 0:
        return sides
    old_path = new_path = None
    o = n = 0
    for row in out.splitlines():
        if row.startswith("--- "):
            src = row[4:].strip()
            old_path = None if src == "/dev/null" else (src[2:] if src.startswith("a/") else src)
            continue
        if row.startswith("+++ "):
            dst = row[4:].strip()
            new_path = None if dst == "/dev/null" else (dst[2:] if dst.startswith("b/") else dst)
            continue
        m = _HUNK2.match(row)
        if m:
            o, n = int(m.group(1)), int(m.group(3))
            continue
        if row.startswith("+") and new_path:
            sides.setdefault(new_path, ([], []))[0].append((n, row[1:]))
            n += 1
        elif row.startswith("-") and old_path:
            sides.setdefault(old_path, ([], []))[1].append((o, row[1:]))
            o += 1
    return sides


def _moved_from(sha: str, path: str, line: int, git: Git) -> Optional[Tuple[str, int, str, str]]:
    """L1: where commit `sha` brought line `line` of `path` in by MOVING it from another file in the same commit.
    A move is certified by a BLOCK: the line and its neighbours (at least `MOVE_BLOCK` consecutive lines, in
    normal form) were removed, in the same order, from exactly ONE other file of the commit. A copy (the source
    keeps its lines) or a genuine write has no such block. Returns (old path, old line, old text, "MOVE")."""
    sides = _diff_sides(sha, git)
    added = sides.get(path, ([], []))[0]
    idx = next((j for j, (num, _t) in enumerate(added) if num == line), None)
    if idx is None:
        return None
    nf = [normal_form(t) for _n, t in added]
    hits = []
    for other, (_a, removed) in sides.items():
        if other == path:
            continue
        rf = [normal_form(t) for _n, t in removed]
        for q, key in enumerate(rf):
            if key != nf[idx]:
                continue
            lo = 0
            while idx - lo - 1 >= 0 and q - lo - 1 >= 0 and nf[idx - lo - 1] == rf[q - lo - 1]:
                lo += 1
            hi = 0
            while idx + hi + 1 < len(nf) and q + hi + 1 < len(rf) and nf[idx + hi + 1] == rf[q + hi + 1]:
                hi += 1
            if lo + hi + 1 >= MOVE_BLOCK:
                hits.append((other, removed[q][0], removed[q][1], "MOVE"))
    return hits[0] if len(hits) == 1 else None


def renamed_pair(sha: str, prev, path: str, new: str, git: Git) -> bool:
    """L2: `new` replaced `prev`'s line by a consistent RENAME of identifiers (a refactoring, RA-SZZ): the same
    tokens apart from identifiers, each old name mapped to one new name, and every renamed old name GONE from the
    file after the commit while its new name was ABSENT before. A wrong-variable bug (`x` -> an existing `w`)
    fails the second test, because `w` already existed."""
    old = prev[2]
    so, sn = _IDENT.sub("@", old.strip()), _IDENT.sub("@", new.strip())
    if re.sub(r"\s+", "", so) != re.sub(r"\s+", "", sn):
        return False
    to, tn = _IDENT.findall(old), _IDENT.findall(new)
    if len(to) != len(tn):
        return False
    pairs = {}
    for a, b in zip(to, tn):
        if a in _KEYWORDS or b in _KEYWORDS:
            if a != b:
                return False
            continue
        if pairs.setdefault(a, b) != b:
            return False
    renamed = {a: b for a, b in pairs.items() if a != b}
    if not renamed:
        return False
    rc1, before = git(["show", f"{sha}^:{prev[0]}"])
    rc2, after = git(["show", f"{sha}:{path}"])
    if rc1 or rc2:
        return False

    def word(w, t):
        return re.search(rf"\b{re.escape(w)}\b", t) is not None
    return all(not word(a, after) and not word(b, before) for a, b in renamed.items())


def _is_merge(sha: str, git: Git, cache: dict) -> bool:
    key = ("parents", sha)
    if key not in cache:
        rc, out = git(["rev-list", "--parents", "-n", "1", sha])
        cache[key] = rc == 0 and len(out.split()) > 2
    return cache[key]


@dataclass(frozen=True)
class RobustCase:
    """One fixed fault read by the robust SZZ: every candidate with the evidence each rule read."""
    cl: str
    fix_commit: str
    parent: str
    status: str                       # NO_REMOVAL / NONE / SINGLE / BULK_BLOCKED / HAND_CHECK
    attributed: Optional[str] = None  # the commit, for SINGLE only
    candidates: Tuple[dict, ...] = ()  # ranked; each carries its rule readings
    excluded: Tuple[dict, ...] = ()    # LATE or DEFERRED commits walked past, with the reason
    walked: int = 0                    # cosmetic, late and deferring steps walked past
    why: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


def robust_reviewer_set(cases: Sequence[RobustCase], hand: Dict[str, Optional[str]]) -> Dict[str, dict]:
    """Re-derive the reviewer's cases from the robust readings (Hussain's ruling, dated note under 1162, step 5).
    `hand` is each prior hand-check: the commit a person named, None for a case they rejected, absent when
    never checked. One entry per case:
      ADMITTED  (how "auto") a SINGLE whose one candidate added the removed lines, and no prior hand-check
                rejected the case;
      ADMITTED  (how "hand_agrees") a HAND_CHECK or BULK_BLOCKED case whose prior hand-check named the robust
                top candidate, and that candidate added the removed lines;
      HELD      every other case with candidates: it needs a NEW hand-check, and the reason says why;
      OUT       NO_REMOVAL and NONE: nothing to attribute.
    A prior hand-check is never trusted against the robust reading: where they differ the case is HELD."""
    out: Dict[str, dict] = {}
    for c in cases:
        prior = hand.get(c.cl, "UNCHECKED") if c.cl in hand else "UNCHECKED"
        top = c.candidates[0] if c.candidates else None
        if c.status in ("NO_REMOVAL", "NONE"):
            out[c.cl] = {"state": "OUT", "why": c.why or c.status}
        elif c.status == "SINGLE":
            if prior is None:
                out[c.cl] = {"state": "HELD", "commit": c.attributed,
                             "why": "a prior hand-check rejected the case; the robust reading attributes it"}
            elif prior not in ("UNCHECKED",) and not c.attributed.startswith(prior):
                out[c.cl] = {"state": "HELD", "commit": c.attributed,
                             "why": f"the prior hand-check named {prior}; the robust reading names another"}
            else:
                out[c.cl] = {"state": "ADMITTED", "how": "auto", "commit": c.attributed}
        elif prior not in ("UNCHECKED", None) and top and top["sha"].startswith(prior) and top["line_match"]:
            out[c.cl] = {"state": "ADMITTED", "how": "hand_agrees", "commit": top["sha"], "status": c.status}
        else:
            why = ("never hand-checked" if prior == "UNCHECKED" else
                   "the prior hand-check rejected it" if prior is None else
                   f"the prior hand-check named {prior}, not the robust top candidate")
            out[c.cl] = {"state": "HELD", "commit": top["sha"] if top else None, "status": c.status,
                         "why": f"{c.status}: {why}"}
    return out


def _meta(sha: str, git: Git, cache: dict) -> dict:
    if sha not in cache:
        rc, out = git(["show", "-s", "--format=%cI%x00%B", sha])
        date, _, msg = (out.partition("\x00") if rc == 0 else ("", "", ""))
        rc, files = git(["show", "--name-only", "--format=", sha])
        n = len([f for f in files.splitlines() if f.strip()]) if rc == 0 else 0
        cache[sha] = {"date": date.strip(), "msg": msg, "files": n, "added": {}}
    return cache[sha]


def _added(sha: str, path: str, git: Git, cache: dict) -> set:
    """The normal forms of the lines `sha` added to `path` (lazily, per file: a 2,000-file commit's whole diff
    is never read)."""
    meta = _meta(sha, git, cache)
    if path not in meta["added"]:
        rc, diff = git(["show", "-w", "-M", "--no-color", "--format=", sha, "--", path])
        meta["added"][path] = {normal_form(r[1:]) for r in diff.splitlines()
                               if r.startswith("+") and not r.startswith("+++")}
    return meta["added"][path]


def _after(date: str, logged_at: Optional[str]) -> bool:
    if not logged_at or not date:
        return False
    from datetime import datetime
    try:
        return datetime.fromisoformat(date) > datetime.fromisoformat(logged_at)
    except ValueError:
        return False


def defers(msg: str, cl: str) -> bool:
    """Whether a commit message names fault `cl` beside a deferral word (it keeps the fault on purpose)."""
    named = re.search(rf"(?<![\w-]){re.escape(cl)}(?!\d)", msg or "")
    return bool(named) and bool(_DEFER_WORD.search(msg or ""))


def szz_robust(cl: str, fix_commit: str, loci: Sequence[str], git: Git, *, logged_at: Optional[str] = None,
               row_text: str = "", parent: Optional[str] = None, where: Sequence[str] = (),
               version: int = None) -> RobustCase:
    """The robust SZZ reading of one fixed fault (research/R-CL616-robust-szz.md section 6). Each removed line is
    blamed through moves; a commit that only re-touched it cosmetically, that came after the fault was logged, or
    that names the fault as deferred, is walked past to the line it replaced; a commit that WROTE the line and is
    excluded leaves the line with no author. A bulk commit is flagged and kept. An attribution is made only when
    the one remaining candidate (or a candidate the fault row names) added every removed line blamed on it."""
    version = ROBUST_VERSION if version is None else version
    if parent is None:
        rc, out = git(["rev-parse", fix_commit + "^"])
        parent = out.strip() if rc == 0 else ""
    # AMENDMENT A2 (research section 8, found by the real-data break test): blame only what the fix removed IN
    # the modules the fault row names. A fix also edits its callers and tests; their removed lines are not the
    # fault's own code (CL-560: the fault is in release_gates, the fix's removed lines are test_select's).
    on_locus = [x for x in loci if x in set(where)] if where else list(loci)
    removed = removed_texts(fix_commit, on_locus, git)
    if not removed:
        return RobustCase(cl, fix_commit, parent, "NO_REMOVAL",
                          why=("the fix removes no substantive line in the module(s) the row names" if where else
                               "the fix removes no substantive line, so SZZ has nothing to blame"))
    cache: dict = {}
    lines: Dict[str, List[str]] = {}
    excluded: Dict[str, str] = {}
    walked = 0
    for path, rows in sorted(removed.items()):
        v2 = version >= 2
        for sha, opath, oline, text in _blame_lines(parent, path, [n for n, _ in rows], git, copies=not v2):
            depth, final, src_text = 0, sha, text
            while depth < WALK_DEPTH:
                meta = _meta(final, git, cache)
                reason = ("LATE" if _after(meta["date"], logged_at) else
                          "DEFERRED" if defers(meta["msg"], cl) else None)
                prev = _replaced_line(final, opath, oline, git)
                if v2 and prev is None:
                    prev = _moved_from(final, opath, oline, git)          # L1: a move keeps its author
                cosmetic = prev is not None and (cosmetic_pair(prev[2], src_text) or
                                                 (v2 and len(prev) > 3 and prev[3] == "MOVE") or
                                                 (v2 and renamed_pair(final, prev, opath, src_text, git)))
                if not (reason or cosmetic):
                    break
                if reason:
                    excluded.setdefault(final, reason)
                if prev is None:
                    final = None
                    break
                back = _blame_lines(final + "^", prev[0], [prev[1]], git, copies=not v2)
                if not back:
                    final = None
                    break
                final, opath, oline, src_text = back[0]
                depth += 1
                walked += 1
            if final is not None and final not in excluded:
                lines.setdefault(final, []).append((opath, src_text))   # the line as THIS commit wrote it
    named = {m.group(0) for m in _SHA.finditer(row_text or "")}
    cands = []
    for sha, texts in lines.items():
        meta = _meta(sha, git, cache)
        cands.append({"sha": sha, "lines": len(texts), "files": meta["files"], "date": meta["date"],
                      "bulk": meta["files"] > BULK_FILES,
                      "named": any(sha.startswith(x) for x in named),
                      "line_match": all(normal_form(t) in _added(sha, p, git, cache) for p, t in texts)})
    cands.sort(key=lambda c: (not c["named"], -c["lines"], c["sha"]))
    ex = tuple({"sha": s, "reason": r} for s, r in sorted(excluded.items()))
    base = dict(cl=cl, fix_commit=fix_commit, parent=parent, candidates=tuple(cands), excluded=ex, walked=walked)
    if not cands:
        return RobustCase(**base, status="NONE", why="every blamed line leads to an excluded commit or no author")
    top = cands[0]
    # AMENDMENT A1 (research section 8): a commit id in the fault row ranks first and NEVER attributes on its own
    # authority. Measured on the real rows: a row names a commit as evidence ("landed at", "measured at",
    # "(commit X)") as often as as the cause, and 3 of 13 named readings were rejected by the hand-check.
    if top["bulk"]:
        return RobustCase(**base, status="BULK_BLOCKED",
                          why=f"the top candidate changed {top['files']} files (> {BULK_FILES}): a person reads it")
    if version >= 2 and _is_merge(top["sha"], git, cache):
        return RobustCase(**base, status="HAND_CHECK",
                          why="the top candidate is a merge: a meta-change (MA-SZZ), never named automatically")
    if len(cands) == 1 and version >= 2 and top["lines"] < MIN_EVIDENCE_LINES:
        return RobustCase(**base, status="HAND_CHECK",
                          why=f"{top['lines']} removed line(s) of evidence, fewer than {MIN_EVIDENCE_LINES}")
    if len(cands) == 1:
        if top["line_match"]:
            return RobustCase(**base, status="SINGLE", attributed=top["sha"],
                              why="the fault row also names it" if top["named"] else "")
        return RobustCase(**base, status="HAND_CHECK", why="the one candidate did not add the removed lines")
    return RobustCase(**base, status="HAND_CHECK",
                      why=f"{len(cands)} candidates: a person names the introducer"
                          + ("; the fault row names the first" if top["named"] else ""))


def review_key(intro: str, fixes: Sequence[Tuple[str, Sequence[str]]], git: Git) -> dict:
    """The reviewer's answer key for one introducing commit (CL-616, RP-REVIEW-2), from the data alone: the FAULTY
    lines are the lines `intro` added that a later fix removed. `fixes` are (fix commit, the module(s) its fault
    row names). Returns the files holding faulty lines, the identifiers on them (`idents`), and DECOY identifiers
    from intro's other added lines in those files, which grade the same review as a chance baseline."""
    files, faulty, other = set(), set(), set()
    for fix, where in fixes:
        for path, rows in removed_texts(fix, list(where), git).items():
            added = _added(intro, path, git, {})
            hit = [t for _n, t in rows if normal_form(t) in added]
            if hit:
                files.add(path)
                faulty.update(normal_form(t) for t in hit)
    def idents(lines):
        return {t for ln in lines for t in _IDENT.findall(ln) if len(t) >= 4 and t not in _KEYWORDS}
    key_ids = set()
    rc, diff = git(["show", "-w", "--no-color", "--format=", intro, "--", *sorted(files)]) if files else (1, "")
    for row in diff.splitlines():
        if row.startswith("+") and not row.startswith("+++"):
            ids = idents([row[1:]])
            (key_ids if normal_form(row[1:]) in faulty else other).update(ids)
    # each side keeps only identifiers the other lacks, so a common name ("path") grades neither
    exclusive = key_ids - other
    return {"files": sorted(files), "idents": sorted(exclusive or key_ids), "decoys": sorted(other - key_ids),
            "idents_exclusive": bool(exclusive)}


#: RP-REVIEW-3 (CL-616, option (a) ruled under addendum 1172): a finding's line range wider than this does not
#: count. A priori: a function body is rarely longer, and a reviewer citing a whole file must not pass by width.
REVIEW_MAX_RANGE = 30


def review_lines_key(intro: str, fixes: Sequence[Tuple[str, Sequence[str]]], git: Git, seed: int) -> dict:
    """RP-REVIEW-3's answer key for one introducing commit: per file, the POST-COMMIT line numbers of the lines
    `intro` added that a later fix removed (`faulty`), and a DECOY: a block of the same size drawn with `seed`
    from intro's other added lines in the same files (a contiguous run where one exists)."""
    want: Dict[str, set] = {}
    for fix, where in fixes:
        for path, rows in removed_texts(fix, list(where), git).items():
            want.setdefault(path, set()).update(normal_form(t) for _n, t in rows)
    faulty: Dict[str, List[int]] = {}
    other: Dict[str, List[int]] = {}
    for path, keys in sorted(want.items()):
        sides = _diff_sides(intro, git).get(path)
        if not sides:
            continue
        for n, t in sides[0]:
            (faulty if normal_form(t) in keys and not _TRIVIAL_LINE.match(t) else other).setdefault(path, []).append(n)
    rng = random.Random(seed)
    decoy: Dict[str, List[int]] = {}
    for path, lines in sorted(faulty.items()):
        pool = sorted(other.get(path, []))
        size = min(len(lines), len(pool))
        if size:
            start = rng.randrange(0, len(pool) - size + 1)
            decoy[path] = pool[start:start + size]
    return {"faulty": {p: sorted(v) for p, v in faulty.items()}, "decoy": decoy}
