"""CL-1393: the built rule (`series/repeated_stamps.collapse`) replayed over the
cached rows of every live 1h and 15m file, as its next refetch would publish
them if the vendor served the same rows. Counts what is collapsed and dropped,
and checks every collapsed file's stamps strictly advance. Read-only.
(The cached 15m rows are post-cut; the writer collapses the native 5m rows
before the cut, so the 15m line here is a replay over the cut, a bound.)
Usage: py -3.14 research/R-CL1393-gate/replay_rule_on_store.py <cache_dir>
"""
import collections, csv, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.series import repeated_stamps as rs  # noqa: E402
tally = collections.Counter()
for suf in ("1h", "15m"):
    for p in sorted(pathlib.Path(sys.argv[1]).glob(f"*_{suf}.csv")):
        rows = [r for r in csv.reader(open(p, encoding="utf-8", newline="")) if r][1:]
        c = rs.collapse([(r[0], float(r[1])) for r in rows])
        tally["files"] += 1
        if c.identical or c.conflicting:
            tally["files changed"] += 1
        tally["identical dropped"] += c.identical
        tally["conflicting stamps"] += c.conflicting
        st = [s for s, _ in c.bars]
        if any(st[i] <= st[i - 1] for i in range(1, len(st))):
            tally["files not strictly advancing after"] += 1
print(dict(tally))
