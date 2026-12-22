"""Print today's Status cell for the rows settled since 2026-11-01 that are
not in A9's sample (research/cl946/cl1223_settling_labels.tsv), one batch of
NB to stdout: `py -3.14 research/data/R-CL1459/dump_cells.py BATCH NB`.
Batches are ids[i::NB] sorted by CL number (the screen of 2026-12-22 used
NB 8). Reads the vault; writes nothing."""
import sys
sys.path.insert(0, ".")
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.governance import register_schema as rs
from adaptive_apex.governance import console
console.utf8_stdio()
b, nb = int(sys.argv[1]), int(sys.argv[2])
txt = (vault_root() / "05-build/open-items.md").read_text(encoding="utf-8")
rows = rs._fault_rows(txt)
sampled = set()
for line in open("research/cl946/cl1223_settling_labels.tsv", encoding="utf-8"):
    p = line.split("\t")
    if len(p) > 1 and p[1].startswith("CL-"):
        sampled.add(p[1])
ids = []
for line in open("research/cl946/cl1223_settlings.txt", encoding="utf-8"):
    p = line.split("\t")
    if len(p) >= 3 and p[2].startswith("CL-") and p[2] not in sampled:
        ids.append((p[0], p[2]))
for date, rid in sorted(ids[b - 1::nb], key=lambda t: int(t[1][3:])):
    st = rows[rid].cell("Status") if rid in rows else "(ROW ABSENT TODAY)"
    print(f"#{rid}\tsettled {date}\n{st}\n")
