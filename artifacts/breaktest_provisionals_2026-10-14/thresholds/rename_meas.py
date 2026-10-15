"""Measure folder-rename refusals under real holders and sweep retry budgets.
usage: rename_meas.py COND N SIZE_MB [budgets...]
COND in none, read, walk, gitstatus, hashobj, grep."""
import json, os, random, shutil, subprocess, sys, time

REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, REPO)
from adaptive_apex.runtime.durable_replace import is_sharing_refusal
from adaptive_apex.governance.gate_report import FOLDER_RENAME_DELAYS_S as SHIPPED

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
GIT = r"C:\Program Files\Git\cmd\git.exe"


def schedule(budget):
    if budget == 0:
        return [0.0]
    if abs(budget - 5.1) < 1e-9:
        return list(SHIPPED)
    base = list(SHIPPED[:7])
    out, tot, d = [], 0.0, 0.32
    for x in base:
        if tot + x > budget:
            out.append(budget - tot); return out
        out.append(x); tot += x
    while tot < budget - 1e-12:
        x = min(d, budget - tot)
        out.append(x); tot += x; d *= 2
    return out


def trial(work, i, size_mb, sched, rng):
    tmp = os.path.join(work, f".t{i}.partial")
    dst = os.path.join(work, f"rec{i}")
    os.mkdir(tmp)
    line = (json.dumps({"i": i, "x": "a" * 180}) + "\n")
    rows = line * max(1, int(size_mb * 1e6 / len(line)))
    for name, text in (("rows.jsonl", rows), ("summary.json", '{"ok": 1}')):
        with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
            fh.write(text); fh.flush(); os.fsync(fh.fileno())
    t0 = time.perf_counter()
    fails = 0
    ok = False
    for d in sched:
        time.sleep(d)
        try:
            os.rename(tmp, dst); ok = True; break
        except OSError as e:
            if not is_sharing_refusal(e):
                raise
            fails += 1
    wait = time.perf_counter() - t0
    shutil.rmtree(dst if ok else tmp, ignore_errors=True)
    return ok, fails, wait


def main():
    cond, n, size_mb = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
    budgets = [float(x) for x in sys.argv[4:]] or [0, 0.5, 1, 2, 5.1, 10, 30]
    work = os.path.join(HERE, "work_" + cond + "_" + str(size_mb))
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    stop = os.path.join(HERE, "stop_" + cond + "_" + str(size_mb))
    if os.path.exists(stop):
        os.remove(stop)
    proc = None
    if cond == "gitstatus" or cond == "hashobj":
        subprocess.run([GIT, "init", "-q", work], check=True)
    if cond != "none":
        proc = subprocess.Popen([PY, os.path.join(HERE, "holder.py"), cond, work, stop],
                                stdout=subprocess.PIPE)
        time.sleep(1.0)
    rng = random.Random(20261014)
    res = {str(b): {"ok": 0, "fail": 0, "first_refused": 0, "wait": [], "fails": []} for b in budgets}
    i = 0
    for rep in range(n):
        order = list(budgets)
        rng.shuffle(order)
        for b in order:
            i += 1
            time.sleep(rng.uniform(0, 0.02))
            ok, fails, wait = trial(work, i, size_mb, schedule(b), rng)
            r = res[str(b)]
            r["ok" if ok else "fail"] += 1
            r["first_refused"] += fails > 0
            r["wait"].append(round(wait, 4)); r["fails"].append(fails)
    open(stop, "w").close()
    loops = None
    if proc:
        loops = proc.communicate(timeout=60)[0].decode().strip()
    os.remove(stop)
    shutil.rmtree(work, ignore_errors=True)
    summ = {}
    for b, r in res.items():
        w = sorted(r["wait"])
        summ[b] = {"n": r["ok"] + r["fail"], "unpublished": r["fail"],
                   "first_attempt_refused": r["first_refused"],
                   "max_fails": max(r["fails"]), "mean_wait_s": round(sum(w) / len(w), 4),
                   "p99_wait_s": w[int(0.99 * (len(w) - 1))], "max_wait_s": w[-1]}
    out = {"cond": cond, "n_per_budget": n, "size_mb": size_mb, "holder_loops": loops,
           "summary": summ, "raw": res}
    json.dump(out, open(os.path.join(HERE, f"rename_{cond}_{size_mb}.json"), "w"))
    print(cond, size_mb, "loops", loops)
    for b, s in summ.items():
        print(" ", b, s)


if __name__ == "__main__":
    main()
