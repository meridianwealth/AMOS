"""F140 / CL-1661 (session A7, 2026-12-24): a gate that needs positional arguments must REFUSE when run bare,
in a form the release and promotion gate runner reads as NEEDS_ARGS, never crash into a RED.

The fault: `scripts/mc_r_cl1103_1_read_index.py` `main` read `argv[1]`, `argv[2]` with no usage check, so the
release gate (which runs every selected gate with no arguments, `release_gates.run_gates`) saw an IndexError,
rc 1, and read RED on every release and close since c385efad. `scripts/mc_cl1200_settle_lag.py` `main` had
the same shape (`argv[1]`). `release_gates.read_run` reads an argparse usage exit (rc 2, "usage:") as
NEEDS_ARGS (F118 / CL-543), so the mechanism is argparse positionals, and the census below keeps the class shut
for gates written later.

PLANT (RED on the pre-fix bytes): each gate run bare reads RED through `read_run`.
TWIN  (GREEN, same path): the same run of the fixed gate reads NEEDS_ARGS.
CENSUS: no `scripts/mc_*.py` `main` indexes argv by a constant position >= 1 outside a branch whose condition
reads argv.
"""
from __future__ import annotations

import ast
import glob
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import release_gates as RG  # noqa: E402

GATES = ("scripts/mc_r_cl1103_1_read_index.py", "scripts/mc_cl1200_settle_lag.py")


def _bare_run(path: Path) -> dict:
    # a planted copy lives outside the tree, so the tree is put on its path the way `scripts/` finds it
    env = dict(os.environ, PYTHONPATH=str(REPO), PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, str(path)], cwd=str(REPO), capture_output=True, text=True,
                       timeout=120, stdin=subprocess.DEVNULL, env=env)
    return {"rc": p.returncode, "tail": (p.stdout + p.stderr)[-600:]}


def _verdict(src: str, r: dict) -> str:
    sig = RG.signal_of(src)
    if sig["kind"] != "RUN":
        return sig["kind"]
    return RG.read_run(r, sig.get("arg_refusals", ()), sig.get("exit_refusals", ()))


@pytest.mark.parametrize("gate", GATES)
def test_plant_the_unguarded_argv_shape_run_bare_reads_red(gate, tmp_path):
    """RED plant: the gate's `main` with its argv line put back to the pre-fix positional read."""
    src = (REPO / gate).read_text(encoding="utf-8")
    tree = ast.parse(src)
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    lines = src.splitlines(keepends=True)
    body_start = main.body[0].lineno - 1
    # the pre-fix shape: the first statement of main indexes argv positionally, unguarded
    planted = "".join(lines[:body_start]) + "    argv[1], argv[2]\n" + "".join(lines[body_start:])
    f = tmp_path / Path(gate).name
    f.write_text(planted, encoding="utf-8")
    r = _bare_run(f)
    assert "IndexError" in r["tail"], r
    assert _verdict(planted, r) == RG.RED


@pytest.mark.parametrize("gate", GATES)
def test_twin_the_gate_run_bare_reads_needs_args(gate):
    """GREEN twin: the same bare run of the shipped gate reads NEEDS_ARGS, not RED."""
    src = (REPO / gate).read_text(encoding="utf-8")
    r = _bare_run(REPO / gate)
    assert "IndexError" not in r["tail"], r
    assert r["rc"] == 2 and "usage:" in r["tail"], r
    assert _verdict(src, r) == RG.NEEDS_ARGS


def _unguarded_positional_argv(src: str) -> list:
    tree = ast.parse(src)
    out = []
    for fn in ast.walk(tree):
        if not (isinstance(fn, ast.FunctionDef) and fn.name == "main"):
            continue

        def visit(node, guarded):
            if isinstance(node, ast.If) and "argv" in ast.unparse(node.test):
                for ch in node.body + node.orelse:
                    visit(ch, True)
                return
            if (isinstance(node, ast.Subscript) and ast.unparse(node.value) in ("argv", "sys.argv")
                    and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, int)
                    and node.slice.value >= 1 and not guarded):
                out.append(node.lineno)
            for ch in ast.iter_child_nodes(node):
                visit(ch, guarded)

        visit(fn, False)
    return out


def test_census_no_gate_main_indexes_argv_positionally_unguarded():
    bad = {}
    for f in sorted(glob.glob(str(REPO / "scripts" / "mc_*.py"))):
        hits = _unguarded_positional_argv(Path(f).read_text(encoding="utf-8"))
        if hits:
            bad[Path(f).name] = hits
    assert bad == {}, bad


def test_census_reader_sees_the_fault_shape_and_passes_a_guarded_one():
    assert _unguarded_positional_argv("def main(argv):\n    x = argv[1]\n") == [2]
    assert _unguarded_positional_argv(
        "def main(argv):\n    if argv and argv[0] == 'w':\n        return argv[1]\n") == []
