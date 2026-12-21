"""R-CL796 gate: an INSTRUMENT stop holds an order exactly by the O4d rule, never under-holding (CL-1473), and the
readings R-CL796-1 to R-CL796-3 are unchanged (R-CL796-1..4, PROVISIONAL).

    py -3.14 scripts/mc_rcl796_scoped_readings.py                 # fixed seeds
    py -3.14 scripts/mc_rcl796_scoped_readings.py --seed N        # plus a fresh one
    py -3.14 scripts/mc_rcl796_scoped_readings.py --record        # through gate_report.write_record

Pre-registered in research/R-CL796-scoped-stop-rulings-four-steps.md section 4 (commit f6b073f4), before this
script and before any build code; re-registered in its section 6 (commit 3b307ac2) so the gate is committed
alone, with nothing else changed.
  M1  the real universe: every ordered pair in each bare group read through `order_reading`; 0 under-holds,
      0 holds outside the rule, 0 cross-listing holds, 1,238 full-stop-holds-bare and 1,238 bare-stop-holds-full.
  M2  the shipped O4a rule as a plant (`instrument_stop_keys` -> `instrument_keys`): exactly 1,238 under-holds.
  M3  planted universes, 300 a seed: read == rule exactly; the M2 plant RED in every world with a dotted symbol.
  M4  a corrupted vendor-spelled file stops a bare order (CORRUPTED); no scoped file leaves it enabled.
  M5  the existing gate scripts/mc_cl796_kill_scope.py (blob 22bc4986) exits 0.
  M6  the live tree: `scoped_states` lists 0 files.

Reads the live tree read-only. Writes temp roots it deletes, and nothing else but its own record under --record.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report                             # noqa: E402
from adaptive_apex.runtime import kill_switch as K                           # noqa: E402

FIXED_SEEDS = (796, 20261221)
WORLDS = 300
SUFFIXES = ("CC", "US", "PA", "TO", "SW", "AU", "LSE", "XETRA")
RECORD = REPO / "artifacts" / "mc_rcl796_scoped_readings" / "run_2026-12-21.json"
LIVE = pathlib.Path(os.environ.get("AMOS_LIVE_ROOT", r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"))
PREDICTED_DOTTED = 1238

R24 = {
    "red": ["any under-hold on the real universe or a planted one (M1, M3)",
            "a hold the O4d rule does not name, or a full spelling holding another full spelling (M1, M3)",
            "the shipped O4a rule passes M1 or a planted world with a dotted symbol (M2, M3)",
            "a corrupted vendor-spelled stop lets a bare order through (M4)",
            "the existing CL-796 gate fails (M5)"],
    "green": ["0 under-holds, 1,238 full-stop-holds-bare, 1,238 bare-stop-holds-full on the real universe (M1)",
              "the O4a plant shows exactly 1,238 under-holds (M2)",
              "read == rule in every planted world (M3)",
              "no scoped file: the bare order is enabled (M4 twin)"],
    "same_path": "the plant and the build read the same pairs through the same `order_reading` on the same temp "
                 "roots; only `instrument_stop_keys` differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


def bare(s: str) -> str:
    return s.rsplit(".", 1)[0] if "." in s else s


def rule(x: str, y: str) -> bool:
    return x == y or x == bare(y) or bare(x) == y


def universe(root: pathlib.Path) -> list:
    data = root / "data"
    out = set()
    reg = data / "tester" / "registry.jsonl"
    if reg.exists():
        for line in reg.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                v = json.loads(line).get("instrument")
            except ValueError:
                continue
            if v:
                out.add(v)
    for p in (data / "prospecting" / "instrument_universe_synced.yaml",
              data / "prospecting" / "instrument_universe_discovered.yaml",
              root / "config" / "instrument_universe.yaml"):
        if p.exists():
            for m in re.finditer(r"^\s*-?\s*symbol:\s*['\"]?([^'\"\s#]+)",
                                 p.read_text(encoding="utf-8", errors="replace"), re.M):
                out.add(m.group(1))
    return sorted(out)


def groups(symbols) -> dict:
    g = defaultdict(set)
    for s in symbols:
        g[bare(s)].add(s)
        g[bare(s)].add(bare(s))
    return g


def held(tmp: pathlib.Path, x: str, y: str) -> bool:
    gp = tmp / "kill_switch.json"
    sp = K.scoped_path(gp, "INSTRUMENT", x)
    sp.write_text(json.dumps({"enabled": False}), encoding="utf-8")
    try:
        r = K.order_reading(gp, instrument=y, sleep=lambda s: None)
    finally:
        sp.unlink()
    return not r["enabled"]


def score(grp: dict) -> dict:
    c = dict(pairs=0, under=0, outside_rule=0, cross_full=0, full_holds_bare=0, bare_holds_full=0)
    examples = []
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="rcl796_"))
    try:
        (tmp / "kill_switch.json").write_text(json.dumps({"enabled": True}), encoding="utf-8")
        for b in sorted(grp):
            sp = sorted(grp[b])
            for x in sp:
                for y in sp:
                    c["pairs"] += 1
                    h, want = held(tmp, x, y), rule(x, y)
                    if want and not h:
                        c["under"] += 1
                        if len(examples) < 5:
                            examples.append(f"under: stop {x} order {y}")
                    if h and not want:
                        c["outside_rule"] += 1
                        if len(examples) < 5:
                            examples.append(f"outside: stop {x} order {y}")
                    if h and x != y and "." in x and "." in y:
                        c["cross_full"] += 1
                    if h and "." in x and y == bare(x):
                        c["full_holds_bare"] += 1
                    if h and "." not in x and "." in y:
                        c["bare_holds_full"] += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    c["examples"] = examples
    return c


class plant_o4a:
    """The shipped rule before the build: an order reads its own spelling and its bare form only."""

    def __enter__(self):
        self.had = hasattr(K, "instrument_stop_keys")
        self.old = getattr(K, "instrument_stop_keys", None)
        K.instrument_stop_keys = lambda global_path, symbol: K.instrument_keys(symbol)
        return self

    def __exit__(self, *a):
        if self.had:
            K.instrument_stop_keys = self.old
        else:
            del K.instrument_stop_keys


def m1_m2(symbols) -> dict:
    fails = []
    grp = groups(symbols)
    dotted = sum(1 for s in symbols if "." in s)
    m1 = score(grp)
    if dotted != PREDICTED_DOTTED:
        fails.append(f"M1: the universe has {dotted} dotted symbols, predicted {PREDICTED_DOTTED}")
    for k, want in (("under", 0), ("outside_rule", 0), ("cross_full", 0),
                    ("full_holds_bare", PREDICTED_DOTTED), ("bare_holds_full", PREDICTED_DOTTED)):
        if m1[k] != want:
            fails.append(f"M1: {k} = {m1[k]}, predicted {want}")
    with plant_o4a():
        m2 = score(grp)
    if m2["under"] != PREDICTED_DOTTED:
        fails.append(f"M2: the O4a plant shows {m2['under']} under-holds, predicted {PREDICTED_DOTTED}")
    return dict(universe_n=len(symbols), dotted=dotted, m1=m1, m2=m2, m12_fails=fails)


def m3(seed: int) -> dict:
    rnd = random.Random(seed)
    fails, plant_red, dotted_worlds = [], 0, 0
    for w in range(WORLDS):
        syms = set()
        for i in range(rnd.randint(5, 60)):
            b = f"S{rnd.randint(0, 40)}"
            syms.add(b) if rnd.random() < 0.3 else None
            for suf in rnd.sample(SUFFIXES, rnd.randint(0, 3)):
                syms.add(f"{b}.{suf}")
        grp = groups(sorted(syms))
        r = score(grp)
        if r["under"] or r["outside_rule"] or r["cross_full"]:
            fails.append(f"M3 seed {seed} world {w}: {r['examples'][:2]}")
        if any("." in s for s in syms):
            dotted_worlds += 1
            with plant_o4a():
                p = score(grp)
            if p["under"] > 0:
                plant_red += 1
    if plant_red != dotted_worlds:
        fails.append(f"M3 seed {seed}: the O4a plant was RED in {plant_red} of {dotted_worlds} dotted worlds")
    return dict(seed=seed, worlds=WORLDS, dotted_worlds=dotted_worlds, plant_red=plant_red, m3_fails=fails)


def m4() -> dict:
    fails = []
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="rcl796m4_"))
    try:
        gp = tmp / "kill_switch.json"
        gp.write_text(json.dumps({"enabled": True}), encoding="utf-8")
        twin = K.order_reading(gp, instrument="BTC-USD", sleep=lambda s: None)
        if not twin["enabled"]:
            fails.append(f"M4 twin: no scoped file, the bare order is held: {twin.get('reason')}")
        K.scoped_path(gp, "INSTRUMENT", "BTC-USD.CC").write_bytes(b"{not json")
        r = K.order_reading(gp, instrument="BTC-USD", sleep=lambda s: None)
        if r["enabled"] or "CORRUPT" not in str(r.get("status")):
            fails.append(f"M4: a corrupted vendor-spelled stop did not stop the bare order: {r.get('status')}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return dict(m4_fails=fails)


def m5() -> dict:
    p = subprocess.run([sys.executable, str(REPO / "scripts" / "mc_cl796_kill_scope.py")], cwd=str(REPO),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = (p.stdout or "")[-600:]
    return dict(m5_rc=p.returncode, m5_tail=tail,
                m5_fails=[] if p.returncode == 0 else [f"M5: mc_cl796_kill_scope.py rc {p.returncode}"])


def m6() -> dict:
    states = K.scoped_states(LIVE / "data" / "kill_switch.json")
    return dict(m6_scoped=len(states),
                m6_fails=[] if not states else [f"M6: {len(states)} scoped file(s) in the live tree"])


def run(seeds) -> dict:
    out = {"r24": R24, "has_build": hasattr(K, "instrument_stop_keys")}
    if not out["has_build"]:
        K.instrument_stop_keys = lambda global_path, symbol: K.instrument_keys(symbol)
    out.update(m1_m2(universe(LIVE)))
    out["planted"] = [m3(s) for s in seeds]
    out.update(m4())
    out.update(m5())
    out.update(m6())
    fails = (out["m12_fails"] + out["m4_fails"] + out["m5_fails"] + out["m6_fails"]
             + [f for p in out["planted"] for f in p["m3_fails"]])
    out["verdict"] = "GREEN" if not fails else f"RED ({len(fails)} failure(s))"
    out["failures"] = fails[:40]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []))
    text = json.dumps(res, indent=1, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
