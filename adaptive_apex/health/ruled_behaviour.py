"""F246 / CL-920 — is a binding ruling's enforcement PROVEN by a plant, or only spelled in a test file?

THE GAP, NAMED BEFORE THE BUILD (R3; research/R-CL920-ruled-behaviour-plants.md, pre-registered 4b1e4cd8).
`checkers/architecture.enforcement_gaps` reads a ruling as enforced when its id is a substring of any test
file. Measured 2026-11-20 at 31d02c64: 75 of 109 binding rulings pass so; one on a prefix collision
(CL-925); 7 are cited only in module prose; and when every code function that cites a ruling was gutted in
an export and only the citing tests were run, 25 of 46 rulings had a citing test fail by ASSERTION, 6 only
by a crash, 15 not at all. No record said which node enforces which ruling at which site under what break.

WHAT THIS DOES.
  * `test_links` / `code_sites`: the WHOLE-id links from a ruling to the test NODES and the code FUNCTIONS
    whose own lines cite it. Module prose and a prefix are not links.
  * `gut`: the generic plant, a function's body replaced by `return None` (docstring kept).
  * `DECLARED` (held in `adaptive_apex/governance/declared_plants.py`, out of the health package): hand-declared
    plants, an exact text edit at a named site, each quoting the ruling's OWN
    words, optionally naming enforcing nodes that do not cite the id. For rulings where gutting is the
    wrong break (a ruled signature) or the enforcing test does not cite the ruling.
  * `grade`: what the nodes did under a plant, beside their own baseline: ASSERTED (a node that passed now
    fails on an assertion), CRASHED (fails on exceptions only) or SURVIVED.
  * `status`: per binding ruling, from the recorded rows (`artifacts/ruled_behaviour/history.jsonl`,
    written by `scripts/run_ruled_behaviour.py`) and the tree as it stands now.
  * `receipt_from`: one receipt, `HC.arch.ruled_behaviour`.

WHAT IT DOES NOT DO. It never calls a ruling ENFORCED: a kill shows the citing test DEPENDS on the site
(Niedermayr 2016, Vera-Pérez 2019: a kill may be an exception, and a survivor is a candidate, 70% of which
developers did not act on). It runs nothing and breaks nothing: the driver does, in an export of a commit.
It sets no threshold: the receipt is AMBER on STATES (a proof regressed, went stale, or a declared plant no
longer applies); UNREACHED, CRASHED, UNPLANTED, NO_NODE and NO_SITE are counted with their ids, not graded.

PROVISIONAL R-CL920-1 (self-resolved; health-checker upgrades need no ruling, Hussain 2026-10-05):
engineering declares plants, each quoting the ruling's own words; born in shadow.

DETERMINISM: no clock, no randomness; `run_on` is threaded in.
"""
from __future__ import annotations

import ast
import glob as _glob
import hashlib
import json
import os
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.arch.ruled_behaviour"
HISTORY = os.path.join("artifacts", "ruled_behaviour", "history.jsonl")

ASSERTED = "ASSERTED"
CRASHED = "CRASHED"
SURVIVED = "SURVIVED"
UNREACHED = "UNREACHED"
UNPLANTED = "UNPLANTED"
STALE = "STALE"
REGRESSED = "REGRESSED"
PLANT_UNAPPLICABLE = "PLANT_UNAPPLICABLE"
NO_NODE = "NO_NODE"
NO_SITE = "NO_SITE"
UNCITED = "UNCITED"
KILLS = (ASSERTED, CRASHED)
ALARMS = (REGRESSED, STALE, PLANT_UNAPPLICABLE)

#: Where code may cite a ruling as its own. The register and this module are not sites.
SITE_GLOBS: Tuple[str, ...] = ("adaptive_apex/**/*.py", "scripts/**/*.py", "tools/**/*.py")
NOT_SITES: Tuple[str, ...] = ("adaptive_apex/governance/ruling_register.py",
                              "adaptive_apex/health/ruled_behaviour.py")
_ANY_ID = re.compile(r"R-[A-Z]+-\d+")


def id_pattern(ruling_id: str) -> "re.Pattern[str]":
    """The id as a WHOLE token: not inside a longer word, not followed by a digit (CL-925: an id is not
    cited by a longer id that begins with it). A suffixed clause id (an id plus a letter) cites its parent, as the register rules."""
    return re.compile(r"(?<![A-Za-z0-9-])" + re.escape(ruling_id) + r"(?![0-9])")


def cites(ruling_id: str, text: str) -> bool:
    return bool(id_pattern(ruling_id).search(text))


# ------------------------------------------------------------------ links

@dataclass(frozen=True)
class Links:
    nodes: Tuple[str, ...] = ()       #: test nodes whose own lines cite the id
    files: Tuple[str, ...] = ()       #: test files citing the id anywhere, module prose included


def _functions(tree: ast.AST) -> List[Tuple[str, ast.AST, Optional[str]]]:
    """(dotted name, node, enclosing class or None) for every function, nested ones included."""
    out: List[Tuple[str, ast.AST, Optional[str]]] = []

    def walk(node: ast.AST, pre: str, cls: Optional[str]) -> None:
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out.append((pre + ch.name, ch, cls))
                walk(ch, pre + ch.name + ".", cls)
            elif isinstance(ch, ast.ClassDef):
                walk(ch, pre + ch.name + ".", ch.name)
            else:
                walk(ch, pre, cls)
    walk(tree, "", None)
    return out


def _read(path: str) -> Optional[str]:
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError):
        return None


def test_links(repo: str, ruling_ids: Iterable[str], test_dir: str = "tests") -> Dict[str, Links]:
    """ruling id -> the test nodes and test files that cite it by whole id. A node is a function named
    `test*` (a method of a class is `file::Class::name`) with the id on one of its own lines."""
    ids = list(ruling_ids)
    nodes: Dict[str, set] = {r: set() for r in ids}
    files: Dict[str, set] = {r: set() for r in ids}
    root = os.path.join(repo, test_dir)
    for fn in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        if not fn.endswith(".py"):
            continue
        src = _read(os.path.join(root, fn))
        if src is None or not _ANY_ID.search(src):
            continue
        rel = f"{test_dir}/{fn}"
        hit = [r for r in ids if cites(r, src)]
        for r in hit:
            files[r].add(rel)
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        lines = src.split("\n")
        for name, node, cls in _functions(tree):
            leaf = name.rsplit(".", 1)[-1]
            if not leaf.startswith("test") or name.count(".") > (1 if cls else 0):
                continue                                  # not a collectable node (helper, nested def)
            body = "\n".join(lines[node.lineno - 1: node.end_lineno])
            for r in hit:
                if cites(r, body):
                    nodes[r].add(f"{rel}::{cls}::{leaf}" if cls else f"{rel}::{leaf}")
    return {r: Links(tuple(sorted(nodes[r])), tuple(sorted(files[r]))) for r in ids}
test_links.__test__ = False       # a reader, not a test: pytest must not collect it where it is imported


def code_sites(repo: str, ruling_ids: Iterable[str], globs: Sequence[str] = SITE_GLOBS
               ) -> Dict[str, Tuple[Tuple[str, str], ...]]:
    """ruling id -> (path, dotted function name) for every function whose own lines cite it. The innermost
    function is the site. Module-level citations are not sites: nothing there can be gutted."""
    ids = list(ruling_ids)
    out: Dict[str, set] = {r: set() for r in ids}
    paths = set()
    for g in globs:
        for p in _glob.glob(os.path.join(repo, g), recursive=True):
            rel = os.path.relpath(p, repo).replace("\\", "/")
            if os.path.isfile(p) and rel not in NOT_SITES:
                paths.add(rel)
    for rel in sorted(paths):
        src = _read(os.path.join(repo, rel))
        if src is None or not _ANY_ID.search(src):
            continue
        hit = [r for r in ids if cites(r, src)]
        if not hit:
            continue
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        owner: Dict[int, str] = {}
        for name, node, _cls in _functions(tree):        # outer first, so an inner def overwrites its lines
            for ln in range(node.lineno, node.end_lineno + 1):
                owner[ln] = name
        for i, line in enumerate(src.split("\n"), 1):
            if i in owner and _ANY_ID.search(line):
                for r in hit:
                    if cites(r, line):
                        out[r].add((rel, owner[i]))
    return {r: tuple(sorted(out[r])) for r in ids}


# ------------------------------------------------------------------ plants

def gut(src: str, qual: str) -> Optional[str]:
    """`src` with the body of function `qual` replaced by `return None`, its docstring kept. None when the
    function is not found, is a one-line def, or has no statement beyond its docstring."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return None
    node = next((n for name, n, _c in _functions(tree) if name == qual), None)
    if node is None:
        return None
    body = node.body
    k = 1 if (body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant)
              and isinstance(body[0].value.value, str)) else 0
    rest = body[k:]
    if not rest or rest[0].lineno == node.lineno:
        return None
    first = rest[0]
    start = min([first.lineno] + [d.lineno for d in getattr(first, "decorator_list", [])])
    lines = src.split("\n")
    indent = lines[start - 1][: len(lines[start - 1]) - len(lines[start - 1].lstrip())]
    out = "\n".join(lines[: start - 1] + [indent + "return None  # F246 plant: body gutted"]
                    + lines[node.end_lineno:])
    try:
        ast.parse(out)
    except SyntaxError:
        return None
    return out


from ..governance.declared_plants import DECLARED, DeclaredPlant  # noqa: E402  (no cycle: that module imports nothing of health)


#: The declared plants live in `adaptive_apex/governance/declared_plants.py`, NOT here: each one names its
#: ruling by id, and this file sits inside the health-package scope that `ARCH.orphans` and
#: `tests/test_cl115_cited_rulings.py` measure (the same reason `checkers/architecture.py` keeps
#: `EXEMPT_ORPHANS` out of the package). Each quote is checked against the register (`refused`).



def _flat(text: str) -> str:
    return " ".join(text.split())


def refused(declared: Sequence[DeclaredPlant], ruling_texts: Mapping[str, str]) -> List[str]:
    """Why each declared plant that may NOT stand is refused: its ruling is not binding, or its quote is not
    in the ruling's text. A refused plant is never run and never counted as a plant."""
    return [why for why in (_refusal(d, ruling_texts) for d in declared) if why]


def _refusal(d: DeclaredPlant, ruling_texts: Mapping[str, str]) -> Optional[str]:
    if d.ruling_id not in ruling_texts:
        return f"{d.ruling_id} at {d.path}: the ruling is not binding in the register"
    if _flat(d.quote) not in _flat(ruling_texts[d.ruling_id]):
        return f"{d.ruling_id} at {d.path}: the quote is not the ruling's own words"
    return None


def standing(declared: Sequence[DeclaredPlant], ruling_texts: Mapping[str, str]) -> List[DeclaredPlant]:
    """The declared plants that are not refused."""
    return [d for d in declared if _refusal(d, ruling_texts) is None]


def apply_declared(src: str, plant: DeclaredPlant) -> Optional[str]:
    """`src` with the declared edit made; None when `old` does not occur exactly once (PLANT_UNAPPLICABLE)."""
    if src.count(plant.old) != 1 or plant.old == plant.new:
        return None
    return src.replace(plant.old, plant.new)


def plant_key(kind: str, path: str, target: str) -> str:
    """`gut:<path>::<function>` or `edit:<path>::<sha of old and new>`: the identity a proof is kept under."""
    return f"{kind}:{path}::{target}"


def declared_key(d: DeclaredPlant) -> str:
    return plant_key("edit", d.path, hashlib.sha256((d.old + "\x00" + d.new).encode("utf-8")).hexdigest()[:12])


def fingerprint(repo: str, path: str) -> Optional[str]:
    """sha256 of the file, line endings normalised; None when it is gone."""
    try:
        with open(os.path.join(repo, path), "rb") as fh:
            return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()[:16]
    except OSError:
        return None


# ------------------------------------------------------------------ grading one run

_ASSERT_HEADS = ("AssertionError", "assert ", "assert\n", "Failed: DID NOT RAISE")


def failure_kind(message: str) -> str:
    """`ASSERT` when a junit failure message is an assertion (a bare assert, AssertionError, or
    `pytest.raises` not raised); `EXC` for any other exception or a collection error."""
    m = (message or "").lstrip()
    return "ASSERT" if m.startswith(_ASSERT_HEADS) or m == "assert" else "EXC"


def grade(baseline: Mapping[str, str], planted: Mapping[str, Tuple[str, str]], nodes: Sequence[str]
          ) -> Tuple[str, List[str]]:
    """(ASSERTED | CRASHED | SURVIVED, the nodes that newly failed). Only a node that PASSED untouched can
    kill; `planted` maps node -> (state, failure message); a node absent from the planted run (a collection
    error) counts as failed by exception."""
    failed, kinds = [], set()
    for n in nodes:
        if baseline.get(n) != "passed":
            continue
        state, msg = planted.get(n, ("absent", ""))
        if state in ("failed", "absent"):
            failed.append(n)
            kinds.add(failure_kind(msg) if state == "failed" else "EXC")
    if not failed:
        return SURVIVED, []
    return (ASSERTED if "ASSERT" in kinds else CRASHED), failed


# ------------------------------------------------------------------ the record and its reader

def read_history(path: str) -> List[dict]:
    rows = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        continue
    except OSError:
        pass
    return rows


@dataclass(frozen=True)
class Status:
    ruling_id: str
    state: str
    detail: str = ""


def _fresh(repo: str, row: Mapping) -> bool:
    """A kill-proof still stands on the bytes it was run on: the site, and each test file of a node that
    failed. A test file that changed for some other ruling's node does not touch this proof."""
    if fingerprint(repo, row.get("path", "")) != row.get("fp_site"):
        return False
    return all(fingerprint(repo, f) == fp for f, fp in (row.get("fp_tests") or {}).items())


def status(repo: str, ruling_texts: Mapping[str, str], rows: Sequence[Mapping],
           declared: Sequence[DeclaredPlant] = DECLARED, test_dir: str = "tests",
           globs: Sequence[str] = SITE_GLOBS) -> List[Status]:
    """One state per BINDING ruling (`ruling_texts`: id -> register text), in the register's order. Rows for
    a ruling that no longer binds are ignored. Precedence: PLANT_UNAPPLICABLE, REGRESSED, a fresh ASSERTED,
    STALE, a fresh CRASHED, UNREACHED, UNPLANTED; before any of them UNCITED, NO_NODE, NO_SITE."""
    ids = list(ruling_texts)
    links = test_links(repo, ids, test_dir)
    sites = code_sites(repo, ids, globs)
    by_ruling: Dict[str, List[DeclaredPlant]] = {}
    for d in standing(declared, ruling_texts):
        by_ruling.setdefault(d.ruling_id, []).append(d)
    hist: Dict[str, Dict[str, List[Mapping]]] = {}
    for row in rows:
        if row.get("ruling") in ruling_texts and row.get("plant") and row.get("outcome"):
            hist.setdefault(row["ruling"], {}).setdefault(row["plant"], []).append(row)
    out = []
    for rid in ids:
        mine = by_ruling.get(rid, [])
        lk = links[rid]
        if not lk.files and not any(d.nodes for d in mine):
            out.append(Status(rid, UNCITED, "no test file holds the id as a whole id"))
            continue
        if not lk.nodes and not any(d.nodes for d in mine):
            out.append(Status(rid, NO_NODE, "cited only in module prose of " + ", ".join(lk.files[:3])))
            continue
        gone = []
        for d in mine:
            src = _read(os.path.join(repo, d.path))
            if src is None or apply_declared(src, d) is None:
                gone.append(d.path)
        if gone:
            out.append(Status(rid, PLANT_UNAPPLICABLE, "the declared plant's text is not found exactly once in "
                              + ", ".join(gone)))
            continue
        if not sites[rid] and not mine:
            out.append(Status(rid, NO_SITE, "no function cites the id and no plant is declared"))
            continue
        runs = hist.get(rid, {})
        if not runs:
            out.append(Status(rid, UNPLANTED, f"{len(sites[rid]) + len(mine)} plant(s) available, none recorded"))
            continue
        regressed = [k for k, rs in runs.items()
                     if rs[-1]["outcome"] == SURVIVED and any(r["outcome"] in KILLS for r in rs[:-1])]
        if regressed:
            out.append(Status(rid, REGRESSED, "killed before and survives now: " + ", ".join(sorted(regressed)[:3])))
            continue
        newest = [rs[-1] for rs in runs.values()]
        kills = [r for r in newest if r["outcome"] in KILLS]
        fresh = [r for r in kills if _fresh(repo, r)]
        if any(r["outcome"] == ASSERTED for r in fresh):
            n = sum(1 for r in fresh if r["outcome"] == ASSERTED)
            out.append(Status(rid, ASSERTED, f"{n} plant(s) killed by assertion, of {len(newest)} recorded"))
        elif len(fresh) < len(kills):
            stale = sorted(r["plant"] for r in kills if r not in fresh)
            out.append(Status(rid, STALE, "the site or a failing test changed since the proof: " + ", ".join(stale[:3])))
        elif fresh:
            out.append(Status(rid, CRASHED, f"{len(fresh)} plant(s) killed by an exception only, none by assertion"))
        else:
            out.append(Status(rid, UNREACHED, f"{len(newest)} plant(s) recorded, no citing node failed under any"))
    return out


def receipt_from(run_on: str, statuses: Sequence[Status], refusals: Sequence[str] = (),
                 shadow: bool = False) -> CheckReceipt:
    by: Dict[str, List[Status]] = {}
    for s in statuses:
        by.setdefault(s.state, []).append(s)
    alarms = [s for s in statuses if s.state in ALARMS]

    def ids(state: str, cap: int = 40) -> str:
        got = [s.ruling_id for s in by.get(state, [])]
        return f"{state} {len(got)}" + (f" ({', '.join(got[:cap])}{'...' if len(got) > cap else ''})" if got else "")
    tail = (f"of {len(statuses)} binding ruling(s): {ids(ASSERTED, 0)}; "
            + "; ".join(ids(s) for s in (CRASHED, UNREACHED, UNPLANTED, NO_NODE, NO_SITE, UNCITED))
            + " (reported, not graded; ASSERTED means a citing test fails by assertion under a recorded plant, "
              "never that the ruling is enforced)"
            + (f"; {len(refusals)} declared plant(s) REFUSED: " + " | ".join(refusals[:4]) if refusals else ""))
    if alarms or refusals:
        head = (f"{len(alarms)} ruling(s) whose recorded proof no longer stands: "
                + "; ".join(f"[{s.state}] {s.ruling_id}: {s.detail}" for s in alarms[:12])) if alarms else \
            "a declared plant is refused"
        outcome = "AMBER"
    else:
        head, outcome = "every recorded proof stands on the bytes it was run on", "GREEN"
    detail = f"{head} || {tail}"
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="ARCHITECTURE", component_no=48,
                        component_label="Shared truth layer", question_id=QUESTION, outcome=outcome, seed=None,
                        inputs_note="the ruling register; tests/*.py and the code that cite a ruling by whole "
                                    "id; the recorded plants (artifacts/ruled_behaviour/history.jsonl)",
                        detail=detail)


def binding_texts(rulings: Optional[Iterable] = None) -> Dict[str, str]:
    if rulings is None:
        from adaptive_apex.governance.ruling_register import RULINGS as rulings
    return {r.ruling_id: r.text for r in rulings if r.binds}


def ruled_behaviour_receipt(run_on: str, repo: str = ".", shadow: bool = False,
                            history: Optional[str] = None) -> Tuple[CheckReceipt, List[Status]]:
    texts = binding_texts()
    rows = read_history(history or os.path.join(repo, HISTORY))
    st = status(repo, texts, rows)
    return receipt_from(run_on, st, refused(DECLARED, texts), shadow), st
