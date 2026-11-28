"""F27 / CL-986: a door-only RECORD claim (CL-942) is never ALONE, even under an ALONE cluster.

`alone` was taken from the cluster (F21 and F19 are marked alone), not from the units claimed, so A3's two-line door
landing for an F21 row waited on A11's unrelated fx_candle.py hold and, waiting, reserved against every new claim
(CL-701), blocking A2's and A11's claims for hours (measured 2026-11-20). Research: the CL-986 section of
research/R-CL942-door-lines-record-claim.md.

PLANTS (RED on the base): a door-only claim under an ALONE cluster is granted past an unrelated holder, is
recorded not-alone, and a waiting one does not reserve against a peer's unrelated claim. TWINS: a BUILD claim
under the same ALONE cluster still waits on that holder, and a door-only claim still waits on a holder of the
same door constant.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402

FC_MOD = "adaptive_apex/health/benchmark.py::module::FAULT_CLASS"
CL_MOD = "tools/fold_clusters.py::module::CLUSTERS"
ALONE_KEY = "F21-GOVERNANCE-TOOLING"


def _world(monkeypatch):
    from tools import fold_claim as TOOL
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import sanction_ladder as LAD
    from tools import fold_clusters as FC

    class C:
        key = ALONE_KEY
        alone = True
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "live_standing", lambda *a, **k: None)
    monkeypatch.setattr(TOOL, "_cluster", lambda key: C if key == ALONE_KEY else None)
    monkeypatch.setattr(TOOL, "_behind_note", lambda repo: None)
    monkeypatch.setattr(TOOL.SC, "rev", lambda *a, **k: "f" * 40)
    monkeypatch.setattr(FC, "ruling_blocked", lambda q, live=None: {})
    return TOOL


def _claim(TOOL, tmp_path, led, session, units, cluster=ALONE_KEY):
    argv = ["claim", cluster, "--session", session]
    for u in units:
        argv += ["--fn" if "::" in u else "--file", u]
    return TOOL.main(argv, repo=str(tmp_path), ledger=led, queue_ids=set(), deferred_ids=set())


def _peer_holds(led, units, session="A11", cluster="F14-VENDOR-FETCH-AND-TIME"):
    FCL.claim(led, session, cluster, units, on="2026-11-20")


def test_cl986_plant_a_door_only_claim_under_an_alone_cluster_passes_an_unrelated_holder(tmp_path, monkeypatch,
                                                                                          capsys):
    TOOL = _world(monkeypatch)
    led = str(tmp_path / "claims.jsonl")
    _peer_holds(led, ["adaptive_apex/series/fx_candle.py::read"])
    rc = _claim(TOOL, tmp_path, led, "A3", [FC_MOD, CL_MOD])
    out = capsys.readouterr().out
    assert rc == 0, out
    row = FCL.load(led)[-1]
    assert row["verb"] == "claim" and row["session"] == "A3" and row["alone"] is False


def test_cl986_plant_a_waiting_door_only_claim_reserves_nothing_unrelated(tmp_path, monkeypatch, capsys):
    """A door-only claim that waits (a peer holds FAULT_CLASS) is not ALONE, so a third session's unrelated claim
    is granted past it - the hours-long block of 2026-11-20."""
    TOOL = _world(monkeypatch)
    led = str(tmp_path / "claims.jsonl")
    _peer_holds(led, [FC_MOD], session="A5", cluster="F21-OTHER")
    rc = _claim(TOOL, tmp_path, led, "A3", [FC_MOD, CL_MOD])
    assert rc == 2                                            # waits on A5's FAULT_CLASS, rightly
    st = FCL.fold(FCL.load(led))
    assert st.waiting[("A3", ALONE_KEY)].get("alone") is False
    FCL.claim(led, "A2", "F03-DATA-GATE-GATES-NOTHING", ["adaptive_apex/series/first_bar.py"], on="2026-11-20")
    assert FCL.load(led)[-1]["verb"] == "claim"


def test_cl986_twin_a_build_claim_under_the_alone_cluster_still_waits_on_any_holder(tmp_path, monkeypatch, capsys):
    TOOL = _world(monkeypatch)
    led = str(tmp_path / "claims.jsonl")
    _peer_holds(led, ["adaptive_apex/series/fx_candle.py::read"])
    rc = _claim(TOOL, tmp_path, led, "A3", [FC_MOD, CL_MOD, "tools/fold_pending/stage_slice.py"])
    assert rc == 2, capsys.readouterr().out
    assert FCL.load(led)[-1]["alone"] is True


def test_cl986_twin_a_door_only_claim_still_waits_on_a_holder_of_the_same_constant(tmp_path, monkeypatch, capsys):
    TOOL = _world(monkeypatch)
    led = str(tmp_path / "claims.jsonl")
    _peer_holds(led, [CL_MOD], session="A5", cluster="F21-OTHER")
    rc = _claim(TOOL, tmp_path, led, "A3", [FC_MOD, CL_MOD])
    assert rc == 2, capsys.readouterr().out
