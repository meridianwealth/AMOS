"""F248 / CL-924: EVT-013's persistence window DELAYS a fast change, it does
not DELETE it.

The defect, measured by `scripts/mc_cl918_evt013_noise.py` (records
`artifacts/mc_cl918/gate_seed*.json`, H4): with the window on, a change that
completes in one bar was detected in 0% of replications, because `detect`
refused it on its first bar (one supporting observation) and on the next bar
compared two calls already in the new regime. Note
`research/R-CL924-evt013-persistence-delays.md`.

The RED plant is `test_a_one_bar_change_is_reported_once_confirmed`; its
GREEN twin, on the same path, is
`test_a_one_bar_spike_that_reverts_is_never_reported`.
"""
from __future__ import annotations

import random

from adaptive_apex.runtime import regime_events as EV
from adaptive_apex.runtime.regime_assess import RegimeCall

A = {"RISK_ON_TREND": 0.8, "RISK_OFF_TREND": 0.1, "LOW_VOLATILITY_RANGE": 0.1}
B = {"RISK_ON_TREND": 0.1, "RISK_OFF_TREND": 0.8, "LOW_VOLATILITY_RANGE": 0.1}
#: Between A and B, already labelled RISK_OFF_TREND, 0.25 from A in TV.
HALF = {"RISK_ON_TREND": 0.35, "RISK_OFF_TREND": 0.55,
        "LOW_VOLATILITY_RANGE": 0.1}


def _calls(dists):
    out = []
    for i, d in enumerate(dists):
        ts = f"2026-06-{1 + i % 28:02d}T{i // 28:02d}:00:00+00:00"
        out.append(RegimeCall(distribution=dict(d), computed_at=ts,
                              effective_at=ts))
    return out


def _events(dists, window=None, **kw):
    """Every bar, as `build_rg2_1` calls it: the previous call, and the
    calls up to the new one (all of them, or the last `window`)."""
    calls = _calls(dists)
    fired = []
    for i in range(1, len(calls)):
        lo = 0 if window is None else max(0, i + 1 - window)
        ev = EV.detect(calls[i - 1], calls[i],
                       observations=calls[lo:i + 1], **kw)
        if ev is not None:
            fired.append((i, ev))
    return fired


def _pre_fix_detect(prior, new, observations, threshold=0.10, k=2):
    """The rule as it stood at 131a3e45, frozen here to prove the fix only
    ADDS events: successive pair, refuse below k trailing agreements."""
    tv = EV.total_variation(prior.distribution, new.distribution)
    if set(prior.distribution) == set(new.distribution) and tv < threshold:
        return False
    return EV._supporting(observations, new.declared_regime) >= k


# --- the plant and its twin -------------------------------------------------

def test_a_one_bar_change_is_reported_once_confirmed():
    """RED on 131a3e45: a step from A to B in one bar, held, fired nothing."""
    fired = _events([A] * 5 + [B] * 5)
    assert [i for i, _ in fired] == [6], fired
    ev = fired[0][1]
    assert ev.prior.declared_regime == "RISK_ON_TREND"
    assert ev.new.declared_regime == "RISK_OFF_TREND"
    assert ev.supporting_observations == EV.MIN_SUPPORTING_OBSERVATIONS
    assert ev.total_variation >= EV.TOTAL_VARIATION_THRESHOLD


def test_a_one_bar_spike_that_reverts_is_never_reported():
    """GREEN twin, same path: the spike is refused, and so is its reversion."""
    assert _events([A] * 5 + [B] + [A] * 5) == []


# --- what the mechanism does beyond the plant -------------------------------

def test_the_confirmed_change_is_measured_from_the_regime_it_left():
    """A two-bar change: the event's prior is the last A call, not the
    halfway call, so its distance is the whole move."""
    fired = _events([A] * 5 + [HALF] + [B] * 4)
    assert [i for i, _ in fired] == [6]
    ev = fired[0][1]
    assert ev.prior.distribution == A
    assert abs(ev.total_variation - EV.total_variation(A, B)) < 1e-12


def test_a_confirmed_change_fires_once_and_not_again_while_it_holds():
    assert len(_events([A] * 5 + [B] * 20)) == 1


def test_a_flip_flop_reports_each_confirmed_regime_and_steps_over_spikes():
    seq = [A] * 5 + [B, A, B, B, B, A, A]
    fired = _events(seq)
    assert [(i, e.prior.declared_regime, e.new.declared_regime)
            for i, e in fired] == [
        (8, "RISK_ON_TREND", "RISK_OFF_TREND"),
        (11, "RISK_OFF_TREND", "RISK_ON_TREND")]
    # the first event is measured from the confirmed A run, not the A spike
    assert fired[0][1].prior.computed_at == _calls(seq)[4].computed_at


def test_a_larger_persistence_requirement_delays_by_its_own_length():
    fired = _events([A] * 6 + [B] * 6, min_supporting=3)
    assert [i for i, _ in fired] == [8]


def test_the_criterion_still_decides_not_the_label():
    """A label switch the distribution does not substantiate stays silent,
    confirmed or not (section 21)."""
    near_a = {"RISK_ON_TREND": 0.46, "RISK_OFF_TREND": 0.44,
              "LOW_VOLATILITY_RANGE": 0.10}
    near_b = {"RISK_ON_TREND": 0.44, "RISK_OFF_TREND": 0.46,
              "LOW_VOLATILITY_RANGE": 0.10}
    assert _events([near_a] * 5 + [near_b] * 5) == []


# --- what stays as it was ---------------------------------------------------

def test_without_a_window_nothing_changes():
    fired = _calls([A] * 5 + [B] * 5)
    got = [i for i in range(1, 10) if EV.detect(fired[i - 1], fired[i])]
    assert got == [5]
    assert EV.detect(fired[4], fired[5]).supporting_observations is None


def test_a_window_of_bare_labels_cannot_measure_from_and_stays_as_before():
    calls = _calls([A] * 5 + [B] * 5)
    labels = [c.declared_regime for c in calls]
    got = [i for i in range(1, 10)
           if EV.detect(calls[i - 1], calls[i], observations=labels[:i + 1])]
    assert got == []


def test_named_limit_a_window_too_short_to_show_the_regime_left():
    """A window of 2 holds only the confirming run itself: there is no
    confirmed regime in it to measure from, so nothing new fires. The caller
    sizes the window; `min_supporting + 2` is the smallest that shows a
    one-bar step's regime left."""
    assert _events([A] * 5 + [B] * 5, window=2) == []
    assert [i for i, _ in _events([A] * 5 + [B] * 5, window=4)] == [6]


def test_every_event_the_pre_fix_rule_fired_still_fires_on_the_same_bar():
    rng = random.Random(924)
    states = [A, B, HALF]
    for _ in range(300):
        seq = [rng.choice(states) for _ in range(rng.randint(3, 25))]
        calls = _calls(seq)
        for i in range(1, len(calls)):
            obs = calls[:i + 1]
            if _pre_fix_detect(calls[i - 1], calls[i], obs):
                assert EV.detect(calls[i - 1], calls[i],
                                 observations=obs) is not None, (seq, i)


def test_rg2_1_still_fires_nothing_on_its_one_contrary_observation():
    from adaptive_apex.scenarios.family_regime_builders import build_rg2_1
    rec = build_rg2_1()
    tick = rec.stressor_params["contrary_observation_tick"]
    assert not [e for e in rec.events if tick <= e.tick <= tick + 2]
