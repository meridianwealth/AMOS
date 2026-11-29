"""CL-977 (F01): a second replay of a judged window must not re-read the holdout.

THE GAP (research/R-CL715-class-dial-holdout.md, section CL-977): `pit_replay.replay_judged` ran
`replay_window` over the whole holdout FIRST and only then counted the replay ledger's prior looks.
On a prior look it returned `state="already_replayed"` carrying the figures it had just recomputed,
and `forward_expectation` reads that state. So the "counted relook, never a re-run" was a re-run,
and its figures (on a series the vendor may have revised since) reached a consumer.

THE MECHANISM: the window key is computed before any computation; on a prior look nothing is
computed, and the block carries the FIRST look's figures as recorded on the replay ledger.

Plants are RED on HEAD c272ff12; the twin is GREEN. Every ledger is a temp file.
"""
from __future__ import annotations

import json
import math
import random
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import pit_replay as pr  # noqa: E402

FAMILY = "ma_cross"


def _series(n=900, seed=7):
    rng, px, out, d = random.Random(seed), 100.0, [], date(2020, 1, 1)
    for i in range(n):
        px *= math.exp(rng.gauss(0.0003, 0.01))
        out.append(((d + timedelta(days=i)).isoformat(), px))
    return out


def _revised(series, from_i, seed=99):
    """Same dates, different holdout prices: a vendor revision of the window."""
    rng = random.Random(seed)
    out, px = list(series[:from_i]), series[from_i - 1][1]
    for d, _ in series[from_i:]:
        px *= math.exp(rng.gauss(-0.0004, 0.015))
        out.append((d, px))
    return out


def _labels(series):
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    return filtered_labels([{"ts": d, "close": p} for d, p in series])


def _kw(tmp_path, series, **over):
    import scripts.run_specifications as rs
    kw = dict(sid="S1", family=FAMILY, instrument="X.US", bar_size="1d", series=series,
              dev_end_i=int(0.75 * (len(series) - rs.WARMUP)) + rs.WARMUP,
              params=dict(rs.GRIDS[FAMILY][1]), candidate_basis="pre-registered",
              cost_side=0.0005, labels=_labels(series),
              pool_path=tmp_path / "pool.jsonl", reservation_path=tmp_path / "res.jsonl",
              ledger_path=tmp_path / "pit_replays.jsonl", run_on="2026-11-20")
    kw.update(over)
    return kw


def _spy(monkeypatch):
    calls = []
    real = pr.replay_window

    def spy(**kw):
        calls.append(kw["strategy_id"])
        return real(**kw)

    monkeypatch.setattr(pr, "replay_window", spy)
    return calls


def _ledger(tmp_path):
    return [json.loads(l) for l in (tmp_path / "pit_replays.jsonl").read_text().splitlines()]


@pytest.mark.parametrize("indexed", [False, True], ids=["ledger-read", "ledger-index"])
def test_plant_a_second_look_runs_no_replay(tmp_path, monkeypatch, indexed):
    """RED on HEAD: the second call re-ran the paper engine over the holdout before it
    found the window on the ledger."""
    s = _series()
    calls = _spy(monkeypatch)
    idx = pr.ReplayLedgerIndex() if indexed else None
    first = pr.replay_judged(**_kw(tmp_path, s, looks=idx))
    second = pr.replay_judged(**_kw(tmp_path, s, looks=idx))
    assert first["state"] == "replayed" and second["state"] == "already_replayed", (first, second)
    assert calls == ["S1"], f"replay_window ran {len(calls)} times; a relook must not compute"
    assert len(_ledger(tmp_path)) == 1


@pytest.mark.parametrize("indexed", [False, True], ids=["ledger-read", "ledger-index"])
def test_plant_a_second_look_carries_the_first_looks_recorded_figures(tmp_path, monkeypatch, indexed):
    """RED on HEAD: after a revision of the window's prices, the second block carried the
    recomputed Sharpe, which forward_expectation reads (_READ_STATES)."""
    import scripts.run_specifications as rs
    s = _series()
    kw1 = _kw(tmp_path, s)
    idx = pr.ReplayLedgerIndex() if indexed else None
    first = pr.replay_judged(**dict(kw1, looks=idx))
    s2 = _revised(s, kw1["dev_end_i"])
    second = pr.replay_judged(**_kw(tmp_path, s2, looks=idx))
    row = _ledger(tmp_path)[0]
    assert second["state"] == "already_replayed", second
    assert (second["window_start"], second["window_end"]) == (row["window_start"], row["window_end"])
    for f in ("paper_sharpe", "paper_net_return", "paper_trades", "window_bars",
              "round_trips_completed", "regimes_spanned"):
        assert second[f] == row[f], (f, second[f], row[f])
    assert second["paper_sharpe"] == first["paper_sharpe"]
    assert second["figures_from"] == "replay ledger, look 1", second.get("figures_from")
    assert second["looks_on_record"] == 1
    assert rs.WARMUP  # the series really is long enough to have a window


def test_plant_cl988_the_ledger_index_counts_one_look_once(tmp_path):
    """CL-988, RED on HEAD: record_replay raised the index's own dict and the index's next
    refresh folded the same appended line, so one look on the ledger read as two."""
    s = _series()
    idx = pr.ReplayLedgerIndex()
    pr.replay_judged(**_kw(tmp_path, s, looks=idx))
    idx.refresh(tmp_path / "pit_replays.jsonl")
    assert len(_ledger(tmp_path)) == 1
    assert list(idx.looks.values()) == [1], idx.looks


def test_twin_a_first_look_is_computed_recorded_and_unchanged(tmp_path, monkeypatch):
    """GREEN on HEAD and after: the first look computes once, records once, and its block
    carries the figures it recorded."""
    s = _series()
    calls = _spy(monkeypatch)
    b = pr.replay_judged(**_kw(tmp_path, s))
    row = _ledger(tmp_path)[0]
    assert b["state"] == "replayed" and b["look_number"] == 1
    assert calls == ["S1"]
    assert b["paper_sharpe"] == row["paper_sharpe"] and b["window_end"] == s[-1][0]
    assert "figures_from" not in b
