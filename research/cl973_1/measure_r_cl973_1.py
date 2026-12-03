"""R-CL973-1 step 1 measurements (session A3, 2026-12-03). Read-only: reads the live stores, writes only
its own .out.json beside it. Derived from data; every figure in the note's step 1 comes from here."""
import collections, csv, json, sys
from pathlib import Path

LIVE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
HERE = Path(__file__).resolve().parent
out = {"live_root": str(LIVE)}

def doc_extent(p):
    d = json.loads(p.read_text(encoding="utf-8"))
    rows = d.get("rows") if "rows" in d else d   # the frozen artifact is a bare date -> row map
    keys = sorted(rows)
    return {"path": str(p.relative_to(LIVE)) if p.is_relative_to(LIVE) else str(p), "rows": len(keys),
            "first": keys[0] if keys else None, "last": keys[-1] if keys else None,
            "definition": d.get("definition") if "rows" in d else "(bare map)", "fit_span_end": d.get("fit_span_end") if "rows" in d else None,
            "effective_from": d.get("effective_from") if "rows" in d else None}

out["panel_i1_live"] = doc_extent(LIVE / "data/loop_state/cross_asset_panel.json")
out["panel_i2_live"] = doc_extent(LIVE / "data/loop_state/cross_asset_panel_i2.json")
frozen = LIVE / "artifacts/cross_asset_panel.json"
if frozen.exists():
    out["panel_frozen_artifact"] = doc_extent(frozen)

# CROSS-2 calls on the record, by state and source
calls = collections.Counter(); first = {}; srcs = collections.Counter(); lastbar = {}
for line in (LIVE / "data/loop_state/cross_asset_regime_calls.jsonl").read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue
    try:
        r = json.loads(line)
    except ValueError:
        continue
    st = r.get("declared_regime"); bar = r.get("as_of_bar")
    if not st:
        continue
    ver = r.get("estimator_version") or "(none: pre-CROSS-2 row)"
    key = f"{ver}|{r.get('information_set') or '-'}|{r.get('phase') or '-'}"
    calls[(ver, st)] += 1; srcs[key] += 1
    lastbar[(ver, bar)] = st          # last row per bar wins, as score_recorded_calls reads it
    k = f"{ver}|{st}"
    if bar and (k not in first or str(bar) < first[k]):
        first[k] = str(bar)
out["cross_asset_calls"] = {"by_version_state": {f"{a}|{b}": v for (a, b), v in calls.items()}, "first_bar_by_state": first,
                       "by_definition_infoset_kind": {str(k): v for k, v in srcs.items()},
                            "distinct_bars_last_row_wins": {f"{a}|{b}": v for (a, b), v in collections.Counter((ver, st) for (ver, _), st in lastbar.items()).items()}}

# SPY daily cache depth (option c's input)
with open(LIVE / "data/cache/SPY_US_daily.csv", encoding="utf-8") as fh:
    dates = [row[0] for row in csv.reader(fh) if row and row[0][:1].isdigit()]
out["spy_daily_cache"] = {"rows": len(dates), "first": min(dates), "last": max(dates)}

# single-asset labeller's emitted vocabulary on the record (option c's output)
voc = collections.Counter(); insts = collections.Counter(); spy_first = None
p = LIVE / "data/loop_state/regime_loop_calls.jsonl"
for line in p.read_text(encoding="utf-8").splitlines():
    try:
        r = json.loads(line)
    except ValueError:
        continue
    voc[r.get("declared_regime")] += 1
    inst = str(r.get("instrument") or "")
    insts[inst] += 1
    if inst.startswith("SPY"):
        b = str(r.get("as_of_bar") or "")
        spy_first = b if spy_first is None or (b and b < spy_first) else spy_first
out["single_asset_calls"] = {"by_state": dict(voc), "instruments": len(insts), "spy_rows": sum(v for k, v in insts.items() if k.startswith("SPY")), "spy_first_bar": spy_first}

(HERE / "measure_r_cl973_1.out.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
print(json.dumps(out, indent=1, default=str))
