"""F345 / CL-1562: the presentation list on the live ledger before (HEAD copy of governance_interval at
3c07cdeb, kept as .py.txt) and after the build: unsettled count, and which provisionals changed."""
import importlib.machinery, importlib.util, pathlib, sys
sys.path.insert(0, ".")
from adaptive_apex.health import governance_interval as NEW
p = pathlib.Path(__file__).with_name("_gi_head_3c07cdeb.py.txt")
spec = importlib.util.spec_from_loader("adaptive_apex.health.gi_old", importlib.machinery.SourceFileLoader("adaptive_apex.health.gi_old", str(p)))
OLD = importlib.util.module_from_spec(spec); sys.modules["adaptive_apex.health.gi_old"] = OLD; spec.loader.exec_module(OLD)
t = open("MILESTONE_LEDGER.md", encoding="utf-8").read()
def read(G):
    ps = G.ledger_provisionals(t)
    return {q.id: G.confirmed_in_ledger(t, q) for q in ps}
o, n = read(OLD), read(NEW)
print("ledger provisionals: old", len(o), "new", len(n))
print("unsettled: old", sum(not v for v in o.values()), "new", sum(not v for v in n.values()))
print("newly settled:", sorted((k for k in n if n[k] and not o.get(k)), key=lambda s: int(s[4:])))
print("newly UNsettled:", sorted((k for k in o if o[k] and not n.get(k)), key=lambda s: int(s[4:])))
