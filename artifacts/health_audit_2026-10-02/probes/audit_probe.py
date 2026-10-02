import sys, os, json, time, pathlib, sqlite3, tempfile, shutil
events = []
def hook(ev, args):
    if ev == "open":
        events.append((ev, str(args[0]), args[1], args[2]))
    elif ev in ("os.rename", "os.remove", "sqlite3.connect", "os.listdir", "os.scandir"):
        events.append((ev,) + tuple(str(a) for a in args[:2]))
d = tempfile.mkdtemp()
sys.addaudithook(hook)
p = pathlib.Path(d) / "a.jsonl"
with open(p, "a", encoding="utf-8") as f: f.write("{}\n")          # builtin open, append
p.read_text()                                                      # pathlib read
(pathlib.Path(d) / "b.json").write_text("{}")                      # pathlib write
tmp = pathlib.Path(d) / "c.tmp"; tmp.write_text("x"); os.replace(tmp, pathlib.Path(d) / "c.json")  # atomic replace
fd = os.open(str(p), os.O_RDONLY); os.close(fd)                    # os.open
con = sqlite3.connect(os.path.join(d, "x.db")); con.execute("create table t(a)"); con.commit(); con.close()
os.path.exists(str(p)); os.stat(str(p))                             # stat: expect no event
for e in events:
    if d in " ".join(map(str, e)): print(tuple(str(x).replace(d, "<D>") for x in e))
# overhead: open/close loop with hook already installed vs. subprocess baseline is not possible (hooks permanent) -> time per event
N = 20000
t0 = time.perf_counter()
for _ in range(N):
    with open(p, "rb") as f: pass
t1 = time.perf_counter()
print("with-hook open+close us/op: %.2f" % ((t1 - t0) / N * 1e6), "events recorded:", len(events))
shutil.rmtree(d, ignore_errors=True)
