"""F145 / CL-593: no test can start a real `claude -p`.

On 2026-11-09 five tests (three in tests/test_alerts.py, two in
tests/test_cl540_daemon_pages.py) and two gates (scripts/mc_alerts.py,
scripts/mc_f129_activity_feed.py) ran `loop_alerts.cycle` on a fresh estate with
the ask tier's live plants at their default, ON: 44 real runs a pass, counted by
an in-process probe. A `claude.cmd` shim first on PATH caught none of them.

Every count here is IN-PROCESS: `subprocess.run` is replaced by a probe that
records each claude argv and returns a fake result, so a regression is SEEN
here and spends nothing. A shim log is not evidence (research note section 1).
"""
import ast
import inspect
import os
import subprocess

import pytest

from adaptive_apex.alerts import ask
from adaptive_apex.alerts import outbox as ob
from adaptive_apex.alerts import rulings
from adaptive_apex.alerts import rules as R
from scripts import loop_alerts as LA

DAY = "2026-11-09"
NOW = 1794200000.0


class _Sender:
    chat_id = "1"

    def __init__(self):
        self.sent = []

    def send(self, text, silent=False, buttons=None):
        self.sent.append(text)
        return {"ok": True, "message_id": len(self.sent)}


@pytest.fixture
def probe(monkeypatch):
    """Every claude argv that reaches `subprocess.run`, answered with a fake
    run; anything else runs for real."""
    calls = []
    real = subprocess.run

    def fake(argv, *a, **k):
        if ask.is_claude_argv(argv):
            calls.append(list(argv))

            class _R:
                stdout = '{"result": "x", "total_cost_usd": 0, "num_turns": 1}'
                stderr = ""
                returncode = 1
            return _R()
        return real(argv, *a, **k)
    monkeypatch.setattr(subprocess, "run", fake)
    monkeypatch.setattr(ask, "run_env", lambda root: ({}, "none"))   # never read the live env file
    monkeypatch.delenv("AMOS_ALLOW_LIVE_CLAUDE", raising=False)   # literal: the plants also run on unfixed code
    return calls


@pytest.fixture
def root(tmp_path):
    r = str(tmp_path)
    R._DOWN_SINCE.pop(os.path.abspath(r), None)
    return r


def _cycle(root, **kw):
    """The five tests' shape: configured, a fresh estate, the plant flags left out."""
    return LA.cycle(root, now=NOW, day=DAY, hour=12, sender=_Sender(), configured=True,
                    sleep=lambda s: None, secrets=[], poll=False, liveness={"tester": True}, **kw)


# ------------------------------------------------------------------ plants ----

def test_plant_a_test_that_forgets_the_flag_spends_nothing(root, probe):
    assert not ob.read(root)                       # fresh: the weekly sweep is due
    s = _cycle(root)
    assert s["plant_sweep"]["live"] is False
    assert probe == []


def test_plant_an_explicit_live_sweep_inside_a_test_starts_nothing(root, probe):
    s = _cycle(root, allow_live_plants=True)
    assert probe == [], f"{len(probe)} real claude run(s) started inside a test"
    assert "plant_sweep" in s


def test_plant_the_ask_tiers_default_runner_refuses_inside_a_test(root, probe):
    res = ask.run_ask(root, "which daemons are down?", now=NOW, day=DAY, preruns=False)
    assert probe == []
    assert res.error == "LiveClaudeRefused"


def test_plant_the_rulings_brief_default_runner_refuses_inside_a_test(root, probe):
    it = rulings.Item(id="CL-1", source="fault_log", title="t", waits_on="w")
    assert rulings.plain_briefs([it], root=root) == {}
    assert probe == []


# ------------------------------------------------------------------- twins ----

def test_twin_the_probe_sees_a_run_the_opt_in_lets_through(probe, monkeypatch):
    """Without this, an empty probe could mean a blind probe."""
    monkeypatch.setenv(ask.ALLOW_LIVE_CLAUDE_ENV, "1")
    ask.guarded_run([ask.claude_exe(), "-p", "q"], capture_output=True, text=True)
    assert len(probe) == 1


def test_twin_an_injected_runner_is_never_refused(root, probe):
    seen = []

    def runner(argv, **kw):
        seen.append(argv)

        class _R:
            stdout = '{"result": "ok", "total_cost_usd": 0.1, "num_turns": 1}'
            stderr = ""
            returncode = 0
        return _R()
    res = ask.run_ask(root, "q", now=NOW, day=DAY, preruns=False, runner=runner)
    assert len(seen) == 1 and res.error is None and probe == []


def test_twin_a_non_claude_argv_passes_through(probe):
    r = ask.guarded_run(["git", "--version"], capture_output=True, text=True)
    assert r.returncode == 0 and probe == []


# ------------------------------------------------------------ the decision ----

def test_the_refusal_reads_presence_and_the_opt_in():
    assert ask.live_claude_refusal({"PYTEST_CURRENT_TEST": ""})            # presence, not contents
    assert ask.live_claude_refusal({ask.REFUSE_LIVE_CLAUDE_ENV: "1"})
    assert ask.live_claude_refusal({}) is None
    assert ask.live_claude_refusal({"PYTEST_CURRENT_TEST": "x", ask.ALLOW_LIVE_CLAUDE_ENV: "1"}) is None
    assert ask.live_claude_refusal({"PYTEST_CURRENT_TEST": "x", ask.ALLOW_LIVE_CLAUDE_ENV: "yes"})


def test_the_cycle_defaults_to_no_live_plants_and_only_the_daemon_opts_in():
    assert inspect.signature(LA.cycle).parameters["allow_live_plants"].default is False
    tree = ast.parse(inspect.getsource(LA.main))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) == "cycle"]
    assert len(calls) == 1
    kws = {k.arg: k.value for k in calls[0].keywords}
    assert isinstance(kws.get("allow_live_plants"), ast.Constant) and kws["allow_live_plants"].value is True


def test_every_spawn_site_defaults_to_the_one_door():
    assert inspect.signature(ask.run_ask).parameters["runner"].default is ask.guarded_run
    assert inspect.signature(ask.AskWorker.__init__).parameters["runner"].default is ask.guarded_run
    assert "A.guarded_run" in inspect.getsource(rulings.plain_briefs)
    from adaptive_apex.alerts import ask_plants
    src = inspect.getsource(ask_plants._live)
    assert "ask.guarded_run(" in src and "subprocess.run(" not in src
