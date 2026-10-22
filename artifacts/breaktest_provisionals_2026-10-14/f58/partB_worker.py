import sys, os, time, json, random, subprocess, ctypes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import instr
S = os.path.dirname(os.path.abspath(__file__))
repo = os.path.join(S, "scratchrepo")
role, seed, dur, log = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
rng = random.Random(seed)
instr.install(log, role)
from adaptive_apex.governance import store_floor as SF, live_stores as LS
home = LS.home(repo)
floors = os.path.join(home, "floors.json")
end = time.time() + dur
k32 = ctypes.windll.kernel32
k32.CreateFileW.restype = ctypes.c_void_p
def excl_open(path):
    h = k32.CreateFileW(path, 0x80000000, 0, None, 3, 0x80, None)  # GENERIC_READ, share 0, OPEN_EXISTING
    return h if h not in (None, ctypes.c_void_p(-1).value) else None
notes = {}
n = 0
while time.time() < end:
    if role.startswith("guard"):
        loop = role.split(":")[1]
        v = SF.restart_guard(repo, loop)
        key = "ok" if v.ok and not v.note else ("refuse" if not v.ok else "note:" + v.note.split(":")[0])
        notes[key] = notes.get(key, 0) + 1
        time.sleep(rng.uniform(0, 0.05))
    elif role == "accept":
        rel = rng.choice([r for rs in LS.GUARDED.values() for r in rs])
        try:
            SF.Floors(repo).accept(rel, "breaktest", "2026-10-14"); notes["ok"] = notes.get("ok", 0) + 1
        except Exception as exc:
            notes[type(exc).__name__] = notes.get(type(exc).__name__, 0) + 1
        time.sleep(0.3)
    elif role == "writer":
        rel = rng.choice([r for rs in LS.GUARDED.values() for r in rs])
        with open(os.path.join(repo, rel), "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": n, "pad": "y" * rng.randint(50, 900)}) + "\n")
        time.sleep(rng.uniform(0, 0.02))
    elif role == "gitstatus":
        subprocess.run(["git", "-C", repo, "--no-optional-locks", "status", "--porcelain", "-uall", "--ignored"], capture_output=True)
    elif role == "avread":
        try:
            with open(floors, "rb") as fh:
                fh.read(); time.sleep(rng.uniform(0, 0.03))
        except OSError:
            pass
        time.sleep(rng.uniform(0, 0.01))
    elif role in ("avexcl", "avexcl_store"):
        tgt = floors if role == "avexcl" else os.path.join(repo, rng.choice(LS.GUARDED["creation"]))
        h = excl_open(tgt)
        if h:
            time.sleep(rng.uniform(0.05, 0.5)); k32.CloseHandle(ctypes.c_void_p(h))
            notes["held"] = notes.get("held", 0) + 1
        time.sleep(rng.uniform(0.5, 2.0))
    n += 1
print(json.dumps({"role": role, "iters": n, "notes": notes}))
