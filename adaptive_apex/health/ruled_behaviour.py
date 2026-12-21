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

F256 / CL-944, THE RENEWAL (research/R-F256-ruled-behaviour-residue.md, pre-registered 80a380f5). A hand-run
record decays within a day (about ten commits a day touch the planted and fingerprinted files), and the lens
read staleness on KILLS only: a survivor on moved bytes and a citation that arrived after the run were
invisible. So:
  * `plants`: every plant that exists now (the driver's job list; one owner of what a plant is).
  * `due`: a plant is DUE to run again when it was never recorded (`new`), its newest row was a flake
    (`flaky`), its site's bytes moved (`site`), its citing node set or any of their test files moved
    (`nodes`, from `nodes_fingerprint`, carried on EVERY row, survivors too), or its newest row is
    `MAX_AGE_DAYS` old (`age`: the bound on a change outside the fingerprinted files, which the research says
    is where most change effects lie). Survivors are compared too.
  * `merged_rows`: the session record (tracked, `HISTORY`) and the nightly record (`RERUNS`, a live store:
    CL-167, a daemon never writes a tracked file) read in recorded order.
  * FLAKY: a node that fails under the plant and AGAIN on the untouched file put back is no kill (Shi, Bell &
    Marinov 2019: scores move by about 5 points run to run); the plant stays due.
  * `start_due_rerun`: the nightly starts ONE detached `scripts/run_ruled_behaviour.py --due` of HEAD, only on
    the live tree, only when something is due and no run holds `RERUN_STATE`, at below-normal priority (the
    promotion attempt's pattern, `health/release_promotion.start_daily_attempt`).
  * The receipt reports DUE with ids, and reads AMBER when plants are due and the nightly renewed nothing in
    the last `RENEWAL_WINDOW_DAYS` run days: a renewal that stopped is the decay CL-944 names.
PROVISIONAL R-F256-1 (self-resolved, the same 2026-10-05 word): the due rule, the 7-day age and the nightly
start, each chosen a priori in the note.

R-CL920-1 RULED (Hussain, "provisional accepted", ledger addendum 1591; four steps in
research/R-CL920-ruled-behaviour-plants.md, prereg c0d5ecb7, gate `scripts/mc_cl920_shadow_exit.py` at a43f0f31):
  * E-B, THE SHADOW EXIT. `shadow_exit_lines` is the gate's candidate rule, copied, and proved against the same
    worlds by `--module`: a proof alarm (REGRESSED or PLANT_UNAPPLICABLE) on a receipt after the lens's
    registration raises one line per (ruling, plant) proof; the line repeats until a reader answers; "false"
    stops that proof's line and is counted, a NEW alarm on another proof raises again; "caught" adopts the
    change and nothing is raised after. STALE and a stopped renewal raise nothing. The live layer (the
    receipts, the answer store, the door, the reader's line, the gate reading "caught") is
    `health/shadow_exit.py`; the hand-typed `prospective_by_hand` flag is no longer the only way out of shadow.
  * E-C, REPORTED. `self_killed_count` counts the declared plants whose killing test file was first committed
    on or after the plant; `self_killed_pairs` reads those dates from git, and the nightly puts the count and
    the keys on the receipt. Reported, never graded.
  * A kill stays ASSERTED or CRASHED and is never called enforced (O1b, unchanged).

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
FLAKY = "FLAKY"
KILLS = (ASSERTED, CRASHED)
ALARMS = (REGRESSED, STALE, PLANT_UNAPPLICABLE)

#: F256 / CL-944: the nightly renewal's live stores, never `HISTORY`. One directory one writer owns, registered in
#: `governance/live_stores.AFTER_CENSUS_PREFIX` so each file is ignored by git at birth (CL-636).
RERUN_DIR = os.path.join("data", "health", "ruled_behaviour")
RERUNS = os.path.join(RERUN_DIR, "reruns.jsonl")
RERUN_STATE = os.path.join(RERUN_DIR, "rerun_state.json")
RERUN_LOG = os.path.join(RERUN_DIR, "rerun.log")
#: the pre-registration the nightly's rows are recorded under (research/R-F256-ruled-behaviour-residue.md)
RERUN_PREREG = "80a380f5"
#: chosen a priori (R-F256-1): a week bounds how long a change outside the fingerprinted files can go unseen;
#: no source gives a cadence (the note's research section), the research says most change effects lie there
MAX_AGE_DAYS = 7
#: chosen a priori on `release_promotion.ATTEMPT_WINDOW_DAYS`'s basis: tonight's run starts after tonight's receipt
RENEWAL_WINDOW_DAYS = 2
#: CL-1472: the nightly receipts, read for this question's own DUE history (a live store under the live root)
HARNESS_LEDGER = os.path.join("data", "health", "harness_ledger.jsonl")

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


from ..governance.declared_plants import DECLARED, READINGS, DeclaredPlant, Reading  # noqa: E402,F401  (no cycle: that module imports nothing of health)

#: F256 / CL-943: a survivor whose standing reading says its ruling governs no code behaviour
READ_NO_BEHAVIOUR = "READ_NO_BEHAVIOUR"


#: The declared plants live in `adaptive_apex/governance/declared_plants.py`, NOT here: each one names its
#: ruling by id, and this file sits inside the health-package scope that `ARCH.orphans` and
#: `tests/test_cl115_cited_rulings.py` measure (the same reason `checkers/architecture.py` keeps
#: `EXEMPT_ORPHANS` out of the package). Each quote is checked against the register (`refused`).



def _flat(text: str) -> str:
    return " ".join(text.split())


def refused(declared: Sequence[DeclaredPlant], ruling_texts: Mapping[str, str],
            readings: Sequence[Reading] = ()) -> List[str]:
    """Why each declared plant (or reading, CL-943) that may NOT stand is refused: its ruling is not binding,
    or its quote is not in the ruling's text. A refused plant is never run and never counted as a plant; a
    refused reading is never honoured."""
    return [why for why in (_refusal(d, ruling_texts) for d in tuple(declared) + tuple(readings)) if why]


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


def nodes_fingerprint(repo: str, nodes: Iterable[str]) -> str:
    """One digest of a plant's citing node SET and of every test file a node lives in (CL-944): a node added,
    removed or edited moves it. Line endings normalised, as `fingerprint`."""
    ns = sorted(set(nodes))
    files = sorted({n.split("::")[0] for n in ns})
    text = "\n".join(ns) + "\n--\n" + "\n".join(f"{f}={fingerprint(repo, f)}" for f in files)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


# ------------------------------------------------------------------ what a plant is, and which are due

@dataclass(frozen=True)
class Plant:
    ruling_id: str
    kind: str                          #: "gut" or "edit"
    path: str
    target: str                        #: the dotted function, or the declared plant's digest
    declared: Optional[DeclaredPlant]
    nodes: Tuple[str, ...]

    @property
    def key(self) -> str:
        return plant_key(self.kind, self.path, self.target)


def plants(repo: str, ruling_texts: Mapping[str, str], only: Optional[Iterable[str]] = None,
           declared: Sequence[DeclaredPlant] = DECLARED, test_dir: str = "tests",
           globs: Sequence[str] = SITE_GLOBS) -> List[Plant]:
    """Every plant that exists in `repo` now, for the binding rulings with a citing node: each citing function
    gutted (run against the citing nodes), each standing declared plant (run against those and its own)."""
    keep = set(only) if only else None
    ids = [r for r in ruling_texts if keep is None or r in keep]
    links = test_links(repo, ids, test_dir)
    sites = code_sites(repo, ids, globs)
    by_ruling: Dict[str, List[DeclaredPlant]] = {}
    for d in standing(declared, ruling_texts):
        by_ruling.setdefault(d.ruling_id, []).append(d)
    out: List[Plant] = []
    for rid in ids:
        mine = by_ruling.get(rid, [])
        allnodes = tuple(sorted(set(links[rid].nodes) | {n for d in mine for n in d.nodes}))
        if not allnodes:
            continue
        for path, fn in sites[rid]:
            out.append(Plant(rid, "gut", path, fn, None, tuple(links[rid].nodes)))
        for d in mine:
            out.append(Plant(rid, "edit", d.path, declared_key(d).split("::", 1)[1], d, allnodes))
    return out


@dataclass(frozen=True)
class Due:
    ruling_id: str
    plant: str
    reason: str                        #: new | flaky | site | nodes | age


def _days(a: str, b: str) -> Optional[int]:
    """Whole days from date `a` to date `b` (ISO dates, the date part of a timestamp); None when unreadable."""
    import datetime as _dt
    try:
        return (_dt.date.fromisoformat(str(b)[:10]) - _dt.date.fromisoformat(str(a)[:10])).days
    except ValueError:
        return None


def _order_key(row: Mapping) -> Tuple[str, str]:
    return (str(row.get("run_on") or ""), str(row.get("recorded_at") or ""))


def merged_rows(paths: Iterable[str]) -> List[dict]:
    """The records at `paths`, read in RECORDED order (run day, then the driver's `recorded_at`), the file
    order kept for ties: a newer nightly row supersedes an older session row whichever file is read first."""
    rows: List[dict] = []
    for p in paths:
        rows.extend(read_history(p))
    return sorted(rows, key=_order_key)


def due(repo: str, ruling_texts: Mapping[str, str], rows: Sequence[Mapping], run_on: str,
        declared: Sequence[DeclaredPlant] = DECLARED, test_dir: str = "tests",
        globs: Sequence[str] = SITE_GLOBS, max_age: int = MAX_AGE_DAYS,
        only: Optional[Iterable[str]] = None) -> List[Due]:
    """The plants of `repo` that are due to run again against the record `rows` (in recorded order), one reason
    each, in this precedence: new, flaky, site, nodes, age. A ruling that no longer binds is never due."""
    newest: Dict[Tuple[str, str], Mapping] = {}
    for r in rows:
        if r.get("ruling") in ruling_texts and r.get("plant") and r.get("outcome"):
            newest[(r["ruling"], r["plant"])] = r
    out: List[Due] = []
    for p in plants(repo, ruling_texts, only, declared, test_dir, globs):
        r = newest.get((p.ruling_id, p.key))
        if r is None:
            why = "new"
        elif r["outcome"] == FLAKY:
            why = "flaky"
        elif fingerprint(repo, p.path) != r.get("fp_site"):
            why = "site"
        elif r.get("fp_nodes") != nodes_fingerprint(repo, p.nodes):
            why = "nodes"
        else:
            age = _days(r.get("run_on") or "", run_on)
            why = "age" if age is None or age >= max_age else ""
        if why:
            out.append(Due(p.ruling_id, p.key, why))
    return out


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
        from adaptive_apex.governance import jsonl_rows as _JR
        with open(path, encoding="utf-8") as fh:
            # F246 / CL-1326: reached from the digest's standing loop, so a NUL tail's glued row is kept (CL-544)
            for line in _JR.lines(fh, path):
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


def _read_stands(r: Reading, sites: Sequence[Tuple[str, str]], nodes: Sequence[str]) -> bool:
    """A reading stands only on the links it was made on (CL-943; the note's pre-mortem item 6)."""
    return set(r.sites) == set(sites) and set(r.nodes) == set(nodes)


def status(repo: str, ruling_texts: Mapping[str, str], rows: Sequence[Mapping],
           declared: Sequence[DeclaredPlant] = DECLARED, test_dir: str = "tests",
           globs: Sequence[str] = SITE_GLOBS, readings: Sequence[Reading] = ()) -> List[Status]:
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
        if (row.get("ruling") in ruling_texts and row.get("plant") and row.get("outcome")
                and row["outcome"] != FLAKY):              # CL-944: a flake is no measurement
            hist.setdefault(row["ruling"], {}).setdefault(row["plant"], []).append(row)
    read_by: Dict[str, List[Reading]] = {}
    for r in readings:
        if _refusal(r, ruling_texts) is None:
            read_by.setdefault(r.ruling_id, []).append(r)
    out = []
    for rid in ids:
        mine = by_ruling.get(rid, [])
        lk = links[rid]
        reading = next((r for r in read_by.get(rid, []) if _read_stands(r, sites[rid], lk.nodes)), None)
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
            if reading is not None:
                out.append(Status(rid, READ_NO_BEHAVIOUR, reading.why))
                continue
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
        elif reading is not None:
            out.append(Status(rid, READ_NO_BEHAVIOUR, reading.why))
        else:
            out.append(Status(rid, UNREACHED, f"{len(newest)} plant(s) recorded, no citing node failed under any"))
    return out


def renewal_stopped(run_on: str, due_now: Sequence[Due], last_renewal: Optional[str],
                    due_before: Optional[Sequence[Tuple[str, int]]] = None) -> bool:
    """CL-944: plants are due and the renewal has stopped.

    ~~*"plants are due and the nightly renewed nothing in the last `RENEWAL_WINDOW_DAYS` run days"*~~
    *(F256 / CL-1472, 2026-12-21, session A9; PROVISIONAL R-CL1296-1, research/R-CL1296-ruled-behaviour-residue.md:
    that rule fired 8 times in 27 live nights and none was a stop. The renewal is DEMAND-driven: it starts
    nothing on a night with nothing due, so a quiet night is not a stopped one.)* Now: a stop is an EARLIER night,
    within `RENEWAL_WINDOW_DAYS` of tonight, whose receipt said plants were due (`due_before`, read by
    `due_nights` from this question's own receipts) and on or after which no renewal recorded a row. It is named
    the first night after (one night, not two). Nights with no receipt at all are the nightly's own absence,
    `HC.nightly.task_result`'s question, not this one's. `due_before=None` (the history unreadable, which is not
    an empty history) keeps the window rule above, so a lost ledger never silences the alarm."""
    if not due_now:
        return False
    if due_before is None:
        gap = _days(last_renewal, run_on) if last_renewal else None
        return gap is None or gap >= RENEWAL_WINDOW_DAYS
    for night, n in due_before:
        gap = _days(night, run_on)
        if n > 0 and gap is not None and 1 <= gap <= RENEWAL_WINDOW_DAYS and (
                not last_renewal or str(last_renewal)[:10] < str(night)[:10]):
            return True
    return False


_DUE_TOKEN = re.compile(r"; DUE (\d+) plant\(s\)")


def due_nights(ledger: str, before: str) -> Optional[List[Tuple[str, int]]]:
    """CL-1472: (run day, DUE count) of every `QUESTION` receipt in the harness ledger at `ledger` dated before
    `before`, read from the receipt's own `DUE N plant(s)` token (`receipt_from` writes it; the round trip is
    pinned by tests/test_cl1296_ruled_residue.py g3). None when the ledger cannot be read; a receipt whose token
    is absent is left out, never read as 0."""
    out: List[Tuple[str, int]] = []
    try:
        from adaptive_apex.governance import jsonl_rows as _JR
        with open(ledger, encoding="utf-8") as fh:
            for line in _JR.lines(fh, ledger):
                if QUESTION not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("question_id") != QUESTION or not (str(r.get("run_on") or "") < before):
                    continue
                m = _DUE_TOKEN.search(str(r.get("detail") or ""))
                if m:
                    out.append((str(r["run_on"])[:10], int(m.group(1))))
    except OSError:
        return None
    return sorted(out)


#: E-B's proof alarms: the states that say a recorded kill no longer holds on bytes after the proof. STALE is not
#: one (the site moved; the renewal re-runs it), nor is a stopped renewal (step 1 of the four steps, 12 nights).
PROOF_ALARMS = (REGRESSED, PLANT_UNAPPLICABLE)


def shadow_exit_lines(receipts: Sequence[Mapping], registered_at, answers: Mapping[Tuple[str, str], Tuple[int, str]],
                      alarms: Sequence[str] = PROOF_ALARMS):
    """E-B (R-CL920-1, RULED addendum 1591): the lines raised on each receipt, the adoption index (or None) and
    the count of "false" answers. `receipts[d] = {"commit": c, "alarms": [(ruling, plant, state), ...]}`, where
    `c` orders like `registered_at` (an int, or an ISO day); `answers[(ruling, plant)] = (index, "caught" |
    "false")`, read on the first receipt at or after its index. The gate's candidate, copied; `alarms` widens
    the alarm states for `health/shadow_exit`'s would-be-alarm episodes (CL-1054) and defaults to the gate's."""
    open_: Dict[Tuple[str, str], int] = {}
    closed: set = set()
    adopted: Optional[int] = None
    false_n = 0
    lines: List[List[Tuple[str, str]]] = []
    for d, r in enumerate(receipts):
        if adopted is not None:
            lines.append([])
            continue
        if r["commit"] > registered_at:
            for ruling, plant, state in r["alarms"]:
                k = (ruling, plant)
                if state in alarms and k not in closed and k not in open_:
                    open_[k] = d
        lines.append(sorted(open_))
        for k in sorted(open_):
            a = answers.get(k)
            if a and a[0] <= d:
                del open_[k]
                closed.add(k)
                if a[1] == "caught":
                    adopted = d
                else:
                    false_n += 1
    return lines, adopted, false_n


def self_killed_count(declared: Sequence[Tuple]) -> int:
    """E-C: of (plant_day, killing_file_born_day) pairs, those whose killing file was born on or after the plant."""
    return sum(1 for plant_day, born in declared if born >= plant_day)


def self_killed_pairs(repo: str, rows: Sequence[Mapping]) -> List[Tuple[str, str, str]]:
    """E-C's inputs, read from git (read-only `log`, scrubbed environment): per declared plant whose newest
    ASSERTED row names failing nodes, (key, the day the plant's quote entered the declaration, the newest birth
    day among the killing test files). A plant with either day unreadable is left out, never defaulted."""
    import subprocess
    from adaptive_apex.governance.git_env import scrubbed
    env = scrubbed()

    def log(*a: str) -> List[str]:
        r = subprocess.run(["git", "log", *a], cwd=repo, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=env)
        return r.stdout.split() if r.returncode == 0 else []
    out = []
    for d in DECLARED:
        key = declared_key(d)
        hit = [r for r in rows if r.get("plant") == key and r.get("outcome") == ASSERTED]
        files = sorted({n.split("::")[0] for n in (hit[-1].get("failed") or [])}) if hit else []
        added = log("--reverse", "--format=%ad", "--date=short", "-S", d.quote[:40], "--",
                    "adaptive_apex/governance/declared_plants.py", "adaptive_apex/health/ruled_behaviour.py")
        born = [b for b in (log("--diff-filter=A", "--format=%ad", "--date=short", "--", f)[-1:] for f in files) if b]
        if added and born:
            out.append((key, added[0], max(b[0] for b in born)))
    return out


def receipt_from(run_on: str, statuses: Sequence[Status], refusals: Sequence[str] = (),
                 shadow: bool = False, due: Sequence[Due] = (), last_renewal: Optional[str] = None,
                 self_killed: Optional[Tuple[int, int, Sequence[str]]] = None,
                 due_before: Optional[Sequence[Tuple[str, int]]] = None) -> CheckReceipt:
    """`self_killed` is E-C, (count, declared plants read, keys), reported on the tail and never graded.
    `due_before` is CL-1472's demand history (`due_nights`); None keeps the window rule."""
    by: Dict[str, List[Status]] = {}
    for s in statuses:
        by.setdefault(s.state, []).append(s)
    alarms = [s for s in statuses if s.state in ALARMS]
    stopped = renewal_stopped(run_on, due, last_renewal, due_before)
    due_ids = sorted({d.ruling_id for d in due})
    reasons: Dict[str, int] = {}
    for d in due:
        reasons[d.reason] = reasons.get(d.reason, 0) + 1
    due_note = (f"; DUE {len(due)} plant(s) of {len(due_ids)} ruling(s)"
                + (f" ({', '.join(f'{k} {v}' for k, v in sorted(reasons.items()))}: "
                   + ", ".join(due_ids[:20]) + ("..." if len(due_ids) > 20 else "") + ")" if due else "")
                + f", last nightly renewal {last_renewal or 'never'}")

    def ids(state: str, cap: int = 40) -> str:
        got = [s.ruling_id for s in by.get(state, [])]
        return f"{state} {len(got)}" + (f" ({', '.join(got[:cap])}{'...' if len(got) > cap else ''})" if got else "")
    tail = (f"of {len(statuses)} binding ruling(s): {ids(ASSERTED, 0)}; "
            + "; ".join(ids(s) for s in (CRASHED, UNREACHED, READ_NO_BEHAVIOUR, UNPLANTED, NO_NODE, NO_SITE,
                                         UNCITED))
            + " (reported, not graded; ASSERTED means a citing test fails by assertion under a recorded plant, "
              "never that the ruling is enforced)"
            + due_note
            + (f"; E-C: {self_killed[0]} of {self_killed[1]} declared plant(s) killed only by a test file born "
               f"on or after the plant" + (f" ({', '.join(self_killed[2])})" if self_killed[2] else "")
               if self_killed is not None else "")
            + (f"; {len(refusals)} declared plant(s) REFUSED: " + " | ".join(refusals[:4]) if refusals else ""))
    if alarms or refusals or stopped:
        heads = []
        if stopped:
            heads.append(f"renewal stopped: {len(due)} plant(s) due and the nightly renewed nothing since "
                         f"{last_renewal or 'it began'} " + (
                             f"(window {RENEWAL_WINDOW_DAYS} run days)" if due_before is None else
                             f"though an earlier night within {RENEWAL_WINDOW_DAYS} run days had plants due"))
        if alarms:
            heads.append(f"{len(alarms)} ruling(s) whose recorded proof no longer stands: "
                         + "; ".join(f"[{s.state}] {s.ruling_id}: {s.detail}" for s in alarms[:12]))
        if refusals:
            heads.append("a declared plant is refused")
        head = " | ".join(heads)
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
                                    "id; the recorded plants (artifacts/ruled_behaviour/history.jsonl, and the "
                                    "nightly renewal's data/health/ruled_behaviour_reruns.jsonl)",
                        detail=detail)


def binding_texts(rulings: Optional[Iterable] = None) -> Dict[str, str]:
    if rulings is None:
        from adaptive_apex.governance.ruling_register import RULINGS as rulings
    return {r.ruling_id: r.text for r in rulings if r.binds}


def records(repo: str = ".", history: Optional[str] = None, reruns: Optional[str] = None) -> List[dict]:
    """Both records of `repo`, in recorded order."""
    return merged_rows((history or os.path.join(repo, HISTORY), reruns or os.path.join(repo, RERUNS)))


def last_renewal(repo: str = ".", reruns: Optional[str] = None) -> Optional[str]:
    """The newest run day the nightly renewal recorded, or None."""
    days = [str(r.get("run_on")) for r in read_history(reruns or os.path.join(repo, RERUNS)) if r.get("run_on")]
    return max(days) if days else None


def due_now(repo: str, run_on: str) -> List[Due]:
    return due(repo, binding_texts(), records(repo), run_on)


def ruled_behaviour_receipt(run_on: str, repo: str = ".", shadow: bool = False,
                            history: Optional[str] = None, self_killed: bool = False
                            ) -> Tuple[CheckReceipt, List[Status]]:
    """`self_killed=True` (the nightly) reads E-C from git and reports it on the receipt."""
    texts = binding_texts()
    rows = records(repo, history)
    st = status(repo, texts, rows, readings=READINGS)
    dn = due(repo, texts, rows, run_on)
    ec = None
    if self_killed:
        pairs = self_killed_pairs(repo, rows)
        hit = sorted(k for k, plant_day, born in pairs if born >= plant_day)
        ec = (self_killed_count([(p, b) for _k, p, b in pairs]), len(pairs), hit)
    return receipt_from(run_on, st, refused(DECLARED, texts, READINGS), shadow, due=dn,
                        last_renewal=last_renewal(repo), self_killed=ec,
                        due_before=due_nights(os.path.join(repo, HARNESS_LEDGER), run_on)), st


# ------------------------------------------------------------------ the nightly start (CL-944)

#: DETACHED_PROCESS | NEW_PROCESS_GROUP | BREAKAWAY_FROM_JOB, as the promotion attempt; plus BELOW_NORMAL
_DETACHED = 0x00000008 | 0x00000200 | 0x01000000
_BELOW_NORMAL = 0x00004000


def running_rerun(repo: str) -> Optional[dict]:
    """The renewal now running (its state file names a live pid), or None."""
    from adaptive_apex.governance.promotion import _pid_alive
    try:
        with open(os.path.join(repo, RERUN_STATE), encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return None
    return doc if _pid_alive(int(doc.get("pid") or 0)) else None


def start_due_rerun(repo: str, *, run_on: str, n_due: int, spawn=None, live: Optional[bool] = None,
                    python: Optional[str] = None) -> Tuple[bool, str]:
    """Start ONE detached renewal of HEAD's due plants, or say why not: never off the live tree (an estate copy,
    a worktree or a benchmark), never with nothing due, never beside a running one. `spawn(argv, log)` is the
    seam tests use."""
    import subprocess
    import sys
    if live is None:
        from adaptive_apex.governance import live_tree as LT
        live = LT.is_live_tree(str(repo))
    if not live:
        return False, "not the live tree (an estate copy, a worktree or a benchmark): no renewal is started"
    if n_due <= 0:
        return False, "nothing is due"
    cur = running_rerun(repo)
    if cur is not None:
        return False, f"a renewal is running (pid {cur.get('pid')}, {str(cur.get('commit'))[:12]})"
    argv = [python or sys.executable, os.path.join(str(repo), "scripts", "run_ruled_behaviour.py"), "--due",
            "--commit", "HEAD", "--prereg", RERUN_PREREG, "--record", RERUNS, "--state", RERUN_STATE,
            "--workers", "2", "--run-on", run_on]
    log = os.path.join(str(repo), RERUN_LOG)
    if spawn is not None:
        spawn(argv, log)
        return True, f"{n_due} plant(s) due"
    os.makedirs(os.path.dirname(log), exist_ok=True)
    fh = open(log, "a", encoding="utf-8")
    kw = {"cwd": str(repo), "stdout": fh, "stderr": subprocess.STDOUT, "stdin": subprocess.DEVNULL,
          "env": dict(os.environ, PYTHONIOENCODING="utf-8")}
    if os.name == "nt":
        try:
            subprocess.Popen(argv, creationflags=_DETACHED | _BELOW_NORMAL, **kw)
        except OSError:            # the job forbids breakaway: start it detached inside the job
            subprocess.Popen(argv, creationflags=(_DETACHED & ~0x01000000) | _BELOW_NORMAL, **kw)
    else:
        subprocess.Popen(argv, start_new_session=True, **kw)
    return True, f"{n_due} plant(s) due; started detached, log {log}"
