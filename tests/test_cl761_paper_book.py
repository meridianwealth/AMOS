"""F195 / CL-761: the silent paper book. `adaptive_apex/health/paper_book.py`.

Every planted row is built with the engine's own `classify_leg_step` and
`period_exposure`, in the real period-row shape, so a test cannot pass on a
word the engine would not write. Each fault plant has a healthy twin on the
same path.
"""
import datetime as dt
import pathlib
import subprocess
import sys

import pytest

from adaptive_apex.health import paper_book as pb
from adaptive_apex.testing import forward_exposure as fe

REPO = pathlib.Path(__file__).resolve().parents[1]
D0 = dt.date(2026, 11, 2)                                  # a Monday


def day(k):
    return (D0 + dt.timedelta(days=k)).isoformat()


def row(sid, period_end, as_of, status, why):
    return {"shape": "period", "strategy_id": sid, "period_end": period_end,
            "stage": "T1",
            "exposure": fe.period_exposure([(sid, status, why)], as_of=as_of)}


def stepped(sid, nights, *, bars_until=None, never=False, trade_on=()):
    """Rows for one strategy over `nights` cycles: a bar every night up to
    `bars_until` (all nights when None), none at all when `never`."""
    out, last = [], None
    for k in range(nights):
        bar = (not never) and (bars_until is None or k <= bars_until)
        if bar:
            last = day(k)
        st, why = fe.classify_leg_step(
            {"bars_this_step": 1 if bar else 0,
             "trades_this_step": 1 if (bar and k in trade_on) else 0,
             "last_date": last}, as_of=day(k), asset_class=None)
        out.append(row(sid, last or day(k), day(k), st, why))
    return out


def by_cycle(*books):
    """Interleave per-strategy row lists into file (cycle) order."""
    rows = [r for b in books for r in b]
    return sorted(rows, key=lambda r: r["exposure"]["as_of"])


# ------------------------------------------------------------------- faults

def test_a_leg_whose_bars_stop_is_raised_from_its_latest_word():
    rows = by_cycle(stepped("S-A", 9, bars_until=0), stepped("S-B", 9))
    f = pb.judge_faults(rows)
    assert f["state"] == "AMBER"
    assert [x["strategy_id"] for x in f["raised"]] == ["S-A"]
    assert f["raised"][0]["word"] == fe.STALE
    assert "no new bar for" in f["raised"][0]["reasons"][0]


def test_the_period_word_of_that_leg_reads_quiet_which_is_why_the_latest_word_is_read():
    """The plant's whole point: the STALE rows are filed under the old bar
    date, where the period's word stays QUIET."""
    rows = stepped("S-A", 9, bars_until=0)
    assert {r["period_end"] for r in rows} == {day(0)}
    assert fe.period_word([fe.exposure_of(r) for r in rows]) == fe.QUIET
    assert fe.exposure_of(rows[-1]) == fe.STALE


def test_twin_a_book_that_keeps_getting_bars_reads_green():
    f = pb.judge_faults(by_cycle(stepped("S-A", 9), stepped("S-B", 9)))
    assert f["state"] == "GREEN" and f["raised"] == [] and f["admitting"] == []


def test_a_fault_is_named_on_its_first_fault_night_and_not_before():
    a, b = stepped("S-A", 9, bars_until=0), stepped("S-B", 9)
    first = next(k for k, r in enumerate(a) if fe.exposure_of(r) in fe.FAULTS)
    assert pb.judge_faults(by_cycle(a[:first], b[:first]))["state"] == "GREEN"
    assert pb.judge_faults(by_cycle(a[:first + 1], b[:first + 1]))["state"] == "AMBER"


def test_an_admission_is_graced_for_the_stale_limit_and_raised_after_it():
    assert pb.GRACE_DAYS == fe.STALE_AFTER_DAYS["default"]
    for nights in range(1, pb.GRACE_DAYS + 2):             # nights 1..6
        f = pb.judge_faults(by_cycle(stepped("HOLD-N", nights, never=True),
                                     stepped("S-B", nights)))
        assert f["state"] == "GREEN", nights
        assert f["admitting"] == ["HOLD-N"]
    f = pb.judge_faults(by_cycle(stepped("HOLD-N", pb.GRACE_DAYS + 2, never=True),
                                 stepped("S-B", pb.GRACE_DAYS + 2)))
    assert f["state"] == "AMBER" and f["admitting"] == []
    assert "since admission" in f["raised"][0]["reasons"][0]


def test_the_grace_reads_no_text_and_covers_only_a_leg_that_never_had_a_bar():
    # a leg with one bar on its first night whose bars then stop is NOT graced:
    # it goes STALE on night 6, inside 6 nights of its first row or not
    rows = by_cycle(stepped("S-A", 7, bars_until=0), stepped("S-B", 7))
    f = pb.judge_faults(rows)
    assert f["state"] == "AMBER" and f["admitting"] == []


@pytest.mark.parametrize("kind", ["BLOCKED", "STUCK"])
def test_blocked_and_stuck_are_never_graced(kind):
    if kind == "BLOCKED":
        st, why = fe.classify_leg_step(None, as_of=day(0), asset_class=None,
                                       blocked_reason="planted: no price")
    else:
        st, why = fe.classify_leg_step({"pending_expired": {"reason": "planted"}},
                                       as_of=day(0), asset_class=None)
    assert st == kind
    f = pb.judge_faults([row("HOLD-N", day(0), day(0), st, why)])
    assert f["state"] == "AMBER" and f["raised"][0]["word"] == kind


def test_a_strategy_with_no_row_on_the_newest_cycle_is_counted_not_raised():
    old = stepped("S-OLD", 3, bars_until=0)                # stops being stepped
    f = pb.judge_faults(by_cycle(old, stepped("S-B", 9)))
    assert f["state"] == "GREEN" and f["not_stepped"] == 1


def test_rows_without_an_exposure_word_are_unmeasured_not_green():
    f = pb.judge_faults([{"shape": "period", "strategy_id": "S-A",
                          "period_end": day(0)}])
    assert f["state"] == "UNMEASURED"


# ------------------------------------------------------------------ drought

def expo(per_day_legs, trades=()):
    """[(day, sid, traded)] with `per_day_legs` legs a day; `trades` holds
    (day index, leg index)."""
    out = []
    for k, n in enumerate(per_day_legs):
        for i in range(n):
            out.append((day(k), f"S-{i:02d}", (k, i) in trades))
    return out


RATES = {f"S-{i:02d}": 0.05 for i in range(12)}


def test_a_book_that_never_trades_is_filed_on_the_replay_arm_and_unjudged_on_its_own():
    e = expo([12] * 6)                                     # 72 quiet leg-days at 0.05
    g = pb.judge_drought(e, RATES, arm=pb.REPLAY)
    assert g["state"] == "AMBER" and g["run"] == 72 and g["chance"] < 0.05
    assert pb.judge_drought(e, RATES, arm=pb.OWN)["state"] == "UNMEASURED"


def test_twin_the_same_book_with_a_trade_on_its_newest_day_reads_green():
    g = pb.judge_drought(expo([12] * 6, trades={(5, 0)}), RATES, arm=pb.REPLAY)
    assert g["state"] == "GREEN" and g["run"] == 0 and g["chance"] == 1.0


def test_the_run_files_only_once_its_chance_is_under_the_bound():
    # (1 - 0.05)^58 = 0.0511 and ^59 = 0.0485: the bound is crossed at 59
    base = expo([1], trades={(0, 0)})
    quiet = [(day(1 + k), "S-00", False) for k in range(59)]
    assert pb.judge_drought(base + quiet[:58], RATES)["state"] == "GREEN"
    assert pb.judge_drought(base + quiet, RATES)["state"] == "AMBER"


def test_a_leg_with_no_replay_rate_is_judged_on_the_books_own_share():
    e = expo([2] * 10, trades={(0, 0)})                    # S-00 rated, S-01 not
    g = pb.judge_drought(e, {"S-00": 0.05})
    assert g["fallback"] == 9                              # S-01's nine quiet days
    assert g["own_share"] == pytest.approx(2 / 22)


def test_hold_legs_are_not_in_the_drought():
    rows = by_cycle(stepped("HOLD-X", 5), stepped("BH-Y", 5), stepped("S-A", 5))
    assert {s for _, s, _ in pb.exposures(rows)} == {"S-A"}


def test_exposures_read_a_trade_from_any_row_of_the_period():
    rows = stepped("S-A", 3, trade_on=(1,))
    assert pb.exposures(rows) == [(day(0), "S-A", False), (day(1), "S-A", True),
                                  (day(2), "S-A", False)]


def test_the_cumulative_leg_files_a_book_trading_far_below_its_replay_rate():
    # 600 leg-days at 0.05 expect 30 trades; 14 are seen, the last on the newest day
    trades = {(k, 0) for k in range(37, 50)} | {(49, 1)}
    e = expo([12] * 50, trades=trades)
    plain = pb.judge_drought(e, RATES)
    both = pb.judge_drought(e, RATES, cumulative=True)
    assert plain["state"] == "GREEN" and plain["run"] == 0
    assert both["state"] == "AMBER" and both["cum_chance"] < 0.05


def test_twin_the_cumulative_leg_is_quiet_on_a_book_at_its_replay_rate():
    trades = {(k, k % 12) for k in range(0, 50, 2)} | {(49, 0)}      # 26 of 30 expected
    g = pb.judge_drought(expo([12] * 50, trades=trades), RATES, cumulative=True)
    assert g["state"] == "GREEN" and g["cum_chance"] > 0.05


def test_replay_rates_are_two_trade_bars_per_closed_round_trip():
    assert pb.TRADE_BARS_PER_ROUND_TRIP == 2
    r = pb.rates_from_metrics({"S-A": {"trades": 187, "n_bars": 9212},
                               "S-B": {"trades": 0, "n_bars": 100},
                               "S-C": {"trades": 5, "n_bars": 0},
                               "S-D": {"trades": None, "n_bars": 10}, "S-E": "x"})
    assert r == {"S-A": pytest.approx(2 * 187 / 9212), "S-B": 0.0}
    assert pb.rates_from_metrics(None) == {}


def test_an_unknown_arm_is_refused():
    with pytest.raises(ValueError):
        pb.judge_drought([], {}, arm="median")


# ----------------------------------------------------------------- receipts

def test_receipts_amber_plant_and_its_shadow_cap():
    rows = by_cycle(stepped("S-A", 9, bars_until=0), stepped("S-B", 9))
    loud = pb.paper_book_receipts("2026-11-10", rows=rows, rates=RATES)
    assert [r.question_id for r in loud] == list(pb.QUESTIONS)
    assert loud[0].outcome == "AMBER" and "S-A STALE" in loud[0].detail
    capped = pb.paper_book_receipts("2026-11-10", rows=rows, rates=RATES,
                                    shadow=pb.QUESTIONS)
    assert capped[0].outcome == "SKIPPED"
    assert "would read AMBER" in capped[0].detail and "S-A STALE" in capped[0].detail


def test_receipts_twin_green_and_never_red():
    rows = by_cycle(stepped("S-A", 9, trade_on=(8,)), stepped("S-B", 9))
    got = pb.paper_book_receipts("2026-11-10", rows=rows, rates=RATES)
    assert [r.outcome for r in got] == ["GREEN", "GREEN"]


def test_the_drought_receipt_says_which_leg_fired():
    dead = [r for i in range(12) for r in stepped(f"S-{i:02d}", 8)]
    got = pb.paper_book_receipts("2026-11-10", rows=by_cycle(dead), rates=RATES)[1]
    assert got.outcome == "AMBER"
    assert "quiet beyond chance" in got.detail and "fewer trades than its replay" in got.detail


def test_an_absent_store_is_unmeasured_on_both_questions(tmp_path):
    got = pb.paper_book_receipts("2026-11-10", str(tmp_path))
    assert [r.outcome for r in got] == ["SKIPPED", "SKIPPED"]
    assert all("UNMEASURED" in r.detail for r in got)


def test_the_store_readers_read_a_planted_root(tmp_path):
    import json
    d = tmp_path / "data" / "tester"
    d.mkdir(parents=True)
    rows = by_cycle(stepped("S-A", 9, bars_until=0), stepped("S-B", 9))
    (d / "telemetry.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows)
        + json.dumps({"shape": "exposure", "strategy_id": "S-A"}) + "\n",
        encoding="utf-8")
    (d / "strategy_metrics.json").write_text(
        json.dumps({"metrics": {"S-A": {"trades": 10, "n_bars": 1000}}}),
        encoding="utf-8")
    assert len(pb.read_rows(str(tmp_path))) == len(rows)
    assert pb.replay_rates(str(tmp_path)) == {"S-A": pytest.approx(0.02)}
    got = pb.paper_book_receipts("2026-11-10", str(tmp_path))
    assert got[0].outcome == "AMBER"


# ------------------------------------------------------------------- wiring

def test_the_nightly_asks_both_questions_in_shadow_form():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    assert "paper_book_receipts" in src
    assert all(f'"{q}" in in_shadow' in src for q in pb.QUESTIONS)


def test_the_detector_gate_claims_both_questions_and_they_can_shadow():
    from adaptive_apex.health import detector_changes as dc
    regs = [r for r in dc.CHANGES if set(pb.QUESTIONS) & set(r.questions)]
    assert len(regs) == 1 and set(regs[0].questions) == set(pb.QUESTIONS)
    assert regs[0].can_shadow is True
    assert not set(pb.QUESTIONS) & set(dc.unclaimed_questions(str(REPO)))


def test_the_v10_master_names_both_questions():
    text = (REPO / "amos_health_checker_v10.yaml").read_text(encoding="utf-8")
    assert all(q in text for q in pb.QUESTIONS)
    assert "adaptive_apex/health/paper_book.py" in text


# --------------------------------------------------------------------- gate

@pytest.mark.parametrize("flag,part", [("--plant-period-keyed", "CF(ii) FAIL"),
                                       ("--plant-no-grace", "CF(iii) FAIL")])
def test_the_gates_fault_plants_turn_their_criterion_red(flag, part):
    r = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "mc_cl761_paper_book.py"),
         "--seed", "7", "--worlds", "6", flag],
        capture_output=True, text=True, cwd=str(REPO), timeout=600)
    assert r.returncode == 1, r.stdout[-600:] + r.stderr[-600:]
    assert part in r.stdout and r.stdout.strip().endswith("RED")


def test_the_gates_record_carries_the_preregistered_decision():
    import json
    rec = json.loads((REPO / "artifacts" / "mc_cl761_paper_book.json")
                     .read_text(encoding="utf-8"))
    assert rec["prereg"] == "a033a8e7" and rec["seeds"] == [20261119, 20261120]
    assert rec["decision"]["recommended_design_holds"] is True
    assert rec["decision"]["drought"].startswith("rule 1")
    assert rec["decision"]["cumulative_leg"] == "rule 4: the cumulative leg raises"
    assert pb.DROUGHT_ARM == pb.REPLAY and pb.DROUGHT_CUMULATIVE is True
