"""R-CL100-1 gate (F200 / CL-100, session A15, 2026-12-10): does locking EVERY store append, with the census
naming only the exceptions, hold where naming the multi-writer stores cannot?

Pre-registered in research/R-CL100-1-lock-every-append.md section 5 (commit a90770c0), before this gate.

    py -3.14 scripts/mc_r_cl100_1_lock_every_append.py [--out FILE] [--fresh N]

Census worlds: 40 walked files per seed, each planted twice on the same path: RED a bare append whose path is a
parameter, GREEN the same function through open_append. Loss worlds: the existing gate
scripts/mc_f200_append_lock.py (blob 914a9b35, unedited) at each seed. Criteria P1-P5 are the pre-registration's.
Exit 0 only when every criterion holds.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import importlib.util
import json
import random
import re
import secrets
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": ["a bare append whose path is a parameter, planted in a census-walked file: the census must read it "
            "as a FINDING (P1); the bare arms of mc_f200_append_lock.py must lose or tear rows (P4)"],
    "green": ["the same function through open_append on the same path: LOCKED, no new FINDING (P2); the locked "
              "arms of mc_f200_append_lock.py read 0 torn, 0 lost (P4)"],
    "same_path": "one sites() call per plant on the same file's source; RED and GREEN differ only by open vs "
                 "open_append; mc_f200's arms share writers and draws",
    "seeds": {"fixed": [100, 20261119], "fresh": "a 32-bit integer drawn from the OS at run time"},
    "PREREG": "a90770c0", "GATE_UNDER_TEST": "scripts/mc_f200_append_lock.py", "GATE_BLOB": "914a9b35",
    "SAMPLE": 40, "P3_UNREADABLE_SHARE": 0.5,
}

RED_SRC = '''

def _r_cl100_plant(path):
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("planted\\n")
'''
GREEN_SRC = '''

def _r_cl100_twin(path):
    from adaptive_apex.governance.locked_append import open_append
    with open_append(path, "a", encoding="utf-8") as fh:
        fh.write("planted\\n")
'''


def _measure():
    spec = importlib.util.spec_from_file_location("measure_r_cl100_1",
                                                  REPO / "research" / "measure_r_cl100_1_options.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _blob_ok() -> bool:
    out = subprocess.run(["git", "-C", str(REPO), "hash-object", R24["GATE_UNDER_TEST"]],
                         capture_output=True, text=True)
    return out.stdout.strip().startswith(R24["GATE_BLOB"])


def census_worlds(seed: int, files, ac, meas) -> dict:
    import ast
    sample = random.Random(seed).sample(files, R24["SAMPLE"])
    red_caught = green_quiet = o2_blind = 0
    misses = []
    for rel in sample:
        src = (REPO / rel).read_text(encoding="utf-8", errors="replace")
        base = sum(1 for s in ac.sites(src, rel) if s["kind"] == "FINDING")
        red = ac.sites(src + RED_SRC, rel)
        if any(s["kind"] == "FINDING" and s["fn"] == "_r_cl100_plant" for s in red):
            red_caught += 1
        else:
            misses.append(("red", rel))
        green = ac.sites(src + GREEN_SRC, rel)
        g_find = sum(1 for s in green if s["kind"] == "FINDING")
        if g_find == base and any(s["kind"] == "LOCKED" and s["fn"] == "_r_cl100_twin" for s in green):
            green_quiet += 1
        else:
            misses.append(("green", rel))
        tree = ast.parse(RED_SRC)
        fn = tree.body[0]
        call = fn.body[0].items[0].context_expr
        if meas._classify(meas._target_expr(call), fn, set()) == "PARAM":
            o2_blind += 1
    return {"seed": seed, "sample": len(sample), "red_caught": red_caught, "green_quiet": green_quiet,
            "o2_unreadable": o2_blind, "misses": misses}


def loss_world(seed: int) -> dict:
    out = subprocess.run([sys.executable, str(REPO / R24["GATE_UNDER_TEST"]), "--seed", str(seed)],
                         capture_output=True, text=True, cwd=str(REPO))
    arms = {}
    for line in out.stdout.splitlines():
        m = re.match(r"seed (\d+) (\S+)\s+torn\s+(\d+)\s+lost\s+(\d+)", line)
        if m:
            arms[m.group(2)] = {"torn": int(m.group(3)), "lost": int(m.group(4))}
    bare = any(v["torn"] or v["lost"] for k, v in arms.items() if k.startswith("bare"))
    locked = bool(arms) and all(v["torn"] == 0 and v["lost"] == 0 for k, v in arms.items() if k.startswith("locked"))
    return {"seed": seed, "arms": arms, "bare_lost_or_torn": bare, "locked_clean": locked, "rc": out.returncode}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--fresh", type=int)
    a = ap.parse_args(argv)
    from adaptive_apex.governance import append_census as ac
    meas = _measure()
    fresh = a.fresh if a.fresh is not None else secrets.randbits(32)
    seeds = R24["seeds"]["fixed"] + [fresh]
    files = list(ac.files())
    cw = [census_worlds(s, files, ac, meas) for s in seeds]
    lw = [loss_world(s) for s in seeds]
    t = meas.targets()
    unreadable = sum(1 for r in t if r["target"] != "LITERAL")
    c = ac.census()
    n = R24["SAMPLE"]
    crit = {
        "P1": all(w["red_caught"] == n for w in cw),
        "P2": all(w["green_quiet"] == n for w in cw),
        "P3": all(w["o2_unreadable"] == n for w in cw) and unreadable / len(t) >= R24["P3_UNREADABLE_SHARE"],
        "P4": all(w["bare_lost_or_torn"] and w["locked_clean"] for w in lw),
        "P5": len(c["findings"]) == 0 and len(c["stale"]) == 0,
    }
    rec = {"gate": "scripts/mc_r_cl100_1_lock_every_append.py", "R24": R24,
           "run_day": _dt.date.today().isoformat(), "fresh_seed": fresh, "gate_blob_matches": _blob_ok(),
           "census_worlds": cw, "loss_worlds": lw,
           "whole_tree": {"sites": len(t), "store_unreadable": unreadable,
                          "share": round(unreadable / len(t), 3),
                          "findings": len(c["findings"]), "stale": len(c["stale"])},
           "criteria": crit, "verdict": "GREEN" if all(crit.values()) and _blob_ok() else "RED"}
    text = json.dumps(rec, indent=1)
    print(text)
    if a.out:
        from adaptive_apex.runtime.durable_replace import write_text
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        write_text(a.out, text + "\n")
    return 0 if rec["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
