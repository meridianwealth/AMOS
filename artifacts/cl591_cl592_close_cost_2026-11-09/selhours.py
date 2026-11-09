import json, subprocess, sys, collections
from pathlib import Path
sys.path.insert(0, ".")
from adaptive_apex.governance import gate_closure as GC, release_gates as RG
REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"); S = Path(sys.argv[1])
rows = [json.loads(l) for l in open(REPO / "data/governance/gate_verdicts.jsonl", encoding="utf-8")]
per = collections.defaultdict(list)
for r in rows:
    if r.get("verdict") in ("GREEN", "RED") and r.get("seconds"): per[r["gate"]].append(r["seconds"])
mean = {g: sum(v)/len(v) for g, v in per.items()}; med = sorted(mean.values())[len(mean)//2]
pairs = [("F140", "1535185e", "4f17c77d"), ("F04#2", "a7c5b7ef", "42cb5bba"), ("F89#3", "294aa4ab", "97a8c3f1"),
         ("F102", "694423ee", "73dd934b"), ("F103", "694423ee", "decf8787"), ("F89#6", "1bfefe2c", "97a8c3f1"),
         ("F04#7", "1bfefe2c", "42cb5bba"), ("F142", "b2c1a7e3", "294aa4ab")]
for name, h, b in pairs:
    root = GC.tree_at(h, REPO, into=S / "trees")
    ch = subprocess.run(["git", "diff", "--name-only", b, h], cwd=REPO, capture_output=True, text=True).stdout.split()
    GC.SELECTION = "legacy"; lg = set(RG.select(ch, RG.gate_index(root))["gates"])
    GC.SELECTION = "imports"; ng = set(RG.select(ch, GC.gate_indices(root)["imports"])["gates"])
    h_ = lambda s: round(sum(mean.get(g, med) for g in s) / 3600, 1)
    print(name, "legacy h", h_(lg), "imports h", h_(ng), "extra h", h_(ng - lg), "unmeasured extra", sum(1 for g in ng - lg if g not in mean), flush=True)
