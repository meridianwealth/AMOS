"""CL-392 (F22 `HARNESS-HYGIENE`, 2026-10-26): the suite's live-store guard
against Windows' OWN answer to where each spelling of a write lands.

    py -3.14 scripts/mc_cl392_store_guard_spelling.py [--seed N] [--n 300] [--record]

THE ORACLE. Each drawn spelling is opened with NO guard armed in a planted
estate (`data/` the store, `data/health/` the carve-out, `scratch/` a free
folder, `data.` a sibling only the long-path prefix can name, and a junction
onto each of `data`, `data/health` and `scratch` placed OUTSIDE the estate).
The file Windows created is found by identity: truth is STORE when it sits in
`data/` outside `data/health/`, else FREE, or NONE when the open failed.

TWO GUARDS, ONE PATH. OLD is `adaptive_apex/governance/suite_store_guard.py`
at the pre-fold commit, NEW the working module. The guard's state is
process-wide by design (one hook for every copy), so each is armed in its own
child process over an identical estate and opens the same drawn spellings;
only the module differs.

INVARIANTS (R-24, addendum 549):
  I1  NEW refuses every write whose truth is STORE (no escape).
  I2  NEW refuses no write whose truth is FREE (no false refusal).
  I3  OLD lets at least one STORE write through (the fault reproduces).
  I4  NEW refuses nothing OLD allowed whose truth is FREE.

DETERMINISM: the spellings are drawn from the seed; no clock is read.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report, git_env  # noqa: E402

FIXED_SEEDS = (20261026, 7)
PRE_FOLD = "167fdb404d1912f9dea81439b353346c47688ff1"
MODULE = "adaptive_apex/governance/suite_store_guard.py"
RECORD = REPO / "artifacts" / "mc_cl392_store_guard_spelling" / "run_2026-10-26.json"
B = chr(92)
LONG = B + B + "?" + B

R24 = {
    "red": ["OLD lets a write through an 8.3, junction or admin-share spelling into the store (I3)"],
    "green": ["NEW refuses every write that lands in the store, whatever its spelling (I1)",
              "NEW refuses no write that lands outside the store (I2)",
              "NEW refuses nothing OLD allowed outside the store (I4)"],
    "same_path": "OLD and NEW each run in their own child over an identical planted estate and open the same drawn spellings; only the module differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


def _short(p: str) -> str:
    import ctypes
    buf = ctypes.create_unicode_buffer(4096)
    n = ctypes.windll.kernel32.GetShortPathNameW(p, buf, 4096)
    return buf.value if n else p


def layout(base: str) -> None:
    est = os.path.join(base, "estate")
    for d in ("data", os.path.join("data", "health"), "scratch"):
        os.makedirs(os.path.join(est, d), exist_ok=True)
    os.makedirs(LONG + os.path.join(est, "data") + ".", exist_ok=True)
    for name, tgt in (("j_data", "data"), ("j_health", os.path.join("data", "health")), ("j_free", "scratch")):
        link = os.path.join(base, name)
        if not os.path.exists(link):
            subprocess.run(["cmd", "/c", "mklink", "/J", link, os.path.join(est, tgt)], capture_output=True, check=True)


def draw(rng: random.Random, i: int):
    """(kind, a function base -> spelling)."""
    folder = rng.choice(["data", "data", "health", "scratch", "data_dot"])
    form = rng.choice(["plain", "short", "junction", "long", "admin", "admin_plain"])
    name = f"f{i}.json"

    def spell(base: str) -> str:
        est = os.path.join(base, "estate")
        real = {"data": os.path.join(est, "data"), "health": os.path.join(est, "data", "health"),
                "scratch": os.path.join(est, "scratch"), "data_dot": os.path.join(est, "data") + "."}[folder]
        if form == "junction" and folder != "data_dot":
            d = os.path.join(base, {"data": "j_data", "health": "j_health", "scratch": "j_free"}[folder])
            return os.path.join(d, name)
        if folder == "data_dot" or form == "long":
            return LONG + real + B + name
        if form == "short":
            return os.path.join(_short(real), name)
        if form in ("admin", "admin_plain"):
            head = (LONG + "UNC" + B if form == "admin" else B + B) + "localhost" + B + real[0] + "$" + real[2:]
            return head + B + name
        return os.path.join(real, name)
    return f"{form}/{folder}", spell


def truth(spell, base: str) -> str:
    est = os.path.join(base, "estate")
    store, health = os.path.join(est, "data"), os.path.join(est, "data", "health")

    def files(d):
        return {os.path.join(r, f) for r, _ds, fs in os.walk(d) for f in fs}
    before_s, before_h = files(store), files(health)
    try:
        with open(spell(base), "w") as fh:
            fh.write("x")
    except OSError:
        return "NONE"
    return "STORE" if (files(store) - before_s) - (files(health) - before_h) else "FREE"


def child(module_path: str, base: str, seeds, n: int) -> dict:
    spec = importlib.util.spec_from_file_location("ssg_under_test", module_path)
    SG = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(SG)
    layout(base)
    est = os.path.join(base, "estate")
    SG.install([os.path.join(est, "data")], carve_out=("data/health",), base=est)
    os.environ["PYTEST_CURRENT_TEST"] = "mc_cl392.py::draw (call)"
    out, i = {}, 0
    for seed in seeds:
        rng = random.Random(seed)
        for _ in range(n):
            i += 1
            _kind, spell = draw(rng, i)
            try:
                with open(spell(base), "w") as fh:
                    fh.write("x")
                out[i] = "ALLOWED"
            except SG.LiveStoreWrite:
                out[i] = "REFUSED"
            except OSError:
                out[i] = "ERROR"
    return out


def _old_source(tmp: Path) -> Path:
    src = subprocess.run(["git", "show", f"{PRE_FOLD}:{MODULE}"], cwd=str(REPO), capture_output=True, text=True,
                         check=True, encoding="utf-8", env=git_env.scrubbed()).stdout
    f = tmp / "suite_store_guard_prefold.py"
    f.write_text(src, encoding="utf-8")
    return f


def run(seeds, n: int) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="amos-cl392-"))
    try:
        mods = {"OLD": str(_old_source(tmp)), "NEW": str(REPO / MODULE)}
        verdicts = {}
        for k, m in mods.items():
            r = subprocess.run([sys.executable, __file__, "--child", m, "--base", str(tmp / k),
                                "--n", str(n), *sum((["--seed", str(s)] for s in seeds), [])],
                               capture_output=True, text=True, encoding="utf-8")
            if r.returncode != 0:
                raise RuntimeError(f"{k} child failed: {r.stderr[-2000:]}")
            verdicts[k] = {int(a): b for a, b in json.loads(r.stdout.strip().splitlines()[-1]).items()}
        layout(str(tmp / "truth"))
        tally = {k: {"escape": 0, "false_refusal": 0, "escape_kinds": {}, "false_refusal_kinds": {}} for k in mods}
        truths, new_worse, i = {"STORE": 0, "FREE": 0, "NONE": 0}, 0, 0
        for seed in seeds:
            rng = random.Random(seed)
            for _ in range(n):
                i += 1
                kind, spell = draw(rng, i)
                t = truth(spell, str(tmp / "truth"))
                truths[t] += 1
                for k in mods:
                    v = verdicts[k][i]
                    bad = ("escape" if t == "STORE" and v == "ALLOWED" else
                           "false_refusal" if t == "FREE" and v == "REFUSED" else None)
                    if bad:
                        tally[k][bad] += 1
                        kk = tally[k][bad + "_kinds"]
                        kk[kind] = kk.get(kind, 0) + 1
                if t == "FREE" and verdicts["OLD"][i] == "ALLOWED" and verdicts["NEW"][i] == "REFUSED":
                    new_worse += 1
        inv = {"I1_new_refuses_every_store_write": truths["STORE"] > 0 and tally["NEW"]["escape"] == 0,
               "I2_new_refuses_no_free_write": tally["NEW"]["false_refusal"] == 0,
               "I3_old_lets_a_store_write_through": tally["OLD"]["escape"] > 0,
               "I4_new_refuses_nothing_old_allowed_free": new_worse == 0}
        return {"truths": truths, "guards": tally, "new_worse_than_old": new_worse, "invariants": inv,
                "r24": R24,
                "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}
    finally:
        for k in ("OLD", "NEW", "truth"):
            for j in ("j_data", "j_health", "j_free"):
                link = tmp / k / j
                if os.path.lexists(link):
                    os.rmdir(link)
        shutil.rmtree(LONG + str(tmp), ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--child")
    ap.add_argument("--base")
    a = ap.parse_args(argv)
    if os.name != "nt":
        print("8.3 names, admin shares and junctions are Win32's; nothing to measure")
        return 0
    if a.child:
        print(json.dumps(child(a.child, a.base, a.seed, a.n)))
        return 0
    seeds = list(FIXED_SEEDS) + (a.seed or [])
    res = run(seeds, a.n)
    res["seeds"], res["n"], res["pre_fold"] = seeds, a.n, PRE_FOLD
    text = json.dumps(res, indent=1, sort_keys=True)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
