"""Cardinality of persisted fields on judged rows (bg_failures + bg_passes).
Read-only. What a 'cardinality 1' rule computed from STORES would see."""
import json, pathlib, collections
REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
rows = []
for name in ("bg_failures.jsonl", "bg_passes.jsonl"):
    p = REPO / "data" / "loop_state" / name
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
print("judged rows:", len(rows))
doors = collections.defaultdict(collections.Counter)
lagvals = collections.Counter()
for r in rows:
    for d, s in (r.get("g1_doors") or {}).items():
        doors[d][s] += 1
    for rec in (r.get("g1_door_values") or []):
        if isinstance(rec, dict) and rec.get("name") == "regime_lag":
            lagvals[rec.get("value")] += 1
for d, c in doors.items():
    print(f"  door {d}: {dict(c)}  -> distinct states {len(c)}")
print("regime_lag door 'value' distribution (rows carrying door values):", dict(lagvals.most_common(5)))
keys = collections.Counter()
for r in rows:
    keys.update(r.keys())
print("judged-row keys:", sorted(keys))
print("rows carrying a 'pbo' key:", sum(1 for r in rows if any('pbo' in k.lower() for k in r)))
eff = collections.Counter(r.get("effective_trials") for r in rows)
print("effective_trials distribution:", dict(eff.most_common(6)))
fade = collections.Counter(str((r.get("family_fade") or {}).get("whole_family_fade")) for r in rows if "family_fade" in r)
print("family_fade.whole_family_fade on judged rows:", dict(fade))
fwd = collections.Counter(bool((r.get("regime_weights_forward") or {}).get("weights")) for r in rows if "regime_weights_forward" in r)
print("regime_weights_forward has weights:", dict(fwd))
