"""R-CL807 M3: static census of modules that name the series cache directory and read files under it
without the cache door. Approximate (a substring census over-reads; R-CL61 section 9 names that).

Per file under adaptive_apex/, scripts/, tools/: does it name data/cache (either slash) or CACHE_DIR;
does it call a door entry (get_bars, get_daily, read_pair, read_cached_series, resolve_cache_read,
served_sidecar, _read_cached); does it read text/CSV itself (read_csv, read_text, open(, read_shared_text,
csv.reader, DictReader, json.load). Usage: py -3.14 m3_reader_census.py <tree>
"""
import re, sys
from pathlib import Path
tree = Path(sys.argv[1])
NAME = re.compile(r"data[/\\]+cache|CACHE_DIR|cache_dir")
DOOR = re.compile(r"\b(get_bars|get_daily|read_pair|resolve_cache_read|served_sidecar|_read_cached|trusted_reading)\b")
RAW = re.compile(r"\b(read_csv|read_text|read_shared_text|DictReader|csv\.reader|json\.load|open\()")
SIDE = re.compile(r"provenance\.json|read_sidecar|load_provenance")
rows = []
for top in ("adaptive_apex", "scripts", "tools"):
    for p in sorted((tree / top).rglob("*.py")):
        t = p.read_text(encoding="utf-8", errors="replace")
        if not NAME.search(t):
            continue
        rows.append((p.relative_to(tree).as_posix(), bool(DOOR.search(t)), bool(RAW.search(t)), bool(SIDE.search(t))))
raw_nodoor = [r for r in rows if r[2] and not r[1]]
raw_both = [r for r in rows if r[2] and r[1]]
print(f"name the cache: {len(rows)}; raw read, no door call: {len(raw_nodoor)}; raw read AND door: {len(raw_both)}")
print("RAW, NO DOOR (side = also names the sidecar):")
for r in raw_nodoor: print("  ", r[0], "side" if r[3] else "")
