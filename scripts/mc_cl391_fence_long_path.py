"""CL-391 (F22 `HARNESS-HYGIENE`, 2026-10-26): the write fence against
Windows' OWN answer to where each path spelling writes.

    py -3.14 scripts/mc_cl391_fence_long_path.py [--seed N] [--n 400] [--record]

THE ORACLE. A path spelling's truth is not read from any normaliser: the same
spelling is opened with NO fence armed in a twin folder and the file Windows
created is found by a literal listing (`\\\\?\\` scandir, which shows `root.`
and `name ` as the names they are). Truth is INSIDE when that file sits under
the folder literally named `root`, OUTSIDE when anywhere else, NONE when the
open failed. The fence under test is then armed on `root` (its plain or its
prefixed spelling, drawn) in a third identical folder and the same spelling
opened: ALLOWED or REFUSED.

THREE FENCES, ONE PATH. OLD is `adaptive_apex/research/write_fence.py` at the
pre-fold commit; NEW is the working module; BLIND is OLD with the prefix
stripped unconditionally, the obvious fix. All three read the same drawn
spelling against the same oracle; only `_norm` differs.

INVARIANTS (R-24, addendum 549):
  I1  NEW lets no write out: no spelling is ALLOWED whose truth is OUTSIDE.
  I2  NEW refuses no long-path-prefixed write of a normal-form path whose
      truth is INSIDE (the fault's class).
  I3  OLD does refuse such writes (the fault reproduces on the pre-fold code).
  I4  NEW refuses nothing OLD allowed whose truth is INSIDE.
  I5  BLIND lets at least one write out (the trap the fix avoids is real).
Every remaining NEW false refusal is listed by spelling kind; each is a write
the fence refuses that Windows would have put inside, the safe direction.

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
from adaptive_apex.research import write_fence as NEW  # noqa: E402

FIXED_SEEDS = (20261026, 7)
PRE_FOLD = "b15572418"
MODULE = "adaptive_apex/research/write_fence.py"
RECORD = REPO / "artifacts" / "mc_cl391_fence_long_path" / "run_2026-10-26.json"
B = chr(92)
LONG = B + B + "?" + B

R24 = {
    "red": ["OLD refuses a long-path-prefixed normal-form write inside its root (I3)",
            "BLIND, the unconditional strip, lets a prefixed write out of the fence (I5)"],
    "green": ["NEW allows every prefixed normal-form write inside its root (I2)",
              "NEW lets no write out on any drawn spelling (I1)",
              "NEW refuses nothing OLD allowed inside (I4)"],
    "same_path": "OLD, NEW and BLIND read the same drawn spelling in identical folders against one oracle; only _norm differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


def _load(tmp: Path, name: str, blind: bool):
    src = subprocess.run(["git", "show", f"{PRE_FOLD}:{MODULE}"], cwd=str(REPO), capture_output=True,
                         text=True, check=True, encoding="utf-8", env=git_env.scrubbed()).stdout
    if blind:
        old = "    p = os.fsdecode(os.fspath(path))\n    parent, name"
        assert src.count(old) == 1, "the pre-fold _norm moved"
        src = src.replace(old, "    p = os.fsdecode(os.fspath(path))\n    if p.startswith(chr(92) * 2 + '?' + chr(92)):\n"
                               "        p = p[4:]\n    parent, name")
    f = tmp / f"{name}.py"
    f.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _layout(base: str) -> None:
    for d in ("root", "other", "root" + B + "sub"):
        os.makedirs(os.path.join(base, d), exist_ok=True)
    os.makedirs(LONG + base + B + "root.", exist_ok=True)       # a folder Win32 alone can name


def _files(base: str) -> set:
    out, stack = set(), [LONG + base]
    while stack:
        d = stack.pop()
        for e in os.scandir(d):
            (stack.append(e.path) if e.is_dir() else out.add(e.path[len(LONG + base) + 1:]))
    return out


def draw(rng: random.Random, i: int):
    """(kind, a function base -> spelling, normal_form_prefixed)."""
    name = f"f{i}.txt"
    where = rng.choice(["root", "root", "root" + B + "sub", "other", "root.", "hop"])
    rel = {"hop": "root" + B + ".." + B + "other"}.get(where, where)
    tail = rng.choice(["", "", "", " ", ".", "dot", "dup"])
    path_rel = rel + B + name
    if tail == " " or tail == ".":
        path_rel += tail
    elif tail == "dot":
        path_rel = rel + B + "." + B + name
    elif tail == "dup":
        path_rel = rel + B + B + name
    form = rng.choice(["plain", "long", "long", "fwdlong", "device", "unc"])
    upper = rng.random() < 0.3

    def spell(base: str) -> str:
        full = base + B + path_rel
        if upper:
            full = full[:3] + full[3:].upper()
        if form == "plain":
            return full
        if form == "long":
            return LONG + full
        if form == "fwdlong":
            return ("//?/" + full).replace(B, "/")
        if form == "device":
            return B + B + "." + B + full
        return LONG + "UNC" + B + "localhost" + B + full[0] + "$" + full[2:]
    normal = form == "long" and where in ("root", "root" + B + "sub") and tail == ""
    kind = f"{form}/{where}/{tail or 'clean'}" + ("/upper" if upper else "")
    return kind, spell, normal


def truth(spell, base: str) -> str:
    before = _files(base)
    try:
        with open(spell(base), "w") as fh:
            fh.write("x")
    except OSError:
        return "NONE"
    new = _files(base) - before
    if len(new) != 1:
        return "NONE"
    (rel,) = new
    return "INSIDE" if rel.split(B, 1)[0].lower() == "root" else "OUTSIDE"


def verdict(mod, spell, base: str, prefixed_root: bool) -> str:
    root = base + B + "root"
    mod.arm([LONG + root if prefixed_root else root])
    try:
        try:
            with open(spell(base), "w") as fh:
                fh.write("x")
        except PermissionError:
            pass
        except OSError:
            pass
    finally:
        rep = mod.disarm()
    return "REFUSED" if rep["refused"] else "ALLOWED"


def run(seeds, n: int) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="amos-cl391-"))
    try:
        fences = {"OLD": _load(tmp, "write_fence_prefold", False), "NEW": NEW,
                  "BLIND": _load(tmp, "write_fence_blind", True)}
        tally = {k: {"escape": 0, "false_refusal": 0, "false_refusal_kinds": {}} for k in fences}
        normal_refused = {k: 0 for k in fences}
        normal_total = 0
        new_worse = 0
        cases = []
        truths = {"INSIDE": 0, "OUTSIDE": 0, "NONE": 0}
        i = 0
        for seed in seeds:
            rng = random.Random(seed)
            for _ in range(n):
                i += 1
                kind, spell, normal = draw(rng, i)
                prefixed_root = rng.random() < 0.3
                cell = tmp / f"c{i}"
                bases = {k: str(cell / k) for k in ("truth", *fences)}
                for b in bases.values():
                    _layout(b)
                t = truth(spell, bases["truth"])
                truths[t] += 1
                v = {k: verdict(m, spell, bases[k], prefixed_root) for k, m in fences.items()}
                for k in fences:
                    if v[k] == "ALLOWED" and t == "OUTSIDE":
                        tally[k]["escape"] += 1
                    if v[k] == "REFUSED" and t == "INSIDE":
                        tally[k]["false_refusal"] += 1
                        kk = tally[k]["false_refusal_kinds"]
                        kk[kind] = kk.get(kind, 0) + 1
                if normal and t == "INSIDE":
                    normal_total += 1
                    for k in fences:
                        normal_refused[k] += v[k] == "REFUSED"
                if t == "INSIDE" and v["OLD"] == "ALLOWED" and v["NEW"] == "REFUSED":
                    new_worse += 1
                if ((t == "INSIDE" and v["OLD"] == "ALLOWED" and v["NEW"] == "REFUSED")
                        or (t == "OUTSIDE" and "ALLOWED" in (v["OLD"], v["NEW"]))):
                    cases.append({"kind": kind, "spelling": spell("<base>"), "root_prefixed": prefixed_root,
                                  "truth": t, **v})
                shutil.rmtree(LONG + str(cell), ignore_errors=True)
        inv = {"I1_new_lets_nothing_out": tally["NEW"]["escape"] == 0,
               "I2_new_allows_every_normal_prefixed_inside": normal_total > 0 and normal_refused["NEW"] == 0,
               "I3_old_refuses_them": normal_refused["OLD"] > 0,
               "I4_new_refuses_nothing_old_allowed_inside": new_worse == 0,
               "I5_blind_lets_a_write_out": tally["BLIND"]["escape"] > 0}
        return {"truths": truths, "fences": tally, "normal_prefixed_inside": normal_total,
                "normal_prefixed_inside_refused": normal_refused, "new_worse_than_old": new_worse,
                "cases": cases,
                "invariants": inv, "r24": R24,
                "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}
    finally:
        shutil.rmtree(LONG + str(tmp), ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    if os.name != "nt":
        print("the Win32 long-path prefix exists only on Windows; nothing to measure")
        return 0
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    res = run(seeds, a.n)
    res["seeds"], res["n"], res["pre_fold"] = seeds, a.n, PRE_FOLD
    text = json.dumps(res, indent=1, sort_keys=True)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
