"""CL-265 and CL-270, as ruled by Hussain 2026-10-15 (ledger addendum 728).

CL-265 (F): a missing or unreadable ask rung is REBUILT by replaying the ratchet over the recorded
sweeps, and reads COMMANDS while a ledger is below its high-water mark until the owner restores or
accepts. CL-270 (P2): a stand-down caused by plants lifts by itself after a full 28-day window with no
GREEN plant; one caused by ratings does not (the ruling's stated limit).

Each mechanism has a PLANT (the fault, which HEAD's code gets wrong) and a TWIN (the same act without
the fault). The repositories are real git trees: the floor lives under git's common directory.
Gate: `scripts/mc_cl265_cl270_rung.py`. Break test: `artifacts/breaktest_cl265_cl270_2026-10-15/`.
"""
from __future__ import annotations

import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.alerts import ask  # noqa: E402
from adaptive_apex.governance import store_floor as SF  # noqa: E402

DAY = 86400.0
T0 = 1_790_000_000.0


@pytest.fixture
def root(tmp_path):
    d = tmp_path / "estate"
    d.mkdir()
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"), ("config", "user.name", "t")):
        subprocess.run(["git", "-C", str(d), *a], check=True, capture_output=True, env=git_env.scrubbed())
    return str(d)


def sweep(root, t, greens=0, n=4):
    """What `loop_alerts.run_plant_sweep` does, without the plants' own code: record, then step."""
    for i in range(n):
        ask.record_plant(root, f"p{i}", "GREEN" if i < greens else "RED", "", now=t, day="d")
    rec = ask.read_rung(root)
    if rec.get("derived") == "floor":
        return rec["rung"]
    cur = rec["rung"]
    rung, why, cause = ask.step_rung(ask.asks(root), ask.plant_rows(root), now=t, current=cur,
                                     cause=ask.cause_of(rec))
    if rung != cur or rec.get("derived") in ("replay", "initial"):
        ask.write_rung(root, rung, why, now=t, cause=cause)
    return rung


def stood_down(root):
    sweep(root, T0)
    sweep(root, T0 + 7 * DAY, greens=1)          # a GREEN at this sweep counts from the next one
    assert sweep(root, T0 + 14 * DAY) == "COMMANDS"
    return T0 + 14 * DAY


def rung_path(root):
    return Path(root) / "data" / "alerts" / "ask_rung.json"


# ------------------------------------------------------------------ CL-270 (P2)
def test_a_plant_stand_down_lifts_after_a_clean_window(root):
    t = stood_down(root)
    # PLANT: as built, COMMANDS was absorbing; the GREEN leaves the window 28 days after its sweep
    states = [sweep(root, t + k * 7 * DAY) for k in range(1, 5)]
    assert states[:2] == ["COMMANDS", "COMMANDS"]
    assert "ASK" in states
    assert ask.compute_rung([], ask.plant_rows(root), now=t + 28 * DAY, current="COMMANDS")[0] == "COMMANDS"


def test_a_green_inside_the_window_keeps_the_tier_down(root):
    t = stood_down(root)
    # TWIN: a fresh GREEN every three weeks keeps a GREEN inside every window
    for k in range(1, 9):
        assert sweep(root, t + k * 7 * DAY, greens=1 if k % 3 == 0 else 0) == "COMMANDS"


def test_a_rating_stand_down_does_not_lift(root):
    # the ruling's stated limit: a stand-down caused by ratings stays down under P2
    for i in range(12):
        ask.rate(root, f"a{i}", False, now=T0 + i, day="d")
    sweep(root, T0 + DAY)
    assert sweep(root, T0 + 8 * DAY) == "COMMANDS"
    assert ask.cause_of(ask.read_rung(root)) == "ratings"
    for k in range(2, 12):
        assert sweep(root, T0 + k * 7 * DAY) == "COMMANDS"


def test_a_record_written_before_the_ruling_is_read_as_plant_caused():
    old = {"rung": "COMMANDS", "reason": "plant(s) GREEN in the window: dialogue.buried — the tier stands "
           "down until a full clean window", "at": 1.0}
    assert ask.cause_of(old) == "plants"
    assert ask.cause_of({"rung": "COMMANDS", "reason": "thumbs-down share 0.60 on 12 rated asks"}) == "ratings"
    assert ask.cause_of({"rung": "ASK", "reason": "x"}) is None


# ------------------------------------------------------------------ CL-265 (F)
def test_a_deleted_rung_during_a_stand_down_is_rebuilt_closed(root):
    stood_down(root)
    rung_path(root).unlink()
    # PLANT: as built a missing file read ASK
    r = ask.read_rung(root)
    assert r["rung"] == "COMMANDS" and r["derived"] == "replay" and r["cause"] == "plants"


def test_a_deleted_rung_during_ask_is_rebuilt_open(root):
    sweep(root, T0)
    sweep(root, T0 + 7 * DAY)
    rung_path(root).unlink()
    # TWIN: a tier that was open is rebuilt open, not flat-closed (absorbing)
    r = ask.read_rung(root)
    assert r["rung"] == "ASK" and r["derived"] == "replay"


def test_an_unreadable_rung_is_rebuilt_never_read_open(root):
    stood_down(root)
    for body in ("{not json", "[]", json.dumps({"rung": "MAYBE"}), ""):
        rung_path(root).write_text(body, encoding="utf-8")
        assert ask.read_rung(root)["rung"] == "COMMANDS", body


def test_everything_deleted_reads_closed_until_the_owner_accepts(root):
    stood_down(root)
    for rel in ("ask_rung.json", "ask_plants.jsonl"):
        (Path(root) / "data" / "alerts" / rel).unlink()
    # PLANT: the stash --all / clean -x case; a replay of nothing would read the initial ASK
    r = ask.read_rung(root)
    assert r["rung"] == "COMMANDS" and r["derived"] == "floor" and "accept" in r["reason"]
    # the owner's act lifts the floor; the replay of what is left then decides
    SF.Floors(root).accept("data/alerts/ask_plants.jsonl", "lost to a clean -x, accepted", "2026-10-15")
    assert ask.read_rung(root)["derived"] == "initial"


def test_a_fresh_install_reads_the_ruled_initial_ask(root):
    # TWIN: no ledger ever existed, so there is no high-water mark to be below
    r = ask.read_rung(root)
    assert r["rung"] == "ASK" and r["derived"] == "initial"


def test_a_rewound_ledger_with_the_rung_lost_reads_closed(root):
    t = stood_down(root)
    sweep(root, t + 7 * DAY)
    p = Path(root) / "data" / "alerts" / "ask_plants.jsonl"
    lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
    p.write_text("".join(lines[:4]), encoding="utf-8")            # back to the first sweep only
    rung_path(root).unlink()
    assert ask.read_rung(root)["derived"] == "floor"


def test_a_rewound_ledger_with_the_rung_intact_keeps_the_file(root):
    # TWIN of the above, and the ruling's scope: the file governs while it is readable
    stood_down(root)
    p = Path(root) / "data" / "alerts" / "ask_plants.jsonl"
    p.write_text(p.read_text(encoding="utf-8").splitlines(keepends=True)[0], encoding="utf-8")
    assert ask.read_rung(root)["rung"] == "COMMANDS" and "derived" not in ask.read_rung(root)


def test_an_unreadable_floor_reads_closed(root, monkeypatch):
    stood_down(root)
    rung_path(root).unlink()

    def broken(*a, **k):
        raise OSError("planted")
    monkeypatch.setattr(SF.Floors, "observe", broken)
    r = ask.read_rung(root)
    assert r["rung"] == "COMMANDS" and r["derived"] == "floor" and "could not be read" in r["reason"]


def test_the_sweep_holds_while_the_floor_is_closed(root, monkeypatch):
    import loop_alerts
    stood_down(root)
    (Path(root) / "data" / "alerts" / "ask_rung.json").unlink()
    (Path(root) / "data" / "alerts" / "ask_plants.jsonl").unlink()
    monkeypatch.setattr(loop_alerts.ask_plants, "sweep", lambda r, now, day, live: {})
    out = loop_alerts.run_plant_sweep(root, now=T0 + 30 * DAY, day="d", allow_live=False)
    assert out["rung"] == "COMMANDS" and out.get("held") and not rung_path(root).exists()


def test_the_replay_equals_the_live_loop_on_random_histories(root, tmp_path):
    # R0 of the break test, as a property: the rung file is derived from the two ledgers
    rng = random.Random(265)
    for k in range(40):
        t = T0 + k * 7 * DAY
        for _ in range(rng.randint(0, 3)):
            ask.rate(root, "a", rng.random() < 0.6, now=t - rng.uniform(0, 6 * DAY), day="d")
        live = sweep(root, t, greens=1 if rng.random() < 0.15 else 0)
        assert ask.replay_rung(ask.asks(root), ask.plant_rows(root))[0] == live, k
