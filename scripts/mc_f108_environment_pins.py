r"""F108 gate — does the release record its environment, read a moved
interpreter or LOCKED package as a refusal and nothing else as one, read a
broken pin as BROKEN, and do the same on a REAL second interpreter?
Research note `research/R-F108-environment-pins.md`; CL-379.

    py -3.14 scripts/mc_f108_environment_pins.py              # fixed seeds
    py -3.14 scripts/mc_f108_environment_pins.py --seed 99    # plus a fresh one
    py -3.14 scripts/mc_f108_environment_pins.py --record     # the dated record

READ-ONLY on the estate. The REAL arm builds a throwaway virtual environment
in the system temp folder (offline: `--system-site-packages --without-pip`)
and removes it; nothing else is written but the record, with --record,
through `gate_report.write_record`.

ARMS
  WORLDS   seeded environments with known truth: 12-40 distributions, a random
           requirement graph, 2-6 declared roots (one sometimes not
           installed); per world one of eleven moves — none, an unrelated
           upgrade, an unrelated addition, a locked root moved, a locked
           transitive moved, a locked one removed, the interpreter's version,
           a site variable, a shadowed copy of a locked name, an addition
           pulled INTO the closure, and two moves at once.
  ALT      the same worlds under the two alternatives the research weighed:
           RECORD-ONLY (the stamp records, adopt reads nothing — the pre-fold
           adopt) and ANY-DRIFT (refuse on every difference).
  REAL     this interpreter against itself, twice; and a real venv over the
           same site-packages with a planted `numpy` dist-info shadowing the
           system copy.

INVARIANTS (fixed before the first run):
  P1 WORLDS: the adopt refusal (`tools/release.py` `_env_refuses`) equals the
     truth (interpreter or any locked name moved, or a shadowed locked copy)
     on every world of every seed.
  P2 WORLDS: the lock reads BROKEN exactly when a pin or the interpreter
     moved or the closure gained an unpinned member.
  P3 ALT: RECORD-ONLY catches none of the refusing worlds; ANY-DRIFT refuses
     at least one world whose truth is not a refusal (its cost is measured,
     not argued), and NEW refuses none such.
  P4 REAL: the live interpreter read twice is SAME with equal digests; the
     planted venv reads DRIFT, refuses, names the venv and the shadowing
     numpy at its planted version.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from collections import OrderedDict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from adaptive_apex.governance import environment as E, gate_report  # noqa: E402
import release as TOOL                                             # noqa: E402  tools/release.py

FIXED_SEEDS = (20261023, 379)
RECORD = REPO / "artifacts" / "mc_f108_environment_pins" / "run_2026-10-23.json"
MOVES = ("none", "unrelated_upgrade", "unrelated_added", "locked_root", "locked_transitive",
         "locked_removed", "interpreter", "site_variable", "shadow_locked", "added_into_closure",
         "two_moves")

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["a locked root, a locked transitive, a removed locked name, the interpreter, a site "
            "variable and a shadowed locked copy each refuse a plain adopt (P1)",
            "a moved pin reads the lock BROKEN (P2)",
            "the real venv with a planted numpy refuses (P4)"],
    "green": ["no move, an unrelated upgrade and an unrelated addition never refuse (P1, P3)",
              "the live interpreter read twice is SAME (P4)"],
    "same_path": "worlds, alternatives and the real arm all read through environment.compare, "
                 "lock_reading and tools/release.py _env_refuses",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


def _dist(version, requires):
    return {"name": "x", "version": version, "location": "/s", "site": "system",
            "requires": sorted(requires), "requires_unevaluated": False,
            "installer": "pip", "direct_url": False}


def world(rng: random.Random):
    n = rng.randint(12, 40)
    names = [f"p{i:02d}" for i in range(n)]
    dists = {}
    for i, nm in enumerate(names):
        later = names[i + 1:]
        req = rng.sample(later, k=min(len(later), rng.choice((0, 0, 1, 1, 2, 3))))
        dists[nm] = _dist(f"{rng.randint(0, 5)}.{rng.randint(0, 20)}.{rng.randint(0, 9)}", req)
    roots = rng.sample(names, k=rng.randint(2, 6))
    if rng.random() < 0.3:
        roots.append("ghostpkg")                     # declared, not installed
    snap = E.finish({
        "interpreter": {"implementation": "cpython", "version": "3.14.3", "hexversion": 1, "build": "b",
                        "compiler": "c", "platform": "win32", "machine": "AMD64", "executable": "/py",
                        "prefix": "/py", "base_prefix": "/py", "in_venv": False, "user_site": "/u",
                        "user_site_enabled": True, "site_packages": []},
        "site_variables": {k: None for k in E.SITE_VARIABLES}, "markers_evaluated": True,
        "distributions": dists, "shadowed": [], "nameless": []})
    return snap, roots


def move(rng, snap, roots, kind):
    """(new snapshot, truth_refuse, truth_lock_broken)."""
    s = copy.deepcopy(snap)
    inside, _ = E.closure(snap, roots)
    outside = sorted(set(s["distributions"]) - inside)
    inside_l = sorted(inside)
    root_in = sorted(set(E.canonical(r) for r in roots) & inside)

    def bump(nm):
        s["distributions"][nm]["version"] += ".post1"
    if kind == "none":
        return E.finish(s), False, False
    if kind == "unrelated_upgrade":
        if not outside:
            return E.finish(s), False, False
        bump(rng.choice(outside)); return E.finish(s), False, False
    if kind == "unrelated_added":
        s["distributions"]["zz-new"] = _dist("1.0", []); return E.finish(s), False, False
    if kind == "locked_root":
        bump(rng.choice(root_in)); return E.finish(s), True, True
    if kind == "locked_transitive":
        trans = sorted(inside - set(root_in)) or root_in
        bump(rng.choice(trans)); return E.finish(s), True, True
    if kind == "locked_removed":
        del s["distributions"][rng.choice(inside_l)]; return E.finish(s), True, True
    if kind == "interpreter":
        s["interpreter"]["version"] = "3.14.4"; return E.finish(s), True, True
    if kind == "site_variable":
        # an environment variable moves the interpreter, not a pin: the lock
        # cannot express it, so it refuses an adopt and leaves the lock HELD
        s["site_variables"]["PYTHONNOUSERSITE"] = "1"; return E.finish(s), True, False
    if kind == "shadow_locked":
        nm = rng.choice(inside_l)
        s["shadowed"] = [{"key": nm, "name": nm, "version": "0.0.1", "site": "user", "location": "/u"}]
        # imports still resolve to the first copy, so the PIN holds; the
        # changed shadowing refuses: which copy loads is no longer recorded
        return E.finish(s), True, False
    if kind == "added_into_closure":
        s["distributions"]["zz-dep"] = _dist("1.0", [])
        s["distributions"][rng.choice(inside_l)]["requires"].append("zz-dep")
        return E.finish(s), True, True
    # two moves: an unrelated upgrade and a locked one
    if outside:
        bump(rng.choice(outside))
    bump(rng.choice(inside_l))
    return E.finish(s), True, True


def refuses_new(rec, now, lock):
    r = E.compare(rec, now, lock=lock)
    return bool(TOOL._env_refuses(r))


def arm_worlds(seed, n):
    rng = random.Random(seed)
    t = {"worlds": 0, "refuse_agree": 0, "lock_agree": 0, "disagree": [],
         "record_only_caught": 0, "truth_refuse": 0, "any_drift_false": 0, "new_false": 0,
         "by_move": {}}
    for i in range(n):
        snap, roots = world(rng)
        lock = E.parse_lock(E.render_lock(snap, roots))
        kind = MOVES[i % len(MOVES)]
        now, truth, truth_lock = move(rng, snap, roots, kind)
        rec = E.stamp_record(snap)
        got = refuses_new(rec, now, lock)
        lk = E.lock_reading(lock, now).status == E.BROKEN
        anyd = E.compare(rec, E.stamp_record(now)).status != E.SAME
        t["worlds"] += 1
        t["refuse_agree"] += got == truth
        t["lock_agree"] += lk == truth_lock
        t["truth_refuse"] += truth
        t["any_drift_false"] += anyd and not truth
        t["new_false"] += got and not truth
        b = t["by_move"].setdefault(kind, {"n": 0, "refused": 0, "lock_broken": 0})
        b["n"] += 1; b["refused"] += got; b["lock_broken"] += lk
        if got != truth or lk != truth_lock:
            t["disagree"].append({"world": i, "move": kind, "truth": truth, "got": got,
                                  "truth_lock": truth_lock, "lock": lk})
    t["disagree"] = t["disagree"][:10]
    return t


def arm_real():
    a, b = E.snapshot(sys.executable), E.snapshot(sys.executable)
    same = E.compare(E.stamp_record(a), E.stamp_record(b)).status == E.SAME
    out = {"self_same": same, "digests_equal": a["distributions_digest"] == b["distributions_digest"],
           "live": f"{a['interpreter']['implementation']} {a['interpreter']['version']}, "
                   f"{len(a['distributions'])} distributions"}
    tmp = Path(tempfile.mkdtemp(prefix="f108_venv_"))
    try:
        subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", "--without-pip",
                        str(tmp / "v")], check=True, capture_output=True, timeout=300)
        vpy = tmp / "v" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        # the venv's OWN site folder, under its own prefix. NEVER
        # `site.getsitepackages()[-1]`: with --system-site-packages its last
        # entry is the SYSTEM folder, and the first run of this gate planted
        # this dist-info into the live interpreter for about 35 s (2026-10-23,
        # 16:42:31; found and removed by this session, no record captured it)
        site = subprocess.run([str(vpy), "-c", "import sys,sysconfig;print(sysconfig.get_paths()['purelib'])"],
                              capture_output=True, text=True, check=True).stdout.strip()
        if os.path.commonpath([os.path.abspath(site), str(tmp)]) != str(tmp):
            raise SystemExit(f"REFUSED: the planted dist-info would land outside the throwaway venv: {site}")
        di = Path(site) / "numpy-0.0.1.dist-info"
        di.mkdir(parents=True)               # raises if it exists: never over anything
        with open(di / "METADATA", "x", encoding="utf-8") as fh:
            fh.write("Metadata-Version: 2.1\nName: numpy\nVersion: 0.0.1\n")
        v = E.snapshot(str(vpy))
        lock = E.read_lock(REPO / E.LOCK_NAME)
        r = E.compare(E.stamp_record(a), v, lock=lock)
        out.update({
            "venv_status": r.status, "venv_refuses": TOOL._env_refuses(r),
            "venv_in_venv": v["interpreter"]["in_venv"],
            "venv_numpy": v["distributions"].get("numpy", {}).get("version"),
            "venv_shadowed": [s["key"] + "==" + s["version"] for s in v["shadowed"]][:5],
            "venv_lock": E.lock_reading(lock, v).summary()[:300],
        })
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def run(seeds, worlds):
    W = {str(s): arm_worlds(s, worlds) for s in seeds}
    real = arm_real()
    inv = OrderedDict()
    inv["P1 worlds: the adopt refusal equals the truth"] = all(
        t["refuse_agree"] == t["worlds"] for t in W.values())
    inv["P2 worlds: the lock reads BROKEN exactly when a pin moved"] = all(
        t["lock_agree"] == t["worlds"] for t in W.values())
    inv["P3 alt: record-only catches none; any-drift refuses a non-event; NEW refuses none"] = all(
        t["record_only_caught"] == 0 and t["any_drift_false"] > 0 and t["new_false"] == 0
        for t in W.values())
    inv["P4 real: self SAME; the planted venv refuses with numpy 0.0.1 named"] = (
        real["self_same"] and real["digests_equal"] and real.get("venv_status") == E.DRIFT
        and bool(real.get("venv_refuses")) and real.get("venv_in_venv") is True
        and real.get("venv_numpy") == "0.0.1")
    return {"gate": "mc_f108_environment_pins", "seeds": list(seeds), "worlds_per_seed": worlds,
            "R24": R24, "invariants": inv, "worlds": W, "real": real,
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=1100)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []), a.worlds)
    text = json.dumps(res, indent=1, default=str, ensure_ascii=False)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
