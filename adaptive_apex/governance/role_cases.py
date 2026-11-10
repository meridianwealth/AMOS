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
