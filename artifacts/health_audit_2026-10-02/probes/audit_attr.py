import sys, os, json, pathlib, tempfile, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__))
graph = set()
def hook(ev, args):
    if ev != "open": return
    path, mode, flags = args
    if not isinstance(path, (str, bytes, os.PathLike)): return   # fd re-opens pass an int
    f = sys._getframe(1)
    while f is not None and not os.path.abspath(f.f_code.co_filename).startswith(HERE):
        f = f.f_back                                              # skip stdlib frames (pathlib, json, ...)
    if f is None: return
    wr = (mode is not None and any(c in str(mode) for c in "wax+")) or (mode is None and flags & (os.O_WRONLY | os.O_RDWR))
    graph.add((f.f_code.co_qualname, os.path.basename(os.fspath(path)), "W" if wr else "R"))
sys.addaudithook(hook)
d = tempfile.mkdtemp()
def writer():
    with open(os.path.join(d, "ledger.jsonl"), "a") as fh: fh.write(json.dumps({"k": 1}) + "\n")
def consumer():
    return pathlib.Path(d, "ledger_v2.jsonl").read_text() if os.path.exists(os.path.join(d, "ledger_v2.jsonl")) else None
def monitor():
    return pathlib.Path(d, "ledger.jsonl").read_text()
def seed():
    pathlib.Path(d, "ledger_v2.jsonl").write_text("")
writer(); seed(); consumer(); monitor()
for row in sorted(graph): print(row)
N = 200000; t0 = time.perf_counter()
for _ in range(N): hook("os.listdir", (".",))
print("hook early-return cost ns/event: %.0f" % ((time.perf_counter() - t0) / N * 1e9))
shutil.rmtree(d, ignore_errors=True)
