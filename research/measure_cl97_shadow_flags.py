"""CL-97 / R-CL97-1 measurement (F18, session A2, 2026-12-02): every bar the
data gate's WATCH-ONLY neighbour rule (sub-ruling 6, config/outlier_policy.yaml)
flags on the live cache, re-derived bar by bar, with its shape (how much of the
jump the next bar undoes) and, at 1d, the instrument's own 1h file on that day
(last 1h close over the previous day's last 1h close) as a second reading.
Read-only; reads data/loop_state/bg_data_gate.json and data/cache under ROOT.
Usage: py -3.14 research/measure_cl97_shadow_flags.py <live root> <interval> [--dump]"""
import csv, json, math, os, sys, collections
sys.path.insert(0, os.getcwd())
from adaptive_apex.research.outlier_policy import load_policy, scan_with_policy

root, iv = sys.argv[1], sys.argv[2]
out = sys.argv[3] if len(sys.argv) > 3 else None
cache = os.path.join(root, "data", "cache")
pol = load_policy(".")
gate = json.load(open(os.path.join(root, "data", "loop_state", "bg_data_gate.json"), encoding="utf-8"))["records"]
suffix = {"1d": "daily"}.get(iv, iv)


def read(path):
    rows = []
    try:
        with open(path, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try:
                    rows.append((r["date"], float(r["value"])))
                except Exception:
                    pass
    except FileNotFoundError:
        return None
    return rows


def intraday_day_return(sym_stem, day, prev_day):
    """last 1h close on `day` over last 1h close on `prev_day` (log)."""
    rows = read(os.path.join(cache, f"{sym_stem}_1h.csv"))
    if not rows:
        return None
    last = {}
    for d, v in rows:
        last[d[:10]] = v
    if day in last and prev_day in last and last[day] > 0 and last[prev_day] > 0:
        return math.log(last[day] / last[prev_day])
    return None


found = []
for key, r in gate.items():
    parts = key.split("@")
    if len(parts) < 2 or parts[1] != iv:
        continue
    bp = [f for f in (r.get("decision") or {}).get("findings", []) if f.get("check") == "bad_print"]
    if not bp or not str(bp[0].get("measured", "0")).split()[0].isdigit() or int(str(bp[0]["measured"]).split()[0]) == 0:
        continue
    sym = parts[0]
    stem = sym.replace("/", "-").replace(".", "_")
    rows = read(os.path.join(cache, f"{stem}_{suffix}.csv"))
    if not rows:
        found.append({"key": key, "missing_file": True})
        continue
    px = [v for _, v in rows]
    scan = scan_with_policy(px, pol)
    for e in scan.exclusions:
        i = e.index
        d = rows[i][0]
        rec = {"key": key, "i": i, "n": len(px), "date": d, "rule": e.rule,
               "stat": e.statistic, "p_prev": px[i - 1] if i else None,
               "p": px[i], "p_next": px[i + 1] if i + 1 < len(px) else None}
        if i and i + 1 < len(px) and px[i - 1] > 0 and px[i] > 0 and px[i + 1] > 0:
            up = math.log(px[i] / px[i - 1]); back = math.log(px[i + 1] / px[i])
            rec["jump"] = up; rec["back"] = back
            rec["revert_share"] = (-back / up) if up else None
            if iv == "1d":
                rec["intraday"] = intraday_day_return(stem, d[:10], rows[i - 1][0][:10])
        found.append(rec)
by_date = collections.Counter(f["date"][:10] for f in found if "date" in f)
for f in found:
    if "date" in f:
        f["same_day_flags"] = by_date[f["date"][:10]]
print("flags", sum(1 for f in found if "date" in f), "series", len({f["key"] for f in found}))
shape = collections.Counter()
for f in found:
    rs = f.get("revert_share")
    if rs is None:
        shape["edge/nonpositive"] += 1
    elif rs > 0.8:
        shape["spike_reverts>80%"] += 1
    elif rs > 0.3:
        shape["partial_revert"] += 1
    else:
        shape["persists"] += 1
print("shape", dict(shape))
corr = collections.Counter()
for f in found:
    j, x = f.get("jump"), f.get("intraday")
    if j is None:
        continue
    if x is None:
        corr["no_intraday"] += 1
    elif abs(x) >= 0.5 * abs(j) and x * j > 0:
        corr["intraday_agrees"] += 1
    else:
        corr["intraday_disagrees"] += 1
print("intraday corroboration", dict(corr))
if out == "--dump":        # one JSON row per flag to stdout; this script writes no file
    for f in found:
        print(json.dumps(f, default=str))
