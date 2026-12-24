"""F01 / CL-1294 build 2 — the nightly replay of judged rows, and the replay
child's reach into code older than itself
(research/R-CL1294-testing-components-unreached.md s12).

Plants (`test_plant_*`) fail on the code before this build; twins
(`test_twin_*`) pin the healthy path beside each."""
from __future__ import annotations

import importlib
import json
import pathlib
import sys
import types

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

RJ = importlib.import_module("replay_judged_row")


def _old_root_lb():
    """A loop module as a release built before F17 / CL-1625 ships it: no
    `spawn_candidate`, no `e_fields_for`, the book's E_FIELDS only."""
    return types.SimpleNamespace(E_FIELDS={"ts_momentum": {"E9_entry": "book"}},
                                 EFFECTS=(("trend", "ts_momentum"),), KU_HYPS={})


# ------------------------------------------------ the child's reach (the fault)

def test_plant_an_older_root_without_spawn_candidate_is_refused_by_name():
    rs = types.SimpleNamespace(GRIDS={"ts_momentum": [{"N": 126}, {"N": 252}]})
    with pytest.raises(RJ.RootPredatesConvention, match="predates spawn_candidate"):
        RJ.candidate_for(_old_root_lb(), rs, "ts_momentum", "X", "1d", "2026-12-01")


def test_plant_an_older_root_without_e_fields_for_reads_its_book():
    assert RJ.e_fields_for(_old_root_lb(), "ts_momentum", {"N": 252}) == {"E9_entry": "book"}


def test_twin_a_root_that_ships_the_functions_is_read_through_them():
    seen = []
    lb = types.SimpleNamespace(
        spawn_candidate=lambda *a: seen.append(("c", a)) or {"N": 9},
        e_fields_for=lambda f, c: seen.append(("e", f, c)) or {"E9_entry": "ruled"},
        E_FIELDS={})
    rs = types.SimpleNamespace(GRIDS={})
    assert RJ.candidate_for(lb, rs, "ts_momentum", "X", "1d", "2026-12-01") == {"N": 9}
    assert RJ.e_fields_for(lb, "ts_momentum", {"N": 9}) == {"E9_entry": "ruled"}
    assert [s[0] for s in seen] == ["c", "e"]


def test_plant_the_faber_family_has_the_loops_shape():
    lb = importlib.import_module("loop_background")
    assert RJ.shape_for(lb, "ma_cross") == "ma_cross"


def test_twin_every_family_the_loop_spawns_has_a_shape():
    lb = importlib.import_module("loop_background")
    for _eff, fam in lb.EFFECTS:
        assert isinstance(RJ.shape_for(lb, fam), str), fam


def test_plant_the_child_calls_no_root_function_by_bare_attribute():
    """The fault's mechanism: a bare `lb.spawn_candidate(` / `lb.e_fields_for(`
    in the child raises on every root older than this tree."""
    src = (REPO / "scripts" / "replay_judged_row.py").read_text(encoding="utf-8")
    body = src[src.index("def child("):src.index("\ndef _rows(")]
    assert "lb.spawn_candidate(" not in body and "lb.e_fields_for(" not in body


# ------------------------------------------------ replay() as a callable

def _live(tmp_path, rows):
    st = tmp_path / "live" / "data" / "loop_state"
    st.mkdir(parents=True)
    with (st / "bg_failures.jsonl").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    (st / "bg_events.jsonl").write_text("", encoding="utf-8")
    return tmp_path / "live"


def _row(sid, run_on, inputs=True):
    r = {"strategy_id": sid, "run_on": run_on, "instrument": "X.US", "family": "ts_momentum",
         "g1_state": "FAILED", "data": {"consumed": {"digest": "d1", "last": run_on}},
         "g1_door_values": {"a": {"state": "FAILED", "value": 1.0, "threshold": 2.0}}}
    if inputs:
        r["inputs"] = {"trips": 0.1, "candidate": {"N": 252}}
    return r


def test_plant_replay_is_callable_and_returns_the_ladder(tmp_path):
    live = _live(tmp_path, [_row("S-1", "2026-12-20")])
    arm = {"digest": "d1", "hermetic": True,
           "doors": {"a": ["FAILED", 1.0, 2.0]}, "inputs": {}}
    out = RJ.replay("S-1", live, run=lambda root, a, spec: dict(arm, arm=a))
    assert out["strategy_id"] == "S-1" and out["attribution"]["cause"] in (
        "UNREPLAYABLE", "REPRODUCES")
    assert set(out["arms"]) >= {"N", "F"}


def test_twin_replay_refuses_a_row_it_cannot_find(tmp_path):
    live = _live(tmp_path, [_row("S-1", "2026-12-20")])
    assert "refused" in RJ.replay("S-9", live, run=lambda *a: {})


# ------------------------------------------------ the record and its reader

def test_plant_select_newest_first_skips_rows_replayed_on_todays_release():
    from adaptive_apex.research import replay_record as RR
    rows = [_row(f"S-{i}", f"2026-12-{10 + i:02d}") for i in range(6)]
    record = [{"strategy_id": "S-5", "today_release": "rB"},
              {"strategy_id": "S-4", "today_release": "rA"}]
    assert [r["strategy_id"] for r in RR.select(rows, record, "rB", 3)] == ["S-4", "S-3", "S-2"]
    # an adopt starts the walk again: on a new release nothing is done
    assert [r["strategy_id"] for r in RR.select(rows, record, "rC", 2)] == ["S-5", "S-4"]


def test_twin_manifest_rows_keeps_only_rows_with_a_manifest_last_per_id(tmp_path):
    from adaptive_apex.research import replay_record as RR
    a, b = _row("S-1", "2026-12-01"), _row("S-1", "2026-12-02")
    live = _live(tmp_path, [a, _row("S-2", "2026-12-03", inputs=False), b])
    got = RR.manifest_rows(live)
    assert [(r["strategy_id"], r["run_on"]) for r in got] == [("S-1", "2026-12-02")]


def test_plant_the_reader_counts_an_unreplayable_replay_apart():
    from adaptive_apex.research import replay_record as RR
    rec = [
        RR.row_for({"strategy_id": "S-1", "attribution": {"cause": "REPRODUCES",
                    "recorded_g1": "FAILED", "reproduces_on_recorded_code": True},
                    "arms": {"F": {"doors": {"a": ["FAILED", 1, 2]}}}}, on="d", today_release="r"),
        RR.row_for({"strategy_id": "S-2", "attribution": {"cause": "CODE",
                    "recorded_g1": "FAILED"},
                    "arms": {"F": {"doors": {"a": ["PASSED", 3, 2]}}}}, on="d", today_release="r"),
        RR.row_for({"strategy_id": "S-3", "attribution": {"cause": "UNREPLAYABLE",
                    "recorded_g1": "FAILED"},
                    "arms": {"F": {"error": "exit 1"}}}, on="d", today_release="r"),
        {"on": "d", "job": True},
    ]
    s = RR.reading(rec)["per_release"]["r"]
    assert (s["replays"], s["unreplayable"], s["compared"], s["agreed"]) == (3, 1, 2, 1)
    assert s["verdict_agreement"] == 0.5 and s["values_reproduced"] == 1
    assert rec[2]["errors"] == {"F": "exit 1"} and rec[2]["verdict_agrees"] is None


def test_twin_the_record_never_gates():
    from adaptive_apex.research import replay_record as RR
    assert RR.GATES is False
    assert RR.reading([])["gates"] is False
    assert RR.row_for({"strategy_id": "S"}, on="d", today_release="r")["gates"] is False


def test_twin_no_door_reads_the_replay_record():
    """Recorded only: nothing in the library or the creation loop imports it;
    its one writer is the nightly job."""
    hits = [p for p in list((REPO / "adaptive_apex").rglob("*.py"))
            + [REPO / "scripts" / "loop_background.py", REPO / "scripts" / "loop_tester.py"]
            if p.name != "replay_record.py"
            and ("import replay_record" in p.read_text(encoding="utf-8", errors="replace")
                 or "replay_record as" in p.read_text(encoding="utf-8", errors="replace")
                 or "replay_record." in p.read_text(encoding="utf-8", errors="replace")
                 .replace("research/replay_record.py", ""))]
    assert hits == []


# ------------------------------------------------ the job

def test_plant_a_cycle_replays_the_bound_and_records_each(tmp_path):
    RN = importlib.import_module("replay_nightly")
    live = _live(tmp_path, [_row(f"S-{i}", f"2026-12-{10 + i:02d}") for i in range(5)])
    calls = []

    def fake(sid, root):
        calls.append(sid)
        if sid == "S-3":
            raise RuntimeError("arm blew up")
        return {"strategy_id": sid, "code": {"release_id": "rOld"},
                "attribution": {"cause": "REPRODUCES", "recorded_g1": "FAILED",
                                "reproduces_on_recorded_code": True},
                "arms": {"F": {"doors": {"a": ["FAILED", 1, 2]}, "hermetic": True}}}

    job = RN.run_cycle(live, "2026-12-24", 3, replay=fake, release="rNow")
    assert calls == ["S-4", "S-3", "S-2"] and job["replayed"] == 3
    rows = [json.loads(l) for l in (live / "data" / "loop_state" / "replay_nightly.jsonl")
            .read_text(encoding="utf-8").splitlines()]
    assert [r.get("strategy_id") for r in rows] == ["S-4", "S-3", "S-2", None]
    assert rows[1]["cause"] == "UNREPLAYABLE" and "arm blew up" in rows[1]["reason"]
    assert all("release_id" in r or "written_by" in r or len(r) > 3 for r in rows)
    assert job["reading"]["agreed"] == 2 and job["reading"]["unreplayable"] == 1
    # the next night, same release: only what is left
    calls.clear()
    RN.run_cycle(live, "2026-12-25", 3, replay=fake, release="rNow")
    assert calls == ["S-1", "S-0"]


def test_twin_a_second_job_is_refused_and_recorded(tmp_path):
    RN = importlib.import_module("replay_nightly")
    from adaptive_apex.governance.locked_append import pair_lock
    import threading
    live = _live(tmp_path, [_row("S-1", "2026-12-20")])
    held, done = threading.Event(), threading.Event()

    def holder():
        with pair_lock(live / "data" / "loop_state" / RN.JOB_LOCK, timeout=5.0):
            held.set()
            done.wait(10.0)

    th = threading.Thread(target=holder)
    th.start()
    ran = []
    try:
        assert held.wait(5.0)
        job = RN.run_cycle(live, "2026-12-24", 3, replay=lambda *a: ran.append(a),
                           release="r", lock_timeout=0.05)
    finally:
        done.set()
        th.join()
    assert "refused" in job and ran == []
    last = (live / "data" / "loop_state" / "replay_nightly.jsonl").read_text(
        encoding="utf-8").splitlines()[-1]
    assert json.loads(last)["refused"]


def test_plant_the_job_is_a_standing_loop():
    dm = importlib.import_module("daemon_manager")
    argv, log = dm.LOOPS["replay_nightly"]
    assert argv[0] == "scripts/replay_nightly.py" and "--continuous" in argv
    src = (REPO / "scripts" / "daemon_manager.py").read_text(encoding="utf-8")
    assert "replay_nightly\\\\.py" in src          # the ghost walker sees it
    from adaptive_apex.health import runtime_reach
    assert "replay_nightly" in runtime_reach.ROOTS


def test_plant_a_nul_tail_drops_no_row_the_loop_appended_after_it(tmp_path):
    """F01 / CL-544 census (peer red, 2026-12-24): a hard stop leaves a NUL run and the
    restarted loop appends onto it. Every replay reader of a row store keeps that row."""
    from adaptive_apex.research import replay_record as RR
    a = {"strategy_id": "S-A", "run_on": "2026-12-20", "inputs": {"trips": 1}}
    b = {"strategy_id": "S-B", "run_on": "2026-12-21", "inputs": {"trips": 2}}
    store = tmp_path / "data" / "loop_state" / "bg_failures.jsonl"
    store.parent.mkdir(parents=True)
    store.write_bytes((json.dumps(a) + "\n").encode() + b"\x00" * 40 + (json.dumps(b) + "\n").encode())
    assert [r["strategy_id"] for r in RR.manifest_rows(tmp_path)] == ["S-A", "S-B"]
    assert [r["strategy_id"] for r in RR.read(store)] == ["S-A", "S-B"]
    assert [r["strategy_id"] for r in RJ._rows(store, '"S-B"')] == ["S-B"]
