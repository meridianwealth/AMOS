"""The ratio screens, COMPUTED in-house from a fundamentals snapshot —
build-order item 8 legs 2 and 3 (addendum 307). Measured, recorded,
gating NOTHING: the certified-index verdict remains the screen.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `equity_screen.RATIO_GAP`:
"ratio screens ... NOT computed in-house: EODHD fundamentals returned 403".
The ALL-IN-ONE plan was purchased 2026-09-17 and the endpoint carries every
input (probed on VOD.LSE and AMD.US, addendum 306/307). What the estate did
in its absence: deferred the ratio half of the screen to the certifying
board and could not see, for any name, HOW close it sat to a line.

**THE METHODOLOGY IS NOT RULED, AND THIS MODULE DOES NOT RULE IT.**
`DR02-interim-sharia-screening-framework` item 5 — "ratify the screening
basis: which standard, which ratios, which thresholds" — is OPEN and is
carried to the Sharia authority on appointment (ledger 754-757). So the
calculator is PARAMETRISED by methodology, each set named with its
thresholds and its source, and the DEFAULT is the S&P Shariah set because
S&P's board is the one the estate already defers to through SPUS/SPWO
(addendum 306). Every report carries `provisional=True` and the DR02
citation. A discrepancy in the estate's own record is stated here rather
than silently fixed: the ledger (23882) and `equity_screen.py` call
"debt/mcap < 33%" an AAOIFI screen; AAOIFI Shari'ah Standard 21 uses 30%,
and 33% is the S&P/DJIM figure.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE: every ratio is reported
with its numerator, denominator, threshold and HEADROOM, so a name sitting
at 31% under a 33% line is visible as such — the thing a board's pass/fail
never shows. An input that is absent yields UNMEASURED for that ratio,
never a pass (the cost registry's rule: no silent zero).

R1 — BASES (cited from knowledge, not fetched; labelled):
  * S&P Shariah Indices Methodology: debt / 36-month average market cap
    < 33%; (cash + interest-bearing securities) / 36-month avg mcap < 33%;
    accounts receivable / 36-month avg mcap < 49%; impure revenue < 5%.
  * Dow Jones Islamic Market Indices Methodology: debt, cash-and-interest
    securities, and receivables each < 33% of trailing 24-month average
    market cap; impure revenue < 5%.
  * AAOIFI Shari'ah Standard No. 21 (Financial Paper): interest-bearing
    debt < 30% of market cap; interest-bearing deposits/securities < 30%
    of market cap; impermissible income < 5% of total income.
  * Averaged market cap here = mean over the last N month-end ADJUSTED
    closes x CURRENT shares outstanding. Adjusted closes are split-
    comparable to today's count; buybacks/issuance and the dividend
    adjustment bias the figure (stated on every report). The exact form
    needs unadjusted closes x shares-at-date — a follow-up, filed.
  * GICS industry names used for the exclusion map are the standard's own
    (MSCI/S&P GICS). Unknown or absent GIC code -> UNMEASURED, fail-closed:
    unknown is not clean.

DETERMINISM: pure functions over dicts; no clock (the snapshot's own dates
are the dates); no network (fetching is `scripts/fetch_fundamentals.py`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

#: Named methodologies. Thresholds are "strictly less than". mcap_months
#: None means current market capitalisation.
METHODOLOGIES: Mapping[str, Mapping] = {
    "sp_shariah": {
        "label": "S&P Shariah Indices Methodology",
        "debt_pct": 33.0, "cash_interest_pct": 33.0, "receivables_pct": 49.0,
        "impure_income_pct": 5.0, "mcap_months": 36,
        "basis": "S&P Dow Jones Indices, S&P Shariah methodology (cited "
                 "from knowledge, not fetched)"},
    "djim": {
        "label": "Dow Jones Islamic Market Indices Methodology",
        "debt_pct": 33.0, "cash_interest_pct": 33.0, "receivables_pct": 33.0,
        "impure_income_pct": 5.0, "mcap_months": 24,
        "basis": "S&P Dow Jones Indices, DJIM methodology (cited from "
                 "knowledge, not fetched)"},
    "aaoifi_21": {
        "label": "AAOIFI Shari'ah Standard No. 21",
        "debt_pct": 30.0, "cash_interest_pct": 30.0, "receivables_pct": None,
        "impure_income_pct": 5.0, "mcap_months": None,
        "basis": "AAOIFI SS 21 (cited from knowledge, not fetched)"},
}
DEFAULT_METHODOLOGY = "sp_shariah"
PROVISIONAL_NOTE = ("PROVISIONAL: the screening basis (standard, ratios, "
                    "thresholds) is DR02 item 5, open, reserved for the "
                    "Sharia authority on appointment; default = S&P because "
                    "S&P's board is the one deferred to via SPUS/SPWO")

#: GICS industry / sub-industry names -> the screen's exclusion category
#: (equity_screen.py's own list: conventional banking/insurance/finance,
#: alcohol, tobacco, pork, gambling, adult content, weapons/defense,
#: entertainment production). Names are GICS's own.
GIC_EXCLUSIONS: Mapping[str, str] = {
    "Banks": "conventional banking", "Diversified Banks": "conventional banking",
    "Regional Banks": "conventional banking", "Thrifts & Mortgage Finance":
    "conventional finance", "Consumer Finance": "conventional finance",
    "Capital Markets": "conventional finance", "Diversified Financial Services":
    "conventional finance", "Mortgage Real Estate Investment Trusts (REITs)":
    "conventional finance", "Insurance": "conventional insurance",
    "Life & Health Insurance": "conventional insurance",
    "Property & Casualty Insurance": "conventional insurance",
    "Multi-line Insurance": "conventional insurance",
    "Reinsurance": "conventional insurance", "Insurance Brokers":
    "conventional insurance",
    "Tobacco": "tobacco", "Brewers": "alcohol", "Distillers & Vintners": "alcohol",
    "Casinos & Gaming": "gambling", "Aerospace & Defense": "weapons/defense",
    "Movies & Entertainment": "entertainment production",
    # F218 / CL-875 (R-CL875-1 option r, RULED by Hussain, ledger addendum
    # 1536): the 17 March 2023 GICS revision moved these out of names the
    # keys above match. Parity with the pre-2023 map, name for name (S&P DJI
    # and MSCI, 31 March 2022 change summary): nothing clean before becomes
    # excluded. Transaction & Payment Processing Services (V, MA) is NOT
    # added: q2 RULED "no", addendum 1537. The pre-2023 keys stay, because a
    # vendor may still serve an old-vintage row.
    "Commercial & Residential Mortgage Finance": "conventional finance",
    "Specialized Finance": "conventional finance",
    "Multi-Sector Holdings": "conventional finance",
}


class RatioMisuse(Exception):
    """Asked to compute against a methodology or an input that is not there."""


@dataclass(frozen=True)
class RatioLine:
    name: str
    numerator: Optional[float]
    denominator: Optional[float]
    value_pct: Optional[float]
    threshold_pct: Optional[float]
    within: Optional[bool]          #: None = UNMEASURED
    headroom_pct: Optional[float]   #: threshold - value; negative = over
    basis: str


@dataclass(frozen=True)
class RatioReport:
    symbol: str
    methodology: str
    provisional: bool
    as_of_balance_sheet: Optional[str]
    mcap_basis: str
    lines: Tuple[RatioLine, ...]
    impure_income: Mapping
    exclusion: Mapping
    all_within: Optional[bool]      #: None if any line UNMEASURED
    notes: Tuple[str, ...] = field(default_factory=tuple)

    def as_dict(self) -> dict:
        return {"symbol": self.symbol, "methodology": self.methodology,
                "provisional": self.provisional,
                "as_of_balance_sheet": self.as_of_balance_sheet,
                "mcap_basis": self.mcap_basis,
                "lines": [l.__dict__ for l in self.lines],
                "impure_income": dict(self.impure_income),
                "exclusion": dict(self.exclusion),
                "all_within": self.all_within, "notes": list(self.notes)}


def _num(v) -> Optional[float]:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def latest_balance_sheet(fund: Mapping) -> Tuple[Optional[str], Mapping]:
    q = (((fund.get("Financials") or {}).get("Balance_Sheet") or {})
         .get("quarterly") or {})
    if not q:
        return None, {}
    last = sorted(q)[-1]
    return last, q[last] or {}


def gic_exclusion(general: Mapping) -> dict:
    """Leg 2: the exclusion list applied from the vendor's GICS codes.
    Absent code -> UNMEASURED (None), never clean.

    F218 / CL-875 (R-CL875-1 option r, RULED, ledger addendum 1536): the
    same rule extended from an ABSENT code to an UNKNOWN one. A row reads
    clean only when its sub-industry name is one the screen knows
    (`gics_names.KNOWN_SUB_INDUSTRIES`, either vintage, from the standard's
    own documents). A sub-industry that is absent, renamed, misspelt or of
    a vintage the screen has not read, and that no key excludes, reads
    UNMEASURED: a taxonomy revision or a vendor's spelling must fail
    closed, never read clean (the shipped map read the 2023 names of three
    excluded sub-industries, and "Movies and Entertainment", as clean)."""
    from adaptive_apex.compliance.gics_names import KNOWN_SUB_INDUSTRIES
    ind = (general or {}).get("GicIndustry")
    sub = (general or {}).get("GicSubIndustry")
    sector = (general or {}).get("GicSector")
    if not (ind or sub or sector):
        return {"excluded": None, "category": None,
                "basis": "no GICS code on the snapshot — UNMEASURED, "
                         "fail-closed (unknown is not clean)"}
    for key in (sub, ind):
        if key in GIC_EXCLUSIONS:
            return {"excluded": True, "category": GIC_EXCLUSIONS[key],
                    "basis": f"GICS {key!r} -> {GIC_EXCLUSIONS[key]} "
                             "(equity_screen.py's exclusion list, applied "
                             "from the vendor's GICS code)"}
    if sub not in KNOWN_SUB_INDUSTRIES:
        return {"excluded": None, "category": None,
                "basis": f"GICS sub-industry {sub!r} (sector {sector!r} / "
                         f"industry {ind!r}) is not a GICS sub-industry name "
                         "this screen knows (vintage unknown): UNMEASURED, "
                         "fail-closed (unknown is not clean)"}
    return {"excluded": False, "category": None,
            "basis": f"GICS sector {sector!r} / industry {ind!r} / "
                     f"sub-industry {sub!r} not on the exclusion list"}


def averaged_market_cap(monthly_closes: Sequence[Tuple[str, float]],
                        shares_outstanding: Optional[float],
                        months: Optional[int],
                        current_mcap: Optional[float]) -> Tuple[Optional[float], str]:
    """Denominator per the methodology. Returns (value, basis)."""
    if months is None:
        if current_mcap is None:
            return None, "current market cap absent on the snapshot"
        return current_mcap, "current market capitalisation (Highlights)"
    if not monthly_closes or shares_outstanding is None:
        if current_mcap is None:
            return None, (f"{months}-month average unavailable (no closes or "
                          "no shares outstanding) and current mcap absent")
        return current_mcap, (f"INTERIM: current market cap stands in — the "
                              f"{months}-month average needs monthly closes "
                              "and shares outstanding, one of which is absent")
    tail = list(monthly_closes)[-months:]
    if len(tail) < months:
        note = (f"{len(tail)} of {months} month-ends available; average "
                "over what exists")
    else:
        note = f"{months} month-ends"
    avg = sum(c for _, c in tail) / len(tail) * shares_outstanding
    return avg, (f"{note}: mean(adjusted month-end close) x current shares "
                 f"outstanding {shares_outstanding:.0f} — adjusted closes "
                 "are split-comparable to today's count; buybacks/issuance "
                 "and the dividend adjustment bias this (exact form: "
                 "unadjusted close x shares-at-date, filed)")


def ratio_report(symbol: str, fund: Mapping, *,
                 monthly_closes: Sequence[Tuple[str, float]] = (),
                 methodology: str = DEFAULT_METHODOLOGY) -> RatioReport:
    """Leg 3. Each ratio with its inputs, threshold and headroom. An absent
    input makes that line UNMEASURED and the report's `all_within` None."""
    m = METHODOLOGIES.get(methodology)
    if m is None:
        raise RatioMisuse(f"unknown methodology {methodology!r}; the named "
                          f"sets are {sorted(METHODOLOGIES)}")
    bs_date, bs = latest_balance_sheet(fund)
    hi = fund.get("Highlights") or {}
    ss = fund.get("SharesStats") or {}
    shares = _num(ss.get("SharesOutstanding"))
    current_mcap = _num(hi.get("MarketCapitalization"))
    denom, mcap_basis = averaged_market_cap(monthly_closes, shares,
                                            m["mcap_months"], current_mcap)
    # DEFECT FOUND BY THE FIRST LIVE MEASUREMENT, KEPT AS A NOTE (addendum
    # 307): ADR snapshots carry the balance sheet in the HOME currency
    # (TM.US: JPY; NVO.US: DKK; SAP.US: EUR) against a USD market cap, and
    # the first run printed TM at -19,425 pp headroom. A ratio across two
    # currencies is a multiply nobody ruled. Mismatch -> every mcap-
    # denominated line UNMEASURED; an FX-at-date conversion is a follow-up
    # with its own basis, never a silent factor here.
    bs_ccy = ((fund.get("Financials") or {}).get("Balance_Sheet") or {}).get(
        "currency_symbol")
    mcap_ccy = (fund.get("General") or {}).get("CurrencyCode")
    ccy_mismatch = bool(bs_ccy and mcap_ccy and str(bs_ccy) != str(mcap_ccy))
    if ccy_mismatch:
        denom, mcap_basis = None, (
            f"CURRENCY MISMATCH: balance sheet in {bs_ccy}, market cap in "
            f"{mcap_ccy} — no silent FX conversion; UNMEASURED until an "
            "FX-at-date conversion with its own basis exists (filed)")
    debt = _num(bs.get("shortLongTermDebtTotal"))
    if debt is None:
        st, lt = _num(bs.get("shortTermDebt")), _num(bs.get("longTermDebt"))
        debt = (st or 0.0) + (lt or 0.0) if (st is not None or lt is not None) else None
        debt_basis = "shortTermDebt + longTermDebt (shortLongTermDebtTotal absent)"
    else:
        debt_basis = "shortLongTermDebtTotal"
    cash_int = _num(bs.get("cashAndShortTermInvestments"))
    if cash_int is None:
        c, s = _num(bs.get("cash")), _num(bs.get("shortTermInvestments"))
        cash_int = (c or 0.0) + (s or 0.0) if (c is not None or s is not None) else None
        cash_basis = "cash + shortTermInvestments (cashAndShortTermInvestments absent)"
    else:
        cash_basis = ("cashAndShortTermInvestments (longTermInvestments "
                      "excluded: may be equity stakes, not interest-bearing)")
    recv = _num(bs.get("netReceivables"))

    def line(name, num, num_basis, thr):
        if thr is None:
            return RatioLine(name, num, denom, None, None, None, None,
                             f"{num_basis}; no threshold under {m['label']}")
        if num is None or denom in (None, 0.0):
            return RatioLine(name, num, denom, None, thr, None, None,
                             f"{num_basis}; UNMEASURED — "
                             + ("numerator absent" if num is None else
                                "denominator absent or zero"))
        pct = 100.0 * num / denom
        return RatioLine(name, num, denom, pct, thr, pct < thr, thr - pct,
                         f"{num_basis} / {mcap_basis}")

    lines = (line("debt_to_mcap", debt, debt_basis, m["debt_pct"]),
             line("cash_interest_to_mcap", cash_int, cash_basis,
                  m["cash_interest_pct"]),
             line("receivables_to_mcap", recv, "netReceivables",
                  m["receivables_pct"]))
    judged = [l.within for l in lines if l.threshold_pct is not None]
    all_within = (None if any(w is None for w in judged)
                  else all(judged))
    return RatioReport(
        symbol=symbol, methodology=methodology, provisional=True,
        as_of_balance_sheet=bs_date, mcap_basis=mcap_basis, lines=lines,
        impure_income={"not_applicable": (
            "impermissible income share is not a statement line in any "
            "fundamentals feed; the 5% test remains the certifying board's "
            f"(threshold {m['impure_income_pct']}% under {m['label']})")},
        exclusion=gic_exclusion(fund.get("General") or {}),
        all_within=all_within,
        notes=(PROVISIONAL_NOTE, m["basis"],
               *(("currency mismatch: ratios UNMEASURED",) if ccy_mismatch else ()),
               "gates NOTHING: the certified-index verdict remains the "
               "screen (item 8 step 4 vocabulary unchanged)"))


def month_end_closes(daily: Sequence[Tuple[str, float]]) -> List[Tuple[str, float]]:
    """(YYYY-MM-DD, close) daily rows -> last close of each month."""
    by_month: Dict[str, Tuple[str, float]] = {}
    for d, c in daily:
        by_month[d[:7]] = (d, c)
    return [by_month[k] for k in sorted(by_month)]
