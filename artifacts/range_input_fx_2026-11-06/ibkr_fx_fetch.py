"""Fetch the broker's own FX bars, read-only: daily (the longest the endpoint
gives) and 15-minute (recent), six pairs.  No order endpoint is touched.
Raw responses are written as received."""
import requests, json, urllib3, sys, time, os
urllib3.disable_warnings()
B = "https://localhost:5000"; s = requests.Session(); s.verify = False; s.headers["User-Agent"] = "adaptive-apex-fx-range-check"
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
r = s.post(B + "/v1/api/iserver/auth/status", timeout=20)
assert r.status_code == 200 and r.json().get("authenticated"), r.text[:200]
C = {"EURUSD": "12087792", "USDCHF": "12087820", "USDMXN": "35045199", "USDSGD": "37928772", "USDZAR": "44984973", "CHFZAR": "208558349"}
for pair, conid in C.items():
    for bar, period in (("1d", "6y"), ("15min", "2w")):
        for attempt in range(4):
            r = s.get(B + "/v1/api/iserver/marketdata/history", params={"conid": conid, "bar": bar, "period": period, "outsideRth": "true"}, timeout=90)
            if r.status_code == 200 and r.json().get("data"): break
            time.sleep(3)
        j = r.json() if r.status_code == 200 else {"http": r.status_code, "text": r.text[:300]}
        json.dump(j, open(os.path.join(out, f"ibkr_{pair}_{bar}.json"), "w"))
        d = j.get("data", [])
        print(pair, bar, r.status_code, "bars", len(d), "start", j.get("startTime"), "mdAvailability", j.get("mdAvailability"), "delay", j.get("mktDataDelay"))
        time.sleep(1.0)
