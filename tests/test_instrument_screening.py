"""The screening station: certified passes, structural fails with named
equivalents, a rejected bucket, and a register that never asks twice.

The traps these tests pin:

* **The first verdict stands** — a second screen of the same instrument
  returns the register's row and appends nothing, so the loop cannot
  search the same instrument over and over (the ruling's own words).
* **Every FAIL names its route** — the rejected bucket carries the basis
  and, where the exposure is screenable in another form, the equivalent.
* **Unknowns are NEEDS_LOOKTHROUGH, not a default either way** — an
  individual equity is neither passed on hope nor failed on ignorance.
* **A PASS is a screen, not a certificate** — the module writes nothing
  to the eligibility registry (asserted on imports).
"""

import json

import pytest

from adaptive_apex.compliance.instrument_screening import (
    ScreeningMisuse, ScreeningVerdict, ratify, rejected, passed, screen,
)


class TestVerdicts:
    def test_certified_fund_passes_with_its_certification_cited(self, tmp_path):
        reg = tmp_path / "reg.jsonl"
        v = screen(reg, "SPUS", screened_on="2026-08-28")
        assert v.verdict == "PASS"
        assert "Sharia board" in v.basis

    def test_physical_gold_passes_on_the_aaoifi_standard(self, tmp_path):
        v = screen(tmp_path / "r.jsonl", "SGLN", screened_on="2026-08-28")
        assert v.verdict == "PASS" and "AAOIFI" in v.basis

    def test_treasury_fund_fails_structurally_with_sukuk_named(self, tmp_path):
        v = screen(tmp_path / "r.jsonl", "IEF", screened_on="2026-08-28")
        assert v.verdict == "FAIL"
        assert "riba" in v.basis
        assert v.equivalent == "SPSK"

    def test_futures_fund_fails_on_contract_form_not_exposure(self, tmp_path):
        v = screen(tmp_path / "r.jsonl", "GSG", screened_on="2026-08-28")
        assert v.verdict == "FAIL"
        assert "FUTURES" in v.basis
        assert v.equivalent == "SGLN"

    def test_unscreened_index_fund_fails_as_a_fund_with_equivalent(self, tmp_path):
        v = screen(tmp_path / "r.jsonl", "SPY", screened_on="2026-08-28")
        assert v.verdict == "FAIL" and v.equivalent == "SPUS"

    def test_an_unknown_equity_is_lookthrough_not_a_default(self, tmp_path):
        v = screen(tmp_path / "r.jsonl", "AAPL", screened_on="2026-08-28")
        assert v.verdict == "NEEDS_LOOKTHROUGH"
        assert "fundamentals" in v.basis

    def test_blank_instrument_refused(self, tmp_path):
        with pytest.raises(ScreeningMisuse):
            screen(tmp_path / "r.jsonl", "  ", screened_on="2026-08-28")

    def test_verdict_vocabulary_is_closed(self):
        with pytest.raises(ScreeningMisuse):
            ScreeningVerdict(instrument="X", verdict="MAYBE", basis="b",
                             screened_on="2026-08-28")


class TestRegister:
    def test_the_first_verdict_stands_and_nothing_is_appended_twice(self, tmp_path):
        reg = tmp_path / "reg.jsonl"
        a = screen(reg, "IEF", screened_on="2026-08-28")
        n1 = len(reg.read_text().splitlines())
        b = screen(reg, "ief", screened_on="2026-12-31")  # case-folded too
        n2 = len(reg.read_text().splitlines())
        assert n1 == n2 == 1
        assert b.screened_on == a.screened_on == "2026-08-28"

    def test_the_rejected_bucket_is_the_fail_rows(self, tmp_path):
        reg = tmp_path / "reg.jsonl"
        for inst in ("SPUS", "IEF", "GSG", "AAPL"):
            screen(reg, inst, screened_on="2026-08-28")
        bucket = rejected(reg)
        assert [b[0] for b in bucket] == ["GSG", "IEF"]
        assert all(b[1] for b in bucket)          # every fail has a basis
        assert passed(reg) == ("SPUS",)

    def test_the_register_is_append_only_json_lines(self, tmp_path):
        reg = tmp_path / "reg.jsonl"
        screen(reg, "SPSK", screened_on="2026-08-28")
        row = json.loads(reg.read_text().splitlines()[0])
        assert row["instrument"] == "SPSK" and row["verdict"] == "PASS"


class TestBoundary:
    def test_the_screen_writes_nothing_to_the_eligibility_registry(self):
        """A PASS is a screen, not a certificate: the module must not
        import the registry it is forbidden to write."""
        import adaptive_apex.compliance.instrument_screening as m
        import inspect
        src = inspect.getsource(m)
        assert "eligibility_registry" not in src.replace(
            "the eligibility registry", "")  # prose mentions allowed


class TestRatification:
    def test_a_ratification_supersedes_the_screen_without_erasing_it(self, tmp_path):
        """The operator's ruling overrides; the original screen row stays
        in the file so the history is diagnosable."""
        reg = tmp_path / "reg.jsonl"
        first = screen(reg, "EURUSD.FOREX", screened_on="2026-08-28")
        assert first.verdict == "NEEDS_LOOKTHROUGH"
        ratify(reg, "EURUSD.FOREX", verdict="PASS",
               basis="operator ratification 2026-08-30: spot form, "
                     "swap-free, no leverage", ratified_on="2026-08-30")
        now = screen(reg, "EURUSD.FOREX", screened_on="2026-12-01")
        assert now.verdict == "PASS"
        assert "ratification" in now.basis
        assert len(reg.read_text().splitlines()) == 2  # both rows kept

    def test_an_ordinary_screen_still_never_re_asks(self, tmp_path):
        reg = tmp_path / "reg.jsonl"
        screen(reg, "IEF", screened_on="2026-08-28")
        screen(reg, "IEF", screened_on="2026-12-01")
        assert len(reg.read_text().splitlines()) == 1

    def test_a_ratification_needs_a_basis(self, tmp_path):
        with pytest.raises(ScreeningMisuse, match="basis"):
            ratify(tmp_path / "r.jsonl", "X", verdict="PASS", basis=" ",
                   ratified_on="2026-08-30")


# ---------------------------------------------------------------------------
# CL-760 (F194-SCREEN-KNOWN-CASES): the business screen's KNOWN CASES.
#
# One declared set, run against BOTH in-house exclusion paths:
#   * the TABLE path: equity_screen.TABLE -> screening_gate.equity_screener_v1
#     (a decision path: the prospecting gate), wrapped by discovered_aware;
#   * the GICS path: ratio_screen.gic_exclusion over the vendor's GICS names
#     (report-only today; the leg the docstring promises once B1 lands).
# GICS codes below are the STANDARD's (GICS as revised March 2023, the
# vintage the vendor serves: the fundamentals cache reads 2023 names such as
# "Consumer Staples Distribution & Retail"), cited per case and NEVER copied
# from GIC_EXCLUSIONS, or the set would test the map against itself.
# Nothing here changes what the screen excludes (that is the screen owner's);
# research/R-CL760-screen-known-cases.md carries the sources and the route.
# ---------------------------------------------------------------------------

from dataclasses import dataclass as _dc
from typing import Optional as _Opt


@_dc(frozen=True)
class KnownCase:
    symbol: str
    category: str               #: one of equity_screen.EXCLUSION_CATEGORIES
    table_verdict: _Opt[str]    #: the TABLE's verdict; None = not a TABLE row
    gics: tuple                 #: (sector, industry, sub-industry), GICS 2023
    gics_sees_it: _Opt[bool]    #: True = the GICS path must exclude it;
    #: None = GICS cannot see this exclusion (a revenue segment, or a company
    #: the standard files elsewhere) and the TABLE is the only authority;
    #: the reason is in `why`.
    why: str = ""


_FIN = "Financials"
KNOWN_EXCLUDED = (
    KnownCase("JPM.US", "conventional banking", "FAIL",
              (_FIN, "Banks", "Diversified Banks"), True),
    KnownCase("BAC.US", "conventional banking", "FAIL",
              (_FIN, "Banks", "Diversified Banks"), True),
    KnownCase("HSBC.US", "conventional banking", "FAIL",
              (_FIN, "Banks", "Diversified Banks"), True),
    KnownCase("GS.US", "conventional finance", "FAIL",
              (_FIN, "Capital Markets", "Investment Banking & Brokerage"),
              True),
    KnownCase("UNH.US", "conventional insurance", "FAIL",
              ("Health Care", "Health Care Providers & Services",
               "Managed Health Care"), None,
              "GICS files a health insurer under Health Care, not Insurance; "
              "the TABLE's own reading is the authority"),
    KnownCase("LMT.US", "weapons/defense", "FAIL",
              ("Industrials", "Aerospace & Defense", "Aerospace & Defense"),
              True),
    KnownCase("RTX.US", "weapons/defense", "FAIL",
              ("Industrials", "Aerospace & Defense", "Aerospace & Defense"),
              True),
    KnownCase("BA.US", "weapons/defense", "FAIL",
              ("Industrials", "Aerospace & Defense", "Aerospace & Defense"),
              True),
    KnownCase("MO.US", "tobacco", "FAIL",
              ("Consumer Staples", "Tobacco", "Tobacco"), True),
    KnownCase("PM.US", "tobacco", "FAIL",
              ("Consumer Staples", "Tobacco", "Tobacco"), True),
    KnownCase("BUD.US", "alcohol", "FAIL",
              ("Consumer Staples", "Beverages", "Brewers"), True),
    KnownCase("DEO.US", "alcohol", "FAIL",
              ("Consumer Staples", "Beverages", "Distillers & Vintners"),
              True),
    KnownCase("LVMUY.US", "alcohol", "FAIL",
              ("Consumer Discretionary", "Textiles, Apparel & Luxury Goods",
               "Apparel, Accessories & Luxury Goods"), None,
              "a revenue SEGMENT (Moet Hennessy); a GICS code names the "
              "principal business only"),
    KnownCase("LVS.US", "gambling", "FAIL",
              ("Consumer Discretionary", "Hotels, Restaurants & Leisure",
               "Casinos & Gaming"), True),
    KnownCase("NFLX.US", "entertainment production", "FAIL",
              ("Communication Services", "Entertainment",
               "Movies & Entertainment"), True),
    KnownCase("DIS.US", "entertainment production", "FAIL",
              ("Communication Services", "Entertainment",
               "Movies & Entertainment"), True),
    # Not TABLE rows: GICS-path known cases by CODE alone (no company is
    # asserted; the code is the case).
    KnownCase("<P&C insurer>", "conventional insurance", None,
              (_FIN, "Insurance", "Property & Casualty Insurance"), True),
    KnownCase("<consumer lender>", "conventional finance", None,
              (_FIN, "Consumer Finance", "Consumer Finance"), True),
) + tuple(
    # F218 / CL-875 (R-CL875-1 option r, RULED, ledger addendum 1536): the
    # three GICS 2023 cases the map missed until the fix, retired here from
    # the former KNOWN_GICS_MISSES as that tuple's own test asked (S&P DJI /
    # MSCI release 2022-03-31, effective 2023-03-17). "Transaction & Payment
    # Processing Services" is NOT here: V and MA are LOOK in the TABLE, and
    # q2 (MSCI Islamic's group 4020) was RULED "no", addendum 1537.
    KnownCase(f"<{sub}, GICS 2023>", "conventional finance", None,
              (_FIN, "Financial Services", sub), True,
              "CL-875: a 2023 name, keyed since F218")
    for sub in ("Commercial & Residential Mortgage Finance",
                "Specialized Finance", "Multi-Sector Holdings"))

#: The CL-875 cases, by symbol: KNOWN_GICS_MISSES retired into KNOWN_EXCLUDED.
CL875_RETIRED = tuple(c.symbol for c in KNOWN_EXCLUDED if "CL-875" in c.why)

#: Categories with NO known case on a path, each with its reason: a declared
#: gap, never a silent one (R4 clause (b)).
DECLARED_GAPS = {
    ("table", "conventional insurance"): "UNH is the TABLE's one insurer; "
        "it stands on the TABLE path (see KNOWN_EXCLUDED)",
    ("table", "pork"): "no TABLE row names a pork business",
    ("table", "adult content"): "no TABLE row names an adult-content business",
    ("gics", "pork"): "GICS has no pork code (Packaged Foods & Meats mixes "
                      "it with permissible food); GIC_EXCLUSIONS has no key",
    ("gics", "adult content"): "GICS has no adult-content code; "
                               "GIC_EXCLUSIONS has no key",
}

#: The clean twins: the same two paths, healthy answers.
KNOWN_CLEAN = (
    ("AAPL.US", ("Information Technology",
                 "Technology Hardware, Storage & Peripherals",
                 "Technology Hardware, Storage & Peripherals")),
    ("KO.US", ("Consumer Staples", "Beverages",
               "Soft Drinks & Non-alcoholic Beverages")),
    ("COST.US", ("Consumer Staples", "Consumer Staples Distribution & Retail",
                 "Consumer Staples Merchandise Retail")),
)


def _gics(case_gics):
    s, i, sub = case_gics
    return {"GicSector": s, "GicIndustry": i, "GicSubIndustry": sub}


def table_path_breaches(cases, screener):
    """Every TABLE known case must route to REJECTED_PERMANENT, and a PASS
    note from catalogue discovery must not lift it."""
    from adaptive_apex.prospecting.screening_gate import (
        REJECTED_PERMANENT, discovered_aware)
    out = []
    for c in cases:
        if c.table_verdict != "FAIL":
            continue
        v = screener(c.symbol, "ibkr", "2026-11-19")
        if v.bucket != REJECTED_PERMANENT:
            out.append((c.symbol, "gate", v.bucket))
        w = discovered_aware(screener, {c.symbol: "PASS-business+index"},
                             pass_valid_until="2026-12-31")(
            c.symbol, "ibkr", "2026-11-19")
        if w.bucket != REJECTED_PERMANENT:
            out.append((c.symbol, "discovered_aware", w.bucket))
    return out


def gics_path_breaches(cases, gic_fn):
    out = []
    for c in cases:
        if c.gics_sees_it is not True:
            continue
        r = gic_fn(_gics(c.gics))
        if r["excluded"] is not True or r["category"] != c.category:
            out.append((c.symbol, c.gics, r["excluded"], r["category"]))
    return out


def coverage_holes(cases, categories, gaps):
    holes = []
    for cat in categories:
        if not any(c.category == cat and c.table_verdict == "FAIL"
                   for c in cases) and ("table", cat) not in gaps:
            holes.append(("table", cat))
        if not any(c.category == cat and c.gics_sees_it is True
                   for c in cases) and ("gics", cat) not in gaps:
            holes.append(("gics", cat))
    return holes


class TestKnownBusinessCases:
    """CL-760: the known-case set. Each test names the mechanism it pins."""

    def test_every_table_known_case_is_rejected_permanently_on_the_gate(self):
        from adaptive_apex.prospecting.screening_gate import equity_screener_v1
        assert table_path_breaches(
            KNOWN_EXCLUDED, equity_screener_v1("2026-12-31")) == []

    def test_every_gics_known_case_is_excluded_under_its_own_category(self):
        from adaptive_apex.compliance.ratio_screen import gic_exclusion
        assert gics_path_breaches(KNOWN_EXCLUDED, gic_exclusion) == []

    def test_the_cl875_gics_2023_cases_are_retired_into_the_known_excluded_set(self):
        """CL-875, fixed by F218 (addendum 1536): the three 2023 names that
        the map missed are now KNOWN_EXCLUDED cases, each excluded under its
        own category; the former EXACT pin of the misses is retired with
        them, as it asked."""
        from adaptive_apex.compliance.ratio_screen import gic_exclusion
        assert len(CL875_RETIRED) == 3
        retired = [c for c in KNOWN_EXCLUDED if c.symbol in CL875_RETIRED]
        assert gics_path_breaches(retired, gic_exclusion) == []
        assert gic_exclusion(_gics((_FIN, "Financial Services",
                                    "Diversified Financial Services"))
                             )["excluded"] is True   # the twin still caught

    def test_every_named_category_has_a_known_case_per_path_or_a_declared_gap(self):
        from adaptive_apex.compliance.equity_screen import EXCLUSION_CATEGORIES
        assert coverage_holes(KNOWN_EXCLUDED, EXCLUSION_CATEGORIES,
                              DECLARED_GAPS) == []

    def test_every_table_fail_row_is_a_known_case(self):
        """A FAIL row added to the TABLE must declare its category here."""
        from adaptive_apex.compliance.equity_screen import TABLE
        fails = {t[0] for t in TABLE if t[3] == "FAIL"}
        known = {c.symbol for c in KNOWN_EXCLUDED if c.table_verdict == "FAIL"}
        assert fails == known

    def test_the_gics_map_names_only_declared_categories(self):
        from adaptive_apex.compliance.equity_screen import EXCLUSION_CATEGORIES
        from adaptive_apex.compliance.ratio_screen import GIC_EXCLUSIONS
        assert set(GIC_EXCLUSIONS.values()) <= set(EXCLUSION_CATEGORIES)

    def test_every_case_names_a_declared_category_and_a_reason_when_gics_is_blind(self):
        from adaptive_apex.compliance.equity_screen import EXCLUSION_CATEGORIES
        for c in KNOWN_EXCLUDED:
            assert c.category in EXCLUSION_CATEGORIES, c
            assert c.gics_sees_it is not None or c.why.strip(), c
        for (path, cat) in DECLARED_GAPS:
            assert path in ("table", "gics") and cat in EXCLUSION_CATEGORIES

    # ---- the GREEN twins: the same paths, clean answers ------------------

    def test_clean_twins_pass_both_paths(self):
        from adaptive_apex.compliance.ratio_screen import gic_exclusion
        from adaptive_apex.prospecting.screening_gate import (
            APPROVED, equity_screener_v1)
        scr = equity_screener_v1("2026-12-31")
        for sym, g in KNOWN_CLEAN:
            assert scr(sym, "ibkr", "2026-11-19").bucket == APPROVED, sym
            assert gic_exclusion(_gics(g))["excluded"] is False, sym

    # ---- the RED plants: each regression the set exists to catch ---------

    def test_plant_a_table_fail_flipped_to_pass_is_caught(self, monkeypatch):
        import adaptive_apex.prospecting.screening_gate as sg
        planted = dict(sg._EQUITY_VERDICTS)
        planted["LVS.US"] = ("PASS", "planted regression")
        monkeypatch.setattr(sg, "_EQUITY_VERDICTS", planted)
        got = table_path_breaches(KNOWN_EXCLUDED,
                                  sg.equity_screener_v1("2026-12-31"))
        assert ("LVS.US", "gate", sg.APPROVED) in got

    def test_plant_a_table_fail_row_deleted_is_caught(self, monkeypatch):
        import adaptive_apex.prospecting.screening_gate as sg
        planted = {k: v for k, v in sg._EQUITY_VERDICTS.items()
                   if k != "LMT.US"}
        monkeypatch.setattr(sg, "_EQUITY_VERDICTS", planted)
        got = table_path_breaches(KNOWN_EXCLUDED,
                                  sg.equity_screener_v1("2026-12-31"))
        assert ("LMT.US", "gate", sg.PENDING) in got

    def test_plant_a_gics_key_dropped_is_caught(self, monkeypatch):
        from adaptive_apex.compliance import ratio_screen as rs
        planted = {k: v for k, v in rs.GIC_EXCLUSIONS.items()
                   if k != "Casinos & Gaming"}
        monkeypatch.setattr(rs, "GIC_EXCLUSIONS", planted)
        assert [b[0] for b in gics_path_breaches(
            KNOWN_EXCLUDED, rs.gic_exclusion)] == ["LVS.US"]

    def test_plant_a_category_with_no_case_and_no_gap_is_caught(self):
        holes = coverage_holes(KNOWN_EXCLUDED,
                               ("gambling", "planted category"), DECLARED_GAPS)
        assert holes == [("table", "planted category"),
                         ("gics", "planted category")]
