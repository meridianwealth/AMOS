"""CL-1563 cost: one per-cluster git read vs the whole board's notes in one line_notes() snapshot."""
import sys, time
sys.path.insert(0, ".")
from adaptive_apex.governance import handoff_check as HC
fc = HC._tools_module("fold_clusters")
keys = [c.key for c in fc.CLUSTERS]
t = time.perf_counter(); notes = HC.line_notes(); dt = time.perf_counter() - t
print(f"clusters on the board={len(keys)} notes on the line={len(notes)} one snapshot={dt:.2f}s")
