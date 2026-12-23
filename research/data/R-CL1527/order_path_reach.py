# R-CL1527 step 1 (session A13, 2026-12-23): the adaptive_apex import closure of the two unarmed roots,
# intersected with the live static census (data/health/reach.json). Read-only. Run from the repo root.
import ast, json, os, sys, collections
LIVE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
def mods(path):
    try: t = ast.parse(open(path, encoding="utf-8").read())
    except Exception: return set()
    out = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Import): out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            out.add(n.module); out |= {f"{n.module}.{a.name}" for a in n.names}
    return {m for m in out if m.startswith("adaptive_apex")}
def file_of(m):
    p = m.replace(".", "/")
    for c in (p + ".py", p + "/__init__.py"):
        if os.path.exists(c): return c
def closure(script):
    seen, todo = set(), [script]
    while todo:
        f = todo.pop()
        for m in mods(f):
            g = file_of(m)
            if g and g not in seen: seen.add(g); todo.append(g)
    return seen
d = json.load(open(os.path.join(LIVE, "data/health/reach.json")))
unreached = set(d["unreached"]); uncalled = collections.Counter(u.split("::")[0] for u in d["uncalled"])
print("census run_on", d["run_on"], "unreached", len(unreached), "uncalled", sum(uncalled.values()))
allc = set()
for root, s in (("executor", "scripts/loop_executor.py"), ("bar_loop", "scripts/loop_bars.py")):
    c = {x.replace("\\", "/") for x in closure(s)}; allc |= c
    ur = sorted(c & unreached); uc = {f: uncalled[f] for f in c if uncalled[f]}
    print(f"{root}: closure {len(c)} modules; statically UNREACHED in it {len(ur)}; with uncalled functions {len(uc)} ({sum(uc.values())} functions)")
    for f in ur: print("   unreached:", f)
    for f, k in sorted(uc.items(), key=lambda x: -x[1])[:12]: print(f"   uncalled {k}: {f}")
rr = collections.Counter()
for l in open(os.path.join(LIVE, "data/health/runtime_reach.jsonl"), encoding="utf-8"):
    try: r = json.loads(l)
    except Exception: continue
    rr[r.get("root")] += 1
print("runtime store rows by root:", dict(rr))
