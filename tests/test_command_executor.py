"""The ops executor (MX-04, charter build order C1, 2026-09-19), pinned.

Every scenario the research covered (charter research/R-C1-executor.md,
"Scenario cross-check") has a planted world here: refusals (sim, expired,
duplicate nonce, unknown, malformed, no runner, script absent), the
walk to VERIFIED with its chain receipt, exit-0-without-artefact staying
EXECUTED, nonzero exit and timeout as FAILED, a tampered chain refusing
the receipt, a dead executor's run closed on restart, a torn ledger
tail, serial execution, the projection the emitter carries, the map's
six rows, the daemon row, and the emit lock. Runners are tiny python
one-liners so the real subprocess path is exercised, fast.
"""
from __future__ import annotations

import json
import os
import sys
import time

import pytest

from adaptive_apex.reporting import receipts
from adaptive_apex.runtime import command_executor as cx

PY = sys.executable
T0 = 1_790_000_000.0          # a fixed epoch for every threaded `now`


# ------------------------------------------------------------ fixtures
def _charter(tmp_path):
    ch = tmp_path / "charter"
    (ch / "state").mkdir(parents=True)
    return str(ch)


def _ledger_write(charter, rows, torn_tail=None):
    p = cx.inputs_ledger_path(charter)
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
        if torn_tail is not None:
            fh.write(torn_tail)


def _input(iid, cmd, *, nonce="n-" + "x" * 8, valid_until=None, sim=False,
           payload=None, obj="command"):
    if payload is None:
        env = {"cmd": cmd, "nonce": nonce,
               "valid_until": valid_until or "2100-01-01T00:00:00Z",
               "risk": "none", "rev": "full", "context": "CTX-" + cmd[-3:]}
        payload = json.dumps(env)
    return {"id": iid, "requester": "hussain", "purpose": "test",
            "object": obj, "payload": payload,
            "ts": "2026-09-19T10:00:00Z", "rev": False, "sim": sim}


def _runner(cmd, code, artefact="data/out/art.json", timeout=20):
    """A runner that executes `code` via python -c."""
    return cx.Runner(cmd, "run.test", "Test " + cmd, ("-c", code),
                     artefact, timeout, "test runner")


WRITE_ART = ("import os,json;os.makedirs('data/out',exist_ok=True);"
             "open('data/out/art.json','w').write(json.dumps({'ok':1}))")
MAP_OK = {"CMD-T": _runner("CMD-T", WRITE_ART)}


def _clock():
    return time.time()


def _run_one(tmp_path, inp, runner_map, now=T0, pid=4242, emit=None):
    charter = _charter(tmp_path)
    _ledger_write(charter, [inp])
    return cx.poll_once(str(tmp_path), charter, now=now, clock=_clock,
                        pid=pid, runner_map=runner_map, emit=emit), charter


def _folded(tmp_path):
    rows, torn = cx.read_rows(cx.runs_path(str(tmp_path)))
    return cx.fold(rows), rows, torn


# ------------------------------------------------------------ envelope
def test_envelope_refusals_each_say_why():
    ok = _input("inp-0002", "CMD-T")
    env, why = cx.parse_envelope(ok, T0)
    assert env and why is None and env["cmd"] == "CMD-T"
    assert cx.parse_envelope(_input("i", "CMD-T", obj="preference"), T0)[0] is None
    e, w = cx.parse_envelope(_input("i", "CMD-T", sim=True), T0)
    assert e is None and w.startswith("REFUSED") and "[SIM]" in w
    e, w = cx.parse_envelope(_input("i", "CMD-T", payload="not json"), T0)
    assert e is None and "not a JSON envelope" in w
    e, w = cx.parse_envelope(_input("i", "", payload=json.dumps(
        {"nonce": "n", "valid_until": "2100-01-01T00:00:00Z"})), T0)
    assert e is None and "no cmd" in w
    e, w = cx.parse_envelope(_input("i", "CMD-T", payload=json.dumps(
        {"cmd": "CMD-T", "valid_until": "2100-01-01T00:00:00Z"})), T0)
    assert e is None and "no nonce" in w
    e, w = cx.parse_envelope(_input("i", "CMD-T", payload=json.dumps(
        {"cmd": "CMD-T", "nonce": "n", "valid_until": "yesterday"})), T0)
    assert e is None and "valid_until" in w


def test_iso_parse_accepts_z_offset_and_naive_as_utc():
    assert cx._parse_iso("2026-09-19T10:00:00Z") == cx._parse_iso(
        "2026-09-19T10:00:00+00:00") == cx._parse_iso("2026-09-19T10:00:00")
    assert cx._parse_iso("2026-09-19T11:00:00+01:00") == cx._parse_iso(
        "2026-09-19T10:00:00Z")
    assert cx._parse_iso("") is None and cx._parse_iso(None) is None


# ------------------------------------------------------------ the walk
def test_walk_to_verified_files_event_rows_and_a_chain_receipt(tmp_path):
    emits = []
    s, charter = _run_one(tmp_path, _input("inp-0002", "CMD-T"), MAP_OK,
                          emit=lambda: emits.append(1))
    assert s["error"] is None and s["pending"] == 1
    folded, rows, torn = _folded(tmp_path)
    r = folded["run-inp-0002"]
    assert r["state"] == "verified", r
    assert [x["state"] for x in rows] == ["queued", "executing", "verified"]
    assert [x["seq"] for x in rows] == [0, 1, 2]
    assert r["rc"] == 0 and r["dur_s"] >= 0 and r["receipt"].startswith("rcp:")
    assert "artefact witnessed" in r["detail"]
    # the receipt is on the chain, kind run, and the chain verifies
    chain = receipts.chain_path(str(tmp_path))
    assert receipts.verify(chain)["posture"] == receipts.VALID
    row = receipts.find(chain, kind="run", key="run_id", value="run-inp-0002")
    assert row and row["event"]["outcome"] == "verified"
    assert receipts.receipt_id(row) == r["receipt"]
    # an emit after every state change (three), heartbeat back to idle
    assert len(emits) == 3
    hb = cx.read_heartbeat(str(tmp_path))
    assert hb["state"] == "idle" and hb["pid"] == 4242


def test_exit_zero_without_artefact_is_executed_and_stays_unverified(tmp_path):
    m = {"CMD-T": _runner("CMD-T", "print('did nothing')")}
    _run_one(tmp_path, _input("inp-0002", "CMD-T"), m)
    r = _folded(tmp_path)[0]["run-inp-0002"]
    assert r["state"] == "executed" and r["rc"] == 0
    assert "UNVERIFIED" in r["detail"] and "artefact absent" in r["detail"]
    # a receipt is still filed — for the executed outcome, never verified
    chain = receipts.chain_path(str(tmp_path))
    row = receipts.find(chain, kind="run", key="run_id", value="run-inp-0002")
    assert row["event"]["outcome"] == "executed" and row["event"]["verified"] is False


def test_stale_artefact_does_not_witness(tmp_path):
    (tmp_path / "data" / "out").mkdir(parents=True)
    art = tmp_path / "data" / "out" / "art.json"
    art.write_text("{}", encoding="utf-8")
    old = time.time() - 3600
    os.utime(str(art), (old, old))
    m = {"CMD-T": _runner("CMD-T", "print('touch nothing')")}
    _run_one(tmp_path, _input("inp-0002", "CMD-T"), m)
    r = _folded(tmp_path)[0]["run-inp-0002"]
    assert r["state"] == "executed" and "predates the run" in r["detail"]


def test_nonzero_exit_is_failed_filed_openly_with_redacted_stderr(tmp_path):
    code = ("import sys;sys.stderr.write('GET /x?api_token=SECRET123&fmt=json\\n');"
            "sys.exit(3)")
    m = {"CMD-T": _runner("CMD-T", code)}
    _run_one(tmp_path, _input("inp-0002", "CMD-T"), m)
    r = _folded(tmp_path)[0]["run-inp-0002"]
    assert r["state"] == "failed" and r["rc"] == 3
    assert "exit 3" in r["detail"] and "filed openly" in r["detail"]
    assert "SECRET123" not in json.dumps(r) and "[redacted]" in r["detail"]


def test_timeout_kills_and_fails(tmp_path):
    m = {"CMD-T": cx.Runner("CMD-T", "run.test", "slow", ("-c", "import time;time.sleep(30)"),
                            "data/out/art.json", 2, "slow runner")}
    t = time.time()
    _run_one(tmp_path, _input("inp-0002", "CMD-T"), m)
    assert time.time() - t < 20
    r = _folded(tmp_path)[0]["run-inp-0002"]
    assert r["state"] == "failed" and "timed out after 2s" in r["detail"]


def test_tampered_chain_refuses_the_receipt_so_verified_cannot_be_minted(tmp_path):
    chain = receipts.chain_path(str(tmp_path))
    receipts.append(chain, t="2026-09-01", kind="fill", event={"a": 1})
    with open(chain, "a", encoding="utf-8") as fh:        # a forged row
        fh.write(json.dumps({"seq": 1, "prev_hash": "bad", "hash": "bad",
                             "t": "x", "kind": "fill", "event": {},
                             "signed": False}) + "\n")
    assert receipts.verify(chain)["posture"] == receipts.TAMPERED
    _run_one(tmp_path, _input("inp-0002", "CMD-T"), MAP_OK)
    r = _folded(tmp_path)[0]["run-inp-0002"]
    assert r["state"] == "executed" and "receipt refused" in r["detail"]
    assert "artefact witnessed" in r["detail"] and r.get("receipt") is None


# ------------------------------------------------------------ refusals
@pytest.mark.parametrize("case", ["unknown", "expired", "dup", "norunner",
                                  "absent", "sim", "malformed"])
def test_each_refusal_is_a_stated_row_and_nothing_runs(tmp_path, case):
    m = dict(MAP_OK)
    m["CMD-005"] = cx.COMMAND_MAP["CMD-005"]
    m["CMD-GONE"] = cx.Runner("CMD-GONE", "t", "gone", ("scripts/does_not_exist.py",),
                              "x", 5, "n")
    if case == "unknown":
        inp = _input("inp-0002", "CMD-ZZ")
    elif case == "expired":
        inp = _input("inp-0002", "CMD-T", valid_until="2020-01-01T00:00:00Z")
    elif case == "dup":
        # a run that already carries the nonce
        cx.append_row(cx.runs_path(str(tmp_path)),
                      {"id": "run-inp-0001", "cmd": "CMD-T", "input_id": "inp-0001",
                       "nonce": "n-xxxxxxxx", "state": "verified", "t": "x"})
        inp = _input("inp-0002", "CMD-T")
    elif case == "norunner":
        inp = _input("inp-0002", "CMD-005")
    elif case == "absent":
        inp = _input("inp-0002", "CMD-GONE")
    elif case == "sim":
        inp = _input("inp-0002", "CMD-T", sim=True)
    else:
        inp = _input("inp-0002", "CMD-T", payload="{oops")
    _run_one(tmp_path, inp, m)
    folded, rows, _ = _folded(tmp_path)
    r = folded["run-inp-0002"]
    assert r["state"] in ("failed", "expired"), r
    assert not (tmp_path / "data" / "out" / "art.json").exists()
    expect = {"unknown": "no runner mapped", "expired": "fail closed",
              "dup": "duplicate nonce", "norunner": "no reconciliation runner",
              "absent": "absent on disk", "sim": "[SIM]",
              "malformed": "not a JSON envelope"}[case]
    assert expect in r["detail"], r["detail"]
    if case == "expired":
        assert r["state"] == "expired"
    # one row only for a refusal — no queued/executing was ever claimed
    assert len([x for x in rows if x["id"] == "run-inp-0002"]) == 1


def test_refusal_input_stays_refused_on_the_next_poll(tmp_path):
    charter = _charter(tmp_path)
    _ledger_write(charter, [_input("inp-0002", "CMD-T", sim=True)])
    for _ in range(2):
        s = cx.poll_once(str(tmp_path), charter, now=T0, clock=_clock,
                         pid=1, runner_map=MAP_OK)
    assert s["pending"] == 0
    assert len(_folded(tmp_path)[1]) == 1


# ------------------------------------------------------------ the loop
def test_pending_inputs_are_serial_ledger_ordered_and_idempotent(tmp_path):
    charter = _charter(tmp_path)
    slow = ("import os,json,time;time.sleep(0.4);os.makedirs('data/out',exist_ok=True);"
            "open('data/out/art.json','w').write('1')")
    m = {"CMD-A": _runner("CMD-A", slow), "CMD-B": _runner("CMD-B", WRITE_ART)}
    _ledger_write(charter, [
        _input("inp-0001", "CMD-A", nonce="n-a"),
        _input("inp-0002", "CMD-B", nonce="n-b"),
        {"id": "inp-0003", "requester": "h", "purpose": "p", "object": "preference",
         "payload": "theme=dark", "ts": "x", "rev": False, "sim": False},
    ])
    s = cx.poll_once(str(tmp_path), charter, now=T0, clock=_clock, pid=1,
                     runner_map=m)
    assert s["pending"] == 2
    folded, rows, _ = _folded(tmp_path)
    assert set(folded) == {"run-inp-0001", "run-inp-0002"}
    # A's rows all precede B's: serial, ledger order
    a = [x["seq"] for x in rows if x["id"] == "run-inp-0001"]
    b = [x["seq"] for x in rows if x["id"] == "run-inp-0002"]
    assert max(a) < min(b)
    # second poll: nothing pending, nothing appended
    s2 = cx.poll_once(str(tmp_path), charter, now=T0, clock=_clock, pid=1,
                      runner_map=m)
    assert s2["pending"] == 0 and len(cx.read_rows(cx.runs_path(str(tmp_path)))[0]) == len(rows)


def test_torn_ledger_tail_is_reported_and_never_read_as_an_envelope(tmp_path):
    charter = _charter(tmp_path)
    _ledger_write(charter, [_input("inp-0001", "CMD-T")],
                  torn_tail='{"id": "inp-0002", "object": "command"')
    s = cx.poll_once(str(tmp_path), charter, now=T0, clock=_clock, pid=1,
                     runner_map=MAP_OK)
    assert s["torn_ledger"] is True and s["pending"] == 1
    assert set(_folded(tmp_path)[0]) == {"run-inp-0001"}


def test_poll_never_raises_when_the_charter_is_absent(tmp_path):
    s = cx.poll_once(str(tmp_path), str(tmp_path / "nowhere"), now=T0,
                     clock=_clock, pid=1, runner_map=MAP_OK)
    assert s["error"] is None and s["pending"] == 0
    assert cx.read_heartbeat(str(tmp_path))["state"] == "idle"


def test_dead_executor_run_is_closed_failed_on_restart(tmp_path):
    p = cx.runs_path(str(tmp_path))
    cx.append_row(p, {"id": "run-inp-0007", "cmd": "CMD-T", "input_id": "inp-0007",
                      "nonce": "n7", "state": "queued", "t": "x", "pid": 999})
    cx.append_row(p, {"id": "run-inp-0007", "cmd": "CMD-T", "input_id": "inp-0007",
                      "nonce": "n7", "state": "executing", "t": "x", "pid": 999,
                      "started_at": T0, "artefact": "data/out/art.json"})
    cx.append_row(p, {"id": "run-inp-0008", "cmd": "CMD-T", "input_id": "inp-0008",
                      "nonce": "n8", "state": "executing", "t": "x", "pid": 4242,
                      "started_at": T0})
    closed = cx.reconcile_after_restart(str(tmp_path), pid=4242, now=T0,
                                        clock=_clock, charter_root=str(tmp_path))
    assert [c["id"] for c in closed] == ["run-inp-0007"]
    f = cx.fold(cx.read_rows(p)[0])
    assert f["run-inp-0007"]["state"] == "failed"
    assert "restarted mid-run" in f["run-inp-0007"]["detail"]
    assert "outcome unknown" in f["run-inp-0007"]["detail"]
    assert f["run-inp-0008"]["state"] == "executing"      # mine, untouched
    # idempotent
    assert cx.reconcile_after_restart(str(tmp_path), pid=4242, now=T0,
                                      clock=_clock) == []


# ------------------------------------------------------------ fold
def test_fold_is_a_function_of_the_rows_alone_ordered_by_seq():
    rows = [{"id": "r", "seq": 2, "state": "verified", "rc": 0, "t": "c"},
            {"id": "r", "seq": 0, "state": "queued", "t": "a", "nonce": "n"},
            {"id": "r", "seq": 1, "state": "executing", "t": "b", "started_at": 5.0}]
    a = cx.fold(rows)
    b = cx.fold(list(reversed(rows)))
    assert a == b
    assert a["r"]["state"] == "verified" and a["r"]["started_at"] == 5.0
    assert a["r"]["nonce"] == "n" and a["r"]["events"] == 3
    assert cx.fold([{"seq": 0, "state": "x"}]) == {}          # no id: ignored


# ------------------------------------------------------------ projection
def test_projection_states_absence_and_not_reporting(tmp_path):
    p = cx.project(str(tmp_path), now=T0)
    assert p["store"].startswith("absent") and p["count"] == 0
    assert p["executor"]["alive"] is False
    assert "not reporting" in p["executor"]["note"]


def test_projection_folds_newest_first_and_reads_the_heartbeat(tmp_path):
    _run_one(tmp_path, _input("inp-0002", "CMD-T"), MAP_OK)
    cx.write_heartbeat(str(tmp_path), now=T0 + 100, pid=1, state="idle",
                       run_id=None, interval_s=5)
    p = cx.project(str(tmp_path), now=T0 + 104)
    assert p["store"] == "present" and p["count"] == 1
    r = p["recent"][0]
    assert r["id"] == "run-inp-0002" and r["state"] == "verified"
    assert r["receipt"].startswith("rcp:") and r["sim"] is False
    assert set(r) >= {"cmd", "topic", "title", "input_id", "detail", "dur_s", "rc"}
    assert p["executor"]["alive"] is True and "alive (heartbeat within 15s)" in p["executor"]["note"]
    assert "last_seen" not in p["executor"]          # the window, never the stamp (metamorphic)
    # two projections at different `now` inside the window are IDENTICAL
    assert cx.project(str(tmp_path), now=T0 + 101) == cx.project(str(tmp_path), now=T0 + 114)
    stale = cx.project(str(tmp_path), now=T0 + 100 + 16)
    assert stale["executor"]["alive"] is False
    assert "NOT REPORTING" in stale["executor"]["note"]


def test_projection_reports_a_torn_store_tail(tmp_path):
    p = cx.runs_path(str(tmp_path))
    cx.append_row(p, {"id": "run-a", "state": "queued", "t": "x"})
    with open(p, "a", encoding="utf-8") as fh:
        fh.write('{"id": "run-b", "state": ')
    out = cx.project(str(tmp_path), now=T0)
    assert "torn" in out["store"] and out["count"] == 1


# ------------------------------------------------------------ the map
def test_command_map_is_the_six_commands_each_with_its_basis():
    # edited by identity 2026-09-19 (C2): the map gained CMD-007 (component
    # check) and CMD-008 (module self-test), each with bounded arg rules.
    # edited by identity 2026-09-20 (F7): the map gained CMD-009 (the learner
    # measurement, arg-less).
    assert set(cx.COMMAND_MAP) == {f"CMD-00{i}" for i in range(1, 10)}
    for cmd, r in cx.COMMAND_MAP.items():
        assert r.cmd == cmd and r.topic.startswith("run.") and r.note
        if r.argv is None:
            assert r.reason and cmd == "CMD-005"
            continue
        assert r.artefact and r.timeout_s > 0
        if not r.module:
            assert os.path.exists(os.path.join(cx.REPO, r.argv[0])), r.argv[0]
            assert r.argv[0].startswith("scripts/")
        assert "<today>" in " ".join(r.argv) or r.module
    assert cx.COMMAND_MAP["CMD-006"].module
    assert "reconciliation runner" in cx.COMMAND_MAP["CMD-005"].reason
    for cmd in ("CMD-007", "CMD-008"):
        assert cx.COMMAND_MAP[cmd].arg_rules and "<arg:" in " ".join(cx.COMMAND_MAP[cmd].argv)


def test_lifecycle_is_the_designs_eight_words():
    assert cx.LIFECYCLE == ("requested", "authorised", "queued", "executing",
                            "executed", "verified", "failed", "expired")
    assert set(cx.TERMINAL) <= set(cx.LIFECYCLE)


def test_daemon_manager_carries_the_executor_loop():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "dm", os.path.join(cx.REPO, "scripts", "daemon_manager.py"))
    dm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dm)
    argv, log = dm.LOOPS["executor"]
    assert argv[0] == "scripts/loop_executor.py" and "--continuous" in argv
    assert os.path.exists(os.path.join(cx.REPO, argv[0]))
    assert log.startswith("data/runs/")


# ------------------------------------------------------------ end to end
def test_cmd_006_end_to_end_emits_into_a_temp_charter_and_verifies(tmp_path):
    """The REAL map row for CMD-006 through the REAL child (python -m
    l_emitter) against a temp charter: the child emits L.json there, the
    witness sees it, the run is VERIFIED, the receipt is on the temp
    chain. The live charter is never touched."""
    charter = _charter(tmp_path)
    (tmp_path / "charter" / "contract").mkdir()
    (tmp_path / "charter" / "contract" / "l.schema.json").write_text(
        json.dumps({"contract_version": "1.11.0"}), encoding="utf-8")
    _ledger_write(charter, [_input("inp-0002", "CMD-006", nonce="n-006")])
    s = cx.poll_once(str(tmp_path), charter, now=time.time(), clock=_clock,
                     pid=7, runner_map={"CMD-006": cx.COMMAND_MAP["CMD-006"]})
    assert s["error"] is None
    r = _folded(tmp_path)[0]["run-inp-0002"]
    assert r["state"] == "verified", r
    L = json.load(open(os.path.join(charter, "state", "L.json"), encoding="utf-8"))
    assert L["meta"]["contract_version"] == "1.11.0" and "runs" in L
    assert r["receipt"].startswith("rcp:")


# ------------------------------------------------------------ emit lock
def test_emit_lock_is_exclusive_bounded_and_recovers_a_stale_lock(tmp_path):
    from adaptive_apex.reporting import l_emitter as e
    d = str(tmp_path)
    a = e._emit_lock_acquire(d, wait_s=0.2)
    assert a and os.path.exists(a)
    t = time.time()
    assert e._emit_lock_acquire(d, wait_s=0.3) is None        # held: bounded wait
    assert 0.25 <= time.time() - t < 3
    e._emit_lock_release(a)
    assert not os.path.exists(a)
    # a stale lock (older than stale_s) is removed and taken over
    b = e._emit_lock_acquire(d, wait_s=0.2)
    old = time.time() - 100
    os.utime(b, (old, old))
    c = e._emit_lock_acquire(d, wait_s=0.5, stale_s=30)
    assert c == b and os.path.exists(c)
    e._emit_lock_release(c)


def test_render_l_releases_the_lock_even_when_it_does_not_emit(tmp_path, monkeypatch):
    from adaptive_apex.reporting import l_emitter as e
    ch = tmp_path / "ch"
    (ch / "contract").mkdir(parents=True)
    (ch / "contract" / "l.schema.json").write_text(
        json.dumps({"contract_version": "1.11.0"}), encoding="utf-8")
    monkeypatch.setattr(e, "CHARTER_ROOT", str(ch))
    monkeypatch.setattr(e, "build_l", lambda root, now: None)
    assert e.render_l() is False
    assert not os.path.exists(ch / "state" / "emit.lock")


def test_runs_is_in_the_slice_with_declared_sources_and_on_the_emit(tmp_path, monkeypatch):
    """CL-411 (F106, 2026-10-27): this read the LIVE charter and the live
    `data/` (`build_l(now=T0)` on the repo root), so in any tree without the
    charter sibling `build_l` returned None and the test failed with no code
    change: a worktree at HEAD, and the sealed hermetic lane, which is its own
    live root. It asserts a property of the CODE — the runs key is in the
    slice and on the emit — so it now plants a charter carrying a contract
    version and an empty estate root, the CL-357 precedent. The assertions
    are unchanged."""
    from adaptive_apex.reporting import l_emitter as e
    assert "runs" in e.SLICE and "runs" in e.SECTION_SOURCES
    assert e.SECTION_SOURCES["runs"] == ["data/runs/runs.jsonl",
                                         "data/runs/executor_heartbeat.json",
                                         "data/runs/command_map.json"]
    charter = tmp_path / "charter"
    (charter / "contract").mkdir(parents=True)
    (charter / "contract" / "l.schema.json").write_text(
        json.dumps({"contract_version": "9.9.9-test"}), encoding="utf-8")
    monkeypatch.setattr(e, "CHARTER_ROOT", str(charter))
    estate = tmp_path / "estate"
    estate.mkdir()
    obj = e.build_l(root=str(estate), now=T0)
    assert obj is not None and "runs" in obj
    assert set(obj["runs"]) == {"store", "executor", "count", "recent", "map"}


def test_the_declared_map_is_written_as_a_store_and_read_back(tmp_path):
    """The emitter never imports the executor (the runner table names
    scripts, which the closure walker follows): the map is a STORE."""
    root = str(tmp_path)
    assert cx.project(root, now=T0)["map"] == {}          # absent: empty, honest
    cx.write_command_map(root)
    m = cx.project(root, now=T0)["map"]
    assert set(m) == set(cx.COMMAND_MAP)
    assert m["CMD-005"]["runs"] is None and m["CMD-005"]["refused"]
    assert m["CMD-006"]["runs"].startswith("python -m adaptive_apex.reporting")
    assert m["CMD-001"]["runs"].startswith("python scripts/run_prospecting.py")
    # a poll refreshes it
    charter = _charter(tmp_path)
    _ledger_write(charter, [])
    os.remove(cx.map_path(root))
    cx.poll_once(root, charter, now=T0, clock=_clock, pid=1, runner_map=MAP_OK)
    assert set(cx.project(root, now=T0)["map"]) == {"CMD-T"}


def test_the_emitter_does_not_import_the_executor():
    """Pins the closure boundary the loop-stage derivation depends on."""
    import ast
    src = open(os.path.join(cx.REPO, "adaptive_apex", "reporting",
                            "l_emitter.py"), encoding="utf-8").read()
    names = set()
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.ImportFrom) and n.module:
            names.add(n.module)
            names.update(n.module + "." + a.name for a in n.names)
        elif isinstance(n, ast.Import):
            names.update(a.name for a in n.names)
    assert not any("command_executor" in x for x in names), names
    assert "command_executor" not in src


def test_ledger_signature_moves_on_any_signed_input(tmp_path):
    """B-036: the executor watches the WHOLE ledger, not only commands."""
    charter = _charter(tmp_path)
    assert cx.ledger_signature(str(tmp_path / "nowhere")) == (0, 0)
    _ledger_write(charter, [])
    a = cx.ledger_signature(charter)
    _ledger_write(charter, [{"id": "inp-0001", "object": "preference", "payload": "theme=dark"}])
    b = cx.ledger_signature(charter)
    assert a != b and b[0] == 1
    src = open(os.path.join(cx.REPO, "scripts", "loop_executor.py"), encoding="utf-8").read()
    assert "ledger_signature" in src and "_emit()" in src


def test_cmd009_measures_the_learners_per_loop_and_witnesses_the_loop():
    """F19 (2026-09-28): this test used to assert `r.arg_rules is None` and that
    `{"loop": "creation"}` was REFUSED as undeclared - it pinned CMD-009 as
    arg-less, which is precisely what this row changes. An on-demand learner
    measurement is almost always about the one loop whose behaviour just
    changed, and running all four re-files every other loop's answers and
    supersedes them by ledger order for no reason. The witness now names the
    loop, `all` included, because a one-loop run that wrote the full run's
    filename would witness a measurement that did not happen. The bound itself
    is pinned against the runner's own derived set in
    tests/test_learner_loop_arg.py."""
    r = cx.COMMAND_MAP["CMD-009"]
    assert r.topic == "run.learners" and r.argv[0] == "scripts/run_learner_measurement.py"
    assert "<today>" in r.argv
    assert r.arg_rules == {"loop": r"creation|fabric|tester|allocator|all"}
    assert r.artefact == ("data/health/learner_measurements/"
                          "learners_<today>_<arg:loop>.json")
    vals, why = cx.resolve_args(r, {"loop": "creation"})
    assert vals == {"loop": "creation"} and why is None
    vals, why = cx.resolve_args(r, None)
    assert vals is None and "missing" in why           # the loop is required, not optional
    vals, why = cx.resolve_args(r, {"loop": "all", "root": "/"})
    assert vals is None and "not declared" in why      # nothing rides along an envelope
    # a value is ONE argv element, never a shell string
    assert r.argv[r.argv.index("--loop") + 1] == "<arg:loop>"
