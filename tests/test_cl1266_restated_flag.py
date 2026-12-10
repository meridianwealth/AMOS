"""F43 / CL-1266 - a consumed return the vendor later restates is READ, not only recorded.

The gap (`research/R-CL1266-restated-consumed-return-flag.md`): `holder_restatement`
detected 1308.HK's restated 2026-12-04 return (booked -5.47%, adjusted series -3.30%),
but wrote it only to `holder_restatements.jsonl`, capped at five per holder, and only
for registered holder legs; nothing that uses T1's booked returns read it.
`restated_returns` is the joinable reading: every consumed series, every differing
return. The plant is the 1308.HK shape; the twin is a back-adjustment that re-scales
the whole history, which reproduces and must NOT be flagged.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import holder_restatement as hr  # noqa: E402

#: 1308.HK as T1 consumed it on 2026-12-04 (data/tester/consumed_bars.jsonl).
CONSUMED = [{"series": "1308.HK|1d", "date": "2026-12-04", "prev_date": "2026-12-03",
             "prev_value": 44.58, "value": 42.14, "trusted": True}]
#: Today's adjusted series: history back-adjusted by 0.9776 for the ex-date.
NOW = {"1308.HK|1d": [("2026-12-03", 43.58), ("2026-12-04", 42.14)]}


def test_plant_the_restated_ex_dividend_return_is_flagged():
    rows = hr.restated_returns(CONSUMED, NOW)
    assert len(rows) == 1
    r = rows[0]
    assert (r["series"], r["date"], r["cause"]) == ("1308.HK|1d", "2026-12-04", hr.RESTATED)
    assert round(r["consumed"], 4) == -0.0563 and round(r["now"], 4) == -0.0336


def test_twin_a_uniform_rescale_reproduces_and_is_not_flagged():
    scaled = {"1308.HK|1d": [("2026-12-03", 44.58 * 0.9776), ("2026-12-04", 42.14 * 0.9776)]}
    assert hr.restated_returns(CONSUMED, scaled) == []


def test_a_series_the_caller_could_not_read_is_unread_never_clean():
    rows = hr.restated_returns(CONSUMED, {})
    assert rows == [{"series": "1308.HK|1d", "date": None, "cause": "UNREAD"}]
    assert "1 series unread" in hr.restated_line(rows, 1, "2026-12-10")


def test_every_differing_return_is_kept_not_the_worst_five():
    rows, now = [], []
    for i in range(1, 9):
        d0, d1 = f"2026-11-{i:02d}", f"2026-11-{i + 1:02d}"
        rows.append({"series": "X.US|1d", "date": d1, "prev_date": d0,
                     "prev_value": 100.0, "value": 101.0, "trusted": True})
    now = [(f"2026-11-{i:02d}", 100.0) for i in range(1, 10)]
    got = hr.restated_returns(rows, {"X.US|1d": now})
    assert len(got) == 8


def test_the_line_counts_and_says_booked_returns_are_unchanged():
    line = hr.restated_line(hr.restated_returns(CONSUMED, NOW), 1, "2026-12-10")
    assert "1 of 1 consumed return(s)" in line and "RESTATED 1" in line
    assert "UNCHANGED" in line


def test_the_activity_section_shows_the_restated_line(tmp_path):
    """PROVISIONAL Q-CL1266 (a): the consumer that SHOWS the reading is the
    activity message's own section. RED on HEAD (no such line). A missing
    consumed record reads ABSENT, never a zero."""
    import json
    from adaptive_apex.alerts import activity as A
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "cache").mkdir(parents=True)
    names = [s[0] for s in A.SOURCES]
    assert "restated" in names
    lines = {ln.name: ln for ln in A.section(str(tmp_path), day="2026-12-04")[0]}
    assert lines["restated"].state == A.ABSENT
    (tmp_path / A.CONSUMED_REL).write_text(json.dumps(dict(CONSUMED[0], consumed_on="2026-12-04")) + "\n",
                                          encoding="utf-8")
    (tmp_path / "data" / "cache" / "1308_HK_daily.csv").write_text(
        "date,value\n2026-12-03,43.58\n2026-12-04,42.14\n", encoding="utf-8")
    lines = {ln.name: ln for ln in A.section(str(tmp_path), day="2026-12-04")[0]}
    assert "1 of 1 consumed returns restated" in lines["restated"].text
