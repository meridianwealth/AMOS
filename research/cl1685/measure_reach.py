"""R-CL1685-1 step 1 (read-only): judged rows per family, and which families the known-knowns inventory carries.

py -3.14 research/cl1685/measure_reach.py <live root>
"""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.research import known_knowns as K

root = Path(sys.argv[1]) / "data" / "loop_state"
fam = collections.Counter()
for f in ("bg_failures.jsonl", "bg_passes.jsonl"):
    for l in (root / f).read_text(encoding="utf-8", errors="replace").splitlines():
        l = l.strip().strip("\x00")
        if not l:
            continue
        try:
            r = json.loads(l)
        except ValueError:
            continue
        fam[r.get("family") or "?"] += 1
kk = {e.family: e.name for e in K.INVENTORY if e.family and not e.excluded}
total = sum(fam.values())
covered = sum(n for f, n in fam.items() if f in kk)
print(json.dumps({"judged_rows": total, "families": len(fam), "by_family": fam.most_common(),
                  "inventory_families": kk,
                  "inventory_families_judged": {f: fam.get(f, 0) for f in kk},
                  "rows_covered_by_inventory": covered,
                  "share": round(covered / total, 4) if total else None}, indent=1))
