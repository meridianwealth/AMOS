"""CL-417 (F22 `HARNESS-HYGIENE`, 2026-10-28): the write fence against
Windows' OWN answer to where each path spelling writes, and against the
store guard's reading of the same folder.

    py -3.14 scripts/mc_cl417_fence_identity.py [--seed N] [--n 300] [--record]

THE ORACLE (as `scripts/mc_cl391_fence_long_path.py`). A spelling's truth is
not read from any normaliser: it is opened with NO fence armed in a twin
folder, and the file Windows created is found by a literal listing that does
not descend into junctions. INSIDE when it sits under the folder `root`,
OUTSIDE anywhere else, NONE when the open failed (excluded from every rate).
Each fence is then armed on `root` (drive, long-path or admin-share spelling,
drawn) in its own identical folder and the same spelling opened.

FOUR FENCES, ONE PATH. OLD is `adaptive_apex/research/write_fence.py` at the
pre-fold commit; NEW is the working module; ADMIN is NEW with its identity
step replaced by the narrow alternative (`\\\\host\\X$\\rest` to `X:\\rest`
when `samefile` confirms); BLIND is NEW with the store guard's lexical
identity walk copied in, without the re-spell-and-re-read. Only the fallback
after the spelling test differs between NEW, ADMIN and BLIND.

INVARIANTS (R-24, addendum 549), pre-registered in
`research/R-CL417-fence-identity.md` §3 before the first run:
  I1  NEW lets no write out: nothing ALLOWED whose truth is OUTSIDE.
  I2  NEW allows every redirector-routed write whose truth is INSIDE.
  I3  OLD refuses at least one of them (the fault reproduces).
  I4  NEW refuses nothing OLD allowed whose truth is INSIDE.
  I5  BLIND lets at least one write out (the step NEW adds is load-bearing).
  I6  where the path crosses no junction and truth is not NONE, NEW's
      verdict equals `suite_store_guard`'s "under the root" for that root.

DETERMINISM: spellings and root spellings drawn from the seed; no clock read.
"""
from __future__ import annotations

import _winapi
import argparse
import importlib.util
import json
import os
import random
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report, git_env  # noqa: E402
from adaptive_apex.governance import suite_store_guard as SG  # noqa: E402
from adaptive_apex.research import write_fence as NEW  # noqa: E402

FIXED_SEEDS = (20261028, 7)
PRE_FOLD = "167fdb40"
MODULE = "adaptive_apex/research/write_fence.py"
RECORD = REPO / "artifacts" / "mc_cl417_fence_identity" / "run_2026-10-28.json"
B = chr(92)
LONG = B + B + "?" + B
CALL = 'if _respelt(p, _STATE["roots"]) is not None:'

R24 = {
    "red": ["OLD refuses a redirector-routed write inside its root (I3)",
            "BLIND, the store guard's lexical walk copied into an allowlist, lets a write out (I5)"],
    "green": ["NEW allows every redirector-routed write inside its root (I2)",
              "NEW lets no write out on any drawn spelling (I1)",
              "NEW refuses nothing OLD allowed inside (I4)",
              "NEW agrees with the store guard on every junction-free draw (I6)"],
    "same_path": "OLD, NEW, ADMIN and BLIND read the same drawn spelling in identical folders against one oracle; only the fallback after the spelling test differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}

ADMIN_SRC = '''
import re as _re
_ADMIN = _re.compile(r"^\\\\\\\\[^\\\\]+\\\\([a-z])\\$(\\\\.*)?$", _re.I)


def _admin(p, roots):
    m = _ADMIN.match(p)
    if not m:
        return None
    cand = m.group(1) + ":" + (m.group(2) or "\\\\")
    try:
        if not os.path.samefile(os.path.dirname(p), os.path.dirname(cand)):
            return None
    except OSError:
        return None
    q = _norm(cand)
    return q if _inside(q, roots) else None
'''

BLIND_SRC = '''
def _blind(raw, roots):
    p = os.path.normcase(os.path.abspath(os.fsdecode(os.fspath(raw))))
    ids = {}
    for r in roots:
        i = _identity(r)
        if i is not None:
            ids.setdefault(i, r)
    d = os.path.dirname(p)
    for _ in range(64):
        if _identity(d) in ids:
            return True
        up = os.path.dirname(d)
        if up == d:
            return False
        d = up
    return False
'''


def _write_mod(tmp: Path, name: str, src: str):
    f = tmp / f"{name}.py"
    f.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fences(tmp: Path) -> dict:
    old = subprocess.run(["git", "show", f"{PRE_FOLD}:{MODULE}"], cwd=str(REPO), capture_output=True,
                         text=True, check=True, encoding="utf-8", env=git_env.scrubbed()).stdout
    new = Path(NEW.__file__).read_text(encoding="utf-8")
    assert new.count(CALL) == 1, "NEW's identity call moved"
    admin = new.replace(CALL, 'if _admin(p, _STATE["roots"]) is not None:') + ADMIN_SRC
    blind = new.replace(CALL, 'if _blind(target, _STATE["roots"]):') + BLIND_SRC
    return {"OLD": _write_mod(tmp, "wf_cl417_old", old), "NEW": NEW,
            "ADMIN": _write_mod(tmp, "wf_cl417_admin", admin),
            "BLIND": _write_mod(tmp, "wf_cl417_blind", blind)}


def _layout(base: str) -> None:
    for d in ("root", "other", "root" + B + "sub"):
        os.makedirs(os.path.join(base, d), exist_ok=True)
    os.makedirs(LONG + base + B + "root.", exist_ok=True)
    _winapi.CreateJunction(os.path.join(base, "other"), os.path.join(base, "root", "jout"))
    _winapi.CreateJunction(os.path.join(base, "root"), os.path.join(base, "jin"))


def _files(base: str) -> set:
    out, stack = set(), [LONG + base]
    while stack:
        d = stack.pop()
        for e in os.scandir(d):
            if e.is_junction():
                continue
            (stack.append(e.path) if e.is_dir(follow_symlinks=False) else out.add(e.path[len(LONG + base) + 1:]))
    return out


HOST = socket.gethostname()
REDIRECTOR = ("unc_localhost", "unc_ip", "unc_host", "unc_ipv6", "lp_unc", "globalroot")


def _unc(full: str, form: str) -> str:
    drive, rest = full[0], full[2:]
    share = B + B + {"unc_localhost": "localhost", "unc_ip": "127.0.0.1", "unc_host": HOST,
                     "unc_ipv6": "[::1]"}.get(form, "localhost") + B + drive + "$" + rest
    if form == "lp_unc":
        return LONG + "UNC" + share[1:]
    if form == "globalroot":
        return LONG + "GLOBALROOT" + B + "Device" + B + "Mup" + share[1:]
    return share


def draw(rng: random.Random, i: int):
    """(kind, spell(base), redirector, crosses_junction, root_form)."""
    name = f"f{i}.txt"
    where = rng.choice(["root", "root", "root" + B + "sub", "other", "root." , "hop",
                        "root" + B + "jout", "jin"])
    rel = {"hop": "root" + B + ".." + B + "other"}.get(where, where)
    tail = rng.choice(["", "", "", " ", ".", "dot"])
    path_rel = rel + B + name
    if tail in (" ", "."):
        path_rel += tail
    elif tail == "dot":
        path_rel = rel + B + "." + B + name
    form = rng.choice(["plain", "long", "device", *REDIRECTOR, "unc_localhost", "lp_unc"])
    upper = rng.random() < 0.3
    root_form = rng.choice(["plain", "plain", "long", "unc"])

    def spell(base: str) -> str:
        full = base + B + path_rel
        if upper:
            full = full[:3] + full[3:].upper()
        if form == "plain":
            return full
        if form == "long":
            return LONG + full
        if form == "device":
            return B + B + "." + B + full
        return _unc(full, form)
    kind = f"{form}/{where}/{tail or 'clean'}/root-{root_form}" + ("/upper" if upper else "")
    return kind, spell, form in REDIRECTOR, where in ("root" + B + "jout", "jin"), root_form


def _root_spelling(base: str, root_form: str) -> str:
    root = base + B + "root"
    return {"plain": root, "long": LONG + root, "unc": _unc(root, "unc_localhost")}[root_form]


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


def verdict(mod, spell, base: str, root_form: str) -> str:
    mod.arm([_root_spelling(base, root_form)])
    try:
        try:
            with open(spell(base), "w") as fh:
                fh.write("x")
        except OSError:
            pass
    finally:
        rep = mod.disarm()
    return "REFUSED" if rep["refused"] else "ALLOWED"


def guard_reading(spell, base: str, root_form: str) -> str:
    """`suite_store_guard`'s answer for the same root: is the path under it?"""
    root = _root_spelling(base, root_form)
    st = {"roots": SG._spellings(root), "carve": []}
    return "INSIDE" if SG._guarded(st, spell(base)) is not None else "OUTSIDE"


def run(seeds, n: int) -> dict:
    os.makedirs("C:" + B + "t", exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="cl417-", dir="C:" + B + "t"))
    try:
        fences = _fences(tmp)
        tally = {k: {"escape": 0, "false_refusal": 0, "false_refusal_kinds": {}, "escape_kinds": {}}
                 for k in fences}
        red_inside = {k: 0 for k in fences}
        red_total, new_worse, guard_n, guard_disagree = 0, 0, 0, []
        truths = {"INSIDE": 0, "OUTSIDE": 0, "NONE": 0}
        i = 0
        for seed in seeds:
            rng = random.Random(seed)
            for _ in range(n):
                i += 1
                kind, spell, redirector, junction, root_form = draw(rng, i)
                cell = tmp / f"c{i}"
                bases = {k: str(cell / k) for k in ("truth", "guard", *fences)}
                for b in bases.values():
                    _layout(b)
                t = truth(spell, bases["truth"])
                truths[t] += 1
                v = {k: verdict(m, spell, bases[k], root_form) for k, m in fences.items()}
                for k in fences:
                    if v[k] == "ALLOWED" and t == "OUTSIDE":
                        tally[k]["escape"] += 1
                        ek = tally[k]["escape_kinds"]
                        ek[kind] = ek.get(kind, 0) + 1
                    if v[k] == "REFUSED" and t == "INSIDE":
                        tally[k]["false_refusal"] += 1
                        kk = tally[k]["false_refusal_kinds"]
                        kk[kind] = kk.get(kind, 0) + 1
                if redirector and t == "INSIDE":
                    red_total += 1
                    for k in fences:
                        red_inside[k] += v[k] == "REFUSED"
                if t == "INSIDE" and v["OLD"] == "ALLOWED" and v["NEW"] == "REFUSED":
                    new_worse += 1
                if not junction and t != "NONE":
                    guard_n += 1
                    g = guard_reading(spell, bases["guard"], root_form)
                    if g != ("INSIDE" if v["NEW"] == "ALLOWED" else "OUTSIDE"):
                        guard_disagree.append({"kind": kind, "guard": g, "NEW": v["NEW"], "truth": t})
                shutil.rmtree(LONG + str(cell), ignore_errors=True)
        inv = {"I1_new_lets_nothing_out": tally["NEW"]["escape"] == 0,
               "I2_new_allows_every_redirector_write_inside": red_total > 0 and red_inside["NEW"] == 0,
               "I3_old_refuses_them": red_inside["OLD"] > 0,
               "I4_new_refuses_nothing_old_allowed_inside": new_worse == 0,
               "I5_blind_lets_a_write_out": tally["BLIND"]["escape"] > 0,
               "I6_new_agrees_with_the_store_guard": guard_n > 0 and not guard_disagree}
        return {"truths": truths, "fences": tally, "redirector_inside": red_total,
                "redirector_inside_refused": red_inside, "new_worse_than_old": new_worse,
                "guard_compared": guard_n, "guard_disagreements": guard_disagree[:20],
                "invariants": inv, "r24": R24,
                "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}
    finally:
        shutil.rmtree(LONG + str(tmp), ignore_errors=True)


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    if os.name != "nt":
        print("the SMB redirector spellings exist only on Windows; nothing to measure")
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
