"""CL-123 — the regime loops' lifecycle.

The fault was that neither loop had ever been under the daemon manager, so
nothing ran them, nothing restarted them, and nothing alarmed: they were
silent 36 and 42 days with no signal of any kind. These tests pin the
mechanism that closes that, and the three honesty changes that stop the
registration becoming a green light over a dead input.

Research: `research/R-CL123-regime-loop-lifecycle.md`. Gate:
`scripts/mc_cl123_regime_loops.py`.
"""
from __future__ import annotations

import json
import pathlib
import sys
from datetime import date

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
for p in (str(REPO), str(REPO / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

import scripts.daemon_manager as dm  # noqa: E402
from adaptive_apex.alerts import rules  # noqa: E402

LOOP_NAMES = ("regime", "cross_asset")


def _cross():
    import cross_asset_loop  # noqa: PLC0415
    return cross_asset_loop


def _regime():
    import regime_loop  # noqa: PLC0415
    return regime_loop


# ── the registration, which IS the alarm path ───────────────────────────────

@pytest.mark.parametrize("name", LOOP_NAMES)
def test_the_loop_is_in_the_one_table(name):
    """`LOOPS` is the single table the lifecycle and the alarm both read.
    Before CL-123 neither name had EVER appeared in this file."""
    assert name in dm.LOOPS, (
        f"{name} is not in daemon_manager.LOOPS, so nothing starts it, "
        "nothing restarts it, and loop_alerts.daemon_liveness cannot see it")
    argv, log = dm.LOOPS[name]
    assert argv and argv[0].startswith("scripts/")
    assert (REPO / argv[0]).exists(), f"{argv[0]} does not exist"
    assert log and log.startswith("data/"), (
        "a loop's log belongs under data/, not artifacts/ — artifacts/ is "
        "outside every liveness census in the estate")


@pytest.mark.parametrize("name,script", [("regime", "regime_loop"),
                                         ("cross_asset", "cross_asset_loop")])
def test_the_ghost_walker_can_see_a_stale_copy(name, script):
    """A loop whose script is absent from `_unmanaged`'s pattern is a ghost
    `clear_unmanaged` cannot clear — the defect recorded beside that regex
    for loop_executor.py in 2026-09."""
    src = (REPO / "scripts" / "daemon_manager.py").read_text(encoding="utf-8")
    assert f"{script}\\\\.py" in src, (
        f"{script}.py is not in the _unmanaged pattern; a stale copy would "
        "run invisibly beside the managed one")


@pytest.mark.parametrize("name", LOOP_NAMES)
def test_a_dead_loop_raises_a_p0_and_a_live_one_raises_nothing(name):
    """The whole alarm path, on the real rules module. `daemon_liveness`
    iterates `dm.LOOPS`, so registration is what makes this reachable."""
    alive = {n: True for n in dm.LOOPS if n != "alerts"}
    quiet, _ = rules.daemons_down(alive)
    assert f"daemon:{name}" not in {c.key for c in quiet}

    down, _ = rules.daemons_down(dict(alive, **{name: False}))
    hit = [c for c in down if c.key == f"daemon:{name}"]
    assert hit, f"a dead {name} loop raises no candidate"
    assert hit[0].tier == rules.P0, (
        f"a dead {name} loop must be P0; got {hit[0].tier}")


def test_liveness_not_supplied_is_a_diagnostic_not_a_pass():
    """R4 clause (b): silence is not an explanation. A caller that supplies
    no liveness must not read as 'all daemons fine'."""
    cands, diags = rules.daemons_down(None)
    assert cands == [] and diags, (
        "no liveness supplied must produce a stated diagnostic")


# ── restart safety ──────────────────────────────────────────────────────────

def test_recorded_bars_reads_the_bars_already_on_the_log(tmp_path):
    L = _cross()
    log = tmp_path / "calls.jsonl"
    log.write_text(
        "\n".join(json.dumps(r) for r in [
            {"as_of_bar": "2026-08-18", "declared_regime": "RISK_ON_TREND"},
            {"as_of_bar": "2026-08-19", "declared_regime": "RISK_ON_TREND"},
            {"phase": L.PANEL_STALLED, "panel_newest_bar": "2026-08-19"},
            "not json at all",
        ]) + "\n", encoding="utf-8")
    bars = L.recorded_bars(log)
    assert bars == {"2026-08-18", "2026-08-19"}, (
        "a stall row carries no as_of_bar and a malformed line must be "
        "skipped rather than ending the recorder")


def test_recorded_bars_is_empty_for_a_log_that_does_not_exist(tmp_path):
    L = _cross()
    assert L.recorded_bars(tmp_path / "nothing.jsonl") == set()


def test_a_second_sweep_through_the_guard_appends_nothing(tmp_path):
    """The manager restarts a loop on any change to code it imports, so an
    appending sweep duplicated 1,696 rows per restart."""
    L = _cross()
    log = tmp_path / "calls.jsonl"
    sweep = [{"as_of_bar": f"2026-07-{i:02d}", "declared_regime": "A"}
             for i in range(1, 31)]
    counts = []
    for _ in range(3):
        already = L.recorded_bars(log)
        wrote = 0
        with log.open("a", encoding="utf-8") as fh:
            for rec in sweep:
                if rec["as_of_bar"] in already:
                    continue
                fh.write(json.dumps(rec) + "\n")
                wrote += 1
        counts.append(wrote)
    assert counts == [30, 0, 0]
    assert sum(1 for _ in log.open(encoding="utf-8")) == 30


# ── the dead input, declared ────────────────────────────────────────────────

@pytest.mark.parametrize("sweep_len,already,written,expect", [
    (1696, 1696, 0, True),    # the live state: everything already recorded
    (1696, 0, 0, False),      # a cold start is not a stall
    (1696, 1696, 7, False),   # the panel advanced
    (0, 3, 0, False),         # no sweep at all
])
def test_the_stall_trigger_fires_only_on_a_real_stall(
        sweep_len, already, written, expect):
    """**THE ONE THE REAL RUN FOUND.** The first trigger asked whether the
    panel's own newest bar was on the log, which can never be true: the
    sweep walks `range(cut + WINDOW, len(panel))` over `panel[j - WINDOW:j]`,
    so its last window ends at `panel[len(panel) - 2]`. The loop ran, the
    restart guard worked, and no stall row was ever written."""
    assert _cross().panel_has_stalled(
        sweep_len=sweep_len, already=already, written=written) is expect


def test_the_panel_ends_one_bar_ahead_of_any_call_the_sweep_can_emit():
    """The off-by-one is a property of the sweep, so the row records BOTH
    bars rather than conflating them. Measured against the live panel.

    F33 (2026-10-08): the loop reads the produced `PANEL-I1` panel now, not
    the retired CSV, so the rows come through `load_panel` — or, where the
    live panel has not been produced in this tree, the frozen history the
    producer extends. The property is the sweep's, so it holds of either."""
    L = _cross()
    if L.PANEL.exists():
        rows = L.load_panel()
    else:
        from adaptive_apex.runtime import cross_asset_panel as CP
        rows = [dict(r, ts=d) for d, r in sorted(CP.frozen_history().items())]
    panel_max = max(r["ts"] for r in rows)
    newest_window_end = rows[len(rows) - 2]["ts"]
    assert newest_window_end < panel_max, (
        "the sweep's last window must end short of the panel's last bar; if "
        "this ever stops being true the stall trigger's reasoning changes")


def test_the_stall_row_names_its_bar_and_its_reason():
    L = _cross()
    row = L.panel_stall_row(newest_bar="2026-08-20",
                            newest_call_bar="2026-08-19",
                            recorded_at="2026-10-07T00:00:00+00:00",
                            panel_rows=4989)
    assert row["newest_call_bar"] == "2026-08-19", (
        "the row must carry the newest bar a CALL can be emitted for as well "
        "as the panel's own last bar — they differ by one, always")
    assert row["phase"] == L.PANEL_STALLED == "panel-stalled"
    assert row["panel_newest_bar"] == "2026-08-20"
    assert row["panel_rows"] == 4989
    assert row["recorded_at"] == "2026-10-07T00:00:00+00:00"
    # F33 (2026-10-08): the panel HAS a producer now, so the reason a stall
    # row gives is what that producer reported, not that it is absent.
    assert "producer" in row["note"], (
        "the row must say WHY no call can be emitted, not merely that none was")


def test_the_stall_row_is_not_keyed_like_a_call():
    """**THE ONE THE GATE FOUND.** A diagnostic keyed by `as_of_bar` would
    shadow the real call for that bar, so the mechanism built to make a
    silence visible would have created a new one."""
    L = _cross()
    row = L.panel_stall_row(newest_bar="2026-08-20",
                            recorded_at="2026-10-07T00:00:00+00:00",
                            panel_rows=10)
    assert "as_of_bar" not in row


def test_a_stall_row_does_not_cost_the_forward_score_a_bar():
    L = _cross()
    from adaptive_apex.runtime import regime_exit as RX
    rec = {"fragility": {"p_exit_within_5": 0.3, "basis": "MODEL"},
           "forecast_5": {"candidate": {"A": 0.8, "B": 0.2},
                          "climatology": {"A": 0.7, "B": 0.3}}}
    n = RX.HORIZON_BARS + 15
    calls = [{"as_of_bar": f"2026-06-{i:02d}",
              "declared_regime": "A" if i % 4 else "B", **rec}
             for i in range(1, n + 1)]
    base = L.score_recorded_calls(calls)["n_scored"]
    assert base > 0

    stall = L.panel_stall_row(newest_bar=calls[0]["as_of_bar"],
                              recorded_at="2026-10-07T00:00:00+00:00",
                              panel_rows=n)
    assert L.score_recorded_calls(calls + [stall])["n_scored"] == base

    # and the defect it guards against, stated as the contrast
    bad = dict(stall, as_of_bar=calls[0]["as_of_bar"])
    assert L.score_recorded_calls(calls + [bad])["n_scored"] < base


# ── one row per call, and the stitch ────────────────────────────────────────

@pytest.mark.parametrize("polls,changed,rolled,expect", [
    (1, False, False, True),    # the opening call
    (2, False, False, False),   # the same answer restated
    (9, True, False, True),     # a label change
    (9, False, True, True),     # a new bar is a new information set
    (9, True, True, True),
])
def test_should_record_writes_a_row_only_for_a_distinct_call(
        polls, changed, rolled, expect):
    assert _regime().should_record(
        polls=polls, changed=changed, rolled=rolled) is expect


def test_a_day_of_unchanged_polls_is_one_row_not_many():
    RL = _regime()
    rows = sum(1 for i in range(1, 1441)
               if RL.should_record(polls=i, changed=False, rolled=False))
    assert rows == 1, (
        "a poll a minute over an unchanged label wrote 1,440 rows per "
        "instrument per day — 52.4 MB for six days of running")


@pytest.mark.parametrize("bar,expect", [("2026-08-25", 43),
                                        ("2026-08-20", 48),
                                        ("2026-10-07", 0)])
def test_seed_gap_days_is_the_size_of_the_stitch(bar, expect):
    """MEASURED 2026-10-07: the price cache's newest bars ran 2026-08-20
    (BTC-USD, SPY, UUP) to 2026-08-25 (ETH-USD, XRP-USD)."""
    assert _regime().seed_gap_days(bar, date(2026, 10, 7)) == expect


def test_seed_gap_days_reads_no_clock_and_does_not_clamp():
    """The date is THREADED IN — determinism — and a seed bar dated after
    the day asked about is returned negative rather than hidden."""
    RL = _regime()
    assert RL.seed_gap_days("2026-10-10", date(2026, 10, 7)) == -3
    src = (REPO / "scripts" / "regime_loop.py").read_text(encoding="utf-8")
    body = src.split("def seed_gap_days(")[1].split("\ndef ")[0]
    assert "now(" not in body and "today(" not in body


# ── the scripts stay importable and keep their seams ───────────────────────

def test_both_loops_import_without_running():
    """`_watched` derives each loop's import closure, and the gate imports
    them as modules; a side effect at import would run a loop on a code read."""
    assert callable(_regime().main) and callable(_cross().main)
    for f in ("regime_loop.py", "cross_asset_loop.py"):
        src = (REPO / "scripts" / f).read_text(encoding="utf-8")
        assert 'if __name__ == "__main__":' in src, f"{f} has no main guard"


# ── CL-131: the live stores moved under data/, census NOT widened ───────────
#
# Ruled by Hussain in session 2026-10-07 ("adopt it"; ledger addendum 633).
# The quoted block he adopted: the nightly freshness check looks in one folder
# only, the two market-mood logs were in another, so when one stopped for six
# weeks nobody noticed — move the logs into the folder already watched, rather
# than point the check at a folder of nearly 3,000 one-off files and cry wolf
# nightly.

@pytest.mark.parametrize("mod,name", [("regime", "regime_loop_calls.jsonl"),
                                      ("cross", "cross_asset_regime_calls.jsonl")])
def test_the_live_call_store_is_under_data_where_the_census_looks(mod, name):
    L = _regime() if mod == "regime" else _cross()
    rel = L.LOG.relative_to(REPO).as_posix()
    assert rel == f"data/loop_state/{name}", rel
    assert "artifacts/" not in rel, (
        "a store under artifacts/ is outside store_liveness's census, which "
        "is how CL-123's 42-day silence went unseen")


@pytest.mark.parametrize("name", ["regime_loop_calls.jsonl",
                                  "cross_asset_regime_calls.jsonl"])
def test_the_census_actually_sees_the_moved_store(name):
    """Not that the path LOOKS right — that the real census returns it.
    A name match is not a reference; this calls `stores()` and reads it."""
    from adaptive_apex.health import store_liveness as SL
    stores = SL.stores(str(REPO))
    key = f"store:data/loop_state/{name}"
    assert key in stores, (
        f"{name} is not in the derived census; moving it bought nothing")
    assert key not in SL._wired(str(REPO)), (
        "if a component already wires it, store_liveness skips it and the "
        "freshness question belongs to that component instead")


def test_the_census_was_not_widened_to_artifacts():
    """The HALF OF THE RULING THAT IS A REFUSAL, and it needs its own pin.

    Widening the census was the alternative he was given and DECLINED: it
    would watch nearly 3,000 one-off files and cry wolf nightly. A later
    session reading only the first half of the ruling could "finish the job"
    by pointing `stores()` at `artifacts/` and undo the decision, so the
    refusal is asserted as positively as the move.
    """
    from adaptive_apex.health import store_liveness as SL
    stores = SL.stores(str(REPO))
    leaked = sorted(k for k in stores if "artifacts" in k)
    assert not leaked, (
        f"the census now reaches artifacts/: {leaked[:5]}. Hussain declined "
        "widening it (addendum 633) — the stores move to data/, the census "
        "stays where it is.")


def test_the_frozen_originals_are_still_there_and_are_not_the_live_path():
    """Append-only: the ruling leaves the old files in place, neither deleted
    nor rewritten. Their content was copied to the new path byte-identical,
    so the record MOVED rather than restarting — which is what keeps the
    forward score continuous across the move."""
    for mod, name in (("regime", "regime_loop_calls.jsonl"),
                      ("cross", "cross_asset_regime_calls.jsonl")):
        frozen = REPO / "artifacts" / name
        if not frozen.exists():                        # pragma: no cover
            pytest.skip(f"{name}'s frozen original is not in this tree")
        live = (_regime() if mod == "regime" else _cross()).LOG
        assert frozen.resolve() != live.resolve(), (
            f"{name}'s frozen original must not BE the live store")
        assert frozen.stat().st_size > 0


@pytest.mark.parametrize("name", ["regime_loop_calls.jsonl",
                                  "cross_asset_regime_calls.jsonl"])
def test_the_moved_store_stays_out_of_git(name):
    """52 MB that grows every 60 seconds, by the same reasoning that kept the
    artifacts copies out. The ruling says gitignored there too."""
    gi = (REPO / ".gitignore").read_text(encoding="utf-8")
    assert f"data/loop_state/{name}" in gi, (
        f"data/loop_state/{name} is not gitignored; moving the store must not "
        "put a moving 52 MB file under version control")
