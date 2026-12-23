"""F03 / CL-814, R-CL814-2 RULED (A) by Hussain, verbatim "yes" (ledger note
d374390f, under addendum 1421): each legacy pass is judged TWICE on the same
day, through the same judge and series, at the decision close and at the
worst executable fill (two counted looks). It WAITS only when a door of its
OWN legacy judgement (the `g1_doors` its pass row records, plus KC4) passes at
the decision close and fails at the fill. Research:
`research/R-CL814-2-attributable-pair.md` (READY; gate
`scripts/mc_cl814_2_attributable_pair.py`).

PLANTS (RED before the build, which looked once and held on any computed
fail): a legacy door that flips at the fill waits; a door added since (the
cross-rule KC4 door) that flips does NOT; both looks are counted in the pool.
TWIN (GREEN before and after): a pass that holds at both prices is unchanged."""

from __future__ import annotations

import json
import types
from pathlib import Path

import pytest

from adaptive_apex.research import convention_recheck as cr
from adaptive_apex.research import fill_convention as fc
from adaptive_apex.research import holdout_discipline as hd
from adaptive_apex.research import trial_registry as tr

REPO = Path(__file__).resolve().parents[1]
SERIES = [(f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}", 100.0 + i) for i in range(300)]
LEGACY_DOORS = {"sample_sufficiency": "PASSED", "kc1_risk_gate": "PASSED",
                "kc2_return_floor": "PASSED", "kc3_fragility": "PASSED"}


@pytest.fixture(autouse=True)
def _scripts_on_path(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO / "scripts"))


def _pass(**over):
    r = {"strategy_id": "S-BG-1", "family": "breakout", "instrument": "AMD.US",
         "run_on": "2026-08-30", "final_pass": True, "kc4_pass": True,
         "g1_doors": dict(LEGACY_DOORS)}
    r.update(over)
    return r


def _pool(tmp):
    p = tmp / "pool.jsonl"
    tr.register(p, tr.Trial(trial_id="S-BG-1", date="2026-08-30",
                            trial_type=tr.TrialType.EPISODE, strategy_id="S-BG-1",
                            family="breakout", instrument_bar_size="AMD.US 1d",
                            basis="spawned from shape 'breakout' via shape-family-map-2 "
                                  "(cutoff 2026-08-25); origin mechanism-cited: x",
                            route="sweep"))
    return p


def _fake_loop(tmp, pool, *, close, fill, kc4_close=True, kc4_fill=True):
    """`close` / `fill`: the door states the judge computes at each price."""
    calls = {"judge": 0, "spawn": 0, "plans": []}

    def spawn(path, *, strategy_id, spawned_on, shape, family, route, instrument,
              bar_size, origin, **kw):
        calls["spawn"] += 1
        tr.register(path, tr.Trial(trial_id=strategy_id, date=spawned_on,
                                   trial_type=tr.TrialType.EPISODE,
                                   strategy_id=strategy_id, family=family,
                                   instrument_bar_size=f"{instrument} {bar_size}",
                                   basis=f"spawned from shape '{shape}'; origin {origin}: x",
                                   route=route))
        return types.SimpleNamespace(strategy_id=strategy_id, route=route)

    def judge_survivor(sid, family, sym, s, labels, cost, trips, cand, run_on, pool_ids,
                       note, *, discipline, fill_plan, judged_object, **kw):
        calls["judge"] += 1
        calls["plans"].append(fill_plan)
        assert sid in pool_ids, "each look is registered before the judge reads"
        assert discipline.decision == hd.BOUND_REJUDGE
        doors, kc4 = (close, kc4_close) if fill_plan is None else (fill, kc4_fill)
        computes = kc4 and all(v == "PASSED" for v in doors.values())
        final, cn = hd.clamp(discipline, computes)
        return final, {"strategy_id": sid, "final_pass": final, "kc4_pass": kc4,
                       "g1_doors": dict(doors), "holdout_discipline": {"clamp_note": cn}}

    venue_plan = types.SimpleNamespace(convention=lambda: fc.NEXT_OPEN, tag="venue")
    lb = types.SimpleNamespace(
        REPO=tmp, POOL=str(pool), STATE=tmp / "data" / "loop_state",
        prepare_instrument=lambda spec, **kw: types.SimpleNamespace(
            series=list(SERIES), cost=0.003, cost_source="registry", cost_basis="b"),
        filtered_labels=lambda rows: {r["ts"]: "L" for r in rows},
        rs=types.SimpleNamespace(SINGLE={"breakout": lambda s, i, p, pos: 1 if i % 5 else 0},
                                 WARMUP=100),
        spawn=spawn, E_COMMON={}, E_FIELDS={},
        # F17 / CL-1625 (2026-12-23): the §E fields of the params a look runs
        e_fields_for=lambda f, c: {},
        _judge_fill_plan=lambda sym, s, iv, run_on: venue_plan,
        cross_rule_pool=lambda **kw: None, judge_survivor=judge_survivor,
        TURNOVER={}, BARS_PER_YEAR={"1d": 252})
    return lb, calls


def _run(tmp, close, fill, monkeypatch, **kw):
    import run_convention_recheck as rcr
    monkeypatch.setattr(rcr, "readings", lambda *a, **k: {fc.NEXT_CLOSE: 0.02,
                                                           fc.NEXT_OPEN: -0.01})
    ls = tmp / "data" / "loop_state"
    ls.mkdir(parents=True, exist_ok=True)
    (ls / "bg_passes.jsonl").write_text(json.dumps(_pass()) + "\n", encoding="utf-8")
    lb, calls = _fake_loop(tmp, _pool(tmp), close=close, fill=fill, **kw)
    out = rcr.run("2026-11-20", root=tmp, lb=lb,
                  owed=[{"strategy_id": "S-BG-1", "instrument": "AMD.US",
                         "family": "breakout", "interval": "1d", "venue": "ibkr",
                         "why": cr.NEVER}],
                  frozen={"S-BG-1": {"N": 20}},
                  universe={"AMD.US": ("equities", {"symbol": "AMD.US"})}, pool=lb.POOL)
    store = tmp.joinpath(*cr.STORE)
    rows = [json.loads(x) for x in store.read_text(encoding="utf-8").splitlines()]
    return out, rows, lb, calls


def test_plant_a_legacy_door_that_flips_at_the_fill_waits(tmp_path, monkeypatch):
    fill = dict(LEGACY_DOORS, kc3_fragility="FAILED")
    out, rows, lb, calls = _run(tmp_path, LEGACY_DOORS, fill, monkeypatch)
    assert out[0]["outcome"] == cr.WAITS
    assert rows[0]["attributed_doors"] == ["kc3_fragility"]
    assert "kc3_fragility" in cr.wait_reason(_pass(), rows)


def test_plant_kc4_counts_as_a_door_of_the_legacy_judgement(tmp_path, monkeypatch):
    out, rows, lb, calls = _run(tmp_path, LEGACY_DOORS, LEGACY_DOORS, monkeypatch,
                                kc4_close=True, kc4_fill=False)
    assert out[0]["outcome"] == cr.WAITS and rows[0]["attributed_doors"] == ["kc4"]


def test_plant_a_door_added_since_the_pass_does_not_hold_it(tmp_path, monkeypatch):
    """The cross-rule KC4 door is on no legacy row; its flip is not the fill's
    case for this pass (step 3 of the note)."""
    close = dict(LEGACY_DOORS, kc4_cross_rule="PASSED")
    fill = dict(LEGACY_DOORS, kc4_cross_rule="FAILED")
    out, rows, lb, calls = _run(tmp_path, close, fill, monkeypatch)
    assert out[0]["outcome"] == cr.HOLDS and rows[0]["attributed_doors"] == []


def test_plant_a_door_that_fails_at_both_prices_is_the_judges_drift_not_the_fill(
        tmp_path, monkeypatch):
    both = dict(LEGACY_DOORS, sample_sufficiency="FAILED")
    out, rows, lb, calls = _run(tmp_path, both, both, monkeypatch)
    assert out[0]["outcome"] == cr.HOLDS


def test_plant_both_looks_are_counted_in_the_pool_close_first(tmp_path, monkeypatch):
    out, rows, lb, calls = _run(tmp_path, LEGACY_DOORS, LEGACY_DOORS, monkeypatch)
    assert calls["judge"] == 2 and calls["spawn"] == 2
    assert [t.trial_id for t in tr.read(lb.POOL)] == ["S-BG-1", "S-BG-1-CC", "S-BG-1-CR"]
    assert calls["plans"][0] is None, "the decision-close look is the legacy fill"
    assert calls["plans"][1].convention() == fc.NEXT_OPEN
    r = rows[0]
    assert r["rechecked_close_as"] == "S-BG-1-CC" and r["rechecked_as"] == "S-BG-1-CR"
    assert "judged_close" in r and "judged" in r
    assert "d374390f" in r["ruling"]


def test_twin_a_pass_that_holds_at_both_prices_is_unchanged(tmp_path, monkeypatch):
    out, rows, lb, calls = _run(tmp_path, LEGACY_DOORS, LEGACY_DOORS, monkeypatch)
    assert out[0]["outcome"] == cr.HOLDS
    assert cr.wait_reason(_pass(), rows) is None


def test_attribution_reads_only_the_legacy_row_and_names_absent_doors():
    row = _pass(g1_doors={"drawdown_envelope": "PASSED", "kc3_fragility": "PASSED"})
    close = {"g1_doors": {"kc3_fragility": "PASSED"}, "kc4_pass": True}
    fill = {"g1_doors": {"kc3_fragility": "FAILED"}, "kc4_pass": True}
    att, absent = cr.attribute(row, close, fill)
    assert att == ["kc3_fragility"] and absent == ["drawdown_envelope"]
