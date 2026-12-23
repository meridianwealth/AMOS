"""CL-1523: the presentation list's provisionals on the LIVE ledger and build order, read by the shipped module
(HEAD cc2fb968, a copy loaded from research/cl1523/_gi_head_cc2fb968.py) and by this build. Read-only."""
import importlib.util, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from adaptive_apex.health import governance_interval as NEW
from adaptive_apex.alerts.rulings import DEFAULT_VAULT
spec = importlib.util.spec_from_file_location("adaptive_apex.health._gi_head", ROOT / "research/cl1523/_gi_head_cc2fb968.py")
OLD = importlib.util.module_from_spec(spec); OLD.__package__ = "adaptive_apex.health"; sys.modules[spec.name] = OLD; spec.loader.exec_module(OLD)
led = Path(sys.argv[1]).read_bytes().decode("utf-8", "replace")
bo_p = Path(DEFAULT_VAULT) / NEW.BUILD_ORDER_REL
bo = bo_p.read_bytes().decode("utf-8", "replace") if bo_p.exists() else ""
res = {}
for name, M in (("shipped", OLD), ("built", NEW)):
    t0 = time.perf_counter()
    a = M.assess("2026-12-23", build_order_text=bo, ledger_text=led, queue_items=[], tickets=[])
    res[name] = {r["id"]: r for r in a["rows"]}
    print(f"{name}: {len(a['rows'])} provisionals, {len(a['waiting'])} waiting, {time.perf_counter()-t0:.2f}s")
o, n = res["shipped"], res["built"]
added = sorted(set(n) - set(o), key=lambda x: int(x.split('-')[1]) if x.startswith('ADD') else 0)
print(f"newly listed: {len(added)}; of them waiting {sum(not n[i]['settled'] for i in added)}, settled {sum(n[i]['settled'] for i in added)}")
moved = [i for i in o if i in n and o[i]['settled'] != n[i]['settled']]
print(f"already listed whose settled state moved: {len(moved)}: " + ", ".join(f"{i} {o[i]['settled']}->{n[i]['settled']}" for i in moved))
print("dropped:", sorted(set(o) - set(n)) or "none")
for i in added:
    print(f"  {i} {'settled' if n[i]['settled'] else 'WAITING'} | {n[i]['text'][:150]}")
