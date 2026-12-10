import sys, json
sys.path.insert(0, ".")
from tools import fold_clusters as FC
from tools import fold_claim as T
from adaptive_apex.governance import provisional_build as PB
out = {}
for c in FC.CLUSTERS if hasattr(FC, "CLUSTERS") else FC.clusters():
    key = getattr(c, "key", c)
    try:
        ids = [f"CL-{r}" for r in FC.open_in(c)]
    except Exception as e:
        print("ERR", key, e); continue
    if not ids: continue
    rows = T._row_cells(ids)
    k = PB.kept_kinds(key, rows)
    out[key] = {"open": ids, "kept": k}
from adaptive_apex.governance.gate_report import write_record
write_record(json.dumps(out, indent=1, ensure_ascii=False), sys.argv[1])
n = len(out); kept = [k for k, v in out.items() if v["kept"]]
print("clusters with open rows", n, "kept", len(kept))
for k in kept: print(k, "::", " | ".join(out[k]["kept"])[:260])
