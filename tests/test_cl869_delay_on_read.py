"""F235 / CL-869: the execution-delay record every decision reader uses is
derived from the order-event journal AT READ TIME (`execution_delay.reading`),
never a hand-run snapshot.

The plants: a hand-run record dated 2026-11-03 (0 orders, both venues
WAITS_ON_EXECUTION, the live store's own reading) sits beside a journal that
has since recorded 40 Kraken orders per leg, every one filled 30 s after its
bar close. A reader of the snapshot keeps the old WAITS; a reader of the
journal sees Kraken FAST. Each twin is the same tree with no journal rows, where
both readings agree.
"""
from __future__ import annotations

import calendar
import json
import re
import sys
from pathlib import Path

import pytest

from adaptive_apex.research import fill_convention as fc
from adaptive_apex.runtime import execution_delay as ed
from adaptive_apex.runtime import order_event_log as oel

REPO = Path(__file__).resolve().parents[1]
BASE = calendar.timegm((2026, 11, 18, 0, 0, 0))
FILL_AFTER_S = 30.0
N_PER_LEG = 40


def _stale_record(live: Path) -> None:
    """The live store's own reading of 2026-11-03, in its shape."""
    live.mkdir(parents=True, exist_ok=True)
    rec = {"as_of": "2026-11-03", "n_legs": 0, "summaries": {},
           "horizon_rule": {v: {"venue": v, "verdict": ed.WAITS_ON_EXECUTION,
                                "legs": {ed.ENTRY: ed.UNMEASURED, ed.EXIT: ed.UNMEASURED}}
                            for v in ("ibkr", "kraken")},
           "journal": {"exists": False, "rows": 0}}
    (live / "execution_delay.json").write_text(json.dumps(rec), encoding="utf-8")


def _fast_journal(live: Path, n: int = N_PER_LEG, start: float = BASE) -> Path:
    """`n` Kraken orders per leg, each filled FILL_AFTER_S after its bar close."""
    live.mkdir(parents=True, exist_ok=True)
    path = live / "order_events.jsonl"
    now = {"t": start}
    log = oel.OrderEventLog(str(path), clock=lambda: now["t"], run_id="cl869")
    for i in range(n):
        for leg in (ed.ENTRY, ed.EXIT):
            bar = start + 3600.0 * i + (0.0 if leg == ed.ENTRY else 1800.0)
            cid = f"{leg}-{i}"
            now["t"] = bar + 6.0
            log.append(oel.SUBMIT_INTENT, ts_origin=bar + 5.0, durable=False,
                       client_order_id=cid, venue="kraken", path=leg, side="BUY",
                       bar_close=bar, clock_skew_s=0.0, decision_price=100.0)
            now["t"] = bar + FILL_AFTER_S + 1.0
            log.append(oel.FILL, ts_origin=bar + FILL_AFTER_S, durable=False,
                       client_order_id=cid, price=100.0)
    return path


# ---------------------------------------------------------------- the owner

def test_the_reading_is_the_scripts_record(tmp_path):
    live = tmp_path / "data" / "live"
    j = _fast_journal(live)
    sys.path.insert(0, str(REPO / "scripts"))
    import measure_execution_delay as m
    out = live / "receipt.json"
    assert m.main(["--as-of", "2026-11-20", "--journal", str(j), "--out", str(out)]) == 0
    printed = json.loads(out.read_text(encoding="utf-8"))
    got = ed.reading(live, as_of="2026-11-20")
    assert got["horizon_rule"] == printed["horizon_rule"]
    assert got["summaries"] == printed["summaries"]
    assert got["horizon_rule"]["kraken"]["verdict"] == ed.HORIZON_RULE_APPLIES
    assert got["source"] == ed.DERIVED_BASIS


def test_a_new_journal_row_is_seen_at_the_next_read(tmp_path):
    live = tmp_path / "data" / "live"
    _fast_journal(live, n=10)
    first = ed.reading(live, as_of="2026-11-20")
    # 10 fills per leg: under the 29 a FAST proof needs (Wilks), so BETWEEN
    assert first["horizon_rule"]["kraken"]["verdict"] == ed.JUDGED_AT_MEASURED_DELAY
    _fast_journal(live, n=N_PER_LEG, start=BASE + 86400.0)
    second = ed.reading(live, as_of="2026-11-20")
    assert second["journal"]["rows"] > first["journal"]["rows"]
    assert second["horizon_rule"]["kraken"]["verdict"] == ed.HORIZON_RULE_APPLIES


def test_no_day_reads_the_journal_dated_by_its_own_newest_stamp(tmp_path):
    live = tmp_path / "data" / "live"
    _fast_journal(live)
    got = ed.reading(live)
    assert got["as_of"] == "2026-11-19"          # 40 hourly bars from 2026-11-18
    assert got["horizon_rule"]["kraken"]["verdict"] == ed.HORIZON_RULE_APPLIES
    empty = ed.reading(tmp_path / "nowhere" / "data" / "live")
    assert empty["journal"]["exists"] is False
    assert {h["verdict"] for h in empty["horizon_rule"].values()} == {ed.WAITS_ON_EXECUTION}


def test_each_reader_gets_its_own_copy(tmp_path):
    live = tmp_path / "data" / "live"
    _fast_journal(live)
    a = ed.reading(live, as_of="2026-11-20")
    a["horizon_rule"]["kraken"]["verdict"] = "TAMPERED"
    assert ed.reading(live, as_of="2026-11-20")["horizon_rule"]["kraken"]["verdict"] \
        == ed.HORIZON_RULE_APPLIES


def test_the_window_still_drops_old_orders(tmp_path):
    live = tmp_path / "data" / "live"
    _fast_journal(live)
    late = ed.reading(live, as_of="2027-01-31")          # every order over 30 days old
    assert late["summaries"] == {}
    assert late["horizon_rule"]["kraken"]["verdict"] == ed.WAITS_ON_EXECUTION


# ---------------------------------------------------- the readers: plants, twins

def _t2(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(REPO / "scripts"))
    import t2_live_run as t2
    passes = tmp_path / "bg_passes.jsonl"
    passes.write_text(json.dumps({"strategy_id": "S-X", "instrument": "BTC-USD.CC",
                                  "interval": "1h"}) + "\n", encoding="utf-8")
    monkeypatch.setattr(t2, "PASSES", passes)
    monkeypatch.setattr(t2, "REPO", tmp_path)
    return t2


def test_plant_t2_reads_the_journal_not_the_hand_run_record(tmp_path, monkeypatch):
    """RED before CL-869: T2's (g) read the 2026-11-03 snapshot and held a 1h
    Kraken cell WAITING ON FASTER EXECUTION after Kraken measured FAST."""
    live = tmp_path / "data" / "live"
    _stale_record(live)
    _fast_journal(live)
    t2 = _t2(monkeypatch, tmp_path)
    assert t2._horizon_wait_reason("S-X") is None
    _row, rec = t2._pass_row_and_delay_record("S-X")
    assert rec["horizon_rule"]["kraken"]["verdict"] == ed.HORIZON_RULE_APPLIES


def test_twin_t2_with_no_orders_still_waits(tmp_path, monkeypatch):
    live = tmp_path / "data" / "live"
    _stale_record(live)
    t2 = _t2(monkeypatch, tmp_path)
    assert t2._horizon_wait_reason("S-X").startswith("WAITS ON FASTER EXECUTION")


def test_plant_t1_twin_delay_reads_the_journal(tmp_path, monkeypatch):
    """RED before CL-869: the paper twin priced a Kraken 15m leg at the declared
    bound (3,600 s) after Kraken's own fills measured 30 s."""
    import scripts.t1_paper_run as run
    live = tmp_path / "data" / "live"
    _stale_record(live)
    _fast_journal(live)
    monkeypatch.setattr(run, "DELAY_RECORD", live / "execution_delay.json")
    monkeypatch.setattr(run, "_DELAY_REC", {})
    s = [("2026-11-03 14:30", 1.0), ("2026-11-03 14:45", 1.0)]
    d = run.sub_day_delay("BTC-USD.CC", "15m", s)
    assert (d.seconds, d.bounded) == (FILL_AFTER_S, False)


def test_twin_t1_with_no_orders_keeps_the_declared_bound(tmp_path, monkeypatch):
    import scripts.t1_paper_run as run
    live = tmp_path / "data" / "live"
    _stale_record(live)
    monkeypatch.setattr(run, "DELAY_RECORD", live / "execution_delay.json")
    monkeypatch.setattr(run, "_DELAY_REC", {})
    s = [("2026-11-03 14:30", 1.0), ("2026-11-03 14:45", 1.0)]
    d = run.sub_day_delay("BTC-USD.CC", "15m", s)
    assert (d.seconds, d.bounded) == (fc.DELAY_BOUNDS["kraken"].seconds, True)


def test_plant_the_convention_recheck_reads_the_journal(tmp_path):
    """RED before CL-869: the re-check read the snapshot, so a venue measured
    since was still read as unmeasured."""
    from adaptive_apex.research import convention_recheck as cr
    live = tmp_path / "data" / "live"
    _stale_record(live)
    _fast_journal(live)
    rec = cr.delay_record_at(tmp_path)
    assert fc.measured_latency_s(rec, "kraken")[0] == FILL_AFTER_S


def test_twin_the_convention_recheck_with_no_orders_reads_unmeasured(tmp_path):
    from adaptive_apex.research import convention_recheck as cr
    _stale_record(tmp_path / "data" / "live")
    assert fc.measured_latency_s(cr.delay_record_at(tmp_path), "kraken")[0] is None


def test_plant_the_creation_judge_reads_the_journal(tmp_path, monkeypatch):
    """RED before CL-869: `_judge_fill_plan` read the snapshot, so the judge
    priced a Kraken 1h cell at the declared bound, not the measured delay."""
    monkeypatch.syspath_prepend(str(REPO / "scripts"))
    import loop_background as lb
    live = tmp_path / "data" / "live"
    _stale_record(live)
    _fast_journal(live)
    monkeypatch.setattr(lb, "REPO", tmp_path)
    series = [(f"2026-11-19 {h:02d}:00", 100.0 + h) for h in range(24)]
    plan = lb._judge_fill_plan("BTC-USD.CC", series, "1h", "2026-11-20")
    basis = str(plan.latency_basis)
    assert "95% upper bound on the p90" in basis and "record as of 2026-11-20" in basis, basis


def test_twin_the_creation_judge_with_no_orders_prices_at_the_bound(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPO / "scripts"))
    import loop_background as lb
    _stale_record(tmp_path / "data" / "live")
    monkeypatch.setattr(lb, "REPO", tmp_path)
    series = [(f"2026-11-19 {h:02d}:00", 100.0 + h) for h in range(24)]
    plan = lb._judge_fill_plan("BTC-USD.CC", series, "1h", "2026-11-20")
    basis = str(plan.latency_basis)
    assert "BOUND" in basis and "95% upper bound on the p90" not in basis, basis


# ------------------------------------------------------------- the census

#: Who may NAME the stored record, and why. Every other mention under
#: adaptive_apex/, scripts/ (gates aside) and tools/ is a reader of a snapshot.
NAMES_THE_RECEIPT = {
    "scripts/measure_execution_delay.py": "its writer: the hand-run receipt",
    "adaptive_apex/governance/live_stores.py": "the live-store inventory describes it",
    "scripts/t1_paper_run.py": "DELAY_RECORD is a seam naming the live folder; "
                               "sub_day_delay reads reading(DELAY_RECORD.parent)",
    "tools/fold_clusters.py": "the cluster's own mechanism text (CL-869)",
    "adaptive_apex/runtime/execution_delay.py": "the owner's comment names the receipt it replaces",
}


def test_census_no_decision_reader_opens_the_hand_run_record():
    found = set()
    for top in ("adaptive_apex", "scripts", "tools"):
        for p in (REPO / top).rglob("*.py"):
            rel = p.relative_to(REPO).as_posix()
            if re.match(r"scripts/mc_", rel):
                continue                                   # gates: see the note's LIMITS
            if "execution_delay.json" in p.read_text(encoding="utf-8", errors="replace"):
                found.add(rel)
    assert found - set(NAMES_THE_RECEIPT) == set(), sorted(found - set(NAMES_THE_RECEIPT))
