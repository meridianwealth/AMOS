"""F118 / CL-425 (ledger addenda 938 and 956), the census: EVERY place that
builds a hermetic export to RUN SIMULATION GATES in carries the commit's
history into it.

The release build carried it (e180eff8) and the hand-off close carried it,
but the promotion tool, built later (F119), called the same exporter and
never carried: every gate that reads history read RED there for the export's
missing `.git` alone. A fix to the one caller found would leave the next
caller to make the same miss, so this test reads every caller instead.

The rule read: a function that calls `_hermetic_release(..., with_artifacts=
True)` (the gate export: `with_artifacts` is what only the gate runs ask for)
also calls `carry_history` in the same function, or in a function nested in
it. The inventory's export (`with_artifacts` False) runs LOOPS, not gates, and
is out of scope.
"""
from __future__ import annotations

import ast
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOTS = ("tools", "adaptive_apex", "scripts")


def _calls(node: ast.AST, name: str):
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            if (isinstance(f, ast.Attribute) and f.attr == name) or (isinstance(f, ast.Name) and f.id == name):
                yield n


def _gate_export(call: ast.Call) -> bool:
    return any(k.arg == "with_artifacts" and isinstance(k.value, ast.Constant) and k.value.value is True
               for k in call.keywords)


def gate_export_callers(root: Path = REPO):
    """(file, function, carries) for every function that builds a gate export."""
    out = []
    for top in ROOTS:
        for p in sorted((root / top).rglob("*.py")):
            try:
                tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
            except SyntaxError:
                continue
            for fn in ast.walk(tree):
                if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                # the OUTERMOST function holding the call answers for it
                inner = {id(c) for sub in ast.walk(fn) if sub is not fn
                         and isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef))
                         for c in _calls(sub, "_hermetic_release")}
                own = [c for c in _calls(fn, "_hermetic_release") if _gate_export(c)]
                if not own:
                    continue
                if all(id(c) in inner for c in own) and not _is_outermost(tree, fn):
                    continue
                carries = any(True for _ in _calls(fn, "carry_history"))
                out.append((p.relative_to(root).as_posix(), fn.name, carries))
    return out


def _is_outermost(tree: ast.AST, fn: ast.AST) -> bool:
    for n in ast.walk(tree):
        if n is not fn and isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if any(sub is fn for sub in ast.walk(n)):
                return False
    return True


def test_every_gate_export_carries_its_commits_history():
    rows = gate_export_callers()
    found = {(f, fn) for f, fn, _ in rows}
    # the census sees the callers it must: the release build, the close, the promotion
    assert ("tools/release.py", "_gate_body") in found
    assert ("tools/promote.py", "build_record") in found
    assert any(f == "adaptive_apex/governance/handoff_check.py" for f, _ in found)
    missing = [(f, fn) for f, fn, carries in rows if not carries]
    assert not missing, f"a gate export with no history carried (CL-425's shape): {missing}"


def test_plant_the_census_reads_a_caller_that_does_not_carry(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "x.py").write_text(
        "def build(c, on):\n"
        "    where = TR._hermetic_release(c, on, with_artifacts=True)\n"
        "    return RG.gate_release(where)\n", encoding="utf-8")
    assert gate_export_callers(tmp_path) == [("tools/x.py", "build", False)]


def test_twin_an_export_that_runs_no_gates_is_out_of_scope(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "y.py").write_text(
        "def inventory(c, on):\n"
        "    return _hermetic_release(c, on)\n", encoding="utf-8")
    assert gate_export_callers(tmp_path) == []
