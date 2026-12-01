"""F232 / CL-874: the commit route starved under load; a landing TURN ends it.

The gap (research/R-CL874-commit-starvation.md): `tools/safe_commit.py`
planned against the line's head, checked for ~55-66 s, then landed by CAS. Any
peer landing inside the window refused it ("MOVED"), and the caller started
over. The fix holds a cross-session OS lock, the landing turn
(`adaptive_apex/governance/landing_turn.py`), from before the plan through the
CAS. It also shrinks the check so the turn is held for seconds.

PLANT (RED): two landers plan on one head and land, with no turn. The second
is refused MOVED, which is the fault itself on the route's own functions.
TWIN (GREEN): the same two landers, same path, each inside the turn. Both land.
"""
from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import commit_guard as CG
from adaptive_apex.governance import landing_turn as LT
from adaptive_apex.governance import safe_commit as SC
from tools import safe_commit as TSC

REPO = Path(__file__).resolve().parents[1]


def git(d, *a):
    return subprocess.run(["git", *a], cwd=d, capture_output=True, text=True,
                          encoding="utf-8", env=git_env.scrubbed(), check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    d = str(tmp_path / "r")
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
              ("config", "commit.gpgsign", "false")):
        git(d, *a)
    for n in ("a.md", "b.md"):
        Path(d, n).write_text(f"{n}\n", encoding="utf-8")
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "base")
    return d


def _blob(d, name, text):
    f = os.path.join(d, ".git", f"mine-{name}")
    Path(f).write_text(text, encoding="utf-8")
    return f


#: F232 / CL-991: the bound on any wait in these scenarios. Chosen a priori:
#: the turn's own bound (`LT.TURN_WAIT_S`), past which the route itself refuses.
#: It is a bound that FAILS LOUDLY, never an ordering: every order below is
#: made by an explicit signal, so the verdict does not depend on machine speed.
JOIN_S = LT.TURN_WAIT_S


def _two_landers(d, *, with_turn: bool):
    """Two landers on DISJOINT files, each planning, then 'checking', then
    landing. Returns {name: outcome}.

    Without the turn, both plan on one head (a barrier) and b lands only AFTER
    a has landed (an event, not a sleep: CL-991), so b is the one refused
    whatever the machine's speed. A lander that raised says so in its outcome,
    and one still running at the bound is named, not read as never landed."""
    claims = os.path.join(d, ".git", "claims.jsonl")
    Path(claims).touch()
    head = SC.rev(d, "HEAD")
    planned = threading.Barrier(2) if not with_turn else None
    a_done = threading.Event()
    out = {}

    def lander(name):
        def body():
            p = SC.plan(d, [name], blobs={name: _blob(d, name, f"{name}\nmine\n")},
                        base=SC.rev(d, "HEAD"), claims_ledger=claims, estate=False)
            if planned is not None:
                planned.wait(JOIN_S)        # both planned on the same head
                if name == "b.md":
                    a_done.wait(JOIN_S)     # the check window ends after a has landed
            elif name == "b.md":
                time.sleep(0.3)             # a check window inside the turn
            try:
                out[name] = SC.land(d, p, f"land {name}")
            except SC.Refused as exc:
                out[name] = f"REFUSED {exc}"
        try:
            if with_turn:
                with LT.turn(d, label=name, poll=0.02, say=lambda _l: None):
                    body()
            else:
                body()
        except BaseException as exc:        # a thread's error is otherwise silent
            out[name] = f"RAISED {exc!r}"
        finally:
            if name == "a.md":
                a_done.set()

    names = ("a.md", "b.md")
    ts = [threading.Thread(target=lander, args=(n,), daemon=True) for n in names]
    for t in ts:
        t.start()
    for t in ts:
        t.join(JOIN_S)
    running = [n for n, t in zip(names, ts) if t.is_alive()]
    assert not running, f"lander(s) {running} still running after {JOIN_S:.0f} s: {out}"
    return head, out


def test_plant_two_landers_without_the_turn_one_is_refused_moved(repo):
    """RED plant: the fault, on the route's own plan and land."""
    _head, out = _two_landers(repo, with_turn=False)
    refused = [n for n, v in out.items() if str(v).startswith("REFUSED")]
    assert refused == ["b.md"] and "MOVED" in out["b.md"], out


def test_twin_two_landers_inside_the_turn_both_land(repo):
    """GREEN twin: same landers, same path, each holding the turn."""
    head, out = _two_landers(repo, with_turn=True)
    assert not any(str(v).startswith("REFUSED") for v in out.values()), out
    log = git(repo, "log", "--format=%s", f"{head}..HEAD").splitlines()
    assert sorted(log) == ["land a.md", "land b.md"]
    assert git(repo, "show", "HEAD:a.md") == "a.md\nmine" and git(repo, "show", "HEAD:b.md") == "b.md\nmine"


def test_a_worktree_and_its_main_tree_share_one_turn(repo, tmp_path):
    wt = str(tmp_path / "wt")
    git(repo, "worktree", "add", "-q", "-b", "s/x", wt)
    try:
        assert LT.turn_dir(wt) == LT.turn_dir(repo)
        with LT.turn(repo, label="main", say=lambda _l: None):
            with pytest.raises(LT.TurnTimeout):
                with LT.turn(wt, label="wt", timeout=0.3, poll=0.05, say=lambda _l: None):
                    pass
    finally:
        git(repo, "worktree", "remove", "--force", wt)   # a scratch repo: no junctions


_HOLDER = r"""
import sys, time
sys.path.insert(0, sys.argv[1])
from adaptive_apex.governance import landing_turn as LT
with LT.turn(sys.argv[2], label="holder-proc"):
    print("HELD", flush=True)
    time.sleep(float(sys.argv[3]))
"""


def _hold_in_child(repo, seconds):
    p = subprocess.Popen([sys.executable, "-c", _HOLDER, str(REPO), repo, str(seconds)],
                         stdout=subprocess.PIPE, text=True, env=git_env.scrubbed())
    assert p.stdout.readline().strip() == "HELD"
    return p


def test_a_wait_past_the_bound_refuses_naming_the_holder(repo):
    p = _hold_in_child(repo, 30)
    try:
        lines = []
        with pytest.raises(LT.TurnTimeout) as e:
            with LT.turn(repo, label="me", timeout=1.0, poll=0.05, line_every=0.2, say=lines.append):
                pass
        assert f"pid {p.pid}" in str(e.value) and "holder-proc" in str(e.value)
        assert any("holder-proc" in ln for ln in lines)       # the waiter said who holds it
    finally:
        p.kill()
        p.wait()


def test_a_dead_holder_releases_the_turn(repo):
    p = _hold_in_child(repo, 60)
    p.kill()
    p.wait()
    with LT.turn(repo, label="after", timeout=5.0, poll=0.05, say=lambda _l: None) as waited:
        assert waited < 5.0


_HOLD_UNTIL_TOLD = r"""
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from adaptive_apex.governance import landing_turn as LT
with LT.turn(sys.argv[2], label="holder-proc"):
    print("HELD", flush=True)
    sys.stdin.readline()
    Path(sys.argv[3]).write_text("released", encoding="utf-8")
"""


def test_a_waiter_lands_after_the_holder_lets_go(repo):
    """F232 / CL-991: ordered by signals, not by a hold's length. The holder
    keeps the turn until TOLD; the waiter must report waiting on it, must not
    enter while it holds, and on entry must find the holder's release mark,
    written inside the holder's turn. Was `waited > 0.2` against a 1.0 s hold,
    which the waiter's own setup (a git call) could consume under load."""
    marker = Path(repo, ".git", "cl991-released")
    p = subprocess.Popen([sys.executable, "-c", _HOLD_UNTIL_TOLD, str(REPO), repo, str(marker)],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                         env=git_env.scrubbed())
    got, lines = {}, []
    contended = threading.Event()

    def say(line):
        lines.append(line)
        contended.set()

    def waiter():
        try:
            with LT.turn(repo, label="me", timeout=JOIN_S, poll=0.05, line_every=0.05,
                         say=say) as waited:
                got["waited"] = waited
                got["released_first"] = marker.exists()
        except BaseException as exc:
            got["raised"] = repr(exc)

    t = threading.Thread(target=waiter, daemon=True)
    try:
        assert p.stdout.readline().strip() == "HELD"
        t.start()
        assert contended.wait(JOIN_S), f"the waiter never reported waiting: {got}"
        assert not got, f"the waiter entered while the holder held the turn: {got}"
        assert any("holder-proc" in ln for ln in lines), lines     # it named the holder
        p.stdin.write("go\n")
        p.stdin.flush()
        t.join(JOIN_S)
        assert not t.is_alive(), f"the waiter is still waiting after {JOIN_S:.0f} s"
        assert got.get("released_first") is True and got.get("waited", 0) > 0, got
    finally:
        for s in (p.stdin, p.stdout):
            with contextlib.suppress(Exception):
                s.close()
        p.kill()
        p.wait()


def _tool(d, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = TSC.main(["--claims", os.path.join(d, ".git", "claims.jsonl"),
                         "--session", "s1", *args], repo=d)
    return code, buf.getvalue()


def test_the_route_takes_the_turn_for_a_landing_and_not_for_a_dry_run(repo, monkeypatch):
    taken = []
    real = LT.turn

    @contextlib.contextmanager
    def spy(r, **kw):
        taken.append(kw.get("label"))
        with real(r, **kw) as w:
            yield w

    monkeypatch.setattr(LT, "turn", spy)
    Path(repo, "a.md").write_text("a.md\nnew\n", encoding="utf-8")
    code, out = _tool(repo, "--repo", repo, "--dry-run", "a.md")
    assert code == 0, out
    assert taken == []
    code, out = _tool(repo, "--repo", repo, "-m", "x", "a.md")
    assert code == 0 and "COMMITTED" in out, out
    assert taken == ["s1 safe_commit"]


def test_the_route_refuses_when_the_turn_is_not_free(repo, monkeypatch):
    monkeypatch.setattr(LT, "TURN_WAIT_S", 0.5)
    monkeypatch.setattr(LT, "POLL_S", 0.05)
    p = _hold_in_child(repo, 30)
    try:
        Path(repo, "a.md").write_text("a.md\nnew\n", encoding="utf-8")
        code, out = _tool(repo, "--repo", repo, "-m", "x", "a.md")
        assert code == 1 and "landing turn was not free" in out and "Nothing committed." in out, out
        assert git(repo, "log", "--format=%s", "-1") == "base"
    finally:
        p.kill()
        p.wait()


def test_a_cas_failure_inside_the_turn_names_an_outside_mover(repo, monkeypatch):
    real_land = SC.land

    def land_after_outside_commit(r, p, message, session=None):
        # a mover OUTSIDE the route: a plain commit while the route holds the turn
        Path(r, "b.md").write_text("b.md\noutside\n", encoding="utf-8")
        git(r, "commit", "-q", "-am", "outside")
        return real_land(r, p, message, session=session)

    monkeypatch.setattr(SC, "land", land_after_outside_commit)
    Path(repo, "a.md").write_text("a.md\nnew\n", encoding="utf-8")
    code, out = _tool(repo, "--repo", repo, "-m", "x", "a.md")
    assert code == 1 and "MOVED" in out and "OUTSIDE the route" in out, out


# ------------------------------------------------------- the shrink --

def test_per_file_census_equals_whole_tree_census_on_a_planted_finding(tmp_path, monkeypatch):
    """The shrunk census still refuses a NEW finding in the commit's own file
    and still inherits one HEAD carries elsewhere (CL-275's rule)."""
    head = SC.rev(str(REPO), "HEAD")
    bad = ('import sys, json\n"""writes artifacts/x.json"""\n'
           'open("artifacts/x.json", "w").write(json.dumps({}))\n')
    path = "scripts/cl874_planted_writer.py"
    refusals = CG.census_regressions(str(REPO), head, {path: bad})
    assert any(r.startswith(path) and "a NEW" in r for r in refusals), refusals
    assert CG.census_regressions(str(REPO), head, {path: "x = 1\n"}) == []


def test_lost_lines_trimmed_still_finds_a_revert_and_ignores_the_shared_head():
    base = "\n".join(f"line {i}" for i in range(2000))
    head = base + "\npeer added this\n"
    new = base + "\nmine\n"                      # built on the old base: drops the peer line
    assert SC.lost_lines(base, head, new) == ["peer added this"]
    assert SC.lost_lines(base, head, head + "mine\n") == []


def test_plan_count_uses_the_trimmed_align():
    h = [f"l{i}" for i in range(50000)]
    n = h + ["added"]
    t0 = time.perf_counter()
    _eq, removed, added = SC.align(h, n)
    assert (removed, added) == (0, 1) and time.perf_counter() - t0 < 5.0
