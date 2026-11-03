"""CL-482 (F43): R-TB-4 at the forward stage — T0 and T1 consume only the bars
the record declares complete, and say what they held back.

Research `research/R-CL482-forward-trusted-prefix.md`; module
`adaptive_apex/testing/forward_series.py`; gate
`scripts/mc_cl482_forward_trusted_prefix.py`.
"""
from __future__ import annotations

import json
import pathlib
import sys
from datetime import date, timedelta

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.series import provenance as pv          # noqa: E402
from adaptive_apex.series import trusted_series as tsx     # noqa: E402
from adaptive_apex.testing import forward_series as fsx    # noqa: E402
from adaptive_apex.testing import t0_parity                # noqa: E402

SYM = "PLANT.CC"


def _series(n, start=date(2020, 1, 1)):
    return [((start + timedelta(days=i)).isoformat(), 100.0 + i) for i in range(n)]


def _plant(cache: pathlib.Path, bars: int, trusted: int, *, symbol=SYM,
           malformed=False):
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / f"{tsx.safe_stem(symbol)}_daily.csv"
    path.write_text("date,value\n", encoding="utf-8")
    body = ({"symbol": symbol, "bars": bars} if malformed else {
        "schema_version": pv.SCHEMA_VERSION, "series_id": f"{symbol}@86400s",
        "bar_interval_seconds": 86400, "timestamp_unit": "seconds",
        "timestamp_convention": "open", "interval_declared_by": "VENDOR_DOCUMENTED",
        "symbol": symbol, "venue": "kraken", "source": "eodhd",
        "trusted_bars": trusted, "bars": bars, "completeness_basis": "UTC_GRID"})
    path.with_suffix(pv.SIDECAR_SUFFIX).write_text(json.dumps(body), encoding="utf-8")


# ------------------------------------------------------------- the module

def test_enforce_holds_back_the_declared_incomplete_tail(tmp_path):
    s = _series(300)
    _plant(tmp_path, 300, 299)
    fs = fsx.consumable(s, SYM, "1d", cache_dir=tmp_path)
    assert fs.enforced and fs.bars_excluded == 1
    assert fs.kept == s[:299]
    assert fs.trusted == 299
    rec = fs.record()
    assert rec["state"] == "OK" and rec["bars_excluded"] == 1
    assert rec["last_kept"] == s[298][0] and rec["basis"] == "UTC_GRID"


def test_a_settled_series_is_consumed_whole(tmp_path):
    s = _series(300)
    _plant(tmp_path, 300, 300)
    fs = fsx.consumable(s, SYM, "1d", cache_dir=tmp_path)
    assert fs.enforced and fs.bars_excluded == 0 and fs.kept == s


def test_record_policy_consumes_whole_and_still_reports(tmp_path):
    s = _series(300)
    _plant(tmp_path, 300, 299)
    fs = fsx.consumable(s, SYM, "1d", cache_dir=tmp_path, policy="record")
    assert not fs.enforced and fs.kept == s and fs.bars_excluded == 0
    assert fs.trusted == 299            # the reading's count, for the F16 record
    assert fs.record()["state"] == "OK"


def test_an_unreadable_record_is_a_named_no_op(tmp_path):
    s = _series(300)
    _plant(tmp_path, 300, 299, malformed=True)
    fs = fsx.consumable(s, SYM, "1d", cache_dir=tmp_path)
    assert not fs.enforced and fs.kept == s and fs.trusted is None
    assert fs.record()["state"] == "RECORD_MALFORMED"


def test_an_absent_file_is_a_named_no_op(tmp_path):
    s = _series(300)
    fs = fsx.consumable(s, SYM, "1d", cache_dir=tmp_path)
    assert fs.kept == s and fs.record()["state"] == "FILE_ABSENT"


def test_a_length_disagreement_never_slices(tmp_path):
    s = _series(300)
    _plant(tmp_path, 305, 304)
    fs = fsx.consumable(s, SYM, "1d", cache_dir=tmp_path)
    assert fs.kept == s and fs.record()["state"] == "LENGTH_DISAGREES"


def test_an_unknown_policy_is_refused():
    with pytest.raises(ValueError):
        fsx.consumable(_series(5), SYM, "1d", policy="maybe")


def test_the_default_policy_is_enforce():
    assert fsx.FORWARD_TAIL_POLICY == "enforce"


def test_the_consumed_record_carries_only_what_the_step_consumed(tmp_path):
    s = _series(300)
    _plant(tmp_path / "cache", 300, 299)
    fs = fsx.consumable(s, SYM, "1d", cache_dir=tmp_path / "cache")
    store = tmp_path / "consumed.jsonl"
    n = fsx.record_consumed(store, {}, f"{SYM}|1d", fs,
                            start_after=s[289][0], consumed_on="2026-11-03")
    rows = [json.loads(l) for l in store.read_text(encoding="utf-8").splitlines()]
    assert n == len(rows) == 9                  # bars 290..298, never 299
    assert {r["date"] for r in rows} == {d for d, _ in s[290:299]}
    assert all(r["trusted"] is True for r in rows)


# ------------------------------------------------------------- T0's row

def test_run_parity_carries_the_exclusion_on_its_row(tmp_path):
    s = _series(300)
    rec = {"policy": "enforce", "bars_excluded": 1, "state": "OK"}
    t0_parity.run_parity(tmp_path / "p.jsonl", tmp_path / "f.jsonl",
                         strategy_id="S", family="buy_and_hold", instrument=SYM,
                         params={}, spec_hash="h", series=s, run_on="2026-11-03",
                         tail_exclusion=rec)
    row = json.loads((tmp_path / "p.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert row["tail_exclusion"] == rec


def test_run_parity_without_an_exclusion_writes_the_old_row(tmp_path):
    s = _series(300)
    t0_parity.run_parity(tmp_path / "p.jsonl", tmp_path / "f.jsonl",
                         strategy_id="S", family="buy_and_hold", instrument=SYM,
                         params={}, spec_hash="h", series=s, run_on="2026-11-03")
    row = json.loads((tmp_path / "p.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert "tail_exclusion" not in row


# ------------------------------------------------------------- the runners, end to end

def _registry(root: pathlib.Path, inst: str, verified_on: str):
    reg = root / "data" / "tester" / "registry.jsonl"
    reg.parent.mkdir(parents=True, exist_ok=True)
    reg.write_text(json.dumps({
        "strategy_id": "S-PLANT", "family": "buy_and_hold", "instrument": inst,
        "spec_hash": "h", "scorecard_status": "T1", "verified_on": verified_on,
        "source_batch": "plant"}) + "\n", encoding="utf-8")
    return reg


def _wire(monkeypatch, mod, root, cache, series, cls="crypto", cost=0.008):
    monkeypatch.setattr(mod, "resolve_access",
                        lambda inst, interval, fetched_on: (cls, cost, list(series)))
    real = fsx.consumable
    monkeypatch.setattr(mod, "consumable",
                        lambda s, sym, iv="1d", **kw: real(s, sym, iv, cache_dir=cache))


def test_t0_runner_records_on_the_kept_bars_and_names_the_exclusion(tmp_path, monkeypatch):
    import scripts.t0_parity_run as t0r
    inst = "BTC-USD.CC"
    s = _series(300)
    cache = tmp_path / "cache"
    _plant(cache, 300, 299, symbol=inst)
    monkeypatch.setattr(t0r, "REPO", tmp_path)
    monkeypatch.setattr(t0r, "REG", _registry(tmp_path, inst, s[280][0]))
    for name in ("PARITY", "FROZEN", "LESSONS", "BLOCKED"):
        monkeypatch.setattr(t0r, name, tmp_path / f"{name.lower()}.jsonl")
    _wire(monkeypatch, t0r, tmp_path, cache, s)
    monkeypatch.setattr(sys, "argv", ["t0", "--fetched-on", "2026-11-03"])
    t0r.main()
    rows = [json.loads(l) for l in (tmp_path / "parity.jsonl").read_text(
        encoding="utf-8").splitlines()]
    assert rows[-1]["data_date"] == s[298][0]           # never the forming bar
    assert rows[-1]["tail_exclusion"]["bars_excluded"] == 1


def test_t1_runner_steps_the_kept_bars_and_names_the_exclusion(tmp_path, monkeypatch):
    import scripts.t1_paper_run as t1r
    inst = "BTC-USD.CC"
    s = _series(300)
    cache = tmp_path / "cache"
    _plant(cache, 300, 299, symbol=inst)
    monkeypatch.setattr(t1r, "REPO", tmp_path)
    monkeypatch.setattr(t1r, "REG", _registry(tmp_path, inst, s[280][0]))
    for name, rel in (("STATE", "state.jsonl"), ("TELEMETRY", "tel.jsonl"),
                      ("PASSES", "passes.jsonl"), ("T2_STATUS", "t2.json"),
                      ("LOOP_PROGRESS", "progress.jsonl")):
        monkeypatch.setattr(t1r, name, tmp_path / rel)
    monkeypatch.setattr(t1r, "_CONSUMED_INDEX", None)
    _wire(monkeypatch, t1r, tmp_path, cache, s)
    monkeypatch.setattr(sys, "argv", ["t1", "--fetched-on", "2026-11-03"])
    t1r.main()
    state = [json.loads(l) for l in (tmp_path / "state.jsonl").read_text(
        encoding="utf-8").splitlines()]
    assert state[-1]["last_date"] == s[298][0]          # never the forming bar
    periods = [json.loads(l) for l in (tmp_path / "tel.jsonl").read_text(
        encoding="utf-8").splitlines() if '"period_end"' in l]
    basis = periods[-1]["running_score_basis"]
    assert basis["tail_exclusion"]["S-PLANT"]["bars_excluded"] == 1
    from adaptive_apex.testing import holder_restatement as hr
    consumed = [json.loads(l) for l in (tmp_path / hr.STORE_CONSUMED).read_text(
        encoding="utf-8").splitlines()]
    assert consumed and all(r["trusted"] is True for r in consumed)
    assert max(r["date"] for r in consumed) == s[298][0]


# ------------------------------------------------------------- the gate

def test_the_gate_declares_r24():
    sys.path.insert(0, str(REPO / "tools"))
    import r24_conformance as r24
    decl = r24.read_r24(str(REPO / "scripts" / "mc_cl482_forward_trusted_prefix.py"))
    assert r24.conforms(decl) == []


def test_the_gate_reads_green_on_a_small_run():
    import scripts.mc_cl482_forward_trusted_prefix as g
    res = g.run_seed(3, 2)
    inv = g.invariants(res)
    assert all(inv[k] for k in ("I1", "I3", "I4", "I6", "I7", "I8")), res["rates"]
