"""F43 / CL-873: HC.data.trusted_prefix_reach reads the sweep's trusted-prefix fold.

Every record here is PLANTED (built by `trusted_series.fold` over planted readings), never read from
the live estate, so the verdicts cannot move when the estate improves.
"""
from __future__ import annotations

import json

from adaptive_apex.health import trusted_prefix_reach as R
from adaptive_apex.series import trusted_series as tsx


def _reading(key, state, excluded=0):
    return {"symbol": key.split("@")[0], "interval": key.split("@")[1], "state": state,
            "bars_in": 100, "bars_kept": 100 - excluded, "bars_excluded": excluded,
            "trusted": None if state != "OK" else 100 - excluded,
            "basis": "UTC_GRID" if state == "OK" else None}


def _plant(tmp_path, readings):
    rec = {"run_on": "2026-11-19", "fold": tsx.fold(readings.values()), "readings": readings}
    p = tmp_path / "bg_trusted_prefix.json"
    p.write_text(json.dumps(rec), encoding="utf-8")
    return str(p)


def test_cl873_plant_length_disagreement_on_resampled_cells_reads_amber(tmp_path):
    """The CL-864 shape: the rule stood down on the 4h/8h cells."""
    rd = {"A.CC@1h@binance": _reading("A.CC@1h@binance", "OK", 1),
          "A.CC@4h@binance": _reading("A.CC@4h@binance", "LENGTH_DISAGREES"),
          "A.CC@8h@binance": _reading("A.CC@8h@binance", "LENGTH_DISAGREES")}
    r, v = R.trusted_prefix_reach_receipt("2026-11-19", path=_plant(tmp_path, rd))
    assert r.outcome == "AMBER" and v["disagreeing"] == 2 and v["cells"] == 3
    assert "A.CC@4h@binance" in r.detail and "LENGTH_DISAGREES 2" in r.detail


def test_cl873_twin_every_cell_reached_reads_green(tmp_path):
    """The same path, healthy: every cell reached, some excluding a tail."""
    rd = {"A.CC@1h@binance": _reading("A.CC@1h@binance", "OK", 1),
          "A.CC@4h@binance": _reading("A.CC@4h@binance", "OK", 1),
          "B.US@1d@eodhd": _reading("B.US@1d@eodhd", "OK")}
    r, v = R.trusted_prefix_reach_receipt("2026-11-19", path=_plant(tmp_path, rd))
    assert r.outcome == "GREEN" and v["disagreeing"] == 0


def test_cl873_each_disagreement_state_raises_and_legacy_states_only_count(tmp_path):
    for state in R.DISAGREEMENT_STATES:
        assert state in tsx.READING_STATES
        rd = {"X.US@4h@eodhd": _reading("X.US@4h@eodhd", state)}
        r, _ = R.trusted_prefix_reach_receipt("2026-11-19", path=_plant(tmp_path, rd))
        assert r.outcome == "AMBER", state
    rd = {"L.US@1d@eodhd": _reading("L.US@1d@eodhd", "RECORD_MALFORMED"),
          "M.US@1d@eodhd": _reading("M.US@1d@eodhd", "OK")}
    r, _ = R.trusted_prefix_reach_receipt("2026-11-19", path=_plant(tmp_path, rd))
    assert r.outcome == "GREEN" and "RECORD_MALFORMED 1" in r.detail


def test_cl873_every_unreached_state_is_classified():
    """A new reading state must be put on one side or the other, never fall through."""
    legacy = {"RECORD_ABSENT", "RECORD_MALFORMED", "RECORD_AMBIGUOUS", "FILE_ABSENT",
              "INTERVAL_UNKNOWN"}
    assert set(tsx.UNREACHED_STATES) == set(R.DISAGREEMENT_STATES) | legacy


def test_cl873_an_absent_record_is_unmeasured_not_a_pass(tmp_path):
    r, v = R.trusted_prefix_reach_receipt("2026-11-19", path=str(tmp_path / "none.json"))
    assert r.outcome == "AMBER" and r.detail.startswith("UNMEASURED")


def test_cl873_shadow_reports_what_it_would_raise(tmp_path):
    rd = {"A.CC@4h@binance": _reading("A.CC@4h@binance", "LENGTH_DISAGREES")}
    r, _ = R.trusted_prefix_reach_receipt("2026-11-19", path=_plant(tmp_path, rd), shadow=True)
    assert r.outcome == "SKIPPED" and "would read AMBER" in r.detail
