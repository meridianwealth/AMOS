"""CL-559 re-read trigger, measured (session A8, 2026-11-16, research only).

Addendum 1075 / R-F17 section 13 recommended: leave addendum 814 standing and
re-read the station-against-book finding when the registry prices at least 8
instruments in a family. This counts, for the same per-family instrument sets
M11 read (the KC4 pool's daily sweep variants, first 25 per family), how many
`cell_cost.registry_cost` prices on a given date. Read-only.
"""
import collections, json, sys
sys.path.insert(0, ".")
POOL = "C:/t/f17/m/kc4_pool.jsonl"
PER_FAMILY = 25


def tried():
    out = collections.defaultdict(set)
    for line in open(POOL, encoding="utf-8"):
        if '"sweep variant"' not in line:
            continue
        r = json.loads(line)
        ibs = (r.get("instrument_bar_size") or "").split()
        if r.get("family") and len(ibs) == 2 and ibs[1] == "1d":
            out[r["family"]].add(ibs[0])
    return {k: sorted(v) for k, v in out.items()}


def main(as_of):
    from adaptive_apex.research.cell_cost import registry_cost
    fams = tried()
    res = {}
    for f, syms in sorted(fams.items()):
        syms = syms[:PER_FAMILY]
        priced = [s for s in syms if registry_cost(s, as_of=as_of).priced]
        res[f] = {"n": len(syms), "priced": len(priced), "names": priced}
        print(f, len(syms), "instruments,", len(priced), "priced", priced)
    readable = sum(v["priced"] >= 8 for v in res.values())
    print("FAMILIES with >= 8 priced:", readable, "of", len(res))
    return res


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "2026-11-16")
