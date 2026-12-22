import hashlib, html, re, sys, urllib.request
SRC = {
 "nydfs": ("https://www.dfs.ny.gov/reports_and_publications/press_releases/pr1711131",
   ["approximately 31,000 limit orders and 41,000 stop-loss orders", "designed to front-run clients", "predict the probability that a client"]),
 "fca": ("https://www.fca.org.uk/news/press-releases/fca-fines-five-banks-%C2%A311-billion-fx-failings-and-announces-industry-wide",
   ["attempted to manipulate fix rates and trigger client"]),
 "arx4": ("https://arxiv.org/html/2608.03616", ["ran deeply subcritical", "absorbed off-book by the venue", "not a slow chain reaction but an exogenous front-loaded sweep"]),
 "arx5": ("https://arxiv.org/html/2607.27070", ["The proximate trigger was exogenous", "is endogenous"]),
 "arx6": ("https://arxiv.org/html/2610.34787", ["attract more liquidity but do not exhibit longer depth-adjusted durations"]),
 "tc": ("https://techcrunch.com/2017/06/24/coinbase-is-reimbursing-losses-caused-by-the-ethereum-flash-crash",
   ["800 stop loss orders and margin liquidations", "no indication of wrongdoing"]),
 "kr_opts": ("https://support.kraken.com/articles/7987518770708-Other-order-options",
   ["are not placed into the visible book until their trigger conditions are met", "would not be triggered"]),
 "kr_l3": ("https://docs.kraken.com/exchange/guides/general/l3-data.md", ["Untriggered stop-loss and take-profit orders", "resting"]),
 "kr_add": ("https://docs.kraken.com/api/docs/rest-api/add-order", ["the last price will be used as fallback reference price during connectivity issues with external index feeds"]),
}
for k,(u,qs) in SRC.items():
    try:
        req=urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0 research-client"})
        b=urllib.request.urlopen(req, timeout=40).read()
    except Exception as e:
        print(k, "FETCH FAIL", type(e).__name__, str(e)[:80]); continue
    t=html.unescape(b.decode("utf-8","ignore"))
    t=re.sub(r"<[^>]+>"," ",t); t=re.sub(r"\s+"," ",t).replace("’","'").replace("“",'"').replace("”",'"')
    print(k, hashlib.sha256(b).hexdigest()[:16], len(b), " | ".join(("OK" if q in t else "MISS")+":"+q[:40] for q in qs))
