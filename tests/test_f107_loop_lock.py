"""F107 / CL-1238, CL-1281, CL-1354 — one process per standing loop per store,
a stop that is read back, and a survivor the manager can see.

The rows (vault 05-build/open-items.md): at the 2026-11-19 cutover the
r20261111-b88fad4 alerts, tester and shared_watch processes outlived their
RESTART_RELEASE and wrote beside their r20261118-9af1181 replacements until a
host restart; `stop` had removed each pid file and said 'stopped' whatever the
kill did (CL-1238), fourteen stores carry two releases' rows interleaved
(CL-1281), and the ghost sweep and `status`, anchored to the manager's own
release root and to pid records, saw none of it (CL-1354). The A5 R16 sandbox
reproduced the signature with taskkill made to refuse.

Plants (red on the base 18bbdc581, before the build):
  * two releases' processes of one loop, on one store through the release
    junction, both write it;
  * a kill that did not take: `restart` starts a second process beside the
    first and the pid record forgets the first;
  * a loop of a SUPERSEDED release root is not seen by the sweep;
  * a process holding a loop's lock that the manager did not record is not
    named by `status`;
  * every standing loop takes its lock in its `__main__` block (census).
Twins (green before and after, same path, healthy):
  * one process of a loop runs and writes, and a successor takes the lock
    once it has gone;
  * a kill that took: `restart` replaces the process and clears the record;
  * a recorded loop holding its own lock is no survivor;
  * a loop script run by hand under the LIVE tree root is never killed.

Real processes in temp trees, the manager's ROOT redirected, as
`tests/test_cl1462_ghost_sweep_fails_closed.py` does. A child process drops
PYTEST_CURRENT_TEST so `hold_for` runs in it as it does under the manager.
"""
import ast
import importlib.util
import json
import os
import subprocess
import sys
import time

import pytest

from adaptive_apex.runtime import process_identity as PI

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytestmark = pytest.mark.skipif(not PI.available(), reason="psutil not importable")

#: A stand-in loop: take the lock as a real loop's `__main__` does (when the
#: build exists), then append one row per 0.1 s to the store the root's data
#: reaches, stamped with this root's release id.
WRITER = r'''
import json, os, sys, time
sys.path.insert(0, {repo!r})
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    from adaptive_apex.runtime.loop_lock import hold_for
except ImportError:
    hold_for = None
if hold_for is not None:
    hold_for("tester", __file__, sys.argv[1:])
rel = json.load(open(os.path.join(root, "RELEASE.json")))["release_id"] if os.path.exists(
    os.path.join(root, "RELEASE.json")) else None
out = os.path.join(root, "data", "rows.jsonl")
while True:
    with open(out, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({{"release": rel, "pid": os.getpid()}}) + "\n")
    time.sleep(0.1)
'''


def _env():
    e = dict(os.environ)
    e.pop("PYTEST_CURRENT_TEST", None)
    return e


def _junction(link, target):
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True,
                       capture_output=True)
    else:                                                # pragma: no cover
        os.symlink(str(target), str(link))


def _unlink(link):
    try:
        os.rmdir(str(link)) if os.name == "nt" else os.unlink(str(link))
    except OSError:
        pass


@pytest.fixture
def estate(tmp_path):
    """live/ (the store), releases/rA and releases/rB whose data/ is a junction
    onto live/data, each holding the stand-in loop script."""
    live = tmp_path / "live"
    (live / "data").mkdir(parents=True)
    (live / ".git").mkdir()
    roots = {}
    for rid in ("rA", "rB"):
        r = tmp_path / "releases" / rid
        (r / "scripts").mkdir(parents=True)
        (r / "RELEASE.json").write_text(json.dumps({"release_id": rid, "live_root": str(live)}),
                                        encoding="utf-8")
        (r / "scripts" / "loop_tester.py").write_text(WRITER.format(repo=HERE), encoding="utf-8")
        _junction(r / "data", live / "data")
        roots[rid] = r
    (live / "scripts").mkdir()
    (live / "scripts" / "loop_tester.py").write_text(WRITER.format(repo=HERE), encoding="utf-8")
    procs = []

    def spawn(root, extra=()):
        p = subprocess.Popen([sys.executable, str(root / "scripts" / "loop_tester.py"), "--continuous",
                              *extra], cwd=str(root), env=_env(),
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        procs.append(p)
        return p
    yield live, roots, spawn, procs
    for p in procs:
        if p.poll() is None:
            p.kill()
            p.wait(timeout=10)
    for r in roots.values():
        _unlink(r / "data")


def _writers(live):
    path = live / "data" / "rows.jsonl"
    if not path.exists():
        return set()
    return {json.loads(l)["pid"] for l in open(path, encoding="utf-8") if l.strip()}


def _dm(root, loops):
    spec = importlib.util.spec_from_file_location(
        "f107_dm_under_test", os.path.join(HERE, "scripts", "daemon_manager.py"))
    dm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dm)
    dm.ROOT, dm.PID_DIR, dm.LOOPS = str(root), str(root / "data" / "daemon"), loops
    return dm


LOOPS = {"tester": (["scripts/loop_tester.py", "--continuous"], "data/t.log")}


def _wait_rows(live, n=1, timeout=20.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if len(_writers(live)) >= n:
            return
        time.sleep(0.1)


# ------------------------------------------------------------------ plants


def test_plant_f107_two_releases_of_one_loop_never_both_write_one_store(estate):
    live, roots, spawn, _procs = estate
    a = spawn(roots["rA"])
    _wait_rows(live)
    b = spawn(roots["rB"])
    time.sleep(7.0)                      # past the lock's 5 s bounded wait
    writers = _writers(live)
    assert writers == {a.pid}, f"two processes of one loop wrote one store: {writers}"
    assert b.poll() == 75, "the second process is refused with EX_TEMPFAIL and writes nothing"
    refusals = live / "data" / "daemon" / "loop_locks" / "loop_lock_refusals.jsonl"
    row = json.loads(refusals.read_text(encoding="utf-8").splitlines()[-1])
    assert row["action"] == "refused" and row["holder"]["pid"] == a.pid
    assert row["holder"]["release"] is None or row["holder"]["root"].endswith("rA")


def test_plant_f107_a_kill_that_did_not_take_starts_nothing_beside_it(estate, monkeypatch):
    live, roots, _spawn, procs = estate
    dm = _dm(roots["rA"], LOOPS)
    dm.start("tester")
    time.sleep(1.5)
    rec = dm._read_pid("tester")
    assert dm._alive(rec)
    procs.append(type("P", (), {"pid": rec["pid"], "poll": lambda s: None,
                                 "kill": lambda s: subprocess.run(["taskkill", "/PID", str(rec["pid"]), "/T", "/F"],
                                                                  capture_output=True),
                                 "wait": lambda s, timeout=None: None})())
    # the 2026-11-19 hypothesis, planted as the R16 sandbox did: the OS refuses the kill
    monkeypatch.setattr(dm, "_kill", lambda pid: {"rc": 1, "said": "planted: Access is denied."})
    out = dm.restart("tester")
    time.sleep(1.5)
    rec2 = dm._read_pid("tester")
    assert rec2 is not None and rec2["pid"] == rec["pid"], \
        f"the pid record forgot the process that still runs: {out}"
    assert "REFUSED" in out and "NOT STOPPED" in out
    rows = [json.loads(l) for l in open(live / "data" / "daemon" / "deploy_decisions.jsonl", encoding="utf-8")]
    assert rows[-1]["action"] == "STOP_UNCONFIRMED" and "rc 1" in rows[-1]["note"]
    monkeypatch.undo()
    assert dm.stop("tester").startswith("tester: stopped")


def test_plant_f107_a_superseded_release_loop_is_seen_and_cleared(estate):
    live, roots, spawn, _procs = estate
    old = spawn(roots["rA"])
    _wait_rows(live)
    dm = _dm(roots["rB"], LOOPS)
    ghosts = [pr.pid for pr, _i in dm._ghosts()]
    assert old.pid in ghosts, f"the superseded release's loop is invisible to the sweep: {ghosts}"
    assert old.pid in dm.clear_unmanaged()
    old.wait(timeout=10)
    rows = [json.loads(l) for l in open(live / "data" / "daemon" / "ghost_kills.jsonl", encoding="utf-8")]
    assert any(r["pid"] == old.pid and r["action"] == "killed" and "superseded" in r["identity"]
               for r in rows)


def test_plant_f107_status_names_a_lock_holder_the_manager_did_not_record(estate, capsys, monkeypatch):
    live, roots, spawn, _procs = estate
    holder = spawn(roots["rA"])
    _wait_rows(live)
    dm = _dm(roots["rB"], LOOPS)
    # the survivor's command line is unreadable from here (CL-1354 (4)): only its lock speaks
    monkeypatch.setattr(dm, "_candidates", lambda: [])
    rc = dm.status()
    out = capsys.readouterr().out
    assert f"SURVIVOR tester: pid {holder.pid}" in out, out
    assert rc == 1
    assert holder.pid in dm.clear_unmanaged()


def _main_block_calls(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    for node in tree.body:
        if (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
                and getattr(node.test.left, "id", None) == "__name__"):
            for sub in ast.walk(node):
                if (isinstance(sub, ast.Call) and getattr(sub.func, "id", None) == "hold_for"
                        and sub.args and isinstance(sub.args[0], ast.Constant)):
                    yield sub.args[0].value


def test_plant_f107_every_standing_loop_takes_its_lock_in_main():
    spec = importlib.util.spec_from_file_location("f107_dm_loops", os.path.join(HERE, "scripts", "daemon_manager.py"))
    real = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(real)
    missing = {}
    for name, (argv, _log) in real.LOOPS.items():
        names = list(_main_block_calls(os.path.join(HERE, argv[0])))
        if names != [name]:
            missing[name] = (argv[0], names)
    assert not missing, f"loops whose __main__ does not take their own lock: {missing}"


# ------------------------------------------------------------------- twins


def test_twin_f107_one_loop_writes_and_a_successor_takes_the_lock_after_it(estate):
    live, roots, spawn, _procs = estate
    a = spawn(roots["rA"])
    _wait_rows(live)
    a.kill()
    a.wait(timeout=10)
    b = spawn(roots["rB"])
    _wait_rows(live, 2)
    assert b.poll() is None and b.pid in _writers(live)


def test_twin_f107_a_kill_that_took_replaces_the_process(estate):
    _live, roots, _spawn, _procs = estate
    dm = _dm(roots["rA"], LOOPS)
    dm.start("tester")
    time.sleep(1.5)
    first = dm._read_pid("tester")["pid"]
    out = dm.restart("tester")
    time.sleep(1.5)
    rec = dm._read_pid("tester")
    try:
        assert out.startswith("restarted -> ") and rec and rec["pid"] != first and dm._alive(rec)
    finally:
        dm.stop("tester")


def test_twin_f107_the_recorded_loop_holding_its_own_lock_is_no_survivor(estate, capsys):
    _live, roots, _spawn, _procs = estate
    dm = _dm(roots["rA"], LOOPS)
    dm.start("tester")
    time.sleep(2.0)
    try:
        dm.status()
        out = capsys.readouterr().out
        assert "SURVIVOR" not in out and "UNMANAGED" not in out, out
        assert dm.clear_unmanaged() == []
    finally:
        dm.stop("tester")


def test_twin_f107_a_hand_run_under_the_live_tree_is_never_killed(estate):
    live, roots, spawn, _procs = estate
    hand = spawn(live)
    time.sleep(1.5)
    dm = _dm(roots["rB"], LOOPS)
    assert hand.pid not in [pr.pid for pr, _i in dm._ghosts()]
    assert hand.pid not in dm.clear_unmanaged()
    assert hand.poll() is None


# ---------------------------------------------------- census and inventory


def test_plant_f107_census_names_a_store_two_releases_interleave(tmp_path):
    from adaptive_apex.governance import writer_census as WC
    d = tmp_path / "data" / "tester"
    d.mkdir(parents=True)
    rows = ["rA"] * 3 + ["rB"] * 2 + ["rA"] * 2 + ["rB"] * 4     # the 11-19 shape
    (d / "t1_state.jsonl").write_text("".join(json.dumps({"release": r}) + "\n" for r in rows),
                                      encoding="utf-8")
    (d / "clean.jsonl").write_text("".join(json.dumps({"release": r}) + "\n" for r in ["rA"] * 3 + ["rB"] * 3),
                                   encoding="utf-8")
    out = WC.census(str(tmp_path / "data"), rollbacks={("rB", "rA")})
    assert list(out["stores"]) == ["tester/t1_state.jsonl"]
    back = out["stores"]["tester/t1_state.jsonl"]["returns"]
    assert [(b["release"], b["first"], b["last"], b["rollback_act"]) for b in back] == \
        [("rA", 6, 7, True), ("rB", 8, 11, False)]


def test_plant_f107_inventory_reads_a_lock_refused_pass_as_not_run():
    from adaptive_apex.governance import path_inventory as PINV
    ev = PINV.Event("READ", "L/data/x.jsonl", "r", PINV.JUNCTION)
    mk = lambda loop, ended: PINV.InventoryResult(loop, "scripts/x.py", [], "R", "L", 1.0, ended, [ev], "")
    ok = PINV.condition_holds([mk("alerts", "exit 0")])
    assert ok["holds"] and ok["lock_refused"] == []
    bad = PINV.condition_holds([mk("alerts", "exit 75")])
    assert not bad["holds"] and bad["lock_refused"] == ["alerts"]
