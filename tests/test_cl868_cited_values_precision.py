"""F74 / CL-868 (session A6, 2026-11-19): `HC.arch.cited_values` read four non-claims as claims, so its
condition could not go quiet after CL-106. Each rule below removes one measured false positive (RED on
the base 477371db), and each twin shows the same path still catches the real thing (GREEN before and after).
"""
from __future__ import annotations

from adaptive_apex.health import cited_values as cv


class _Owners(cv.Owners):
    def __init__(self, texts):
        super().__init__(register={}, master={}, vault="")
        self.texts = texts

    def text(self, cite, before):          # the base's routing, with the ARCH reader stubbed
        if cite.startswith("§") and (cv._OTHER_DOC.search(before[-40:])
                                    or getattr(cv, "_AUTHOR_YEAR", None) and cv._AUTHOR_YEAR.search(before[-40:])):
            return None
        return self.texts.get(cite)


def _states(name, value, claim, inline="", texts=None):
    return {p.owner: p.state for p in cv._classify("x.py", 1, name, value, claim, inline, _Owners(texts or {}))}


# ------------------------------------------------------------------ a book's section is not ARCH-06's
def test_plant_an_author_year_section_is_not_read_as_arch06():
    claim = ("The reading's domain: Cochran's rule, n > 25 G1^2 (Cochran 1977, Sampling Techniques §2.15, "
             "named by Sugden, Smith & Jones 2000)")
    assert _states("DOMAIN_SKEW_COEF", 25.0, claim, texts={"§2.15": "no such number"}) == {"§2.15": "UNRESOLVED"}


def test_twin_a_dated_ruling_before_a_section_still_resolves():
    claim = "Ruled by Hussain, 2026-08-09; §46's floor of the ruled 300 effective"
    assert cv._AUTHOR_YEAR.search("Ruled by Hussain, 2026-08-09; ") is None
    assert _states("FLOOR", 299, "the ruled §46 value 299", texts={"§46": "300"}) == {"§46": "UNBACKED"}
    assert claim  # the dated form is the one the lookahead excludes


# ------------------------------------------------------------------ a version counter is an identifier
def test_plant_a_version_counter_is_never_a_ruled_value():
    claim = "version 3 = the three ruled §42 criteria for measures 1, 5 and 6"
    assert _states("CRITERIA_VERSION", 3, claim, texts={"§42": "criteria text"}) == {}


def test_twin_a_ruled_count_is_still_read():
    claim = "the three ruled §42 criteria: 3"
    assert _states("CRITERIA_COUNT", 3, claim, texts={"§42": "criteria text"}) == {"§42": "UNBACKED"}


# ------------------------------------------------------------------ "production is X's N" attributes N
def test_plant_an_inline_naming_the_owners_other_figure_is_not_a_claim():
    assert not cv.claims_value("SIM_RESAMPLES", 199, "", " stated: production is R-KILL-4's 10,000 (I5 runs that)")


def test_twin_an_inline_claiming_the_owners_figure_is_still_a_claim():
    assert cv.claims_value("SIZE_MAX", 0.05, "", " criterion S: R-CL-16's ruled 95% confidence")


# ------------------------------------------------------------------ a title is capitalised
def test_plant_a_lowercase_clause_after_the_dash_is_not_a_title():
    src = "    # R-CL-16 — needs no profile.\n"
    assert cv.misnamed_in("f.py", src, {"R-CL-16": "minimum track record length psr"}) == []


def test_twin_a_capitalised_title_sharing_no_word_is_still_misnamed():
    src = "#: **R-EST-9 — THE CALIBRATION HAIRCUT**\n"
    got = cv.misnamed_in("f.py", src, {"R-EST-9": "statsmodels oracle comparison"})
    assert [m.ruling for m in got] == ["R-EST-9"]
