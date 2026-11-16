"""CL-550 / CL-627: git add/commit/tag in scratch repositories inside and outside a Defender-excluded folder,
both arms at once. Pre-registered in research/R-CL550-627-defender-prereg.md (700c7c9e) before any run.

    py -3.14 research/measure_cl550_defender.py --out <json>

Writes only scratch repositories under the two roots (removed after) and the --out record.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

IN_ROOT = r"C:\amos-defender-test"
WORKERS, CYCLES = 16, 150
PERM = ("Permission denied", "unable to write", "unable to create", "Access is denied")


def _git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    p = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, env=env)
    return p.returncode, p.stderr


def worker(arm: int, w: int, base: str) -> dict:
    repo = tempfile.mkdtemp(prefix=f"cl550_{arm}_{w}_", dir=base)
    rng = random.Random(arm * 1000 + w)
    out = {"commands": 0, "perm": 0, "other": 0, "examples": []}
    try:
        rc, err = _git(repo, "init", "-q")
        out["commands"] += 1
        for i in range(CYCLES):
            with open(os.path.join(repo, f"f{i}.bin"), "wb") as fh:
                fh.write(bytes(rng.getrandbits(8) for _ in range(4096)))
            for args in (("add", f"f{i}.bin"), ("commit", "-q", "-m", f"c{i}"), ("tag", f"t{i}")):
                rc, err = _git(repo, *args)
                out["commands"] += 1
                if rc != 0:
                    if rc == 128 and any(s in err for s in PERM):
                        out["perm"] += 1
                    else:
                        out["other"] += 1
                    if len(out["examples"]) < 3:
                        out["examples"].append(f"{args[0]} rc {rc}: {err.strip()[:200]}")
    finally:
        # git's object files are read-only on Windows; ignore_errors alone left all 32 repos behind (2026-11-16)
        shutil.rmtree(repo, onexc=lambda fn, p, exc: (os.chmod(p, 0o600), fn(p)))
    return out


def fisher_one_sided(a_fail, a_n, b_fail, b_n) -> float:
    """P(arm A has >= a_fail failures | margins), hypergeometric."""
    K, N = a_fail + b_fail, a_n + b_n
    def h(k):
        return math.comb(K, k) * math.comb(N - K, a_n - k) / math.comb(N, a_n)
    return sum(h(k) for k in range(a_fail, min(K, a_n) + 1))


def busy():
    try:
        import psutil
        return psutil.cpu_percent(interval=1.0) / 100.0
    except Exception:                                   # noqa: BLE001
        return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out_root = tempfile.gettempdir()
    assert os.path.isdir(IN_ROOT), IN_ROOT
    rec = {"in_root": IN_ROOT, "out_root": out_root, "workers": WORKERS, "cycles": CYCLES, "busy_start": busy()}
    tasks = [(arm, w, IN_ROOT if arm == 0 else out_root) for w in range(WORKERS) for arm in (0, 1)]
    with ThreadPoolExecutor(max_workers=2 * WORKERS) as ex:
        res = list(ex.map(lambda t: (t[0], worker(*t)), tasks))
    rec["busy_end"] = busy()
    for arm, name in ((0, "IN"), (1, "OUT")):
        rs = [r for k, r in res if k == arm]
        rec[name] = {"commands": sum(r["commands"] for r in rs), "perm": sum(r["perm"] for r in rs),
                     "other": sum(r["other"] for r in rs),
                     "examples": [e for r in rs for e in r["examples"]][:6]}
    i, o = rec["IN"], rec["OUT"]
    rec["p_out_more"] = fisher_one_sided(o["perm"], o["commands"], i["perm"], i["commands"])
    if i["perm"] == 0 and o["perm"] == 0:
        rec["verdict"] = "NOT REPRODUCED: neither arm failed; the experiment does not separate the hypotheses"
    elif i["perm"] == 0 and o["perm"] >= 3 and rec["p_out_more"] < 0.05:
        rec["verdict"] = "SUPPORTS (a): failures only outside the excluded folder"
    elif i["perm"] >= o["perm"] or fisher_one_sided(i["perm"], i["commands"], o["perm"], o["commands"]) < 0.05:
        rec["verdict"] = "REFUTES (a) as the cause: the excluded folder fails as often"
    else:
        rec["verdict"] = "INCONCLUSIVE by the pre-registered rule"
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1) + "
", a.out)
    print(json.dumps({k: rec[k] for k in ("IN", "OUT", "p_out_more", "verdict", "busy_start", "busy_end")}))


if __name__ == "__main__":
    main()
