"""F20 / CL-993 and CL-1018 (session A8, 2026-12-01): the four record-and-diff
health questions raise what JOINED SINCE THE LAST RUN, named in full, and only
COUNT the backlog since their frozen record.

Plants written before the fix (FIX_DRILL step 12). Each RED plant is CL-993's
shape: a list that grew past the receipt's truncation the night before, then
one more entry tonight. On HEAD the receipt is AMBER either way and does not
name tonight's entry. Each GREEN twin is the same path with nothing new
tonight: the plant is not named. Note:
research/R-CL993-2-saturated-record-alarms-four-steps.md; gate
scripts/mc_cl993_reach_two_tiers.py.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.health import blank_fields as bf
from adaptive_apex.health import field_reach as fr
from adaptive_apex.health import reach
from adaptive_apex.health import structure as st


def _write(root: Path, rel: str, text: str):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _estate(root: Path):
    _write(root, "adaptive_apex/__init__.py", "")
    _write(root, "adaptive_apex/engine.py", "def fire():\n    return 1\n")
    _write(root, "scripts/loop_tester.py", "from adaptive_apex.engine import fire\n\nfire()\n")


def _ask(root: Path, day: str):
    return reach.reach_receipt(day, str(root), str(root / "health"))


def _backlog_night(root: Path):
    """Night 1 records; night 2 gains seven unreached modules, all sorting
    BEFORE the plant, so the old receipt's [:6] is already full."""
    _estate(root)
    _ask(root, "2026-10-02")
    for i in range(1, 8):
        _write(root, f"adaptive_apex/a{i}.py", f"def f{i}():\n    return {i}\n")
    return _ask(root, "2026-10-03")


# --------------------------------------------------------------- HC.reach

def test_red_reach_names_the_module_that_joined_tonight_behind_a_full_backlog(tmp_path):
    _backlog_night(tmp_path)
    _write(tmp_path, "adaptive_apex/b_fold_agreement.py",
           "def fold_agreement(xs):\n    return len(xs)\n")
    r, _ = _ask(tmp_path, "2026-10-04")
    assert r.outcome == "AMBER"
    assert "adaptive_apex/b_fold_agreement.py" in r.detail


def test_green_twin_reach_a_quiet_night_does_not_name_the_plant(tmp_path):
    _backlog_night(tmp_path)
    r, _ = _ask(tmp_path, "2026-10-04")
    assert "b_fold_agreement" not in r.detail


def test_reach_a_quiet_night_is_green_and_counts_the_backlog(tmp_path):
    _backlog_night(tmp_path)
    r, _ = _ask(tmp_path, "2026-10-04")
    assert r.outcome == "GREEN"
    assert "backlog 7" in r.detail and "since the record of 2026-10-02" in r.detail


def test_reach_names_every_new_entry_untruncated(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path, "2026-10-02")
    for i in range(1, 10):
        _write(tmp_path, f"adaptive_apex/z{i}.py", "X = 1\n")
    r, _ = _ask(tmp_path, "2026-10-03")
    assert r.outcome == "AMBER"
    assert all(f"adaptive_apex/z{i}.py" in r.detail for i in range(1, 10))
    assert "more)" not in r.detail


def test_reach_with_no_previous_report_compares_nothing_and_never_storms(tmp_path):
    _backlog_night(tmp_path)
    (tmp_path / "health" / reach.REPORT_BASENAME).unlink()
    _write(tmp_path, "adaptive_apex/b_new.py", "X = 1\n")
    r, _ = _ask(tmp_path, "2026-10-04")
    assert r.outcome == "SKIPPED"
    assert "no previous report" in r.detail and "backlog 8" in r.detail
    assert (tmp_path / "health" / reach.REPORT_BASENAME).exists()      # recorded for tomorrow


def test_reach_a_second_run_the_same_night_raises_what_the_first_raised(tmp_path):
    _backlog_night(tmp_path)
    _write(tmp_path, "adaptive_apex/b_fold_agreement.py", "X = 1\n")
    first, _ = _ask(tmp_path, "2026-10-04")
    again, _ = reach.reach_receipt("2026-10-04", str(tmp_path), str(tmp_path / "health"),
                                   read_only=True, shadow=True)
    assert first.outcome == "AMBER"
    assert again.outcome == "SKIPPED" and again.detail.startswith("SHADOW")
    assert "adaptive_apex/b_fold_agreement.py" in again.detail


def test_reach_a_module_only_a_tool_imports_is_hand_run_not_raised(tmp_path):
    _backlog_night(tmp_path)
    _write(tmp_path, "adaptive_apex/b_tooling.py", "def helper():\n    return 1\n")
    _write(tmp_path, "tools/use_it.py", "from adaptive_apex.b_tooling import helper\n\nhelper()\n")
    r, got = _ask(tmp_path, "2026-10-04")
    assert r.outcome == "GREEN"
    assert "hand-run, not raised: adaptive_apex/b_tooling.py" in r.detail
    assert "adaptive_apex/b_tooling.py" in got["unreached"]           # the census meaning is unchanged


def test_reach_report_keeps_the_census_fields_its_readers_use(tmp_path):
    _backlog_night(tmp_path)
    rep = json.loads((tmp_path / "health" / reach.REPORT_BASENAME).read_text(encoding="utf-8"))
    for k in ("unreached", "uncalled", "reached_files", "tree_digest", "new_modules",
              "new_functions", "joined_since_last_run", "hand_run", "backlog"):
        assert k in rep


# ------------------------------------------------ the siblings (CL-1018)

def _sib_lists(monkeypatch, mod, fn, nights):
    it = iter(nights)
    monkeypatch.setattr(mod, fn, lambda root=".": next(it))


SIBLINGS = [
    # (module, survey fn, receipt fn, wrap one night's list into the survey's return)
    (bf, "blank_fields", "blank_field_receipt", lambda xs: (xs, 50)),
    (fr, "unread_fields", "field_reach_receipt", lambda xs: (xs, 500, 3)),
    (st, "survey", "structure_receipt",
     lambda xs: {"over": {k: {"length": 300, "locals": 5} for k in xs},
                 "functions": 900, "longest": [(300, k) for k in xs[:5]]}),
]


def _sibling_nights(plant: bool):
    base = ["adaptive_apex/s.py::k0"]
    backlog = base + [f"adaptive_apex/a.py::a{i:02d}" for i in range(45)]
    tonight = backlog + (["adaptive_apex/z.py::zz_plant"] if plant else [])
    return [base, backlog, tonight]


@pytest.mark.parametrize("mod,fn,receipt,wrap", SIBLINGS, ids=["blank_field", "field_reach", "structure"])
def test_red_sibling_names_the_entry_that_joined_tonight(tmp_path, monkeypatch, mod, fn, receipt, wrap):
    _sib_lists(monkeypatch, mod, fn, [wrap(n) for n in _sibling_nights(plant=True)])
    ask = getattr(mod, receipt)
    for day in ("2026-10-02", "2026-10-03"):
        ask(day, str(tmp_path), str(tmp_path / "health"))
    r = ask("2026-10-04", str(tmp_path), str(tmp_path / "health"))[0]
    assert r.outcome == "AMBER" and "zz_plant" in r.detail


@pytest.mark.parametrize("mod,fn,receipt,wrap", SIBLINGS, ids=["blank_field", "field_reach", "structure"])
def test_green_twin_sibling_a_quiet_night_is_green_and_counts(tmp_path, monkeypatch, mod, fn, receipt, wrap):
    _sib_lists(monkeypatch, mod, fn, [wrap(n) for n in _sibling_nights(plant=False)])
    ask = getattr(mod, receipt)
    for day in ("2026-10-02", "2026-10-03"):
        ask(day, str(tmp_path), str(tmp_path / "health"))
    r = ask("2026-10-04", str(tmp_path), str(tmp_path / "health"))[0]
    assert "zz_plant" not in r.detail
    assert r.outcome == "GREEN" and "backlog 45" in r.detail
