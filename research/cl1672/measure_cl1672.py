"""CL-1672 step 1 measurement (read-only): judged crypto rows per month, and the
cached crypto daily series ranked by history length with each one's section 8 group."""
import collections, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from adaptive_apex.compliance import crypto_screening as cs
live = sys.argv[1]
months, manifest = collections.Counter(), 0
for rel in ("data/loop_state/bg_failures.jsonl", "data/loop_state/bg_passes.jsonl"):
    for line in open(os.path.join(live, rel), encoding="utf-8"):
        try: r = json.loads(line)
        except ValueError: continue
        ik = str(r.get("inst_key") or r.get("instrument") or r.get("symbol") or "")
        if "-USD" in ik:
            months[str(r.get("run_on"))[:7]] += 1; manifest += "inputs" in r
rows = []
for f in glob.glob(os.path.join(live, "data/cache/*-USD_CC_daily.csv")):
    with open(f, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    if len(lines) > 1:
        a = os.path.basename(f).split("-USD")[0]
        try: g = cs.group_of(a)
        except Exception as e: g = f"unscreened ({type(e).__name__})"
        rows.append({"asset": a, "bars": len(lines) - 1, "first": lines[1][:10], "last": lines[-1][:10], "group": g})
rows.sort(key=lambda r: -r["bars"])
grp_a = [r for r in rows if r["asset"] in cs.GROUP_A_SPOT_ROUTE]
print(json.dumps({"judged_crypto_rows_by_month": dict(sorted(months.items())), "with_manifest": manifest,
                  "crypto_daily_caches": len(rows), "top14_by_history": rows[:14],
                  "group_a_by_history": grp_a}, indent=1))
