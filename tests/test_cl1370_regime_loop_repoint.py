"""F11 / CL-1370: `scripts/regime_loop.py` takes its call from `regime_forecast.RegimePredictor`
(RULED by Hussain, "yes", 2026-12-10).

The PLANT: the loop's call comes from the predictor, carrying the predictor's version and the
components it lacks. RED on HEAD 615f153e: the loop has no `label_call` and no predictor. The
TWIN: on every prefix of a real-shaped series, the fields the loop recorded at HEAD
(`declared_regime`, `information_set`, `as_of_bar`) are the same as HEAD's hand-read
`filtered_labels`. The live-log replay is `scripts/mc_cl1370_regime_loop_repoint.py`."""
from __future__ import annotations

import math
import random
from datetime import date, timedelta

import scripts.regime_loop as RL
from adaptive_apex.runtime import regime_estimator as RE


def _window(n=420, seed=5):
    rng = random.Random(seed)
    px, out = 100.0, []
    for i in range(n):
        px *= math.exp(rng.gauss(0, 0.04 if (i // 60) % 2 else 0.01))
        out.append({"ts": (date(2025, 1, 1) + timedelta(days=i)).isoformat(), "close": px,
                    "source": "eodhd-eod"})
    return out


def _head(window):
    labels = RE.filtered_labels(window)
    if not labels:
        return None
    last = max(labels)
    return (last,) + tuple(labels[last])


def test_plant_the_call_is_the_predictors():
    c = RL.label_call(_window())
    assert c.version == "PREDICTOR-1"
    assert c.provenance["detector"].endswith(RE.LABELLER_VERSION)
    assert set(c.missing) == {"monitor", "forecaster"}
    assert c.fragility is None and c.fragility_basis == "ABSENT"
    assert c.detection.age is not None


def test_twin_head_fields_identical_on_every_prefix():
    w = _window()
    for k in range(250, len(w) + 1):
        c = RL.label_call(w[:k])
        new = None if c is None else (c.computed_at, c.state, c.detection.information_set)
        assert new == _head(w[:k]), k


def test_too_little_history_writes_no_call():
    assert RL.label_call(_window()[:100]) is None
    assert RL.label_call([]) is None
