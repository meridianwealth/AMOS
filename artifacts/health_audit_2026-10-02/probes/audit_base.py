import time, tempfile, pathlib, shutil
d = tempfile.mkdtemp(); p = pathlib.Path(d) / "a.jsonl"; p.write_text("{}")
N = 20000
t0 = time.perf_counter()
for _ in range(N):
    with open(p, "rb") as f: pass
t1 = time.perf_counter()
print("no-hook open+close us/op: %.2f" % ((t1 - t0) / N * 1e6))
shutil.rmtree(d, ignore_errors=True)
