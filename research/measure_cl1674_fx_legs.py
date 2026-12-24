"""CL-1674 own measurement (session A5, F14): every USD leg of the daily fx cache.

For each currency with a `{CCY}USD_FOREX_daily.csv` or `USD{CCY}_FOREX_daily.csv`:
the newest date of each file, which file `cache_usd_leg` reads (HEAD: direct first),
and how far the direct and the inverted inverse agree on the days both carry
(median and max relative gap), so the choice of the fresher leg is shown not to
move the level. Read-only on the cache directory given (default: the live tree).

    py -3.14 research/measure_cl1674_fx_legs.py [CACHE_DIR] > research/data/R-CL1674/legs_<day>.txt
"""
import os
import re
import statistics
import sys

CACHE = (sys.argv[1] if len(sys.argv) > 1 else
         r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache")


def read(path):
    out = {}
    with open(path, encoding="utf-8") as fh:
        head = fh.readline().strip().split(",")
        col = (head.index("value") if "value" in head else
               head.index("close") if "close" in head else len(head) - 1)
        for line in fh:
            p = line.strip().split(",")
            try:
                v = float(p[col])
            except (ValueError, IndexError):
                continue
            if v > 0:
                out[p[0][:10]] = v
    return out


ccys = set()
for n in os.listdir(CACHE):
    m = re.fullmatch(r"([A-Z]{3})USD_FOREX_daily\.csv", n) or re.fullmatch(r"USD([A-Z]{3})_FOREX_daily\.csv", n)
    if m:
        ccys.add(m.group(1))

print(f"cache {CACHE}")
print("ccy  direct_newest  inverse_newest  HEAD_reads  fresher  days_lost_by_HEAD  overlap_days  median_rel_gap  max_rel_gap(last_365)")
for c in sorted(ccys):
    d_p = os.path.join(CACHE, f"{c}USD_FOREX_daily.csv")
    i_p = os.path.join(CACHE, f"USD{c}_FOREX_daily.csv")
    d = read(d_p) if os.path.exists(d_p) else {}
    i = read(i_p) if os.path.exists(i_p) else {}
    dn = max(d) if d else "-"
    inn = max(i) if i else "-"
    head = "direct" if d_p and os.path.exists(d_p) else "inverse"
    fresher = "direct" if (d and (not i or max(d) >= max(i))) else "inverse"
    import datetime as _dt
    lost = 0
    if d and i and max(i) > max(d) and head == "direct":
        lost = (_dt.date.fromisoformat(max(i)) - _dt.date.fromisoformat(max(d))).days
    both = sorted(set(d) & set(i))
    gaps = [abs(d[k] * i[k] - 1.0) for k in both]
    last = [abs(d[k] * i[k] - 1.0) for k in both[-365:]]
    med = f"{statistics.median(gaps):.2e}" if gaps else "-"
    mx = f"{max(last):.2e}" if last else "-"
    print(f"{c}  {dn}  {inn}  {head}  {fresher}  {lost}  {len(both)}  {med}  {mx}")
