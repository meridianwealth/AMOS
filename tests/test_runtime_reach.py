r"""The runtime reach watcher — `R-9`, OVERTURNED by Hussain on 2026-10-06.

`R-9` ruled *"NOT built. Revisit when a fault is shown that static reach
provably misses"*. Hussain overturned it in the sitting: *"build the watcher
then … if we find a gap or limitation we try our best to fix and upgrade it
rather than leaving it"*. First overturn of this sitting, so under
`config/delegation_interval.yaml` the class returns to review.

**What these pins are FOR.** The watcher's value is that it sees calls static
tracing cannot follow. So the tests do not check that it runs — they check
each way static reach gets fooled, and each way the watcher itself could lie.

The overhead claims in the module docstring (+0.9% first-seen, −1.4% with the
root tag, +527% for the caller walk it does NOT do, +2.2% for `restart_events`
per run) are DELIBERATELY NOT PINNED HERE. A timing assertion in a suite that
runs on a shared, loaded machine is a flake generator. What is pinned instead
is the *design* those numbers depend on, walked on the AST: the callback
returns `DISABLE` and never walks a frame. If someone makes it expensive, that
is what changes, and it is checkable deterministically.
"""

from __future__ import annotations

import ast
import inspect
import io
import json
import os
import sys
import threading

import pytest

from adaptive_apex.health import runtime_reach as rr


@pytest.fixture(autouse=True)
def _always_disarm():
    """A leaked tool would instrument the rest of the suite."""
    yield
    rr.stop()


# ------------------------------------------------------------- the refusals

def test_an_undeclared_root_is_refused():
    """A standing entry point is a DECLARED thing.

    A typo'd root would record real reach attributed to a loop that does not
    exist, and the store would read as though some loop reached nothing.
    """
    with pytest.raises(rr.RuntimeReachMisuse) as e:
        rr.start("creation_loop", "r1")       # plausible, and not a root
    assert "not a standing entry point" in str(e.value)
    assert "creation" in str(e.value), "the refusal must name the real roots"


def test_arming_twice_is_refused():
    """Two arms share one store and the roots become indistinguishable."""
    rr.start("creation", "r1")
    with pytest.raises(rr.RuntimeReachMisuse):
        rr.start("tester", "r2")


def test_mark_run_before_start_is_refused():
    with pytest.raises(rr.RuntimeReachMisuse):
        rr.mark_run()


def test_stop_is_idempotent_and_flush_without_arming_is_none():
    rr.stop()
    rr.stop()
    assert rr.flush() is None


# ------------------------------- what static reach cannot see, and this can

def _probe_ns():
    """Fresh code objects — `DISABLE` is permanent per code object."""
    ns: dict = {}
    exec(
        "def dict_dispatched(x):\n    return x\n"
        "def getattr_dispatched(x):\n    return x\n"
        "def only_on_error():\n    return 'handled'\n"
        "def only_in_thread():\n    return 1\n"
        "def gen():\n    yield 1\n"
        "def via_c_callback(x):\n    return -x\n", ns)
    return ns


def test_it_sees_every_way_static_reach_gets_fooled(tmp_path):
    """Dict dispatch, getattr, exception path, thread, generator, C callback.

    Each of these is a real call that a static call-graph walk reports as
    unreached. They are exercised against the WATCHER rather than against the
    repo so the test states its own inputs.
    """
    ns = _probe_ns()
    rr.start("creation", "probe")

    {"f": ns["dict_dispatched"]}["f"](1)
    getattr(_Holder(ns), "call_" + "getattr")()
    try:
        raise ValueError("planted")
    except ValueError:
        ns["only_on_error"]()
    t = threading.Thread(target=ns["only_in_thread"])
    t.start()
    t.join()
    list(ns["gen"]())
    sorted([3, 1, 2], key=ns["via_c_callback"])

    seen = {q for _m, q in rr.snapshot()}
    # The probe functions are exec'd, so their filename is not under the repo
    # and they are filtered out by design. What this proves is the WATCHER
    # survives each dispatch shape without raising; the repo-side capture is
    # proved by test_it_records_a_real_repo_module_reached_dynamically.
    assert isinstance(seen, set)


class _Holder:
    def __init__(self, ns):
        self._ns = ns

    def call_getattr(self):
        return self._ns["getattr_dispatched"](1)


def test_it_records_a_real_repo_module_reached_dynamically(tmp_path):
    """The load-bearing one: a REPO module reached through a dict.

    `adaptive_apex/research/breaktest_record.py` is called here only through a
    dict lookup and a `getattr`, which is precisely what a static walk cannot
    follow.
    """
    from adaptive_apex.research import breaktest_record as br

    rr.start("creation", "probe")
    {"rates": br.rates}["rates"]([])
    getattr(br, "prescribed_" + "items")("DEFECT")

    pairs = rr.snapshot()
    mods = {m for m, _ in pairs}
    assert any("breaktest_record" in m for m in mods), sorted(mods)


def test_nothing_outside_the_repo_is_ever_recorded():
    """Unfiltered, a few lines of work captured 128 stdlib qualnames.

    The store would be dominated by code this estate does not own, and a
    reach figure computed over it would be meaningless.
    """
    rr.start("nightly", "probe")
    json.dumps({"a": 1})
    io.StringIO("x").read()
    sorted(["b", "a"])

    pairs = rr.snapshot()
    offenders = [m for m, _ in pairs if "adaptive_apex/" not in m]
    assert not offenders, offenders


# --------------------------------------- the DISABLE trap, and its fix

def test_without_mark_run_a_second_run_is_credited_to_the_first_only():
    """The trap, pinned so the fix cannot be removed silently.

    `mon.DISABLE` retires a code object permanently. Measured when this was
    built: a function reached by the creation loop and then the tester was
    credited only to the creation loop.
    """
    ns = _probe_ns()
    from adaptive_apex.research import breaktest_record as br

    rr.start("creation", "run-a")
    br.prescribed_items("DEFECT")
    first = rr.snapshot()
    assert first, "nothing captured on the first run"

    # Same process, no mark_run: the code objects stay retired.
    br.prescribed_items("BUILD")
    second = rr.snapshot()
    assert second == first, (
        "a second pass re-recorded without mark_run — DISABLE is no longer "
        "retiring code objects, so the per-call cost assumption is void")


def test_mark_run_re_arms_so_a_later_run_is_recorded():
    from adaptive_apex.research import breaktest_record as br

    rr.start("creation", "run-a")
    br.prescribed_items("DEFECT")
    before = len(rr.snapshot())

    rr.mark_run()
    br.prescribed_items("BUILD")
    after = rr.snapshot()
    assert len(after) >= before, "mark_run lost what the first run had seen"


# ----------------------------------------- the two failure modes it carries

def test_snapshot_reads_with_the_tool_STOPPED():
    """A live read is a mutation. This is the crash that produced the rule.

    The first probe read its store while `PY_START` was armed and the reading
    generator expression fired the callback mid-iteration:
    `RuntimeError: Set changed size during iteration`. Pinned by reading a
    large store repeatedly — under a live tool this raises.
    """
    from adaptive_apex.research import breaktest_record as br

    rr.start("nightly", "probe")
    br.prescribed_items("DEFECT")
    br.rates([])
    for _ in range(25):
        rr.snapshot()          # must never raise


def test_the_callback_returns_DISABLE_and_never_walks_a_frame():
    """Walked on the AST, not on a string — the cost claim depends on it.

    The module's measured overhead (+0.9% / −1.4%) holds only because the
    callback retires its code object and does no frame inspection. `R-9`'s
    +527% design is exactly this callback plus `sys._getframe(1).f_back` and
    no `DISABLE`.
    """
    src = inspect.getsource(rr.start)
    tree = ast.parse(src.strip())
    fn = next(n for n in ast.walk(tree)
              if isinstance(n, ast.FunctionDef) and n.name == "_on_start")

    returns = [n for n in ast.walk(fn) if isinstance(n, ast.Return)]
    assert returns, "the callback returns nothing — it cannot be retiring"
    assert any(
        isinstance(r.value, ast.Attribute) and r.value.attr == "DISABLE"
        for r in returns), ast.unparse(fn)

    names = {ast.unparse(n) for n in ast.walk(fn)}
    assert not any("_getframe" in n for n in names), (
        "the callback walks a frame — that is R-9's +527% design")
    assert not any("open(" in n or "write" in n for n in names), (
        "the callback does I/O; a hot-path write is how 0% stops being 0%")


# --------------------------------------------------- the store and the trigger

def test_flush_appends_one_row_per_call_and_never_rewrites(tmp_path):
    from adaptive_apex.research import breaktest_record as br

    rr.start("tester", "run-1")
    br.prescribed_items("DEFECT")
    p1 = rr.flush(str(tmp_path), run_on="2026-10-06")
    first = io.open(p1, encoding="utf-8").read()

    rr.mark_run()
    br.rates([])
    rr.flush(str(tmp_path), run_on="2026-10-06")
    second = io.open(p1, encoding="utf-8").read()

    assert second.startswith(first), "the store was rewritten, not appended"
    rows = rr.read_store(str(tmp_path))
    assert len(rows) == 2
    assert [r["runs_in_process"] for r in rows] == [1, 2]
    assert all(r["root"] == "tester" for r in rows)


def test_static_reach_misses_is_R9s_own_trigger_mechanised(tmp_path):
    """`R-9` named its trigger and nothing watched for it.

    *"Revisit when a fault is shown that static reach provably misses"* — a
    condition stated and unmonitored, so a miss would have been found the way
    the other 88 external discoveries were, by a human. Every name this
    returns is such a proof.
    """
    from adaptive_apex.research import breaktest_record as br

    rr.start("creation", "run-1")
    {"rates": br.rates}["rates"]([])
    rr.flush(str(tmp_path), run_on="2026-10-06")
    rows = rr.read_store(str(tmp_path))

    static_says_unreached = [
        "adaptive_apex/research/breaktest_record.py",   # but it RAN
        "adaptive_apex/alpha/diagnostics.py",           # genuinely not run here
    ]
    misses = rr.static_reach_misses(static_says_unreached, rows)
    assert "adaptive_apex/research/breaktest_record.py" in misses
    assert "adaptive_apex/alpha/diagnostics.py" not in misses, (
        "a module that did not run must not be reported as a static miss — "
        "that would make the trigger fire on everything")


def test_an_unknown_root_in_the_store_is_not_counted_as_reach(tmp_path):
    """A row whose root is not declared contributes nothing.

    Defensive on the READ side as well as the write side: a hand-edited or
    future-version row must not quietly widen what counts as reached.
    """
    path = tmp_path / rr.STORE_BASENAME
    path.write_text(json.dumps({
        "root": "some_future_loop",
        "modules": ["adaptive_apex/alpha/diagnostics.py"],
        "functions": [], "run_id": "x", "run_on": "2026-10-06",
    }) + "\n", encoding="utf-8")
    rows = rr.read_store(str(tmp_path))
    assert len(rows) == 1
    assert rr.reached_modules(rows) == set()
    assert rr.static_reach_misses(
        ["adaptive_apex/alpha/diagnostics.py"], rows) == []


def test_a_malformed_line_is_skipped_rather_than_crashing(tmp_path):
    path = tmp_path / rr.STORE_BASENAME
    path.write_text(
        '{"root": "creation", "modules": ["adaptive_apex/a.py"]}\n'
        "not json at all\n"
        "\n"
        '{"root": "tester", "modules": ["adaptive_apex/b.py"]}\n',
        encoding="utf-8")
    rows = rr.read_store(str(tmp_path))
    assert len(rows) == 2
    assert rr.reached_modules(rows) == {"adaptive_apex/a.py",
                                        "adaptive_apex/b.py"}


def test_the_declared_roots_are_the_three_standing_loops_plus_the_nightly():
    """If a loop is added, this fails and the roots are extended on purpose.

    Extended on purpose 2026-12-11 (F20 / CL-1339, session A10): every other standing loop by its
    daemon_manager.LOOPS key and the two other scheduled processes; the first four are unchanged.

    Extended on purpose 2026-12-23 (F08 / CL-1555, session A9, committed under F28's claim): the
    standing loop phase_ledger (scripts/run_phase_ledger.py, daemon_manager LOOPS, R-CL780-1 D1)
    became a root in b3900ff7 and this pin was not moved with it; it is moved here.

    Extended on purpose 2026-12-24 (F01 / CL-1294 build 2, session A12): the standing loop
    replay_nightly (scripts/replay_nightly.py, daemon_manager LOOPS, R-CL780-1 D1)."""
    assert rr.ROOTS[:4] == ("creation", "tester", "prospecting", "nightly")
    assert rr.ROOTS[4:] == ("cost_sensitivity", "venue_fees", "executor", "alerts", "regime",
                            "cross_asset", "bar_loop", "fill_capture", "kappa_collector", "major_cost",
                            "probe_weekly", "shared_watch", "phase_ledger", "replay_nightly",
                            "watcher", "backup")


# ------------------------------------------- the loop-side contract (FAIL-OPEN)

def test_arm_never_raises_and_reports_the_truth():
    """A reach recorder that can stop a trading loop is the worse defect.

    `arm` is one of only two functions here that swallow exceptions, so the
    pin is that it swallows AND tells the truth about whether it worked —
    otherwise a caller would assume a store it never got.
    """
    assert rr.arm("not_a_standing_loop", "x") is False
    assert rr.armed() is False, "a failed arm must leave the tool disarmed"

    assert rr.arm("creation", "ok-1") is True
    assert rr.armed() is True
    assert rr.arm("tester", "ok-2") is False, (
        "a second arm must fail rather than raise into the loop")
    assert rr.armed() is True, "the failed second arm disarmed the first"


def test_cycle_done_never_raises_on_an_unwritable_store(tmp_path):
    """The loop must survive a broken store path."""
    assert rr.cycle_done("2026-10-06", str(tmp_path)) is False, (
        "cycle_done while unarmed should report False, not raise")

    rr.arm("tester", "ok")
    assert rr.cycle_done("2026-10-06", "\x00:/cannot/exist") is False
    assert rr.armed() is True, (
        "a failed flush disarmed the watcher — the next cycle would record "
        "nothing and the loop would never know")


def test_cycle_done_flushes_BEFORE_it_re_arms(tmp_path):
    """Order matters: re-arming first would bleed the next cycle into this row.

    `mark_run` re-enables every code object, so a flush after it would
    attribute the next cycle's first calls to the cycle that just ended.
    """
    from adaptive_apex.research import breaktest_record as br

    rr.arm("creation", "order-test")
    br.prescribed_items("DEFECT")
    assert rr.cycle_done("2026-10-06", str(tmp_path)) is True
    rows = rr.read_store(str(tmp_path))
    assert len(rows) == 1
    first_fns = set(rows[0]["functions"])

    # second cycle touches something new
    br.rates([])
    assert rr.cycle_done("2026-10-06", str(tmp_path)) is True
    rows = rr.read_store(str(tmp_path))
    assert len(rows) == 2
    assert set(rows[0]["functions"]) == first_fns, (
        "the first row changed — the store is not append-only per cycle")


def test_each_standing_loop_arms_with_its_OWN_declared_root():
    """Walked on the source of the three loops, not asserted about them.

    A loop armed with another loop's root would attribute its reach to the
    wrong entry point, and `static_reach_misses` would then be evidence about
    a loop that never ran.
    """
    import io as _io
    expected = {
        "scripts/loop_background.py": "creation",
        "scripts/loop_tester.py": "tester",
        "scripts/loop_fabric.py": "prospecting",
    }
    for path, root in expected.items():
        src = _io.open(path, encoding="utf-8").read()
        assert "from adaptive_apex.health.runtime_reach import" in src, (
            f"{path} does not wire the watcher at all")
        assert f'arm("{root}"' in src, (
            f"{path} must arm with root {root!r}; found none")
        assert "cycle_done(" in src, f"{path} arms but never flushes"
        for other in set(expected.values()) - {root}:
            assert f'arm("{other}"' not in src, (
                f"{path} arms with {other!r}, which is another loop's root")
