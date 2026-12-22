"""R-CL77-2 step 2 raw-byte pass (A9, 2026-12-22): each source fetched raw, tags stripped, every quote compared
verbatim; sha256 prefix of the bytes read printed per source. Read-only."""
import hashlib, html, re, urllib.request
SRC = {
 "benjamini_bogomolov": ("https://arxiv.org/html/1106.3670v1", ["when the error measure is averaged over the selected families, the expectation is not controlled"]),
 "bogomolov_heller": ("https://arxiv.org/html/1207.0187v3", ["A natural choice for a selection rule is the set of rejected hypotheses by the BH procedure at level"]),
 "zehetmayer_2005": ("https://academic.oup.com/bioinformatics/article/21/19/3771/202286", ["are selected for the second stage"]),
 "gandy_hahn_2014": ("https://arxiv.org/html/1209.3963v8", ["the decision reported is mainly determined by the Monte Carlo simulation"]),
 "gandy_hahn_2016": ("https://arxiv.org/html/1402.3019", ["merely increasing the number of samples does not provide a guarantee on the decision of each hypothesis"]),
 "phipson_smyth": ("https://arxiv.org/html/1603.05766v1", ["the only penalty for choosing m small is a loss of statistical power"]),
 "zehetmayer_posch_2012": ("https://www.ebi.ac.uk/europepmc/webservices/rest/PMC3496575/fullTextXML",
   ["designs where the selection in the interim analysis is based on an FDR threshold",
    "the testing procedures based on the pooled data from both stages can give a considerable improvement in power compared to tests based on the second-stage data only"]),
}
for k, (u, qs) in SRC.items():
    b = None
    for _ in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 research-client"}), timeout=40).read(); break
        except Exception as e:  # noqa: BLE001
            err = e
    if b is None:
        print(k, "FETCH FAIL", type(err).__name__, str(err)[:80], flush=True); continue
    t = html.unescape(b.decode("utf-8", "ignore")); t = re.sub(r"<[^>]+>", " ", t); t = re.sub(r"\s+", " ", t)
    t = t.replace("’", "'").replace("“", '"').replace("”", '"')
    print(k, hashlib.sha256(b).hexdigest()[:16], len(b), " | ".join(("OK" if q in t else "MISS") + ":" + q[:40] for q in qs), flush=True)
