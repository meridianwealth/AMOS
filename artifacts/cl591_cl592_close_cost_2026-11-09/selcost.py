import json, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, ".")
from adaptive_apex.governance import gate_closure as GC, release_gates as RG
REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
pairs = [("F140", "1535185e", "4f17c77d"), ("F04#2", "a7c5b7ef", "42cb5bba"), ("F89#3", "294aa4ab", "97a8c3f1"),
         ("F102", "694423ee", "73dd934b"), ("F103", "694423ee", "decf8787"), ("F89#6", "1bfefe2c", "97a8c3f1"),
         ("F04#7", "1bfefe2c", "42cb5bba"), ("F142", "b2c1a7e3", "294aa4ab")]
out = {}
for name, h, b in pairs:
    t0 = time.time()
    root = GC.tree_at(h, REPO, into=Path(sys.argv[1]) / "trees")
    ch = subprocess.run(["git", "diff", "--name-only", b, h], cwd=REPO, capture_output=True, text=True).stdout.split()
    GC.SELECTION = "legacy"; leg = RG.select(ch, RG.gate_index(root))
    GC.SELECTION = "imports"; idx = GC.gate_indices(root)
    new = RG.select(ch, idx["imports"]); wide = RG.select(ch, idx["wide"])
    lg, ng, wg = set(leg["gates"]), set(new["gates"]), set(wide["gates"])
    out[name] = {"changed": len(ch), "legacy": len(lg), "imports": len(ng), "wide": len(wg), "of": len(idx["imports"]),
                 "legacy_not_in_imports": sorted(lg - ng), "f12": "scripts/mc_f12_station.py" in ng,
                 "f102": "scripts/mc_f102_averaged_trading.py" in ng, "s": round(time.time() - t0, 1)}
    print(name, {k: v for k, v in out[name].items() if k != "legacy_not_in_imports"}, len(out[name]["legacy_not_in_imports"]), flush=True)
json.dump(out, open(Path(sys.argv[1]) / "selcost.json", "w"), indent=1)
