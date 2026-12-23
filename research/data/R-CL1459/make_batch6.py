"""Batch 6 (F345 / CL-1459, session A13, 2026-12-23): declare `Residual: none` on the 519 rows settled since
2026-11-01 that the calibrated blind labeller read N on 2026-12-22 (research/R-CL1459-settled-residual-backlog.md,
step 10: 12 of 12 of A9's residual cells caught; every non-N row is in screen_nonN.tsv and is routed separately).
The basis says SCREENED, not read whole, and names the cell's own evidence. Writes batch6_screenN.tsv."""
import re, sys
sys.path.insert(0, ".")
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.governance import register_schema as rs
txt = (vault_root() / "05-build/open-items.md").read_text(encoding="utf-8")
rows = rs._fault_rows(txt)
ids = [l.strip() for l in open("research/data/R-CL1459/batch6_screenN_ids.txt", encoding="utf-8") if l.strip()]
out = ["# batch 6: rows settled since 2026-11-01 screened N by the calibrated labeller (2026-12-22); session A13, 2026-12-23"]
skipped = []
for rid in ids:
    st = rows[rid].cell("Status") if rid in rows else ""
    ev = []
    for m in re.finditer(r"\b(addendum \d+|[0-9a-f]{8,12})\b", st):
        if m.group(1) not in ev:
            ev.append(m.group(1))
        if len(ev) == 3:
            break
    if not ev:
        skipped.append(rid)
        continue
    b = ("screened N on 2026-12-22 by the blind labeller calibrated on A9's 80 hand labels (12 of 12 residual cells caught; "
         "research/R-CL1459-settled-residual-backlog.md step 10; every non-N row is in research/data/R-CL1459/screen_nonN.tsv); "
         "screened, not read whole; the cell's own record: " + ", ".join(ev))
    out.append(f"{rid}\tnone\t{b}")
open("research/data/R-CL1459/batch6_screenN.tsv", "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("declared", len(out) - 1, "skipped (no evidence id in the cell)", len(skipped), skipped[:20])
