"""F218 / CL-875: the Sharia screen's GICS leg reads the 2023 vintage, and an unknown name fails closed.

RULED by Hussain, ledger addendum 1536 (R-CL875-1 q1 "yes", option r) and 1537 (q2 "no"). The design,
sources and gate are `research/R-CL875-1-gics-2023-keys.md`; the gate's run is
`artifacts/cl875_gics_vintage/run1_seeds_875_1875_20261202.json`.

RED plants (the fault, on the pre-fix map): a 2023 Financial Services sub-industry the pre-2023 map
excluded reads clean; a renamed or misspelt excluded name reads clean. GREEN twins: a known clean name
still reads clean, and every known name reads True or False, never None.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from adaptive_apex.compliance.ratio_screen import GIC_EXCLUSIONS, gic_exclusion

REPO = Path(__file__).resolve().parents[1]
NAMES = REPO / "artifacts" / "cl875_gics_vintage" / "gics_names_2026-12-02.json"
FIN = "Financials"
CL875 = ("Commercial & Residential Mortgage Finance", "Specialized Finance", "Multi-Sector Holdings")


def _row(sector, industry, sub):
    return {"GicSector": sector, "GicIndustry": industry, "GicSubIndustry": sub}


def _names():
    return json.loads(NAMES.read_text(encoding="utf-8"))


# ---- RED plants: the fault -------------------------------------------------------------------

@pytest.mark.parametrize("sub", CL875)
def test_plant_a_2023_financial_services_name_is_excluded_not_clean(sub):
    got = gic_exclusion(_row(FIN, "Financial Services", sub))
    assert got["excluded"] is True and got["category"] == "conventional finance", got


@pytest.mark.parametrize("sub", ["Movies and Entertainment", "Movies & Entertainment (New Name)",
                                 "Casinos and Gaming", "Some Future Sub-Industry"])
def test_plant_a_renamed_or_misspelt_name_reads_unmeasured_never_clean(sub):
    got = gic_exclusion(_row("Communication Services", "Entertainment", sub))
    assert got["excluded"] is None, got
    assert repr(sub) in got["basis"] and "UNMEASURED" in got["basis"], got


def test_plant_a_row_with_no_sub_industry_and_no_excluded_key_is_unmeasured():
    got = gic_exclusion({"GicSector": "Information Technology", "GicIndustry": "Software"})
    assert got["excluded"] is None, got


# ---- GREEN twins: the same path, healthy -----------------------------------------------------

def test_twin_a_known_clean_name_still_reads_clean():
    got = gic_exclusion(_row("Information Technology", "Software", "Application Software"))
    assert got["excluded"] is False, got


def test_twin_every_known_name_of_either_vintage_reads_true_or_false_never_none():
    d = _names()
    rows = [(r["sector"], r["industry"], r["name"]) for r in d["v2023"]]
    rows += [(r["sector"], r["industry"], r["name"]) for r in d["pre2023"]]
    nones = [r for r in rows if gic_exclusion(_row(*r))["excluded"] is None]
    assert nones == [] and len(rows) == 163 + 159


def test_twin_parity_every_known_row_reads_the_pre2023_maps_verdict():
    """K1 and K2 of the gate, on the shipped function: nothing clean before 2023 becomes excluded
    (Transaction & Payment Processing Services, V and MA, stays clean: q2 "no"), and nothing
    excluded before reads clean."""
    excluded_subs = {"Tobacco", "Brewers", "Distillers & Vintners", "Casinos & Gaming",
                     "Aerospace & Defense", "Movies & Entertainment"}
    d = _names()
    bad = []
    for r in d["v2023"]:
        truth = (r["sector"] == FIN and r["code"] != "40201060") or r["name"] in excluded_subs
        if gic_exclusion(_row(r["sector"], r["industry"], r["name"]))["excluded"] is not truth:
            bad.append(("2023", r["name"]))
    for r in d["pre2023"]:
        truth = r["sector"] == FIN or r["name"] in excluded_subs
        if gic_exclusion(_row(r["sector"], r["industry"], r["name"]))["excluded"] is not truth:
            bad.append(("pre2023", r["name"]))
    assert bad == []


def test_an_excluded_industry_key_still_excludes_whatever_the_sub_industry_says():
    assert gic_exclusion({"GicIndustry": "Tobacco"})["excluded"] is True
    assert gic_exclusion(_row(FIN, "Banks", "Some Future Bank Name"))["excluded"] is True


def test_absent_codes_still_read_unmeasured():
    assert gic_exclusion({})["excluded"] is None


# ---- the known-name list is the artifact's, not a hand copy ----------------------------------

def test_the_known_name_sets_are_exactly_the_sourced_artifacts():
    from adaptive_apex.compliance import gics_names as G
    d = _names()
    assert G.SUB_INDUSTRIES_2023 == {r["name"] for r in d["v2023"]}
    assert G.SUB_INDUSTRIES_PRE2023 == {r["name"] for r in d["pre2023"]}
    assert G.KNOWN_SUB_INDUSTRIES == G.SUB_INDUSTRIES_2023 | G.SUB_INDUSTRIES_PRE2023
    assert (REPO / G.SOURCE) == NAMES
    # The pin is the COMMITTED blob's hash (LF). A checkout under core.autocrlf=true (the live tree) carries
    # the same bytes with CRLF, so the line endings are normalised before hashing; any other byte still reds.
    lf = NAMES.read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(lf).hexdigest()[:16] == G.SOURCE_SHA256_16


def test_every_exclusion_key_is_a_known_name_or_a_known_industry():
    """A key no vintage carries can never match: it would be a dead key, not an exclusion."""
    d = _names()
    known = ({r["name"] for r in d["v2023"]} | {r["name"] for r in d["pre2023"]}
             | {r["industry"] for r in d["v2023"]} | {r["industry"] for r in d["pre2023"]})
    assert sorted(set(GIC_EXCLUSIONS) - known) == []
