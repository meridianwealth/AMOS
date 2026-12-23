"""F347 / CL-1463, R-CL1463-1 RULED W3 (ledger addendum 1905): T re-reads each unexcused red at the fold's base and
at the submitted head, and blocks only a red the reading cannot place before the hand or after the submit.

Plants (RED on the code before this build, which had no three-point reading: T failed every unowned red) and their
green twins (today's behaviour where W3 does not apply, kept)."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import close_queue as CQ
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import red_cause_probe as RCP
from adaptive_apex.governance import t_three_point as TP
from adaptive_apex.governance.red_cause import ABSENT, MAX_REDS

REPO = Path(__file__).resolve().parents[1]
WHY = "AssertionError: assert 3 == 4"


def _reds(nodes, why=WHY):
    r = HC.Reds(nodes)
    r.reasons.update({n: why for n in nodes})
    return r


def _run_t(nodes, *, three_point_f, why=WHY):
    """`_check_tests` on a planted world: the run reds `nodes`, each still red at HEAD (CL-325), and no row owns
    any of them (R-F91-7 leaves all unowned)."""
    c = SimpleNamespace(key="F347-X", rows=())
    a = SimpleNamespace(all_rows=[], session="s1", cluster="F347-X")
    reds_out, named_out = {}, {}
    w3 = {} if three_point_f is None else {"three_point_f": three_point_f, "named_out": named_out}
    ok, detail = HC._check_tests(
        ["adaptive_apex/x.py"], ["tests/test_x.py"], c, a, repo=REPO,
        at_head_f=lambda fs: (list(fs), []), exists_f=lambda t: True,
        tests_f=lambda ts: (False, f"{len(nodes)} failed", _reds(nodes, why)),
        head_rerun_f=lambda ns: list(ns), open_rows_f=lambda: {},
        state={}, clusters={}, reds_out=reds_out, **w3)     # the twin calls as every caller before W3 did
    return ok, detail, reds_out, named_out


def _w3(base, submit, calls=None):
    """A W3 reader over planted probes: `base[node]` one reading, `submit[node]` a list read in order."""
    seq = {n: list(v) for n, v in submit.items()}

    def at_submit(n):
        if calls is not None:
            calls.append(("submit", n))
        return seq[n].pop(0)

    def at_base(n):
        if calls is not None:
            calls.append(("base", n))
        return base[n]

    return lambda unowned, reasons: TP.judge(unowned, reasons=reasons, at_base=at_base, at_submit=at_submit)


N1 = "tests/test_x.py::test_a"


# ------------------------------------------------------------------ plants: the ruling's five steps
def test_plant_a_red_at_the_base_with_the_same_failure_is_named_older_than_the_fold_and_does_not_block():
    ok, detail, reds_out, named = _run_t([N1], three_point_f=_w3({N1: (True, WHY)}, {N1: []}))
    assert ok, detail
    assert reds_out[N1] == TP.OLDER
    assert named[N1]["reading"] == TP.OLDER
    assert "named, not blocking" in detail


def test_plant_a_red_at_the_base_with_a_different_failure_is_not_older_and_blocks_when_red_at_the_submit():
    w = _w3({N1: (True, "KeyError: 'x'")}, {N1: [(True, WHY)]})
    ok, detail, _r, named = _run_t([N1], three_point_f=w)
    assert not ok
    assert N1 not in named
    assert "red at the submitted head" in detail


def test_plant_green_twice_at_the_submitted_head_is_named_arrived_after_the_submit():
    calls = []
    w = _w3({N1: (False, "")}, {N1: [(False, ""), (False, "")]}, calls)
    ok, detail, reds_out, named = _run_t([N1], three_point_f=w)
    assert ok, detail
    assert reds_out[N1] == TP.AFTER and named[N1]["detail"] == "green twice at the submitted head"
    assert calls == [("base", N1), ("submit", N1), ("submit", N1)]


def test_plant_green_then_red_at_the_submitted_head_blocks():
    ok, detail, _r, named = _run_t([N1], three_point_f=_w3({N1: (False, "")}, {N1: [(False, ""), (True, WHY)]}))
    assert not ok and not named
    assert "green, then red on the second run" in detail


def test_plant_more_reds_than_the_cap_block_without_a_probe():
    nodes = [f"tests/test_x.py::test_{i}" for i in range(MAX_REDS + 1)]
    calls = []
    w = _w3({n: (True, WHY) for n in nodes}, {n: [(False, ""), (False, "")] for n in nodes}, calls)
    ok, detail, _r, named = _run_t(nodes, three_point_f=w)
    assert not ok and not named and calls == []
    assert f"more than {MAX_REDS} unexcused reds" in detail


def test_plant_a_submitted_head_that_cannot_be_read_fails_closed():
    ok, _d, _r, named = _run_t([N1], three_point_f=_w3({N1: (None, "no tree")}, {N1: [(None, "no tree")]}))
    assert not ok and not named
    v = TP.judge([N1], reasons={N1: WHY}, at_base=None, at_submit=None)
    assert v.blocking == [N1] and "not known" in v.why[N1]


def test_plant_a_test_absent_at_the_submitted_head_arrived_after_it():
    ok, _d, reds_out, _n = _run_t([N1], three_point_f=_w3({N1: (ABSENT, "")}, {N1: [(ABSENT, "")]}))
    assert ok and reds_out[N1] == TP.AFTER


# ------------------------------------------------------------------ twin: W3 not applied, today's reading kept
def test_twin_without_a_submitted_head_an_unowned_red_blocks_as_before():
    ok, detail, reds_out, named = _run_t([N1], three_point_f=None)
    assert not ok and not named
    assert reds_out[N1] == "HEAD_AND_LIVE"
    assert "1 failing test(s) of this cluster's selection" in detail


# ------------------------------------------------------------------ the same-failure rule
def test_normalise_masks_only_the_tree_roots_and_addresses():
    a = TP.normalise(r"FileNotFoundError: C:\Temp\handoff_head_ab\wt\data\x.json at 0x7ff1", [r"C:\Temp\handoff_head_ab\wt"])
    b = TP.normalise(r"FileNotFoundError: c:\temp\handoff_head_zz\wt\data\x.json at 0xdead", ["C:/Temp/handoff_head_zz/wt"])
    assert a == b
    assert not TP.same_reason("AssertionError: assert 3 == 4", "AssertionError: assert 3 == 5")
    assert not TP.same_reason("", "")


# ------------------------------------------------------------------ step 5: carried on the record to CL-1457
def test_named_lines_round_trip_and_reach_the_close_record_and_the_drafter(tmp_path):
    text = "x\n" + TP.line(N1, TP.OLDER, "red at the fold's base with the same failure reason") + "\nNAMED RED {torn\n"
    assert CQ.read_named(text) == [{"red": N1, "reading": TP.OLDER,
                                    "detail": "red at the fold's base with the same failure reason"}]
    rows = [{"event": "submitted", "id": "J1", "cluster": "F1-X", "session": "s1", "at_head": "a" * 40, "t": "t0"},
            {"event": "started", "id": "J1", "t": "t1"},
            {"event": "finished", "id": "J1", "outcome": "CLOSED", "named": CQ.read_named(text), "t": "t2"}]
    assert CQ.fold(rows)["J1"].named[0]["red"] == N1
    p = tmp_path / CQ.RECORD_REL
    p.parent.mkdir(parents=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    from tools import standing_drafts as TSD
    unknown, reads = TSD.close_reads(tmp_path)
    assert unknown == {N1: 1}
    assert reads == [("t2", {N1})]


# ------------------------------------------------------------------ the submitted head, never the tip
def test_submitted_point_is_the_sessions_own_submit_not_a_repin_nor_a_reruns_own_row():
    rows = [{"event": "submitted", "id": "J1", "at_head": "s" * 40, "t": "2026-12-20T00:00:00Z"},
            {"event": "repinned", "id": "J1", "at_head": "tip", "t": "2026-12-21T00:00:00Z"},
            {"event": "submitted", "id": "J2", "at_head": "r" * 40, "t": "2026-12-22T00:00:00Z", "rerun_of": "J1"},
            {"event": "submitted", "id": "J3", "at_head": "q" * 40, "t": "x", "rerun_of": "GONE"}]
    assert CQ.submitted_point(rows, "J1") == ("s" * 40, "2026-12-20T00:00:00Z")
    assert CQ.submitted_point(rows, "J2") == ("s" * 40, "2026-12-20T00:00:00Z")
    assert CQ.submitted_point(rows, "J3") is None
    assert CQ.submitted_point(rows, "NONE") is None


def test_the_runner_passes_the_submitted_point_to_the_close():
    src = (REPO / "tools" / "close_queue.py").read_text(encoding="utf-8")
    assert "CQ.submitted_point(CQ.read(path), job.id)" in src
    assert '"--submitted-at", sub[0], "--submitted-t", sub[1]' in src
    hsrc = (REPO / "tools" / "handoff_check.py").read_text(encoding="utf-8")
    assert "submitted_at=a.submitted_at, submitted_t=a.submitted_t" in hsrc


def test_three_points_reads_the_base_before_the_hand_day_and_the_vault_at_the_submit():
    """Read on this repository's own history, standing in for both the code and the vault."""
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    ct = int(subprocess.run(["git", "-C", str(REPO), "log", "-1", "--format=%ct", head],
                            capture_output=True, text=True).stdout.strip())
    import datetime as dt
    day = dt.datetime.fromtimestamp(ct, dt.timezone.utc).date().isoformat()
    later = dt.datetime.fromtimestamp(ct + 60, dt.timezone.utc).isoformat()
    pts = RCP.three_points(REPO, handed_on=day, submitted_at=head, submitted_t=later, vault=REPO, vault_head=head)
    assert pts["base"] is not None
    base_t = int(subprocess.run(["git", "-C", str(REPO), "log", "-1", "--format=%ct", pts["base"][0]],
                                capture_output=True, text=True).stdout.strip())
    assert base_t < RCP.day_start(day)
    assert pts["submit"] == (head, head)
    none = RCP.three_points(REPO, handed_on=day, submitted_at=None, submitted_t=None, vault=REPO, vault_head=head)
    assert none["submit"] is None and "no submitted head was given" in none["why"]
