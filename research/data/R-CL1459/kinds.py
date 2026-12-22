"""Bucket screen_nonN.tsv by the kind its quote names (CL-1459 slices). Read-only; prints."""
import re, collections
K = [("release", r"release|adopt"),
     ("hussain", r"Hussain|his act|his yes|his ruling|asked|unruled|UNRULED|not ruled|NOT ruled|ruling|R-CL\d+-\d+|amos-assistant|operator"),
     ("fold", r"retire at the fold|carry stays|carries retire")]
c = collections.Counter(); out = collections.defaultdict(list)
for line in open("research/data/R-CL1459/screen_nonN.tsv", encoding="utf-8"):
    if line.startswith("#"):
        continue
    rid, lab, b, q = line.rstrip("\n").split("\t", 3)
    k = next((n for n, p in K if re.search(p, q)), "other")
    c[(lab, k)] += 1
    out[(lab, k)].append(rid)
for k in sorted(c):
    print(k, c[k], " ".join(out[k]) if k[0] in ("RU", "A") else "")
