"""F118 / CL-586: mc_f93 prices what was known at its pin, and LISTS what arrived after it.

The gate crashed with CostScheduleAbsent (009150.KO, effective 2026-11-04) on every promotion: I2 priced
every IBKR instrument the registry holds as of KNOWN (2026-10-26), and the decision priced the LIVE T2
book. Both are the CL-460 shape, a pinned date with a live input. Now I2/I4 price only instruments with
a schedule in force and recorded by KNOWN, the decision prices the book frozen from the gate's own GREEN
record, and the newer members are listed, never priced. An unreadable input is UNMEASURED, never GREEN.

RED plant: the registry instrument registered after the pin (the row's own 009150.KO), which the pre-fix
gate priced and crashed on. GREEN twin: I2 runs to a verdict on the same registry.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "scripts"))

import pytest  # noqa: E402

import mc_f93_fx_conversion as gate  # noqa: E402
from adaptive_apex.execution import cost_registry as cr  # noqa: E402
from adaptive_apex.governance import live_root as LR  # noqa: E402


def test_an_instrument_registered_after_the_pin_is_listed_and_never_priced():
    """RED plant: 009150.KO's schedule is effective 2026-11-04, after KNOWN."""
    reg = cr.build_default_registry()
    assert "009150.KO" in gate.ibkr_after_pin(reg)
    assert "009150.KO" not in gate._ibkr(reg)
    with pytest.raises(cr.CostScheduleAbsent):
        gate._r(reg, "009150.KO", "BUY", 5000.0)


def test_i2_reaches_a_verdict_on_the_registry_that_crashed_it():
    """GREEN twin: the same registry, I2 runs and holds."""
    assert gate.i2() is True


def test_the_decision_prices_the_book_frozen_from_the_green_record():
    rec = json.load(open(os.path.join(HERE, "artifacts", "mc_f93_fx_conversion",
                                      "run_r928_seed20261026.json"), encoding="utf-8"))
    pinned = gate.pinned_book()
    keys = ("id", "instrument", "ccy", "kind", "lo", "hi", "size_assumed")
    assert [{k: s[k] for k in keys} for s in pinned] == rec["decision"]["strategies"]


def _store(root, ids):
    t = root / "data" / "tester"
    t.mkdir(parents=True)
    (t / "t2_status.json").write_text(json.dumps({"status": {i: {"budget": {}} for i, _ in ids}}),
                                      encoding="utf-8")
    (t / "strategy_metrics.json").write_text(json.dumps({"metrics": {}}), encoding="utf-8")
    (t / "registry.jsonl").write_text("".join(json.dumps({"strategy_id": i, "instrument": n}) + "\n"
                                              for i, n in ids), encoding="utf-8")


def test_a_live_member_the_pin_lacks_is_listed_as_new(tmp_path):
    _store(tmp_path, [("S-NEW-1", "MSFT.US")])
    out = gate.live_book_since_pin(tmp_path)
    assert out["new"] == ["S-NEW-1"]
    assert len(out["gone"]) == len(gate.pinned_book())


def test_an_unreadable_live_book_is_unmeasured_never_an_empty_list(tmp_path):
    assert "unmeasured" in gate.live_book_since_pin(tmp_path)


def test_no_fx_closes_is_unmeasured_not_a_crash(tmp_path, monkeypatch):
    monkeypatch.setattr(LR, "live_root", lambda *a, **k: tmp_path)
    with pytest.raises(gate.Unmeasured):
        gate._gbpusd()
