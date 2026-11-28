"""CL-247 (F76): a vocabulary exclusion RULED on a stated premise is carried by the
coverage map, with its premise read from the cache, and is re-raised only when that
premise stops holding.

Addendum 1005 (Hussain, 2026-10-30, "yes", option A): the nine accounting and size
themes stay OUT of R1's vocabulary, the premise corrected to "the fundamentals panel
the estate holds is survivorship-biased and narrow", and "the 'vocabulary act is
owed' flag is retired by this act". Before this build the map had no place for a
ruled exclusion, so it asked for the act on every run, forever (`summary_lines`:
"a VOCABULARY ACT IS OWED").

PLANT (RED on b3ba5815): the live-shaped panel, 60 point-in-time names and none
delisted, still reads `vocabulary_act_owed` on the nine.
TWIN (GREEN before and after): a panel whose delisted count is UNREAD keeps the flag
up, exactly as before, so no decision is taken as holding without its premise read.
"""

from __future__ import annotations

import json

from adaptive_apex.research import shape_family_map as sfm
from adaptive_apex.research import theme_coverage as tc

NINE = ("value", "quality", "profitability", "investment", "accruals",
        "debt_issuance", "leverage", "profit_growth", "size")


def _perm(**kw):
    base = dict(instruments=frozenset({tc.SPOT}),
                data=frozenset({tc.PRICE, tc.VOLUME, tc.ACCOUNTING_PIT}),
                cross_section_width=100, accounting_width=60)
    base.update(kw)
    return tc.Permissions(**base)


def test_plant_the_ruled_exclusion_is_not_asked_again_while_its_premise_holds():
    cov = tc.coverage(_perm(accounting_delisted=0), [], None)
    for t in NINE:
        c = cov[t]
        assert c.state == tc.OUT_OF_MANDATE, t
        assert not c.vocabulary_act_owed, t
        assert "addendum 1005" in c.vocabulary_decision, t
    lines = "\n".join(tc.summary_lines(cov))
    for t in NINE:
        line = next(ln for ln in lines.splitlines() if ln.startswith(t + " "))
        assert "VOCABULARY ACT IS OWED" not in line, line
        assert "survivorship" in line and "addendum 1005" in line, line


def test_twin_an_unread_premise_keeps_the_flag_up():
    """The delisted count unread (None, the field's default): the decision cannot
    be confirmed, so the map asks, as it did before the build."""
    cov = tc.coverage(_perm(), [], None)
    for t in NINE:
        assert cov[t].vocabulary_act_owed, t


def test_a_panel_carrying_delisted_names_reopens_the_question():
    """Addendum 1005's route back in, option (C): a point-in-time panel carrying
    delisted names. Its arrival breaks the premise and the flag returns, naming
    the ruling whose premise failed."""
    cov = tc.coverage(_perm(accounting_delisted=4), [], None)
    for t in NINE:
        assert cov[t].vocabulary_act_owed, t
        assert "no longer holds" in cov[t].vocabulary_decision, t
    line = next(ln for ln in tc.summary_lines(cov) if ln.startswith("value "))
    assert "VOCABULARY ACT IS OWED" in line and "addendum 1005" in line, line


def test_carry_is_not_decided_by_addendum_1005():
    """1005 names nine themes; carry's basis route under a futures permission is
    a different question and still asks."""
    types, _u = tc.instrument_types(["spot_equity", "commodity_futures"], ["option"])
    cov = tc.coverage(_perm(instruments=types, accounting_delisted=0,
                            data=frozenset({tc.PRICE, tc.FUTURES_CURVE,
                                            tc.ACCOUNTING_PIT})), [], None)
    assert cov["carry"].vocabulary_act_owed
    assert cov["carry"].vocabulary_decision == ""


def test_every_decision_names_only_out_of_mandate_themes_and_1005_names_the_nine():
    decided = {}
    for d in tc.VOCABULARY_DECISIONS:
        for t in d.themes:
            assert t in sfm.OUT_OF_MANDATE_THEMES, t
            assert t not in decided, f"{t} decided twice"
            decided[t] = d
    assert set(NINE) == {t for t, d in decided.items() if "1005" in d.ruling}


def test_the_delisted_count_is_read_from_the_cache(tmp_path):
    fdir = tmp_path / "data" / "cache" / "fundamentals"
    fdir.mkdir(parents=True)
    q = {"Balance_Sheet": {"quarterly": {"2026-06-30": {"filing_date": "2026-08-01"}}}}
    live = {"General": {"IsDelisted": False}, "Financials": q}
    gone = {"fundamentals": {"General": {"IsDelisted": True}, "Financials": q}}
    unsaid = {"General": {}, "Financials": q}
    snap = {"General": {"IsDelisted": True},
            "Financials": {"Balance_Sheet": {"quarterly": {"x": {"filing_date": None}}}}}
    for name, doc in (("A", live), ("B", gone), ("C", unsaid), ("D", snap)):
        (fdir / f"{name}.json").write_text(json.dumps(doc), encoding="utf-8")
    n, unread = tc.accounting_delisted(str(tmp_path))
    # D is not point-in-time, so it is not on the panel; C does not say.
    assert (n, unread) == (1, 1)
    perm = tc.permissions_from(str(tmp_path))
    assert perm.accounting_delisted is None, "an unread name leaves the count unread"


def test_an_empty_panel_reads_zero_delisted(tmp_path):
    assert tc.accounting_delisted(str(tmp_path)) == (0, 0)
