r"""RELEASE GATES — ruling 1's owed clause (ledger addendum 717, CL-244; R-CL244-7
sent back by amos-assistant 2026-10-20): a release is adoptable only with
*"each changed module's simulation gate passing"*.

WHAT IS A CHANGED MODULE. A path under `adaptive_apex/` ending `.py` that differs
between the previous release's commit and the candidate's (`git diff
--name-only`). The previous release is the CURRENT one in the live tree's
release state; with none (the first release) nothing is selected and the
reading is NONE, the same rule the suite gate uses.

WHAT IS ITS GATE. No registry maps a gate to the modules it gates (surveyed
2026-10-20 over the 277 `scripts/mc_*.py`: R24 literals carry no module field,
the detector register cites gates in prose). So the link is READ from the
code: a gate gates every `adaptive_apex` module it reaches through static
imports, TRANSITIVELY — `import adaptive_apex.x.y`, `from adaptive_apex.x
import y` (y a module or a name in x), `from adaptive_apex import x`, or a
dotted `adaptive_apex.x.y` string literal that resolves to a module file (the
importlib route), followed through each imported module's own imports.
Transitive, because file-dependency regression test selection is SAFE only
over every dependency (Gligoric et al., ISSTA 2015; Google's TAP, Memon et
al., ICSE-SEIP 2017): a direct-only reading misses a gate whose subject calls
the changed module. Measured 2026-10-20 on 556c49d..2cda514: direct selects
80 gates, transitive 131; the median closure is 6 modules per gate. A gate
whose OWN file changed is selected too. Dynamic imports a string does not
name, and modules reached only through `scripts/`, are not seen.

`HARNESS` is excluded as a trigger: `adaptive_apex/governance/gate_report.py`
is the record writer 82 of 277 gates import (measured 2026-10-20), not a
subject any of them gates; its change is covered by its own tests in the
suite gate. Chosen a priori with that measurement, provisional (R-CL244-11).

WHAT A RUN READS.
  GREEN       exit 0.
  RED         any other exit code — the gate's own verdict. (`r24_run_gates`'s
              plant-seen words are NOT read here: on an unplanted run a gate
              that prints "RED (plant seen)" is reporting its internal plants
              caught, which is its healthy state.)
  TIMEOUT     no exit within `TIMEOUT_S` (900 s, `tools/r24_run_gates.py`'s
              own default for the same population).
  ERROR       could not be started.
  NO_SIGNAL   not run: the gate has no `exit(main())` or every `return` in its
              `main` is a literal 0 or None, so its exit code says nothing
              (40 of 277 on 2026-10-20). Named, never a pass.
  NEEDS_ARGS  not run: `main` declares a required argument this module cannot
              supply. `--run-on`, `--recorded-on`, `--on` and `--as-of` ARE
              supplied, with the build's date (the edge's one clock read).

THE READING. FAIL when any selected gate reads RED, TIMEOUT or ERROR; PASS
otherwise, with every NO_SIGNAL, NEEDS_ARGS and UNGATED module (changed and
imported by no gate) listed beside it — a name, not a pass. Gates run INSIDE
the release (its own code, its junctioned `data/` and `artifacts/`), so a
record a gate writes lands in the one record folder (R-CL244-2).
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Set

GATE_GLOB = "mc_*.py"
HARNESS = frozenset({"adaptive_apex/governance/gate_report.py"})
TIMEOUT_S = 900
WORKERS = 4
DATE_FLAGS = ("--run-on", "--recorded-on", "--on", "--as-of")

GREEN, RED, TIMEOUT, ERROR = "GREEN", "RED", "TIMEOUT", "ERROR"
NO_SIGNAL, NEEDS_ARGS = "NO_SIGNAL", "NEEDS_ARGS"
FAILING = frozenset({RED, TIMEOUT, ERROR})

_DOTTED = re.compile(r"^adaptive_apex(\.[A-Za-z_][A-Za-z0-9_]*)+$")
_EXIT_MAIN = re.compile(r"(?:sys\.exit|SystemExit|exit)\(\s*main\(")


# ------------------------------------------------------------ module paths
def module_file(root: Path, dotted: str) -> Optional[str]:
    """The repo-relative file of a dotted module, or None."""
    parts = dotted.split(".")
    f = root.joinpath(*parts).with_suffix(".py")
    if f.is_file():
        return "/".join(parts) + ".py"
    init = root.joinpath(*parts, "__init__.py")
    if init.is_file():
        return "/".join(parts) + "/__init__.py"
    return None


def gate_modules(root: Path, src: str) -> Set[str]:
    """The adaptive_apex module files a gate imports directly."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return set()
    out: Set[str] = set()

    def add(dotted: str) -> None:
        f = module_file(root, dotted)
        if f:
            out.add(f)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name == "adaptive_apex" or a.name.startswith("adaptive_apex."):
                    add(a.name)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0 and (
                node.module == "adaptive_apex" or node.module.startswith("adaptive_apex.")):
            for a in node.names:
                if module_file(root, f"{node.module}.{a.name}"):
                    add(f"{node.module}.{a.name}")
                else:
                    add(node.module)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and _DOTTED.match(node.value):
            add(node.value)
    return {m for m in out if not m.endswith("adaptive_apex/__init__.py")}


def module_graph(root: Path) -> Dict[str, Set[str]]:
    """{adaptive_apex module file: {module files it imports directly}}."""
    graph = {}
    for f in sorted((root / "adaptive_apex").rglob("*.py")):
        graph[f.relative_to(root).as_posix()] = gate_modules(root, f.read_text(encoding="utf-8", errors="replace"))
    return graph


def closure(start: Iterable[str], graph: Dict[str, Set[str]]) -> Set[str]:
    seen = set(start)
    stack = list(seen)
    while stack:
        for d in graph.get(stack.pop(), ()):
            if d not in seen:
                seen.add(d)
                stack.append(d)
    return seen


def gate_index(root: Path) -> Dict[str, Set[str]]:
    """{scripts/mc_x.py: {module files it reaches, transitively}}."""
    graph = module_graph(root)
    idx = {}
    for p in sorted((root / "scripts").glob(GATE_GLOB)):
        idx[f"scripts/{p.name}"] = closure(gate_modules(root, p.read_text(encoding="utf-8", errors="replace")), graph)
    return idx


# ------------------------------------------------------------ selection
def select(changed: Iterable[str], index: Dict[str, Set[str]]) -> dict:
    """Which gates a change selects, and which changed modules no gate covers.
    Pure: the changed paths and the gate index."""
    changed = sorted(set(changed))
    mods = [c for c in changed if c.startswith("adaptive_apex/") and c.endswith(".py")]
    triggers = [m for m in mods if m not in HARNESS]
    gates: Dict[str, List[str]] = {}
    for g, imported in index.items():
        why = sorted(set(triggers) & imported)
        if g in changed:
            why = ["(the gate itself changed)"] + why
        if why:
            gates[g] = why
    covered = set().union(*index.values()) if index else set()
    return {"changed_modules": mods,
            "harness_changed": sorted(set(mods) & HARNESS),
            "gates": dict(sorted(gates.items())),
            "ungated": sorted(m for m in triggers if m not in covered and not m.endswith("__init__.py"))}


# ------------------------------------------------------------ how a gate signals
def _main_returns_only_zero(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "main":
            rets = [n for n in ast.walk(node) if isinstance(n, ast.Return)]
            return all(r.value is None or (isinstance(r.value, ast.Constant) and r.value.value in (0, None))
                       for r in rets)
    return False


def _declared_flags(tree: ast.AST) -> Dict[str, bool]:
    """{flag: required} for every `add_argument` the gate itself declares."""
    out: Dict[str, bool] = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument"
                and node.args and isinstance(node.args[0], ast.Constant)):
            req = any(k.arg == "required" and isinstance(k.value, ast.Constant) and k.value.value is True
                      for k in node.keywords)
            for a in node.args:
                if isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.startswith("-"):
                    out[a.value] = out.get(a.value, False) or req
    return out


def _required_flags(tree: ast.AST) -> List[str]:
    return [f for f, req in _declared_flags(tree).items() if req]


def signal_of(src: str) -> dict:
    """Static: can this gate's exit code carry a verdict, and with what argv?"""
    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        return {"kind": ERROR, "why": f"does not parse: {exc.msg}"}
    if not _EXIT_MAIN.search(src):
        return {"kind": NO_SIGNAL, "why": "no exit(main()): the exit code is not the gate's verdict"}
    if _main_returns_only_zero(tree):
        return {"kind": NO_SIGNAL, "why": "every return in main is 0 or None: it cannot exit RED"}
    unmet = [f for f in _required_flags(tree) if f not in DATE_FLAGS]
    if unmet:
        return {"kind": NEEDS_ARGS, "why": f"requires {', '.join(unmet)}"}
    # Only flags the gate DECLARES (measured 2026-10-20: two gates name
    # "--run-on" in a CHILD's argv, and passing it to them read RED on an
    # argparse error, which is not their verdict).
    declared = _declared_flags(tree)
    dates = [f for f in DATE_FLAGS if f in declared]
    return {"kind": "RUN", "date_flags": dates}


# ------------------------------------------------------------ running
def kill_tree(pid: int) -> None:
    """End a process AND its descendants, by PID (never by image name)."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
    else:
        import signal
        try:
            os.killpg(os.getpgid(pid), signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


def _default_runner(argv: Sequence[str], cwd: str, timeout: int) -> dict:
    """Output to a FILE, never a pipe, and the whole tree killed at the
    timeout: measured 2026-10-20, a gate that leaves a child holding its
    output pipe hung `subprocess.run(timeout=...)` for three days, because the
    timeout kills only the direct child and then waits on the pipe."""
    import tempfile
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    t0 = time.monotonic()
    with tempfile.TemporaryFile() as out:
        try:
            kw = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt"
                  else {"start_new_session": True})
            p = subprocess.Popen(list(argv), cwd=cwd, stdout=out, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL, env=env, **kw)
        except OSError as exc:
            return {"rc": "error", "seconds": 0, "tail": f"{type(exc).__name__}: {exc}"}
        try:
            rc = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            kill_tree(p.pid)
            try:
                p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
            rc = None
        out.seek(0)
        tail = out.read()[-1200:].decode("utf-8", errors="replace").strip()
    return {"rc": rc, "seconds": round(time.monotonic() - t0, 1),
            "tail": "TIMEOUT; " + tail[-500:] if rc is None else tail[-600:]}


def read_run(r: dict) -> str:
    if r.get("rc") is None:
        return TIMEOUT
    if r.get("rc") == "error":
        return ERROR
    return GREEN if r["rc"] == 0 else RED


def run_gates(release_root: Path, selection: dict, *, python: str, on: str,
              runner: Optional[Callable] = None, timeout: int = TIMEOUT_S, workers: int = WORKERS) -> dict:
    """Run each selected gate INSIDE the release and read the result."""
    run = runner or _default_runner
    results: Dict[str, dict] = {}
    todo = []
    for g, why in selection["gates"].items():
        src_path = release_root / g
        if not src_path.is_file():
            results[g] = {"verdict": ERROR, "why": "selected but absent from the release", "selected_for": why}
            continue
        sig = signal_of(src_path.read_text(encoding="utf-8", errors="replace"))
        if sig["kind"] != "RUN":
            results[g] = {"verdict": sig["kind"], "why": sig["why"], "selected_for": why}
            continue
        argv = [python, g]
        for f in sig["date_flags"]:
            argv += [f, on]
        todo.append((g, argv, why))

    def one(item):
        g, argv, why = item
        r = run(argv, str(release_root), timeout)
        return g, {"verdict": read_run(r), "argv": argv[1:], "selected_for": why, **r}

    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        for g, res in ex.map(one, todo):
            results[g] = res
    return dict(sorted(results.items()))


def reading(selection: dict, results: Dict[str, dict]) -> dict:
    failing = sorted(g for g, r in results.items() if r["verdict"] in FAILING)
    by = lambda k: sorted(g for g, r in results.items() if r["verdict"] == k)  # noqa: E731
    return {"status": "FAIL" if failing else "PASS",
            "failing": failing, "green": by(GREEN), "no_signal": by(NO_SIGNAL),
            "needs_args": by(NEEDS_ARGS), "ungated": selection["ungated"],
            "harness_changed": selection["harness_changed"],
            "changed_modules": len(selection["changed_modules"]), "selected": len(selection["gates"])}


def changed_paths(live: Path, base: str, head: str) -> List[str]:
    out = subprocess.run(["git", "-C", str(live), "diff", "--name-only", f"{base}..{head}"],
                         capture_output=True, text=True, check=True).stdout
    return [l.strip() for l in out.splitlines() if l.strip()]


def gate_release(live: Path, release_root: Path, *, base_commit: Optional[str], head_commit: str,
                 python: str, on: str, runner: Optional[Callable] = None) -> dict:
    """Ruling 1's clause for one candidate. No base (the first release): NONE."""
    if not base_commit:
        return {"status": "NONE", "note": "first release: no previous release to diff against"}
    sel = select(changed_paths(live, base_commit, head_commit), gate_index(release_root))
    res = run_gates(release_root, sel, python=python, on=on, runner=runner)
    return {**reading(sel, res), "base": base_commit, "head": head_commit,
            "selection": sel, "results": res}
