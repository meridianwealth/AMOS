"""Does sys.addaudithook see the REAL readers of the stores in question?
READ-ONLY against the repo: every write in this probe goes to the scratch
directory this file lives in."""
import os, sys, pathlib, json, csv

HERE = pathlib.Path(__file__).parent
REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(REPO))
sys.dont_write_bytecode = True

# import the real modules BEFORE the hook so import-time opens are not counted
from adaptive_apex.prospecting.creation_universe_sync import load_targeting_rows
from adaptive_apex.research import creation_feedback as cf
from adaptive_apex.research import hunt_allocation as ha
from adaptive_apex.health.monitors import MonitorContext
import yaml

EVENTS = []
REPO_S = str(REPO).lower()


def first_party_stack():
    out = []
    f = sys._getframe(2)
    while f is not None:
        fn = f.f_code.co_filename
        if fn.lower().startswith(REPO_S) or fn.lower().startswith(str(HERE).lower()):
            out.append(f"{pathlib.Path(fn).name}:{f.f_code.co_qualname}")
        f = f.f_back
    return out


def hook(event, args):
    if event == "open":
        p = str(args[0])
        if REPO_S in p.lower() or str(HERE).lower() in p.lower():
            EVENTS.append((event, p.replace(str(REPO), "<repo>"), args[1], first_party_stack()))
    elif event.startswith("os.") or event.startswith("glob") or event.startswith("pathlib") \
            or event.startswith("shutil"):
        EVENTS.append((event, str(args)[:110].replace(str(REPO), "<repo>"), None, first_party_stack()))


sys.addaudithook(hook)


def step(label, fn):
    n0 = len(EVENTS)
    try:
        r = fn()
        note = type(r).__name__
    except Exception as exc:
        note = f"RAISED {type(exc).__name__}: {exc}"
    new = EVENTS[n0:]
    print(f"\n[{label}] -> {note}; audit events: {len(new)}")
    for e in new:
        print("    ", e[0], e[1], "mode=" + str(e[2]), "| first-party stack (inner->outer):", e[3][:4])


# 1 the creation loop's real reader of the targeting table
step("load_targeting_rows(targeting_table.json)",
     lambda: load_targeting_rows(str(REPO / "data" / "prospecting" / "targeting_table.json")))
# 2 creation_feedback._jsonl (pathlib exists + read_text) on a learning store
step("cf._jsonl(g3_resolutions.jsonl)",
     lambda: cf._jsonl(REPO / "data" / "forward" / "g3_resolutions.jsonl"))
# 3 hunt_allocation.read_plans
step("ha.read_plans(bg_hunt_allocation.jsonl)",
     lambda: ha.read_plans(REPO / "data" / "loop_state" / "bg_hunt_allocation.jsonl"))
# 4 the HEALTH monitor's real reader, without running __init__ (which loads baselines)
ctx = MonitorContext.__new__(MonitorContext)
ctx._cache = {}
ctx.root = str(REPO)
ctx.now = 0.0
step("MonitorContext.json(data/forward/regime_lag_dial.json)",
     lambda: ctx.json("data/forward/regime_lag_dial.json"))
step("MonitorContext.json again (cached)",
     lambda: ctx.json("data/forward/regime_lag_dial.json"))
step("MonitorContext.exists(research/spec_ensemble.py)  [what c28 does]",
     lambda: ctx.exists("adaptive_apex/research/spec_ensemble.py"))
step("MonitorContext.age_days(bg_tier_rerule.json)  [exists + getmtime]",
     lambda: ctx.age_days("data/loop_state/bg_tier_rerule.json"))
# 5 the judge-side dial read, exactly as loop_background._class_dial_measure does it
DIALS = REPO / "data" / "loop_state" / "bg_regime_dials.json"
step("DIALS.exists() then DIALS.read_text()  [loop_background.py:596-597]",
     lambda: json.loads(DIALS.read_text(encoding="utf-8")) if DIALS.exists() else {})
# 6 vendor cache pattern market_data uses: csv.DictReader(path.open())
cache = sorted((REPO / "data" / "cache").glob("*.csv"))[:1]
if cache:
    step(f"csv.DictReader({cache[0].name}.open())  [market_data.py:80 pattern]",
         lambda: len(list(csv.DictReader(cache[0].open(encoding="utf-8")))))
# 7 yaml config
step("yaml.safe_load(hunt_config.yaml.read_text())",
     lambda: yaml.safe_load((REPO / "config" / "hunt_config.yaml").read_text(encoding="utf-8")))
# 8 writes, scratch only
step("scratch Path.write_text", lambda: (HERE / "_w.json").write_text("{}", encoding="utf-8"))
step("scratch open('a')", lambda: (HERE / "_a.jsonl").open("a", encoding="utf-8").close())
# 9 the aux files the daemon never loads: does anything fire if load_aux is never called?
step("aux files: nothing called (the daemon's situation)", lambda: None)

kinds = {}
for e in EVENTS:
    kinds[e[0]] = kinds.get(e[0], 0) + 1
print("\nevent kinds seen:", kinds)
