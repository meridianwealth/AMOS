"""What does sys.monitoring PY_START + DISABLE actually deliver?
Pure probe: touches no repo file."""
import sys, time

mon = sys.monitoring
TOOL = 4
mon.use_tool_id(TOOL, "reach-probe")
seen = []
calls = {"n": 0}


def on_start(code, offset):
    calls["n"] += 1
    seen.append((code.co_qualname, code.co_filename.rsplit("\\", 1)[-1], code.co_firstlineno))
    return mon.DISABLE


mon.register_callback(TOOL, mon.events.PY_START, on_start)
mon.set_events(TOOL, mon.events.PY_START)

CONST = {"a": 1}                      # module-level constant: no function entry
TABLE = {}


def spawn_like(x, *, w_form="flat"):  # default parameter in the callee
    return w_form


def rule_a(s):
    return 1


def rule_b(s):
    return 2


TABLE.update({"a": rule_a, "b": rule_b})   # dict dispatch, like rs.SINGLE


class K:
    @property
    def p(self):
        return 1

    def m(self):
        return [i for i in range(3)]       # comprehension (inlined in 3.12+)


def gen():
    yield 1
    yield 2


for i in range(1000):
    spawn_like(i)                      # 1000 calls, w_form OMITTED every time
spawn_like(1, w_form="binary")         # a different value AFTER the first call
TABLE["a"](0)                          # only rule_a is ever dispatched
K().p
K().m()
list(gen())
(lambda: 0)()

mon.set_events(TOOL, 0)
print("callback invocations:", calls["n"])
for s in seen:
    print("  entered:", s)
names = [s[0] for s in seen]
print("spawn_like seen", names.count("spawn_like"), "time(s) for 1001 calls -> argument cardinality observable from the callback: NO (one observation, and the callback receives (code, offset) only)")
print("rule_b entered:", "rule_b" in names, "| rule_a entered:", "rule_a" in names)
print("module-level CONST / TABLE appear as entries:", any(n in ("CONST", "TABLE") for n in names))

# cost without DISABLE vs with, on a hot function
def hot(x):
    return x + 1


def bench(n=300000):
    t = time.perf_counter()
    for i in range(n):
        hot(i)
    return time.perf_counter() - t


base = bench()
cnt = {"n": 0}


def cb_keep(code, offset):
    cnt["n"] += 1


mon.register_callback(TOOL, mon.events.PY_START, cb_keep)
mon.set_events(TOOL, mon.events.PY_START)
keep = bench()
mon.set_events(TOOL, 0)
mon.register_callback(TOOL, mon.events.PY_START, on_start)
mon.restart_events()
mon.set_events(TOOL, mon.events.PY_START)
dis = bench()
mon.set_events(TOOL, 0)
print(f"hot loop 300k calls: no monitoring {base:.3f}s | callback kept on every call {keep:.3f}s ({keep/base:.1f}x) | DISABLE after first {dis:.3f}s ({dis/base:.2f}x)")
mon.free_tool_id(TOOL)
