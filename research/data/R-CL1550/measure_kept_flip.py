"""R-CL1550 own measurement (session A1, 2026-12-23). Read only.

Since CL-1626 (433c603e0) `fold_clusters.open_rows` reads a row a committed fold note disposes (Status not OPEN)
as folded, so `open_in` -- what both provisional admissions read (tools/fold_claim.py `_open_of`, dispatcher.py's
`provisional(...)` call) -- already subtracts check R's noted rows. This measures, over every cluster:
  * kept_now: the kept-kind reading over `open_in` at HEAD (post CL-1626);
  * kept_before: the same over `open_in` plus the cluster's `noted_folded` rows (the reading before CL-1626);
  * flips: kept_before and not kept_now, with the subtracted rows' STRUCTURAL keeps (tag / kept code) named;
  * loci: cluster files on provisional_build.KEPT_LOCI while kept_now is empty (the G-c question).
The register is read once (`_row_cells` over every id at once)."""
import json
import os
import sys

sys.path.insert(0, os.getcwd())
from tools import fold_clusters as FC  # noqa: E402
from tools.fold_claim import _row_cells  # noqa: E402
from adaptive_apex.governance import provisional_build as PB  # noqa: E402
from adaptive_apex.governance.live_root import live_root  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

live = str(live_root(os.getcwd()))
clears = PB.load_clears(os.path.join(live, PB.CLEARS_REL))
with FC.one_read():
    open_now = set(FC.open_rows())
    noted = set(FC.noted_folded())
every = sorted({f"CL-{r}" for c in FC.CLUSTERS for r in c.rows if r in open_now or r in noted})
cells = _row_cells(every)
out = []
for c in FC.CLUSTERS:
    now = [f"CL-{r}" for r in c.rows if r in open_now]
    sub = [f"CL-{r}" for r in c.rows if r in noted and r not in open_now]
    if not now and not sub:
        continue
    k_now = PB.kept_kinds(c.key, {r: cells[r] for r in now}, clears=clears) if now else []
    k_before = PB.kept_kinds(c.key, {r: cells[r] for r in now + sub}, clears=clears)
    st_sub = [s for r in sub if cells[r] is not None for s in PB.structure_of(r, cells[r])]
    loci = [f for f in c.files if PB._LOCUS.search(f)]
    out.append({"cluster": c.key, "open_now": now, "noted_subtracted": sub, "kept_now": k_now,
                "kept_before": k_before, "structure_of_subtracted": st_sub, "files_on_kept_loci": loci})
flips = [o for o in out if o["kept_before"] and not o["kept_now"] and o["open_now"]]
summary = {
    "live_root": live,
    "clusters_read": len(out),
    "clusters_with_open_rows_now": sum(1 for o in out if o["open_now"]),
    "clusters_with_noted_rows_subtracted": sum(1 for o in out if o["noted_subtracted"]),
    "kept_now": sum(1 for o in out if o["open_now"] and o["kept_now"]),
    "kept_before": sum(1 for o in out if o["open_now"] and o["kept_before"]),
    "flips_kept_to_not": [o["cluster"] for o in flips],
    "flips_whose_subtracted_rows_keep_by_structure": [o["cluster"] for o in flips if o["structure_of_subtracted"]],
    "flips_with_cluster_files_on_kept_loci": [o["cluster"] for o in flips if o["files_on_kept_loci"]],
    "not_kept_now_but_files_on_kept_loci": [o["cluster"] for o in out
                                            if o["open_now"] and not o["kept_now"] and o["files_on_kept_loci"]],
    "not_kept_before_kept_now": [o["cluster"] for o in out if o["kept_now"] and not o["kept_before"]],
}
print(json.dumps(summary, indent=1))
write_record(json.dumps({"summary": summary, "clusters": out}, indent=1), sys.argv[1])
