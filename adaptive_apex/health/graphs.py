"""The two graphs, built once. Build step 2 — deliberately early.

WHY THIS IS STEP 2 (build order rev 3): five consumers depend on these —
H27 locators, H30 origin grouping, the locator's dependents (blast radius),
S-R5's concurrency questions, and the ARCHITECTURE checker's reflexion
model — and H27's ``source_of_truth`` says locators are *"generated from the
traceability matrix and the code dependency graph ... never hand-typed"*.
Without this module, every finding is a complaint.

TWO GRAPHS, TWO EPISTEMIC KINDS — DO NOT MERGE THEM
----------------------------------------------------
* **TraceabilityMatrix** maps INTENT to CODE: spec node -> module(s) ->
  test(s). Built by scanning the repo at a stated commit. Reflexion-model
  substrate (Murphy-Notkin-Sullivan 2001, grade A).
* **MeasuredDependencyGraph** maps what RAN: which fact types each task
  read and wrote, derived from lineage records. MEASURED, never
  hand-declared (S-R5 ``dependency_graph_source``): concsim.py showed a
  graph missing 30% of edges produced false waste flags and missed a third
  of races (grade D, seeds in the module; reproduced on this machine
  2026-09-04). Declared edges are reconciled against evidence: declared
  without lineage -> flagged; observed without declared -> added.

DETERMINISM: no wall clock. Ticks and commits are threaded in. The lineage
recorder takes ``tick`` from its caller; the matrix takes ``at_commit``.

REUSE (no fourth copy): spec-side section edges belong to sectiongraph.py
(vault tool); this matrix maps SPEC-NODE->CODE, which nothing else owns —
checked via capability_inventory 2026-09-04: no module touches
'traceability' or a measured task graph.
"""

from __future__ import annotations

import ast
import json
import os
import re
from dataclasses import dataclass, field, asdict
from typing import Dict, Iterable, List, Optional, Set, Tuple

from . import HEALTH_DATA_DIR
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

LINEAGE_BASENAME = "lineage.jsonl"


# --------------------------------------------------------------------------
# Traceability matrix: spec node -> modules -> tests, at a commit.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class TraceRow:
    spec_node: str
    modules: List[str]
    tests: List[str]
    register_rows: List[str]


class TraceabilityMatrix:
    """spec node -> module(s) -> test(s) -> register rows, at ``at_commit``.

    The mapping heuristic is NAME EVIDENCE, stated so it can be judged:
    a spec node matches a module or test when the node's key terms appear
    in the file's path or top docstring. That under-matches sophisticated
    renames — which is correct for a reflexion substrate: an unmatchable
    node is ABSENT until someone writes the mapping down, never silently
    CONVERGENT.
    """

    def __init__(self, at_commit: str, repo_root: str = ".") -> None:
        if not at_commit:
            raise ValueError(
                "a matrix without a commit pin cannot support locator "
                "freshness (H28)")
        self.at_commit = at_commit
        self.repo_root = repo_root
        self._module_docs: Dict[str, str] = {}
        self._tests: List[str] = []
        self._scan()

    def _scan(self) -> None:
        pkg = os.path.join(self.repo_root, "adaptive_apex")
        for dirpath, dirnames, filenames in os.walk(pkg):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for fn in filenames:
                if not fn.endswith(".py"):
                    continue
                path = os.path.relpath(os.path.join(dirpath, fn),
                                       self.repo_root).replace(os.sep, "/")
                self._module_docs[path] = self._first_doc(
                    os.path.join(dirpath, fn))
        tdir = os.path.join(self.repo_root, "tests")
        if os.path.isdir(tdir):
            self._tests = sorted(
                "tests/" + fn for fn in os.listdir(tdir)
                if fn.startswith("test_") and fn.endswith(".py"))

    @staticmethod
    def _first_doc(path: str) -> str:
        try:
            with open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            return (ast.get_docstring(tree) or "").splitlines()[0].lower() \
                if ast.get_docstring(tree) else ""
        except (OSError, SyntaxError):
            return ""

    def row_for(self, spec_node: str, terms: Iterable[str],
                register_rows: Iterable[str] = ()) -> TraceRow:
        """Build the row for one spec node from its search terms."""
        low = [t.lower() for t in terms if t]
        mods = sorted(p for p, doc in self._module_docs.items()
                      if any(t in p.lower() or t in doc for t in low))
        tests = sorted(t for t in self._tests
                       if any(term in t.lower() for term in low))
        return TraceRow(spec_node=spec_node, modules=mods, tests=tests,
                        register_rows=sorted(register_rows))

    def modules(self) -> List[str]:
        return sorted(self._module_docs)

    def tests(self) -> List[str]:
        return list(self._tests)

    def resolves(self, path: str) -> bool:
        """Does a locator file entry point at a real file at this commit?
        Accepts 'path' or 'path:symbol'."""
        bare = path.split(":", 1)[0]
        return os.path.exists(os.path.join(self.repo_root, bare))


# --------------------------------------------------------------------------
# Lineage recording and the measured dependency graph.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class LineageEvent:
    tick: int          #: Threaded in by the caller; never a clock read here.
    task: str          #: e.g. "fabric.sentinel".
    action: str        #: "read" | "write".
    fact_type: str     #: e.g. "targeting_table".
    #: CL-236 (F22 third fold, 2026-10-16): WHO wrote the row — the writing
    #: script's file name and process id, stamped by the recorder. Provenance
    #: only: no graph reads it. Rows before 2026-10-16 carry none ("").
    run: str = ""

    def __post_init__(self) -> None:
        if self.action not in ("read", "write"):
            raise ValueError(f"action {self.action!r} is not read|write")


def _run_stamp() -> str:
    """The writing script and process: `loop_background.py:4242` for the
    creation loop, `mc_loop_stage_noop.py:...` for the no-op gate driving
    the same code. No clock (DETERMINISM above); no graph reads it."""
    import sys
    argv0 = os.path.basename(str((sys.argv or [""])[0])) or "<interactive>"
    return f"{argv0}:{os.getpid()}"


def _line_ranges(lines: Iterable[int]) -> List[List[int]]:
    out: List[List[int]] = []
    for n in sorted(set(int(x) for x in lines)):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return out


class LineageRecorder:
    """Append-only lineage ledger. Loops (or their probes) call
    record_read/record_write; the graph is DERIVED, never declared.

    CL-236 (F22 third fold, 2026-10-16). Every row now names its writer
    (`run`), and a row that was never an observation (a planted harness
    wrote it into the live ledger) is retracted by a VOID record APPENDED to
    the same ledger: W3C PROV-DM's invalidation, by a new attributed
    activity; Helland 2015, "Corrections can be made but only by making new
    entries in the ledger". A void names 1-based file line ranges and the
    sha256 of exactly those lines' bytes; `events()` drops them only while
    the hash still matches, so a void never drops rows it did not inspect.
    `void_problems` lists any void that did not verify; `voided` counts the
    rows a read dropped."""

    VOID_KEY = "void"

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.root = root
        self.path = os.path.join(root, LINEAGE_BASENAME)
        self.void_problems: List[str] = []
        self.voided = 0

    def record(self, event: LineageEvent) -> None:
        os.makedirs(self.root, exist_ok=True)
        row = asdict(event)
        row["run"] = row.get("run") or _run_stamp()
        with open_append(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")

    def _raw_lines(self) -> List[bytes]:
        if not os.path.exists(self.path):
            return []
        with open(self.path, "rb") as fh:
            return fh.read().splitlines()

    @staticmethod
    def _digest(raw: List[bytes], ranges) -> Optional[str]:
        import hashlib
        h = hashlib.sha256()
        for r in ranges:
            a, b = int(r[0]), int(r[1])
            if a < 1 or b > len(raw) or a > b:
                return None
            for i in range(a, b + 1):
                h.update(raw[i - 1] + b"\n")
        return h.hexdigest()

    def void(self, lines: Iterable[int], *, rule: str, reason: str,
             voided_on: str) -> bool:
        """Retract rows by 1-based line number: one VOID row, appended; the
        rows it retracts stay where they are. A rule and a reason are
        required, because a retraction nobody can read the grounds of is a
        silent delete. Writes nothing and returns False when a void of the
        same ranges is already on the ledger."""
        if not str(reason or "").strip() or not str(rule or "").strip():
            raise ValueError("a VOID row must carry its rule and its reason")
        ranges = _line_ranges(lines)
        if not ranges:
            raise ValueError("a VOID row must name at least one line")
        raw = self._raw_lines()
        digest = self._digest(raw, ranges)
        if digest is None:
            raise ValueError(f"line ranges {ranges[:3]} lie outside the ledger")
        for line in _jsonl_rows.lines(raw):
            try:
                prev = json.loads(line).get(self.VOID_KEY)
            except (ValueError, AttributeError):
                continue
            if isinstance(prev, dict) and prev.get("lines") == ranges:
                return False
        row = {self.VOID_KEY: {"lines": ranges, "sha256": digest,
                               "rows": sum(b - a + 1 for a, b in ranges),
                               "rule": rule, "reason": reason,
                               "voided_on": voided_on, "run": _run_stamp()}}
        os.makedirs(self.root, exist_ok=True)
        with open_append(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
        return True

    def record_read(self, tick: int, task: str, fact_type: str) -> None:
        self.record(LineageEvent(tick, task, "read", fact_type))

    def record_write(self, tick: int, task: str, fact_type: str) -> None:
        self.record(LineageEvent(tick, task, "write", fact_type))

    def events(self) -> List[LineageEvent]:
        raw = self._raw_lines()
        rows: List[Tuple[int, dict]] = []
        dropped: Set[int] = set()
        self.void_problems, self.voided = [], 0
        from adaptive_apex.governance import jsonl_rows as _jr
        for n, line in enumerate(raw, 1):
            if not line.strip():
                continue
            # a line keeps its number n (the void ranges and _digest count
            # raw lines); a NUL run inside it splits into its row pieces
            for row in _jr.rows_from_text(line, f"{self.path} line {n}"):
                v = row.get(self.VOID_KEY)
                if v is None:
                    rows.append((n, row))
                    continue
                ranges = list(v.get("lines") or [])
                if not ranges or self._digest(raw, ranges) != v.get("sha256"):
                    self.void_problems.append(
                        f"void at line {n} ({v.get('rule')!r}) does not verify: "
                        "its lines changed or lie outside the ledger; NOT applied")
                    continue
                for r in ranges:
                    dropped.update(range(int(r[0]), int(r[1]) + 1))
        out = [LineageEvent(**r) for n, r in rows if n not in dropped]
        self.voided = sum(1 for n, _ in rows if n in dropped)
        return out


class MeasuredDependencyGraph:
    """Task-dependency edges derived from lineage: A -> B when B read a
    fact type that A wrote at or before B's read tick.

    Also the single-writer map: fact type -> producers. More than one
    producer is itself a finding (governance conformance check 5)."""

    def __init__(self, events: Iterable[LineageEvent]) -> None:
        self.events = sorted(events, key=lambda e: (e.tick, e.action))
        self.writers: Dict[str, Set[str]] = {}
        self.readers: Dict[str, Set[str]] = {}
        self.edges: Set[Tuple[str, str]] = set()
        self._derive()

    def _derive(self) -> None:
        latest_writer: Dict[str, Dict[int, str]] = {}
        for e in self.events:
            if e.action == "write":
                self.writers.setdefault(e.fact_type, set()).add(e.task)
                latest_writer.setdefault(e.fact_type, {})[e.tick] = e.task
        for e in self.events:
            if e.action != "read":
                continue
            self.readers.setdefault(e.fact_type, set()).add(e.task)
            writes = latest_writer.get(e.fact_type, {})
            eligible = [t for t in writes if t <= e.tick]
            if eligible:
                producer = writes[max(eligible)]
                if producer != e.task:
                    self.edges.add((producer, e.task))

    def depends_on(self, task: str) -> Set[str]:
        return {a for (a, b) in self.edges if b == task}

    def dependents_of(self, task: str) -> Set[str]:
        return {b for (a, b) in self.edges if a == task}

    def fact_dependents(self, fact_type: str) -> Set[str]:
        """Blast radius of a fact type: every task that reads it."""
        return set(self.readers.get(fact_type, set()))

    def single_writer_breaches(self) -> Dict[str, Set[str]]:
        return {f: w for f, w in self.writers.items() if len(w) > 1}

    def origin_of(self, tasks: Iterable[str]) -> Optional[str]:
        """H30: among tasks sharing a lineage, the one no other member
        depends on (transitively) — the origin the agent fixes first.
        Returns None when no single origin exists (cycle or disjoint)."""
        pool = set(tasks)
        if not pool:
            return None
        candidates = []
        for t in pool:
            others = pool - {t}
            # t is an origin if no other pool member is upstream of t.
            upstream = self._transitive_upstream(t)
            if not (upstream & others):
                candidates.append(t)
        return candidates[0] if len(candidates) == 1 else (
            sorted(candidates)[0] if candidates and not self._cyclic(pool)
            else None)

    def _transitive_upstream(self, task: str) -> Set[str]:
        seen: Set[str] = set()
        frontier = self.depends_on(task)
        while frontier:
            nxt: Set[str] = set()
            for t in frontier:
                if t not in seen:
                    seen.add(t)
                    nxt |= self.depends_on(t)
            frontier = nxt
        return seen

    def _cyclic(self, pool: Set[str]) -> bool:
        return any(t in self._transitive_upstream(t) for t in pool)

    # ---- S-R5 reconciliation of declared vs measured edges ----------------

    def reconcile_declared(self, declared: Iterable[Tuple[str, str]],
                           ) -> Dict[str, List[Tuple[str, str]]]:
        """Declared edge with no lineage evidence -> flagged. Observed edge
        with no declaration -> added (reported so the code can cite it)."""
        declared_set = set(declared)
        return {
            "declared_without_evidence": sorted(declared_set - self.edges),
            "observed_without_declaration": sorted(self.edges - declared_set),
        }
