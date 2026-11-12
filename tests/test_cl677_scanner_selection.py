"""F140 / CL-677 — the close runs the tests that SCAN a changed file's folder
(`adaptive_apex/governance/test_scanners.py`, `handoff_check.select_tests`; pre-registration E4 in
`research/R-F140-rerun-pin-and-env-label.md`)."""
from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import test_scanners as TSC
from adaptive_apex.governance import test_select as TS

REPO = Path(__file__).resolve().parents[1]

CENSUS = '''
CENSUS_ROOTS = ("scripts", "tools")


def tracked_sources(root):
    return [p for d in CENSUS_ROOTS for p in (root / d).rglob("*.py")]


def census(root):
    return [p for p in tracked_sources(root) if "bad" in p.read_text()]


def unrelated():
    return 1
'''


def _world(tmp_path):
    for d in ("adaptive_apex/governance", "scripts", "tools", "tests"):
        (tmp_path / d).mkdir(parents=True, exist_ok=True)
    (tmp_path / "adaptive_apex" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "adaptive_apex" / "governance" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "adaptive_apex" / "governance" / "cen.py").write_text(CENSUS, encoding="utf-8")
    (tmp_path / "tests" / "test_cen.py").write_text(
        "from adaptive_apex.governance import cen\n\ndef test_census():\n    assert cen.census(None) == []\n",
        encoding="utf-8")
    (tmp_path / "tests" / "test_other.py").write_text(
        "from adaptive_apex.governance import cen\n\ndef test_other():\n    assert cen.unrelated() == 1\n",
        encoding="utf-8")
    (tmp_path / "tests" / "test_own_scan.py").write_text(
        "from pathlib import Path\n\ndef test_own():\n    assert list((Path('.') / 'tools').glob('*.py')) is not None\n",
        encoding="utf-8")
    (tmp_path / "scripts" / "mc_new_gate.py").write_text("print('new')\n", encoding="utf-8")
    return tmp_path


def _assert_census_runs(selected):
    assert "tests/test_cen.py" in set(selected), selected


def test_e4_plant_the_closure_alone_selects_nothing_for_a_new_gate(tmp_path):
    root = _world(tmp_path)
    with pytest.raises(AssertionError):
        _assert_census_runs(TS.select(["scripts/mc_new_gate.py"], root)["tests"])


def test_e4_twin_the_scanner_rule_selects_the_census(tmp_path):
    root = _world(tmp_path)
    got = TSC.scanners(["scripts/mc_new_gate.py"], root)
    _assert_census_runs(got)
    assert got["tests/test_cen.py"] == ["scripts/mc_new_gate.py"]


def test_e4_importing_the_module_without_its_scanning_function_is_not_selected(tmp_path):
    root = _world(tmp_path)
    assert "tests/test_other.py" not in TSC.scanners(["scripts/mc_new_gate.py"], root)


def test_e4_a_test_that_scans_in_its_own_code_is_selected_one_level_only(tmp_path):
    root = _world(tmp_path)
    assert "tests/test_own_scan.py" in TSC.scanners(["tools/new.py"], root)
    assert "tests/test_own_scan.py" not in TSC.scanners(["tools/sub/new.py"], root)   # glob, not rglob


@pytest.mark.parametrize("path", ["adaptive_apex/x.py", "scripts/notes.md", "research/mc_x.py", "scripts"])
def test_e4_a_path_outside_the_scanned_folders_or_pattern_selects_nothing(tmp_path, path):
    assert "tests/test_cen.py" not in TSC.scanners([path], _world(tmp_path))


def test_e4_the_close_adds_the_scanners_and_one_word_reverts_it(monkeypatch):
    monkeypatch.setattr(TSC, "scanners", lambda files, root: {"tests/test_scanner_planted.py": list(files)})
    got = HC.select_tests(["scripts/mc_new_gate.py"])
    assert "tests/test_scanner_planted.py" in got
    monkeypatch.setattr(HC, "SCANNER_RULE", False)
    assert "tests/test_scanner_planted.py" not in HC.select_tests(["scripts/mc_new_gate.py"])


def test_e4_a_scanner_read_that_fails_leaves_the_closure_selection(monkeypatch, capsys):
    def boom(files, root):
        raise RuntimeError("unreadable")
    monkeypatch.setattr(TSC, "scanners", boom)
    assert isinstance(HC.select_tests(["scripts/mc_new_gate.py"]), list)
    assert "folder scanners could not be read" in capsys.readouterr().out


def test_e4_on_the_real_tree_a_new_gate_selects_the_git_env_census():
    assert "tests/test_git_env_census.py" in TSC.scanners(["scripts/mc_cl999_new_gate.py"], REPO)
