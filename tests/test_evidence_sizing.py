"""Size by evidence, not by count — build order line 13 (item 11), built
2026-09-19 under the never-blocked ruling.

Pins: the Baker-McHale shrink is monotone, bounded and order-free; a flat
path is NO EVIDENCE (never an infinite t); a non-positive edge is sized
ZERO with its evidence shown; the ruled 30 floor is read on the
INFORMATIVE count (the old count floor is fooled by a twin's flat steps
— measured, kept as the comparison); zero-padding cannot move any
figure, exactly; the 2x-Kelly bound rides on every record and its guard
refuses a levered caller; size scales continuously with accumulated
evidence and never exceeds the flat quarter-Kelly; the budget estimator,
the envelope engine, the T2 runner and the nightly are wired; and a
PLANTED T2 runner pass carries evidence on every priced row.
"""

from __future__ import annotations

import importlib.util
import json
import math
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import evidence_sizing as ev            # noqa: E402
from adaptive_apex.testing.budget_estimator import estimate_budget  # noqa: E402
from adaptive_apex.testing.dynamic_envelope import (               # noqa: E402
    EnvelopeMisuse, KELLY_FRACTION, compute_envelope, kelly_fraction)

ON = "2026-09-19"


def _script(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _trades(n, mean=0.01, sd=0.03, seed=1):
    rng = random.Random(seed)
    return [rng.gauss(mean, sd) for _ in range(n)]


def _padded(trades, steps=419, seed=2):
    """The live store's shape: a handful of trades among flat steps."""
    rng = random.Random(seed)
    out = [0.0] * steps
    for i, x in zip(sorted(rng.sample(range(steps), len(trades))), trades):
        out[i] = x
    return out


# ------------------------------------------------------------ the shrink

def test_the_shrink_is_monotone_bounded_and_refuses_nonsense():
    ks = [ev.shrink_factor(t) for t in (0.0, 0.5, 1.0, 3.0, 10.0, 1e6)]
    assert ks[0] == 0.0 and ks == sorted(ks) and ks[-1] < 1.0
    assert ev.shrink_factor(1.0) == pytest.approx(0.5)
    assert ev.shrink_factor(math.inf) == 1.0
    with pytest.raises(EnvelopeMisuse):
        ev.shrink_factor(-0.1)
    with pytest.raises(EnvelopeMisuse):
        ev.shrink_factor(math.nan)


def test_statuses_flat_negative_and_sized_each_say_what_they_are():
    assert ev.evidence_sizing([]).status == ev.NO_EVIDENCE
    flat = ev.evidence_sizing([0.0] * 200)
    assert flat.status == ev.NO_EVIDENCE and flat.t_squared == 0.0
    assert flat.sized_fraction == 0.0 and "never infinite" in flat.basis
    const = ev.evidence_sizing([0.01] * 40)           # variance 0
    assert const.status == ev.NO_EVIDENCE and const.sized_fraction == 0.0
    neg = ev.evidence_sizing(_trades(40, mean=-0.01))
    assert neg.status == ev.NON_POSITIVE and neg.sized_fraction == 0.0
    assert neg.t_squared > 0 and "against" in neg.basis
    ok = ev.evidence_sizing(_trades(60))
    assert ok.status == ev.SIZED and 0 < ok.sized_fraction <= 1.0
    assert ok.shrink == pytest.approx(ok.t_squared / (1 + ok.t_squared))
    assert ok.kelly_multiple == pytest.approx(KELLY_FRACTION * ok.shrink)
    assert "2x-Kelly bound" in ok.bound_statement
    assert ok.two_kelly_bound == pytest.approx(2 * ok.full_kelly)
    # the true edge at which this bet IS 2x Kelly, beside the lower bound
    assert ok.edge_at_two_kelly == pytest.approx(ok.sized_fraction * ok.variance / 2)
    assert ok.edge_lower_95 < ok.mean
    for r in (flat, const, neg, ok):
        assert "2x-Kelly" in r.bound_statement and "Baker & McHale" in r.basis


def test_the_ruled_floor_reads_the_informative_count_and_the_old_one_is_fooled():
    seven = _trades(7)
    padded = _padded(seven)
    new = ev.evidence_sizing(padded)
    assert new.status == ev.UNSIZED_BELOW_FLOOR
    assert new.n == 419 and new.n_informative == 7 and new.sized_fraction == 0.0
    assert "WOULD be" in new.basis and new.shrink > 0     # recorded for the ruling
    # the old count floor: a number (the CAPPED 1.0) on 419 steps, None on 7
    assert kelly_fraction(padded) is not None and kelly_fraction(seven) is None
    assert ev.shrunk_kelly_fraction(padded) is None


def test_zero_padding_cannot_move_any_figure_exactly():
    trades = _trades(45)
    a, b = ev.evidence_sizing(trades), ev.evidence_sizing(_padded(trades))
    assert a.status == b.status == ev.SIZED
    assert (a.shrink, a.t_squared, a.sized_fraction, a.full_kelly, a.mean) == \
        (b.shrink, b.t_squared, b.sized_fraction, b.full_kelly, b.mean)
    assert a.n == 45 and b.n == 419 and a.n_informative == b.n_informative == 45
    assert ev.shrunk_kelly_fraction(trades) == ev.shrunk_kelly_fraction(_padded(trades))


def test_the_two_kelly_guard_refuses_a_levered_caller():
    r = ev.evidence_sizing(_trades(60))
    ev.assert_within_two_kelly(r.sized_fraction, r.full_kelly)      # never on a record
    with pytest.raises(EnvelopeMisuse, match="2x-Kelly"):
        ev.assert_within_two_kelly(2.0 * r.full_kelly + 0.01, r.full_kelly)
    # by construction every sized bet is at most the ruled fraction of Kelly
    assert r.kelly_multiple <= KELLY_FRACTION + 1e-12


def test_size_scales_continuously_with_evidence_and_never_exceeds_the_flat_step():
    base = _trades(480, mean=0.006, sd=0.03, seed=9)
    sized, flat = [], []
    for n in (30, 60, 120, 240, 480):
        r = ev.evidence_sizing(base[:n])
        assert r.status == ev.SIZED
        sized.append(r.sized_fraction)
        flat.append(kelly_fraction(base[:n]))
    # the same series: the shrunk size grows with n and sits under the
    # flat quarter-Kelly at every n (shrink < 1 on finite evidence)
    assert sized == sorted(sized)
    assert all(s <= f for s, f in zip(sized, flat))
    assert ev.evidence_sizing(base).shrink > ev.evidence_sizing(base[:30]).shrink


def test_one_line_counts_statuses_and_names_the_bound():
    recs = [ev.evidence_sizing(_trades(60)).as_record(),
            ev.evidence_sizing(_padded(_trades(7))).as_record(),
            ev.evidence_sizing([0.0] * 10).as_record()]
    line = ev.one_line(recs)
    assert "1 SIZED" in line and "1 UNSIZED_BELOW_FLOOR" in line and "1 NO_EVIDENCE" in line
    assert "bound 2x" in line
    assert ev.one_line([]) == "no sizing records"


# ------------------------------------------------------------ wiring

def _budget(**over):
    kw = dict(strategy_id="S", venue="kraken", declared_side_cost_bps=80.0,
              median_dollar_volume=50_000_000.0, capital_gbp=1000.0,
              forward_returns=_trades(60), current_drawdown=0.0,
              ruled_dd_limit=0.30)
    kw.update(over)
    return estimate_budget(**kw)


def test_the_budget_estimator_sizes_by_evidence_and_carries_it_on_every_branch():
    sized = _budget()
    assert sized.evidence["status"] == ev.SIZED and sized.recommended_gbp is not None
    assert "evidence shrink" in sized.basis and "2x-Kelly bound" in sized.basis
    assert ev.RULED_BASIS in sized.basis and "PROVISIONAL" not in sized.basis   # R-CL466-1
    assert sized.bound.startswith("2x-Kelly bound")
    es = ev.evidence_sizing(_trades(60))
    assert sized.sizing_fraction == pytest.approx(es.sized_fraction, abs=1e-4)
    below = _budget(forward_returns=_padded(_trades(7)))
    assert below.recommended_gbp is None and "pilot only" in below.basis
    assert below.evidence["status"] == ev.UNSIZED_BELOW_FLOOR
    assert below.evidence["n_informative"] == 7 and "7 informative of 419" in below.basis
    against = _budget(forward_returns=_trades(40, mean=-0.01))
    assert against.recommended_gbp is None and against.sizing_fraction == 0.0
    assert against.evidence["status"] == ev.NON_POSITIVE and "AGAINST" in against.basis
    # NOT VIABLE still carries the evidence: it accumulates before a size exists
    nv = _budget(venue="ibkr", declared_side_cost_bps=5.51)
    assert not nv.viable and nv.evidence["status"] == ev.SIZED and nv.bound


def test_the_envelope_engine_sizes_by_evidence_and_leaves_a_padded_twin_at_t1(tmp_path):
    out = compute_envelope(
        tmp_path / "env.jsonl", computed_on=ON,
        book_returns=_trades(200, mean=0.0006, sd=0.008), ladder_ceiling_fraction=1.0,
        class_vols={"spot_equity": 0.01},
        strategies=[{"strategy_id": "S-EVID", "slot_class": "spot_equity",
                     "forward_returns": _trades(60), "current_drawdown": 0.0},
                    {"strategy_id": "S-PAD", "slot_class": "spot_equity",
                     "forward_returns": _padded(_trades(7)), "current_drawdown": 0.0}],
        ruled_dd_limit=0.2)
    by = {s.strategy_id: s for s in out.sizings}
    e = by["S-EVID"]
    assert 0 < e.shrink < 1 and e.t_squared > 0 and e.n_informative == 60
    assert e.size_fraction > 0 and "evidence shrink" in e.reason and "R-CL466-1" in e.reason
    assert "2x-Kelly bound" in e.bound
    assert e.kelly_fraction == pytest.approx(ev.evidence_sizing(_trades(60)).sized_fraction, abs=1e-4)
    p = by["S-PAD"]
    assert p.size_fraction == 0.0 and "T1" in p.reason and p.n_informative == 7
    assert out.slots == {"spot_equity": 1}
    row = json.loads((tmp_path / "env.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert row["sizings"][0]["shrink"] == e.shrink


def _trade(sid, bps, day):
    return {"strategy_id": sid, "fills": [{"qty": 1}],
            "shortfall": {"explicit": bps, "implicit": 0.0}, "run_on": day}


def test_planted_runner_pass_every_priced_row_carries_its_evidence(
        tmp_path, monkeypatch, capsys):
    mod = _script("t2_live_run")
    reg = tmp_path / "registry.jsonl"
    reg.write_text("\n".join(json.dumps(r) for r in [
        {"strategy_id": "P-60", "family": "stretch_reversion",
         "instrument": "CHFZAR.FOREX", "interval": "1d"},
        {"strategy_id": "P-7", "family": "stretch_reversion",
         "instrument": "MXNZAR.FOREX", "interval": "1d"},
    ]) + "\n", encoding="utf-8")
    rng = random.Random(3)
    rows = [_trade("P-60", 12.0 + rng.gauss(0, 0.5), ON) for _ in range(10)]
    rows += [_trade("P-7", 12.0 + rng.gauss(0, 0.5), ON) for _ in range(3)]
    (tmp_path / "telemetry.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    (tmp_path / "parity.jsonl").write_text("\n".join(json.dumps(
        {"strategy_id": s, "verdict": "PARITY_OK"}) for s in ("P-60", "P-7")) + "\n",
        encoding="utf-8")
    (tmp_path / "envelope.json").write_text(json.dumps({"pilot_notional_gbp": 25.0}),
                                            encoding="utf-8")
    # the T1 equity paths: 60 trades among 400 flat steps, and 7 among 419
    def _equity(trades, steps):
        eq, e = [], 1.0
        for r in _padded(trades, steps=steps, seed=11):
            e *= (1 + r)
            eq.append(e)
        return eq
    state = []
    for sid, eq in (("P-60", _equity(_trades(60, seed=21), 400)),
                    ("P-7", _equity(_trades(7, seed=22), 419))):
        # [2026-10-07, L12 CR-FORWARD-EXPOSURE: each planted row now carries
        #  its own bar date. The real store writes `last_date` on EVERY row
        #  (9,383 of 9,383 measured), and the runner now reads one point per
        #  bar date — a dateless row is not an observation. Each planted row
        #  was always meant as one step; the dates say so. No assertion moved.]
        state += [{"strategy_id": sid, "equity": x,
                   "last_date": f"2025-{1 + i // 28:02d}-{1 + i % 28:02d}"}
                  for i, x in enumerate([1.0] + eq)]
    (tmp_path / "t1_state.jsonl").write_text(
        "\n".join(json.dumps(r) for r in state) + "\n", encoding="utf-8")
    out = tmp_path / "t2_status.json"
    monkeypatch.setattr(mod, "REG", reg)
    from tests.t2_screened_world import screened_world  # F03: CL-847, CL-814 (h)
    screened_world(monkeypatch, mod, tmp_path, reg)
    monkeypatch.setattr(mod, "TELEMETRY", tmp_path / "telemetry.jsonl")
    monkeypatch.setattr(mod, "PARITY", tmp_path / "parity.jsonl")
    monkeypatch.setattr(mod, "ENVELOPE", tmp_path / "envelope.json")
    monkeypatch.setattr(mod, "PASSES", tmp_path / "bg_passes.jsonl")
    monkeypatch.setattr(mod, "LIVE_ORDERS", tmp_path / "live_orders.jsonl")
    monkeypatch.setattr(mod, "T1_STATE", tmp_path / "t1_state.jsonl")
    monkeypatch.setattr(mod, "OUT", out)
    monkeypatch.setattr(sys, "argv", ["t2_live_run.py", "--as-of", ON])
    assert mod.main() == 0
    st = json.loads(out.read_text(encoding="utf-8"))["status"]
    b60, b7 = st["P-60"]["budget"], st["P-7"]["budget"]
    # fx at ibkr: the flat fee makes the range NOT VIABLE at GBP1,000 —
    # the evidence rides on the row regardless
    assert b60["evidence"]["status"] == ev.SIZED
    assert b60["evidence"]["n_informative"] == 60 and b60["evidence"]["n"] == 400
    assert 0 < b60["evidence"]["shrink"] < 1
    assert b60["evidence"]["sized_fraction"] <= 2 * b60["evidence"]["full_kelly"]
    assert b60["bound"].startswith("2x-Kelly bound")
    assert b7["evidence"]["status"] == ev.UNSIZED_BELOW_FLOOR
    assert b7["evidence"]["n_informative"] == 7 and "WOULD be" in b7["evidence"]["basis"]
    # the nightly reads the same file: GREEN on the day, the line names the bound
    from adaptive_apex.testing.evidence_sizing import one_line
    line = one_line([b60["evidence"], b7["evidence"]])
    assert "1 SIZED" in line and "1 UNSIZED_BELOW_FLOOR" in line
    capsys.readouterr()


def test_the_nightly_and_the_mc_gate_are_wired_and_the_gate_keeps_its_red_on_record():
    night = (REPO / "adaptive_apex" / "health" / "full_assurance.py").read_text(encoding="utf-8")
    assert "SIZE BY EVIDENCE (item 11)" in night
    block = night.split("_size_by_evidence")[1]
    assert 'question_id="item11.size_by_evidence"' in block
    assert 'outcome="SKIPPED"' in block and '"RED" if broken' in block
    mc = (REPO / "scripts" / "mc_size_by_evidence.py").read_text(encoding="utf-8")
    assert "PRE-REGISTERED" in mc and "RESULT ON THE RECORD" in mc
    assert "VERDICT: RED on the pre-registration" in mc
    art = json.loads((REPO / "artifacts" / "mc_size_by_evidence.json").read_text(encoding="utf-8"))
    assert art["seed"] == 20260916 and art["C"]["ok"] and art["D"]["ok"]
    assert art["BE"]["ok_over_2x_every_cell"] and art["E_construction"]["ok"]
    assert art["C"]["old_count_floor_fooled_rate"] == 1.0
    assert art["C"]["new_floor_fooled_rate"] == 0.0
    # the runner reads the T1 path from a module constant (the planted pass)
    src = (REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    assert "T1_STATE = REPO" in src and "state_path = T1_STATE" in src
