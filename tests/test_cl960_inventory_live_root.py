"""F119 / CL-960: `tools/release.py inventory` never runs an UNADOPTED release's loops against the
LIVE stores (ARCH-06 §28.A(iii), F109: only the adopted current release runs against them).

Measured 2026-11-20: `inventory r20261119-784e31a` (never adopted, NO-GO) without `--hermetic`
ran its creation pass with live_root = the live tree, which wrote a `run_start` into the live
`data/loop_state/bg_events.jsonl` chained to the live run sequence, and its tester a live
`data/tester/probe_runs.jsonl` row. The record said `"hermetic": false`; the CONDITION line did not.

The PLANT (`test_plant_an_unadopted_release_never_runs_against_the_live_root`) runs the SHIPPED
`_inventory` with only the loop runner and the estate copy stubbed: on HEAD 2b448ebc the
unadopted release's loop is handed the live root (RED). Its GREEN twin
(`test_twin_the_adopted_release_still_runs_against_the_live_root`) runs the same path for the
CURRENT release, which keeps the live root, as before.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


class _Result:
    def __init__(self, loop, live_root):
        self.loop, self.live_root, self.events, self.ended = loop, live_root, [1], "exit 0"

    def to_json(self):
        return {"loop": self.loop, "live_root": self.live_root,
                "counts": {k: 0 for k in ("INSIDE_RELEASE", "INSIDE_WRITE", "JUNCTION", "LIVE_DIRECT", "GIT",
                                          "OUTSIDE")}}

    def findings(self):
        return {k: [] for k in ("INSIDE_RELEASE", "INSIDE_WRITE", "JUNCTION", "LIVE_DIRECT", "GIT", "OUTSIDE")}


def _release(root: Path, rid: str, live: Path, commit: str) -> Path:
    from adaptive_apex.governance import live_root as LR
    d = root / rid
    (d / "scripts").mkdir(parents=True)
    (d / "scripts" / "daemon_manager.py").write_text(
        'LOOPS = {"creation": (["scripts/loop_background.py", "--run-on", LAUNCH_DATE], "x.log")}\n',
        encoding="utf-8")
    (d / LR.STAMP).write_text(json.dumps({"release_id": rid, "commit": commit, "live_root": str(live),
                                          "junctions": {}}), encoding="utf-8")
    return d


@pytest.fixture
def estate(tmp_path, monkeypatch):
    """A planted live tree with a release state naming CURRENT, two releases beside it, and the
    shipped `_inventory` with its loop runner, gate_report and hermetic copy recorded."""
    from adaptive_apex.governance import handoff_check as HC
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import path_inventory as PI
    from adaptive_apex.governance import gate_report
    rt = HC._tools_module("release")
    live = tmp_path / "live"
    rels = tmp_path / "releases"
    cur = _release(rels, "r20261118-aaaaaaa", live, "a" * 40)
    cand = _release(rels, "r20261119-bbbbbbb", live, "b" * 40)
    (live / Path(LR.STATE_REL)).parent.mkdir(parents=True)
    (live / LR.STATE_REL).write_text(json.dumps({"current": cur.name, "previous": None, "history": [],
                                                 "releases_dir": str(rels)}), encoding="utf-8")
    copy_root = tmp_path / "estate_copy"
    calls = {"runs": [], "hermetic": []}

    def run(n, script, argv, *, release_root, live_root, **kw):
        calls["runs"].append({"loop": n, "release_root": release_root, "live_root": live_root})
        return _Result(n, live_root)

    def hermetic(commit, on, **kw):
        calls["hermetic"].append(commit)
        d = _release(copy_root / "releases", f"r-copy-{commit[:7]}", copy_root, commit)
        return d

    monkeypatch.setattr(rt, "_live", lambda: live)
    monkeypatch.setattr(rt, "_hermetic_release", hermetic)
    monkeypatch.setattr(PI, "run_loop_inventory", run)
    monkeypatch.setattr(gate_report, "write_record", lambda text, path: str(path))
    return {"rt": rt, "live": live, "cur": cur, "cand": cand, "calls": calls, "copy": copy_root}


def _ns(release):
    return argparse.Namespace(release=str(release), hermetic=None, budget=1.0, loops=None, out=None,
                              python=sys.executable, no_vendor_key=True)


def test_plant_an_unadopted_release_never_runs_against_the_live_root(estate):
    estate["rt"]._inventory(_ns(estate["cand"]))
    runs = estate["calls"]["runs"]
    assert runs, "the inventory ran no loop"
    for r in runs:
        assert Path(r["live_root"]).resolve() != estate["live"].resolve(), (
            f"CL-960: an UNADOPTED release's loop {r['loop']} was handed the LIVE root {r['live_root']}")


def test_twin_the_adopted_release_still_runs_against_the_live_root(estate):
    estate["rt"]._inventory(_ns(estate["cur"]))
    runs = estate["calls"]["runs"]
    assert runs and all(Path(r["live_root"]).resolve() == estate["live"].resolve() for r in runs)
    assert estate["calls"]["hermetic"] == []


def test_an_unadopted_release_runs_hermetic_on_its_own_stamped_commit(estate):
    """What the mechanism does that the check does not require: the inventory still RUNS (the
    pre-adoption check people use it for survives), on an estate copy of the candidate's OWN commit."""
    rc = estate["rt"]._inventory(_ns(estate["cand"]))
    assert estate["calls"]["hermetic"] == ["b" * 40]
    assert rc == 0


def test_the_record_and_condition_line_name_where_the_loops_ran(estate, capsys, monkeypatch):
    from adaptive_apex.governance import gate_report
    seen = {}
    monkeypatch.setattr(gate_report, "write_record", lambda text, path: seen.setdefault("rec", json.loads(text)))
    estate["rt"]._inventory(_ns(estate["cand"]))
    out = capsys.readouterr().out
    assert seen["rec"]["hermetic"] is True
    assert seen["rec"]["adopted"] is False
    assert seen["rec"]["asked_for"] == estate["cand"].name
    assert "estate copy" in out.split("CONDITION")[1].splitlines()[0]


def test_build_inventory_of_a_fresh_build_is_never_live(estate, monkeypatch):
    """`build --inventory` hands the just-built (never adopted) release to the same path."""
    estate["rt"].cmd_inventory(_ns(estate["cand"]))
    assert all(Path(r["live_root"]).resolve() != estate["live"].resolve() for r in estate["calls"]["runs"])
