"""F20 / CL-1247, R-CL1247-2 round 2 (PROVISIONAL): arm E with the warm-up judged once (EW) and a settle
after an admitted change of cadence (ES). research/R-CL1247-2-round2-four-steps.md; gate
scripts/mc_cl1247_3_round2.py, record artifacts/mc_cl1247_alive_deadline/run4.json (ADOPT EWS).

Plants fail on arm E as shipped at 82441c7a; twins hold on both."""
from __future__ import annotations

import importlib.util
import pathlib
import random

from adaptive_apex.health.checkers import alive

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _deadline(xs, tmp_path):
    b = alive.AliveBaselines(root=str(tmp_path))
    b.samples["s"] = list(xs)
    return b.deadline("s")


def _daily(n, start=0):
    return [1.0 + 0.1 * (((i + start) * 7) % 3 - 1) for i in range(n)]


def test_plant_an_outage_among_a_stores_first_spacings_does_not_widen_its_deadline(tmp_path):
    # the live shape of bg_regime_proposals.jsonl: a 41.19 d first spacing, then a daily writer
    xs = [41.19] + _daily(28)
    d = _deadline(xs, tmp_path)
    assert d is not None and d < 2.0, d


def test_plant_a_warm_up_outage_after_a_short_start_is_judged_too(tmp_path):
    # the live shape of the universe stores: 0.08, 0.2, then a 29.4 d gap, then daily
    xs = [0.08, 0.2, 29.4] + _daily(40)
    d = _deadline(xs, tmp_path)
    assert d is not None and d < 2.0, d


def test_plant_after_an_admitted_change_the_new_cadence_is_not_held_out():
    r = alive.EscalationReplay()
    # a weekly writer whose cadence halves, with the night-to-night wobble a skipped look gives: arm E
    # as shipped held 16.0 x 4 out against a limit still built on the 7-day cadence (11.70 d)
    for x in [7.0, 8.0, 7.0, 7.0, 6.0, 7.0] * 2 + [14.0] * 3 + [16.0, 16.0, 11.0] * 2:
        r.feed(x)
    assert r.excluded == [] and r.run == [], (r.excluded, r.run)
    assert r.limit() > 14.0


def test_twin_a_store_with_no_early_outage_reads_the_plain_limit(tmp_path):
    xs = _daily(40)
    assert _deadline(xs, tmp_path) == alive.xmr_limit(xs)


def test_twin_the_warm_up_waits_for_six_judged_spacings():
    r = alive.EscalationReplay()
    for x in [41.19] + _daily(alive.PROVISIONAL_FLOOR - 1):
        r.feed(x)
    assert r.limit() == alive.xmr_limit(r.keep)


def test_twin_an_outage_after_the_warm_up_is_still_held_out(tmp_path):
    xs = _daily(30) + [21.0] + _daily(20, start=1)
    d = _deadline(xs, tmp_path)
    assert d is not None and d < 2.0, d


def test_the_library_replay_is_the_gates_ews_arm():
    gate = _load("_mc_cl1247_3", "scripts/mc_cl1247_3_round2.py")
    rng = random.Random(1247)
    for _ in range(300):
        base = rng.choice([1.0, 7.0, 1.4])
        xs = [base * (1 + rng.uniform(-0.2, 0.2)) for _ in range(rng.randint(3, 60))]
        for _ in range(rng.randint(0, 3)):
            xs.insert(rng.randrange(len(xs) + 1), rng.uniform(5, 41))
        if rng.random() < 0.3:
            xs += [2 * base] * rng.randint(3, 12)
        a, g = alive.EscalationReplay(), gate.Rep(warm=True, settle=True)
        for x in xs:
            a.feed(x)
            g.feed(x)
            assert a.limit() == g.limit(), xs
