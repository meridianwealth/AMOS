"""CL-1237 measurement (session A2, 2026-12-23): the artifact_records watcher's
committed losses on this repository's history, with and without the repair
reading. Read-only: git log and git cat-file only."""
import collections
import sys
import time

sys.path.insert(0, ".")
from adaptive_apex.health import artifact_records as AR  # noqa: E402

t0 = time.time()
raw = AR.committed_changes(".", repairs=False)
t1 = time.time()
ch = AR.committed_changes(".")
t2 = time.time()
lost_raw = [c for c in AR.losses(raw) if not c.census]
lost = [c for c in AR.losses(ch) if not c.census]
rep = [c for c in lost if c.repaired]
unrep = [c for c in lost if not c.repaired]
print(f"committed changes read: {len(raw)}")
print(f"losses after the cut, before the repair reading: {len(lost_raw)} ({t1 - t0:.1f}s)")
print(f"after: {len(rep)} repaired, {len(unrep)} unrepaired ({t2 - t1:.1f}s)")
rule = collections.Counter(c.repaired.split(" ")[0] for c in rep)
print("repaired by rule:", dict(rule))
print("repaired by commit:", dict(collections.Counter(c.where[:9] for c in rep)))
print("UNREPAIRED:")
for line in AR.grouped(unrep):
    print("  ", line)
