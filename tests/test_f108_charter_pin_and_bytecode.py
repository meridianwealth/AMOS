"""F108-ENVIRONMENT-PINS, CL-1355 and CL-1243 (session A9, 2026-12-24).

CL-1355: `release.verify` skipped every `__pycache__`, and CPython runs a
cached .pyc whose header matches its source without reading the source, so a
planted pyc beside an untouched source ran while verify read OK. Now every
pyc the interpreter WOULD load is compared with a fresh compile of its source.

CL-1243: the loops' `l_emitter._identity_gate` ran whatever
`check_invariants.py` was in the charter working tree (through the import
system, so through the charter's own `.pyc`), no release pinned it, an absent
checker turned the gate off, and the release gate's export had no charter, so
the bridge tests skipped in every gate. Now the stamp pins the checker and the
bridge files, the gate blocks on a moved or absent pinned checker and runs the
verified bytes, the release gate's suite runs with a charter copy, and a plain
adopt refuses a moved charter.

Plants are RED on base f2516d499 (research/data/R-F108/plants_on_head.txt);
each has a GREEN twin on the same path.
"""
from __future__ import annotations

import importlib.util
import json
import marshal
import os
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import live_root as LR
from adaptive_apex.governance import release as R
from adaptive_apex.reporting import l_emitter

REPO = Path(__file__).resolve().parents[1]
TAG = sys.implementation.cache_tag
SRC = "VALUE = 1\n\ndef f():\n    return VALUE\n"


def _tool():
    sys.path.insert(0, str(REPO / "tools"))
    try:
        import release as T                         # tools/release.py
    finally:
        sys.path.pop(0)
    return T


def _pyc_bytes(code, src: Path, *, hash_based: bool = False, checked: bool = True,
               magic: bytes = None) -> bytes:
    magic = magic or importlib.util.MAGIC_NUMBER
    if hash_based:
        flags = 0b1 | (0b10 if checked else 0)
        head = flags.to_bytes(4, "little") + importlib.util.source_hash(src.read_bytes())
    else:
        st = src.stat()
        head = (0).to_bytes(4, "little") + (int(st.st_mtime) & 0xFFFFFFFF).to_bytes(4, "little") \
            + (st.st_size & 0xFFFFFFFF).to_bytes(4, "little")
    return magic + head + marshal.dumps(code)


def _plant(src: Path, extra: str = "PLANTED = 'bytecode not in manifest'\n", *, opt: int = 0,
           tag: str = TAG, **kw) -> Path:
    """A pyc compiled from the source PLUS a line, its header stamped to match
    the untouched source (the audit's plant, W11.02)."""
    code = compile(src.read_text() + extra, str(src), "exec", dont_inherit=True, optimize=opt)
    pc = src.parent / "__pycache__"
    pc.mkdir(exist_ok=True)
    name = f"{src.stem}.{tag}" + (f".opt-{opt}" if opt else "") + ".pyc"
    p = pc / name
    p.write_bytes(_pyc_bytes(code, src, **kw))
    return p


def _honest(src: Path) -> Path:
    import py_compile
    return Path(py_compile.compile(str(src), doraise=True))


def _release(tmp_path) -> Path:
    """A release folder: one package, its manifest and stamp, no junctions."""
    root = tmp_path / "rel"
    pkg = root / "pkg"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "mod.py").write_text(SRC, encoding="utf-8")
    man = R.manifest_of(root)
    (root / R.MANIFEST).write_text(json.dumps(man), encoding="utf-8")
    st = {"release_id": "r20261224-0000000", "commit": "0" * 40, "live_root": str(tmp_path),
          "junctions": {}, "manifest_digest": R.manifest_digest(man)}
    (root / R.STAMP).write_text(json.dumps(st), encoding="utf-8")
    return root


# ------------------------------------------------------------ CL-1355
def test_plant_a_forged_pyc_beside_an_untouched_source_fails_verify(tmp_path):
    root = _release(tmp_path)
    _plant(root / "pkg" / "mod.py")
    # the plant is real: the interpreter runs the pyc, not the source
    out = subprocess.run([sys.executable, "-c", "import pkg.mod as m; print(getattr(m, 'PLANTED', None))"],
                         cwd=str(root), capture_output=True, text=True,
                         env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert out.stdout.strip() == "bytecode not in manifest", out.stderr
    v = R.verify(root, against_commit=False)
    assert not v.ok and any("bytecode pkg/__pycache__/mod." in r for r in v.reasons), v.reasons


def test_twin_an_honest_pyc_reads_ok_and_is_counted(tmp_path):
    root = _release(tmp_path)
    _honest(root / "pkg" / "mod.py")
    v = R.verify(root, against_commit=False)
    assert v.ok, v.reasons
    assert v.bytecode["counts"]["HONEST"] == 1 and v.bytecode["files"] == 1


def test_a_stale_pyc_runs_nowhere_and_is_allowed(tmp_path):
    """A cache is allowed to exist, not to lie: a forged pyc whose header no
    longer matches its source is never loaded (the loader recompiles)."""
    root = _release(tmp_path)
    src = root / "pkg" / "mod.py"
    p = _plant(src)
    data = bytearray(p.read_bytes())
    data[12:16] = (src.stat().st_size + 1).to_bytes(4, "little")
    p.write_bytes(bytes(data))
    v = R.verify(root, against_commit=False)
    assert v.ok and v.bytecode["counts"]["STALE"] == 1, v.reasons


def test_plant_an_unchecked_hash_pyc_runs_whatever_the_source_says(tmp_path):
    """PEP 552: an UNCHECKED hash pyc is loaded without reading the source at
    all, so even a header that names nothing current must be the source."""
    root = _release(tmp_path)
    _plant(root / "pkg" / "mod.py", hash_based=True, checked=False)
    v = R.verify(root, against_commit=False)
    assert not v.ok and "UNCHECKED hash" in " ".join(v.reasons)


def test_a_checked_hash_pyc_of_the_source_is_honest_and_a_forged_one_differs(tmp_path):
    root = _release(tmp_path)
    src = root / "pkg" / "mod.py"
    pc = src.parent / "__pycache__"; pc.mkdir()
    (pc / f"mod.{TAG}.pyc").write_bytes(_pyc_bytes(compile(SRC, str(src), "exec", dont_inherit=True), src, hash_based=True))
    assert R.verify(root, against_commit=False).ok
    _plant(src, hash_based=True)
    assert not R.verify(root, against_commit=False).ok


def test_plant_an_optimised_forgery_differs(tmp_path):
    root = _release(tmp_path)
    _plant(root / "pkg" / "mod.py", opt=1)
    v = R.verify(root, against_commit=False)
    assert not v.ok and "opt 1" in " ".join(v.reasons)


def test_foreign_tag_rejected_magic_and_orphan_are_counted_not_refused(tmp_path):
    root = _release(tmp_path)
    src = root / "pkg" / "mod.py"
    _plant(src, tag="cpython-313")
    p = _plant(src)
    p.write_bytes(b"\x00\x00\r\n" + p.read_bytes()[4:])          # another interpreter's magic
    (src.parent / "__pycache__" / f"gone.{TAG}.pyc").write_bytes(b"x" * 20)
    v = R.verify(root, against_commit=False)
    c = v.bytecode["counts"]
    assert v.ok and (c["FOREIGN"], c["REJECTED"], c["ORPHAN"]) == (1, 1, 1), (c, v.reasons)


def test_a_junction_is_never_walked_for_bytecode(tmp_path):
    root = _release(tmp_path)
    outside = tmp_path / "outside"; (outside).mkdir()
    (outside / "m.py").write_text(SRC, encoding="utf-8")
    _plant(outside / "m.py")
    R.make_junction(root / "data", outside)
    try:
        assert R.bytecode_reading(root)["files"] == 0
    finally:
        R.remove_junction(root / "data")


# ------------------------------------------------------------ CL-1243: the emitter's gate
CHECKER = "def check(obj, record_seq=True):\n    return list(obj.get('planted_violations', []))\n"


def _charter(tmp_path, body: str = CHECKER) -> Path:
    ch = tmp_path / "charter"
    (ch / "scripts").mkdir(parents=True)
    (ch / "bridge").mkdir()
    (ch / "contract").mkdir()
    (ch / "state").mkdir()
    (ch / "scripts" / "check_invariants.py").write_text(body, encoding="utf-8")
    (ch / "scripts" / "check_contract.py").write_text("def _validate(*a): return []\n", encoding="utf-8")
    (ch / "bridge" / "serve.py").write_text("SERVE = 1\n", encoding="utf-8")
    (ch / "contract" / "inputs.schema.json").write_text("{}", encoding="utf-8")
    (ch / "state" / "L.json").write_text("{\"live\": true}", encoding="utf-8")
    return ch


def _pin(ch: Path) -> dict:
    return R.charter_pin(ch)


def test_twin_the_pinned_checker_runs_and_its_violations_block(tmp_path):
    ch = _charter(tmp_path)
    pin = _pin(ch)
    obj = {"planted_violations": ["I9: planted"]}
    assert l_emitter._identity_gate(obj, str(tmp_path), pin=pin, charter_root=str(ch)) == ["I9: planted"]
    assert l_emitter._identity_gate({}, str(tmp_path), pin=pin, charter_root=str(ch)) == []


def test_plant_an_edited_checker_blocks_instead_of_running(tmp_path):
    ch = _charter(tmp_path)
    pin = _pin(ch)
    (ch / "scripts" / "check_invariants.py").write_text(
        "def check(obj, record_seq=True):\n    return []\n", encoding="utf-8")   # gate silently off
    v = l_emitter._identity_gate({"planted_violations": ["I9"]}, str(tmp_path), pin=pin, charter_root=str(ch))
    assert len(v) == 1 and "not the" in v[0] and "pinned" in v[0], v


def test_plant_an_absent_pinned_checker_blocks(tmp_path):
    ch = _charter(tmp_path)
    pin = _pin(ch)
    (ch / "scripts" / "check_invariants.py").unlink()
    v = l_emitter._identity_gate({}, str(tmp_path), pin=pin, charter_root=str(ch))
    assert len(v) == 1 and "ABSENT" in v[0], v


def test_twin_with_nothing_pinned_an_absent_checker_still_skips(tmp_path):
    """Existing behaviour stands where nothing is pinned (the working tree,
    a release built before CL-1243)."""
    ch = _charter(tmp_path)
    (ch / "scripts" / "check_invariants.py").unlink()
    assert l_emitter._identity_gate({}, str(tmp_path), pin=None, charter_root=str(ch)) == []


def test_plant_the_checkers_own_pyc_is_never_what_runs(tmp_path):
    """The import system would run the charter's cached pyc in place of its
    source (CL-1355's mechanism, one tree over): a forged one that returns
    no violations must not switch the gate off."""
    ch = _charter(tmp_path)
    src = ch / "scripts" / "check_invariants.py"
    _plant(src, extra="def check(obj, record_seq=True):\n    return []\n")
    v = l_emitter._identity_gate({"planted_violations": ["I9"]}, str(tmp_path), pin=None, charter_root=str(ch))
    assert v == ["I9"], v


def test_the_release_pin_is_read_from_the_running_releases_stamp(tmp_path, monkeypatch):
    rel = tmp_path / "rel"; rel.mkdir()
    (rel / LR.STAMP).write_text(json.dumps({"release_id": "r", "charter": {"checker": "ab" * 20}}),
                                encoding="utf-8")
    monkeypatch.setattr(l_emitter, "REPO", str(rel))
    assert l_emitter._release_charter_pin() == {"checker": "ab" * 20}
    monkeypatch.setattr(l_emitter, "REPO", str(tmp_path / "no-stamp"))
    assert l_emitter._release_charter_pin() is None


# ------------------------------------------------------------ CL-1243: stamp, reading, gate, adopt
def _stamped(tmp_path, ch: Path, *, pin: bool = True) -> Path:
    rel = tmp_path / "rel"; rel.mkdir()
    (rel / LR.STAMP).write_text(json.dumps({"release_id": "r20261224-0000000"}), encoding="utf-8")
    if pin:
        R.record_charter(rel, ch)
    return rel


@pytest.mark.parametrize("act,status,refuses", [
    ("none", "SAME", False), ("bridge", "MOVED", True), ("checker", "MOVED", True),
    ("delete", "ABSENT", True), ("unpinned", "UNPINNED", False)])
def test_the_charter_reading_and_the_adopt_refusal(tmp_path, act, status, refuses, capsys):
    ch = _charter(tmp_path)
    rel = _stamped(tmp_path, ch, pin=act != "unpinned")
    if act == "bridge":
        (ch / "bridge" / "serve.py").write_text("SERVE = 2\n", encoding="utf-8")
    elif act == "checker":
        (ch / "scripts" / "check_invariants.py").write_text(CHECKER + "# edited\n", encoding="utf-8")
    elif act == "delete":
        (ch / "scripts" / "check_invariants.py").unlink()
    assert R.charter_reading(rel)[0] == status
    assert bool(_tool()._charter_refuses(rel)) is refuses


def test_the_pin_records_the_charter_commit_and_names_a_file_that_differs_from_it(tmp_path):
    ch = _charter(tmp_path)
    g = ["git", "-C", str(ch), "-c", "user.email=t@t", "-c", "user.name=t", "-c", "core.autocrlf=false"]
    subprocess.run(g[:3] + ["init", "-q"], check=True)
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-qm", "c"], check=True)
    p = R.charter_pin(ch)
    assert p["commit"] and p["differs_from_commit"] == [] and p["git_error"] is None
    (ch / "bridge" / "serve.py").write_text("SERVE = 3\n", encoding="utf-8")
    assert R.charter_pin(ch)["differs_from_commit"] == ["bridge/serve.py"]


def test_plant_the_release_gates_suite_runs_with_a_charter_copy(tmp_path, monkeypatch):
    """Before: the export had no charter beside it and the bridge tests read
    SKIPPED in every gate. The suite now sees APEX_CHARTER_ROOT naming a COPY
    (never the live page's state), restored when the gate ends."""
    T = _tool()
    ch = _charter(tmp_path)
    rel = _stamped(tmp_path, ch)
    _honest(ch / "scripts" / "check_invariants.py")
    seen = {}

    def fake_body(live, release_root, *a, **k):
        croot = os.environ.get("APEX_CHARTER_ROOT")
        seen["root"] = croot
        seen["serve"] = os.path.exists(os.path.join(croot, "bridge", "serve.py"))
        seen["state"] = sorted(os.listdir(os.path.join(croot, "state")))
        seen["pycache"] = os.path.exists(os.path.join(croot, "scripts", "__pycache__"))
        return {"status": "PASS"}
    monkeypatch.setattr(T, "_gate_body", fake_body)
    monkeypatch.setenv("APEX_CHARTER_ROOT", "sentinel")
    g = T.gate(tmp_path, rel, python="py", run_tests=True)
    assert seen["serve"] and seen["state"] == [] and not seen["pycache"], seen
    assert Path(seen["root"]) != ch and g["charter"]["status"] == "COPIED", g["charter"]
    assert os.environ["APEX_CHARTER_ROOT"] == "sentinel" and not Path(seen["root"]).exists()
    # twin: a charter moved since the pin is copied and named MOVED
    (ch / "bridge" / "serve.py").write_text("SERVE = 9\n", encoding="utf-8")
    g = T.gate(tmp_path, rel, python="py", run_tests=True)
    assert g["charter"]["status"] == "MOVED" and g["charter"]["moved_since_pin"] == ["bridge/serve.py"]


def test_the_bridge_tests_read_the_charter_the_gate_names(tmp_path):
    """The bridge tests' module skip reads `l_emitter.CHARTER_ROOT`, which
    reads APEX_CHARTER_ROOT at import: a fresh interpreter given a copy sees
    the copy's serve.py, so the tests run instead of skipping."""
    ch = _charter(tmp_path)
    out = subprocess.run([sys.executable, "-c",
                          "from adaptive_apex.reporting.l_emitter import CHARTER_ROOT; print(CHARTER_ROOT)"],
                         cwd=str(REPO), capture_output=True, text=True,
                         env=dict(os.environ, APEX_CHARTER_ROOT=str(ch), PYTHONDONTWRITEBYTECODE="1"))
    assert Path(out.stdout.strip()) == ch, out.stderr


def test_plant_a_forged_pyc_in_the_release_environment_refuses_verify_and_adopt(tmp_path):
    """F112's clone copies the RECORD-listed .pyc files unhashed; the loops'
    interpreter runs them in place of their sources all the same."""
    T = _tool()
    rd = tmp_path / "releases"
    rel = rd / "r20261224-0000000"; rel.mkdir(parents=True)
    site = rd / "_env" / "abc" / "Lib" / "site-packages" / "dist"
    site.mkdir(parents=True)
    (site / "mod.py").write_text(SRC, encoding="utf-8")
    entry = {"root": "_env/abc"}
    _honest(site / "mod.py")
    bc, bad = T._env_bytecode(rel, entry)
    assert bad == "" and bc["counts"]["HONEST"] == 1          # twin
    _plant(site / "mod.py")
    bc, bad = T._env_bytecode(rel, entry)
    assert "not their source" in bad and "dist/__pycache__/mod." in bad, bad
    assert T._env_bytecode(rel, None) == (None, "")


@pytest.mark.parametrize("where", ["release", "release environment"])
def test_plant_the_nightly_question_reads_a_forged_pyc_amber_between_adoptions(tmp_path, where):
    """`verify` runs only when someone runs it; the nightly HC.release.environment
    now reads the same bytecode in the current release and its environment."""
    from adaptive_apex.governance import environment as E
    from adaptive_apex.governance import release_env as RE
    from adaptive_apex.health.environment_pins import environment_receipt
    from tests.test_environment_pins import _release as env_release, planted
    s = planted()
    live, rel = env_release(tmp_path, E.stamp_record(s))
    env = rel.parent / "_env" / "abc"
    st = json.loads((rel / LR.STAMP).read_text(encoding="utf-8"))
    st[RE.STAMP_KEY] = {"root": "_env/abc"}
    (rel / LR.STAMP).write_text(json.dumps(st), encoding="utf-8")
    base = rel if where == "release" else env
    (base / "pkg").mkdir(parents=True)
    (base / "pkg" / "mod.py").write_text(SRC, encoding="utf-8")
    _honest(base / "pkg" / "mod.py")
    rc = environment_receipt("2026-12-24", str(live), now=s)
    assert rc.outcome == "GREEN" and f"{where} bytecode: 1 cached files (HONEST 1)" in rc.detail, rc.detail
    _plant(base / "pkg" / "mod.py")
    rc = environment_receipt("2026-12-24", str(live), now=s)
    assert rc.outcome == "AMBER" and f"in the {where} are not their source" in rc.detail, rc.detail
    assert environment_receipt("2026-12-24", str(live), shadow=True, now=s).outcome == "SKIPPED"
