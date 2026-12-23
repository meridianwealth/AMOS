"""One IBKR snapshot price field read as (value, kind), the prefix KEPT as the kind.

F268 / CL-1333 (session A3, 2026-12-22, research/R-F268-ibkr-quote-parse.md): moved
here VERBATIM from `scripts/ibkr_cost_preview.py` (CL-805), which re-exports it, so the
connector (`connectors/ibkr_adapter.get_market_event`) and the quote recorder
(`scripts/ibkr_quote_spread.py`) read field 31, 84 and 86 by ONE rule. Before, the
connector called float() on the raw text, so a last of 'C38.27' or 'N/A' discarded a
two-sided quote whole.
"""
from __future__ import annotations

import re
from typing import Any, Optional, Tuple

#: Field 31's documented prefixes and the kind each names. R1 — PRIMARY SOURCE,
#: read second-hand (the doc host returns 403; note §6, S1, grade B): IBKR Web
#: API v1.0 market data fields, 31 "may contain one of the following prefixes:
#: C - Previous day's closing price. H - Trading has halted." A letter outside
#: this table is not dropped and not read as a price.
PRICE_PREFIX_KIND = {"C": "previous_close", "H": "halted"}


def parse_price(v: Any) -> Tuple[Optional[float], str]:
    """`(value, kind)` of one snapshot price field, the prefix KEPT as the kind.

    '8308.00' -> (8308.0, 'last'); 'C8308.00' -> (8308.0, 'previous_close');
    'H8308.00' -> (8308.0, 'halted'). An absent field is (None, 'absent'); a
    prefix `PRICE_PREFIX_KIND` does not declare, or text that is not one
    number, is (None, 'unknown ...') and is never read as a price. `_num`
    stays the commission reader: it takes the upper of a range and ignores
    letters, which is right for 'USD 0.35' and wrong for a quote.
    """
    if v is None or isinstance(v, bool):
        return None, "absent"
    if isinstance(v, (int, float)):
        return (float(v), "last") if v > 0 else (None, "absent")
    s = str(v).strip().replace(",", "")
    if not s:
        return None, "absent"
    m = re.fullmatch(r"([A-Za-z]?)(\d+(?:\.\d+)?)", s)
    if not m:
        return None, f"unknown text {str(v)[:20]!r}"
    prefix, value = m.group(1), float(m.group(2))
    if prefix and prefix not in PRICE_PREFIX_KIND:
        return None, f"unknown prefix {prefix!r}"
    if value <= 0:
        return None, "absent"
    return value, PRICE_PREFIX_KIND.get(prefix, "last")
