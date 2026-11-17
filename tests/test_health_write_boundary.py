"""I02 HC-BOUNDARY — no test or drill may write the live health store.

The guard lives in the repo-root `conftest.py`. These are its planted cases:
each provokes the behaviour the boundary exists for and checks it fires, and
checks the cases it must leave alone.
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path

import pytest

import conftest
from adaptive_apex.health import HEALTH_DATA_DIR
from adaptive_apex.health.checkers.alive import AliveBaselines
from adaptive_apex.health.monitors import MonitorContext

REPO = Path(__file__).resolve().parents[1]
LIVE = REPO / HEALTH_DATA_DIR


@pytest.mark.expects_live_health_refusal
def test_a_planted_write_to_the_live_store_is_refused_and_leaves_no_file():
    probe = LIVE / "__boundary_probe__.json"
    assert not probe.exists()
    with pytest.raises(conftest.LiveHealthStoreWrite):
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write("{}")
    assert not probe.exists(), "the refusal must come before the file exists"


@pytest.mark.expects_live_health_refusal
def test_an_append_a_low_level_open_and_a_rename_are_refused_too(tmp_path):
    ledger = LIVE / "harness_ledger.jsonl"
    size = ledger.stat().st_size if ledger.exists() else None
    with pytest.raises(conftest.LiveHealthStoreWrite):
        open(ledger, "a", encoding="utf-8")
    with pytest.raises(conftest.LiveHealthStoreWrite):
        os.open(str(LIVE / "__boundary_probe__.bin"),
                os.O_WRONLY | os.O_CREAT)
    src = tmp_path / "x.json"
    src.write_text("{}", encoding="utf-8")
    with pytest.raises(conftest.LiveHealthStoreWrite):
        os.replace(src, LIVE / "__boundary_probe__.json")
    assert not (LIVE / "__boundary_probe__.json").exists()
    assert not (LIVE / "__boundary_probe__.bin").exists()
    if size is not None:
        assert ledger.stat().st_size >= size     # only daemons may grow it


@pytest.mark.expects_live_health_refusal
def test_a_swallowed_refusal_is_still_on_the_record():
    """Much of the estate guards its writes with a bare except. The refusal
    must not vanish with the exception — the per-test check reads this list."""
    before = len(conftest.LIVE_HEALTH_WRITES)
    try:
        open(LIVE / "__boundary_probe__.json", "w")
    except Exception:
        pass
    new = conftest.LIVE_HEALTH_WRITES[before:]
    assert len(new) == 1 and new[0][1] == "open"


@pytest.mark.expects_live_health_refusal
def test_the_one_named_exception_is_one_and_covers_no_other_test():
    """The exemption is keyed on the test AND the store. It may shrink; an
    entry fails here, so adding one is a deliberate act with a reason.
    From any other test the same store is still refused.

    CL-776 (F96, 2026-11-17): it HAS shrunk, to none. ~~the one entry for
    `test_l_metamorphic.py::test_a_loop_writing_between_the_two_builds_
    cannot_move_a_key` and `watcher_cadence.jsonl`~~ — that test writes an
    estate of its own since CL-587 (F118), so the entry admitted a live write
    no test makes any more, and would have let a regression back to the live
    store through silently."""
    assert conftest.LIVE_HEALTH_EXEMPT == ()
    with pytest.raises(conftest.LiveHealthStoreWrite):
        open(LIVE / "watcher_cadence.jsonl", "a", encoding="utf-8")


@pytest.mark.expects_live_health_refusal
def test_the_formerly_exempted_test_is_refused_the_live_store(monkeypatch):
    """CL-776: the node the exemption named is refused like any other, so a
    return of its live append (I32's lost-row window) fails at the boundary."""
    node = ("tests/test_l_metamorphic.py::"
            "test_a_loop_writing_between_the_two_builds_cannot_move_a_key")
    monkeypatch.setenv("PYTEST_CURRENT_TEST", node + " (call)")
    with pytest.raises(conftest.LiveHealthStoreWrite):
        open(LIVE / "watcher_cadence.jsonl", "a", encoding="utf-8")


def test_reading_the_live_store_is_allowed():
    """Several tests legitimately read the estate; the boundary is on writes."""
    path = LIVE / "authority_ladder.json"
    if not path.exists():
        pytest.skip("no live ladder on this machine")
    with open(path, encoding="utf-8") as fh:
        json.load(fh)


def test_a_write_under_a_temporary_health_root_is_allowed(tmp_path):
    b = AliveBaselines(root=str(tmp_path / "health"))
    b.record("stage", 1.0)
    assert (tmp_path / "health" / "alive_baselines.json").exists()


def test_a_read_only_baseline_records_in_memory_and_writes_nothing(tmp_path):
    root = tmp_path / "health"
    seed = AliveBaselines(root=str(root))
    seed.record("stage", 1.0)
    stamp = (root / "alive_baselines.json").read_bytes()
    ro = AliveBaselines(root=str(root), read_only=True)
    ro.record("stage", 99.0)
    ro.record("other", 5.0, on="2026-10-02")
    assert ro.samples["stage"] == [1.0, 99.0]      # judged in memory
    assert (root / "alive_baselines.json").read_bytes() == stamp
    assert not (root / "alive_last_on.json").exists()


def test_a_read_only_context_on_the_live_root_writes_nothing():
    """The case the three live-reading tests need: evaluate a monitor against
    the real estate without recording into its baselines or charts. If this
    wrote, the autouse boundary check would fail it."""
    ctx = MonitorContext(run_on="2026-09-07", now=1.799e9, root=str(REPO),
                         health_root=str(LIVE), read_only=True)
    ctx.alive.record("c48.lineage.jsonl", 117.0, on="2026-09-07")
    ctx.chart_point("boundary.probe", 1.0)


def test_a_default_health_root_follows_the_root_it_is_given(tmp_path):
    """`health_root` used to default to a path relative to the working
    directory, so a context pointed at a copy still read and wrote the live
    baselines. Left at its default it now sits under `root`."""
    ctx = MonitorContext(run_on="2026-10-02", now=1.8e9, root=str(tmp_path))
    assert os.path.abspath(ctx.alive.root) == os.path.abspath(
        str(tmp_path / "data" / "health"))
    ctx.alive.record("stage", 1.0)
    assert (tmp_path / "data" / "health" / "alive_baselines.json").exists()


def test_the_nightly_drills_its_self_test_in_a_temporary_root():
    """`run_self_test` records twenty synthetic samples per run into whatever
    root it is handed; the live store held 681 of them."""
    src = (REPO / "scripts" / "run_health_checker.py").read_text(
        encoding="utf-8")
    tree = ast.parse(src)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "run_self_test"]
    assert len(calls) == 1
    second = calls[0].args[1]
    assert not (isinstance(second, ast.Name)
                and second.id == "HEALTH_DATA_DIR"), (
        "the self-test drill must not be handed the live health root")
