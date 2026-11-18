"""F10 / CL-845: the standing cost read re-reads EVERY targeted crypto pair,
not only the three traded majors.

Gap (research/R-CL845-noncore-cost-cadence.md): 133 of 136 instruments in
`data/health/per_instrument_cost.jsonl` had one read, dated 2026-10-01 or
2026-10-03, because `major_cost` ran `--majors-only`. A venue or account fee
change reached no minor's charge.

Each mechanism has a RED plant (the behaviour on 9af1181e) and a GREEN twin:
  * the standing loop carries no `--majors-only`;
  * the majors are read FIRST, so a cycle cut short still feeds CL-439's
    second read;
  * each row is appended as soon as its instrument is folded, so a cycle
    killed after k instruments keeps k rows (it used to keep none);
  * the fee tier is ONE private call per cycle, whatever the pair count;
  * `--majors-only` on demand still reads nothing else.
"""
from __future__ import annotations

import json
from argparse import Namespace

import pytest

import scripts.measure_per_instrument_cost as m
from adaptive_apex.prospecting.cost_coverage import TRADED_MAJOR_ROWS

MAJORS = [r["instrument"] for r in TRADED_MAJOR_ROWS]
MINORS = ["AAA-USD", "BBB-USD", "CCC-USD", "DDD-USD", "EEE-USD"]


class _Kill(BaseException):
    """A process kill as the loop sees it: not an `Exception`, so no
    per-sample handler swallows it."""


def _stub(monkeypatch, tmp_path, *, kill_at=None):
    targets = tmp_path / "targets.json"
    targets.write_text(json.dumps({"rows": [
        {"instrument": i, "asset_class": "crypto"} for i in MINORS]
        + [{"instrument": "XYZ", "asset_class": "equity"}]}), encoding="utf-8")
    monkeypatch.setattr(m, "TARGETS", str(targets))
    tier_calls, depth_pairs = [], []

    def read_tiers(insts, run_on):
        tier_calls.append(list(insts))
        return {i: Namespace(taker_bps=80.0, maker_bps=40.0) for i in insts}

    def depth(pair, count=100):
        depth_pairs.append(pair)
        if kill_at is not None and len(set(depth_pairs)) > kill_at:
            raise _Kill()
        return {"bids": [(99.0, 1.0)], "asks": [(101.0, 1.0)]}

    def measure(*, instrument, venue_pair, bids, asks, tier, run_on):
        return {"instrument": instrument, "venue_pair": venue_pair,
                "run_on": run_on, "quoted_spread_bps": 200.0,
                "quoted_spread_bps_median": 200.0,
                "profile": [{"filled": True}, {"filled": True}]}

    monkeypatch.setattr(m, "read_tiers", read_tiers)
    monkeypatch.setattr(m, "kraken_usd_pairs",
                        lambda: {i.replace("-USD", ""): i.replace("-", "") for i in MINORS})
    monkeypatch.setattr(m, "kraken_depth", depth)
    monkeypatch.setattr(m, "measure_instrument", measure)
    monkeypatch.setattr(m, "fold_samples", lambda s, interval_s: dict(s[0]))
    monkeypatch.setattr(m, "_release_id_here", lambda: "r-test")
    monkeypatch.setattr(m.time, "sleep", lambda s: None)
    out = tmp_path / "per_instrument_cost.jsonl"
    a = Namespace(majors_only=False, limit=0, samples=1, interval_s=0.0, out=str(out))
    return a, out, tier_calls, depth_pairs


def _rows(out):
    if not out.exists():
        return []
    return [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()]


# --- the standing loop ------------------------------------------------------

def test_the_standing_read_measures_every_target_not_only_the_majors():
    """PLANT on 9af1181e: `--majors-only` in `LOOPS["major_cost"]` left every
    minor on its 2026-10-01/03 read. The 86400 s cadence and the standing flag
    are unchanged (the twin half of this test)."""
    import scripts.daemon_manager as dm
    from adaptive_apex.runtime.process_identity import STANDING_FLAG
    argv, _log = dm.LOOPS["major_cost"]
    assert "--majors-only" not in argv
    assert argv[0] == "scripts/measure_per_instrument_cost.py" and STANDING_FLAG in argv
    assert int(argv[argv.index("--interval-seconds") + 1]) == 86400


# --- order ------------------------------------------------------------------

def test_the_majors_are_read_first(monkeypatch, tmp_path):
    """PLANT on 9af1181e: the majors were appended AFTER the targets, so a
    cycle cut short lost the read CL-439's charge waits on."""
    a, out, _t, _d = _stub(monkeypatch, tmp_path)
    m.run_once(a, "2026-11-18")
    got = [r["instrument"] for r in _rows(out)]
    assert got[:len(MAJORS)] == MAJORS
    assert sorted(got[len(MAJORS):]) == sorted(MINORS)


def test_a_major_also_in_the_targets_is_read_once(monkeypatch, tmp_path):
    """TWIN: a major the targeting table also names is not read twice."""
    a, out, _t, _d = _stub(monkeypatch, tmp_path)
    MINORS.append(MAJORS[1])
    try:
        targets = json.loads(open(m.TARGETS, encoding="utf-8").read())
        targets["rows"].append({"instrument": MAJORS[1], "asset_class": "crypto"})
        open(m.TARGETS, "w", encoding="utf-8").write(json.dumps(targets))
        m.run_once(a, "2026-11-18")
    finally:
        MINORS.pop()
    got = [r["instrument"] for r in _rows(out)]
    assert got.count(MAJORS[1]) == 1 and got[:len(MAJORS)] == MAJORS


# --- kill safety ------------------------------------------------------------

def test_a_cycle_killed_partway_keeps_what_it_measured(monkeypatch, tmp_path):
    """PLANT on 9af1181e: rows were appended only after the whole loop, so a
    wide (~7 min) cycle killed at instrument k wrote NOTHING, majors included."""
    a, out, _t, _d = _stub(monkeypatch, tmp_path, kill_at=4)
    with pytest.raises(_Kill):
        m.run_once(a, "2026-11-18")
    got = [r["instrument"] for r in _rows(out)]
    assert got == MAJORS + [got[-1]] and len(got) == 4


def test_a_whole_cycle_writes_one_row_per_measured_instrument(monkeypatch, tmp_path):
    """TWIN: an uninterrupted cycle writes every instrument once, each row
    carrying its run day and release, as before."""
    a, out, _t, _d = _stub(monkeypatch, tmp_path)
    m.run_once(a, "2026-11-18")
    rows = _rows(out)
    assert len(rows) == len(MAJORS) + len(MINORS)
    assert {r["run_on"] for r in rows} == {"2026-11-18"}
    assert {r["release"] for r in rows} == {"r-test"}


# --- the venue's budget -----------------------------------------------------

def test_the_fee_tier_is_one_private_call_per_cycle(monkeypatch, tmp_path):
    """Widening adds public Depth reads only: TradeVolume is called once with
    every pair (Kraken's private counter is the scarce one)."""
    a, _out, tier_calls, _d = _stub(monkeypatch, tmp_path)
    m.run_once(a, "2026-11-18")
    assert len(tier_calls) == 1
    assert sorted(tier_calls[0]) == sorted(MAJORS + MINORS)


def test_majors_only_on_demand_reads_nothing_else(monkeypatch, tmp_path):
    """TWIN: the on-demand `--majors-only` keeps its CL-439 meaning."""
    a, out, _t, _d = _stub(monkeypatch, tmp_path)
    a.majors_only = True
    m.run_once(a, "2026-11-18")
    assert [r["instrument"] for r in _rows(out)] == MAJORS
