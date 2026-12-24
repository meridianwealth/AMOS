import sys, json
sys.path.insert(0, r"C:/dev/AdaptiveApex/wt-A9"); sys.path.insert(0, r"C:/dev/AdaptiveApex/wt-A9/scripts")
import mc_cl472_store_name_resolution as G
LIVE = r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
pre = G.pre_fold()
S = G.SHIPPED
stores = S.discover_stores(LIVE)
dup = {b: r for b, r in stores.items() if len(r) > 1}
print("stores", sum(len(v) for v in stores.values()), "dup basenames", len(dup))
for loop, spec in S.LOOPS.items():
    files = S.closure_files(G.REPO, spec["entries"])
    on, _ = pre.stores_named_by(files, G.REPO, stores)
    nn, amb = S.stores_named_by(files, G.REPO, stores)
    lost = [(rel, sorted(set(by) - set(nn.get(rel, set())))) for rel, by in on.items() if set(by) - set(nn.get(rel, set()))]
    print(loop, "files", len(files), "ambiguous", amb, "lost", json.dumps(lost))
