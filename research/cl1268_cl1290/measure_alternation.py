# usage: py -3.14 -I <this> <live repo root> <code tree root>   (read only; R-CL1268-CL1290 section 2)
import json, sys, pathlib, collections
sys.path.insert(0, sys.argv[2])
from adaptive_apex.data_vendors import split_records as sr
root = pathlib.Path(sys.argv[1]) / "data" / "cache"
cls = collections.Counter(); alt = collections.defaultdict(list)
for led in sorted((root / "vintages").glob("*_daily.jsonl")):
    fields, sym = [], None
    for line in led.read_text(encoding="utf-8", errors="replace").splitlines():
        try: r = json.loads(line)
        except ValueError: continue
        fields.append((r.get("observed_at") or "", r.get("field")))
    base = led.name[:-len("_daily.jsonl")]
    suf = base.rsplit("_", 1)[-1]
    s = base.rsplit("_", 1)[0] + "." + suf
    if s.upper().endswith(".US") or sr.applies_to(s): continue
    cls[suf] += 1
    fs = [f for _, f in fields if f]
    flips = sum(1 for a, b in zip(fs, fs[1:]) if a != b)
    last48 = [f for t, f in fields if t >= "2026-12-08T12"]
    if flips: alt[suf].append((s, flips, sorted(set(last48))))
print("non-corporate-action daily ledgers by class:", dict(cls))
for k, v in alt.items():
    print(k, len(v), "alternating ever;", [x for x in v if len(x[2]) > 1][:10])
