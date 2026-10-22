import os, csv, datetime as dt, collections
C = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache"
def ds(n):
    out=set()
    for r in csv.DictReader(open(os.path.join(C,n),encoding="utf-8")):
        try: out.add(dt.date.fromisoformat(r["date"][:10]))
        except Exception: pass
    return sorted(out)
for suf in ("KO","HK","AU","TO","LSE","SW"):
    cnt = collections.Counter(); ser=0
    for n in sorted(os.listdir(C)):
        if not n.endswith(f"_{suf}_daily.csv"): continue
        d = ds(n)
        if not d or d[0] > dt.date(2016,1,1): continue
        ser+=1
        for a,b in zip(d,d[1:]):
            if a >= dt.date(2016,1,1) and (b-a).days > 5:
                cnt[(a.isoformat(), b.isoformat(), (b-a).days)] += 1
    print(suf, ser, "series")
    for k,v in sorted(cnt.items()): print("  ", k, "series:", v)
