"""The vendor's own split records — the dated records CL-213's route names.

F70 `DATA-GAP-OPEN-ITEMS` (CL-213; CL-39 sub-ruling 3, CL-40 sub-rulings (i)
and (ii), ledger addendum 665).

THE GAP, NAMED (R3). CL-40's repair applies a DATED RECORD where the data show
the event, and `config/series_records.yaml` said of itself on 2026-10-12: *"No
split or corporate-action record is cached on disk today
(`EodhdAdapter.fetch_corporate_actions` exists and has never been run into a
store); every equity split therefore reads as 'no record'"*. So no split could
ever be repaired, the provisional 25% tolerance (sub-ruling (ii)) could never be
measured on a real record, and — the part nobody had measured — EODHD's
intraday bars are UNADJUSTED: of 107 vendor split records inside the cached US
1h spans, 98 sat in the series as raw one-bar jumps (AVGO -2.30 log at its 10:1,
ANET -1.40 at 4:1) and 97 of those passed the e^3 seam line, because a real
split is log 0.69 to 2.30 (`research/R-F70-data-gap-acts.md` §1).

WHAT THIS IS. One record file per symbol in the DISPOSABLE vendor cache
(`data/cache/splits/<SYM>_splits.csv` with its provenance sidecar), written
only through `market_data._publish` and read only through
`market_data._read_cached` — the one pair-locked write site and the one locked
reader (L06, CL-61), so this module adds no write site. It follows addendum
132 (*"the vendor is the source, disk is a cache"*): delete it and it refetches.

THE READ IS CACHE-ONLY. `records_for` never calls the vendor: `get_bars` reads
records on every call and a hidden network call there would turn every test
and every offline replay into a vendor dependency. Fetching is an explicit
data act — `fetch_and_store`, driven by `tools/data_acts.py`. A symbol with no
record file reads ABSENT, which is a stated state and never "no splits".

RECORD FORM. `seam_repair.Record`, so the repair and the adjustment read one
type: `factor` is CRSP-form, applied to every bar BEFORE the event (a 4-for-1
is 0.25); `effective_date` is the ex-date and governs a repair of history
(sub-ruling (i), Hussain "yes for both", 2026-10-09); `recorded_at` is the
fetch day, the bitemporal half. Grade B: the vendor's own corporate-action
record, applied only where the data confirm it (`series/split_adjust.py`).

WHICH SYMBOLS. Equities only. FX, crypto composites, indices and commodities
have no splits; a redenomination there is a hand record in
`config/series_records.yaml`, which stays the senior source.

DETERMINISM. No clock: `recorded_at` is the caller's `fetched_on`.
"""

from __future__ import annotations

import json
import urllib.request
from typing import Callable, Dict, List, Optional, Tuple

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.series.seam_repair import Record

SPLITS_DIR = md.CACHE / "splits"
VENDOR = "EODHD"
SOURCE = "EODHD /splits"
GRADE = "B"

#: Suffixes that carry no splits (FX, crypto composites, indices, commodities,
#: bonds). R1 — the vendor's own exchange codes; a split on these is not a
#: corporate action the vendor reports.
NON_EQUITY = (".FOREX", ".CC", ".INDX", ".COMM", ".BOND", ".MONEY")

PRESENT = "PRESENT"
ABSENT = "ABSENT"


class SplitRecordError(Exception):
    pass


def applies_to(symbol: str) -> bool:
    s = (symbol or "").upper()
    return bool(s) and "." in s and not s.endswith(NON_EQUITY)


def path_for(symbol: str):
    safe = symbol.replace("/", "-").replace(".", "_")
    return SPLITS_DIR / f"{safe}_splits.csv"


def parse_ratio(raw: str) -> float:
    """EODHD's 'new/old' (a 4-for-1 is '4.000000/1.000000') as new per old."""
    try:
        new, old = str(raw).split("/")
        ratio = float(new) / float(old)
    except (ValueError, ZeroDivisionError) as exc:
        raise SplitRecordError(f"unparseable split ratio {raw!r}") from exc
    if not ratio > 0:
        raise SplitRecordError(f"non-positive split ratio {raw!r}")
    return ratio


def to_records(symbol: str, rows, *, recorded_at: str) -> List[Record]:
    """Vendor rows ({date, split}) as CRSP-form records, oldest first.
    A row that cannot be parsed raises — a half-read record set would
    silently drop the event it could not read."""
    out = []
    for r in rows:
        d = str(r.get("date") or "")[:10]
        if len(d) != 10:
            raise SplitRecordError(f"{symbol}: record without a date {r!r}")
        ratio = parse_ratio(r.get("split"))
        out.append(Record(symbol=symbol, effective_date=d,
                          recorded_at=recorded_at, factor=1.0 / ratio,
                          kind="split", source=f"{SOURCE}/{symbol}",
                          grade=GRADE))
    return sorted(out, key=lambda x: x.effective_date)


def records_for(symbol: str) -> Tuple[str, List[Record]]:
    """(PRESENT|ABSENT, records) from the cache. Never calls the vendor."""
    p = path_for(symbol)
    if not applies_to(symbol) or not p.exists():
        return ABSENT, []
    side = p.with_suffix(".provenance.json")
    recorded_at = ""
    if side.exists():
        try:
            from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
            recorded_at = json.loads(read_shared_text(side, encoding="utf-8")).get(
                "fetched_on", "")
        except (OSError, ValueError):
            recorded_at = ""
    rows = md._read_cached(p, lambda rows: rows)
    return PRESENT, to_records(symbol, rows, recorded_at=recorded_at)


def _eodhd_fetch(symbol: str) -> list:
    url = (f"https://eodhd.com/api/splits/{symbol}?fmt=json"
           f"&api_token={md._api_key()}")
    req = urllib.request.Request(url, headers={"User-Agent": "apex-data-layer"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.loads(r.read())
    if not isinstance(payload, list):
        raise SplitRecordError(f"{symbol}: splits response is not a list")
    return payload


def fetch_and_store(symbol: str, *, fetched_on: str,
                    fetch: Optional[Callable[[str], list]] = None) -> List[Record]:
    """THE DATA ACT: ask the vendor for the symbol's split records and
    publish them, with provenance, into the disposable cache. An empty list
    is a real answer (the vendor reports no split) and is stored as such, so
    PRESENT-with-no-records and ABSENT stay different facts."""
    if not applies_to(symbol):
        raise SplitRecordError(f"{symbol}: not an equity; splits do not apply")
    rows = (fetch or _eodhd_fetch)(symbol)
    recs = to_records(symbol, rows, recorded_at=fetched_on)
    text = "date,split\n" + "\n".join(
        f"{str(r['date'])[:10]},{r['split']}"
        for r in sorted(rows, key=lambda x: str(x.get("date"))))
    SPLITS_DIR.mkdir(parents=True, exist_ok=True)
    md._publish(path_for(symbol), text, {
        "symbol": symbol, "vendor": VENDOR, "endpoint": "splits",
        "fetched_on": fetched_on, "records": len(recs),
        "first": recs[0].effective_date if recs else None,
        "last": recs[-1].effective_date if recs else None,
        "note": "disposable cache of an API fetch (addendum 132); the "
                "vendor's split records, applied only where the data "
                "confirm them (series/split_adjust.py)"}, indent=1)
    return recs


def adjusted_daily_witness(symbol: str, series: list) -> Optional[dict]:
    """The vendor's split-ADJUSTED daily closes for `symbol`, read raw from
    the cache through the one locked reader — the witness
    `series/split_adjust` confirms an intraday record on. None for a daily
    series (it IS the daily series), and where the default field is not the
    adjusted close (non-US `close` is not a guaranteed basis: 8 of 156
    measured records sat in it raw). Lives here, not in `market_data`, so
    that module's enumerated cache-read sites stay as pinned
    (`tests/test_cache_pair_write.py`)."""
    if not series or len(str(series[0][0])) <= 10:
        return None
    if md.default_field(symbol) != "adjusted_close":
        return None
    safe = symbol.replace("/", "-").replace(".", "_")
    p = md.CACHE / f"{safe}_daily.csv"
    if not p.exists():
        return None
    # CL-1114 (L2): the file must BE the adjusted close. A daily file holding
    # `close` (HSBA.LSE, ISDE.LSE, SGLN.LSE on 2026-12-11, each with an
    # intraday series) read as the witness would call a raw intraday split
    # ALREADY_ADJUSTED. An absent or unreadable sidecar reads as before.
    if md._field_changed(p, "adjusted_close"):
        return None
    return md._read_cached(p, lambda rows: {
        r["date"][:10]: float(r["value"]) for r in rows if r.get("value")})


def summary(symbols) -> Dict[str, int]:
    """How many of `symbols` hold a record file (PRESENT) — the act's reach."""
    out = {PRESENT: 0, ABSENT: 0}
    for s in symbols:
        out[records_for(s)[0]] += 1
    return out
