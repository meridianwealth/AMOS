"""F74 / CL-980 — the close runs a test that scans a PACKAGE subfolder built at run time
(`PACKAGE / sub` over a module constant), so a module arriving on the decline surface meets
`tests/test_decline_staleness.py` at its OWN close, not in the next session's suite.

Research: research/R-CL980-scanner-package-folders.md. Plants are RED on the base e058dd8a;
twins are GREEN on the base and after the build.
"""
from __future__ import annotations

import functools
from pathlib import Path

from adaptive_apex.governance import test_scanners as TSC

REPO = Path(__file__).resolve().parents[1]

TRIPWIRE = '''
import pathlib

PACKAGE = pathlib.Path(__file__).resolve().parent.parent
WATCHED = ("runtime", "execution")
UNRELATED = "notes"


def surface():
    out = []
    for sub in WATCHED:
        directory = PACKAGE / sub
        out += [f"{sub}/{p.name}" for p in directory.glob("*.py")]
    return tuple(sorted(out))


def drift():
    return surface()


def word():
    label = UNRELATED
    return [p for p in (PACKAGE / label).glob("*.py")]
'''

TOP_SCAN = '''
ROOTS = ("scripts",)


def gates(root):
    return [p for d in ROOTS for p in (root / d).glob("mc_*.py")]
'''


class _NoCache:
    def get(self, *a):
        return None

    def put(self, *a):
        pass

    def save(self):
        pass


def _world(tmp_path):
    for d in ("adaptive_apex/scenarios", "adaptive_apex/runtime", "adaptive_apex/execution",
              "adaptive_apex/research", "adaptive_apex/governance", "scripts", "tests"):
        (tmp_path / d).mkdir(parents=True, exist_ok=True)
    for d in ("adaptive_apex", "adaptive_apex/scenarios", "adaptive_apex/governance"):
        (tmp_path / d / "__init__.py").write_text("", encoding="utf-8")
    for d in ("runtime", "execution", "research"):         # a package folder is one that holds a .py file
        (tmp_path / "adaptive_apex" / d / "existing.py").write_text("X = 1\n", encoding="utf-8")
    (tmp_path / "adaptive_apex" / "scenarios" / "trip.py").write_text(TRIPWIRE, encoding="utf-8")
    (tmp_path / "adaptive_apex" / "governance" / "gates.py").write_text(TOP_SCAN, encoding="utf-8")
    (tmp_path / "tests" / "test_trip.py").write_text(
        "from adaptive_apex.scenarios import trip\n\ndef test_trip():\n    assert not trip.drift()\n",
        encoding="utf-8")
    (tmp_path / "tests" / "test_word.py").write_text(
        "from adaptive_apex.scenarios import trip\n\ndef test_word():\n    assert trip.word() == []\n",
        encoding="utf-8")
    (tmp_path / "tests" / "test_gates.py").write_text(
        "from adaptive_apex.governance import gates\n\ndef test_gates():\n    assert gates.gates(None) is not None\n",
        encoding="utf-8")
    return tmp_path


def _sel(changed, root):
    return TSC.scanners(changed, root, cache=_NoCache())


_REPO_PROBES = ("adaptive_apex/runtime/zz_cl980_probe.py", "adaptive_apex/execution/zz_cl980_probe.py",
                "adaptive_apex/data_vendors/zz_cl980_probe.py", "adaptive_apex/data_vendors/breadth_pit_feed.py",
                "adaptive_apex/execution/postonly_probe_runner.py", "adaptive_apex/research/zz_cl980_probe.py",
                "adaptive_apex/governance/zz_cl980_probe.py")


@functools.lru_cache(maxsize=1)
def _repo():
    """One read of the real tree for every REPO probe (the scan without a cache takes about 20 s)."""
    return TSC.scanners(list(_REPO_PROBES), REPO, cache=_NoCache())


def _repo_sel(changed):
    return {t: [c for c in v if c in changed] for t, v in _repo().items() if any(c in changed for c in v)}


# ---- plants: RED on the base ------------------------------------------------------------------

def test_plant_a_new_module_in_a_watched_package_folder_selects_the_tripwire(tmp_path):
    root = _world(tmp_path)
    got = _sel(["adaptive_apex/runtime/new_loop.py", "adaptive_apex/execution/new_probe.py"], root)
    assert got.get("tests/test_trip.py") == ["adaptive_apex/execution/new_probe.py",
                                             "adaptive_apex/runtime/new_loop.py"], got


def test_plant_the_real_decline_tripwire_is_selected_for_each_watched_folder():
    from adaptive_apex.scenarios import decline_staleness as DS
    changed = [f"adaptive_apex/{sub}/zz_cl980_probe.py" for sub in DS.WATCHED]
    got = _repo_sel(changed)
    assert sorted(got.get("tests/test_decline_staleness.py", [])) == sorted(changed), \
        got.get("tests/test_decline_staleness.py")


def test_plant_the_arrivals_that_went_unowned_on_2026_11_20_are_selected():
    """The two arrivals CL-980 was logged for, read by path."""
    changed = ["adaptive_apex/data_vendors/breadth_pit_feed.py",
               "adaptive_apex/execution/postonly_probe_runner.py"]
    got = _repo_sel(changed)
    assert sorted(got.get("tests/test_decline_staleness.py", [])) == changed


# ---- twins: GREEN on the base and after the build ---------------------------------------------

def test_twin_a_new_module_in_an_unwatched_package_folder_selects_nothing(tmp_path):
    root = _world(tmp_path)
    assert "tests/test_trip.py" not in _sel(["adaptive_apex/research/new_rule.py"], root)


def test_twin_a_word_that_names_no_package_folder_is_never_read_as_one(tmp_path):
    """`UNRELATED = "notes"` is globbed under PACKAGE, but no adaptive_apex/notes exists: nothing is read."""
    root = _world(tmp_path)
    got = _sel(["adaptive_apex/notes/x.py", "notes/x.py"], root)
    assert "tests/test_word.py" not in got, got


def test_twin_a_top_level_scan_is_read_as_before(tmp_path):
    root = _world(tmp_path)
    got = _sel(["scripts/mc_new.py", "adaptive_apex/runtime/mc_new.py"], root)
    assert got.get("tests/test_gates.py") == ["scripts/mc_new.py"], got


def test_twin_a_real_unwatched_folder_does_not_select_the_tripwire():
    got = _repo_sel(["adaptive_apex/research/zz_cl980_probe.py", "adaptive_apex/governance/zz_cl980_probe.py"])
    assert "tests/test_decline_staleness.py" not in got
