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
