"""R-CL1296-1 step 2 raw read (session A9, 2026-12-22; addendum 1833's hand check, asked by amos-assistant):
fetch each web source raw, strip tags, compare every quote in the note's step 2 verbatim, and print the sha256
prefix of the bytes read. Read-only; no clock in any decision."""
import hashlib
import html
import re
import urllib.request

SRC = {
    "sre_workbook": ("https://sre.google/workbook/alerting-on-slos/",
                     ["Precision is 100% if every alert corresponds to a significant event.",
                      "Recall is 100% if every significant event results in an alert.",
                      "Generate artificial traffic to compensate for the lack of signal from real users."]),
    "sre_book_ch6": ("https://sre.google/sre-book/monitoring-distributed-systems/",
                     ["Every page should be actionable."]),
    "watchdog": ("https://runbooks.prometheus-operator.dev/runbooks/general/watchdog/",
                 ["This alert is always firing",
                  "If not firing then it should alert external systems that this alerting system is no longer working."]),
    "healthchecks": ("https://healthchecks.io/docs/",
                     ["works as a dead man's switch for processes that need to run continuously or on a regular, known schedule."]),
    "prom_functions": ("https://prometheus.io/docs/prometheus/latest/querying/functions/",
                       ["useful for alerting on when no time series exist", "for a certain amount of time"]),
}

for k, (u, qs) in SRC.items():
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 research-client"}),
                                   timeout=40).read()
    except Exception as e:  # noqa: BLE001
        print(k, "FETCH FAIL", type(e).__name__, str(e)[:80], flush=True)
        continue
    t = html.unescape(b.decode("utf-8", "ignore"))
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\s+", " ", t).replace("’", "'").replace("“", '"').replace("”", '"')
    print(k, hashlib.sha256(b).hexdigest()[:16], len(b),
          " | ".join(("OK" if q in t else "MISS") + ":" + q[:45] for q in qs), flush=True)
