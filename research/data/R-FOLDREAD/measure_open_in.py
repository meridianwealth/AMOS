import json, sys, pathlib
sys.path.insert(0, "tools"); sys.path.insert(0, ".")
import fold_clusters as fc
from adaptive_apex.governance.id_registry import CL_DISPOSITION
live = fc.open_rows()
idx = fc._index(None)
byid = {i.local: i for i in idx.issuances if i.prefix == "CL"}
for key in sys.argv[1:]:
    c = next(c for c in fc.CLUSTERS if c.key.startswith(key + "-"))
    note = pathlib.Path("adaptive_apex/governance/fold_notes") / (c.key + ".json")
    nd = {}
    if note.exists():
        j = json.loads(note.read_text(encoding="utf-8"))
        nd = {str(r.get("row", r.get("cl", ""))).replace("CL-", ""): r.get("status") for r in (j.get("rows") or [])} if isinstance(j, dict) else {}
    print(c.key, "open_in=", fc.open_in(c, live), "done_key=", c.key in fc.done_keys())
    for r in c.rows:
        i = byid.get(r)
        print("   CL-%s disp=%s status_open=%s note=%s" % (r, r in CL_DISPOSITION, fc.status_reads_open(i) if i else "?", nd.get(r, "-" if not note.exists() else "?")))
