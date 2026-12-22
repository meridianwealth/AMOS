"""R-CL1085-1 step 1 (scope, 2026-12-22, A9): fetch each venue/broker page raw, print sha256 and the passages
around the given words, for the per-class scope table. Read-only."""
import hashlib, html, re, sys, urllib.request
SRC = {
 "ibkr_trigger_methods": ("https://www.interactivebrokers.com/docs/tws-api/doc/orders/trigger-methods.md", ["simulated", "natively", "default"]),
 "ibkr_faq_default_trigger": ("https://www.interactivebrokers.com/support/faq/content/default-trigger-method-stop-order-50654253", ["default trigger", "Last", "Forex"]),
 "ibkr_stop_au": ("https://interactivebrokers.com.au/en/trading/orders/stop.php", ["simulated", "native", "gap", "outside"]),
 "ibkr_us_futures_stop": ("https://cdcdyn.interactivebrokers.com/en/trading/us-futures-stop-order.php", ["simulated", "native"]),
}
for k, (u, words) in SRC.items():
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 research-client"}), timeout=40).read()
    except Exception as e:  # noqa: BLE001
        print(k, "FETCH FAIL", type(e).__name__, str(e)[:80], flush=True); continue
    t = html.unescape(b.decode("utf-8", "ignore")); t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t); t = re.sub(r"\s+", " ", t)
    print(f"## {k} {u} sha256 {hashlib.sha256(b).hexdigest()[:16]} bytes {len(b)}", flush=True)
    seen = set()
    for w in words:
        for m in list(re.finditer(re.escape(w), t, re.I))[:3]:
            s = t[max(0, m.start() - 220):m.end() + 260]
            if s[:60] in seen: continue
            seen.add(s[:60]); print("  ..", s, flush=True)
