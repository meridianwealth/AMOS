"""F199 / CL-972: the PIT replay's strict as-of leg, built as (a′), record-only.

RULED as R-CL972-1 by Hussain, "yes to each" (ledger addendum 1445, 277796f9). The plants and
twins are the pre-registered gate's (`research/R-CL972-1-strict-asof-ask.md` section 4,
`scripts/mc_cl972_first_print_leg_r2.py`), now run through the BUILT code: vintage ledgers are
written by the estate's own writer, `market_data._record_vintage` (with `kept_blocks` when it
is handed the replaced text), into a temporary cache, and read by `research.first_print` and
`pit_replay.replay_judged`.

THE GAP (R3): the replay read today's file and nothing said whether a replayed value was the one
first published; no replay on a first-printed series existed. Plants are RED on the base
ad02e38e/24840555 (the module and the `first_print_source` argument do not exist there).
"""
from __future__ import annotations

import ast
import math
import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

FAMILY = "ma_cross"
N_DEV = 340                 # return bars of development
N_WIN = 60                  # the replayed window, the last 60 bars


def _bdays(n, start=date(2020, 1, 1)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def _world(seed=11):
    import scripts.run_specifications as rs
    n = rs.WARMUP + N_DEV + N_WIN
    rng, px, closes = random.Random(seed), 100.0, []
    for _ in range(n):
        px *= math.exp(rng.gauss(0.0003, 0.012))
        closes.append(px)
    return _bdays(n), closes


def _text(dates, closes, scale=None):
    lines = ["date,value"]
    for i, (d, c) in enumerate(zip(dates, closes)):
        v = c * (scale(d, i) if scale else 1.0)
        lines.append(f"{d.isoformat()},{v:.6f}")
    return "\n".join(lines) + "\n"


def _at(d, days=1):
    return datetime(d.year, d.month, d.day, 22, 0, tzinfo=timezone.utc) + timedelta(days=days)


class Cache:
    """One cache file in a temporary folder, published through the estate's own vintage writer."""

    def __init__(self, folder: Path, name="TST_US_daily.csv"):
        self.path, self.text = folder / name, None

    def publish(self, text, observed, keep=True):
        from adaptive_apex.data_vendors import market_data as md
        replaced = self.text if keep else None
        self.path.write_text(text, encoding="utf-8", newline="")
        md._record_vintage(self.path, text, {"fetched_on": observed.date().isoformat(),
                                             "observed_at": observed.isoformat()},
                           replaced=replaced)
        self.text = text

    def digest(self):
        from adaptive_apex.series import fingerprint as fp
        return fp.fingerprint_text(self.text).digest

    def rows(self):
        from adaptive_apex.data_vendors import market_data as md
        return md.read_vintages(self.path)


def _daily_from(cache, dates, closes, start_i, scale=None):
    """Bars [0, start_i] published at once, then one more bar a day: each bar seen the next day."""
    for i in range(start_i, len(dates)):
        cache.publish(_text(dates[:i + 1], closes[:i + 1], scale), _at(dates[i]))


def _series(text):
    from adaptive_apex.series import fingerprint as fp
    return [(ln.split(",")[0], float(ln.split(",")[1])) for ln in fp.csv_body_lines(text)]


def _window(dates):
    return [d.isoformat() for d in dates[-N_WIN:]]


def _reading(cache, digest=None):
    from adaptive_apex.research import first_print as fpr
    s = _series(cache.text)
    return fpr.reading(cache.path, served_digest=digest or cache.digest(),
                       window_dates=_window([date.fromisoformat(d) for d, _ in s]),
                       consumed_dates=[d for d, _ in s])


def _wobble(year):
    return lambda d, i: (1.0 + 0.03 * math.sin(i)) if str(d.year) == year else 1.0


# ---- plants: each wrong reading must be caught ------------------------------------------------

def test_plant_p1_backfilled_bars_are_seen_late_never_first_print(tmp_path):
    """P1: the file is first published with only the window's first bar, appended daily, then
    EXTENDED BACKWARDS 40 days later. A backfilled bar was seen years after it was published:
    SEEN_LATE, never FIRST_PRINT (the run-1 defect of the note's section 1)."""
    from adaptive_apex.research import first_print as fpr
    dates, closes = _world()
    c = Cache(tmp_path)
    w0 = len(dates) - N_WIN
    for i in range(w0, len(dates)):
        c.publish(_text(dates[w0:i + 1], closes[w0:i + 1]), _at(dates[i]))
    c.publish(_text(dates, closes), _at(dates[-1], 40))
    back = [d.isoformat() for d in dates[:w0]]
    cls = fpr.classify(back, c.rows())
    assert cls.count("FIRST_PRINT") == 0
    assert set(cls) == {"SEEN_LATE"}
    r = _reading(c).record
    assert r["state"] == fpr.UNKNOWN and "as_of" not in r


def test_plant_p2_correction_with_nothing_kept_is_lost_and_unknown(tmp_path):
    """P2: the window's year is corrected in a later publish and keeping is off: those bars are
    RESTATED_LOST and the leg carries no figure."""
    from adaptive_apex.research import first_print as fpr
    dates, closes = _world()
    c = Cache(tmp_path)
    _daily_from(c, dates, closes, len(dates) - N_WIN)
    year = str(dates[-1].year)
    c.publish(_text(dates, closes, _wobble(year)), _at(dates[-1], 3), keep=False)
    rd = _reading(c)
    assert rd.record["counts"]["RESTATED_LOST"] > 0
    assert rd.record["counts"]["FIRST_PRINT"] == 0
    assert rd.record["state"] == fpr.UNKNOWN and rd.ratios is None


def test_plant_p3_correction_kept_rebuilds_the_first_printed_series(tmp_path):
    """P3: as P2 with keeping on. The bars read RESTATED_KEPT and the as-of series (today's
    consumed values times the ratios) IS the series as first printed, bar for bar."""
    from adaptive_apex.research import first_print as fpr
    dates, closes = _world()
    c = Cache(tmp_path)
    _daily_from(c, dates, closes, len(dates) - N_WIN)
    first_printed = _series(c.text)
    year = str(dates[-1].year)
    c.publish(_text(dates, closes, _wobble(year)), _at(dates[-1], 3), keep=True)
    rd = _reading(c)
    assert rd.record["counts"]["RESTATED_KEPT"] == N_WIN
    assert rd.record["state"] == fpr.COMPLETE and rd.record["bars_differing"] > 0
    asof = fpr.as_of_series(_series(c.text), rd.ratios)
    assert [d for d, _ in asof] == [d for d, _ in first_printed]
    assert max(abs(a[1] - b[1]) for a, b in zip(asof, first_printed)) < 1e-9


def test_plant_p3_rebuild_truncates_to_each_rows_old_span(tmp_path):
    """The rule the gate found `kept_blocks` does not state: a restating publish that also
    EXTENDED the file must not carry its new bar into the old vintage."""
    from adaptive_apex.research import first_print as fpr
    from adaptive_apex.data_vendors import market_data as md
    dates, closes = _world()
    c = Cache(tmp_path)
    _daily_from(c, dates[:-1], closes[:-1], len(dates) - N_WIN)
    before = _series(c.text)
    year = str(dates[-1].year)
    c.publish(_text(dates, closes, _wobble(year)), _at(dates[-1]), keep=True)
    rows = c.rows()
    body = fpr.rebuild(c.text, rows, len(rows) - 2, md.vintage_path(c.path).parent)
    assert [ln.split(",")[0] for ln in body] == [d for d, _ in before]


def test_plant_p5_field_flip_restates_every_bar(tmp_path):
    """P5: the whole file republished with every value scaled (an adjusted/raw flip, CL-984):
    every window bar restated, none FIRST_PRINT; LOST with keeping off."""
    from adaptive_apex.research import first_print as fpr
    dates, closes = _world()
    c = Cache(tmp_path)
    _daily_from(c, dates, closes, len(dates) - N_WIN)
    c.publish(_text(dates, closes, lambda d, i: 1.5), _at(dates[-1], 2), keep=False)
    r = _reading(c).record
    assert r["counts"]["FIRST_PRINT"] == 0
    assert r["counts"]["RESTATED_LOST"] == N_WIN
    assert r["state"] == fpr.UNKNOWN


def test_plant_file_republished_since_served_is_unknown(tmp_path):
    """The served text is gone from disk: the leg must not rebuild from a later vintage."""
    from adaptive_apex.research import first_print as fpr
    dates, closes = _world()
    c = Cache(tmp_path)
    _daily_from(c, dates[:-1], closes[:-1], len(dates) - N_WIN)
    served = c.digest()
    c.publish(_text(dates, closes), _at(dates[-1]))
    from adaptive_apex.research import first_print as fpr2
    s = _series(_text(dates[:-1], closes[:-1]))
    rd = fpr2.reading(c.path, served_digest=served,
                      window_dates=[d for d, _ in s[-N_WIN:]], consumed_dates=[d for d, _ in s])
    assert rd.record["state"] == fpr.UNKNOWN and "republished" in rd.record["reason"]


def test_plant_no_ledger_and_unknown_digest_are_unknown(tmp_path):
    from adaptive_apex.research import first_print as fpr
    dates, closes = _world()
    p = tmp_path / "BARE_US_daily.csv"
    p.write_text(_text(dates, closes), encoding="utf-8")
    s = _series(p.read_text(encoding="utf-8"))
    rd = fpr.reading(p, served_digest="x", window_dates=[d for d, _ in s[-N_WIN:]],
                     consumed_dates=[d for d, _ in s])
    assert rd.record["state"] == fpr.UNKNOWN and rd.record["counts"]["PRE_LEDGER"] == N_WIN
    c = Cache(tmp_path)
    _daily_from(c, dates, closes, len(dates) - N_WIN)
    assert _reading(c, digest="not-a-vintage").record["state"] == fpr.UNKNOWN


# ---- twins: the healthy path reads healthy --------------------------------------------------

def test_twin_t1_daily_appends_are_first_print_and_complete(tmp_path):
    from adaptive_apex.research import first_print as fpr
    dates, closes = _world()
    c = Cache(tmp_path)
    _daily_from(c, dates, closes, len(dates) - N_WIN)
    rd = _reading(c)
    assert rd.record["counts"]["FIRST_PRINT"] == N_WIN
    assert rd.record["state"] == fpr.COMPLETE and rd.record["bars_differing"] == 0
    assert rd.record["lag_days"] == 7 and rd.record["decides"] is False


def test_twin_t2_identical_republish_stays_first_print(tmp_path):
    from adaptive_apex.research import first_print as fpr
    dates, closes = _world()
    c = Cache(tmp_path)
    _daily_from(c, dates, closes, len(dates) - N_WIN)
    c.publish(_text(dates, closes), _at(dates[-1], 2))
    assert _reading(c).record["counts"]["FIRST_PRINT"] == N_WIN
    assert _reading(c).record["state"] == fpr.COMPLETE


def test_twin_t3_rebuild_of_an_unrestated_file_is_what_was_published(tmp_path):
    from adaptive_apex.research import first_print as fpr
    from adaptive_apex.data_vendors import market_data as md
    dates, closes = _world()
    c = Cache(tmp_path)
    _daily_from(c, dates, closes, len(dates) - N_WIN)
    rows = c.rows()
    from adaptive_apex.series import fingerprint as fp
    assert fpr.rebuild(c.text, rows, len(rows) - 1, md.vintage_path(c.path).parent) == \
        fp.csv_body_lines(c.text)


# ---- end to end through the replay the judge runs -------------------------------------------

def _labels(series):
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    return filtered_labels([{"ts": d, "close": p} for d, p in series])


def _judged(tmp_path, cache, tag):
    import scripts.run_specifications as rs
    from adaptive_apex.research import pit_replay as pr
    s = _series(cache.text)
    d = tmp_path / tag
    d.mkdir()
    return pr.replay_judged(
        sid="S-CL972", family=FAMILY, instrument="TST.US", bar_size="1d", series=s,
        dev_end_i=rs.WARMUP + N_DEV, params=dict(rs.GRIDS[FAMILY][1]),
        candidate_basis="pre-registered", cost_side=0.0005, labels=_labels(s),
        pool_path=d / "pool.jsonl", reservation_path=d / "res.jsonl",
        ledger_path=d / "pit_replays.jsonl", run_on="2026-11-30",
        first_print_source={"path": str(cache.path), "digest": cache.digest()})


def test_end_to_end_kept_correction_replays_the_first_printed_series(tmp_path):
    """The as-of figures recorded on the block are the paper engine's on the series as first
    printed: equal to a replay of that series itself, and different from today's."""
    dates, closes = _world()
    a = Cache(tmp_path / "a")
    (tmp_path / "a").mkdir()
    _daily_from(a, dates, closes, len(dates) - N_WIN)
    clean = _judged(tmp_path, a, "clean")
    b = Cache(tmp_path / "b")
    (tmp_path / "b").mkdir()
    _daily_from(b, dates, closes, len(dates) - N_WIN)
    b.publish(_text(dates, closes, _wobble(str(dates[-1].year))), _at(dates[-1], 3), keep=True)
    fixed = _judged(tmp_path, b, "fixed")
    assert clean["state"] == "replayed" and fixed["state"] == "replayed"
    fp_c, fp_f = clean["first_print"], fixed["first_print"]
    assert fp_c["state"] == "COMPLETE" and fp_c["as_of_equals_today"] is True
    assert fp_f["state"] == "COMPLETE" and fp_f["as_of_equals_today"] is False
    for k in ("paper_trades", "round_trips_completed"):
        assert fp_f["as_of"][k] == clean["first_print"]["today"][k]
    for k in ("paper_sharpe", "paper_net_return"):
        assert fp_f["as_of"][k] == pytest.approx(fp_c["today"][k], rel=1e-9, abs=1e-12)
    assert fp_f["figures_differ"] is True
    assert fixed["decides"] is False and fp_f["decides"] is False


def test_end_to_end_lost_correction_records_unknown_and_no_figure(tmp_path):
    dates, closes = _world()
    c = Cache(tmp_path)
    _daily_from(c, dates, closes, len(dates) - N_WIN)
    c.publish(_text(dates, closes, _wobble(str(dates[-1].year))), _at(dates[-1], 3), keep=False)
    blk = _judged(tmp_path, c, "lost")
    assert blk["state"] == "replayed"
    assert blk["first_print"]["state"] == "UNKNOWN" and "as_of" not in blk["first_print"]


def test_twin_no_source_records_unknown_with_its_reason(tmp_path):
    import scripts.run_specifications as rs
    from adaptive_apex.research import pit_replay as pr
    dates, closes = _world()
    s = _series(_text(dates, closes))
    blk = pr.replay_judged(
        sid="S-CL972b", family=FAMILY, instrument="TST.US", bar_size="1d", series=s,
        dev_end_i=rs.WARMUP + N_DEV, params=dict(rs.GRIDS[FAMILY][1]),
        candidate_basis="pre-registered", cost_side=0.0005, labels=_labels(s),
        pool_path=tmp_path / "pool.jsonl", reservation_path=tmp_path / "res.jsonl",
        ledger_path=tmp_path / "pit_replays.jsonl", run_on="2026-11-30")
    assert blk["state"] == "replayed"
    assert blk["first_print"]["state"] == "UNKNOWN" and "no served cache file" in blk["first_print"]["reason"]


def test_the_judge_hands_the_served_file_to_the_replay():
    """`scripts/loop_background.py`'s CL-721 call passes `first_print_source`, built from the
    file the data layer served (`_SOURCE_PATHS`) and the served digest."""
    tree = ast.parse((REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute) and n.func.attr == "replay_judged"]
    assert calls and all(any(k.arg == "first_print_source" for k in c.keywords) for c in calls)
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "_served_path(spec.get(\"symbol\") or sym, hunt_iv)" in src


def test_served_path_answers_only_for_a_file_this_process_served(tmp_path, monkeypatch):
    """The path is asked of the data layer: None for a file it never served, the file once it
    has read or published it (F29's I5 rule, `test_f29_restated_caches`)."""
    from adaptive_apex.data_vendors import market_data as md
    monkeypatch.setattr(md, "CACHE", tmp_path)
    monkeypatch.setattr(md, "_TOUCHED", {})
    assert md.served_path("W.US", "1d") is None
    md._TOUCHED[str(tmp_path / "W_US_daily.csv")] = "read"
    assert md.served_path("W.US", "1d") == str(tmp_path / "W_US_daily.csv")
    assert md.served_path("W.US", "1h") is None
