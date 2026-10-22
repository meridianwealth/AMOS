"""Replay the pool's SOLE-REASON two-regime pilot kills under each policy.

Approximate by construction, and stated: the strategy's dated returns are
taken as the instrument's LABELLED bars (the loop filters `dated` to
`d in labels`), the series is truncated at the kill row's run date, the
holdout boundary is `holdout.boundary_for_dated` over those bars, and the
pilot window is the record's OWN "pilot window of N bars" immediately before
it. What it measures: how many states the labeller spans in that window.
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).parent))

from adaptive_apex.research.held_book import load_research_series  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated  # noqa: E402
from f60_proto import label  # noqa: E402

POLICIES = [("expanding",)] + [("rolling", int(a)) for a in sys.argv[1:]]

kills = {}
for line in open(REPO / "data/trials/kc4_pool.jsonl", encoding="utf-8"):
    if "regime label(s) spanned" not in line or "-PILOT" not in line:
        continue
    r = json.loads(line)
    s = r.get("result_summary") or ""
    if "trades against" in s or not r["trial_id"].endswith("-PILOT"):
        continue
    m = re.search(r"pilot window of (\d+) bars", r.get("basis") or "")
    if not m:
        continue
    kills[r["trial_id"]] = (r["instrument_bar_size"].split()[0], r["date"],
                            int(m.group(1)))

print(len(kills), "distinct sole-reason kills")
cache = {}
rows = []
for tid, (inst, date, bars) in sorted(kills.items()):
    if inst not in cache:
        try:
            cache[inst] = load_research_series(inst, REPO / "data" / "cache").rows
        except Exception as exc:  # noqa: BLE001
            cache[inst] = None
            print("  no series", inst, type(exc).__name__, str(exc)[:80])
    ser = cache[inst]
    if not ser:
        continue
    ser = [(d, p) for d, p in ser if str(d) <= date]
    out = {"trial": tid, "instrument": inst, "pilot_bars": bars}
    for pol in POLICIES:
        lab, _ = label([{"ts": d, "close": p} for d, p in ser], pol)
        ks = sorted(lab)
        dev_n = boundary_for_dated([(k, 0) for k in ks]).index
        win = ks[max(0, dev_n - bars):dev_n]
        out[str(pol)] = sorted({lab[k][0] for k in win})
    rows.append(out)
    print(tid, inst, bars, {k: len(v) for k, v in out.items() if k.startswith("(")})

summ = {str(p): sum(1 for r in rows if len(r[str(p)]) >= 2) for p in POLICIES}
print("windows spanning >= 2 states, of", len(rows), ":", summ)
Path(__file__).with_name("f60_pilot_replay.json").write_text(
    json.dumps({"rows": rows, "summary": summ}, indent=1))
