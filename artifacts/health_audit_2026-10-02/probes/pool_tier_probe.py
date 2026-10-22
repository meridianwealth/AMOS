"""Read-only census of what spawn() froze on the KC4 pool: tier and origin
reference per spawned strategy, against the shape it was spawned from."""
import json, pathlib, re, collections
REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
pool = REPO / "data" / "trials" / "kc4_pool.jsonl"
by = collections.Counter()
faber_by_shape = collections.Counter()
sample = {}
keys = collections.Counter()
events = collections.Counter()
with pool.open(encoding="utf-8") as fh:
    for line in fh:
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        events[str(r.get("event"))[:12]] += 1
        b = str(r.get("basis") or "")
        if not b.startswith("spawned from shape"):
            continue
        if not str(r.get("event", "")).startswith("REGISTERED"):
            continue
        for k in r:
            keys[k] += 1
        m = re.match(r"spawned from shape '([^']+)'", b)
        shape = m.group(1) if m else "?"
        tier = re.search(r"; tier (\w+)", b)
        tier = tier.group(1) if tier else "?"
        bg = str(r.get("trial_id", "")).startswith("S-BG-")
        by[("S-BG" if bg else "other", shape, r.get("family"), tier)] += 1
        if bg and "Faber (2007)" in b:
            faber_by_shape[(shape, r.get("family"))] += 1
            sample.setdefault(shape, (r.get("trial_id"), b[:330]))
print("event kinds:", dict(events))
print("fields on a spawn registration row:", sorted(keys))
print("\nspawn registrations by (runner, shape, family frozen on the trial, tier in basis):")
for k, v in sorted(by.items(), key=lambda kv: -kv[1]):
    print("  ", v, k)
print("\nS-BG spawns whose origin reference is the FABER hypothesis, by (shape, family):")
for k, v in sorted(faber_by_shape.items(), key=lambda kv: -kv[1]):
    print("  ", v, k)
for s, (tid, b) in sample.items():
    print("\n sample", s, tid, "\n   ", b)
tiers = collections.Counter(k[3] for k in by.elements() if k[0] == "S-BG")
print("\nDISTINCT tier values frozen on S-BG spawns:", dict(tiers))
