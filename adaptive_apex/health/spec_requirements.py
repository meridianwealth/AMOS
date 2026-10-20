"""Requirements DERIVED from the three loop specs — by node, station and
ruling id, not by `.py` path (build order line 7 = item 7; 2026-09-18).

THE GAP, NAMED (R3). H35a's derivation (`health/spec_scope.py`) grades a
governing spec by the `.py` PATHS its text happens to mention. The
creation, testing and prospecting specs name nodes, stations and ruling
ids and almost no module paths, so H35a reports "designed-absent 0;
unclaimed packages 0" while — measured on 2026-09-18 — 6 of 95 ruled
mechanisms are cited nowhere in code and 30 of 95 are pinned by no test.
That is the miss class the H35a amendment itself names ("derivation
scope narrower than governance scope") reappearing one level down. What
the estate did in the gap's absence: `scripts/mc_learning_wire_audit.py`
graded 25 HAND-LISTED edges, run by a human on demand, covering 9 ruling
ids of 95.

THE MECHANISM. The requirement set is derived from each spec's OWN
structure every run — a ruling added to a spec tomorrow enters the graded
set with no edit anywhere (derive-never-hand-maintain, H35a's rule):
  rulings   every `R-CL-n`, `T-Rn`, `P-Rn`, `M-Rn` id, anchored at its
            definition line (the key that carries its value/basis, or the
            running-list row); status WITHDRAWN/REVISED read in place
            (P-R41 is withdrawn; a withdrawn ruling with no code is
            correct, never a gap);
  nodes     the creation spec's `- id:` list; the testing and prospecting
            specs' keys that carry a `canonical:` name (field or comment);
  stations  the creation spec's checklist_fields_by_station keys.
Edges are counted in the meta block and NOT graded — an edge's grade is
the learning-wire audit's question, answered there by symbol.

THE GRADES and the evidence behind each (all recorded on the row):
  ABSENT    the id / node name appears in no `.py` under adaptive_apex,
            scripts, tools (docstrings and comments count as citations —
            PRESENT is a weak grade and says so);
  PRESENT   cited in >= 1 code file, file:line kept;
  WIRED     pinned by a test under tests/, OR cited in a module a
            standing loop reaches (the learning-wire audit's import
            closure — the ONE walker, never a fourth copy). Both channels
            are recorded separately because they diverge (R-CL-20: 9
            code files, 0 tests);
  MEASURED  WIRED by reach AND the reaching loop's own progress ledger
            has rows — the loop that carries it has run. This is weaker
            than the audit's per-store MEASURED and is labelled so.
The register (`governance/ruling_register`) is consulted for status and
text; it carries no id->code map and cannot hold T-R/P-R/M-R ids by its
own format, so the map is derived by scan and the register's scope gap is
itself a finding (G12).

GUARDS (each earned in this estate): MIRROR — this module and its own
test are excluded by resolved path and the exclusion count is ASSERTED;
SILENT PASS — an empty derivation REFUSES to report, and every run prints
requirements derived N from M specs; WITHDRAWN — read, never filed.

FINDINGS, PROVISIONAL on the first pass (the H65 precedent): an ABSENT
in-force ruling or node files G8 with a real Locator whose files[] is
the spec anchor (a finding without a locator is a complaint, H27); the
register's scope gap files one G12; the unpinned and unreached lists are
REPORTED on the JSON and the report line, not filed — thirty work orders
against a WIP cap of eight would bury the six that matter, and whether
"unpinned" is a work order is the operator's call.

DETERMINISM: no clock; `run_on` is threaded. Read-only on every store
but its own JSON.

CL-312 (F20-HEALTH-ESTATE, 2026-10-19; research/R-CL312-citation-site.md).
THE GAP, NAMED: the unit of reach was a TOKEN IN TEXT. `_needles` matched a
station's bare name anywhere in a file and `scan_citations` kept the first
match, so a docstring saying "the nested regime test module applies the
weights, not this module" in a closure module graded that station REACHED and
MEASURED — twice on 2026-10-17, from one fold's prose. The I12 fix of
2026-10-02 narrowed WHICH files count (the closure) and never WHAT counts in a
file; the estate's own closure walker (`governance/import_closure.py`) had
already said why: "grep finds the word in a docstring and calls it an
import". What the estate did in the gap's absence: a session re-worded two
true sentences to keep a check green.

THE MECHANISM — a SITE has a kind, read from the AST, never from the text:
  reference  an identifier the AST holds (a Name, an Attribute, a def or
             class name, an argument, a keyword, an import alias or dotted
             part), the file's own module stem, or a non-docstring string
             constant EXACTLY equal to the token (a key);
  citation   a docstring, a comment, or a string constant that merely
             CONTAINS the token among other words.
A name is DECLARED when it is a module stem or a def/class name anywhere under
the code roots (never under tests): the only things an import or a call can
reach. For a node or station, a DECLARED name is reached only by a reference
in the closure, and the prose sites it has there are listed on the row as
`prose_in_closure` — the documented absence is on the record, never a reach.
A name NOTHING declares (`not_ready_remedy`, `family_conventions`: twelve of
the live nodes) keeps the citation channel this docstring invites — the
implementing module cites it — and its row says `reach_basis: citation`. A
ruling id has no callable form; every reached ruling reads `reach_basis:
citation`, stated, and is the declared LIMIT. A test pins a declared name by
a reference and an undeclared one by a citation, the same rule.

THE KNOWN LIMIT, pinned in the permissive direction: an exact-key string in
a reached module is a reference (`"spec_ensemble"` in a vocabulary tuple
would count if that module were in a closure; measured on
`health/benchmark.py:821`, which is in none). A string that contains the
token with other words is a citation, however the token sits in it.

Measured on 2026-10-19 (research note §10): the rule moves ZERO live grades
on that day's tree — the two sentences that produced the fault had already
been re-worded — and the two stations nothing calls stay TESTED; the gate
`scripts/mc_cl312_citation_site.py` is the evidence that the next sentence
cannot move a grade. `PROSE_REACHES_DECLARED` and `STRING_REFERENCE_RULE`
below are the gate's plant seams and nothing else reads them.
"""

from __future__ import annotations

import ast
import bisect
import io
import json
import re
import subprocess
import tokenize
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.health.capability import capability_finding, capability_receipt
from adaptive_apex.health.finding import Locator
from adaptive_apex.health.spec_scope import discover_specs

SELF = Path(__file__).resolve()
OUT_RELPATH = "data/health/spec_requirements.json"
LOOP_OF_PREFIX = {"amos_creation_loop": "creation",
                  "amos_testing_loop": "testing",
                  "amos_edge_prospecting": "prospecting"}
#: The loops' own progress ledgers (run_health_checker.LOOP_LEDGERS' spine).
LOOP_LEDGER = {"creation": "data/loop_state/bg_progress.jsonl",
               "testing": "data/tester/loop_progress.jsonl",
               "prospecting": "data/prospecting/loop_progress.jsonl"}
CODE_ROOTS = ("adaptive_apex", "scripts", "tools")
#: `_` is a word character, so a bare \b misses `T-R8_exchange_rates`.
ID_RE = re.compile(r"(?<![A-Za-z0-9_-])(R-CL-\d+|T-R\d+|P-R\d+|M-R\d+)(?![0-9])")
#: CL-312 plant seams, read by the gate only. True: a citation in the closure
#: reaches a DECLARED name — the rule before 2026-10-19. "contains": a string
#: that merely contains the token is a reference — the permissive mistake.
PROSE_REACHES_DECLARED = False
STRING_REFERENCE_RULE = "exact"
#: `string` is a non-docstring string constant WITH whitespace: graded as a
#: citation, kept apart so the contains-string plant can reach it.
SITE_KINDS = ("reference", "key", "string", "citation")
CONTAINER_KEYS = {"meta", "self_resolved_rulings", "additional_rulings_from_monte_carlo",
                  "rulings_in_chat_running_list", "evidence_this_loop_delivers_to_pending_rulings",
                  "checklist_fields_by_station", "nodes", "edges", "stages",
                  "build_order_when_authorised", "calibration_run_before_spawner"}


@dataclass(frozen=True)
class Requirement:
    req_id: str
    kind: str            # ruling | node | station
    loop: str
    label: str
    spec_file: str
    spec_line: int
    spec_anchor: str
    status: str          # IN_FORCE | WITHDRAWN
    grade_hint: str = ""


# ------------------------------------------------------------ derivation

def _loop_of(name: str) -> Optional[str]:
    for prefix, loop in LOOP_OF_PREFIX.items():
        if name.startswith(prefix):
            return loop
    return None


def derive_from_text(name: str, text: str, loop: str) -> Tuple[List[Requirement], dict]:
    lines = text.splitlines()
    reqs: List[Requirement] = []
    seen_rulings: Dict[str, int] = {}
    edges = 0
    in_nodes = False
    in_stations = False
    for i, raw in enumerate(lines, 1):
        line = raw.rstrip()
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        # ---- ruling definitions: a key `T-R8_x:` / `P-R37:` / a list row `- R-CL-14 (`
        # DEFECT FOUND BY THE FIRST LIVE PROBE, KEPT AS A NOTE: the rule
        # "id followed by ':' or '(alias'" missed the v24 amendment's rows
        # (`- "R-CL-28 simplicity gate ..."`) — 24 of 30 creation rulings
        # derived. A definition is the id as the FIRST token of the line;
        # a cross-citation inside prose never is.
        m_key = re.match(r"^\s*-?\s*\"?((?:R-CL-\d+|T-R\d+|P-R\d+|M-R\d+))(?:_[A-Za-z0-9_]+)?\"?(?=[\s:\"]|$)", line)
        if m_key:
            rid = m_key.group(1)
            if rid not in seen_rulings:
                seen_rulings[rid] = i
                withdrawn = ("WITHDRAWN" in line.upper()
                             or "v1 wording is withdrawn" in line.lower())
                key = re.sub(r"^\s*-?\s*\"?", "", line).split(":")[0].strip('" ')
                reqs.append(Requirement(
                    req_id=f"{loop}.ruling.{rid}", kind="ruling", loop=loop,
                    label=stripped[:160], spec_file=name, spec_line=i,
                    spec_anchor=key, status="WITHDRAWN" if withdrawn else "IN_FORCE"))
            continue
        # ---- creation nodes and stations
        m_top = re.match(r"^([A-Za-z0-9_]+):\s*(#.*)?$", line)
        if m_top:                      # a trailing comment does not unmake a key
            key = m_top.group(1)
            in_nodes = key == "nodes"
            in_stations = key == "checklist_fields_by_station"
        if in_nodes and re.match(r"^\s*-\s*id:\s*", line):
            nid = line.split("id:", 1)[1].strip()
            label = ""
            for j in range(i, min(i + 3, len(lines))):
                if "label:" in lines[j]:
                    label = lines[j].split("label:", 1)[1].strip()
            grade = ""
            for j in range(i, min(i + 4, len(lines))):
                if re.match(r"^\s*grade:", lines[j]):
                    grade = lines[j].split("grade:", 1)[1].strip().strip('"')
            reqs.append(Requirement(req_id=f"{loop}.node.{nid}", kind="node",
                                    loop=loop, label=label, spec_file=name,
                                    spec_line=i, spec_anchor=f"nodes.{nid}",
                                    status="IN_FORCE", grade_hint=grade))
            continue
        if in_stations and indent > 0 and ":" in stripped and not stripped.startswith("-"):
            sid = stripped.split(":", 1)[0].strip()
            reqs.append(Requirement(req_id=f"{loop}.station.{sid}", kind="station",
                                    loop=loop, label=stripped[:120], spec_file=name,
                                    spec_line=i, spec_anchor=f"checklist_fields_by_station.{sid}",
                                    status="IN_FORCE"))
            continue
        if stripped.startswith("- [") and "edges" in "".join(lines[max(0, i - 40):i]):
            edges += 1
        # ---- testing / prospecting: a key carrying a canonical name
        m_can = re.match(r"^(\s*)([A-Za-z0-9_]+):\s*(?:.*?)#\s*canonical:\s*(.+)$", line)
        m_field = (re.match(r"^(\s*)([A-Za-z0-9_]+):\s*(#.*)?$", line)
                   and i < len(lines) and re.match(r"^\s*canonical:\s*(.+)$", lines[i]))
        if loop != "creation" and (m_can or m_field):
            if m_can:
                key, canon = m_can.group(2), m_can.group(3).strip()
            else:
                key = re.match(r"^\s*([A-Za-z0-9_]+):", line).group(1)
                canon = re.match(r"^\s*canonical:\s*(.+)$", lines[i]).group(1).strip()
            if key in CONTAINER_KEYS or key.startswith("anchor_"):
                continue
            if "->" in canon:
                edges += 1
            reqs.append(Requirement(req_id=f"{loop}.node.{key}", kind="node",
                                    loop=loop, label=canon[:160], spec_file=name,
                                    spec_line=i, spec_anchor=key, status="IN_FORCE"))
    return reqs, {"edges": edges}


def derive_requirements(repo_root) -> Tuple[List[Requirement], dict]:
    repo = Path(repo_root)
    specs = [s for s in discover_specs(str(repo)) if _loop_of(s.name)]
    out: Dict[str, Requirement] = {}
    meta = {"specs_read": 0, "specs_in_force": 0, "edges": 0, "by_loop": {}}
    for s in specs:
        meta["specs_read"] += 1
        if not s.in_force:
            continue
        meta["specs_in_force"] += 1
        loop = _loop_of(s.name)
        text = Path(s.path).read_text(encoding="utf-8", errors="replace")
        reqs, m = derive_from_text(s.name, text, loop)
        meta["edges"] += m["edges"]
        for r in reqs:
            out.setdefault(r.req_id, r)      # first definition wins (base spec first)
    reqs = sorted(out.values(), key=lambda r: (r.loop, r.kind, r.req_id))
    for r in reqs:
        meta["by_loop"].setdefault(r.loop, {}).setdefault(r.kind, 0)
        meta["by_loop"][r.loop][r.kind] += 1
    # SILENT-PASS GUARD, scoped (found by test_health_full_assurance's
    # degraded planted world): a root with NO loop spec in force is a scope
    # fact — 0 of 0, reported like H35a reports it — not a failed parse.
    # The guard fires when specs ARE in force and nothing derived: that is
    # the parse silently narrowing, the H33 miss class, and it refuses.
    if not reqs and meta["specs_in_force"] > 0:
        raise RuntimeError("spec requirements: derived NOTHING from "
                           f"{meta['specs_in_force']} loop spec(s) in force — "
                           "refusing to report a clean run on an empty "
                           "derivation (silent-pass guard)")
    return reqs, meta


# ------------------------------------------------------------- evidence

def _py_files(repo: Path, roots: Sequence[str], exclude: Sequence[Path]
              ) -> Tuple[List[Path], int]:
    out, fired = [], 0
    ex = {p.resolve() for p in exclude}
    for root in roots:
        base = repo / root
        if not base.exists():
            continue
        for f in base.rglob("*.py"):
            if "__pycache__" in f.parts or "legend" in f.parts or "legacy" in f.parts:
                continue
            if f.resolve() in ex:
                fired += 1
                continue
            out.append(f)
    return out, fired


def _needle_words(req: Requirement) -> Tuple[List[str], List[str]]:
    """The tokens a requirement is cited by: (words, ruling ids)."""
    if req.kind == "ruling":
        return [], [req.req_id.rsplit(".", 1)[1]]
    name = req.req_id.rsplit(".", 1)[1]
    words = {name}
    for tok in re.findall(r"\b[a-z_]+\.([a-z_]{4,})\b", req.label):
        words.add(tok)
    ids = ID_RE.findall(req.label)
    m = re.match(r"^(T\d)_", name)
    if m:
        words.add(m.group(1))
    return sorted(words), ids


def _needles(req: Requirement) -> List[re.Pattern]:
    """What counts as a citation. A ruling: its id. A node/station: its
    key, the mechanism id its canonical line names (`fabric.bucket_
    vindication` -> `bucket_vindication`), any ruling id on that line,
    and for a `T0_shadow`-style stage key the stage token `T0`. A node
    whose name is prose and whose module cites none of these reads
    ABSENT — and the finding it files asks for exactly that citation.
    WHERE the token sits is `file_sites`' question (CL-312), not this."""
    words, ids = _needle_words(req)
    pats = [re.compile(r"(?<![A-Za-z0-9])" + re.escape(w) + r"(?![A-Za-z0-9])")
            for w in words]
    pats += [re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(i) + r"(?![0-9])")
             for i in ids]
    return pats


def _exact_needles(req: Requirement) -> List[re.Pattern]:
    """A key string is a reference only when it IS the token (CL-312)."""
    words, ids = _needle_words(req)
    return [re.compile(r"(?m)^" + re.escape(t) + r"$") for t in words + ids]


# ------------------------------------------------- CL-312: sites, not text

def file_sites(path: Path) -> List[Tuple[str, int, str]]:
    """Every place a token can sit in a `.py` file, each with its KIND:
    ``reference`` (an identifier the AST holds, or the file's own stem),
    ``key`` (a non-docstring string constant with no whitespace — a
    reference only when it equals the token exactly), ``string`` (a
    non-docstring string with whitespace: a sentence, graded as a citation)
    or ``citation`` (a docstring, a comment). A file that does not parse is
    one citation: nothing in it can be proven a reference."""
    try:
        src = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    out: List[Tuple[str, int, str]] = [("reference", 1, path.stem)]
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return [("citation", 1, src)]
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", None) or []
            first = body[0] if body else None
            if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                docstrings.add(id(first.value))
    for node in ast.walk(tree):
        ln = getattr(node, "lineno", 1) or 1
        if isinstance(node, ast.Name):
            out.append(("reference", ln, node.id))
        elif isinstance(node, ast.Attribute):
            out.append(("reference", ln, node.attr))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.append(("reference", ln, node.name))
        elif isinstance(node, ast.arg):
            out.append(("reference", ln, node.arg))
        elif isinstance(node, ast.keyword) and node.arg:
            out.append(("reference", ln, node.arg))
        elif isinstance(node, ast.alias):
            out.extend(("reference", ln, part) for part in node.name.split("."))
            if node.asname:
                out.append(("reference", ln, node.asname))
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.extend(("reference", ln, part) for part in node.module.split("."))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if id(node) in docstrings:
                out.append(("citation", ln, node.value))
            else:
                value = node.value.strip()
                out.append(("key" if value and not re.search(r"\s", value) else "string",
                            ln, value if value else node.value))
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT:
                out.append(("citation", tok.start[0], tok.string))
    except (tokenize.TokenError, SyntaxError, IndentationError):
        pass
    return out


def declared_names(files: Sequence[Path]) -> set:
    """Names an import or a call can reach: module stems and def/class
    names under the files given (the code roots, never tests)."""
    names = set()
    for f in files:
        names.add(f.stem)
        try:
            tree = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
        except (OSError, SyntaxError, ValueError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(node.name)
    return names


class _Blob:
    """Chunks joined by newlines, with a map back to source lines."""
    __slots__ = ("text", "starts", "lines")

    def __init__(self, chunks: Sequence[Tuple[int, str]]):
        parts, starts, lines, pos = [], [], [], 0
        for l, t in chunks:
            parts.append(t)
            starts.append(pos)
            lines.append(l)
            pos += len(t) + 1
        self.text = "\n".join(parts)
        self.starts = starts
        self.lines = lines

    def find(self, pat: re.Pattern) -> Optional[int]:
        m = pat.search(self.text)
        if not m:
            return None
        return self.lines[max(bisect.bisect_right(self.starts, m.start()) - 1, 0)]


class _Compiled:
    """One file's sites, as four searchable blobs with line maps."""
    __slots__ = ("ref", "key", "string", "cit")

    def __init__(self, sites: Sequence[Tuple[str, int, str]]):
        self.ref = _Blob([(l, t) for k, l, t in sites if k == "reference"])
        self.key = _Blob([(l, t) for k, l, t in sites if k == "key"])
        self.string = _Blob([(l, t) for k, l, t in sites if k == "string"])
        self.cit = _Blob([(l, t) for k, l, t in sites if k == "citation"])

    def site_of(self, pats: Sequence[re.Pattern], exact: Sequence[re.Pattern]
                ) -> Optional[Tuple[str, int]]:
        """The STRONGEST site for one requirement, or None: a reference
        anywhere in the file outranks a citation anywhere in it."""
        for pat in pats:
            ln = self.ref.find(pat)
            if ln is not None:
                return "reference", ln
        for pat in exact:                       # a key that IS the token
            ln = self.key.find(pat)
            if ln is not None:
                return "reference", ln
        if STRING_REFERENCE_RULE == "contains":  # the plant: any string containing it
            for pat in pats:
                for blob in (self.key, self.string):
                    ln = blob.find(pat)
                    if ln is not None:
                        return "reference", ln
        for pat in pats:
            for blob in (self.key, self.string, self.cit):
                ln = blob.find(pat)
                if ln is not None:
                    return "citation", ln
        return None


def scan_sites(files: Sequence[Path], reqs: Sequence[Requirement], repo: Path
               ) -> Dict[str, Dict[str, List[str]]]:
    """Per requirement, ``{"reference": [file:line], "citation": [file:line]}``
    — one entry per file, its strongest site (CL-312)."""
    needles = {r.req_id: (_needles(r), _exact_needles(r)) for r in reqs}
    hits: Dict[str, Dict[str, List[str]]] = {r.req_id: {"reference": [], "citation": []}
                                             for r in reqs}
    for f in files:
        sites = file_sites(f)
        if not sites:
            continue
        comp = _Compiled(sites)
        rel = f.relative_to(repo).as_posix()
        for rid, (pats, exact) in needles.items():
            got = comp.site_of(pats, exact)
            if got:
                hits[rid][got[0]].append(f"{rel}:{got[1]}")
    return hits


def scan_citations(files: Sequence[Path], reqs: Sequence[Requirement], repo: Path
                   ) -> Dict[str, List[str]]:
    """The flat citation list (every site kind), kept for its callers; the
    kind is `scan_sites`' answer."""
    sites = scan_sites(files, reqs, repo)
    return {rid: s["reference"] + s["citation"] for rid, s in sites.items()}


def _module_of(rel: str) -> Optional[str]:
    if rel.startswith("adaptive_apex/") and rel.endswith(".py"):
        return rel[:-3].replace("/", ".")
    return None


def _git_head(repo: Path) -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(repo),
                              capture_output=True, text=True, timeout=10).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def _store_rows(repo: Path, rel: str) -> int:
    p = repo / rel
    if not p.exists():
        return 0
    return sum(1 for l in p.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip())


def _in_closure(ref: str, closure: set, closure_files: Optional[set]) -> bool:
    path = ref.split(":")[0]
    return (_module_of(path) in closure) or (
        path.startswith("scripts/") and (closure_files is None or path in closure_files))


def grade_all(reqs: Sequence[Requirement], *, code_hits: Mapping[str, List[str]],
              test_hits: Mapping[str, List[str]], closure: set,
              ledger_rows: Mapping[str, int],
              closure_files: Optional[set] = None,
              code_sites: Optional[Mapping[str, Mapping[str, List[str]]]] = None,
              test_sites: Optional[Mapping[str, Mapping[str, List[str]]]] = None,
              declared: Optional[set] = None) -> List[dict]:
    """I12 HC-WIRED-REACH (2026-10-02). WIRED means REACHED: cited in a
    module, or a script, that a standing loop's import closure holds. Two
    things changed. A citation in ANY script used to count as reached, so a
    one-off study that mentioned a ruling wired it; a script now counts only
    when it is in the closure (``closure_files``). And a requirement pinned
    by a test but reached by nothing used to grade WIRED; it is TESTED, a
    grade of its own below WIRED — built and checked, and run by nothing.
    ``closure_files`` left None keeps the old script rule, for a caller that
    has no file set to give.

    CL-312 (2026-10-19): with ``code_sites``, ``test_sites`` and ``declared``
    given, reach is by SITE KIND — a DECLARED node or station is reached only
    by a ``reference`` in the closure and its prose sites there are listed as
    ``prose_in_closure``; an undeclared one, or a ruling, by any site, and the
    row's ``reach_basis`` says which. Left None (a caller with flat hits
    only) the rule is the text rule of before, and ``reach_basis`` reads
    ``unclassified`` so no reader mistakes it for the site rule."""
    rows = []
    sited = code_sites is not None
    declared = declared or set()
    for r in reqs:
        name = r.req_id.rsplit(".", 1)[1]
        code = list(code_hits.get(r.req_id, []))
        tests = list(test_hits.get(r.req_id, []))
        is_decl = bool(sited and r.kind != "ruling" and name in declared)
        prose_in_closure: List[str] = []
        if sited:
            cs = code_sites.get(r.req_id, {}) if code_sites else {}
            ts = test_sites.get(r.req_id, {}) if test_sites else {}
            refs, cits = list(cs.get("reference", [])), list(cs.get("citation", []))
            trefs, tcits = list(ts.get("reference", [])), list(ts.get("citation", []))
            code, tests = refs + cits, trefs + tcits
            by_ref = [c for c in refs if _in_closure(c, closure, closure_files)]
            cit_in = [c for c in cits if _in_closure(c, closure, closure_files)]
            if r.kind == "ruling":
                reached = by_ref + cit_in
                basis = "citation" if reached else "none"
            else:
                by_cit = cit_in if (not is_decl or PROSE_REACHES_DECLARED) else []
                reached = by_ref or by_cit
                basis = "reference" if by_ref else ("citation" if by_cit else "none")
                if is_decl:
                    tests = trefs                  # a declared name is pinned by a reference
                    if not by_ref:
                        prose_in_closure = cit_in
        else:
            reached = [c for c in code if _in_closure(c, closure, closure_files)]
            basis = "unclassified"
            refs, cits = [], []
        if r.status != "IN_FORCE":
            grade = "WITHDRAWN"
        elif not code:
            grade = "ABSENT"
        elif reached and ledger_rows.get(r.loop, 0) > 1:
            grade = "MEASURED"
        elif reached:
            grade = "WIRED"
        elif tests:
            grade = "TESTED"
        else:
            grade = "PRESENT"
        rows.append({
            "req_id": r.req_id, "kind": r.kind, "loop": r.loop, "label": r.label,
            "spec_file": r.spec_file, "spec_line": r.spec_line,
            "spec_anchor": r.spec_anchor, "status": r.status,
            "grade_hint": r.grade_hint, "grade": grade,
            "code_refs": code[:12], "test_refs": tests[:12],
            "reference_refs": refs[:12], "citation_refs": cits[:12],
            "reach_basis": basis if grade in ("WIRED", "MEASURED") or basis == "unclassified"
            else "none",
            "declared": is_decl if sited else None,
            "prose_in_closure": prose_in_closure[:12],
            "reached_by_standing_loop": bool(reached),
            "pinned_by_test": bool(tests),
            "loop_ledger_rows": ledger_rows.get(r.loop, 0),
        })
    return rows


# ------------------------------------------------------------- the report

def requirements_report(run_on: str, repo_root, *, out_relpath: str = OUT_RELPATH,
                        out_path=None) -> Tuple[list, list, dict]:
    """``out_path`` (I02 HC-BOUNDARY, 2026-10-02): where the derived table is
    written, when the caller holds its own health root. Left None the table
    goes to ``repo_root / out_relpath`` as before. The nightly's caller now
    passes its ``health_root``: a run handed a temporary health root over the
    real repo used to write the LIVE table regardless, which is how eight
    suite tests wrote the live store."""
    repo = Path(repo_root)
    reqs, meta = derive_requirements(repo)
    own_test = repo / "tests" / "test_health_spec_requirements.py"
    code_files, fired = _py_files(repo, CODE_ROOTS, exclude=[SELF])
    test_files, fired_t = _py_files(repo, ("tests",), exclude=[own_test])
    # The guard must fire exactly once where this module is inside the
    # scanned repo (the estate), and exactly zero times in a planted repo
    # that cannot contain it — an expectation that ignores where the scan
    # ran would refuse every planted world (found by this module's own
    # first planted test).
    expect = 1 if SELF.is_relative_to(repo.resolve()) else 0
    expect_t = 1 if own_test.exists() else 0
    if fired != expect or fired_t != expect_t:
        raise RuntimeError(f"spec requirements: mirror guard fired {fired}/{fired_t}x "
                           f"(expected {expect}/{expect_t}) — refusing to report")
    code_sites = scan_sites(code_files, reqs, repo)
    test_sites = scan_sites(test_files, reqs, repo)
    code_hits = {rid: s["reference"] + s["citation"] for rid, s in code_sites.items()}
    test_hits = {rid: s["reference"] + s["citation"] for rid, s in test_sites.items()}
    declared = declared_names(code_files)
    try:
        from adaptive_apex.governance.import_closure import closure as _closure
        entries = [repo / "scripts" / n for n in (
            "loop_background.py", "loop_tester.py", "t0_parity_run.py",
            "t1_paper_run.py", "t2_live_run.py", "loop_fabric.py",
            "run_prospecting.py")]
        _files, modules = _closure([e for e in entries if e.exists()], repo,
                                   follow_subprocesses=False)
        closure = set(modules)
        closure_files = set()
        for f in _files:
            try:
                closure_files.add(f.relative_to(repo.resolve()).as_posix())
            except ValueError:
                pass
    except Exception as exc:
        closure, closure_files = set(), None
        meta["closure_error"] = f"{type(exc).__name__}: {exc}"[:160]
    ledger_rows = {loop: _store_rows(repo, rel) for loop, rel in LOOP_LEDGER.items()}
    rows = grade_all(reqs, code_hits=code_hits, test_hits=test_hits,
                     closure=closure, ledger_rows=ledger_rows,
                     closure_files=closure_files, code_sites=code_sites,
                     test_sites=test_sites, declared=declared)

    # ---- the register's own scope gap
    try:
        from adaptive_apex.governance import ruling_register as rr
        reg_ids = {x.ruling_id for x in rr.RULINGS}
    except Exception:
        reg_ids = set()
    spec_rcl = {r.req_id.rsplit(".", 1)[1] for r in reqs
                if r.kind == "ruling" and r.req_id.rsplit(".", 1)[1].startswith("R-CL-")}
    rcl_missing = sorted(spec_rcl - reg_ids)
    unregistrable = sorted({r.req_id.rsplit(".", 1)[1] for r in reqs
                            if r.kind == "ruling" and not r.req_id.rsplit(".", 1)[1].startswith("R-CL-")})

    by_grade: Dict[str, int] = {}
    for row in rows:
        by_grade[row["grade"]] = by_grade.get(row["grade"], 0) + 1
    absent = [row for row in rows if row["grade"] == "ABSENT"]
    unpinned = [row["req_id"] for row in rows
                if row["grade"] in ("PRESENT", "WIRED", "MEASURED") and not row["pinned_by_test"]]
    unreached = [row["req_id"] for row in rows
                 if row["grade"] in ("PRESENT", "TESTED")]
    # CL-312: what each reached grade stands on, and the documented absences
    reach_basis_counts: Dict[str, Dict[str, int]] = {}
    for row in rows:
        if row["grade"] in ("WIRED", "MEASURED"):
            d = reach_basis_counts.setdefault(row["kind"], {})
            d[row["reach_basis"]] = d.get(row["reach_basis"], 0) + 1
    citation_reached = [row["req_id"] for row in rows
                        if row["kind"] != "ruling" and row["grade"] in ("WIRED", "MEASURED")
                        and row["reach_basis"] == "citation"]
    declared_prose_only = [row["req_id"] for row in rows if row["prose_in_closure"]]
    head = _git_head(repo)

    findings = []
    for row in absent:
        rid = row["req_id"]
        findings.append(replace(capability_finding(
            run_on=run_on, name=f"spec-req-{rid}", gap_class="G8",
            symptom=(f"{row['loop']} spec {row['kind']} {rid.rsplit('.', 1)[1]} "
                     f"({row['spec_file']}:{row['spec_line']}) is cited in NO "
                     "code file under adaptive_apex/scripts/tools — designed, "
                     "not implemented (or implemented without citing its ruling)"),
            evidence=[f"spec anchor {row['spec_file']}:{row['spec_line']} {row['spec_anchor']}",
                      f"scan: {len(code_files)} code files, {len(test_files)} test files; "
                      f"mirror guard fired {fired}/{fired_t}x",
                      f"label: {row['label'][:120]}"],
            decision={"choice": "create",
                      "what": f"implement or cite {rid.rsplit('.', 1)[1]} where it is carried",
                      "why": "H35a: a spec-designed capability with no implementation is ABSENT (G8)",
                      "how": "inventory --check first; build the gap (R3), cite the id in the module docstring",
                      "next_test": f"spec_requirements.json grades {rid} at least PRESENT"},
            loop=row["loop"].upper() + " LOOP"),
            locator=Locator(files=[f"{row['spec_file']}:{row['spec_line']}"],
                            spec_node=row["spec_anchor"],
                            rulings_in_force=([rid.rsplit(".", 1)[1]]
                                              if rid.rsplit(".", 1)[1] in reg_ids else []),
                            tests_that_pin_it=[], tests_to_turn_green=[],
                            dependents=[], lane="measurement", at_commit=head)))
    if rcl_missing or unregistrable:
        findings.append(capability_finding(
            run_on=run_on, name="spec-req-register-scope", gap_class="G12",
            symptom=(f"ruling_register carries no id->code map, cannot hold "
                     f"{len(unregistrable)} T-R/P-R/M-R ids by its own format, and "
                     f"lacks {rcl_missing} that the creation spec carries"),
            evidence=[f"register ids {len(reg_ids)}; spec R-CL ids {len(spec_rcl)}",
                      f"unregistrable families: {sorted({u.split('-')[0] + '-' + u.split('-')[1][0] for u in unregistrable})}"],
            decision={"choice": "escalate",
                      "what": "widen the register's id format or record the loop-spec rulings under it",
                      "why": "a ruling the register cannot hold cannot be superseded or withdrawn on the record",
                      "how": "governance act (R-GOV-1); not a build",
                      "next_test": "spec_requirements meta shows rcl_missing == []"}))

    line = (f"requirements derived {len(rows)} ({meta['by_loop']}) from "
            f"{meta['specs_in_force']} of {meta['specs_read']} loop specs; "
            f"grades {dict(sorted(by_grade.items()))}; ABSENT {len(absent)}; "
            f"unpinned {len(unpinned)}; unreached {len(unreached)}; register "
            f"missing {rcl_missing}")
    meta.update({"line": line, "by_grade": by_grade, "absent": [r["req_id"] for r in absent],
                 "unpinned": unpinned, "unreached": unreached,
                 "register_missing_rcl": rcl_missing, "unregistrable": unregistrable,
                 "scan": {"code_files": len(code_files), "test_files": len(test_files),
                          "mirror_guard_fired": [fired, fired_t]},
                 "closure_modules": len(closure), "ledger_rows": ledger_rows,
                 "head": head, "run_on": run_on,
                 "reach_basis_counts": reach_basis_counts,
                 "citation_reached": citation_reached,
                 "declared_prose_only_in_closure": declared_prose_only,
                 "declared_names": len(declared),
                 "site_rule": ("CL-312: a site is a REFERENCE (an identifier the AST holds, the "
                               "module's own stem, or a string constant exactly equal to the "
                               "token) or a CITATION (a docstring, a comment, or a string that "
                               "contains the token among other words); a name declared by a "
                               "module stem or a def/class under the code roots is reached only "
                               "by a reference in the closure, and its prose sites there are "
                               "listed as prose_in_closure; a name nothing declares, or a ruling "
                               "id, is reached by a citation and the row says reach_basis citation"),
                 "grade_basis": {
                     "ABSENT": "no citation in adaptive_apex/scripts/tools",
                     "PRESENT": "cited (docstrings and comments count)",
                     "TESTED": "pinned by a test; reached by nothing a standing loop runs (a declared name is pinned only by a test that references it)",
                     "WIRED": "reached in a module or script a standing loop holds: by a REFERENCE for a declared name, by a CITATION only for a name nothing declares or a ruling id — reach_basis on the row",
                     "MEASURED": "WIRED by reach AND the reaching loop's ledger has rows (weaker than the audit's per-store grade)",
                     "WITHDRAWN": "status read from the spec; never a gap"},
                 "provisional": ("first pass: ABSENT and the register gap are filed; "
                                 "unpinned/unreached are reported, not filed")})
    out = Path(out_path) if out_path is not None else repo / out_relpath
    out.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(out, json.dumps({"meta": meta, "requirements": rows}, indent=1,
                              sort_keys=True), encoding="utf-8")
    receipts = [capability_receipt(
        run_on=run_on, question_id="H35a.requirements",
        outcome="GREEN" if not absent else "AMBER", detail=line,
        inputs_note=f"loop specs via spec_scope.discover_specs; scan of "
                    f"{CODE_ROOTS} + tests; import closure of the 7 standing entries")]
    # I58 / CL-108 (2026-10-06): one receipt per ABSENT requirement, carrying
    # its finding's id — the nightly ROSTER the fix loop reads, as
    # capability.py already writes for its gaps. Without it a spec row had no
    # nightly signal of its own: its finding is filed once under a stable id,
    # so the loop could neither see it still firing nor see it clear. The
    # aggregate above stays first and is the roster's completion heartbeat.
    for f in findings:
        if f.symptom and str(f.finding_id).split("CAP-", 1)[-1].startswith("spec-req-") \
                and "register-scope" not in str(f.finding_id):
            receipts.append(capability_receipt(
                run_on=run_on, question_id="CAP.G8." + str(f.finding_id).split("CAP-", 1)[-1],
                outcome="AMBER", detail=f.symptom[:400],
                inputs_note="spec_requirements roster (one receipt per ABSENT requirement)",
                finding_id=f.finding_id))
    return receipts, findings, meta
