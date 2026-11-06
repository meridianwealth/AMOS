"""One read: how old is EODHD's newest FX print on each door, right now, beside
the broker's own quote?  Never prints the key."""
import os, sys, json, time, urllib3, requests, datetime as dt, re
urllib3.disable_warnings(); U = dt.timezone.utc
key = None
for line in open(".env", encoding="utf-8"):
    m = re.match(r"\s*(EODHD[A-Z_]*(KEY|TOKEN))\s*=\s*(.+)", line)
    if m: key = m.group(3).strip().strip('"\''); break
assert key, "no EODHD key name found"
now = time.time(); out = {"observed_utc": dt.datetime.fromtimestamp(now, U).isoformat()}
B = "https://localhost:5000"; s = requests.Session(); s.verify = False; s.headers["User-Agent"] = "adaptive-apex-fx-range-check"
C = {"EURUSD": "12087792", "USDZAR": "44984973", "CHFZAR": "208558349"}
s.get(B + "/v1/api/iserver/marketdata/snapshot", params={"conids": ",".join(C.values()), "fields": "31,84,86"}, timeout=20); time.sleep(2)
snap = s.get(B + "/v1/api/iserver/marketdata/snapshot", params={"conids": ",".join(C.values()), "fields": "31,84,86"}, timeout=20).json()
for pair, conid in C.items():
    row = {}
    r = requests.get(f"https://eodhd.com/api/real-time/{pair}.FOREX", params={"api_token": key, "fmt": "json"}, timeout=30); j = r.json() if r.status_code == 200 else {}
    row["realtime_age_s"] = round(now - j["timestamp"]) if j.get("timestamp") else None; row["realtime_close"] = j.get("close")
    for iv in ("1m", "5m"):
        r = requests.get(f"https://eodhd.com/api/intraday/{pair}.FOREX", params={"api_token": key, "fmt": "json", "interval": iv, "from": int(now - 3 * 86400)}, timeout=60)
        d = r.json() if r.status_code == 200 else []
        row[f"intraday_{iv}_age_min"] = round((now - d[-1]["timestamp"]) / 60) if d else None; row[f"intraday_{iv}_http"] = r.status_code
    b = next((x for x in snap if str(x.get("conid")) == conid), {})
    row["broker_bid"], row["broker_ask"] = b.get("84"), b.get("86")
    out[pair] = row; print(pair, row)
json.dump(out, open(sys.argv[1], "w"), indent=1)
