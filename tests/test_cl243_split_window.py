"""CL-243 — the split window: a fresh split on a `.US` intraday series is read
at its seam, or held, and never served raw.

Pins `series/split_adjust.py`'s seam reading (`witness_shift_at_seam`), its
hold (`PENDING`, `_primary_waits`) and the cut in `adjust`, and the gate's
part S7 (`scripts/mc_f70_data_acts.py`). Every synthetic world is built
here, seeded. One test reads the real cache (TELWY.US, the row's own case)
and skips where the file is absent. Evidence: `research/R-CL243-split-
witness-window.md`.
"""

from __future__ import annotations

import datetime as dt
import math
import pathlib
import random
import subprocess
import sys

import pytest

from adaptive_apex.series import split_adjust as sa
from adaptive_apex.series.seam_repair import Record

REPO = pathlib.Path(__file__).resolve().parent.parent
BPD = 7          # bars a session in these worlds


def _world(days=120, sd=0.004, seed=11, drift_day=None, drift=0.0):
    """Intraday bars, BPD a session, the session-opening bar at 3x sd, and
    the vendor's adjusted daily witness (each day's last clean bar). With
    `drift_day`, that session drifts by `drift` in log from open to close."""
    rng = random.Random(seed)
    d0, lp = dt.date(2021, 1, 4), math.log(80.0)
    dates, px = [], []
    for day in range(days):
        for h in range(BPD):
            lp += rng.gauss(0, sd * (3.0 if h == 0 else 1.0))
            if drift_day is not None and day == drift_day and h > 0:
                lp += drift / (BPD - 1)
            dates.append(f"{(d0 + dt.timedelta(days=day)).isoformat()} {13 + h:02d}:30")
            px.append(math.exp(lp))
    wit = {}
    for d, p in zip(dates, px):
        wit[d[:10]] = p
    return dates, px, wit


def _raw(px, e, ratio):
    return [p * ratio if i < e else p for i, p in enumerate(px)]


def _rec(dates, e, ratio):
    return Record("PLANT.US", dates[e][:10], "2026-10-14", 1.0 / ratio,
                  "split", "test", "B")


def _asof(dates, px, wit, e, n, lag=0):
    """The series as of n sessions at or after bar e, the witness lag
    sessions behind it."""
    cut = e + n * BPD
    days = sorted({d[:10] for d in dates})
    k = days.index(dates[e][:10])
    wend = days[k + n - 1 - lag] if n - 1 - lag >= 0 else days[k - 1]
    return (list(zip(dates[:cut], px[:cut])),
            {d: v for d, v in wit.items() if d <= wend})


E = 80 * BPD     # the event: the opening bar of session 80


# ---------------------------------------------------------------- the gap

def test_the_primary_witness_cannot_read_a_split_in_its_first_four_sessions():
    dates, clean, wit = _world()
    raw = _raw(clean, E, 5.0)
    for n in range(1, 5):
        s, w = _asof(dates, raw, wit, E, n)
        assert sa.witness_shift([d for d, _ in s], [p for _, p in s], w,
                                dates[E][:10]) is None
    s, w = _asof(dates, raw, wit, E, 5)
    assert sa.witness_shift([d for d, _ in s], [p for _, p in s], w,
                            dates[E][:10]) is not None


# ------------------------------------------------------- the seam reading

@pytest.mark.parametrize("ratio", [0.5, 1.25, 2.0, 5.0, 10.0])
def test_the_seam_reading_applies_a_split_from_its_first_session_exactly(ratio):
    dates, clean, wit = _world()
    s, w = _asof(dates, _raw(clean, E, ratio), wit, E, 1)
    a = sa.adjust("PLANT.US", s, [_rec(dates, E, ratio)], witness=w)
    r = a.readings[0]
    assert (r.verdict, r.by, r.bar) == (sa.APPLIED, sa.BY_WITNESS_SEAM, dates[E])
    assert max(abs(math.log(p / c)) for (_, p), c in zip(a.series, clean)) < 1e-9


def test_a_stale_pre_split_last_bar_cannot_make_a_raw_split_read_adjusted():
    """VWDRY.US 2021-05-07: the event day's LAST bar carries the day before's
    price. A per-day last-bar reading reads exactly that bar; the bar median
    outvotes it."""
    dates, clean, wit = _world()
    raw = _raw(clean, E, 5.0)
    raw[E + BPD - 1] = raw[E - 1]
    s, w = _asof(dates, raw, wit, E, 1)
    r = sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)], witness=w).readings[0]
    assert r.verdict == sa.APPLIED and r.bar == dates[E]


def test_an_early_post_split_print_is_read_at_its_own_bar():
    """SMERY.US 2026-06-22 20:00: the post-split price prints on the previous
    session's last bar. The seam is that bar; no window straddles it."""
    dates, clean, wit = _world()
    raw = _raw(clean, E - 1, 2.0)
    s, w = _asof(dates, raw, wit, E, 1)
    r = sa.adjust("PLANT.US", s, [_rec(dates, E, 2.0)], witness=w).readings[0]
    assert (r.verdict, r.bar) == (sa.APPLIED, dates[E - 1])


def test_the_seam_reading_is_never_consulted_where_the_primary_reads(monkeypatch):
    dates, clean, wit = _world()
    def refuse(*a, **k):
        raise AssertionError("the seam reading was consulted")
    monkeypatch.setattr(sa, "witness_shift_at_seam", refuse)
    for ratio, state in ((5.0, "RAW"), (5.0, "ADJ")):
        px = _raw(clean, E, ratio) if state == "RAW" else list(clean)
        s, w = _asof(dates, px, wit, E, 8)
        sa.adjust("PLANT.US", s, [_rec(dates, E, ratio)], witness=w)


def test_the_seam_reading_needs_three_bars_each_side():
    dates, clean, wit = _world()
    raw = _raw(clean, E, 5.0)
    shift, nb, na = sa.witness_shift_at_seam(dates[:E + 2], raw[:E + 2], wit, E)
    assert na == 2 and sa.SEAM_MIN_BARS == 3
    assert abs(shift - math.log(1 / 5.0)) < 0.1


# ---------------------------------------------------------------- the hold

def test_a_split_the_witness_cannot_read_yet_is_held_and_the_series_cut_before_it():
    """A 1.25 split is under the noise floor (log 1.5), so on HEAD the noise
    rule reads it UNDISCRIMINATED and serves it raw."""
    dates, clean, wit = _world()
    raw = _raw(clean, E, 1.25)
    s, w = _asof(dates, raw, wit, E, 2, lag=2)        # the witness ends before the split
    a = sa.adjust("PLANT.US", s, [_rec(dates, E, 1.25)], witness=w)
    assert a.readings[0].verdict == sa.PENDING and a.held == 1
    assert [d for d, _ in a.series] == dates[:E]       # nothing at or after the bar
    assert all(p == q for (_, p), q in zip(a.series, raw))


def test_a_split_the_noise_rule_applies_is_never_held():
    """The hold replaces only a verdict that would serve the jump raw; a
    record the noise rule APPLIES stays applied, as on HEAD."""
    dates, clean, wit = _world()
    s, w = _asof(dates, _raw(clean, E, 5.0), wit, E, 2, lag=2)
    a = sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)], witness=w)
    assert (a.readings[0].verdict, a.readings[0].by) == (sa.APPLIED, sa.BY_NOISE)
    assert len(a.series) == len(s)


def test_an_inconclusive_seam_reading_is_held_not_served_raw():
    """Design C's failure, kept as a regression: the first post-split session
    drifts ~10% open to close, so a one-session median against its close
    reads a 1.25 split outside tolerance. C served it raw; the hold holds."""
    dates, clean, wit = _world(drift_day=80, drift=0.10)
    raw = _raw(clean, E, 1.25)
    s, w = _asof(dates, raw, wit, E, 1)
    a = sa.adjust("PLANT.US", s, [_rec(dates, E, 1.25)], witness=w)
    r = a.readings[0]
    assert r.verdict in (sa.APPLIED, sa.PENDING)
    if r.verdict == sa.PENDING:
        assert len(a.series) <= E
    else:
        assert max(abs(math.log(p / c)) for (_, p), c in zip(a.series, clean)) < 1e-9


def test_the_hold_releases_once_the_primary_witness_reads():
    dates, clean, wit = _world()
    raw = _raw(clean, E, 5.0)
    for n in range(1, 9):
        s, w = _asof(dates, raw, wit, E, n, lag=2)
        r = sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)], witness=w).readings[0]
        need = sa.WITNESS_GAP + 3
        if n - 2 >= need:
            assert r.verdict == sa.APPLIED and r.by == sa.BY_WITNESS
        else:
            assert r.verdict in (sa.APPLIED, sa.PENDING)


def test_an_adjusted_series_is_never_applied_or_changed_and_held_only_while_the_primary_waits():
    dates, clean, wit = _world()
    need = sa.WITNESS_GAP + 3
    for ratio in (0.5, 1.25, 5.0):
        for n in range(1, 8):
            for lag in (0, 1, 2):
                s, w = _asof(dates, clean, wit, E, n, lag)
                a = sa.adjust("PLANT.US", s, [_rec(dates, E, ratio)], witness=w)
                r = a.readings[0]
                assert r.verdict != sa.APPLIED
                assert a.series == s[:len(a.series)]
                if r.verdict == sa.PENDING:
                    assert n - lag < need


def test_no_hold_off_the_witness_path():
    """No witness (non-US daily), or a factor under the witness floor: the
    noise rule decides as on HEAD and nothing is held.
    2026-12-22 (session A7): with LOCATED_STEP on (R-CL1114-1 RULED, ledger addendum 1845) a young
    record under the floor is HELD by the step, by design (research/R-CL1114-1-located-witness.md,
    the young hold: "the size limit was dropped"); the step switched off still holds nothing."""
    dates, clean, wit = _world()
    raw = _raw(clean, E, 1.05)                         # |log| < WITNESS_MIN_LOG
    s, w = _asof(dates, raw, wit, E, 1, lag=2)
    assert sa.adjust("PLANT.US", s, [_rec(dates, E, 1.05)],
                     witness=w, located_step=False).readings[0].verdict != sa.PENDING
    on = sa.adjust("PLANT.US", s, [_rec(dates, E, 1.05)], witness=w).readings[0]
    assert (on.verdict, on.by) == (sa.PENDING, sa.BY_WITNESS_STEP)
    s, _ = _asof(dates, _raw(clean, E, 5.0), wit, E, 1)
    assert sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)],
                     witness=None).readings[0].verdict != sa.PENDING


def test_a_hold_must_end_by_itself():
    """`_primary_waits` is False where the primary's BEFORE side is short -
    it may never read, so nothing waits on it."""
    dates, clean, wit = _world(days=84)
    early = 2 * BPD
    s, w = _asof(dates, _raw(clean, early, 5.0), wit, early, 1)
    assert not sa._primary_waits([d for d, _ in s], [p for _, p in s], w,
                                 dates[early][:10])


def test_the_verdict_and_reading_names_are_declared():
    assert sa.PENDING in sa.RECORD_VERDICTS
    # 2026-12-22: BY_WITNESS_STEP joined with R-CL1114-1's ruling (ledger addendum 1845)
    assert sa.DECIDED_BY == (sa.BY_NOISE, sa.BY_WITNESS, sa.BY_WITNESS_SEAM,
                             sa.BY_WITNESS_UNRESCALED, sa.BY_WITNESS_STEP)


# ------------------------------------- the print from the other side (F70)

def _exact_except(a, clean_by_date, skip=()):
    return all(abs(math.log(p / clean_by_date[d])) < 1e-9
               for d, p in a.series if d not in skip)


def test_a_stale_repeat_after_the_split_is_deleted_and_nothing_else_is():
    """VWDRY.US's shape: the seam session's last bar repeats the day before's
    last price. Applied at its own bar, that print stood a whole split off
    both neighbours - two false returns. It is deleted; every other bar is
    the clean walk."""
    dates, clean, wit = _world()
    raw = _raw(clean, E, 5.0)
    raw[E + BPD - 1] = raw[E - 1]
    a = sa.adjust("PLANT.US", list(zip(dates, raw)), [_rec(dates, E, 5.0)], witness=wit)
    r = a.readings[0]
    assert r.verdict == sa.APPLIED and r.dropped == (dates[E + BPD - 1],)
    assert len(a.series) == len(dates) - 1
    assert _exact_except(a, dict(zip(dates, clean)))
    assert r.as_dict()["dropped"] == [dates[E + BPD - 1]]


def test_a_stale_repeat_at_the_series_end_is_deleted():
    """Read as of the seam session itself, the stale print is the LAST bar:
    no step back exists yet, and the identity is the evidence."""
    dates, clean, wit = _world()
    raw = _raw(clean, E, 5.0)
    raw[E + BPD - 1] = raw[E - 1]
    s, w = _asof(dates, raw, wit, E, 1)
    a = sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)], witness=w)
    assert a.readings[0].dropped == (dates[E + BPD - 1],)
    assert a.series[-1][0] == dates[E + BPD - 2]


def test_a_real_move_at_the_series_end_is_never_deleted():
    """Design 1's false deletion (planted seed 20261540): a real overnight
    gap near the split's size at the live edge, with no repeated price, is
    the market - an unclosed step is never deleted."""
    dates, clean, wit = _world()
    clean = list(clean)
    nxt = E + BPD                       # the next session's opening bar
    for i in range(nxt, len(clean)):
        clean[i] *= 1.12                # +11% overnight, a 1.128 split's size
    raw = _raw(clean, E, 1.128)
    wit = {d[:10]: p for d, p in zip(dates, clean)}
    s, w = _asof(dates, raw, wit, E, 2)
    a = sa.adjust("PLANT.US", s, [_rec(dates, E, 1.128)], witness=w)
    assert a.readings[0].dropped == ()
    assert [d for d, _ in a.series] == [d for d, _ in s][:len(a.series)]


def test_a_closed_round_trip_before_the_placed_bar_is_deleted():
    """Rule 2 alone: placed one session late, the real post-split print the
    scaling took down stands a split below both neighbours and steps back."""
    dates = [f"2021-01-{4 + k // BPD:02d} {13 + k % BPD:02d}:30" for k in range(40 * BPD)]
    rng = random.Random(3)
    px = [100.0 * math.exp(rng.gauss(0, 0.002)) for _ in dates]
    e = math.log(1 / 2.0)
    bj = 30 * BPD
    px[bj - 2] = px[bj - 3] * 0.5       # a post-split print, scaled with the bars before
    assert sa.misplaced_prints(dates, px, bj, e) == [bj - 2]
    px[bj - 1] = px[bj - 2]             # a two-bar run, closed by the placed bar
    assert sa.misplaced_prints(dates, px, bj, e) == [bj - 2, bj - 1]
    px[bj - 2] = px[bj - 1] = px[bj - 3] * 0.8   # not the split's size: kept
    assert sa.misplaced_prints(dates, px, bj, e) == []


# ------------------------------------------- the witness not yet rescaled (CL-261)

def test_a_witness_carrying_the_split_holds_the_record_while_young():
    """CL-261: the vendor has not recomputed its adjusted close yet, so the
    witness IS the raw close and moves with this series. On HEAD both
    readings read ~0 and the raw split read ALREADY_ADJUSTED, served raw
    from its first session. Now it is HELD - cut before the bar - while the
    primary could not read; after that the witness is read as before (the
    stated limit: a vendor lagging past the hold is the same data as a real
    move of the split's size)."""
    dates, clean, _ = _world()
    raw = _raw(clean, E, 5.0)
    lagging = {d[:10]: p for d, p in zip(dates, raw)}       # not rescaled
    for n in (1, 2, 3, 4):
        s, w = _asof(dates, raw, lagging, E, n)
        a = sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)], witness=w)
        r = a.readings[0]
        assert (r.verdict, r.by) == (sa.PENDING, sa.BY_WITNESS_UNRESCALED), n
        assert a.series[-1][0] < dates[E], n
    s, w = _asof(dates, raw, lagging, E, 8)
    assert sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)],
                     witness=w).readings[0].by != sa.BY_WITNESS_UNRESCALED


def test_an_adjusted_series_with_a_real_split_sized_move_is_never_applied():
    """Design 2's failure (planted seed 20261647): an ADJUSTED series moved
    by the split's size on the record's own day, the rescaled witness moved
    with it, and the noise rule applied a split to it once the witness was
    refused. A refused witness now only holds."""
    dates, clean, _ = _world()
    moved = [p * (2.0 if i >= E else 1.0) for i, p in enumerate(clean)]   # +0.69 real
    wit = {d[:10]: p for d, p in zip(dates, moved)}                       # rescaled
    for n in (1, 2, 3, 4, 8, 20):
        s, w = _asof(dates, moved, wit, E, n)
        a = sa.adjust("PLANT.US", s, [_rec(dates, E, 0.5)], witness=w)
        assert a.readings[0].verdict != sa.APPLIED, n
        assert all(v == p for (_, v), (_, p) in zip(a.series, s)), n


def test_a_rescaled_witness_is_never_refused():
    dates, clean, wit = _world()
    assert not sa.witness_unrescaled(wit, dates[E][:10], math.log(1 / 5.0))
    s, w = _asof(dates, _raw(clean, E, 5.0), wit, E, 8)
    assert sa.adjust("PLANT.US", s, [_rec(dates, E, 5.0)],
                     witness=w).readings[0].by == sa.BY_WITNESS


def test_a_witness_move_inside_its_own_noise_is_never_refused():
    """A split under WITNESS_PLACE_K of the witness's daily deviations is an
    ordinary day's move: the witness's move says nothing, so it is trusted
    as before (design 1 held 36 rescaled worlds on that, seed 20261013)."""
    dates, clean, _ = _world(sd=0.03)
    noisy = {d[:10]: p for d, p in zip(dates, clean)}
    days = sorted(noisy)
    k = days.index(dates[E][:10])
    e = math.log(noisy[days[k]] / noisy[days[k - 1]])       # the day's own move
    assert not sa.witness_unrescaled(noisy, days[k], e)


def test_vwdrys_real_stale_print_is_deleted():
    """The real case: VWDRY.US 1h, 5:1 on 2021-05-07; the 19:30 bar repeats
    2021-05-06 19:30 exactly and was served as +1.54 then -1.60."""
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.data_vendors import split_records as srec
    p = md.CACHE / "VWDRY_US_1h.csv"
    st, recs = srec.records_for("VWDRY.US")
    if not p.exists() or not recs:
        pytest.skip("VWDRY.US 1h or its split records are not cached")
    s = md._read_cached(p, lambda rows: [(r["date"], float(r["value"]))
                                         for r in rows if r.get("value")])
    a = sa.adjust("VWDRY.US", s, recs, witness=srec.adjusted_daily_witness("VWDRY.US", s))
    r = next(x for x in a.readings if x.effective_date == "2021-05-07")
    assert r.verdict == sa.APPLIED and "2021-05-07 19:30" in r.dropped
    served = [v for d, v in a.series if "2021-05-06" <= d[:10] <= "2021-05-10"]
    assert max(abs(math.log(b / a_)) for a_, b in zip(served, served[1:])) < 1.0


# ------------------------------------------------- the row's own real case

def test_telwy_5_to_1_is_never_served_raw_in_its_window():
    """TELWY.US 5:1 on 2026-10-07 - CL-243's own measurement read NOT_THE_
    RATIO and a raw log jump of -1.65. As of each of its first sessions, the
    witness 0-2 sessions behind: applied, or held - never raw."""
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.data_vendors import split_records as srec
    p = md.CACHE / "TELWY_US_1h.csv"
    if not p.exists() or not srec.records_for("TELWY.US")[1]:
        pytest.skip("TELWY.US is not cached on this machine")
    s = md._read_cached(p, lambda rows: [(r["date"], float(r["value"]))
                                         for r in rows if r.get("value")])
    recs = [r for r in srec.records_for("TELWY.US")[1]
            if r.effective_date == "2026-10-07"]
    wit = srec.adjusted_daily_witness("TELWY.US", s) or {}
    days = sorted({d[:10] for d, _ in s})
    after = [d for d in days if d >= "2026-10-07"]
    prior = [d for d in days if d < "2026-10-07"]
    if not recs or not after or not prior:
        pytest.skip("the record is not inside the cached span")
    for n in range(1, min(5, len(after)) + 1):
        for lag in (0, 1, 2):
            wend = after[n - 1 - lag] if n - 1 - lag >= 0 else prior[-1]
            ss = [(d, v) for d, v in s if d[:10] <= after[n - 1]]
            a = sa.adjust("TELWY.US", ss, recs,
                          witness={d: v for d, v in wit.items() if d <= wend})
            v = a.readings[0].verdict
            assert v in (sa.APPLIED, sa.PENDING), (n, lag, v)
            served = [x for _, x in a.series]
            assert max(abs(math.log(served[j] / served[j - 1]))
                       for j in range(1, len(served))) < 1.0


# ---------------------------------------------------------------- the gate

def _gate(*args):
    return subprocess.run([sys.executable, str(REPO / "scripts" / "mc_f70_data_acts.py"),
                           "--seed", "20261013", *args],
                          capture_output=True, text=True, cwd=REPO, timeout=600)


def test_the_window_gate_is_green_and_its_twin_plant_red():
    ok = _gate()
    assert ok.returncode == 0 and "VERDICT GREEN" in ok.stdout and "'S7': True" in ok.stdout
    red = _gate("--plant", "no_hold")
    assert red.returncode == 1 and "'S7': False" in red.stdout


def test_s6_accepts_a_fail_closed_refusal_only_between_one_and_two_times_the_line():
    """CL-274: the code places on the ESTIMATED deviation, S6's scope is
    NOMINAL. Between K and 2K a refusal that leaves the series unchanged is
    correct; at or above 2K, and for ALREADY_ADJUSTED at any z, it is RED.
    Planted seeds 20261535 and 20261538 were RED on exactly such rows."""
    sys.path.insert(0, str(REPO))
    import scripts.mc_f70_data_acts as G
    K = sa.WITNESS_PLACE_K

    def judge(row):
        base = {"shape": "intraday", "state": "RAW", "off": 0, "ratio": 3.0,
                "ruled": True, "exact": None, "changed": False}
        base.update(row)
        return G.judge_s({"rows": [base], "masked": []})["S6"]
    assert judge({"verdict": sa.NOT_THE_RATIO, "z_nominal": 1.2 * K})
    assert not judge({"verdict": sa.NOT_THE_RATIO, "z_nominal": 2.0 * K})
    assert not judge({"verdict": sa.ALREADY_ADJUSTED, "z_nominal": 1.2 * K})
    assert not judge({"verdict": sa.NOT_THE_RATIO, "z_nominal": 1.2 * K, "changed": True})
    assert judge({"verdict": sa.APPLIED, "exact": True, "z_nominal": 3 * K})
    assert not judge({"verdict": sa.APPLIED, "exact": False, "z_nominal": 1.2 * K})


def test_the_other_side_and_witness_parts_are_green_and_their_plants_red():
    ok = _gate()
    assert "'S8': True" in ok.stdout and "'S9': True" in ok.stdout
    no_drop = _gate("--plant", "no_drop")
    assert no_drop.returncode == 1 and "'S8': False" in no_drop.stdout
    trust = _gate("--plant", "trust_witness")
    assert trust.returncode == 1 and "'S9': False" in trust.stdout
