"""Compare blind labeller TSVs (argv[1:]) with A9's labels."""
import sys, collections
ref = {}
for line in open("research/cl946/cl1223_settling_labels.tsv", encoding="utf-8"):
    if line.startswith("#") or line.startswith("idx"):
        continue
    p = line.rstrip("\n").split("\t")
    if len(p) >= 4:
        ref[p[0]] = p[3]
runs = []
for f in sys.argv[1:]:
    d = {}
    for line in open(f, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 3 and p[0].isdigit():
            d[p[0]] = p[2].strip()
    runs.append(d)
def res(l):  # residual stated at all?
    return l in ("RC", "RU")
for i, d in enumerate(runs):
    agree = sum(d.get(k) == v for k, v in ref.items())
    cm = collections.Counter((v, d.get(k)) for k, v in ref.items())
    ru_ref = [k for k, v in ref.items() if v == "RU"]
    resid_ref = [k for k, v in ref.items() if res(v)]
    print(f"run{i+1}: n {len(d)} exact {agree}/{len(ref)}")
    print("  RU recall", sum(d.get(k) in ("RU", "A") for k in ru_ref), "/", len(ru_ref),
          " residual(RC|RU) recall as non-N", sum(d.get(k) != "N" for k in resid_ref), "/", len(resid_ref))
    print("  N read as non-N", sum(d.get(k) != "N" for k, v in ref.items() if v == "N"))
    print("  confusion (ref,run):", dict(cm))
if len(runs) == 2:
    a, b = runs
    print("inter-run exact", sum(a.get(k) == b.get(k) for k in ref), "/", len(ref))
