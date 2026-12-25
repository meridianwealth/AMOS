"""CL-1287 step 1: which TRACKED files carry market-data rows, at a revision.

Read-only. Reads blobs with `git show REV:path` (never the working copy), so the
census is of what a push publishes. For each tracked .csv/.jsonl/.parquet/.feather
file it prints: path, blob bytes, data rows, the header's first columns, and two
shape signals (price columns; ticker-coded columns). Attribution to a vendor is NOT
made here; the note attributes from each file's README or producer, by hand.
Usage: py -3.14 research/data/R-CL1287/census_vendor_files.py [REV]
"""
import json, re, subprocess, sys
REV = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
EXT = (".csv", ".jsonl", ".parquet", ".feather")
PRICE = {"open", "high", "low", "close", "adjusted_close", "adj_close", "volume", "price", "bid", "ask"}
TICK = re.compile(r"^(px\.|vol\.)?[A-Z0-9^]{1,8}([.-][A-Z]{2,4})?$")

def git(*a):
    return subprocess.run(["git", *a], capture_output=True, check=True).stdout

paths = [p for p in git("ls-tree", "-r", "--name-only", REV).decode().splitlines() if p.lower().endswith(EXT)]
rows = []
for p in paths:
    if p.endswith((".parquet", ".feather")):
        b = git("cat-file", "-s", f"{REV}:{p}").decode().strip()
        rows.append((p, int(b), -1, "(binary)", False, 0)); continue
    data = git("show", f"{REV}:{p}")
    text = data.decode("utf-8", "replace").lstrip("﻿")
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        rows.append((p, len(data), 0, "", False, 0)); continue
    if p.endswith(".jsonl"):
        try:
            keys = list(json.loads(lines[0]).keys())
        except Exception:
            keys = []
        cols = [str(k).lower() for k in keys]
        price = len(PRICE & set(cols)) >= 1 and any(k in cols for k in ("symbol", "pair", "instrument", "ticker"))
        rows.append((p, len(data), len(lines), ",".join(cols[:6]), price, 0)); continue
    cols = [c.strip() for c in lines[0].split(",")]
    low = {c.lower() for c in cols}
    price = len(PRICE & low) >= 2
    tick = sum(1 for c in cols[1:] if TICK.match(c))
    rows.append((p, len(data), len(lines) - 1, ",".join(cols[:6])[:70], price, tick))

flag = [r for r in rows if (r[4] or r[5] >= 3) and r[2] >= 50]
print(f"rev {REV}: {len(paths)} tracked data files; {len(flag)} carry >=50 rows with price columns or >=3 ticker-coded columns")
by = {}
for r in flag:
    top = "/".join(r[0].split("/")[:2]); by.setdefault(top, [0, 0]); by[top][0] += 1; by[top][1] += r[1]
for k, (n, b) in sorted(by.items(), key=lambda kv: -kv[1][1]):
    print(f"  {k:55s} files {n:4d}  bytes {b:>11,d}")
print("\nFLAGGED (path | bytes | rows | price | ticker cols | header)")
for r in sorted(flag):
    print(f"{r[0]} | {r[1]} | {r[2]} | {r[4]} | {r[5]} | {r[3]}")
