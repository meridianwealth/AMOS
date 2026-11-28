"""F87 / CL-295 — which bars F59's occasion reads — and D7 §3.2's computed arm
(ratified, ledger addendum 796). Research: `research/R-CL295-occasion-evidence-
window.md`; gate: `scripts/mc_f87_occasion_window.py`.

The PLANT is a stale-evidence world (F59's generator, the drift stopping at
bar 2,300) looked at well after the bounded labeller has absorbed the decline:
the whole history still under-covers, the bars the labeller holds do not. On
HEAD the occasion RAISES a proposal there, which names a value that is wrong
going forward. The TWIN is a material world at the same look, where the
deviation is still present in the labeller's own window: it must raise.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research import regime_proposals as RP  # noqa: E402
from adaptive_apex.runtime.regime_estimator import THRESHOLD_DEPTH_BARS  # noqa: E402

#: The look: the stop bar, plus one labeller depth, plus the warm-up, plus
#: 1,500 bars after absorption. Seeds found by scan (note §5.4): stale 4 has
#: whole-history share 0.202 (significant) and 0.299 over its last 1,008 bars
#: (quiet); material 2 has 0.193 and 0.141 (both significant).
BARS = 2300 + THRESHOLD_DEPTH_BARS + 252 + 1500
PLANT_SEED, TWIN_SEED = 4, 2


def _world(seed, drift, stop):
    import mc_adopt_under_cooldown as M
    return M.world(seed, bars=BARS, drift_per_bar=drift, stop_bar=stop)


@pytest.fixture(scope="module")
def plant():
    return RP.probe_vol_quantile("STALE", _world(PLANT_SEED, -4e-4, 2300))


@pytest.fixture(scope="module")
def twin():
    return RP.probe_vol_quantile("MATERIAL", _world(TWIN_SEED, -2e-4, None))


def test_plant_a_stale_world_raises_no_proposal(plant):
    """RED on HEAD: the whole-history occasion raises on evidence the bounded
    labeller has already absorbed."""
    assert plant["status"] != RP.RAISE, (
        f"raised {plant.get('proposed_value')} on stale evidence: "
        f"{plant['coverage']['realised_share']} over the whole history")
    assert plant["status"] == "STALE_EVIDENCE"


def test_twin_a_material_world_still_raises(twin):
    """GREEN on HEAD and after: a deviation the labeller's own window still
    shows is raised."""
    assert twin["status"] == RP.RAISE
    assert twin["proposed_value"] < twin["current_value"]


# ------------------------------------------------- D7 §3.2: the computed arm

import json  # noqa: E402


def test_the_registered_numbers_are_the_ratified_gates():
    """The window and the spending are the ones addendum 796 ratified, read
    from the gate that derived them, not restated."""
    import mc_adopt_under_cooldown as M
    assert RP.ARM_WINDOW_BARS == M.W_REP == 3767
    assert RP.ARM_COOLDOWN_BARS == RP.ARM_WINDOW_BARS
    assert RP.FAMILY_ALPHA == M.ALPHA
    for k in range(1, 8):
        assert RP.spent_alpha(k) == pytest.approx(M.spent_alpha(k), rel=1e-15)
    with pytest.raises(RP.RegimeProposalMisuse):
        RP.spent_alpha(0)


def test_the_keep_criterion_is_the_gates_replication_test():
    import random
    import mc_adopt_under_cooldown as M
    rng = random.Random(29501)
    for _ in range(300):
        n = rng.choice((60, 200, 900))
        p = rng.choice((0.1, 0.2, 0.3, 0.4))
        stay = rng.choice((0.5, 0.9, 0.97))
        h, x = [], int(rng.random() < p)
        for _ in range(n):
            if rng.random() > stay:
                x = int(rng.random() < p)
            h.append(x)
        for lower in (True, False):
            a = RP.spent_alpha(rng.randint(1, 4))
            got = RP.replication_keep(h, 0.30, proposes_lower=lower, alpha_k=a)["kept"]
            assert got == M.one_sided(h, lower, a)


@pytest.fixture(scope="module")
def arm_record(tmp_path_factory):
    """Two instruments, two sweeps. MAT (material, drift continuing) raises
    after absorption; STALE raises at its first look while its drift is still
    running and the drift then stops. The second sweep fills both windows."""
    import mc_adopt_under_cooldown as M
    W = RP.ARM_WINDOW_BARS
    mat = M.world(TWIN_SEED, bars=BARS + W + 30, drift_per_bar=-2e-4)
    stale = M.world(2, bars=2300 + W + 30, drift_per_bar=-4e-4, stop_bar=2300)
    path = tmp_path_factory.mktemp("arm") / "rec.jsonl"
    s1 = RP.RegimeProposalSeam(path, run_on="2025-11-07")
    s1.step(series_by_instrument={"MAT": mat[:BARS], "STALE": stale[:2300]})
    s2 = RP.RegimeProposalSeam(path, run_on="2036-01-02")
    camp = s2.step(series_by_instrument={"MAT": mat, "STALE": stale})
    rows = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
    return path, rows, camp


def _decided(rows):
    return {r["instrument"]: r for r in rows if r["kind"] == "arm_decided"}


def test_a_raise_opens_a_computed_arm_with_its_numbers_registered(arm_record):
    _, rows, _ = arm_record
    first = [r for r in rows if r["kind"] == "raised" and r["run_on"] == "2025-11-07"]
    assert {r["instrument"] for r in first} == {"MAT", "STALE"}
    for r in first:
        a = r["arm"]
        assert a["opened"] and a["computed"] and not a["adopted"]
        assert a["window_bars"] == RP.ARM_WINDOW_BARS
        assert a["cooldown_bars"] == RP.ARM_COOLDOWN_BARS
        assert a["opened_after"] == r["last_labelled"]
        assert r["labeller_version"] == "FILTERED-2"


def test_the_arm_is_decided_by_the_criterion_both_arms_on_the_record(arm_record):
    """KEPT where the deviation recurs (material), REVERTED where it was
    stale (the drift stopped): mechanical, nothing applied."""
    _, rows, camp = arm_record
    d = _decided(rows)
    assert d["MAT"]["verdict"] == RP.KEPT and d["MAT"]["promotion_candidate"]
    assert d["STALE"]["verdict"] == RP.REVERTED and not d["STALE"]["promotion_candidate"]
    for r in d.values():
        assert r["applied"] is False
        assert set(r["arms"]) == {"incumbent", "proposed"}
        assert r["window_bars"] == RP.ARM_WINDOW_BARS
        assert r["labeller_version"] == "FILTERED-2"
    assert d["MAT"]["arms"]["incumbent"]["share"] < d["STALE"]["arms"]["incumbent"]["share"]
    assert camp["arms"]["decided"] == 2 and camp["arms"]["kept"] == 1


def test_alpha_is_spent_across_instruments_on_one_parameter(arm_record):
    _, rows, _ = arm_record
    d = _decided(rows)
    assert sorted(r["k"] for r in d.values()) == [1, 2]
    for r in d.values():
        assert r["alpha_k"] == pytest.approx(RP.spent_alpha(r["k"]), abs=1e-8)


def test_the_cooldown_holds_the_instrument_after_a_decision(arm_record):
    """The second sweep raises MAT again (its deviation persists) but may not
    open a second arm inside the cooldown."""
    _, rows, _ = arm_record
    again = [r for r in rows if r["kind"] == "raised" and r["run_on"] == "2036-01-02"
             and r["instrument"] == "MAT"]
    assert again, "the material deviation should still raise"
    assert again[0]["arm"]["opened"] is False
    assert again[0]["arm"]["why"].startswith("COOLDOWN")


def test_promotion_is_the_only_human_act_and_needs_a_kept_arm(arm_record, tmp_path):
    import shutil
    src, rows, _ = arm_record
    path = tmp_path / "rec.jsonl"
    shutil.copy(src, path)
    d = _decided(rows)
    kw = dict(by="Hussain", on="2036-01-03", note="test")
    with pytest.raises(RP.RegimeProposalMisuse, match="REVERTED"):
        RP.decide_promotion(path, proposal_id=d["STALE"]["proposal_id"],
                            disposition=RP.PROMOTED, **kw)
    open_id = [r["proposal_id"] for r in rows if r["kind"] == "raised"
               and r["run_on"] == "2036-01-02"][0]
    with pytest.raises(RP.RegimeProposalMisuse):
        RP.decide_promotion(path, proposal_id=open_id, disposition=RP.PROMOTED, **kw)
    assert [c["proposal_id"] for c in RP.promotion_candidates(path)] == [d["MAT"]["proposal_id"]]
    row = RP.decide_promotion(path, proposal_id=d["MAT"]["proposal_id"],
                              disposition=RP.PROMOTED, **kw)
    assert row["kind"] == "promotion" and row["disposition"] == RP.PROMOTED
    with pytest.raises(RP.RegimeProposalMisuse, match="already decided"):
        RP.decide_promotion(path, proposal_id=d["MAT"]["proposal_id"],
                            disposition=RP.DECLINED, **kw)
    assert RP.summarise(RP._jsonl(path))["arms"]["promoted"] == 1


def test_proposal_decide_routes_the_regime_class_and_names_it(arm_record, tmp_path, capsys):
    """The script F59's rows point at decides PROMOTION of the regime class;
    before F87 its `how_to_decide` line sent an RP- id to the universe
    record, which answered 'never raised'."""
    import shutil
    import proposal_decide as PD
    src, rows, _ = arm_record
    path = tmp_path / "rec.jsonl"
    shutil.copy(src, path)
    raised = [r for r in rows if r["kind"] == "raised"]
    assert all("--class regime" in r["how_to_decide"] for r in raised)
    stale_id = _decided(rows)["STALE"]["proposal_id"]
    rc = PD.main(["--class", "regime", "--record", str(path), "--id", stale_id,
                  "--disposition", "promoted", "--by", "H", "--on", "2036-01-03",
                  "--note", "n"])
    assert rc == 2 and "REFUSED" in capsys.readouterr().out
    assert PD.main(["--class", "regime", "--record", str(path), "--list"]) == 0
    assert "KEPT" in capsys.readouterr().out


def test_f59s_old_drifted_world_now_reads_stale_evidence_under_rule_e():
    """DECLARED COST, not hidden (R-F87-1). F59's seam tests used seed 11 at
    drift -0.00015 as "a world that raises". Its whole history deviates
    (0.193), but its own last 1,008 labelled bars read 0.206, adjusted LR 2.34
    against 3.84: partly F60's warm-up residual (stale) and partly a mild
    current under-coverage that rule E does not raise at this length (its
    measured power and latency cost). Those tests now take a stronger drift;
    this pins what happened to the old world so the change stays visible."""
    sys.path.insert(0, str(REPO / "tests"))
    from test_f59_regime_proposals import switching
    p = RP.probe_vol_quantile("DRIFTED", switching(11, drift_per_bar=-0.00015))
    assert p["status"] == RP.STALE_EVIDENCE
    assert p["coverage"]["significant"] and not p["coverage_recent"]["significant"]
    assert p["coverage_recent"]["realised_share"] == pytest.approx(0.206349, abs=1e-6)
