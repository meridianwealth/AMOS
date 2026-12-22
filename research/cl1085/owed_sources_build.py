"""R-CL1085-1 owed items (A9, 2026-12-22/23): which US venues take a native stop, and how LULD pauses, halts and
reopening auctions treat orders; each source fetched raw (PDFs as text via r.jina.ai), sha256 printed, passages
around the given words printed for verbatim quoting. Read-only."""
import hashlib, html, re, urllib.request
J = "https://r.jina.ai/"
SRC = {
 "nyse_client_notice_2015": (J + "https://www.nyse.com/publicdocs/NYSE_Client_Notice_Removal_of_Stop_and_GTC_orders_112015.pdf", ["Stop", "February"]),
 "sec_34_76649": (J + "https://www.sec.gov/files/rules/sro/nyse/2015/34-76649.pdf", ["eliminate", "Stop Order"]),
 "nasdaq_luld_faq": (J + "https://m.nasdaqtrader.com/content/MarketRegulation/LULD_FAQ.pdf", ["stop", "Trading Pause", "reopen"]),
 "investor_gov_measures": ("https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins/measures", ["stop order", "trading pause", "five-minute"]),
 "sec_circuit_breakers": ("https://www.sec.gov/investor/alerts/circuitbreakersbulletin.htm", ["stop", "pause"]),
 "finra_guardrails": ("https://finra.org/investors/insights/guardrails-market-volatility", ["stop order", "stop-loss", "limit up"]),
}
def norm(t):
    t = html.unescape(t); t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S); t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t)
for k, (u, words) in SRC.items():
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 research-client"}), timeout=90).read()
    except Exception as e:  # noqa: BLE001
        print(f"## {k} FETCH FAIL {type(e).__name__} {str(e)[:60]}", flush=True); continue
    t = norm(b.decode("utf-8", "ignore"))
    print(f"## {k} {u} sha256 {hashlib.sha256(b).hexdigest()[:16]} bytes {len(b)}", flush=True)
    seen = set()
    for w in words:
        for m in list(re.finditer(re.escape(w), t, re.I))[:3]:
            s = t[max(0, m.start() - 200):m.end() + 240]
            if s[:50] in seen: continue
            seen.add(s[:50]); print("  ..", s, flush=True)
