r"""R-CL858-1, step 1 for option (e): the price vendor's own index-components
record as the roster. Fetches it ONCE into a frozen input (unless that input
exists), then compares, read only, its membership on a set of dates with the
Wikipedia reconstruction the producer uses. Writes only --input and --out.

    py -3.14 research/measure_cl858_1_vendor_components.py --fresh PATH --input PATH --out PATH

A member of the vendor's record on day d is a row with StartDate <= d and
(EndDate empty or EndDate > d). Codes are compared after the vendor's hyphen
for a share class is read back as the roster's dot. No clock is read.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.data_vendors import breadth_pit_feed as B  # noqa: E402
from adaptive_apex.data_vendors import index_membership as im  # noqa: E402

DAYS = tuple(f"{y}-06-30" for y in range(2011, 2026)) + ("2026-08-24", "2026-11-19")


def fetch(path: Path) -> dict:
    from adaptive_apex.data_vendors.http_client import VendorHttpClient
    from adaptive_apex.data_vendors.market_data import _api_key
    key = _api_key()
    client = VendorHttpClient(api_key=key, timeout_seconds=120.0)
    doc = client.get("https://eodhd.com/api/fundamentals/GSPC.INDX",
                     params={"api_token": key, "fmt": "json", "filter": "HistoricalTickerComponents"})
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(doc, sort_keys=True), str(path))
    return doc


def vendor_members(rows, d: str) -> set:
    out = set()
    for r in rows:
        s, e = str(r.get("StartDate") or ""), str(r.get("EndDate") or "")
        if s and s <= d and (not e or e > d):
            out.add(str(r.get("Code")).replace("-", "."))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", required=True)
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    p = Path(a.input)
    doc = json.loads(p.read_text(encoding="utf-8")) if p.exists() else fetch(p)
    rows = list(doc.values()) if isinstance(doc, dict) else list(doc)
    folder = Path(a.fresh)
    m = im.load(lambda page: (folder / B._page_file(page)).read_text(encoding="utf-8"))
    per_day = {}
    for d in DAYS:
        v, w = vendor_members(rows, d), set(m.members_on(d))
        per_day[d] = {"vendor": len(v), "wikipedia": len(w), "both": len(v & w),
                      "only_vendor": sorted(v - w)[:12], "only_wikipedia": sorted(w - v)[:12],
                      "n_only_vendor": len(v - w), "n_only_wikipedia": len(w - v)}
    out = {"rows": len(rows), "per_day": per_day,
           "row_fields": sorted({k for r in rows for k in r}) if rows else []}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True), a.out)
    for d, r in per_day.items():
        print(d, "vendor", r["vendor"], "wiki", r["wikipedia"], "both", r["both"],
              "only vendor", r["n_only_vendor"], r["only_vendor"][:6],
              "only wiki", r["n_only_wikipedia"], r["only_wikipedia"][:6])
    print("fields", out["row_fields"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
