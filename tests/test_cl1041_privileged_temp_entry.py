"""CL-1041 (F267-PRIVILEGED-TEMP-ENTRY): the scratch sweep names entries in the temp folder, and in
pytest's `pytest-of-<user>`, that this account cannot open, when each was made and who owns it; an
entry whose owner it cannot even ask is PRIVILEGED. Before this, nothing reported them (measured
2026-12-03: four entries of 2026-11-29 04:26-04:27 refuse listing, readlink and the owner query).

RED plant: an entry this account cannot open is NAMED, with its class. GREEN twin: the same tree with
every entry openable reports none. Research: research/R-CL1041-privileged-temp-entry.md.
"""

from __future__ import annotations

import getpass
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _sweep():
    spec = importlib.util.spec_from_file_location("scratch_sweep_cl1041", ROOT / "tools" / "scratch_sweep.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _this_account() -> str:
    """This process's account, read from its TOKEN (F118 / CL-1100). `getpass.getuser()` reads only
    the environment on Windows and raised `OSError: No username set in the environment` in the
    sealed suite's hermetic lane, whose allow-list environment sets no USERNAME. The ACL and the
    owner query act on the token's account whatever the environment says, so the test reads that."""
    if os.name != "nt":
        return getpass.getuser()
    import ctypes
    n = ctypes.c_ulong(257)
    buf = ctypes.create_unicode_buffer(n.value)
    if not ctypes.WinDLL("advapi32", use_last_error=True).GetUserNameW(buf, ctypes.byref(n)):
        raise OSError(ctypes.get_last_error(), "GetUserNameW failed")
    return buf.value


def _tree(base: Path) -> dict:
    base.mkdir()
    pr = _sweep().pytest_root(base)
    pr.mkdir()
    made = {"top": base / "ag-abcdefgh", "pyrun": pr / "pytest-12625", "ok": pr / "pytest-12675"}
    for p in made.values():
        p.mkdir()
    return made


def test_red_plant_names_a_privileged_and_a_locked_entry(tmp_path):
    """The fault: entries this account cannot open. One answers the owner query (LOCKED), one does
    not (PRIVILEGED). Both are named, each with its path, kind, made time and class."""
    s = _sweep()
    made = _tree(tmp_path / "base")
    shut = {str(made["top"]), str(made["pyrun"])}
    owners = {str(made["top"]): ("HOST\\info", None), str(made["pyrun"]): (None, 5)}
    rows = s.foreign_entries(tmp_path / "base", refused=lambda p, link: p in shut, owner=lambda p: owners[p])
    by = {r["path"]: r for r in rows}
    assert set(by) == shut
    assert by[str(made["pyrun"])]["class"] == s.PRIVILEGED
    assert by[str(made["pyrun"])]["owner_refused"] == 5
    assert by[str(made["top"])]["class"] == s.LOCKED
    assert by[str(made["top"])]["owner"] == "HOST\\info"
    assert all(r["kind"] == "dir" and r["made"] for r in rows)
    text = "\n".join(s.foreign_lines(rows))
    assert "FOREIGN: 2 entries" in text and "1 PRIVILEGED" in text and "operator's act" in text


def test_green_twin_every_entry_opens_reports_none(tmp_path):
    """Same tree, same path, nothing refused: no entry is named and the report says so."""
    s = _sweep()
    _tree(tmp_path / "base")
    rows = s.foreign_entries(tmp_path / "base", refused=lambda p, link: False, owner=lambda p: ("x", None))
    assert rows == []
    assert s.foreign_lines(rows) == ["FOREIGN: none (every entry here opens for this account)"]


def test_the_report_prints_the_foreign_section_and_removes_nothing(tmp_path, capsys):
    """The default report (no --apply) carries the FOREIGN section and leaves every entry in place."""
    s = _sweep()
    made = _tree(tmp_path / "base")
    assert s.main(["--base", str(tmp_path / "base")]) == 0
    out = capsys.readouterr().out
    assert "FOREIGN: none" in out
    assert all(p.exists() for p in made.values())


@pytest.mark.skipif(os.name != "nt" or shutil.which("icacls") is None, reason="a real ACL plant needs icacls")
def test_real_acl_plant_is_named_locked_with_this_owner(tmp_path):
    """On the real filesystem: a folder whose DACL denies this account listing is refused, and as its
    owner this account still answers the owner query, so it is LOCKED, not PRIVILEGED."""
    s = _sweep()
    made = _tree(tmp_path / "base")
    who = _this_account()                     # CL-1100: the token's account, not the environment's
    target = str(made["pyrun"])
    subprocess.run(["icacls", target, "/deny", f"{who}:(RD)"], check=True, capture_output=True)
    try:
        rows = s.foreign_entries(tmp_path / "base")
        by = {r["path"]: r for r in rows}
        assert target in by, rows
        assert by[target]["class"] == s.LOCKED
        assert by[target]["owner"] and by[target]["owner"].lower().endswith("\\" + who.lower())
        assert str(made["ok"]) not in by
    finally:
        subprocess.run(["icacls", target, "/remove:d", who], capture_output=True)


def test_a_file_is_never_judged_foreign(tmp_path):
    """Break-test of 2026-12-03: a busy .tmp file refuses with a sharing violation, which is not a
    foreign owner; files are not judged, so none is ever named."""
    s = _sweep()
    f = tmp_path / "busy.tmp"
    f.write_bytes(b"x")
    assert s._refused(str(f), False) is False


def test_many_entries_are_grouped_by_prefix_with_their_window(tmp_path):
    """Break-test of 2026-12-03: the first live run found 13,521; past `each` the report groups by
    class, parent and prefix with count and first/last made, and gives the hours they were made."""
    s = _sweep()
    rows = [{"path": str(tmp_path / f"mc-hc-{i:08d}"), "kind": "dir", "made": f"2026-11-29 0{2 + i % 3}:00:00",
             "owner": None, "owner_refused": 5, "class": s.PRIVILEGED} for i in range(25)]
    lines = s.foreign_lines(rows, each=20)
    assert lines[0] == "FOREIGN: 25 entries this account cannot open"
    grouped = [l for l in lines if "mc-hc-" in l]
    assert len(grouped) == 1 and " 25 " in grouped[0]
    assert "2026-11-29 02:00:00 .. 2026-11-29 04:00:00" in grouped[0]
    assert any(l.strip().startswith("PRIVILEGED by hour made: 02h:9 03h:8 04h:8") for l in lines)
    assert not any(str(tmp_path) in l for l in lines)


def test_owner_of_answers_for_an_entry_this_account_made(tmp_path):
    s = _sweep()
    p = tmp_path / "mine"
    p.mkdir()
    who, err = s.owner_of(str(p))
    assert err is None and who and who.lower().endswith(_this_account().lower())    # CL-1100
