"""Item 14 stages 3-5 — is each standing loop FILLING its ledgers, LEARNING
from its own ledger, and LEARNING from the other loops' — with "could
anything have come in?" asked FIRST at every stage. Build order line 10,
built 2026-09-18. Health spec anchor: learning_health_H32 (the DOUBLE_LOOP
lens; question ids H32.<loop>.stage3_filling / stage4_self / stage5_cross
sit beside the nine-learner questions `learning_health.py` carries).

THE GAP, NAMED (R3). Hussain's design (addendum 302 correction, verbatim):
"check if each loop is filling up their designated ledgers. then ...
whether each loop improvises each time it runs, so does it intake the
information in its own ledger everytime it runs. then ... if it also
learns from the other loops in the universe." Before this, stage 3 was
measured once by hand (addendum 302: "creation and fabric fill, the
tester partly"), stages 4 and 5 by a read of the code in chat, and the
DOUBLE_LOOP lens ran in the Sunday tier only — six nights in seven the
report said "not graded" and nothing filed (part 1b, `receipt_findings`).
What the estate did in the gap's absence: a loop that stopped filling, or
stopped reading, was found by a session noticing, never by the checker.

WHAT THIS MECHANISM DOES THAT NO CHECK REQUIRES. Every store a loop
touches is DERIVED from its import closure's path literals (never a hand
list — `lineage_probe`'s declared read/write tuples were measured stale
on 2026-09-18: the creation loop's declared writes omitted five stores
it had gained since 09-08), so a store a loop gains tomorrow is graded
tomorrow. Ownership is one convention (a data directory per loop, stated
below), not a list. Eligibility at stage 3 comes from the store's OWN
history across this checker's nightly snapshots: a store that filled in
most prior intervals where its loop ran is EXPECTED to fill; one that
never did is event-gated and its emptiness is a correct state that files
nothing (bg_passes grows on a pass, not on a run). Reads by reporting and
health modules inside a closure are OBSERVATION, not learning, and are
listed apart so a page rendering a store cannot read as a loop learning
from it. A `basis`-family field on a store's latest row is the estate's
own R1 provenance convention, and it is what stage 4 reads as "consumed
its own record" — a loop learns from itself when something it wrote says
what it rested on.

GRADES (per loop, one receipt per stage, DOUBLE_LOOP lens, SKIPPED where
the eligibility question answers "nothing could have come in"):
  stage3_filling   GREEN  every expected-to-fill own store filled since
                          the previous snapshot while the loop ran
                   AMBER  an expected-to-fill store did not
                   SKIPPED the loop did not run since the previous
                          snapshot, or fewer than MIN_INTERVALS of history
  stage4_self      GREEN  a provenance-carrying own store changed while
                          the loop ran (it consumed its record and wrote
                          what it rested on)
                   AMBER  the loop ran and no provenance-carrying store
                          changed (frozen in practice), or it carries no
                          provenance-carrying store at all
                   SKIPPED the loop did not run
  stage5_cross     GREEN  learning code in the closure reads a store of
                          EACH other loop, and those stores have rows
                   AMBER  reads only one other loop's stores
                   RED    reads none (observer reads do not count)
                   SKIPPED the other loops' stores are all empty

A-PRIORI NUMBERS, UNRULED, gate nothing beyond a receipt's colour:
FILL_SHARE = 0.5 (expected-to-fill = filled in at least half the prior
run intervals); MIN_INTERVALS = 2 (below it, stage 3 is INCONCLUSIVE).

GUARDS: mirror — this module's own snapshot store lives under
data/health, which no loop owns, so it can never grade itself as a loop
store; silent pass — a loop whose closure names ZERO stores raises, and
an entry script missing from disk raises. Determinism: run_on is threaded
in; the snapshot is keyed on it; a same-day re-run compares against the
previous DAY's snapshot, never its own.
"""

from __future__ import annotations

import ast
import json
import os
from collections import defaultdict
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from .ledger import CheckReceipt
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

#: The three standing loops: entry scripts (the runners they subprocess
#: included, as the learning-wire audit lists them), the data directories
#: each OWNS by convention, its progress ledger (the "did it run" signal),
#: and the component its stage receipts sit under.
LOOPS: Dict[str, dict] = {
    "creation": {
        "entries": ("scripts/loop_background.py",),
        "owns": ("data/loop_state", "data/trials"),
        "progress": "data/loop_state/bg_progress.jsonl",
        "component": (32, "Scorecard & forward lanes"),
    },
    "tester": {
        "entries": ("scripts/loop_tester.py", "scripts/t0_parity_run.py",
                    "scripts/t1_paper_run.py", "scripts/t2_live_run.py"),
        "owns": ("data/tester", "data/forward"),
        "progress": "data/tester/loop_progress.jsonl",
        "component": (38, "Telemetry store & verdict ledger"),
    },
    "fabric": {
        "entries": ("scripts/loop_fabric.py", "scripts/run_prospecting.py"),
        "owns": ("data/prospecting",),
        "progress": "data/prospecting/loop_progress.jsonl",
        "component": (16, "Frontier, fabric ledger, return router"),
    },
}

#: Modules whose reads are observation (a page, a checker), never learning.
OBSERVER_PREFIXES = ("adaptive_apex/reporting/", "adaptive_apex/health/")
#: CL-419 (F117, 2026-11-13): modules whose NAMING of a store is never a
#: learning read — the observers, and the governance layer, whose guards,
#: snapshots, censuses and classification tables name stores to govern them
#: (`live_stores.GUARDED` names 46 loop stores, measured). Before this, one
#: import of such a table made a loop read as learning from every store it
#: tabulated, with no read behind it (CL-418 was the same event the other
#: way). Their names are LISTED apart under `reads_observer`, never dropped.
#: The stated limit: a table outside these layers still reads as a read; on
#: 2026-11-13 every multi-loop store-naming module in the three closures was
#: a genuine reader (research/R-F117-stage-census-receipts.md section 5).
NOT_LEARNING_PREFIXES = OBSERVER_PREFIXES + ("adaptive_apex/governance/",)

#: data/ subdirectories that are caches, fixtures or the checker's own —
#: not ledgers any loop fills.
#: `plants` added 2026-10-02 (ledger addendum 514): the planted worlds the
#: MC gates write for their own runs are not a ledger any loop fills, and
#: a gate run an hour before the nightly had 26 new fields there that no
#: code reads - which is true, and is not the estate.
EXCLUDED_DATA_DIRS = frozenset({"cache", "markets", "backtests", "batches",
                                "receipts", "specifications", "infra_validation",
                                "calibration", "daemon", "plants"})
STORE_SUFFIXES = (".jsonl", ".json", ".yaml")


def census_walks(folder: str) -> bool:
    """Is `data/<folder>` walked by the store censuses at all? Every folder
    outside `EXCLUDED_DATA_DIRS` is; an excluded one only where it is one of
    `live_stores.FIXTURE_DIRS`, which may hold a live store (CL-414)."""
    if folder not in EXCLUDED_DATA_DIRS:
        return True
    from adaptive_apex.governance import live_stores as _live
    return folder in _live.FIXTURE_DIRS


def census_excludes(rel: str) -> bool:
    """Is the data file `rel` (repo-relative, forward slashes) outside the
    store censuses? CL-414 (F117, 2026-11-13): the exclusion read every file
    in an excluded folder as "not a ledger any loop fills", and the receipt
    chain is a live store in the `receipts` fixture folder (CL-404 classes it
    D), so it was in none of the four censuses that import this exclusion
    (this module, `store_liveness`, `row_integrity`, `store_invariants`). A
    file in a FIXTURE folder that `live_stores` says leaves git is a live
    store and is censused; everything else in an excluded folder stays out.
    Deliberately not "anything that leaves git": the vintage ledgers under
    `cache` (3,552 files, class E) and the daemon's pid files would flood the
    census, and neither folder is a fixture folder (measured 2026-11-13)."""
    parts = rel.replace("\\", "/").split("/")
    if len(parts) < 3 or parts[0] != "data" or parts[1] not in EXCLUDED_DATA_DIRS:
        return False
    from adaptive_apex.governance import live_stores as _live
    return not (parts[1] in _live.FIXTURE_DIRS and _live.leaves_git("/".join(parts)))

#: R1 provenance convention: a row that says what it rested on.
PROVENANCE_KEYS = frozenset({"basis", "fitted_from", "n_records", "evidence",
                             "provenance", "budget_basis", "index_basis"})

FILL_SHARE = 0.5          #: a priori, UNRULED
MIN_INTERVALS = 2         #: a priori, UNRULED
SNAPSHOT_BASENAME = "loop_stage_snapshots.jsonl"
REPORT_BASENAME = "loop_stages.json"


# ------------------------------------------------------------ derivation

def module_str_constants(tree: ast.AST) -> Dict[str, str]:
    """CL-472: the names a module binds to a string constant ONCE, at top
    level, and never re-binds anywhere — the only names it is sound to
    fold into a path chain (Wegman and Zadeck's constant propagation,
    restricted to its trivial single-definition case, so no flow analysis
    is needed). A second binding of the name anywhere in the module (an
    assignment, a for or with target, a function parameter, an import
    alias, a global or nonlocal statement) disqualifies it: such a name
    is left unknown, never guessed."""
    top: Dict[str, str] = {}
    for node in getattr(tree, "body", []):
        target = value = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            target, value = node.target, node.value
        if (isinstance(target, ast.Name) and isinstance(value, ast.Constant)
                and isinstance(value.value, str)):
            top[target.id] = value.value
    bindings: Dict[str, int] = defaultdict(int)
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            bindings[n.id] += 1
        elif isinstance(n, ast.arg):
            bindings[n.arg] += 1
        elif isinstance(n, ast.alias):
            bindings[n.asname or n.name.split(".")[0]] += 1
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            for name in n.names:
                bindings[name] += 1
    return {k: v for k, v in top.items() if bindings.get(k) == 1}


def _trailing_known(parts: Sequence[Optional[str]]) -> List[str]:
    """The trailing run of KNOWN parts: an unknown part in the middle of a
    path expression breaks adjacency, so only what follows it is a known
    suffix of the path. (Before CL-472 unknown parts were dropped wherever
    they stood, so join(root, "a", var, "b") read as the chain "a/b".)"""
    out: List[str] = []
    for p in parts:
        if p is None:
            out = []
        else:
            out.append(p.replace("\\", "/"))
    return out


def path_ends_with(path: str, suffix: str) -> bool:
    """`suffix` is a whole-component tail of `path`: "data/runs" ends
    with "runs" but "data/reruns" does not (a plain str.endswith says it
    does — CL-472's component-boundary fix)."""
    a = [x for x in path.replace("\\", "/").split("/") if x]
    b = [x for x in suffix.replace("\\", "/").split("/") if x]
    return bool(b) and len(b) <= len(a) and a[-len(b):] == b


def runtime_joined(path: str) -> Set[str]:
    """F117 / CL-1507: the store file names this file joins onto a RUNTIME
    part, `d / "index.jsonl"` or os.path.join(d, "index.jsonl") with `d`
    neither a constant nor a once-bound module name. These are the names a
    store directory plus a runtime component can place (`stores_named_by`'s
    family reading); a lone constant such as `Z = "twin.jsonl"` is not one."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            tree = ast.parse(fh.read())
    except (OSError, SyntaxError):
        return set()
    consts = module_str_constants(tree)

    def part(node) -> Optional[str]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Name) and node.id in consts:
            return consts[node.id]
        return None

    out: Set[str] = set()
    for n in ast.walk(tree):
        parts: List[Optional[str]] = []
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
            parts = [part(n.left), part(n.right)]
        elif isinstance(n, ast.Call):
            f = n.func
            if (isinstance(f, ast.Attribute) and f.attr == "join"
                    and isinstance(f.value, ast.Attribute) and f.value.attr == "path"):
                parts = [part(a) for a in n.args]
        if (len(parts) >= 2 and parts[-2] is None and parts[-1] is not None
                and "/" not in parts[-1].replace("\\", "/")
                and parts[-1].endswith(STORE_SUFFIXES)):
            out.add(parts[-1])
    return out


def path_literals(path: str) -> Tuple[Set[str], Set[str]]:
    """(chains, bare): `chains` are '/'-joined string constants from
    `a / "b" / "c"` and os.path.join(...) expressions, so a duplicate
    basename resolves by its directory; `bare` are lone string constants
    that look like a store file name. Since CL-472 a part may also be a
    module-level name bound once to a string (`module_str_constants`), so
    `os.path.join(root, "data", RUNS_DIRNAME)` reads as "data/runs"; a
    part that is neither is UNKNOWN and keeps only the known run after
    it."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            tree = ast.parse(fh.read())
    except (OSError, SyntaxError):
        return set(), set()
    chains: Set[str] = set()
    bare: Set[str] = set()
    consts = module_str_constants(tree)

    def part(node) -> Optional[str]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Name) and node.id in consts:
            return consts[node.id]
        return None

    def parts_in_div(node) -> List[Optional[str]]:
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            return parts_in_div(node.left) + parts_in_div(node.right)
        return [part(node)]

    for n in ast.walk(tree):
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
            parts = _trailing_known(parts_in_div(n))
            if len(parts) >= 2:
                chains.add("/".join(parts))
        elif isinstance(n, ast.Call):
            f = n.func
            if (isinstance(f, ast.Attribute) and f.attr == "join"
                    and isinstance(f.value, ast.Attribute) and f.value.attr == "path"):
                parts = _trailing_known([part(a) for a in n.args])
                if parts:
                    chains.add("/".join(parts))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            v = n.value.replace("\\", "/")
            if v.endswith(STORE_SUFFIXES):
                if "/" in v:
                    chains.add(v)
                else:
                    bare.add(v)
    # a one-component "chain" names no directory: it is a bare name, so a
    # duplicate basename resolves by directory or is reported ambiguous,
    # never matched to every store of that name (CL-472: join(d, NAME)
    # once NAME folds would otherwise claim every runs.jsonl in data/)
    for c in [c for c in chains if "/" not in c]:
        chains.discard(c)
        if c.endswith(STORE_SUFFIXES):
            bare.add(c)
    # a basename that is the tail of a chain in this file is not bare
    # (pin found 2026-09-18: every chain's last part was also listed bare)
    tails = {c.rsplit("/", 1)[-1] for c in chains}
    return chains, {b for b in bare if b not in tails}


def discover_stores(repo: str) -> Dict[str, List[str]]:
    """basename -> repo-relative paths of every ledger-like file under
    data/, the excluded directories left out except their live stores
    (`census_excludes`, CL-414)."""
    out: Dict[str, List[str]] = defaultdict(list)
    root = os.path.join(repo, "data")
    if not os.path.isdir(root):
        return {}
    for top in sorted(os.listdir(root)):
        if not census_walks(top) or not os.path.isdir(os.path.join(root, top)):
            continue
        for dirpath, _, files in os.walk(os.path.join(root, top)):
            for f in sorted(files):
                if f.endswith(STORE_SUFFIXES):
                    rel = os.path.relpath(os.path.join(dirpath, f), repo).replace("\\", "/")
                    if not census_excludes(rel):
                        out[f].append(rel)
    return dict(out)


def owner_of(rel: str) -> Optional[str]:
    for loop, spec in LOOPS.items():
        if any(rel.startswith(d + "/") for d in spec["owns"]):
            return loop
    return None


def stores_named_by(files: Iterable[str], repo: str, stores: Mapping[str, List[str]]
                    ) -> Tuple[Dict[str, Set[str]], List[str]]:
    """relpath -> set of files (repo-relative) naming it; plus the
    ambiguous bare basenames that could not be resolved to one path."""
    named: Dict[str, Set[str]] = defaultdict(set)
    ambiguous: List[str] = []
    for f in files:
        rel_f = os.path.relpath(f, repo).replace("\\", "/")
        chains, bare = path_literals(f)
        runtime = runtime_joined(f)
        for base, rels in stores.items():
            # whole-component suffixes only (CL-472): a chain ending in
            # "xruns.jsonl" names no store called runs.jsonl. A chain names
            # ONE path, so it resolves only when exactly one store matches
            # it; a chain matching several (the suffix "x/runs.jsonl" under
            # two directories called x) is not a reading of all of them
            # (CL-472's gate found the pre-fold resolver naming every match)
            hits: List[str] = []
            unresolved = False
            for c in chains:
                if c.rsplit("/", 1)[-1] != base:
                    continue
                m = [r for r in rels if path_ends_with(r, c) or path_ends_with(c, r)]
                if len(m) == 1:
                    hits.append(m[0])
                elif m:
                    unresolved = True
            if not hits and (unresolved or base in bare):
                if len(rels) == 1:
                    hits = list(rels)
                else:
                    # a duplicate basename named bare: resolve by a chain in
                    # the same file that names the store's directory — again
                    # only where that directory picks out exactly one store
                    for d in chains:
                        m = [r for r in rels
                             if path_ends_with(os.path.dirname(r), d)
                             or path_ends_with(d, os.path.dirname(r))]
                        if len(m) == 1:
                            hits.append(m[0])
                    if not hits:
                        # F117 / CL-1507: a store DIRECTORY plus one runtime
                        # component plus the bare name (register_shape's and
                        # shared_watch's `store / name / "index.jsonl"`) names
                        # the family of stores lying exactly ONE level under
                        # that directory, one per runtime name. Only a name
                        # the file joins onto a runtime part (`runtime_joined`)
                        # counts, only a chain that is a directory (no store
                        # suffix), and only at one level, so a lone constant
                        # or a wider directory never reads as every store of
                        # the name (CL-472's line).
                        if base in runtime:
                            dirs = [d for d in chains if not d.endswith(STORE_SUFFIXES)]
                            hits = [r for r in rels
                                    if any(path_ends_with(os.path.dirname(os.path.dirname(r)), d)
                                           for d in dirs)]
                    if not hits:
                        ambiguous.append(f"{rel_f}: {base} -> {rels}")
            for r in hits:
                named[r].add(rel_f)
    return dict(named), ambiguous


def closure_files(repo: str, entries: Sequence[str]) -> List[str]:
    from adaptive_apex.governance.import_closure import closure
    paths = [os.path.join(repo, e) for e in entries]
    missing = [e for e, p in zip(entries, paths) if not os.path.isfile(p)]
    if missing:
        raise RuntimeError(f"standing entry script(s) missing on disk: {missing}")
    import pathlib
    files, _ = closure([pathlib.Path(p) for p in paths], pathlib.Path(repo).resolve())
    return sorted(str(f) for f in files)


def derive(repo: str) -> Dict[str, dict]:
    """Per loop: own stores, other loops' stores read by learning code,
    observer-only reads, ambiguous names. Raises on a loop naming no
    store (silent-pass guard)."""
    stores = discover_stores(repo)
    out: Dict[str, dict] = {}
    for loop, spec in LOOPS.items():
        files = closure_files(repo, spec["entries"])
        named, ambiguous = stores_named_by(files, repo, stores)
        if not named:
            raise RuntimeError(f"{loop}: closure of {spec['entries']} names no store "
                               f"under data/ — a derivation defect, not an empty loop")
        own, reads_learning, reads_observer, shared = {}, {}, {}, {}
        for rel, by in named.items():
            learners = {f for f in by if not f.startswith(NOT_LEARNING_PREFIXES)}
            o = owner_of(rel)
            if o == loop:
                own[rel] = sorted(by)
            elif o is None:
                shared[rel] = sorted(by)
            elif learners:
                reads_learning.setdefault(o, {})[rel] = sorted(learners)
            else:
                reads_observer.setdefault(o, {})[rel] = sorted(by)
        out[loop] = {"closure_files": len(files), "own": own,
                     "reads_learning": reads_learning,
                     "reads_observer": reads_observer, "shared": shared,
                     "ambiguous": ambiguous}
    return out


# -------------------------------------------------------------- snapshots

def _count_rows(path: str) -> int:
    n = 0
    with open(path, "rb") as fh:
        for line in fh:
            if line.strip():
                n += 1
    return n


def measure(repo: str, rels: Iterable[str]) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    for rel in rels:
        p = os.path.join(repo, rel)
        if not os.path.exists(p):
            out[rel] = {"exists": False}
            continue
        st = os.stat(p)
        d = {"exists": True, "bytes": st.st_size, "mtime": int(st.st_mtime)}
        if rel.endswith(".jsonl"):
            d["rows"] = _count_rows(p)
        out[rel] = d
    return out


def changed(before: Optional[Mapping], after: Mapping) -> bool:
    if not before or not before.get("exists"):
        return bool(after.get("exists"))
    if not after.get("exists"):
        return False
    if "rows" in after:
        return after["rows"] != before.get("rows")
    return after.get("bytes") != before.get("bytes") or after.get("mtime") != before.get("mtime")


def _jsonl(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


def latest_row(repo: str, rel: str) -> Optional[dict]:
    p = os.path.join(repo, rel)
    if not os.path.exists(p):
        return None
    try:
        if rel.endswith(".jsonl"):
            last = None
            with open(p, encoding="utf-8") as fh:
                for line in fh:
                    if line.strip():
                        last = line
            return json.loads(last) if last else None
        if rel.endswith(".json"):
            with open(p, encoding="utf-8") as fh:
                d = json.load(fh)
            return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None
    return None


def carries_provenance(row: Optional[Mapping]) -> bool:
    """A `basis`-family key at the top level or one level down."""
    if not isinstance(row, Mapping):
        return False

    def hit(keys) -> bool:
        return any(k in PROVENANCE_KEYS or str(k).endswith("_basis") for k in keys)
    if hit(row.keys()):
        return True
    for v in row.values():
        if isinstance(v, Mapping) and hit(v.keys()):
            return True
    return False


def expected_to_fill(history: Sequence[bool]) -> Optional[bool]:
    """From the store's own history of (filled?) over prior intervals in
    which its loop ran: None below MIN_INTERVALS, else whether it filled
    in at least FILL_SHARE of them."""
    if len(history) < MIN_INTERVALS:
        return None
    return (sum(1 for h in history if h) / len(history)) >= FILL_SHARE


#: The chance bound under which a run of quiet run-nights files. A priori,
#: UNRULED (the conventional 5%).
QUIET_BOUND = 0.05


def quiet_run_files(history: Sequence[bool], quiet_run: int) -> Optional[bool]:
    """SUPERIOR RULE, proposed after the MC's first run (2026-09-18) and
    gated beside the first: a store whose measured fill share is p has a
    (1 - p)^k chance of k consecutive quiet run-nights by luck; file only
    when that chance is under QUIET_BOUND. The first rule filed on ANY
    quiet night once p >= FILL_SHARE, which the MC measured at a 31%
    false rate for a store growing about once a night; this one waits
    ~4 nights for such a store and ~2 for one growing on every run, and
    for an event-gated store it waits weeks — stated, not hidden. None
    below MIN_INTERVALS."""
    if len(history) < MIN_INTERVALS or quiet_run <= 0:
        return None
    # Laplace-smoothed share (k+1)/(n+2): pin found 2026-09-18 that the
    # raw share reaches CERTAINTY from two filled intervals (p = 1, a
    # single quiet night files); smoothed, two-of-two reads 0.75 and
    # needs three quiet nights, ten-of-ten reads 0.92 and needs two.
    # The share is over the FULL history, the current quiet run included.
    # A VARIANT THAT STRIPPED THE TRAILING QUIET RUN WAS TRIED AND REFUTED
    # BY THE MC (2026-09-18): it fixed the planted world's dilution (a
    # short history of fills, then a stall, made the store look
    # event-gated) but for a genuinely event-gated store the quiet run IS
    # its normal state and the stripped base was too short to say so —
    # false findings rose from 1% to 12% at lambda <= 0.2. Dilution only
    # bites while the history is short; after a week of snapshots it is
    # minor, and the MC's validated behaviour is kept.
    k, n = sum(1 for h in history if h), len(history)
    p = (k + 1) / (n + 2)
    return (1.0 - p) ** quiet_run < QUIET_BOUND


# ------------------------------------------------------------------ grade

def cap_for_recorded_failure(outcome: str, detail: str, run) -> Tuple[str, str]:
    """F211 / CL-1248 (2026-12-18, R-CL1248-1 PROVISIONAL): a GREEN stage4 or
    stage5 is read as AMBER while the loop's own progress ledger ends in a run
    of recorded failures (`loop_error.open_error_run`, RUN_FLOOR or more).
    Those grades read path literals and store row counts, so on 2026-12-18 the
    fabric read GREEN/GREEN with its presence refresh, its one read of
    creation's record, failing on 176 cycles. Which stage a field belongs to is
    not derivable, so the detail says so. Any outcome other than GREEN, and
    GREEN with no run, is returned unchanged; RED is never produced (R-12).

    F119 / CL-1302 (R-CL1302-1 RULED, addendum 1863): an attributed run
    (`loop_error.attribute`, O5'') adds `loop_error.adoption_line` to the
    detail; the outcome is the same AMBER, attributed or not."""
    if outcome != "GREEN" or run is None:
        return outcome, detail
    from . import loop_error as _LE
    adopt = _LE.adoption_line(run)
    return "AMBER", (
        f"the {run.loop} loop recorded its own failure on each of its newest "
        f"{run.length} cycles (since the cycle of {run.onset_day}; "
        f"{', '.join(run.fields[:6])}) in {run.ledger}: capped by a recorded "
        f"failure; the stage it belongs to is not located"
        + (f"; {adopt}" if adopt else "")
        + f". Read before the cap: {detail}")


def grade(repo: str, run_on: str, *, snapshot_path: Optional[str] = None,
          report_path: Optional[str] = None
          ) -> Tuple[List[CheckReceipt], Dict[str, object]]:
    """Take tonight's snapshot, compare with the previous DAY's, grade the
    three stages per loop; append the snapshot; write the report."""
    snapshot_path = snapshot_path or os.path.join(repo, "data", "health", SNAPSHOT_BASENAME)
    report_path = report_path or os.path.join(repo, "data", "health", REPORT_BASENAME)
    # A root with NO standing entry script at all is not a loop estate (a
    # planted health world): nothing is derived and that is said, never
    # raised — the line-7 scoping (its defect 5). ONE missing entry among
    # present ones still raises inside derive(): that is a defect.
    present = [e for spec in LOOPS.values() for e in spec["entries"]
               if os.path.isfile(os.path.join(repo, e))]
    if not present:
        return [], {"run_on": run_on, "loops": {},
                    "line": "no standing loop entry script under this root; "
                            "nothing derived, nothing graded"}
    derived = derive(repo)
    all_rels: Set[str] = set()
    for loop, d in derived.items():
        all_rels.update(d["own"])
        for other in d["reads_learning"].values():
            all_rels.update(other)
        all_rels.add(LOOPS[loop]["progress"])
    tonight = measure(repo, sorted(all_rels))
    history = [s for s in _jsonl(snapshot_path) if str(s.get("run_on", "")) < run_on]
    history.sort(key=lambda s: str(s.get("run_on", "")))
    prev = history[-1] if history else None

    receipts: List[CheckReceipt] = []
    report: Dict[str, object] = {"run_on": run_on, "previous": (prev or {}).get("run_on"),
                                 "snapshots_in_history": len(history), "loops": {}}

    def ran_between(loop: str, a: Optional[Mapping], b: Optional[Mapping]) -> Optional[bool]:
        """Both arguments are STORE MAPS (rel -> measurement). DEFECT
        FOUND BY THE PLANTED-WORLD PIN (2026-09-18): the first cut took a
        snapshot ROW on one side and a store map on the other, so every
        store's history read empty and stage 3 could never file — a
        silent pass the planted world caught on its fifth night."""
        if a is None or b is None:
            return None
        pa = a.get(LOOPS[loop]["progress"])
        pb = b.get(LOOPS[loop]["progress"])
        if pa is None or pb is None:
            return None
        return changed(pa, pb)

    for loop, d in derived.items():
        no, label = LOOPS[loop]["component"]
        ran = ran_between(loop, (prev or {}).get("stores") if prev else None, tonight)
        entry: Dict[str, object] = {"ran_since_previous": ran, "own_stores": len(d["own"]),
                                    "ambiguous": d["ambiguous"], "stores": {}}

        # CL-472: a store name the derivation could not resolve is a store
        # no stage below could grade; every receipt says so in its inputs
        # note (the colour is unchanged — this names a partial reading, it
        # is not a new detector), and the report line counts them
        amb_note = (f"; {len(d['ambiguous'])} store name(s) UNATTRIBUTED "
                    "(ambiguous basename, listed in the report)"
                    if d["ambiguous"] else "")

        # CL-1248: the loop's own record of failure, read from its tail
        from . import loop_error as _RF   # here: row_integrity imports this module
        _err_path = os.path.join(repo, LOOPS[loop]["progress"])
        try:
            _err_run = _RF.open_error_run(
                _err_path, loop=loop, ledger=LOOPS[loop]["progress"])
            if _err_run is not None and _err_run.length < _RF.RUN_FLOOR:
                _err_run = None
            _err_run = _RF.attribute(_err_path, _err_run, root=repo)   # CL-1302
        except OSError:
            _err_run = None
        entry["recorded_failure"] = None if _err_run is None else {
            "length": _err_run.length, "onset_day": _err_run.onset_day,
            "fields": list(_err_run.fields)}

        def rc(q: str, outcome: str, detail: str, note: str) -> None:
            if q in ("stage4_self", "stage5_cross"):
                outcome, detail = cap_for_recorded_failure(outcome, detail, _err_run)
            receipts.append(CheckReceipt(
                run_on=run_on, checker="DOUBLE_LOOP", component_no=no,
                component_label=label, question_id=f"H32.{loop}.{q}",
                outcome=outcome, seed=None, inputs_note=note + amb_note,
                detail=detail))

        # ---- stage 3: filling
        filled_now, empty_eligible, empty_gated, inconclusive = [], [], [], []
        for rel in sorted(d["own"]):
            before = (prev or {}).get("stores", {}).get(rel) if prev else None
            now = tonight.get(rel, {})
            did = changed(before, now)
            # the store's own history over prior intervals where the loop ran
            hist: List[bool] = []
            for s0, s1 in zip(history, history[1:]):
                m0, m1 = (s0.get("stores") or {}), (s1.get("stores") or {})
                if ran_between(loop, m0, m1):
                    hist.append(changed(m0.get(rel), m1.get(rel, {})))
            exp = expected_to_fill(hist)
            # consecutive quiet run-intervals ending tonight
            quiet = 0
            for h in reversed(hist + [did]) if ran else []:
                if h:
                    break
                quiet += 1
            files = quiet_run_files(hist, quiet) if not did else False
            entry["stores"][rel] = {"changed": did, "expected_to_fill": exp,
                                    "quiet_run": quiet, "files": files,
                                    "history": hist, "rows": now.get("rows"),
                                    "bytes": now.get("bytes")}
            if did:
                filled_now.append(rel)
            elif exp is None:
                inconclusive.append(rel)
            elif files:
                empty_eligible.append(rel)
            else:
                empty_gated.append(rel)
        if prev is None:
            rc("stage3_filling", "SKIPPED",
               "first snapshot taken tonight; filling is measurable from the next run",
               f"own stores={len(d['own'])}")
        elif not ran:
            rc("stage3_filling", "SKIPPED",
               f"the {loop} loop did not run between {prev.get('run_on')} and {run_on} "
               "(progress ledger unchanged) — nothing could have come in",
               f"progress={LOOPS[loop]['progress']}")
        else:
            outcome = "AMBER" if empty_eligible else "GREEN"
            rc("stage3_filling", outcome,
               (f"{len(filled_now)} of {len(d['own'])} own stores filled since "
                f"{prev.get('run_on')}; "
                + (f"quiet beyond chance ({QUIET_BOUND:.0%} bound on its own fill "
                   f"share): {empty_eligible}; " if empty_eligible else "")
                + f"quiet within chance or event-gated (correct): {len(empty_gated)}; "
                f"history too short to say: {len(inconclusive)}"),
               f"loop ran; intervals in history={max(len(history) - 1, 0)}")

        # ---- stage 4: self-learning
        learner_files = {f for by in d["own"].values() for f in by
                         if not f.startswith(NOT_LEARNING_PREFIXES)}
        prov = {rel: carries_provenance(latest_row(repo, rel)) for rel in d["own"]}
        prov_stores = sorted(r for r, ok in prov.items() if ok)
        prov_changed = [r for r in prov_stores if r in filled_now]
        entry["provenance_stores"] = prov_stores
        entry["learner_files"] = len(learner_files)
        if prev is None or not ran:
            rc("stage4_self", "SKIPPED",
               ("first snapshot tonight" if prev is None else
                f"the {loop} loop did not run since {prev.get('run_on')}"),
               f"provenance-carrying own stores={len(prov_stores)}")
        elif not prov_stores:
            rc("stage4_self", "AMBER",
               f"the {loop} loop owns {len(d['own'])} stores and none carries a "
               "basis-family field on its latest row — nothing it writes says what "
               "it rested on, so consumption of its own record is unmeasurable here",
               "provenance convention (R1): basis / *_basis / fitted_from / n_records")
        elif not prov_changed:
            rc("stage4_self", "AMBER",
               f"the {loop} loop ran and none of its {len(prov_stores)} "
               f"provenance-carrying stores changed since {prev.get('run_on')} — "
               "frozen in practice", f"stores={prov_stores[:6]}")
        else:
            rc("stage4_self", "GREEN",
               f"{len(prov_changed)} provenance-carrying own store(s) changed while "
               f"the loop ran: {prov_changed[:4]} — it consumed its record and wrote "
               "what it rested on", f"provenance stores={len(prov_stores)}")

        # ---- stage 5: cross-learning
        others = [o for o in LOOPS if o != loop]
        read_from: Dict[str, dict] = {}
        for o in others:
            rels = d["reads_learning"].get(o, {})
            with_rows = [r for r in rels
                         if tonight.get(r, {}).get("exists")
                         and (tonight[r].get("rows", 0) or tonight[r].get("bytes", 0))]
            read_from[o] = {"stores": sorted(rels), "with_rows": with_rows,
                            "observer_only": sorted(d["reads_observer"].get(o, {}))}
        entry["cross"] = read_from
        fed = [o for o in others if read_from[o]["with_rows"]]
        named_only = [o for o in others if read_from[o]["stores"] and not read_from[o]["with_rows"]]
        if not any(read_from[o]["stores"] for o in others):
            rc("stage5_cross", "RED",
               f"no learning code in the {loop} loop's closure reads any store of "
               f"{others} (observer reads: "
               f"{sum(len(v['observer_only']) for v in read_from.values())})",
               "derived from path literals; observer modules excluded")
        elif len(fed) == len(others):
            rc("stage5_cross", "GREEN",
               f"reads stores of every other loop: "
               + "; ".join(f"{o} via {read_from[o]['with_rows'][:3]}" for o in others),
               "derived; sources carry rows")
        elif fed:
            rc("stage5_cross", "AMBER",
               f"reads {fed} but not {[o for o in others if o not in fed]}"
               + (f" (named but empty sources: {named_only})" if named_only else ""),
               "derived")
        else:
            rc("stage5_cross", "SKIPPED",
               f"the other loops' stores it reads are all empty: {named_only} — "
               "nothing could have come in", "derived")
        report["loops"][loop] = entry

    if not receipts:
        raise RuntimeError("loop stages produced no receipt — silent pass refused")
    # persist: the snapshot (append, ONE row per run_on — the first run
    # of a day is the day's snapshot; a rerun compares but does not
    # re-snapshot, so the store cannot grow by reruns) and the report
    os.makedirs(os.path.dirname(snapshot_path), exist_ok=True)
    already = any(str(s.get("run_on")) == run_on for s in _jsonl(snapshot_path))
    if not already:
        with open_append(snapshot_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"run_on": run_on, "stores": tonight}, sort_keys=True) + "\n")
    report["snapshot_written"] = not already
    report["derived"] = {loop: {"own": sorted(d["own"]),
                                "reads_learning": {o: sorted(v) for o, v in d["reads_learning"].items()},
                                "reads_observer": {o: sorted(v) for o, v in d["reads_observer"].items()},
                                "closure_files": d["closure_files"]}
                         for loop, d in derived.items()}
    outcomes = {r.question_id: r.outcome for r in receipts}
    report["outcomes"] = outcomes
    report["line"] = "; ".join(
        f"{loop} " + "/".join(outcomes.get(f"H32.{loop}.{q}", "?")
                              for q in ("stage3_filling", "stage4_self", "stage5_cross"))
        for loop in LOOPS) + " (filling/self/cross)"
    n_amb = sum(len(d["ambiguous"]) for d in derived.values())
    if n_amb:
        report["line"] += f"; {n_amb} store name(s) UNATTRIBUTED (ambiguous)"
    try:
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(report_path, json.dumps(report, indent=1, sort_keys=True), encoding="utf-8")
    except OSError:
        pass
    return receipts, report
