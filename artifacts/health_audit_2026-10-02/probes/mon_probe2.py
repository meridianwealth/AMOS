import sys, time
mon = sys.monitoring
def a(x): return x
def b(x): return x
REG = {"a": a, "b": b}
def dispatch(k, x): return REG[k](x)       # one call site, two targets
def workload(n):
    s = 0
    for i in range(n): s += dispatch("a", i)
    return s
def bench(n=2_000_000):
    t0 = time.perf_counter(); workload(n); return time.perf_counter() - t0
base = min(bench() for _ in range(3))
TOOL = mon.PROFILER_ID; mon.use_tool_id(TOOL, "edges")
site_edges = set()
def on_call(code, off, callee, arg0):
    site_edges.add((code.co_qualname, getattr(callee, "__qualname__", repr(callee))))
    return mon.DISABLE
mon.register_callback(TOOL, mon.events.CALL, on_call)
mon.set_events(TOOL, mon.events.CALL)
dispatch("a", 1); dispatch("b", 1)          # second target arrives after the site was disabled
t = min(bench() for _ in range(3))
print("CALL+DISABLE overhead: %+.1f%%" % ((t / base - 1) * 100))
print("edges from dispatch:", sorted(e for e in list(site_edges) if e[0] == "dispatch"))
mon.set_events(TOOL, 0)
# witness-caller on first PY_START of each callee
wit = {}
def on_start(code, off):
    fr = sys._getframe(1)
    wit[code.co_qualname] = fr.f_code.co_qualname
    return mon.DISABLE
mon.register_callback(TOOL, mon.events.PY_START, on_start)
mon.set_events(TOOL, mon.events.PY_START); mon.restart_events()
dispatch("a", 1); dispatch("b", 1)
t = min(bench() for _ in range(3))
print("PY_START+DISABLE+witness-caller overhead: %+.1f%%" % ((t / base - 1) * 100), {k: v for k, v in dict(wit).items() if k in ("a", "b", "dispatch")})
