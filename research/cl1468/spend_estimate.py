"""R-CL1468-1 spend estimate (session A4, 2026-12-18): the mean cost_usd per run of every committed R1/V1 checker record, per
external source row (refetch) and per internal claim (verify), scaled to this note's 6 sources and 62 claims."""
import glob, json, statistics
def costs(pattern, unit_keys):
    per = []
    for f in glob.glob(pattern):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        runs = d.get("runs") or []
        c = sum(r.get("cost_usd") or 0 for r in runs if isinstance(r, dict)) / max(1, len(runs)) if runs else None
        n = next((len(d[k]) for k in unit_keys if isinstance(d.get(k), list) and d[k]), None)
        if isinstance(c, (int, float)) and n:
            per.append((c / n, c, n, f))
    return per
for name, pat, keys, units in (("refetch", "research/*.refetch.json", ("rows", "sources", "results"), 6),
                               ("verify", "research/*.verify.json", ("claims", "results", "rows"), 62)):
    per = costs(pat, keys)
    if not per:
        print(name, "no committed record carries cost_usd with a unit list"); continue
    u = [p[0] for p in per]
    print(f"{name}: {len(per)} records; per unit median {statistics.median(u):.4f} max {max(u):.4f}; "
          f"x{units}: median {statistics.median(u)*units:.2f} max {max(u)*units:.2f} USD")
