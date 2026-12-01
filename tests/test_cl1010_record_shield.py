"""CL-1010 (F22 HARNESS-HYGIENE): a gate RUN never replaces a record.

The plants run the two real runners (`release_gates._default_runner` and
`scripts/mc_meta_plants_fire.py`'s `run`) on a planted gate in a temporary
tree whose `artifacts/` already holds a record, and read the record's bytes
after. On the runners without the shield the gate rewrites it (RED); the
twins write a NEW record, which must land where the gate wrote it, and keep
the gate's verdict. Nothing here arms the shield in the test process: every
armed run is a child process. Research note: research/R-CL1010-record-shield.md.
"""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import textwrap

import pytest

from adaptive_apex.governance import release_gates as RG

REPO = pathlib.Path(__file__).resolve().parents[1]
OLD = '{"verdict": "the committed record"}\n'


def _meta():
    spec = importlib.util.spec_from_file_location(
        "_mc_meta_plants_fire_cl1010", REPO / "scripts" / "mc_meta_plants_fire.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _tree(tmp_path, body: str, *, record: bool = True, name: str = "mc_planted.py",
          where: str = "artifacts/rec.json") -> pathlib.Path:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "artifacts").mkdir()
    (tmp_path / "data" / "runs").mkdir(parents=True)
    if record:
        (tmp_path / where).write_text(OLD, encoding="utf-8")
    head = ("import json, os, pathlib, subprocess, sys\n"
            "REPO = pathlib.Path(__file__).resolve().parents[1]\n"
            "REC = REPO / 'artifacts' / 'rec.json'\n")
    (tmp_path / "scripts" / name).write_text(head + textwrap.dedent(body), encoding="utf-8")
    return tmp_path / "scripts" / name


def _rec(tree: pathlib.Path, where: str = "artifacts/rec.json") -> str:
    return (tree / where).read_text(encoding="utf-8")


def _via_runner(gate: pathlib.Path) -> dict:
    tree = gate.parents[1]
    return RG._default_runner([sys.executable, str(gate)], str(tree), 120)


IN_PLACE = """
REC.write_text(json.dumps({"verdict": "this run"}), encoding="utf-8")
sys.exit(0)
"""


# --------------------------------------------------------------- the plants

def test_plant_the_release_runner_keeps_an_existing_record(tmp_path):
    """RED on the unshielded runner: the gate's `write_text` replaced the record."""
    gate = _tree(tmp_path, IN_PLACE)
    r = _via_runner(gate)
    assert r["rc"] == 0, r["tail"]
    assert _rec(tmp_path) == OLD


def test_plant_the_meta_sweep_keeps_an_existing_record(tmp_path):
    """RED on the unshielded sweep: a clean run of a gate rewrote its record."""
    gate = _tree(tmp_path, IN_PLACE)
    verdict, _ = _meta().run(str(gate), [], worlds=0, timeout=120)
    assert verdict == "GREEN"
    assert _rec(tmp_path) == OLD


def test_plant_a_gates_child_process_is_shielded_too(tmp_path):
    """The sweep runs gates that spawn Python children; the shield reaches them."""
    gate = _tree(tmp_path, """
    code = "import pathlib,sys; pathlib.Path(sys.argv[1]).write_text('child', encoding='utf-8')"
    rc = subprocess.run([sys.executable, "-c", code, str(REC)]).returncode
    sys.exit(rc)
    """)
    r = _via_runner(gate)
    assert r["rc"] == 0, r["tail"]
    assert _rec(tmp_path) == OLD


@pytest.mark.parametrize("how", ["open_w", "append", "json_dump", "os_replace", "os_open_trunc"])
def test_plant_every_write_shape_the_backlog_uses_is_kept(tmp_path, how):
    """The backlog's shapes (measured: 88 write_text, 42 open w/a, 1 os.replace)."""
    body = {
        "open_w": "with open(REC, 'w') as fh: fh.write('x')\n",
        "append": "with open(REC, 'a') as fh: fh.write('more')\n",
        "json_dump": "json.dump({'v': 1}, open(str(REC), 'w', encoding='utf-8'))\n",
        "os_replace": ("tmp = REPO / 'artifacts' / '.rec.tmp'\n"
                       "tmp.write_text('new', encoding='utf-8')\n"
                       "os.replace(tmp, REC)\n"),
        "os_open_trunc": ("fd = os.open(str(REC), os.O_WRONLY | os.O_TRUNC)\n"
                          "os.write(fd, b'x'); os.close(fd)\n"),
    }[how]
    gate = _tree(tmp_path, body + "sys.exit(0)\n")
    r = _via_runner(gate)
    assert r["rc"] == 0, r["tail"]
    assert _rec(tmp_path) == OLD


def test_plant_a_tracked_run_record_under_data_runs_is_kept(tmp_path):
    """`data/runs/` holds tracked run records (mc_f52_executor_writes, mc_executor)."""
    gate = _tree(tmp_path, """
    (REPO / 'data' / 'runs' / 'run.json').write_text('rewritten', encoding='utf-8')
    sys.exit(0)
    """, where="data/runs/run.json")
    r = _via_runner(gate)
    assert r["rc"] == 0, r["tail"]
    assert _rec(tmp_path, "data/runs/run.json") == OLD


# --------------------------------------------------------------- the twins

def test_twin_a_new_record_lands_where_the_gate_wrote_it(tmp_path):
    """R-CL244-2's reason stands: a NEW record is written in place."""
    gate = _tree(tmp_path, IN_PLACE, record=False)
    r = _via_runner(gate)
    assert r["rc"] == 0, r["tail"]
    assert json.loads(_rec(tmp_path)) == {"verdict": "this run"}


def test_twin_the_meta_sweep_still_creates_a_new_record(tmp_path):
    gate = _tree(tmp_path, IN_PLACE, record=False)
    verdict, _ = _meta().run(str(gate), [], worlds=0, timeout=120)
    assert verdict == "GREEN"
    assert json.loads(_rec(tmp_path)) == {"verdict": "this run"}


def test_twin_a_gate_reads_back_what_it_wrote(tmp_path):
    """The verdict cannot move: a gate that re-reads its own record reads its run."""
    gate = _tree(tmp_path, """
    REC.write_text('this run', encoding='utf-8')
    sys.exit(0 if REC.read_text(encoding='utf-8') == 'this run' else 1)
    """)
    r = _via_runner(gate)
    assert r["rc"] == 0, r["tail"]
    assert _rec(tmp_path) == OLD


def test_twin_a_red_gate_stays_red(tmp_path):
    gate = _tree(tmp_path, IN_PLACE.replace("sys.exit(0)", "sys.exit(1)"))
    assert _via_runner(gate)["rc"] == 1
    assert _rec(tmp_path) == OLD


def test_twin_a_child_rewrites_the_new_record_its_parent_made(tmp_path):
    """A run's own creation is shared with its children (own.list)."""
    gate = _tree(tmp_path, """
    REC.write_text('parent', encoding='utf-8')
    code = "import pathlib,sys; pathlib.Path(sys.argv[1]).write_text('child', encoding='utf-8')"
    subprocess.run([sys.executable, "-c", code, str(REC)], check=True)
    sys.exit(0 if REC.read_text(encoding='utf-8') == 'child' else 1)
    """, record=False)
    r = _via_runner(gate)
    assert r["rc"] == 0, r["tail"]
    assert _rec(tmp_path) == "child"


def test_twin_a_child_reads_its_parents_redirected_record(tmp_path):
    gate = _tree(tmp_path, """
    REC.write_text('parent run', encoding='utf-8')
    code = "import pathlib,sys; print(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))"
    out = subprocess.run([sys.executable, "-c", code, str(REC)], capture_output=True, text=True).stdout
    sys.exit(0 if out.strip() == 'parent run' else 1)
    """)
    r = _via_runner(gate)
    assert r["rc"] == 0, r["tail"]
    assert _rec(tmp_path) == OLD


def test_twin_the_kept_record_is_named_on_stderr(tmp_path):
    gate = _tree(tmp_path, IN_PLACE)
    r = _via_runner(gate)
    assert "[record_shield] 1 existing record(s) kept in place" in r["tail"]


def test_a_deletion_is_named_as_an_escape_not_hidden(tmp_path):
    """Stated limit: a deletion is not prevented, and it is named."""
    gate = _tree(tmp_path, "os.remove(REC)\nsys.exit(0)\n")
    r = _via_runner(gate)
    assert "NOT redirected" in r["tail"] and "os.remove" in r["tail"]


def test_an_earlier_sitecustomize_is_chained_not_shadowed(tmp_path):
    from adaptive_apex.governance import record_shield as RS
    other = tmp_path / "other"
    other.mkdir()
    (other / "sitecustomize.py").write_text("import os\nos.environ['CHAINED'] = '1'\n", encoding="utf-8")
    gate = _tree(tmp_path, IN_PLACE.replace("sys.exit(0)",
                                            "sys.exit(0 if os.environ.get('CHAINED') == '1' else 3)"))
    env = RS.child_env(dict(os.environ, PYTHONPATH=str(other)), tmp_path / "scratch", tmp_path)
    p = subprocess.run([sys.executable, str(gate)], cwd=str(tmp_path), env=env,
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    assert _rec(tmp_path) == OLD


def test_the_shield_module_imports_nothing_from_the_tree():
    """A runner arms it by file path in a child that may import nothing."""
    src = (REPO / "adaptive_apex" / "governance" / "record_shield.py").read_text(encoding="utf-8")
    assert "adaptive_apex" not in "\n".join(l for l in src.splitlines()
                                            if l.startswith(("import ", "from ")))
