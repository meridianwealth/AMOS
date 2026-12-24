"""Which code-level switches are set right now? (F288 / CL-1325, session A7, 2026-12-24)

CL-1325 named two halves: no configuration is validated against a schema, and *"nothing records which
flags and SHADOW switches are set across the estate ... found only by reading the code"*. The first
half is `runtime/config_schema.py`. This is the second: a census of every switch written in CODE.

A SWITCH, defined so a scan finds all of them rather than a list someone keeps: a module-level
assignment to an UPPER_CASE name whose value is the literal `True` or `False` (`LEAK_SHADOW = True`,
`ENABLED_ON_LIVE_BOT = False`, `GATES = False`), or an infinite number (`CUSUM_H = float("inf")`,
`math.inf`), which turns a threshold off. Measured 2026-12-24 at f322a558 over adaptive_apex/,
scripts/ and tools/: 49 boolean switches and 1 infinite threshold.

What it does NOT see, said so a reader does not take it for more: a switch held in a dataclass
default, a function default, an instance attribute or a dict; a lower-case name; a value computed
from an expression. Those are found by reading the code, as before. It reads source only (`ast`),
imports nothing, and writes nothing.
"""
from __future__ import annotations

import ast
import math
import os
from dataclasses import dataclass
from typing import Iterable, Optional

ROOTS = ("adaptive_apex", "scripts", "tools")
_INF_SOURCES = ('float("inf")', "float('inf')", "math.inf", 'float("+inf")', "float('+inf')")


@dataclass(frozen=True)
class Switch:
    path: str          # repo-relative, forward slashes
    line: int
    name: str
    value: str         # "True", "False" or "inf"


def _value(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, bool):
        return str(node.value)
    if isinstance(node, ast.Constant) and isinstance(node.value, float) and math.isinf(node.value):
        return "inf"
    if ast.unparse(node) in _INF_SOURCES:
        return "inf"
    return None


def switches_in(source: str, path: str) -> list:
    """The switches one module's source declares. A file that does not parse yields none."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    out = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name, value = node.targets[0].id, node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            name, value = node.target.id, node.value
        else:
            continue
        if not (name.isupper() and any(c.isalpha() for c in name)):
            continue
        v = _value(value)
        if v is not None:
            out.append(Switch(path, node.lineno, name, v))
    return out


def census(repo: str, roots: Iterable[str] = ROOTS) -> tuple:
    """Every switch under `roots`, sorted by path then line."""
    found = []
    for root in roots:
        base = os.path.join(repo, root)
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
            for fn in sorted(filenames):
                if not fn.endswith(".py"):
                    continue
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, repo).replace(os.sep, "/")
                with open(full, encoding="utf-8", errors="replace") as fh:
                    found += switches_in(fh.read(), rel)
    return tuple(sorted(found, key=lambda s: (s.path, s.line)))
