r"""F66 / CL-255 gate - does the in-place census REACH the writers it is meant to
count? Research note `research/R-CL255-census-reach.md`.

    py -3.14 scripts/mc_cl255_census_reach.py                 # the gate, fixed seeds
    py -3.14 scripts/mc_cl255_census_reach.py --seed 99       # plus one fresh seed
    py -3.14 scripts/mc_cl255_census_reach.py --record        # the dated record

Writes only with --record, through `gate_report.write_record`.

PLANTED ARM. A world is a set of generated sources (random names, path
spellings and directories), each a PLANT the census must count or a TWIN it
must not, scored under five designs:

  W0    HEAD's `in_place_writers` rule: `scripts/mc_*.py`, names the folder,
        `_WRITES`'s four verbs
  W1    W0 at every directory (reach only)
  W2    W1 with `_RECORD_VERBS` (Path.open, copy/move, replace/rename)
  BUILD W2 plus `argv_path_lines` for a source that never names the folder
        (`gate_report.record_writers`), and `redirect_records` for stdout records
  A_FILE BUILD with the argv leg at FILE level (any out-like argparse option or
        sys.argv index), the rule the first measurement used

Plants: a writer in tools/ or adaptive_apex/; Path.open("w"); shutil.copy and
os.replace onto a record; an argv path used directly, through an assignment
chain, and via sys.argv; a redirect-only gate. Twins: write_record (literal and
argv path); append mode; an argv value written as DATA into data/; an
exclusive create; a plain stdout report; a declared site; a writer under
tests/; a struck write in a comment. MEASURED, never required: three argv
flows the taint pass does not follow (a function's return, an object
attribute, a namespace passed as a parameter) - their recall is reported.

HISTORY ARM. Two real writers the old census missed, replayed on their own
commit's blobs: `scripts/cost_sensitivity_weekly.py` at 6868339 (it rewrote the
committed 2026-09-19 summary) and `scripts/mc_f70_data_acts.py` at the commit
before its source named the folder. BUILD must count both; W0 must miss both.

LIVE ARM. On the working tree: the old census is contained in the new one;
no declaration is stale; the live counts are printed against the frozen
backlogs.

INVARIANTS (fixed before the first run):
  I1 BUILD counts every plant of every required class, every seed.
  I2 BUILD counts no twin, every seed.
  I3 W0 misses at least one plant of each required class except P_mc_names
     (the gap is real on the plants, not only on the live tree).
  I4 A_FILE raises at least one false alarm on the twins (the file-level argv
     rule is refuted, so the site-level one is needed).
  I5 HISTORY: BUILD counts both historical writers; W0 counts neither.
  I6 LIVE: old census within the new; no stale declaration; the new census
     equals LEGACY_RECORD_WRITERS and the redirect list equals
     LEGACY_REDIRECT_RECORDS (the backlogs are what the tree holds).

DETERMINISM: seeds are arguments; no clock reaches a result.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report as g  # noqa: E402

FIXED_SEEDS = (20261015, 7, 739539)
WORLDS = 40
RECORD = REPO / "artifacts" / "mc_cl255_census_reach_2026-10-15.json"
REQUIRED = ("P_dir", "P_mc_names", "P_open", "P_nested_open", "P_copy", "P_replace", "P_argv",
            "P_argv_chain", "P_argv_nested", "P_sysargv", "P_redirect", "P_const_chain", "P_unresolved")
MEASURED = ("M_return", "M_attr", "M_param")
TWINS = ("T_routed", "T_routed_argv", "T_append", "T_argv_data", "T_outflag_data", "T_const_elsewhere", "T_exclusive",
         "T_stdout_plain", "T_declared", "T_tests", "T_comment")

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["every P_* plant under BUILD (I1)", "W0 on the plants outside its reach (I3)",
            "A_FILE on the twins (I4)", "W0 on the two historical writers (I5)"],
    "green": ["every T_* twin under BUILD (I2)"],
    "same_path": "plant and twin are generated from one world's random names into one sources map; "
                 "only the write differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}

HIST = {"scripts/cost_sensitivity_weekly.py": "6868339"}


# ------------------------------------------------------------- generation --

def _name(r: random.Random, k=6) -> str:
    import keyword
    while True:
        n = "".join(r.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(k))
        if not keyword.iskeyword(n) and n not in ("re", "os", "sys", "json", "ap"):
            return n


def _rec(r: random.Random) -> str:
    sep = r.choice(["/", "/", "\\\\"])
    return f"artifacts{sep}{_name(r)}_2026-10-15.{r.choice(['json', 'jsonl', 'csv'])}"


def _parser(r, ns, opt):
    return (f"import argparse\nap = argparse.ArgumentParser()\nap.add_argument('--{opt}')\n"
            f"{ns} = ap.parse_args()\n")


def world(seed: int, i: int) -> dict:
    """{class: (relpath, source)} for one world."""
    r = random.Random(seed * 100003 + i)
    ns, opt, var, fh = _name(r, 1 + r.randrange(3)), r.choice(["out", "output", "dest", "artifact"]), \
        _name(r), _name(r, 2)
    rec = _rec(r)
    top = r.choice(["tools", "adaptive_apex/research", "scripts"])
    mcname = f"scripts/mc_{_name(r)}.py"
    w = {}
    w["P_dir"] = (f"{r.choice(['tools', 'adaptive_apex/health'])}/{_name(r)}.py",
                  f'import json\nOUT = "{rec}"\nwith open(OUT, "w") as {fh}:\n    json.dump({{}}, {fh})\n')
    w["P_mc_names"] = (mcname, f'import json\nopen("{rec}", "w").write("x")\n')
    w["P_open"] = (f"{top}/{_name(r)}.py",
                   f'from pathlib import Path\nwith Path("{rec}").open("w") as {fh}:\n    {fh}.write("x")\n')
    w["P_nested_open"] = (f"{top}/{_name(r)}.py",
                          f'import os\n{var.upper()}_DIR = "artifacts/{_name(r)}"\n'
                          f'open(os.path.join({var.upper()}_DIR, f"{{1}}.json"), "w").write("x")\n')
    w["P_argv_nested"] = (f"{top}/{_name(r)}.py", _parser(r, ns, opt) +
                          f'import os, json\nwith open(os.path.join({ns}.{opt}, f"{{2}}.json"), "w") as {fh}:\n'
                          f'    json.dump({{}}, {fh})\n')
    w["P_const_chain"] = (f"{top}/{_name(r)}.py",
                          f'from pathlib import Path\nREPO = Path(__file__).resolve().parents[1]\n'
                          f'{var.upper()} = REPO / "artifacts" / "{_name(r)}"\n'
                          f'({var.upper()} / "r.json").write_text("x", encoding="utf-8")\n')
    w["P_unresolved"] = (f"{top}/{_name(r)}.py",
                         f'# names artifacts\nfrom elsewhere import {var.upper()}\n'
                         f'open({var.upper()}, "w").write("x")\n')
    w["P_copy"] = (f"{top}/{_name(r)}.py",
                   f'import shutil\nshutil.{r.choice(["copy", "copy2", "copyfile", "move"])}("tmp.json", "{rec}")\n')
    w["P_replace"] = (f"{top}/{_name(r)}.py",
                      f'import os\n{var.upper()} = "{rec}"\nos.{r.choice(["replace", "rename"])}("t.part", {var.upper()})\n')
    w["P_argv"] = (f"{top}/{_name(r)}.py", _parser(r, ns, opt) +
                   r.choice([f'open({ns}.{opt}, "w").write("x")\n',
                             f'from pathlib import Path\nPath({ns}.{opt}).write_text("x")\n']))
    w["P_argv_chain"] = (f"{top}/{_name(r)}.py", _parser(r, ns, opt) +
                         f'from pathlib import Path\nbase = Path({ns}.{opt})\n{var} = base / "r.json"\n'
                         f'{var}.write_text("x", encoding="utf-8")\n')
    w["P_sysargv"] = (f"{top}/{_name(r)}.py",
                      f'import json, sys\njson.dump({{}}, open(sys.argv[{1 + r.randrange(2)}], "w"))\n')
    w["P_redirect"] = (f"scripts/mc_{_name(r)}.py",
                       f'"""A gate. {r.choice(["Output:", "Writes", "py -3.14 x.py >"])} {rec}."""\n'
                       f'import json, sys\nres = {{}}\n'
                       + r.choice(["json.dump(res, sys.stdout, indent=1)\n", "print(json.dumps(res))\n"]))
    w["M_return"] = (f"{top}/{_name(r)}.py", _parser(r, ns, opt) +
                     f'def where():\n    return {ns}.{opt}\nopen(where(), "w").write("x")\n')
    w["M_attr"] = (f"{top}/{_name(r)}.py", _parser(r, ns, opt) +
                   f'class C: pass\ncfg = C()\ncfg.p = {ns}.{opt}\nopen(cfg.p, "w").write("x")\n')
    w["M_param"] = (f"{top}/{_name(r)}.py",
                    f'import argparse\ndef run(o):\n    open(o.{opt}, "w").write("x")\n'
                    f'ap = argparse.ArgumentParser()\nap.add_argument("--{opt}")\nrun(ap.parse_args())\n')
    w["T_routed"] = (mcname.replace(".py", "_r.py"),
                     f'from adaptive_apex.governance import gate_report\ngate_report.write_record("x", "{rec}")\n')
    w["T_routed_argv"] = (f"{top}/{_name(r)}.py", _parser(r, ns, opt) +
                          f'from adaptive_apex.governance.gate_report import write_record\n'
                          f'write_record("x", {ns}.{opt})\n')
    w["T_append"] = (f"{top}/{_name(r)}.py", f'open("{rec}", "a").write("x\\n")\n')
    w["T_argv_data"] = (f"{top}/{_name(r)}.py", _parser(r, ns, "seed") +
                        f'import json\njson.dump({{"seed": {ns}.seed}}, open("data/{_name(r)}.json", "w"))\n')
    w["T_outflag_data"] = (f"{top}/{_name(r)}.py",
                           f'import argparse, json\nap = argparse.ArgumentParser()\n'
                           f'ap.add_argument("--{r.choice(["json", "output", "write"])}", action="store_true")\n'
                           f'{ns} = ap.parse_args()\njson.dump({{}}, open("data/{_name(r)}.json", "w"))\n')
    w["T_const_elsewhere"] = (f"{top}/{_name(r)}.py",
                              f'"""Cites artifacts/{_name(r)}.json as evidence."""\nimport os\n'
                              f'from pathlib import Path\nREPO = Path(__file__).resolve().parents[1]\n'
                              f'{var.upper()} = REPO / "data" / "{_name(r)}.json"\n'
                              f'with open({var.upper()}, "w", encoding="utf-8") as {fh}:\n'
                              f'    import json\n    json.dump({{}}, {fh})\n'
                              f'VAULT = Path(os.path.expanduser("~")) / "vault" / "x.md"\n'
                              f'VAULT.write_bytes(b"x")\n')
    w["T_exclusive"] = (f"{top}/{_name(r)}.py", _parser(r, ns, opt) + f'open({ns}.{opt}, "x").write("x")\n')
    w["T_stdout_plain"] = (f"scripts/mc_{_name(r)}.py",
                           '"""A report printed to the terminal."""\nimport json\nprint(json.dumps({}))\n')
    dpath = f"tools/{_name(r)}.py"
    w["T_declared"] = (dpath, f'open("{rec}", "w").write("x")\n')
    w["T_tests"] = (f"tests/test_{_name(r)}.py", f'open("{rec}", "w").write("x")\n')
    w["T_comment"] = (f"{top}/{_name(r)}.py", f'# was: open("{rec}", "w") - struck\nx = 1\n')
    return w


# ---------------------------------------------------------------- designs --

def w0(rel, s):
    return bool(re.fullmatch(r"scripts/mc_[^/]*\.py", rel)) and "artifacts" in s and bool(g.write_sites(s))


def w1(rel, s):
    return "artifacts" in s and bool(g.write_sites(s))


def _regex_sites(s):
    """write_sites plus `_RECORD_VERBS` lines - the census's LINE PATTERNS
    without the syntax tree (W2's rule)."""
    out = {n for n, _ in g.write_sites(s)}
    for n, line in enumerate(s.splitlines(), 1):
        if g._RECORD_VERBS.search(line.split("#", 1)[0]):
            out.add(n)
    return out


def w2(rel, s):
    return "artifacts" in s and bool(_regex_sites(s))


_OUTARG = re.compile(r"add_argument\(\s*[\"']--?[\w-]*(?:out|output|dest|artifact|path|json)[\w-]*[\"']")


def a_file(rel, s):
    """The first measurement's FILE-level argv rule, as it was run: line
    patterns only, and any out-like option or sys.argv index in the file."""
    if "artifacts" in s:
        return bool(_regex_sites(s))
    return bool(_regex_sites(s)) and bool(_OUTARG.search(s) or "sys.argv" in s)


def scope(rel):
    return not rel.startswith(("tests/", "legend/", "legacy/", "artifacts/"))


def run_world(seed, i):
    w = world(seed, i)
    src = {rel: s for rel, s in w.values()}
    decl = {w["T_declared"][0]: {t: "planted declaration" for _, t in g.record_sites(w["T_declared"][1])}}
    saved = dict(g.NON_RECORD_SITES)
    g.NON_RECORD_SITES.update(decl)
    try:
        build = set(g.record_writers(sources=src)) | set(g.redirect_records(sources=src))
    finally:
        g.NON_RECORD_SITES.clear()
        g.NON_RECORD_SITES.update(saved)
    res = {}
    for cls, (rel, s) in w.items():
        undecl = rel not in decl
        res[cls] = {
            "BUILD": rel in build,
            "W0": scope(rel) and undecl and w0(rel, s),
            "W1": scope(rel) and undecl and w1(rel, s),
            "W2": scope(rel) and undecl and w2(rel, s),
            "A_FILE": scope(rel) and undecl and (a_file(rel, s) or rel in g.redirect_records(sources={rel: s})),
        }
    return res


def arm_planted(seeds, worlds):
    tally = {}
    for seed in seeds:
        for i in range(worlds):
            for cls, d in run_world(seed, i).items():
                t = tally.setdefault(cls, {k: 0 for k in d})
                for k, v in d.items():
                    t[k] += int(v)
    n = len(seeds) * worlds
    return {"n_per_class": n, "counted": tally}


# ---------------------------------------------------------------- history --

def _blobs(sha):
    names = subprocess.run(["git", "ls-tree", "-r", "--name-only", sha], cwd=REPO, capture_output=True,
                           text=True, check=True).stdout.split()
    return [n for n in names if n.endswith(".py")]


def _show(sha, rel):
    return subprocess.run(["git", "show", f"{sha}:{rel}"], cwd=REPO, capture_output=True
                          ).stdout.decode("utf-8", "replace")


def f70_unnamed_commit():
    """The newest commit at which `scripts/mc_f70_data_acts.py` existed and
    never named the folder, if any."""
    shas = subprocess.run(["git", "log", "--format=%h", "--", "scripts/mc_f70_data_acts.py"], cwd=REPO,
                          capture_output=True, text=True).stdout.split()
    for sha in shas:
        s = _show(sha, "scripts/mc_f70_data_acts.py")
        if s and "artifacts" not in s:
            return sha
    return None


def arm_history():
    cases = dict(HIST)
    f70 = f70_unnamed_commit()
    if f70:
        cases["scripts/mc_f70_data_acts.py"] = f70
    out = {}
    for rel, sha in cases.items():
        s = _show(sha, rel)
        out[rel] = {"commit": sha,
                    "BUILD": rel in g.record_writers(sources={rel: s}),
                    "W0": w0(rel, s)}
    return out


# ------------------------------------------------------------------- live --

def arm_live():
    new = set(g.record_writers())
    old = {"scripts/" + n for n in g.in_place_writers()}
    red = set(g.redirect_records())
    return {"old": len(old), "new": len(new), "old_within_new": sorted(old - new) == [],
            "stale": g.stale_site_declarations(),
            "frozen_writers": len(g.LEGACY_RECORD_WRITERS),
            "grown": sorted(new - g.LEGACY_RECORD_WRITERS), "left": sorted(g.LEGACY_RECORD_WRITERS - new),
            "redirect": sorted(red), "redirect_grown": sorted(red - g.LEGACY_REDIRECT_RECORDS),
            "redirect_left": sorted(g.LEGACY_REDIRECT_RECORDS - red)}


# ---------------------------------------------------------------- verdict --

def verdict(p, h, live):
    c, n = p["counted"], p["n_per_class"]
    checks = {
        "I1_build_counts_every_plant": all(c[k]["BUILD"] == n for k in REQUIRED),
        "I2_build_counts_no_twin": all(c[k]["BUILD"] == 0 for k in TWINS),
        "I3_w0_misses_outside_its_reach": all(c[k]["W0"] < n for k in REQUIRED if k != "P_mc_names"),
        "I4_file_level_argv_false_alarms": sum(c[k]["A_FILE"] for k in TWINS) > 0,
        "I5_history": len(h) >= 1 and all(v["BUILD"] and not v["W0"] for v in h.values()),
        "I6_live": live["old_within_new"] and not live["stale"] and not live["grown"] and not live["left"]
                   and not live["redirect_grown"] and not live["redirect_left"],
    }
    return checks


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    p = arm_planted(seeds, a.worlds)
    h = arm_history()
    live = arm_live()
    checks = verdict(p, h, live)
    green = all(checks.values())
    res = {"seeds": seeds, "worlds": a.worlds, "planted": p,
           "measured_misses": {k: p["counted"][k]["BUILD"] for k in MEASURED},
           "history": h, "live": live, "checks": checks, "verdict": "GREEN" if green else "RED", "r24": R24}
    print(json.dumps(res, indent=1, default=str))
    print("VERDICT", res["verdict"], "failed:", [k for k, v in checks.items() if not v])
    if a.record:
        g.write_record(json.dumps(res, indent=1, sort_keys=True, default=str), RECORD)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
