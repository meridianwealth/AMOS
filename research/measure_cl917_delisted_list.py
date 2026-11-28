r"""CL-917, step 1 again for the option step 2 added: the vendor's DELISTED SYMBOL
LIST as the check. Reads the live tree's frozen cache and asks the vendor for
two lists (the active and the delisted US symbols); writes only --out.

    py -3.14 research/measure_cl917_delisted_list.py --out artifacts/cl917_reused_tickers/delisted_list_run1.json

Option E: for every ticker the change log removes, look the ticker up in the
vendor's delisted list. A code `<TICKER>_old` there says the symbol was reused
and names the departed company; the code's NAME says which company it is.

What is measured:
  E.1  of the 36 the date rule finds, how many have `<TICKER>_old` on the list;
  E.2  of the 3 the date rule cannot see (a hole inside one file), how many do;
  E.3  of every OTHER departed ticker, how many have `<TICKER>_old` on the list:
       reused symbols the date rule and the hole rule both missed;
  E.4  how many departed tickers are on NEITHER list under any of the forms tried.
The vendor key never leaves this process and is never printed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "research"))
sys.path.insert(0, str(HERE))

import measure_cl917_options as O  # noqa: E402
import measure_f199_cl58_survivorship as F  # noqa: E402

URL = "https://eodhd.com/api/exchange-symbol-list/US"


def symbol_list(delisted: bool):
    from adaptive_apex.data_vendors.http_client import VendorHttpClient
    from adaptive_apex.data_vendors.market_data import _api_key
    key = _api_key()
    client = VendorHttpClient(api_key=key, timeout_seconds=120.0)
    params = {"api_token": key, "fmt": "json"}
    if delisted:
        params["delisted"] = "1"
    rows = client.get(URL, params=params)
    return {str(r.get("Code")): {"name": r.get("Name"), "type": r.get("Type"),
                                 "isin": r.get("Isin")} for r in rows}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    _series_by, m = F.load()
    every = O.all_series()
    gone = O.removal_table(m)
    reused = {t for t, last in gone.items() if t in every and every[t][0][0] > last}
    base = json.loads((HERE / "artifacts" / "cl917_reused_tickers" / "options_run1.json")
                      .read_text(encoding="utf-8"))
    holes = set(base["A1_reused_inside_one_file"])
    dead, live = symbol_list(True), symbol_list(False)

    def forms(t):
        v = t.replace(".", "-")
        return {"old": f"{v}_old" in dead, "old_name": (dead.get(f"{v}_old") or {}).get("name"),
                "plain_delisted": v in dead, "plain_delisted_name": (dead.get(v) or {}).get("name"),
                "plain_active": v in live, "plain_active_name": (live.get(v) or {}).get("name")}

    table = {t: dict(forms(t), removed=gone[t], cached=t in every,
                     cached_first=every[t][0][0] if t in every else None,
                     cached_last=every[t][-1][0] if t in every else None) for t in sorted(gone)}
    others = [t for t in gone if t not in reused and t not in holes]
    e3 = sorted(t for t in others if table[t]["old"])
    out = {"delisted_list_codes": len(dead), "active_list_codes": len(live),
           "old_codes_on_the_delisted_list": sum(1 for c in dead if c.endswith("_old")),
           "departed": len(gone),
           "E1_date_rule_36_with_old_listed": sorted(t for t in reused if table[t]["old"]),
           "E1_date_rule_36_without": sorted(t for t in reused if not table[t]["old"]),
           "E2_holes_with_old_listed": sorted(t for t in holes if table[t]["old"]),
           "E3_other_departed_with_old_listed": e3,
           "E3_of_which_cached": sorted(t for t in e3 if table[t]["cached"]),
           "E4_on_neither_list": sorted(t for t in gone if not (table[t]["old"] or table[t]["plain_delisted"]
                                                             or table[t]["plain_active"])),
           "table": table}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, default=str), a.out)
    for k in ("delisted_list_codes", "active_list_codes", "old_codes_on_the_delisted_list", "departed"):
        print(k, out[k])
    for k in ("E1_date_rule_36_with_old_listed", "E1_date_rule_36_without", "E2_holes_with_old_listed",
              "E3_other_departed_with_old_listed", "E3_of_which_cached", "E4_on_neither_list"):
        print(k, len(out[k]), out[k][:60])
    for t in (out["E1_date_rule_36_without"] + sorted(holes) + e3[:25]):
        r = table[t]
        print(" ", t, "removed", r["removed"], "cached", r["cached_first"], r["cached_last"], "| old:",
              r["old_name"], "| plain delisted:", r["plain_delisted_name"], "| plain active:",
              r["plain_active_name"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
