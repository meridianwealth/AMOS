import sys, time
mon = sys.monitoring
def f(x): return x + 1
def g(x): return f(x) * 2
class K:
    def via_getattr(self, x): return x
REG = {"g": g}
def lazy():
    import json  # lazy import inside a function
    return json.dumps({})
def workload(n):
    s = 0
    for i in range(n):
        s += g(i)
    return s
def bench(label, n=2_000_000):
    t0 = time.perf_counter(); workload(n); t1 = time.perf_counter()
    print("%-34s %.3f s" % (label, t1 - t0)); return t1 - t0
base = min(bench("baseline") for _ in range(3))
seen = set()
def on_start(code, off):
    seen.add((code.co_filename, code.co_qualname, code.co_firstlineno))
    return mon.DISABLE
TOOL = mon.PROFILER_ID
mon.use_tool_id(TOOL, "reach")
mon.register_callback(TOOL, mon.events.PY_START, on_start)
mon.set_events(TOOL, mon.events.PY_START)
a = min(bench("PY_START + DISABLE (first-seen)") for _ in range(3))
REG["g"](1); getattr(K(), "via_" + "getattr")(1); lazy()
snap = list(seen); mine = sorted([q for fn, q, _ in snap if fn == __file__])
print("seen in this file:", mine)
print("overhead PY_START+DISABLE: %+.1f%%" % ((a / base - 1) * 100))
# edge capture: caller->callee on PY_START without DISABLE (every call)
edges = set()
def on_start_edges(code, off):
    fr = sys._getframe(1).f_back
    edges.add((fr.f_code.co_qualname if fr else None, code.co_qualname))
mon.register_callback(TOOL, mon.events.PY_START, on_start_edges)
mon.restart_events()
b = min(bench("PY_START every call + caller edge") for _ in range(3))
print("overhead every-call edge capture: %+.1f%%" % ((b / base - 1) * 100), "| sample edges:", sorted(e for e in edges if e[1] in ("f", "g")))
mon.set_events(TOOL, 0); mon.free_tool_id(TOOL)
