"""F211 / CL-780: the SHIPPED graders catch a stalled regime input, pinned.

CL-780 says a stalled cross-asset panel and a long regime seed gap are
"recorded and graded or alerted by nothing". The four steps
(`research/R-CL780-regime-stall-ungraded.md`, READY at 74aa4ba4) found the
mechanism already there and owed PROOF, not a new grader:

  (b) B3 - ALIVE (`adaptive_apex/health/checkers/alive.py`) grades the panel
      STORE `data/loop_state/cross_asset_panel.json`. P1: a planted stall reads
      AMBER at the first look past the deadline and RED within two more looks;
      its twin, written before every look, is GREEN. P2: B3's one assumption,
      that a refresh finding no new day leaves the panel file unwritten (a
      rewrite there would make a stalled store look fresh, pre-mortem 2).
  (c) C3 - HC.freshness (`adaptive_apex/data_vendors/freshness.py`) grades the
      seed's cache series. P4: a 78-day-stale sidecar reads stale, a one-day
      one does not. P5: `regime_loop.read_daily`'s default path IS that graded
      cache reader (`regime_proposals.load_series`), and an injected loader
      bypasses it (so the recorder is not called vacuously).

Each pins the gate `scripts/mc_cl780_regime_stall_r2.py` (results 74aa4ba4)
so a later change to the grader, the refresh, or the seed reader goes RED in
the suite and not only in a gate nobody re-runs. The plants grade the
CONDITION, so they also cover a DEAD loop that writes no rows at all, which
grading the `panel-stalled` rows or `seed_gap_days` could never cover.
"""
from __future__ import annotations

import os
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
for p in (REPO, REPO / "scripts", REPO / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import mc_cl780_regime_stall_r2 as G  # noqa: E402

SEEDS = [780, 20261120, 61120]  # the gate's fixed seeds and its 2026-11-20 fresh seed


@pytest.mark.parametrize("seed", SEEDS)
def test_p1_plant_a_stalled_panel_store_goes_amber_then_red(seed, tmp_path):
    r = G.p1(seed, str(tmp_path))
    deadline = r["plant"]["deadline"]
    # Dated correction 2026-12-11 (F20 / CL-1247, session A10): 4.284 was the deadline under the XmR rule
    # over every spacing, as the gate read it at 74aa4ba4. CL-1247's A1 exclusion replay, RULED by Hussain
    # (ledger addendum 1687, built 66a92c57), admits only spacings inside the limit in force, which gives
    # 1.643 days on this plant's history; the criterion below (AMBER at the first look past the deadline,
    # RED within two more, GREEN before) is unchanged and holds on all three seeds.
    assert deadline == pytest.approx(1.643, abs=0.01)
    assert r["first_past_deadline"] is not None
    assert r["first_amber"] == r["first_past_deadline"]
    assert r["first_red"] is not None
    assert r["first_red"] <= r["first_past_deadline"] + 2
    before = [l for l in r["plant"]["looks"] if l["day"] < r["first_past_deadline"]]
    assert before and all(l["outcome"] == "GREEN" for l in before)


@pytest.mark.parametrize("seed", SEEDS)
def test_p1_twin_a_panel_written_before_every_look_stays_green(seed, tmp_path):
    r = G.p1(seed, str(tmp_path))
    assert [l["outcome"] for l in r["twin"]["looks"]] == ["GREEN"] * 10


def test_p2_plant_a_refresh_rewriting_its_unchanged_path_moves_the_file(tmp_path):
    r = G.p2(str(tmp_path))
    assert r["plant"]["file_touched"] is True


def test_p2_twin_the_shipped_refresh_leaves_an_unchanged_panel_unwritten(tmp_path):
    r = G.p2(str(tmp_path))
    assert r["twin"]["first_written"] is True
    assert r["twin"]["second_unchanged"] is True
    assert r["twin"]["file_touched"] is False


def test_p4_plant_a_78_day_stale_seed_series_reads_stale():
    assert G.p4()["plant"]["stale"] is True


def test_p4_twin_a_one_day_old_seed_series_reads_fresh():
    assert G.p4()["twin"]["stale"] is False


def test_p5_plant_the_seed_default_path_is_the_graded_cache_reader():
    r = G.p5()
    assert r["calls"] == [(["BTC-USD"], "2026-11-20")]


def test_p5_twin_an_injected_loader_bypasses_the_cache_reader(monkeypatch):
    import regime_loop as RL
    import adaptive_apex.research.regime_proposals as RP
    calls, injected = [], []
    monkeypatch.setattr(RP, "load_series",
                        lambda *a, **k: calls.append(a) or {"series": {}})

    def loader(instruments, **kw):
        injected.append(list(instruments))
        return {"series": {}, "missing": [], "readings": {}}
    RL.read_daily(["BTC-USD"], "2026-11-20", loader=loader)
    assert calls == [] and injected == [["BTC-USD"]]
