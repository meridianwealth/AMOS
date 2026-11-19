"""F03 / CL-850 (CL-854 its duplicate): ISUS is screened as the fund it IS.

R-CL850-1, RULED A by Hussain 2026-11-19 ("A for 850"). ISUS is the iShares
MSCI USA Islamic UCITS ETF, ISIN IE00B296QM64, the same fund as ISDU; the
screen listed it as a structural FAIL ("conventional unscreened S&P 500 UCITS
fund"). RED plants fail on the code before; GREEN twins pass before and after.
"""

from __future__ import annotations

import json

from adaptive_apex.compliance import instrument_screening as ins


# ---- RED plants ----------------------------------------------------------

def test_a_fresh_register_screens_isus_as_isdu_does(tmp_path):
    p = tmp_path / "reg.jsonl"
    assert ins.screen(p, "ISUS", screened_on="2026-11-19").verdict == "PASS"
    assert ins.screen(p, "ISDU", screened_on="2026-11-19").verdict == "PASS"


def test_isus_is_no_longer_a_structural_fail_and_names_no_spus():
    assert "ISUS" not in ins.STRUCTURAL_FAILS
    assert "IE00B296QM64" in ins.CERTIFIED["ISUS"][0]


# ---- GREEN twins ---------------------------------------------------------

def test_a_ratification_supersedes_the_stored_fail_without_erasing_it(tmp_path):
    p = tmp_path / "reg.jsonl"
    p.write_text(json.dumps({"instrument": "ISUS", "verdict": "FAIL",
                             "basis": "conventional unscreened S&P 500 UCITS fund",
                             "screened_on": "2026-08-28",
                             "equivalent": "SPUS"}) + "\n", encoding="utf-8")
    ins.ratify(p, "ISUS", verdict="PASS", basis="R-CL850-1 (A)",
               ratified_on="2026-11-19")
    assert ins.standing(p)["ISUS"]["verdict"] == "PASS"
    assert "ISUS" not in [r[0] for r in ins.rejected(p)]
    assert len(p.read_text(encoding="utf-8").splitlines()) == 2   # append-only


def test_the_real_conventional_funds_still_fail():
    for sym in ("SPY", "IVV", "VOO"):
        assert ins.STRUCTURAL_FAILS[sym][1] == "SPUS"


# ---- the record says SCREENED, never compliant ----------------------------

def test_the_isus_basis_claims_no_compliance():
    text = " ".join(ins.CERTIFIED["ISUS"]).lower()
    assert "compliant" not in text and "certificate" not in text
