"""CL-1668 break test: the row's suggested fix, "compare founded_on minus departed
rows" in live_compare alone (no replay), run on the live map at HEAD."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
import tools.fold_clusters as FC
import scripts.mc_cl505_mechanism_reading as G

def frozen_history():
    # HEAD's derivation: formation or rewrite only, never a departure
    log = [l.strip() for l in G._git("log", "--reverse", "--format=%H", "HEAD", "--",
                                     "tools/fold_clusters.py").split("\n") if l.strip()]
    import ast
    state = {}
    for sha in log:
        try:
            tree = ast.parse(G._git("show", f"{sha}:tools/fold_clusters.py"))
        except Exception:
            continue
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Cluster"):
                continue
            kw = {k.arg: k.value for k in node.keywords}
            try:
                key = ast.literal_eval(kw["key"]); rows = tuple(ast.literal_eval(kw["rows"]))
                mech = " ".join(ast.literal_eval(kw["mechanism"]).split())
            except Exception:
                continue
            s = state.get(key)
            if s is None or s[1] != mech:
                state[key] = (rows, mech)
    return {k: v[0] for k, v in state.items()}

hist = frozen_history()
bad = {}
for c in FC.CLUSTERS:
    h = hist.get(c.key)
    if h is None:
        continue
    kept = tuple(r for r in h if r in c.rows)          # "minus departed rows"
    f = tuple(c.founded_on)
    if not f or kept[:len(f)] != f:
        bad[c.key] = [list(f), list(kept)]
print("obvious fix (minus departed, in live_compare only): mismatches", len(bad))
for k, v in sorted(bad.items()):
    print(" ", k, v)
