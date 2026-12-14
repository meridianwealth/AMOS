"""CL-1452 E2E: a real atomic writer (<name>.<pid>.tmp then os.replace, the durable_replace shape) runs in a
thread while the estate copy walks the stores. HEAD's behaviour is plain copytree (no vanish handling);
FIXED is benchmark.make_estate_copy. Counts copies that die. Seeded: R24 = 1452."""
import os, random, shutil, sys, tempfile, threading, time
sys.path.insert(0, os.getcwd())
from adaptive_apex.health import benchmark as bm
R24 = 1452
def fixture(root, rnd):
    for i in range(300):
        d = os.path.join(root, "data", "s%02d" % (i % 30)); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "f%04d.json" % i), "w").write("x" * rnd.randint(10, 4000))
    os.makedirs(os.path.join(root, "adaptive_apex"), exist_ok=True)
    open(os.path.join(root, "adaptive_apex", "x.py"), "w").write("X=1\n")
def writer(root, stop, rnd):
    n = 0
    while not stop.is_set():
        d = os.path.join(root, "data", "s%02d" % rnd.randrange(30)); t = os.path.join(d, "hb.json.%d.tmp" % os.getpid())
        try:
            open(t, "w").write("y" * 2000); os.replace(t, os.path.join(d, "hb.json")); n += 1
        except OSError:
            pass
    stop.n = n
def trial(mode, seed):
    rnd = random.Random(seed); tmp = tempfile.mkdtemp(prefix="cl1452-")
    try:
        root = os.path.join(tmp, "live"); fixture(root, rnd); dest = os.path.join(tmp, "copy")
        stop = threading.Event(); th = threading.Thread(target=writer, args=(root, stop, rnd)); th.start()
        try:
            if mode == "head":
                shutil.copytree(os.path.join(root, "data"), dest, ignore=bm._ignore)
            else:
                bm.make_estate_copy(root, dest)
            return "ok"
        except shutil.Error as e:
            return "DIED"
        finally:
            stop.set(); th.join()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
for base in (R24, R24 + 7919):
    for mode in ("head", "fixed"):
        res = [trial(mode, base + k) for k in range(10)]
        print("seed %d %-5s died %d/10" % (base, mode, res.count("DIED")))
