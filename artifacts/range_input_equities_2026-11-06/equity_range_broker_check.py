"""Equities: does the vendor's daily high and low agree with the broker's own
regular-hours daily bars?  Read-only, no order endpoint, no return read.
Names: a spread of large, mid and thin US names plus the three flagged names.
Entry days that differ over the broker's entry days, 2025-02-01 on, range and
close rules, each series on its own scale (no adjustment is applied to either;
a split in the window shows as a gap and is reported per name)."""
import requests, urllib3, json, sys, csv, time, collections, statistics, datetime as dt
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text
urllib3.disable_warnings(); U = dt.timezone.utc; CUT = "2025-02-01"
B = "https://localhost:5000"; s = requests.Session(); s.verify = False; s.headers["User-Agent"] = "adaptive-apex-equity-range-check"
assert s.post(B + "/v1/api/iserver/auth/status", timeout=20).json().get("authenticated")
NAMES = ["SPY","AAPL","MSFT","AMD","JPM","XOM","KO","MCK","PSO","CHRW","SONY","UL","AZN","TCEHY"]
def sigs(b, dates):
    H=[b[d][1] for d in dates]; L=[b[d][2] for d in dates]; C=[b[d][3] for d in dates]; s_=collections.defaultdict(set)
    for i in range(20,len(dates)):
        if dates[i]<CUT: continue
        rng=H[i]-L[i]; ibs=(C[i]-L[i])/rng if rng>0 else 0.5
        if ibs<0.2: s_["range: bottom fifth"].add(dates[i])
        if all(rng<H[j]-L[j] for j in range(i-6,i)) and C[i]>C[i-1]: s_["range: narrowest of 7"].add(dates[i])
        tr=[max(H[j]-L[j],abs(H[j]-C[j-1]),abs(L[j]-C[j-1])) for j in range(i-13,i+1)]
        if C[i]>sum(C[i-19:i+1])/20+1.5*sum(tr)/14: s_["range: mean + 1.5 ATR"].add(dates[i])
        if C[i]>=max(C[i-19:i+1]): s_["close: 20-day high"].add(dates[i])
        if C[i]<C[i-1]<C[i-2]<C[i-3]: s_["close: three down"].add(dates[i])
    return s_
out={}; tot=collections.defaultdict(lambda:[0,0])
for n in NAMES:
    try: v_rows=list(csv.DictReader(read_shared_text(f"data/cache/{n}_US_ohlcv.csv").splitlines()))
    except Exception as e: out[n]={"absent":"no vendor file"}; print(n,out[n]); continue
    r=s.get(B+"/v1/api/iserver/secdef/search",params={"symbol":n,"secType":"STK"},timeout=20).json()
    if not isinstance(r,list): out[n]={"no_contract":str(r)[:80]}; print(n,out[n]); continue
    us=[x for x in r if str(x.get("description","")).upper() in ("NYSE","NASDAQ","ARCA","AMEX","BATS") ] or r[:1]
    conid=us[0]["conid"]; time.sleep(.5)
    for a in range(4):
        h=s.get(B+"/v1/api/iserver/marketdata/history",params={"conid":conid,"bar":"1d","period":"2y","outsideRth":"false"},timeout=60)
        if h.status_code==200 and h.json().get("data"): break
        time.sleep(3)
    j=h.json() if h.status_code==200 else {}; bars=j.get("data",[])
    json.dump(j,open(f"{sys.argv[1]}/ibkr_{n}_1d.json","w"))
    if not bars: out[n]={"no_bars":h.status_code}; print(n,out[n]); continue
    ib={}
    for b in bars:
        d=dt.datetime.fromtimestamp(b["t"]/1000,U).strftime("%Y-%m-%d"); ib[d]=(b["o"],b["h"],b["l"],b["c"])
    ven={r["date"][:10]:(float(r["open"]),float(r["high"]),float(r["low"]),float(r["close"])) for r in v_rows}
    dates=sorted(d for d in ib if d in ven)
    g=lambda k:[abs(ven[d][k]-ib[d][k])/ib[d][k]*1e4 for d in dates]
    rr=[(ven[d][1]-ven[d][2])/(ib[d][1]-ib[d][2]) for d in dates if ib[d][1]>ib[d][2]]
    sv,sb=sigs(ven,dates),sigs(ib,dates)
    row={"desc":us[0].get("description"),"days":len(dates),"first":dates[0],"last":dates[-1],"mdAvailability":j.get("mdAvailability"),
         "close_gap_med":round(statistics.median(g(3)),2),"high_gap_med":round(statistics.median(g(1)),2),"low_gap_med":round(statistics.median(g(2)),2),
         "high_gap_p95":round(sorted(g(1))[int(.95*len(dates))],1),"low_gap_p95":round(sorted(g(2))[int(.95*len(dates))],1),
         "range_ratio_med":round(statistics.median(rr),3),"zero_range_vendor":sum(ven[d][1]==ven[d][2] for d in dates),
         "rules":{k:f"{len(sv[k]^sb[k])}/{len(sb[k])}" for k in sorted(sb)}}
    for k in sb: tot[k][0]+=len(sv[k]^sb[k]); tot[k][1]+=len(sb[k])
    out[n]=row; print(n,json.dumps(row)); time.sleep(.5)
print("POOLED","; ".join(f"{k}: {a}/{b} = {100*a/max(b,1):.0f}%" for k,(a,b) in sorted(tot.items())))
out["pooled"]={k:{"differ":a,"broker_entry_days":b} for k,(a,b) in tot.items()}
json.dump(out,open(f"{sys.argv[1]}/equity_range_broker_check.json","w"),indent=1)
