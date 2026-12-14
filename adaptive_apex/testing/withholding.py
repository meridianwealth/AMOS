r"""US dividend withholding at the T1 paper step: a `.US` daily leg's dividends credited NET of 15%.

F14 / CL-1111, R-CL1111-1, built PROVISIONAL (Hussain confirms or reverts). The four steps are
`research/R-F14-16-rulings-1111-1217.md`. The gate is `scripts/mc_cl1111_withholding.py`, pre-registered at
a148cf5b and committed alone at 19ec5738. Its verdict was BUILD W15: (i) to (iv) held on seeds 1111,
20261211 and 61111, and the plant W0 failed (i) on 500 of 500 timelines each.

THE GAP, NAMED BEFORE THE BUILD (R3)
======================================
**What is missing.** The paper book holds a UK company's account. A US dividend paid to it is taxed at
source, at 15% under the US-UK treaty (Art. 10, grade A) with a W-8BEN-E on file, and the UK exemption makes
that tax a real cost. **What the system did in its absence:** every `.US` daily leg steps on the vendor's
`adjusted_close`, which reinvests the GROSS dividend (`market_data.default_field`), so T1 credited each
`.US` dividend in full. Measured on our stores (step 1): median 1.31 bp, max 42.05 bp a leg so far.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE
================================================
1. **It reads the dividend from the leg's own ohlcv cache** (`1 - f(t-1)/f(t)`, `f = adjusted_close /
   close`), the same file and vendor as the stepped series. It asks for no dividend feed.
2. **It never taxes a non-dividend.** A factor step of 10% or more, or one on a date the leg's own split
   record names (`split_records.records_for`), is a split or share distribution and stays gross.
3. **It names what it cannot model.** An ADR of a non-US issuer (`ADR_EXCEPTIONS`) is credited gross and
   named `EXCEPTION`, issuer-country rate UNMODELLED. That is a declared gap, never a zero (R4 (c)). A leg
   with no ohlcv file reads `NO_OHLCV`, and its series passes unchanged.
4. **It is one word to revert** (`WITHHOLDING = False`), and the rate is one named constant: Hussain's
   answers on the W-8BEN-E (30% without it) and on s931B and s931R are one-line changes.

WHERE IT IS APPLIED, AND WHERE NOT (stated, R3)
=================================================
* **T1's stepped series only** (`scripts/t1_paper_run.py`, the series handed to `step_paper`). T1 is the
  stage that credits a holding's return.
* **Not T0.** T0 records signals for parity with the judged backtest, and creation's backtest stays gross
  (step 3's stated limit), so a netted T0 would read the tax as a parity break.
* **Not the F16 consumed record.** That record compares consumed bar returns with the vendor's later bytes
  to detect restatement (`holder_restatement.compare_consumed`). It keeps the vendor's gross bytes, so the
  tax is never read as a vendor rewrite.
* **Stated limit.** T1's signals read the net series. On an ex-date the leg's return differs from the gross
  one by about 0.15 x yield. Creation and T0 read gross.
* **Stated limit, reported by the gate as (v).** A dividend on a bar the step books before the leg's ohlcv
  file holds that ex-date stays gross, because a booked bar is never revisited.
* **Stated limit.** A NEW `.US` instrument of a non-US issuer is taxed at 15% until it is added to
  `ADR_EXCEPTIONS`, because no issuer country is cached.

DETERMINISM: no clock and no randomness; ratios only, so a later vintage's rescaling of history changes
no net return on the dates two vintages share (gate bar (iv)). Never raises: an unreadable input passes the
series through unchanged and names why.
"""

from __future__ import annotations

import csv
import io
from typing import Dict, List, Optional, Sequence, Tuple

#: R-CL1111-1 W15, PROVISIONAL. Primary source cited: the US-UK Convention 2001 as amended 2002, Art. 10,
#: "15 per cent. of the gross amount of the dividends" (grade A), on the premise that a W-8BEN-E claiming the
#: treaty is on file. That premise is Hussain's fact; without the form the rate is 30%. One constant.
RATE = 0.15

#: Chosen a priori (step 3): a factor step of 10% or more is a share distribution or split, not a cash
#: dividend. The gate's world planted specials up to 9% and bonus issues of 2% to 9% (the latter caught by
#: date), and (ii) held on every seed.
DIVIDEND_CEILING = 0.10

#: Derived from data (step 1, the book's 29 `.US` legs): ADRs of non-US issuers, whose dividends are taxed at
#: the issuer's country rate, which no cached field carries. Credited gross and NAMED.
ADR_EXCEPTIONS = frozenset({"PSO.US", "AIQUY.US", "ATEYY.US"})

#: The revert, one word: False hands T1 the gross series, as before this build.
WITHHOLDING = True


def net_of_withholding(series: Sequence[Tuple[str, float]], ohlcv_rows: Sequence[Tuple[str, float, float]],
                       symbol: str, *, rate: float = RATE,
                       not_dividend_dates: frozenset = frozenset(),
                       printed_decimals: Optional[int] = None) -> Tuple[List[Tuple[str, float]], dict]:
    """(net series, reading). Moved from the gate `scripts/mc_cl1111_withholding.py` (the arm its
    pre-registration named), unchanged when `printed_decimals` is None, which is the gate's call.

    `printed_decimals` (added at the build, 2026-12-14): the vendor prints close and adjusted_close to a
    fixed number of decimals, so f = adjusted_close / close moves every day by rounding alone. Measured on
    the live cache (340 `.US` ohlcv files, 2016 on): 373,761 positive rounding steps, the largest 7.6e-4 on
    low-priced names, against 9,726 real ex-dates. Taxing only the positive ones charges a one-sided tax on
    noise and miscounts ex-dates. A step is a dividend only above its own rounding bound: half a unit of
    the printed decimal on each of the four prints, relative (derived from data: the file's own decimals).
    That bound is the worst case, so no rounding step passes it. Measured, 62 real steps lie within 3x it.

    `series` is the adjusted (date, value) series the step consumes; `ohlcv_rows`
    are (date, close, adjusted_close) from the same instrument's ohlcv cache. Each ex-date's gross yield is
    y = 1 - f(prev)/f(t), f = adjusted_close / close; a step of DIVIDEND_CEILING or more, or on a
    `not_dividend_dates` date, is not a dividend. The series is scaled so the ex-date's return is
    C_t / (C_prev (1 - (1 - rate) y)) in place of C_t / (C_prev (1 - y)). An exception-list symbol is
    returned unchanged and named. Ratios only: a later vintage's rescaling of history changes nothing."""
    series = list(series)
    if symbol in ADR_EXCEPTIONS:
        return series, {"state": "EXCEPTION", "symbol": symbol,
                        "why": "ADR of a non-US issuer: issuer-country rate UNMODELLED, credited gross"}
    steps: Dict[str, float] = {}
    prev = None
    half = None if printed_decimals is None else 0.5 * 10.0 ** (-printed_decimals)
    noise = 0
    for d, c, a in ohlcv_rows:
        if c is None or a is None or c <= 0 or a <= 0:
            prev = None
            continue
        f = a / c
        if prev is not None and d not in not_dividend_dates:
            y = 1.0 - prev[0] / f
            floor = 1e-12 if half is None else half * (1 / prev[1] + 1 / prev[2] + 1 / c + 1 / a)
            if floor < y < DIVIDEND_CEILING:
                steps[d] = (1.0 - y) / (1.0 - (1.0 - rate) * y)
            elif 1e-12 < y <= floor:
                noise += 1
        prev = (f, c, a)
    last_ohlcv = ohlcv_rows[-1][0] if ohlcv_rows else None
    out, scale, taxed = [], 1.0, 0
    for d, v in series:
        if d in steps:
            scale *= steps[d]
            taxed += 1
        out.append((d, v * scale))
    return out, {"state": "NET", "symbol": symbol, "rate": rate, "ex_dates_taxed": taxed,
                 "printed_decimals": printed_decimals, "rounding_steps_untaxed": noise,
                 "ohlcv_last": last_ohlcv,
                 "after_ohlcv": sum(1 for d, _ in series if last_ohlcv is not None and d > last_ohlcv)}


def applies(symbol: str, interval: str, field: Optional[str]) -> bool:
    """A `.US` DAILY leg stepped on `adjusted_close`, the only series that reinvests a gross dividend.
    A leg on raw `close` carries no dividend to tax."""
    return (WITHHOLDING and interval in ("1d", "daily") and field == "adjusted_close"
            and str(symbol or "").upper().endswith(".US"))


def _ohlcv_rows(symbol: str, cache_dir=None) -> Optional[List[Tuple[str, float, float]]]:
    """(date, close, adjusted_close) from `<stem>_ohlcv.csv`, read through the cache door (the pair lock,
    CL-61/CL-351), or None where there is no file."""
    from adaptive_apex.data_vendors import market_data as md
    import pathlib
    base = pathlib.Path(cache_dir) if cache_dir is not None else md.CACHE
    path = base / f"{symbol.replace('/', '-').replace('.', '_')}_ohlcv.csv"
    if not path.exists():
        return None

    def parse(text_or_rows):
        rows = text_or_rows
        if isinstance(rows, str):
            rows = list(csv.DictReader(io.StringIO(rows)))
        out = []
        for r in rows:
            try:
                out.append((str(r["date"])[:10], float(r["close"]), float(r["adjusted_close"])))
            except (KeyError, TypeError, ValueError):
                out.append((str(r.get("date", ""))[:10], None, None))
        return out
    return md._read_cached(path, parse)


def printed_decimals(rows: Sequence[Tuple[str, Optional[float], Optional[float]]], tail: int = 250) -> int:
    """The most decimals any of the last `tail` close or adjusted_close prints carries (derived from data:
    the file's own text, through repr, which prints the shortest round-tripping form). `tail` is chosen a
    priori: one trading year, enough to see a full-precision print."""
    best = 0
    for _d, c, a in list(rows)[-tail:]:
        for v in (c, a):
            if v is None:
                continue
            s = repr(float(v))
            if "e" in s or "E" in s:
                return 12
            if "." in s:
                best = max(best, len(s.split(".")[1].rstrip("0")))
    return best


def _split_dates(symbol: str) -> frozenset:
    from adaptive_apex.data_vendors import split_records as sr
    _state, recs = sr.records_for(symbol)
    return frozenset(r.effective_date for r in recs)


def for_step(series: Sequence, symbol: str, interval: str, field: Optional[str], *,
             cache_dir=None) -> Tuple[list, dict]:
    """(series T1 steps on, reading for the leg's record). Never raises: anything unreadable passes the
    series through unchanged, with the state saying why."""
    series = list(series)
    if not applies(symbol, interval, field):
        return series, {"state": "NOT_APPLICABLE", "symbol": symbol}
    try:
        rows = _ohlcv_rows(symbol, cache_dir)
        if rows is None:
            return series, {"state": "NO_OHLCV", "symbol": symbol,
                            "why": "no ohlcv cache: dividends UNREAD, credited gross"}
        return net_of_withholding(series, rows, symbol, not_dividend_dates=_split_dates(symbol),
                                  printed_decimals=printed_decimals(rows))
    except Exception as exc:                                # noqa: BLE001
        return series, {"state": "READING_FAILED", "symbol": symbol,
                        "why": f"{type(exc).__name__}: {str(exc)[:200]}"}
