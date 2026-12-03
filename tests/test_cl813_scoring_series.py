"""F57 / CL-813 — R-F57-1 option (H), split by purpose, built PROVISIONAL.

BH-ISUS-001's T1 paper twin is scored on the TRADE ROUTE (ISUS.LSE adjusted,
GBX = GBP/100), re-based from admission; T0 and the held book keep the
research object SPY.US. Research: research/R-CL813-isus-proxy-experiments.md
(READY on tools/ask_readiness.py; step 4 MET at f7bea4e7 / 2b8a7885).

Plants are RED on HEAD 010d9311; twins are GREEN on HEAD and after.
"""
import json

import pytest

from adaptive_apex.testing import t0_parity


def _closes(start_px, n, step, first="2026-01-0"):
    out, px = [], start_px
    for i in range(n):
        d = f"2026-01-{i + 1:02d}"
        out.append((d, px))
        px *= step
    return out


def _rows(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


# ------------------------------------------------------------ declaration

def test_plant_isus_scores_on_the_trade_route():
    """PLANT: T1's scoring series for ISUS is the route, with its tag."""
    spec, tag = t0_parity.scoring_spec("ISUS")
    assert spec["symbol"] == "ISUS.LSE"
    assert spec["field"] == "adjusted_close"
    assert tag == "ISUS.LSE"


def test_twin_research_object_unchanged_for_t0_and_held_book():
    """TWIN: T0 and the held book's co-movement keep SPY.US (H's other half)."""
    assert t0_parity.research_symbol("ISUS") == ("SPY.US", True)
    assert t0_parity.series_spec("ISUS")["symbol"] == "SPY.US"


def test_plant_undeclared_instrument_scores_on_itself_untagged():
    """An instrument with no declaration scores as before: no spec, no tag."""
    assert t0_parity.scoring_spec("BTC-USD") == (None, None)


# ------------------------------------------------------------ the engine

def _step(tmp_path, series, tag, **kw):
    from adaptive_apex.testing.t1_paper import step_paper
    return step_paper(tmp_path / "state.jsonl", tmp_path / "tele.jsonl",
                      strategy_id="BH-X", family="buy_and_hold",
                      instrument="X", params={}, series=series,
                      cost_side=0.001, start_after="2026-01-02",
                      **({"series_tag": tag} if tag is not None else {}), **kw)


def test_plant_a_new_scoring_series_rebases_from_admission(tmp_path):
    """PLANT: a leg stepped on another series than its prior re-bases: its
    equity path is the fresh replay on the new series, from admission, never
    the old position marked against the new series' prices."""
    old = _closes(600.0, 10, 1.01)          # USD-like level
    new = _closes(6000.0, 12, 0.995)        # GBX-like level, falling
    _step(tmp_path, old, None)
    got = _step(tmp_path, new, "NEW.LSE")
    fresh_dir = tmp_path / "fresh"
    fresh_dir.mkdir()
    want = _step(fresh_dir, new, "NEW.LSE")
    assert got["equity"] == pytest.approx(want["equity"])
    assert got["equity"] < 1.0
    tele = _rows(tmp_path / "tele.jsonl")
    seam = [r for r in tele if r.get("shape") == "series_rebase"]
    assert len(seam) == 1 and seam[0]["scored_series"] == "NEW.LSE"
    assert seam[0]["from_series"] is None
    trades = [r for r in tele if r.get("shape") == "trade"]
    assert trades[-1]["scored_series"] == "NEW.LSE"


def test_twin_same_series_continues_and_untagged_is_unchanged(tmp_path):
    """TWIN: the same tag continues idempotently; no marker is written."""
    s = _closes(100.0, 10, 1.01)
    a = _step(tmp_path, s, None)
    b = _step(tmp_path, s, None)
    assert a["equity"] == b["equity"]
    tele = _rows(tmp_path / "tele.jsonl")
    assert not [r for r in tele if r.get("shape") == "series_rebase"]
    assert all("scored_series" not in r for r in _rows(tmp_path / "state.jsonl"))


# ------------------------------------------------------------ the readers

def test_plant_bar_path_stands_on_one_series(tmp_path):
    """PLANT: after a re-base the path holds only the new series' bars; an
    old-series bar on a date the new calendar lacks does not survive."""
    from adaptive_apex.testing.forward_exposure import bar_path
    rows = [
        {"strategy_id": "BH-X", "last_date": "2026-01-05", "equity": 1.05,
         "bar_equity": [["2026-01-04", 1.04], ["2026-01-05", 1.05]]},
        {"strategy_id": "BH-X", "last_date": "2026-01-05", "equity": 0.98,
         "scored_series": "NEW.LSE",
         "bar_equity": [["2026-01-03", 0.99], ["2026-01-05", 0.98]]},
    ]
    assert bar_path(rows, "BH-X") == [("2026-01-03", 0.99), ("2026-01-05", 0.98)]


def test_twin_bar_path_untagged_unchanged():
    from adaptive_apex.testing.forward_exposure import bar_path
    rows = [{"strategy_id": "S", "last_date": "2026-01-04", "equity": 1.0,
             "bar_equity": [["2026-01-04", 1.0]]},
            {"strategy_id": "S", "last_date": "2026-01-05", "equity": 1.1,
             "bar_equity": [["2026-01-05", 1.1]]}]
    assert bar_path(rows, "S") == [("2026-01-04", 1.0), ("2026-01-05", 1.1)]


def test_plant_superseded_trades_are_history():
    """PLANT: a trade reader keeps only the current series' T1 trades; a
    marker with no new trade after it still retires the old ones."""
    from adaptive_apex.testing.series_seam import on_current
    tele = [
        {"shape": "trade", "stage": "T1", "strategy_id": "BH-X", "decided_on": "2026-01-03"},
        {"shape": "period", "strategy_id": "BH-X"},
        {"shape": "series_rebase", "strategy_id": "BH-X", "scored_series": "NEW.LSE",
         "from_series": None},
        {"shape": "trade", "stage": "T1", "strategy_id": "BH-X", "decided_on": "2026-01-04",
         "scored_series": "NEW.LSE"},
        {"shape": "trade", "stage": "T1", "strategy_id": "BH-Y", "decided_on": "2026-01-03"},
        {"shape": "trade", "stage": "T1", "strategy_id": "BH-Z", "decided_on": "2026-01-02"},
        {"shape": "series_rebase", "strategy_id": "BH-Z", "scored_series": "Z.LSE",
         "from_series": None},
    ]
    kept = on_current(tele)
    ids = [(r["strategy_id"], r.get("shape"), r.get("decided_on")) for r in kept]
    assert ("BH-X", "trade", "2026-01-03") not in ids
    assert ("BH-X", "trade", "2026-01-04") in ids
    assert ("BH-X", "period", None) in ids          # other shapes pass through
    assert ("BH-Y", "trade", "2026-01-03") in ids   # untouched leg
    assert ("BH-Z", "trade", "2026-01-02") not in ids


def test_plant_t1_runner_reads_the_scoring_series():
    """PLANT (wiring): the T1 runner loads each daily leg from
    `scoring_spec` and hands the engine its tag."""
    src = (t0_parity.__file__.rsplit("adaptive_apex", 1)[0]
           + "scripts/t1_paper_run.py")
    text = open(src, encoding="utf-8").read()
    assert "scoring_spec(inst)" in text
    assert "series_tag=" in text
