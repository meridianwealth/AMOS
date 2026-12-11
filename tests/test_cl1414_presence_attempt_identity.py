"""F333 / CL-1414: a presence record shows WHEN each attempt happened and
WHICH trial it was.

The fault (vault `05-build/open-items.md`, CL-1414; research
`research/R-CL1414-presence-attempt-identity.md`): the tier-1 recut stamped
every record with the recut's own date as both first and last attempt date,
and cited one cell-level pool string however many attempts it counted
(`presence_seeding.py`, `first_attempt_on=recut_on, last_attempt_on=recut_on`;
`trial_ids=(f"kc4-pool:cells {instrument}|{family} (already counted at
occurrence)",)`). The source rows have carried `t`, `run_id`, `seq`,
`data_as_of` and, on judged cells, `strategy_id` since F09 / CL-69
(2026-10-13); the recut read none of them, and the loop's screen and pilot
marks never wrote the screen's own KC4 trial id although it was in scope.

PLANTS are RED on the unchanged code; TWINS hold before and after.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from adaptive_apex.prospecting import presence as pr
from adaptive_apex.prospecting.presence_seeding import (
    classify,
    recut_from_bg_progress,
    writer_outcome_prefixes,
)

REPO = Path(__file__).resolve().parents[1]


def _ledger(tmp_path, rows):
    p = tmp_path / "bg_progress.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return p


def _stamped(cell, outcome, t, seq, **extra):
    return {"cell": cell, "outcome": outcome, "t": t,
            "run_id": "bg-20261014T000000Z-1", "seq": seq, **extra}


# ---------------------------------------------------------------- plants

def test_plant_attempt_dates_come_from_the_attempts_not_the_recut(tmp_path):
    p = _ledger(tmp_path, [
        _stamped("AMD.US|trend", "screen: absent", "2026-10-14T09:00:00.000Z", 1,
                 trial_id="SCREEN-AMD.US-TREND-2026-10-14-01"),
        _stamped("AMD.US|trend", "pilot: killed", "2026-11-20T10:00:00.000Z", 2,
                 trial_id="SCREEN-AMD.US-TREND-2026-11-20-01"),
    ])
    (r,) = recut_from_bg_progress(p, recut_on="2026-12-08")
    assert (r.first_attempt_on, r.last_attempt_on) == ("2026-10-14", "2026-11-20")
    assert r.recorded_on == "2026-12-08"


def test_plant_one_trial_id_per_identified_attempt_never_a_cell_citation(tmp_path):
    p = _ledger(tmp_path, [
        _stamped("AMD.US|trend", "screen: absent", "2026-10-14T09:00:00.000Z", 1,
                 trial_id="SCREEN-AMD.US-TREND-2026-10-14-01"),
        _stamped("AMD.US|trend", "judged: FAILED", "2026-10-15T09:00:00.000Z", 2,
                 strategy_id="S-BG-19718", batch_id="BG-S-BG-19718"),
        _stamped("AMD.US|trend", "pilot: refused", "2026-10-16T09:00:00.000Z", 3,
                 trial_id="SCREEN-AMD.US-TREND-2026-10-16-01"),
    ])
    (r,) = recut_from_bg_progress(p, recut_on="2026-12-08")
    assert r.n_attempts == 3
    # the screen's trial is the attempt's; a judged row's strategy trial is a
    # later, different trial and rides beside it, never in its place
    assert r.trial_ids == ("SCREEN-AMD.US-TREND-2026-10-14-01",
                           "SCREEN-AMD.US-TREND-2026-10-16-01")
    assert not any("kc4-pool:cells" in t for t in r.trial_ids)
    assert [a.trial_id for a in r.attempts if a.trial_id] == list(r.trial_ids)
    assert [a.strategy_id for a in r.attempts] == [None, "S-BG-19718", None]
    assert [a.trial_id_basis for a in r.attempts] == ["row", None, "row"]
    assert r.n_attempts_unidentified == 1


def test_plant_unstamped_attempts_read_unrecorded_never_the_recut_date(tmp_path):
    """Rows written before F09 / CL-69 carry no time and no id. The record
    says so; it does not stamp them with the day the recut ran (R4 (c))."""
    p = _ledger(tmp_path, [
        {"cell": "BTC-USD.CC|value", "outcome": "screen: absent"},
        {"cell": "BTC-USD.CC|value", "outcome": "judged: FAILED"},
    ])
    (r,) = recut_from_bg_progress(p, recut_on="2026-12-08")
    assert r.first_attempt_on == pr.UNRECORDED
    assert r.last_attempt_on == pr.UNRECORDED
    assert (r.n_attempts_undated, r.n_attempts_unidentified) == (2, 2)
    assert r.trial_ids == ()


def test_plant_undated_history_then_stamped_attempts(tmp_path):
    """The stamp began mid-ledger: the first attempt is before it, unknown;
    the last is the newest stamped one, because every unstamped row precedes
    every stamped row in an append-only file."""
    p = _ledger(tmp_path, [
        {"cell": "BTC-USD.CC|value", "outcome": "screen: absent"},
        _stamped("BTC-USD.CC|value", "screen: absent",
                 "2026-11-02T01:00:00.000Z", 7,
                 trial_id="SCREEN-BTC-USD.CC-VALUE-2026-11-02-01"),
    ])
    (r,) = recut_from_bg_progress(p, recut_on="2026-12-08")
    assert r.first_attempt_on == pr.UNRECORDED
    assert r.last_attempt_on == "2026-11-02"
    assert (r.n_attempts_undated, r.n_attempts_unidentified) == (1, 1)


def test_plant_an_unstamped_row_after_a_stamped_one_unanchors_the_last_date(tmp_path):
    p = _ledger(tmp_path, [
        _stamped("BTC-USD.CC|value", "screen: absent",
                 "2026-11-02T01:00:00.000Z", 7, trial_id="SCREEN-X-01"),
        {"cell": "BTC-USD.CC|value", "outcome": "screen: absent"},
    ])
    (r,) = recut_from_bg_progress(p, recut_on="2026-12-08")
    assert r.first_attempt_on == "2026-11-02"
    assert r.last_attempt_on == pr.UNRECORDED


def test_plant_each_attempt_carries_the_data_time_it_read(tmp_path):
    """C-G17 asks that no held-out window was touched: that is the DATA's
    time (`data_as_of`, the newest bar the cell read), not the wall clock."""
    p = _ledger(tmp_path, [
        _stamped("EURJPY.FOREX|trend", "screen: absent",
                 "2026-12-11T16:38:43.892Z", 1483, trial_id="SCREEN-E-01",
                 data_as_of="2026-12-11 01:55"),
    ])
    (r,) = recut_from_bg_progress(p, recut_on="2026-12-11")
    (a,) = r.attempts
    assert (a.at, a.trial_id, a.data_as_of) == (
        "2026-12-11T16:38:43.892Z", "SCREEN-E-01", "2026-12-11 01:55")
    assert (a.run_id, a.seq) == ("bg-20261014T000000Z-1", 1483)


def test_plant_the_store_keeps_attempts_and_the_recut_date(tmp_path):
    p = _ledger(tmp_path, [
        _stamped("AMD.US|trend", "screen: absent", "2026-10-14T09:00:00.000Z", 1,
                 trial_id="SCREEN-1", data_as_of="2026-10-13"),
        {"cell": "AMD.US|trend", "outcome": "pilot: killed"},
    ])
    recs = recut_from_bg_progress(p, recut_on="2026-12-08")
    store = tmp_path / "presence_records.json"
    pr.save_records(recs, store)
    (back,) = pr.load_records(store)
    assert back == recs[0]
    assert back.recorded_on == "2026-12-08"
    assert len(back.attempts) == 2


def test_plant_the_record_refuses_a_span_its_attempts_do_not_show():
    att = (pr.PresenceAttempt(at="2026-10-14T09:00:00.000Z", trial_id="S-1",
                              trial_id_basis="row"),)
    with pytest.raises(pr.PresenceMisuse, match="attempt"):
        pr.PresenceRecord(
            family="trend", instrument="AMD.US", present=False, n_hits=0,
            n_attempts=1, first_attempt_on="2026-12-08",
            last_attempt_on="2026-12-08", data_snapshot_hash="sha256:x",
            tier="recut", trial_ids=("S-1",), attempts=att,
            statistic_basis="b", recorded_on="2026-12-08")


def test_plant_the_record_refuses_trial_ids_its_attempts_do_not_carry():
    att = (pr.PresenceAttempt(at="2026-10-14T09:00:00.000Z", trial_id="S-1",
                              trial_id_basis="row"),)
    with pytest.raises(pr.PresenceMisuse, match="trial id"):
        pr.PresenceRecord(
            family="trend", instrument="AMD.US", present=False, n_hits=0,
            n_attempts=1, first_attempt_on="2026-10-14",
            last_attempt_on="2026-10-14", data_snapshot_hash="sha256:x",
            tier="recut", trial_ids=("kc4-pool:cells AMD.US|trend",),
            attempts=att, statistic_basis="b", recorded_on="2026-12-08")





def _pool(tmp_path, regs):
    p = tmp_path / "kc4_pool.jsonl"
    p.write_text("\n".join(json.dumps(
        {"event": ev, "trial_id": tid, "date": date,
         "instrument_bar_size": ibs}) for ev, tid, date, ibs in regs),
        encoding="utf-8")
    return p


def test_plant_an_unnamed_attempt_joins_its_one_registered_screen(tmp_path):
    """A row the loop wrote without the id finds it in the KC4 pool, where
    the screen registered it when it ran, keyed on the cell's own
    instrument, bar size, effect and date, and only when exactly one fits."""
    p = _ledger(tmp_path, [
        _stamped("NOKSEK.FOREX|value|@15m|2026-12-11 01:55", "screen: absent",
                 "2026-12-11T02:00:00.000Z", 9),
        {"cell": "SPY.US|trend|2026-10-01", "outcome": "judged: FAILED",
         "strategy_id": "S-BG-1"},
    ])
    pool = _pool(tmp_path, [
        ("REGISTERED", "SCREEN-NOKSEK.FOREX 15M-STRETCH-VALUE-2026-12-11 01:55-01",
         "2026-12-11 01:55", "NOKSEK.FOREX 15m"),
        ("RESOLVED", "SCREEN-NOKSEK.FOREX 15M-STRETCH-VALUE-2026-12-11 01:55-01",
         "2026-12-11 01:55", "NOKSEK.FOREX 15m"),
        ("REGISTERED", "SCREEN-SPY.US 1D-TREND-TREND-2026-10-01-01",
         "2026-10-01", "SPY.US 1d"),
    ])
    by = {r.instrument: r for r in recut_from_bg_progress(
        p, recut_on="2026-12-11", pool_path=pool)}
    (a,) = by["NOKSEK.FOREX"].attempts
    assert (a.trial_id, a.trial_id_basis) == (
        "SCREEN-NOKSEK.FOREX 15M-STRETCH-VALUE-2026-12-11 01:55-01", "joined")
    (b,) = by["SPY.US"].attempts
    assert (b.trial_id, b.trial_id_basis, b.strategy_id) == (
        "SCREEN-SPY.US 1D-TREND-TREND-2026-10-01-01", "joined", "S-BG-1")
    assert b.at is None and by["SPY.US"].first_attempt_on == pr.UNRECORDED


def test_plant_an_ambiguous_or_undated_join_names_no_trial(tmp_path):
    p = _ledger(tmp_path, [
        {"cell": "SPY.US|trend|2026-10-01", "outcome": "screen: absent"},
        {"cell": "SPY.US|value", "outcome": "screen: absent"},
        {"cell": "SPY.US|carry|2026-10-02", "outcome": "screen: absent"},
    ])
    pool = _pool(tmp_path, [
        ("REGISTERED", "SCREEN-SPY.US 1D-TREND-TREND-2026-10-01-01",
         "2026-10-01", "SPY.US 1d"),
        ("REGISTERED", "SCREEN-SPY.US 1D-MA_CROSS-TREND-2026-10-01-01",
         "2026-10-01", "SPY.US 1d"),
        ("REGISTERED", "SCREEN-SPY.US 1D-TREND-2026-10-02-01",
         "2026-10-02", "SPY.US 1d"),
    ])
    recs = recut_from_bg_progress(p, recut_on="2026-12-11", pool_path=pool)
    assert all(r.trial_ids == () for r in recs)
    assert sum(r.n_attempts_unidentified for r in recs) == 3


def test_plant_an_id_without_its_basis_is_refused():
    with pytest.raises(pr.PresenceMisuse, match="basis"):
        pr.PresenceAttempt(at=None, trial_id="SCREEN-1")
    with pytest.raises(pr.PresenceMisuse, match="basis"):
        pr.PresenceAttempt(trial_id="SCREEN-1", trial_id_basis="guessed")


def test_plant_every_attempt_mark_in_the_loop_writes_its_trial_id():
    """The writer half: every `mark()` whose outcome is a presence ATTEMPT
    (miss or hit under the pre-registration) passes the screen's KC4 trial
    id, the id that was in scope and was dropped."""
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    missing = []
    seen = 0
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                and n.func.id == "mark" and len(n.args) >= 2):
            continue
        from adaptive_apex.prospecting.presence_seeding import _literal_prefix
        prefix = _literal_prefix(n.args[1])
        if prefix is None or classify(prefix) not in ("miss", "hit"):
            continue
        seen += 1
        if "trial_id" not in {k.arg for k in n.keywords}:
            missing.append(n.lineno)
    assert seen >= 3, "the screen, pilot and judged attempt marks"
    assert missing == [], f"attempt marks without trial_id at lines {missing}"


def test_plant_mark_writes_the_trial_id_onto_the_row():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src))
              if isinstance(n, ast.FunctionDef) and n.name == "mark")
    params = {a.arg for a in fn.args.args + fn.args.kwonlyargs}
    assert "trial_id" in params
    assert '"trial_id"' in ast.get_source_segment(src, fn)

# ----------------------------------------------------------------- twins

def test_twin_counts_and_presence_do_not_move(tmp_path):
    """What must NOT move: attempts, hits, passes, presence, the snapshot and
    the vocabulary. The pre-registration rules those; this build rules none."""
    rows = [
        {"cell": "BTC-USD.CC|trend", "outcome": "judged: PASSED"},
        {"cell": "BTC-USD.CC|trend", "outcome": "screen: absent"},
        _stamped("BTC-USD.CC|trend", "pilot: killed",
                 "2026-10-20T00:00:00.000Z", 3, trial_id="SCREEN-1"),
        _stamped("BTC-USD.CC|trend", "toll gate: 1bps < cost",
                 "2026-10-20T00:00:01.000Z", 4),
        _stamped("BTC-USD.CC|value", "screen: absent",
                 "2026-10-21T00:00:00.000Z", 5, trial_id="SCREEN-2"),
    ]
    p = _ledger(tmp_path, rows)
    by = {(r.family, r.instrument): r
          for r in recut_from_bg_progress(p, recut_on="2026-12-08")}
    t = by[("trend", "BTC-USD.CC")]
    assert (t.n_attempts, t.n_hits, t.n_passes, t.present) == (3, 2, 1, True)
    v = by[("value", "BTC-USD.CC")]
    assert (v.n_attempts, v.n_hits, v.present) == (1, 0, False)
    assert t.data_snapshot_hash == v.data_snapshot_hash


def test_twin_a_store_written_before_the_attempts_still_loads(tmp_path):
    """A store with no `attempts` and no `recorded_on` (every store up to
    2026-12-08) loads; its records read UNMEASURED on both, never zero."""
    row = {"family": "trend", "instrument": "AMD.US", "present": True,
           "n_hits": 2, "n_attempts": 3, "first_attempt_on": "2026-12-08",
           "last_attempt_on": "2026-12-08", "data_snapshot_hash": "sha256:x",
           "tier": "recut", "trial_ids": ["kc4-pool:cells AMD.US|trend "
                                          "(already counted at occurrence)"],
           "source_citation": None, "statistic_basis": "b", "note": "",
           "n_passes": 0}
    store = tmp_path / "presence_records.json"
    store.write_text(json.dumps({"store_version": pr.STORE_VERSION,
                                 "record_count": 1, "records": [row]}),
                     encoding="utf-8")
    (r,) = pr.load_records(store)
    assert r.attempts == () and r.recorded_on is None
    assert r.n_attempts_undated is None and r.n_attempts_unidentified is None


def test_twin_documented_and_fresh_records_are_unchanged():
    from adaptive_apex.prospecting.presence_seeding import documented_from_inventory
    docs = documented_from_inventory(recorded_on="2026-12-08")
    assert docs and all(d.attempts == () for d in docs)
    assert all(d.first_attempt_on == "2026-12-08" for d in docs)
    fresh = pr.PresenceRecord(
        family="trend", instrument="AMD.US", present=True, n_hits=1,
        n_attempts=1, first_attempt_on="2026-12-01",
        last_attempt_on="2026-12-01", data_snapshot_hash="sha256:x",
        tier="fresh", trial_ids=("T-1",), statistic_basis="b")
    assert fresh.attempts == ()


def test_twin_excluded_and_relook_rows_add_no_attempt(tmp_path):
    p = _ledger(tmp_path, [
        _stamped("AMD.US|trend", "screen: absent", "2026-10-14T09:00:00.000Z", 1,
                 trial_id="SCREEN-1"),
        _stamped("AMD.US|trend", "infeasible window ex ante",
                 "2026-10-14T09:00:01.000Z", 2),
        _stamped("AMD.US", "gate: 151 bars < 504", "2026-10-14T09:00:02.000Z", 3),
    ])
    (r,) = recut_from_bg_progress(p, recut_on="2026-12-08")
    assert r.n_attempts == len(r.attempts) == 1


def test_twin_the_writer_vocabulary_contract_still_holds():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    for line, key, prefix in writer_outcome_prefixes(src):
        if key == "cell" and prefix is not None:
            assert classify(prefix) is not None, (line, prefix)
