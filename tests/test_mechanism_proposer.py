"""CL-34: the mechanism proposer's ledger — register before, score after, tally
per proposer, with a strictly proper score (Gneiting & Raftery 2007)."""

from __future__ import annotations

import pytest

from adaptive_apex.research import mechanism_proposer as MP


def _prop(pid="P1", who="operator", shape="stretch", preds=None):
    return MP.Proposal(
        proposal_id=pid, lead_id="LEAD-CHRW-2026-10-07", proposer=who, shape=shape,
        mechanism="dealers absorb forced selling and are paid to hold it overnight",
        counterparty="index rebalancers forced to sell on a fixed date",
        predictions=tuple(preds if preds is not None else (MP.SidePrediction("the reversal is larger after high-volume days", 0.7),
                                    MP.SidePrediction("the effect is absent in the quietest volume tercile", 0.6))))


def test_register_then_resolve_then_tally(tmp_path):
    led = tmp_path / "p.jsonl"
    MP.register(led, _prop(), date="2026-10-07")
    MP.resolve(led, "P1", {0: True, 1: False}, date="2026-11-07")
    t = MP.tally(led)["operator"]
    # Brier: (0.7-1)^2 = 0.09, (0.6-0)^2 = 0.36 -> mean 0.225, skill 1 - 0.225/0.25 = 0.1
    assert t.n == 2 and abs(t.mean_brier - 0.225) < 1e-12 and abs(t.skill - 0.1) < 1e-12
    assert t.open_predictions == 0


def test_a_mechanism_after_the_holdout_is_refused(tmp_path):
    with pytest.raises(MP.ProposerMisuse):
        MP.register(tmp_path / "p.jsonl", _prop(), date="2026-10-07",
                    holdout_read_on="2026-10-07")


def test_outcomes_must_come_after_registration_and_only_once(tmp_path):
    led = tmp_path / "p.jsonl"
    MP.register(led, _prop(), date="2026-10-07")
    with pytest.raises(MP.ProposerMisuse):
        MP.resolve(led, "P1", {0: True}, date="2026-10-07")
    MP.resolve(led, "P1", {0: True}, date="2026-10-08")
    with pytest.raises(MP.ProposerMisuse):
        MP.resolve(led, "P1", {0: False}, date="2026-10-09")
    with pytest.raises(MP.ProposerMisuse):
        MP.resolve(led, "NOPE", {0: True}, date="2026-10-09")


def test_certainties_and_empty_predictions_are_refused():
    with pytest.raises(MP.ProposerMisuse):
        MP.SidePrediction("the reversal is larger after high-volume days", 1.0)
    with pytest.raises(MP.ProposerMisuse):
        _prop(preds=())


def test_the_brier_score_rewards_the_honest_probability():
    """Strict propriety, checked numerically: with a true rate of 0.7 the
    expected Brier is minimised by stating 0.7 and no other value."""
    def expected(q, truth=0.7):
        return truth * (q - 1) ** 2 + (1 - truth) * q ** 2
    grid = [i / 100 for i in range(1, 100)]
    assert min(grid, key=expected) == 0.7


def test_a_new_shape_proposal_never_reaches_a_screen():
    p = _prop(shape=MP.NEW_SHAPE)
    with pytest.raises(MP.ProposerMisuse):
        MP.to_screen_record(p, instrument="CHRW.US 1D", position="after the hump",
                            window_bars=20, rule="hump")
    rec = MP.to_screen_record(_prop(), instrument="CHRW.US 1D",
                              position="buy the forced sale", window_bars=5, rule="forced_sale")
    assert rec.tier == "known_unknown" and rec.rule == "forced_sale"


def test_origin_credit_is_a_reading_by_marker():
    p = _prop()
    o = MP.origin_reference_for(p, screen_trial_id="SCREEN-X")
    assert MP.uu_origin_credit([o, "background sweep; screen SCREEN-Y; Faber"]) == 1


def test_the_tally_is_per_proposer(tmp_path):
    led = tmp_path / "p.jsonl"
    MP.register(led, _prop("P1", "operator"), date="2026-10-07")
    MP.register(led, _prop("P2", "session"), date="2026-10-07")
    MP.resolve(led, "P2", {0: True}, date="2026-10-08")
    t = MP.tally(led)
    assert t["operator"].n == 0 and t["operator"].mean_brier is None
    assert t["session"].n == 1 and t["session"].open_predictions == 1
