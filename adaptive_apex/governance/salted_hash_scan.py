"""Every call of Python's builtin ``hash()`` in the estate's code, and which of
them have a stated reason to exist (CL-134, cluster F37-SALTED-HASH-SEEDS).

WHY. ``hash()`` of a str, of bytes, or of a tuple holding either is salted
with a random value per interpreter (Python data model, ``object.__hash__``:
"not predictable between repeated invocations of Python"). Anything derived
from it that outlives the process -- a seed, an id, an order, a file -- differs
on every run. The estate learned this as prose five times in a month (the
remediation sim's D2 lesson quoted by ``checker_v8_sim`` and
``fault_localisation_sim``, the L09 gate's ``hash(world_name)``, ``mc_f25``,
CL-118's spawn ids) and the defect recurred each time, found by a reader. This
module is the mechanism the prose never had: it lists every call, and a call
is acceptable only with an entry in ``ALLOWED`` that says why its value never
leaves the process.

WHAT IT SEES. A ``Call`` whose function is the bare name ``hash`` or
``builtins.hash``, under ``adaptive_apex/``, ``scripts/`` and ``tools/``, read
by ``ast`` -- so the word in a comment or a docstring is not a call. An entry
is keyed on (path, the call's own source text), not on a line number, so an
unrelated edit above it does not orphan it, and an edit to the call itself
does.

WHAT IT DOES NOT SEE, stated so nobody reads a green as more: a name that
re-binds ``hash`` (``h = hash; h(x)``), the salted ITERATION ORDER of a set of
str (the same salt, no call), ``id()`` and ``os.getpid()``. Those are other
routes to the same defect and are not claimed. ``tests/`` is not scanned:
tests call ``hash()`` to PROVE the salt.

DETERMINISM: a function of the source tree only.
"""
from __future__ import annotations

import ast
import os
from typing import Dict, List, NamedTuple, Optional, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOTS = ("adaptive_apex", "scripts", "tools")

#: (repo-relative path with forward slashes, the call's source text) -> why
#: its value never leaves the process, or why it is there on purpose.
ALLOWED: Dict[Tuple[str, str], str] = {
    ("adaptive_apex/health/row_integrity.py", 'hash(raw.rstrip(b"\\r\\n"))'):
        "an in-process dedupe key over one file's lines, compared only with keys "
        "made in the same process and never stored. NOT strictly salt-free: two "
        "DIFFERENT lines whose 64-bit hashes collide would count as a repeat in "
        "`repeated_lines`, and which pairs collide depends on the salt -- about "
        "n^2/2^65 for n lines, ~3e-10 at 100,000. Kept as negligible, measured "
        "2026-10-08; keying on the bytes themselves would remove it",
    ("adaptive_apex/alerts/rulings.py", "hash(text)"):
        "both sites (`_ledger_lines`, `_disposition_lines`): an in-process cache "
        "key over the ledger text, compared only with keys made in the same "
        "process and never stored; each cache holds one ledger at a time and is "
        "cleared on a miss. NOT strictly salt-free: a later ledger text whose "
        "64-bit hash collides with the cached one would be served the cached "
        "split, about 2^-64 per change of text, which salt decides. Kept as "
        "negligible, 2026-10-17; a digest of the six-megabyte text per call "
        "would cost what the cache exists to save (CPython caches a str's hash)",
    ("scripts/mc_cl242_sitting_reach.py", "hash(text)"):
        "both sites in `run_l3`: an in-process cache key over the ledger text "
        "the gate read once, compared only with a key made in the same process "
        "and never written to the gate's record; a miss clears the cache. The "
        "same residue as rulings.py's entry above, about 2^-64 per change of "
        "text, which salt decides. Kept as negligible, 2026-10-19 (CL-239)",
    ("scripts/mc_cl118_rejudge_ids.py", "hash(tuple(cell))"):
        "a PLANT: CL-118's gate rebuilds the old salted spawn id on purpose to "
        "prove its I1 invariant goes RED across interpreters",
    ("scripts/mc_cl134_salted_seeds.py", 'hash(("types", seed))'):
        "a PLANT: this fold's gate rebuilds the remediation sim's old salted "
        "types seed on purpose to prove I1 goes RED across interpreters",
    ("scripts/mc_cl134_salted_seeds.py", "hash(sym)"):
        "a PLANT: this fold's gate rebuilds mc_decay_predictors' old salted "
        "cell seed on purpose to prove I1 goes RED across interpreters",
    ("adaptive_apex/research/spec_ensemble.py", "hash((self.kind, self.round_trip))"):
        "`ProportionalCharge.__hash__` (F12, 2a3f3a9c): a value object's hash, "
        "consistent with its `__eq__`, so a frozen `Station` holding a charge can "
        "sit in a set or key a dict. It is never stored, never seeds anything and "
        "never orders output: `record()` writes the fields, not the hash, and "
        "`__eq__` settles every collision, so the salt cannot change a result. "
        "Explained 2026-11-17 by A6 (F74 / CL-833)",
}


class Site(NamedTuple):
    path: str
    line: int
    source: str
    reason: Optional[str]


def _is_builtin_hash(func: ast.AST) -> bool:
    if isinstance(func, ast.Name):
        return func.id == "hash"
    return (isinstance(func, ast.Attribute) and func.attr == "hash"
            and isinstance(func.value, ast.Name) and func.value.id == "builtins")


def sites_in_source(rel: str, text: str) -> List[Site]:
    """Every builtin-hash call in one file's source, each with its allowance
    or None. A file that does not parse yields no sites: the suite's import
    checks own a broken file, and this scan must not fail on another's."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and _is_builtin_hash(node.func):
            src = ast.get_source_segment(text, node) or "hash(?)"
            out.append(Site(rel, node.lineno, src, ALLOWED.get((rel, src))))
    return sorted(out, key=lambda s: (s.path, s.line))


def scan(repo: str = REPO, roots=ROOTS) -> List[Site]:
    """Every builtin-hash call under the scanned roots, sorted by path, line."""
    out: List[Site] = []
    for root in roots:
        base = os.path.join(repo, root)
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d != "__pycache__" and not d.startswith("."))
            for fn in sorted(filenames):
                if fn.endswith(".py"):
                    p = os.path.join(dirpath, fn)
                    rel = os.path.relpath(p, repo).replace(os.sep, "/")
                    with open(p, encoding="utf-8", errors="replace") as fh:
                        out.extend(sites_in_source(rel, fh.read()))
    return sorted(out, key=lambda s: (s.path, s.line))


def unexplained(sites: List[Site]) -> List[Site]:
    """The calls with no stated reason: each is a defect until one is argued."""
    return [s for s in sites if s.reason is None]


def stale_allowances(sites: List[Site]) -> List[Tuple[str, str]]:
    """Allowances that match no call any more: an exemption with nothing to
    exempt is a reason nobody can check, so it is reported, never kept quiet."""
    seen = {(s.path, s.source) for s in sites}
    return sorted(k for k in ALLOWED if k not in seen)


def main() -> int:
    sites = scan()
    bad = unexplained(sites)
    stale = stale_allowances(sites)
    for s in sites:
        print(f"{'OK ' if s.reason else 'BAD'} {s.path}:{s.line}  {s.source}")
    for k in stale:
        print(f"STALE allowance {k[0]}  {k[1]}")
    print(f"{len(sites)} builtin hash() calls, {len(bad)} unexplained, {len(stale)} stale allowances")
    return 1 if (bad or stale) else 0


if __name__ == "__main__":
    raise SystemExit(main())
