"""CL-501 (F16): a judgement day that held several vintages is an ambiguous
anchor, and the restatement reading names it instead of guessing.

Research `research/R-CL501-ambiguous-judgement-anchor.md`; gate
`scripts/mc_cl501_anchor_ambiguity.py`.
"""
from __future__ import annotations

import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.series import fingerprint as fp          # noqa: E402
from adaptive_apex.testing import holder_restatement as hr  # noqa: E402

FILE, VENDOR = "SIM_daily.csv", "SIM"
J = "2026-10-29"


def _series(n, scale=1.0, last=None):
    out = [(f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}", (100.0 + i) * scale) for i in range(n)]
    if last is not None:
        out[-1] = (out[-1][0], last)
    return out


def _csv(s):
    return "date,value\n" + "\n".join(f"{d},{v:.4f}" for d, v in s)


def _vint(s, day, hour):
    return {**fp.fingerprint_text(_csv(s)).as_record(), "file": FILE, "vendor": VENDOR,
            "fetched_on": day, "observed_at": f"{day}T{hour:02d}:00:00+00:00"}


def _anchor(vints):
    return hr.anchor_for(None, vints, vendor=VENDOR, file=FILE, judged_on=J,
                         run_on="2026-11-03", admitted_on=None)


def test_a_single_vintage_day_is_not_ambiguous():
    a = _anchor([_vint(_series(280), J, 6)])
    assert a["basis"] == "VINTAGE_AT_JUDGEMENT"
    assert a["ambiguous"] is False and "candidates" not in a


def test_two_distinct_vintages_on_the_day_are_named_and_the_record_stays_the_last():
    v1, v2 = _vint(_series(280), J, 6), _vint(_series(280, last=999.0), J, 14)
    a = _anchor([v1, v2])
    assert a["ambiguous"] is True
    assert [c["digest"] for c in a["candidates"]] == [v1["digest"], v2["digest"]]
    assert a["digest"] == v2["digest"]          # unchanged from the status quo


def test_a_repeated_identical_vintage_is_one_candidate():
    v = _vint(_series(280), J, 6)
    a = _anchor([v, dict(v, observed_at=f"{J}T14:00:00+00:00")])
    assert a["ambiguous"] is False


def test_disagreeing_candidates_read_ambiguous_and_the_reading_is_unmeasured():
    first = _series(280)
    second = _series(280, last=999.0)
    a = _anchor([_vint(first, J, 6), _vint(second, J, 14)])
    today = first + [("2026-11-01", 400.0)]          # the judge's FIRST vintage, extended
    ch = hr.history_change(a, fp.csv_body_lines(_csv(today)))
    assert ch["kind"] == hr.AMBIGUOUS_ANCHOR and ch["candidates_agree"] is False
    assert len({p["kind"] for p in ch["anchor_candidates"]}) == 2
    rd = hr.reading(holder="H", instrument="X", admitted_on=J, anchor=a, change=ch,
                    flips=[], forward={"compared": 2, "differs": [], "vanished": []},
                    run_on="2026-11-03")
    assert rd["verdict"] == hr.UNMEASURED
    assert "2 vintages" in rd["why"]
    assert rd["anchor"]["ambiguous"] is True and len(rd["anchor"]["candidates"]) == 2


def test_agreeing_candidates_keep_the_status_quo_verdict():
    first = _series(280)
    second = _series(280, last=999.0)
    a = _anchor([_vint(first, J, 6), _vint(second, J, 14)])
    today = _series(300, scale=0.9)                  # re-scaled: restated against both
    ch = hr.history_change(a, fp.csv_body_lines(_csv(today)))
    assert ch.get("candidates_agree") is True
    assert ch["kind"] != hr.AMBIGUOUS_ANCHOR


def test_a_forward_divergence_still_reads_diverged_on_an_ambiguous_anchor():
    first, second = _series(280), _series(280, last=999.0)
    a = _anchor([_vint(first, J, 6), _vint(second, J, 14)])
    ch = hr.history_change(a, fp.csv_body_lines(_csv(first)))
    rd = hr.reading(holder="H", instrument="X", admitted_on=J, anchor=a, change=ch,
                    flips=[{"date": "2026-10-01", "cause": hr.RESTATED}],
                    forward={"compared": 2, "differs": [], "vanished": []},
                    run_on="2026-11-03")
    assert rd["verdict"] == hr.DIVERGED


def test_a_judged_anchor_is_never_ambiguous():
    v1, v2 = _vint(_series(280), J, 6), _vint(_series(280, last=999.0), J, 14)
    a = hr.anchor_for({"data": {"source": {"digest": v1["digest"], "fetched_on": J}}},
                      [v1, v2], vendor=VENDOR, file=FILE, judged_on=J,
                      run_on="2026-11-03")
    assert a["basis"] == "JUDGED" and a["ambiguous"] is False


def test_the_gate_declares_r24():
    sys.path.insert(0, str(REPO / "tools"))
    import r24_conformance as r24
    decl = r24.read_r24(str(REPO / "scripts" / "mc_cl501_anchor_ambiguity.py"))
    assert r24.conforms(decl) == []


def test_the_gate_reads_green_on_a_small_run():
    import scripts.mc_cl501_anchor_ambiguity as g
    res = g.run_seed(11, 40)
    assert all(g.invariants(res).values()), res
