"""F118 (2026-11-09, session adaptive-apex-oneclick-prod-21): `tools/release.py`
`main` must run when its stdout is not a real text stream.

CL-535 made `main` call `sys.stdout.reconfigure(line_buffering=True)`. A caller
that captures `main` into a StringIO (`scripts/mc_f109_adopt_authority.py`) then
crashed with AttributeError before any verdict, on every promotion since
2026-11-04. The plant is the unguarded call; the twin is a real stream, which
must still be made line-buffered.
"""
from __future__ import annotations

import importlib.util
import io
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _release():
    spec = importlib.util.spec_from_file_location("amos_tools_release_f118", REPO / "tools" / "release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_main_runs_with_a_captured_stdout(monkeypatch):
    mod = _release()
    buf = io.StringIO()
    monkeypatch.setattr(sys, "stdout", buf)
    with pytest.raises(SystemExit) as e:
        mod.main(["--help"])
    assert e.value.code == 0
    assert "usage" in buf.getvalue().lower()


def test_the_plant_an_unguarded_reconfigure_crashes_on_a_captured_stdout(monkeypatch):
    monkeypatch.setattr(sys, "stdout", io.StringIO())
    with pytest.raises(AttributeError):
        sys.stdout.reconfigure(line_buffering=True)


def test_the_twin_a_real_stream_is_still_made_line_buffered(monkeypatch, tmp_path):
    mod = _release()
    fh = open(tmp_path / "out.txt", "w", encoding="utf-8")
    try:
        monkeypatch.setattr(sys, "stdout", fh)
        assert fh.line_buffering is False
        with pytest.raises(SystemExit):
            mod.main(["--help"])
        assert fh.line_buffering is True
    finally:
        monkeypatch.undo()
        fh.close()
