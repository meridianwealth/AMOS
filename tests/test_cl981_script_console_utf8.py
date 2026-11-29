"""CL-981 (F21): CL-853 held `tools/*.py` to UTF-8 standard streams and left
`scripts/` out. A script run through a pipe on Windows writes in the ANSI code
page (cp1252), so `scripts/mc_loop_stage_noop.py` printed its missed-plant
line "GREEN — NOT CAUGHT" with the em dash as byte 0x97, and a harness reading
UTF-8 (`scripts/mc_cl894_world_inputs.py`) crashed instead of recording the
verdict (research/R-CL894-1-world-inputs-ask.md section 6). A character
outside cp1252 (an arrow) kills the script itself with UnicodeEncodeError.

The plants:
  * the named gate's own output through a cp1252 pipe (its `--help`, which
    carries the same em dash and runs in a second) must decode as UTF-8;
  * every `scripts/*.py` that can PRINT non-ASCII text (a print/write literal,
    an argparse string, or a non-ASCII docstring used as argparse help) must
    set UTF-8 as the first statement of its `main()`, in CL-853's helper form,
    or its inline form where the script imports nothing from the package.
    Read from the source (AST), so a script added later is held the day it lands.
The twin: the same help under PYTHONIOENCODING=utf-8, which worked before.

Scope, stated: a script that prints only ASCII is not held (its output cannot
be mis-encoded). Scripts with no non-ASCII output path are 554 of 747 on
2026-11-29 (measured, research/R-CL981-script-console-utf8.md).
"""
from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

from tests.test_cl853_tool_console_utf8 import (
    _calls_helper, _inline, _main_body, _module_imports_the_package)

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = sorted((ROOT / "scripts").glob("*.py"))
GATE = "mc_loop_stage_noop.py"


def _run_help(script: str, io_encoding: str):
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    env["PYTHONIOENCODING"] = io_encoding
    env["PYTHONUTF8"] = "0"
    return subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--help"],
                          cwd=str(ROOT), env=env, capture_output=True, timeout=120)


def test_plant_the_noop_gates_output_survives_a_cp1252_pipe():
    r = _run_help(GATE, "cp1252")
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")[-800:]
    assert b"\x97" not in r.stdout                   # no cp1252 em dash on the pipe
    text = r.stdout.decode("utf-8")                  # strict: the reader that crashed
    assert "—" in text


def test_twin_the_noop_gates_help_under_utf8():
    r = _run_help(GATE, "utf-8")
    assert r.returncode == 0
    assert "—" in r.stdout.decode("utf-8")


def _nonascii(s: str) -> bool:
    return any(ord(c) > 127 for c in s)


def prints_nonascii(tree: ast.Module) -> set[str]:
    """How a script can put non-ASCII text on a standard stream: a print/write
    literal, an argparse string, or a non-ASCII module docstring given to argparse."""
    doc = ast.get_docstring(tree) or ""
    why: set[str] = set()
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
        if name in ("print", "write"):
            if any(isinstance(a, ast.Constant) and isinstance(a.value, str) and _nonascii(a.value)
                   for a in ast.walk(n)):
                why.add("print")
        elif name in ("ArgumentParser", "add_argument", "add_parser", "error", "exit"):
            for a in ast.walk(n):
                if isinstance(a, ast.Constant) and isinstance(a.value, str) and _nonascii(a.value):
                    why.add("argparse")
                if isinstance(a, ast.Name) and a.id == "__doc__" and _nonascii(doc):
                    why.add("doc-help")
    return why


def _held(path: Path) -> bool:
    body, top = _main_body(path)
    if body is None:
        return False
    if _calls_helper(body):
        return True
    return _inline(body) and not _module_imports_the_package(top)


def test_plant_every_script_that_prints_nonascii_sets_utf8_first():
    assert len(SCRIPTS) >= 700
    missing = []
    for p in SCRIPTS:
        tree = ast.parse(p.read_text(encoding="utf-8"))
        if prints_nonascii(tree) and not _held(p):
            missing.append(p.name)
    assert not missing, f"{len(missing)} of {len(SCRIPTS)} scripts: {missing}"


def test_the_census_sees_the_named_gate():
    """The rule is read through `prints_nonascii`; if it stopped seeing the very
    gate this row is about, the plant above would pass vacuously."""
    tree = ast.parse((ROOT / "scripts" / GATE).read_text(encoding="utf-8"))
    assert prints_nonascii(tree) >= {"print", "doc-help"}


def test_census_twin_an_ascii_only_script_is_not_held():
    tree = ast.parse('"""ascii"""\nimport argparse\n'
                     'def main():\n    print("ok")\n    argparse.ArgumentParser(description=__doc__)\n')
    assert prints_nonascii(tree) == set()
