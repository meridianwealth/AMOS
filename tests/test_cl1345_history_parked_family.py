"""F142 / CL-1345: the theme map read a theme LIVE when its only family had done nothing but park.

`theme_coverage.parked_families` keeps only AUX_FEED parks, and only those on the single newest park date across ALL
families, so low_vol_rank (no progress row since 2026-11-10, MORE_HISTORY parks through 2026-12-09) and vrp_timing
(no progress row ever) listed as running and low_risk read LIVE. The judge's check (R10 group 4, CL-1345): a family
with no progress or judged row since its last park reads LIVE_PARKED (fixture low_vol_rank, vrp_timing).

The mechanism: `history_parked` reads, per family and as of a data day, its newest park row (any data kind) against
its newest progress row (judged outcomes are progress rows); a family whose newest progress predates its newest park,
or that has none, is parked, with the date it last progressed. The coverage map carries that date and the summary
line prints it, so a stale park and a pass in flight can be told apart.
"""

import json

from adaptive_apex.research import theme_coverage as tc


def _store(tmp_path, parks, progress):
    d = tmp_path / "data" / "loop_state"
    d.mkdir(parents=True, exist_ok=True)
    (d / "bg_parked.jsonl").write_text("\n".join(json.dumps(r) for r in parks) + "\n", encoding="utf-8")
    (d / "bg_progress.jsonl").write_text("\n".join(json.dumps(r) for r in progress) + "\n", encoding="utf-8")
    return str(tmp_path)


def _park(fam, day, kind="MORE_HISTORY"):
    return {"cell": f"X.US|{fam}", "family": fam, "kind": kind, "run_on": day, "state": "PARKED"}


def _prog(fam, day, outcome="infeasible window ex ante"):
    return {"cell": f"X.US|{fam}|{day}", "outcome": outcome, "family": fam,
            "t": f"{day}T02:00:00.000Z", "data_as_of": day}


def _live_store(tmp_path):
    """The live shape of 2026-12-10: low_vol_rank last progressed 11-10 and parks MORE_HISTORY through 12-09;
    vrp_timing never progressed and parks through 12-07; ts_momentum parks AND progresses on the newest day."""
    parks = ([_park("low_vol_rank", f"2026-11-{d:02d}") for d in (12, 20, 28)]
             + [_park("low_vol_rank", "2026-12-09"), _park("vrp_timing", "2026-11-30"),
                _park("vrp_timing", "2026-12-07"), _park("ts_momentum", "2026-12-10")])
    progress = [_prog("low_vol_rank", "2026-11-10"), _prog("ts_momentum", "2026-12-10"),
                {"cell": "SPY.US|low_volatility", "outcome": "judged: FAILED"}]   # a legacy row: no family, no date
    return _store(tmp_path, parks, progress)


def test_plant_a_family_that_only_parks_reads_parked_with_its_last_progress(tmp_path):
    """RED on HEAD (no reader saw MORE_HISTORY or a per-family date): the judge's fixture."""
    got = tc.history_parked(_live_store(tmp_path), as_of="2026-12-10")
    assert got == {"low_vol_rank": "2026-11-10", "vrp_timing": ""}


def test_plant_low_risk_reads_live_parked_not_live(tmp_path):
    """RED on HEAD: the consumer's reading. low_vol_rank is low_risk's only family."""
    parked = tc.history_parked(_live_store(tmp_path), as_of="2026-12-10")
    fams = [f for f in ("low_vol_rank", "ts_momentum") if f in tc.sfm.FAMILY_THEME]
    assert "low_vol_rank" in fams
    cov = tc.coverage(_permissions(), fams, None, parked)
    low = cov[tc.sfm.FAMILY_THEME["low_vol_rank"]]
    assert low.state == tc.LIVE_PARKED and low.families_live == () and low.families_parked == ("low_vol_rank",)
    assert dict(low.families_parked_since) == {"low_vol_rank": "2026-11-10"}
    line = next(l for l in tc.summary_lines(cov) if l.startswith(low.theme))
    assert "low_vol_rank last progressed 2026-11-10" in line


def test_twin_a_family_that_parks_and_progresses_on_the_same_day_stays_live(tmp_path):
    """GREEN twin: same path, a healthy family (most families park some cells and run others every day)."""
    got = tc.history_parked(_live_store(tmp_path), as_of="2026-12-10")
    assert "ts_momentum" not in got
    cov = tc.coverage(_permissions(), ["ts_momentum"], None, got)
    assert cov[tc.sfm.FAMILY_THEME["ts_momentum"]].state == tc.LIVE


def test_every_data_park_kind_counts_and_the_newest_date_is_per_family(tmp_path):
    """The judge: the drafted kind filter alone is not enough because of the newest-date rule."""
    parks = [_park("aux_extreme", "2026-10-28", "AUX_FEED"), _park("volume_spike", "2026-12-03", "FIELD_VOLUME"),
             _park("hull_ma", "2026-12-10", "CLEAN_SERIES")]
    root = _store(tmp_path, parks, [_prog("hull_ma", "2026-12-10")])
    assert tc.history_parked(root, as_of="2026-12-10") == {"aux_extreme": "", "volume_spike": ""}


def test_point_in_time_rows_after_as_of_are_not_read(tmp_path):
    """A park dated after `as_of` does not park a family, and progress dated after it does not free one."""
    parks = [_park("a_fam", "2026-12-05"), _park("b_fam", "2026-12-12")]
    root = _store(tmp_path, parks, [_prog("a_fam", "2026-12-11")])
    assert tc.history_parked(root, as_of="2026-12-10") == {"a_fam": ""}
    assert tc.history_parked(root, as_of="2026-12-12") == {"b_fam": ""}


def test_a_progress_row_without_data_as_of_is_dated_by_its_t(tmp_path):
    root = _store(tmp_path, [_park("a_fam", "2026-12-05")],
                  [{"cell": "X|a_fam", "outcome": "x", "family": "a_fam", "t": "2026-12-06T01:00:00Z"}])
    assert tc.history_parked(root, as_of="2026-12-10") == {}


def test_no_store_reads_nothing_parked(tmp_path):
    assert tc.history_parked(str(tmp_path / "nowhere"), as_of="2026-12-10") == {}


def test_a_plain_iterable_of_parked_names_reads_as_before(tmp_path):
    """Callers passing names (the CL-662 gate, the F13 tests) keep their reading; the since-dates are empty."""
    cov = tc.coverage(_permissions(), ["low_vol_rank"], None, ("low_vol_rank",))
    low = cov[tc.sfm.FAMILY_THEME["low_vol_rank"]]
    assert low.state == tc.LIVE_PARKED and low.families_parked_since == ()


def test_breadth_coverage_reads_the_history_park_as_of_its_day(monkeypatch):
    """The one consumer, tools/breadth.py coverage, reads `history_parked` on the day it is asked."""
    import importlib.util
    import pathlib
    spec = importlib.util.spec_from_file_location(
        "breadth_tool_cl1345", pathlib.Path(__file__).resolve().parents[1] / "tools" / "breadth.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    seen = {}
    monkeypatch.setattr(mod.tc, "history_parked", lambda root, as_of: seen.setdefault("as_of", as_of) and {})
    mod._parked("2026-12-09")
    assert seen == {"as_of": "2026-12-09"}


def _permissions():
    """The F13 tests' permissions (tests/test_f13_breadth_and_theme.py `_perm`): spot, price and volume, a wide panel."""
    return tc.Permissions(instruments=frozenset({tc.SPOT}),
                          data=frozenset({tc.PRICE, tc.VOLUME, tc.OPTIONS_INDEX}), cross_section_width=100)
