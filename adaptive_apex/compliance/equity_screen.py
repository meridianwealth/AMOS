"""The single-equity screen v1 — business activity + certified-index
membership, with the ratio gap stated on every verdict.

WHAT COULD NOT BE BUILT, STATED FIRST (R1)
===========================================
The AAOIFI/S&P ratio screens (debt/market-cap < 33%, cash-and-interest-
securities/market-cap < 33%, impermissible income < 5% with purification)
need balance sheets. EODHD's fundamentals endpoint returned **403** on
this estate's subscription (probed 2026-08-30) — the ratio inputs are not
purchasable-by-code today. v1 therefore rests on two legs, each named on
every row:

1. **Business-activity screen** — the DJIM-style exclusion list applied
   by category: conventional banking/insurance/finance, alcohol, tobacco,
   pork, gambling, adult content, weapons/defense, and
   entertainment-production. A company whose CORE business is excluded
   FAILS regardless of any ratio.
2. **Certified-index membership** — a company inside the Dow Jones
   Islamic Market / S&P Shariah families passed a REAL Sharia board's
   ratio screens; deferring to that certification is the same posture as
   the certified-fund whitelist. Membership is asserted from the
   assistant's knowledge (snapshot through early 2026), **grade B/C and
   dated**: constituents change quarterly, so every PASS carries
   "verify membership on the next rebalance or when the fundamentals
   feed arrives".

A business-clean name whose membership is NOT known with confidence is
NEEDS_LOOKTHROUGH, never passed by hope. The rejected bucket takes the
core-haram names with reasons, so they are never asked again.

DIVERSITY IS BY CONSTRUCTION, RESULT-BLIND: the table below was composed
across geography (US, Europe, UK, Japan, Taiwan, India), sector (tech,
semis, healthcare, staples, discretionary, energy, materials,
industrials) and volatility (staples/pharma at the calm end, semis and
TSLA at the wild end) BEFORE any price series was consulted — no return,
Sharpe or screen statistic entered the selection.
"""

from __future__ import annotations

#: The business-activity exclusion categories this screen names: leg 1's
#: list above, as data (CL-760). "conventional banking/insurance/finance" is
#: split into its three words, which are the categories
#: `ratio_screen.GIC_EXCLUSIONS` already uses. This constant changes no
#: verdict; it is what `tests/test_instrument_screening.py`'s known-case
#: set must cover on each in-house path, case by case or as a declared gap,
#: so a category added or dropped without a known answer fails the suite.
EXCLUSION_CATEGORIES = (
    "conventional banking", "conventional insurance", "conventional finance",
    "alcohol", "tobacco", "pork", "gambling", "adult content",
    "weapons/defense", "entertainment production",
)

#: (ticker.exchange, region, sector, verdict, basis-note)
#: verdicts: PASS (business-clean + certified-index member),
#: FAIL (core business excluded), LOOK (clean business, membership
#: unconfirmed or mixed segments).
TABLE = (
    # ---- delegated admissions 2026-09-09 (addendum 229): eight further
    # S&P 500 Shariah members, constituency VERIFIED same day against the
    # SPUS holdings list (top-25 by weight; grade B, fund-published data
    # via aggregator). Same certified-index basis as every PASS below;
    # ratio screens remain the certifying board's until B1 lands.
    ("MU.US", "US", "semis", "PASS",
     "S&P 500 Shariah via SPUS holdings, verified 2026-09-09"),
    ("CSCO.US", "US", "tech", "PASS",
     "S&P 500 Shariah via SPUS holdings, verified 2026-09-09"),
    ("LRCX.US", "US", "semis", "PASS",
     "S&P 500 Shariah via SPUS holdings, verified 2026-09-09"),
    ("PANW.US", "US", "tech", "PASS",
     "S&P 500 Shariah via SPUS holdings, verified 2026-09-09"),
    ("ORCL.US", "US", "tech", "PASS",
     "S&P 500 Shariah via SPUS holdings, verified 2026-09-09"),
    ("GEV.US", "US", "energy", "PASS",
     "S&P 500 Shariah via SPUS holdings, verified 2026-09-09"),
    ("KLAC.US", "US", "semis", "PASS",
     "S&P 500 Shariah via SPUS holdings, verified 2026-09-09"),
    ("CRWD.US", "US", "tech", "PASS",
     "S&P 500 Shariah via SPUS holdings, verified 2026-09-09"),
    # ---- US technology / communication
    ("AAPL.US", "US", "tech", "PASS", "DJIM/S&P Shariah member"),
    ("MSFT.US", "US", "tech", "PASS", "DJIM/S&P Shariah member"),
    ("GOOGL.US", "US", "tech", "PASS", "DJIM/S&P Shariah member"),
    ("META.US", "US", "tech", "PASS", "S&P 500 Shariah member"),
    ("ADBE.US", "US", "tech", "PASS", "DJIM member"),
    ("CRM.US", "US", "tech", "PASS", "DJIM member"),
    # ---- US semiconductors (high-volatility end)
    ("NVDA.US", "US", "semis", "PASS", "DJIM/S&P Shariah member"),
    ("AMD.US", "US", "semis", "PASS", "DJIM member"),
    ("QCOM.US", "US", "semis", "PASS", "DJIM member"),
    ("TXN.US", "US", "semis", "PASS", "DJIM member"),
    ("AVGO.US", "US", "semis", "PASS", "S&P 500 Shariah member"),
    ("AMAT.US", "US", "semis", "PASS", "DJIM member"),
    # ---- US healthcare (low-mid volatility)
    ("JNJ.US", "US", "health", "PASS", "DJIM member"),
    ("LLY.US", "US", "health", "PASS", "DJIM member"),
    ("MRK.US", "US", "health", "PASS", "DJIM member"),
    ("ABBV.US", "US", "health", "PASS", "DJIM member"),
    ("TMO.US", "US", "health", "PASS", "DJIM member"),
    ("ISRG.US", "US", "health", "PASS", "DJIM member"),
    ("AMGN.US", "US", "health", "PASS", "DJIM member"),
    # ---- US staples (low volatility)
    ("PG.US", "US", "staples", "PASS", "DJIM member"),
    ("KO.US", "US", "staples", "PASS", "DJIM member"),
    ("PEP.US", "US", "staples", "PASS", "DJIM member"),
    ("CL.US", "US", "staples", "PASS", "DJIM member"),
    ("COST.US", "US", "staples", "PASS", "S&P 500 Shariah member"),
    # ---- US discretionary
    ("HD.US", "US", "discretionary", "PASS", "DJIM member"),
    ("NKE.US", "US", "discretionary", "PASS", "DJIM member"),
    ("TJX.US", "US", "discretionary", "PASS", "S&P 500 Shariah member"),
    ("TSLA.US", "US", "discretionary", "PASS",
     "S&P 500 Shariah member (high-volatility end, deliberately)"),
    # ---- US energy / materials / industrials
    ("XOM.US", "US", "energy", "PASS", "S&P 500 Shariah member"),
    ("CVX.US", "US", "energy", "PASS", "S&P 500 Shariah member"),
    ("COP.US", "US", "energy", "PASS", "S&P 500 Shariah member"),
    ("LIN.US", "US", "materials", "PASS", "DJIM member"),
    ("FCX.US", "US", "materials", "PASS", "copper miner; DJIM member"),
    ("CAT.US", "US", "industrials", "PASS", "DJIM member"),
    ("DE.US", "US", "industrials", "PASS", "DJIM member"),
    ("HON.US", "US", "industrials", "PASS", "DJIM member"),
    # ---- Europe / UK (ADRs where the US line is the liquid one)
    ("ASML.US", "EU", "semis", "PASS", "DJIM World member (Netherlands)"),
    ("SAP.US", "EU", "tech", "PASS", "DJIM World member (Germany)"),
    ("NVO.US", "EU", "health", "PASS", "DJIM World member (Denmark)"),
    ("AZN.US", "UK", "health", "PASS", "DJIM World member"),
    ("NVS.US", "EU", "health", "PASS", "DJIM World member (Switzerland)"),
    ("SIEGY.US", "EU", "industrials", "PASS",
     "DJIM World member (Germany)"),
    ("TTE.US", "EU", "energy", "PASS", "DJIM World member (France)"),
    ("SHEL.US", "UK", "energy", "PASS", "DJIM World member"),
    ("UL.US", "UK", "staples", "PASS", "DJIM World member"),
    ("LRLCY.US", "EU", "staples", "PASS",
     "L'Oreal ADR; DJIM World member (France)"),
    # ---- Japan / Taiwan / India
    ("TM.US", "JP", "discretionary", "PASS", "DJIM World member (Toyota)"),
    ("SONY.US", "JP", "tech", "PASS", "DJIM World member"),
    ("NTDOY.US", "JP", "discretionary", "PASS",
     "Nintendo ADR; games are not gambling; DJIM World member"),
    ("TSM.US", "TW", "semis", "PASS", "DJIM World member"),
    ("INFY.US", "IN", "tech", "PASS", "DJIM World member"),
    ("WIT.US", "IN", "tech", "PASS", "Wipro ADR; DJIM World member"),
    # ---- the rejected demonstrations: core-haram businesses
    ("JPM.US", "US", "financials", "FAIL", "conventional bank (riba)"),
    ("BAC.US", "US", "financials", "FAIL", "conventional bank (riba)"),
    ("HSBC.US", "UK", "financials", "FAIL", "conventional bank (riba)"),
    ("GS.US", "US", "financials", "FAIL", "conventional bank (riba)"),
    ("UNH.US", "US", "financials", "FAIL", "conventional insurance"),
    ("LMT.US", "US", "defense", "FAIL", "weapons/defense"),
    ("RTX.US", "US", "defense", "FAIL", "weapons/defense"),
    ("BA.US", "US", "defense", "FAIL",
     "material defense segment (DJIM exclusion)"),
    ("MO.US", "US", "tobacco", "FAIL", "tobacco"),
    ("PM.US", "US", "tobacco", "FAIL", "tobacco"),
    ("BUD.US", "EU", "alcohol", "FAIL", "alcohol"),
    ("DEO.US", "UK", "alcohol", "FAIL", "alcohol"),
    ("LVMUY.US", "EU", "luxury", "FAIL",
     "Moet Hennessy: material alcohol revenue"),
    ("LVS.US", "US", "gambling", "FAIL", "casinos"),
    ("NFLX.US", "US", "media", "FAIL",
     "entertainment production (DJIM exclusion)"),
    ("DIS.US", "US", "media", "FAIL",
     "entertainment production (DJIM exclusion)"),
    # ---- lookthroughs: clean-or-mixed, not certain enough to pass
    ("BABA.US", "CN", "tech", "LOOK",
     "core commerce clean; Ant financial affiliate needs segmentation"),
    ("TCEHY.US", "CN", "tech", "LOOK",
     "games clean; fintech arm needs segmentation"),
    ("V.US", "US", "payments", "LOOK",
     "payment network, not a lender — boards split on interchange "
     "mechanics"),
    ("MA.US", "US", "payments", "LOOK", "as V"),
    ("MCD.US", "US", "discretionary", "LOOK",
     "pork/alcohol revenue share needs the 5% test the data cannot run"),
    ("SBUX.US", "US", "discretionary", "LOOK",
     "membership not confirmed with confidence at snapshot"),
    ("VALE.US", "BR", "materials", "LOOK",
     "membership not confirmed with confidence at snapshot"),
)

RATIO_GAP = ("ratio screens (debt/mcap, cash/mcap, 5% impermissible "
             "income) NOT computed in-house: EODHD fundamentals returned "
             "403 on this subscription (2026-08-30). PASS rests on the "
             "certified index board's own screens; verify membership on "
             "rebalance or when the fundamentals feed arrives.")
