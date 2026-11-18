"""CL-853 (F21): 36 of 59 `tools/*.py` printed through a pipe in the Windows
ANSI code page (cp1252) and died with UnicodeEncodeError at the first arrow or
em dash; `tools/log_fault.py` set UTF-8 only AFTER argparse had printed its
help, so the fault door's own `--help` died too.

The plants:
  * the door's help, run as a session runs it (stdout a pipe, the stream in
    cp1252 — PYTHONIOENCODING=cp1252 makes that shape on any machine), must
    exit 0 with its non-ASCII text intact;
  * every `tools/*.py` must call `console.utf8_stdio()` as the FIRST statement
    of its `main()`, before argparse or anything else can print. Read from the
    source (AST), so a tool added later is held to it the day it lands.
The twin: the same help with PYTHONIOENCODING=utf-8, which worked before.
"""
from __future__ import annotations

import ast
import io
import os
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import console

ROOT = Path(__file__).resolve().parents[1]
TOOLS = sorted((ROOT / "tools").glob("*.py"))


def _run_help(tool: str, io_encoding: str):
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    env["PYTHONIOENCODING"] = io_encoding
    env["PYTHONUTF8"] = "0"
    return subprocess.run([sys.executable, str(ROOT / "tools" / tool), "--help"],
                          cwd=str(ROOT), env=env, capture_output=True, timeout=120)


def test_plant_the_fault_doors_help_survives_a_cp1252_pipe():
    r = _run_help("log_fault.py", "cp1252")
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")[-800:]
    assert b"UnicodeEncodeError" not in r.stderr
    assert "—".encode("utf-8") in r.stdout          # the em dash, printed, not dropped


def test_twin_the_fault_doors_help_under_utf8():
    r = _run_help("log_fault.py", "utf-8")
    assert r.returncode == 0
    assert "—".encode("utf-8") in r.stdout


def _main_body(path: Path):
    """(main's statements after its docstring, the module's top-level body), or
    (None, body) when the tool has no main()."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "main":
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                body = body[1:]                         # a docstring is not a statement that prints
            return body, tree.body
    return None, tree.body


def _calls_helper(body) -> bool:
    """`from adaptive_apex.governance.console import utf8_stdio` then `utf8_stdio()`,
    as main's first two statements."""
    if len(body) < 2:
        return False
    imp, call = body[0], body[1]
    return (isinstance(imp, ast.ImportFrom) and imp.module == "adaptive_apex.governance.console"
            and [a.name for a in imp.names] == ["utf8_stdio"]
            and isinstance(call, ast.Expr) and isinstance(call.value, ast.Call)
            and isinstance(call.value.func, ast.Name) and call.value.func.id == "utf8_stdio")


def _inline(body) -> bool:
    """The stdlib-only form: a loop over stdout and stderr that reconfigures each to
    UTF-8, as main's first statement."""
    if not body or not isinstance(body[0], ast.For):
        return False
    src = ast.unparse(body[0])
    return all(s in src for s in ("stdout", "stderr", "reconfigure", "encoding='utf-8'"))


def _module_imports_the_package(top) -> bool:
    return any(isinstance(n, (ast.Import, ast.ImportFrom)) and "adaptive_apex" in ast.unparse(n)
               for n in top)


def test_plant_every_tool_sets_utf8_before_its_main_can_print():
    assert len(TOOLS) >= 59
    missing = []
    for p in TOOLS:
        body, top = _main_body(p)
        if body is None:
            continue                                     # named by the test below
        if _calls_helper(body):
            continue
        # the inline form only where the tool cannot import the helper: it
        # imports nothing from the package at module level (a stdlib-only tool)
        if _inline(body) and not _module_imports_the_package(top):
            continue
        missing.append(p.name)
    assert not missing, f"{len(missing)} of {len(TOOLS)} tools: {missing}"


def test_every_tool_has_a_main():
    """The rule above is read from `main()`; a tool without one escapes it, so
    a tool without one is named here rather than passing silently."""
    assert [p.name for p in TOOLS if _main_body(p)[0] is None] == []


def test_utf8_stdio_reencodes_both_streams_and_escapes_what_utf8_cannot_carry(monkeypatch):
    out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    err = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    console.utf8_stdio()
    out.write("a → b \ud800")
    err.write("§")
    out.flush(); err.flush()
    assert out.buffer.getvalue() == "a → b ".encode("utf-8") + b"\\ud800"
    assert err.buffer.getvalue() == "§".encode("utf-8")


def test_utf8_stdio_leaves_a_stream_without_reconfigure_alone(monkeypatch):
    s = io.StringIO()
    monkeypatch.setattr(sys, "stdout", s)
    console.utf8_stdio()
    assert sys.stdout is s
