"""Per-row flags the R-CL1083-1 gate reads: for every open row of every cluster with open rows,
struct (tag component or code locus, step 3's structure), tag_old (today's exact tag), word (today's
word reading, every cell), sha (SHA-256 of the row's cells), truth (the blind label; rows no option
keeps are NOT by construction: no word, no structure)."""
import sys, json, hashlib
exec(open(sys.argv[2], encoding="utf-8").read().split("res = {}")[0])
truth = {d["id"]: d["label"] for d in json.load(open(sys.argv[3], encoding="utf-8"))}
rows = {}
for r in sorted(want, key=lambda x: int(x[3:])):
    c = cells.get(r)
    if c is None:
        rows[r] = None; continue
    rows[r] = {"struct": bool(tagwide(c) or LOCUS.search(c[2])),
               "tag_old": PB.tag_of(c[1]) in PB.KEPT_TAGS,
               "word": bool(words(" ".join(c))),
               "sha": hashlib.sha256("\x1f".join(c).encode("utf-8")).hexdigest(),
               "truth": truth.get(r, "NOT")}
out = {"clusters": {k: v["open"] for k, v in cl.items()}, "rows": rows}
from adaptive_apex.governance.gate_report import write_record
write_record(json.dumps(out, indent=1, sort_keys=True), sys.argv[4])
print(len(rows), sum(1 for v in rows.values() if v is None), "unread")
