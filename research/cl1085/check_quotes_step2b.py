"""R-CL1085-1 step 2 (again) raw pass (A9, 2026-12-22): each full text fetched as plain text through the
r.jina.ai reader (the PDFs do not decode here), whitespace-normalised, every quote compared verbatim; sha256 of the
bytes read printed per source. HTML sources fetched directly."""
import hashlib, html, re, urllib.request
J = "https://r.jina.ai/"
SRC = {
 "osler_sr125": (J + "https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr125.pdf",
   ["stop-loss sell orders tend to cluster at rates just below 00 and 50", "Trends gain momentum once support and resistance levels are crossed", "it is not possible to prove that these patterns are truly representative"]),
 "osler_sr150": (J + "https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf",
   ["The response to stop-loss orders is larger than the response to take-profit orders", "Most results are statistically significant for hours, although not for days", "silent about the existence of any causal connection"]),
 "chung_bellotti": ("https://arxiv.org/html/2101.07410v1", ["Our simple approach discovers SR levels which are able to reverse price trends statistically significantly"]),
 "brunnermeier_pedersen": (J + "https://www.princeton.edu/~markus/research/papers/predatory_trading_own_webversion.pdf",
   ["This leads to price overshooting and a reduced liquidation value for the distressed trader", "predation is most fierce if there are few predators"]),
 "barbon_et_al": (J + "https://finance.unibocconi.eu/sites/default/files/files/media/attachments/fire_sales_draft_11_20_FF20171122122733.pdf",
   ["generate at least 50 basis points over ten days"]),
 "carlin_lobo_viswanathan": (J + "https://people.duke.edu/~viswanat/liquiditydec.pdf",
   ["Cooperation breaks down when the stakes are high, leading to predatory trading and episodic illiquidity", "predicts price-overshooting, whereas our model does not"]),
 "sec_aug24_2015": (J + "https://www.sec.gov/marketstructure/research/equity_market_volatility.pdf",
   ["1,278 LULD halts were triggered in 471 securities"]),
 "nysemkt_stop_filing": (J + "https://www.govinfo.gov/content/pkg/FR-2015-12-21/pdf/2015-31926.pdf",
   ["Because Stop Orders, when elected, can exacerbate market volatility"]),
}
def norm(t):
    t = html.unescape(t); t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace("’", "'").replace("“", '"').replace("”", '"').replace("‐", "-").replace("‑", "-")
    t = re.sub(r"-\s*\n\s*", "-", t)
    return re.sub(r"\s+", " ", t)
for k, (u, qs) in SRC.items():
    b = None
    for _ in range(2):
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 research-client"}), timeout=90).read(); break
        except Exception as e:  # noqa: BLE001
            err = e
    if b is None:
        print(k, "FETCH FAIL", type(err).__name__, str(err)[:60], flush=True); continue
    t = norm(b.decode("utf-8", "ignore"))
    print(k, hashlib.sha256(b).hexdigest()[:16], len(b), " | ".join(("OK" if q in t else "MISS") + ":" + q[:38] for q in qs), flush=True)
