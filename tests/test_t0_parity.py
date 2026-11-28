"""T0 shadow parity: recipe drift refused, data revisions caught on
their first bar, and a streak that is a correctness record, not a track
record.

The traps these tests pin (build order P2's DoD):

* **An injected off-by-one is caught on its first bar** — a recorded
  signal that flips on recomputation is a DEFECT_DATA_REVISION with the
  flip named, and the lesson is filed against the runner/data, never
  the recipe.
* **First sight freezes; drift refuses** — a later change to the
  convention params (or the spec hash) cannot silently re-parameterise
  a running strategy.
* **Buy-and-hold computes** — the no-parameter family is constant long.
"""

import json

import pytest

from adaptive_apex.testing.t0_parity import (
    ParityDefect, freeze_params, run_parity)


def _series(n=300, start=100.0):
    from datetime import date, timedelta
    d0 = date(2024, 1, 1)
    return [(str(d0 + timedelta(days=i)),
             start + (i % 7) - 3 + i * 0.01) for i in range(n)]


ARGS = dict(strategy_id="S-T-1", family="breakout", instrument="X.US",
            params={"N": 20, "M": 10}, spec_hash="abc123")


class TestParity:
    def test_a_clean_run_records_the_bar_and_extends_the_streak(self, tmp_path):
        pp, fp = tmp_path / "p.jsonl", tmp_path / "f.jsonl"
        r1 = run_parity(pp, fp, series=_series(300), **ARGS)
        assert r1["verdict"] == "PARITY_OK"
        r2 = run_parity(pp, fp, series=_series(301), **ARGS)
        assert r2["parity_streak"] == 2

    def test_an_injected_flip_is_caught_on_its_first_bar(self, tmp_path):
        pp, fp = tmp_path / "p.jsonl", tmp_path / "f.jsonl"
        run_parity(pp, fp, series=_series(300), **ARGS)
        # tamper the recorded signal — the off-by-one injection
        rows = [json.loads(l) for l in
                pp.read_text(encoding="utf-8").splitlines()]
        rows[-1]["signal"] = 1 - rows[-1]["signal"]
        pp.write_text("\n".join(json.dumps(r) for r in rows) + "\n",
                      encoding="utf-8")
        lessons = tmp_path / "lessons.jsonl"
        r = run_parity(pp, fp, series=_series(301),
                       lessons_path=lessons, **ARGS)
        assert r["verdict"] == "DEFECT_DATA_REVISION"
        assert r["flips"] and r["flips"][0]["date"]
        lesson = json.loads(lessons.read_text().splitlines()[0])
        assert "never the recipe" in lesson["source"]

    def test_param_drift_refuses_instead_of_reparameterising(self, tmp_path):
        fp = tmp_path / "f.jsonl"
        freeze_params(fp, "S-T-1", "breakout", "X.US",
                      {"N": 20, "M": 10}, "abc123")
        with pytest.raises(ParityDefect, match="frozen copy"):
            freeze_params(fp, "S-T-1", "breakout", "X.US",
                          {"N": 40, "M": 10}, "abc123")
        with pytest.raises(ParityDefect, match="frozen copy"):
            freeze_params(fp, "S-T-1", "breakout", "X.US",
                          {"N": 20, "M": 10}, "DRIFTED")

    def test_buy_and_hold_is_constant_long(self, tmp_path):
        r = run_parity(tmp_path / "p.jsonl", tmp_path / "f.jsonl",
                       strategy_id="BH-1", family="buy_and_hold",
                       instrument="X.US", params={}, spec_hash="h",
                       series=_series(300))
        assert r["signal"] == 1 and r["verdict"] == "PARITY_OK"
