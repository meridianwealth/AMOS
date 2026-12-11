"""CL-1070 (F199): the point-in-time replay ledger records the timing permutation it promises.

THE GAP (research/R-CL1070-replay-ledger-timing.md): `pit_replay.replay_judged` computed
`block["timing"]` (`timing_report`) and then called `record_replay(...)` without `timing=`, so every
row of `data/trials/pit_replays.jsonl` read `"timing": null` (297 of 297 on 2026-12-11), against the
module docstring's part 4 ("... permutation p, the candidate basis"). A relook's block, read from the
ledger's first look (CL-977), carried no timing at all.

THE MECHANISM: the look's ledger row carries the SAME timing report its judged block carries, and a
relook's block carries the first look's recorded timing, or says in words that the first look recorded
none (never a silent absence).

Plants are RED on HEAD 396a94dc; the twins are GREEN on HEAD and after. Every ledger is a temp file.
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


def _ledger(tmp_path):
    return [json.loads(l) for l in (tmp_path / "pit_replays.jsonl").read_text().splitlines()]


@pytest.mark.parametrize("indexed", [False, True], ids=["ledger-read", "ledger-index"])
def test_plant_the_ledger_row_carries_the_blocks_timing(tmp_path, indexed):
    """RED on HEAD: the block held the permutation p, the ledger row held null."""
    idx = pr.ReplayLedgerIndex() if indexed else None
    b = pr.replay_judged(**_kw(tmp_path, _series(), looks=idx))
    assert b["state"] == "replayed", b
    assert isinstance(b["timing"], dict) and "p_value" in b["timing"], b["timing"]
    row = _ledger(tmp_path)[0]
    assert row["timing"] is not None, "the ledger row dropped the permutation the block computed"
    assert row["timing"] == json.loads(json.dumps(b["timing"], default=str))


def test_plant_an_errored_permutation_is_recorded_as_its_error(tmp_path, monkeypatch):
    """RED on HEAD: a timing report that failed reads on the ledger exactly as on the block,
    an error with its reason, never null (null was every row, so it told a reader nothing)."""
    monkeypatch.setattr(pr, "timing_skill", lambda **kw: (_ for _ in ()).throw(ValueError("planted")))
    b = pr.replay_judged(**_kw(tmp_path, _series()))
    assert b["state"] == "replayed" and "error" in b["timing"], b
    assert _ledger(tmp_path)[0]["timing"] == b["timing"]


@pytest.mark.parametrize("indexed", [False, True], ids=["ledger-read", "ledger-index"])
def test_plant_a_relook_carries_the_first_looks_recorded_timing(tmp_path, indexed):
    """RED on HEAD: a relook's block (CL-977, read from the ledger's first look) had no timing."""
    s = _series()
    idx = pr.ReplayLedgerIndex() if indexed else None
    first = pr.replay_judged(**_kw(tmp_path, s, looks=idx))
    second = pr.replay_judged(**_kw(tmp_path, s, looks=idx))
    assert second["state"] == "already_replayed", second
    assert second.get("timing") == _ledger(tmp_path)[0]["timing"]
    assert second["timing"]["p_value"] == first["timing"]["p_value"]


def test_plant_a_relook_of_a_row_written_without_timing_says_so(tmp_path):
    """RED on HEAD: a first look recorded before CL-1070 (timing null) must read UNRECORDED with
    its reason on the relook block, never as a missing key or a bare None."""
    s = _series()
    pr.replay_judged(**_kw(tmp_path, s))
    p = tmp_path / "pit_replays.jsonl"
    row = _ledger(tmp_path)[0]
    row["timing"] = None
    p.write_text(json.dumps(row, sort_keys=True) + "\n", encoding="utf-8")
    second = pr.replay_judged(**_kw(tmp_path, s))
    assert second["state"] == "already_replayed", second
    t = second.get("timing")
    assert isinstance(t, dict) and t.get("state") == pr.TIMING_UNRECORDED, t
    assert "CL-1070" in t.get("reason", ""), t
    assert "p_value" not in t


def test_twin_record_replay_called_without_timing_writes_null_as_before(tmp_path):
    """GREEN on HEAD and after: `record_replay`'s own contract is unchanged for its other callers
    (scripts/mc_pit_replay.py): no timing given, null written; a timing given, written as given."""
    s = _series()
    pr.replay_judged(**_kw(tmp_path, s))
    base = _ledger(tmp_path)[0]
    import scripts.run_specifications as rs
    from adaptive_apex.research.pit_replay import replay_window, judged_positions, Admissibility
    assert base["look_number"] == 1
    other = tmp_path / "other.jsonl"
    res = replay_window(strategy_id="S2", family=FAMILY, instrument="X.US",
                        candidate=dict(rs.GRIDS[FAMILY][1]), candidate_basis="pre-registered",
                        series=s, dev_n=int(0.75 * (len(s) - rs.WARMUP)), cost_side=0.0005,
                        positions=judged_positions(FAMILY, dict(rs.GRIDS[FAMILY][1]), s),
                        regime_labels=_labels(s),
                        admissibility=pr.admissibility(None, first_look_on=None, first_look_id=None),
                        replay_store_dir=str(tmp_path / "store"))
    assert pr.record_replay(other, res, replay_on="2026-11-20")["timing"] is None
    assert pr.record_replay(other, res, replay_on="2026-11-21", relook=True,
                            timing={"p_value": 0.5})["timing"] == {"p_value": 0.5}
    assert Admissibility  # imported name exists


def test_twin_one_look_per_window_is_unchanged(tmp_path):
    """GREEN on HEAD and after: one look recorded, a second refused as a relook, no new row."""
    s = _series()
    pr.replay_judged(**_kw(tmp_path, s))
    second = pr.replay_judged(**_kw(tmp_path, s))
    assert second["state"] == "already_replayed" and second["looks_on_record"] == 1
    assert len(_ledger(tmp_path)) == 1
