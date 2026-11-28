"""The repository's import reader: which module files a source file imports (F139 / CL-554).

Moved verbatim from `release_gates` so that a selector can use it without importing
that module, which names every gate: `scripts/run_module_selftest.py` runs under the
executor loop, and the store-write census follows what a loop's code names. It reads
absolute imports only, which is fault CL-560; `test_select` adds the relative edge itself.
Pure: a root, some text, no clock, no writes.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, Iterable, Optional, Set

_DOTTED = re.compile(r"^adaptive_apex(\.[A-Za-z_][A-Za-z0-9_]*)+$")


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


def _parents(f: str) -> Set[str]:
    """The package `__init__.py` files Python runs before module file `f`
    (never the root `adaptive_apex/__init__.py`, as before)."""
    parts = f.split("/")[:-1]
    if f.endswith("/__init__.py"):
        parts = parts[:-1]
    return {"/".join(parts[:i]) + "/__init__.py" for i in range(2, len(parts) + 1)}


def gate_modules(root: Path, src: str) -> Set[str]:
    """The adaptive_apex module files a gate imports directly, the package
    `__init__.py` files those imports run, and (CL-365) any `scripts/x.py` it
    imports by its top-level name."""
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
                elif "." not in a.name and (root / "scripts" / f"{a.name}.py").is_file():
                    out.add(f"scripts/{a.name}.py")
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0 and (
                node.module == "adaptive_apex" or node.module.startswith("adaptive_apex.")):
            for a in node.names:
                if module_file(root, f"{node.module}.{a.name}"):
                    add(f"{node.module}.{a.name}")
                else:
                    add(node.module)
        elif (isinstance(node, ast.ImportFrom) and node.module and node.level == 0
              and "." not in node.module and (root / "scripts" / f"{node.module}.py").is_file()):
            out.add(f"scripts/{node.module}.py")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and _DOTTED.match(node.value):
            add(node.value)
    out |= {p for m in list(out) if m.startswith("adaptive_apex/") for p in _parents(m)}
    out = {m for m in out if (root / m).is_file()}
    return {m for m in out if m != "adaptive_apex/__init__.py"}


def closure(start: Iterable[str], graph: Dict[str, Set[str]]) -> Set[str]:
    seen = set(start)
    stack = list(seen)
    while stack:
        for d in graph.get(stack.pop(), ()):
            if d not in seen:
                seen.add(d)
                stack.append(d)
    return seen
