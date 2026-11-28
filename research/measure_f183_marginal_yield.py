"""F183 / CL-718 measurement 2: does a patch's hit rate FALL as it is mined?

P-R24's depletion term assumes diminishing returns per trial in a cluster.
Raw yield (comparator a) is the AVERAGE over all attempts; depletion (b) is a
prior (scale 24, grade E). This reads the screen-station recut records and
asks, per patch: do cells opened LATER (after more in-cluster trials) hit
less than cells opened earlier? And: how much of the cross-patch yield gap is
the asset class's screen base rate (presence is easier in a volatile class)?

argv[1] = data/prospecting/presence_records.json, argv[2] = a universe
snapshot json (instrument -> asset_class/market/segment). Read-only.
"""
import json, sys
from collections import defaultdict

recs = [r for r in json.load(open(sys.argv[1], encoding="utf-8"))["records"]
        if r.get("tier") == "recut"]
nodes = json.load(open(sys.argv[2], encoding="utf-8"))["nodes"]
r2i = {str((n.get("catalogue") or {}).get("research_symbol") or n["instrument"]):
       f'{n["asset_class"]}/{n["market"]}/{n["segment"]}' for n in nodes}

by_patch = defaultdict(list)
fam_class = defaultdict(lambda: [0, 0])
for r in recs:
    p = r2i.get(r["instrument"])
    if p is None:
        continue
    by_patch[p].append(r)
    fc = fam_class[(r["family"], p.split("/")[0])]
    fc[0] += r["n_attempts"]; fc[1] += r["n_hits"]

out = {}
for p, rs in sorted(by_patch.items()):
    rs.sort(key=lambda r: (r["first_attempt_on"], r["instrument"], r["family"]))
    att = sum(r["n_attempts"] for r in rs)
    if att < 40:
        continue
    # attempt-weighted quartiles by order of cell opening
    cum, q = 0, [[0, 0] for _ in range(4)]
    for r in rs:
        k = min(3, int(4 * cum / att))
        q[k][0] += r["n_attempts"]; q[k][1] += r["n_hits"]
        cum += r["n_attempts"]
    out[p] = dict(attempts=att, depletion=round(1 / (1 + att / 24), 3),
                  yield_all=round(sum(r["n_hits"] for r in rs) / att, 3),
                  yield_by_opening_quartile=[round(h / a, 3) if a else None
                                             for a, h in q],
                  cells=len(rs))

fam = defaultdict(dict)
for (f, c), (a, h) in fam_class.items():
    if a >= 30:
        fam[f][c] = round(h / a, 3)
print(json.dumps({"patches": out,
                  "family_hit_rate_by_asset_class": dict(fam)}, indent=1))
