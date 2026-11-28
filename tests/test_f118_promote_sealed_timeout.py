"""F118 (2026-11-10, session adaptive-apex-oneclick-prod-21): the promotion passes
the sealed suite an explicit per-lane limit.

Without one, `sealed_suite.run` took its default of 3600 s. The hermetic lane runs
in 1,627 s alone, but inside a promotion beside a peer's close and four gate slots
its last workers were stopped at 3,606 s, so the lane read INCOMPLETE and every
promotion was refused with no verdict. These tests pin that the limit reaches
`sealed_suite.run`, that the command line can set it, and that HEAD's call before
the fix (the plant) passed none.
"""
from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _promote():
    spec = importlib.util.spec_from_file_location("amos_tools_promote_f118", REPO / "tools" / "promote.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Stop(Exception):
    pass


def _capture(monkeypatch, mod):
    from adaptive_apex.governance import sealed_suite as SS
    seen = {}

    def fake_run(*a, **k):
        seen.update(k)
        raise _Stop()
    monkeypatch.setattr(SS, "run", fake_run)
    monkeypatch.setattr(mod.P, "tree_of", lambda *a, **k: "t" * 40)
    monkeypatch.setattr(mod.P, "anchor", lambda *a, **k: (None, "none"))
    return seen


def test_the_default_limit_reaches_the_sealed_suite(monkeypatch):
    mod = _promote()
    seen = _capture(monkeypatch, mod)
    import datetime as dt
    with pytest.raises(_Stop):
        mod.build_record(REPO, "c" * 40, on=dt.date(2026, 11, 10), python="py", workers=1, keep=False)
    assert seen.get("timeout") == mod.SEALED_TIMEOUT_S == 7200


def test_a_given_limit_reaches_the_sealed_suite(monkeypatch):
    mod = _promote()
    seen = _capture(monkeypatch, mod)
    import datetime as dt
    with pytest.raises(_Stop):
        mod.build_record(REPO, "c" * 40, on=dt.date(2026, 11, 10), python="py", workers=1, keep=False,
                         sealed_timeout=123.0)
    assert seen.get("timeout") == 123.0


def test_the_plant_the_call_without_a_limit_passes_none():
    """The shape HEAD had before the fix: `SS.run(...)` with no `timeout` keyword,
    which lets the lane take `sealed_suite.run`'s 3600 s default."""
    plant = "sealed = SS.run(live, full, python=python, workers=workers, on=on, keep=keep)"
    call = ast.parse(plant).body[0].value
    assert "timeout" not in {k.arg for k in call.keywords}
    src = (REPO / "tools" / "promote.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute) and n.func.attr == "run"
             and isinstance(n.func.value, ast.Name) and n.func.value.id == "SS"]
    assert calls and all("timeout" in {k.arg for k in c.keywords} for c in calls)


def test_the_command_line_carries_the_limit():
    src = (REPO / "tools" / "promote.py").read_text(encoding="utf-8")
    assert '"--sealed-timeout"' in src and "sealed_timeout=a.sealed_timeout" in src
