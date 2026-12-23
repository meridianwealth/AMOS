# R-CL1528 step 1 (session A13, 2026-12-23): hunt and paper activity on the 21 crypto names Kraken stopped
# listing (addendum 1680), read-only over the live stores. Run with the live tree as cwd.
import json, os, re, collections
NAMES = "ACX AI3 CKB CLV EOS ESX HOUSE IOTA KEY KIN KOBAN KP3R NTRN OMNI SIDEKICK SLAY THETA U2U VELODROME XION YALA".split()
pat = re.compile(r'"(?:instrument|symbol|asset|base|cell)"\s*:\s*"(' + "|".join(NAMES) + r')-[A-Z]+\.CC')
pairs = json.load(open("data/cache/kraken_asset_pairs.json", encoding="utf-8"))
blob = json.dumps(pairs)
print("kraken_asset_pairs.json mtime", __import__("datetime").datetime.fromtimestamp(os.path.getmtime("data/cache/kraken_asset_pairs.json")).isoformat(timespec="minutes"))
print("names still absent from the cached AssetPairs:", sum(1 for n in NAMES if f'"{n}' not in blob and f'"X{n}' not in blob), "of", len(NAMES))
for f in ("data/loop_state/bg_progress.jsonl", "data/loop_state/bg_passes.jsonl", "data/tester/registry.jsonl", "data/loop_state/bg_parked.jsonl"):
    if not os.path.exists(f): print(f, "absent"); continue
    byday = collections.Counter(); names = collections.Counter(); n = 0
    for line in open(f, encoding="utf-8", errors="replace"):
        n += 1; m = pat.search(line)
        if not m: continue
        d = re.search(r'"(?:t|at|ts|run_on|recorded_on|date)"\s*:\s*"(\d{4}-\d{2}-\d{2})', line)
        day = d.group(1) if d else "?"
        if day == "?": byday["undated"] += 1
        elif day >= "2026-12-10": byday[day] += 1; names[m.group(1)] += 1
    u = byday.pop("undated", 0)
    print(f, n, "rows; dated rows on the 21 since 2026-12-10:", sum(byday.values()), "(undated rows on the 21, any day:", u, ")", dict(sorted(byday.items())[-6:]), dict(names.most_common(8)))
