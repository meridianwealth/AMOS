"""F69 / CL-211's gate — which python process IS a managed loop, judged by the
interpreter itself.

WHAT THIS MEASURES, AND WHY THE ORACLE IS THE INTERPRETER
=========================================================
CL-211: the ghost walker killed any python process whose command line merely
CONTAINED a loop script's name. The fix (`adaptive_apex/runtime/
process_identity.py`) reads the command line by CPython's own grammar. A gate
that checked that rule against a second hand-written parser would be checking
one reading of the docs against another. So every world here is RUN: a temp
tree holds stub copies of every `daemon_manager.LOOPS` script that print the
file the interpreter actually executed as `__main__` and the arguments that
reached `sys.argv`; the truth is what the real interpreter did, and each rule
is scored against it.

  I1  the real rule agrees with the interpreter on every world (no false
      kill, no miss) when the working directory is readable;
  I2  with the working directory UNREADABLE the real rule never names a
      process a loop that the interpreter did not run as one (it may say
      UNRESOLVED; it may never say LOOP wrongly);
  I3  TIME OF USE: a pid whose command line or create time changed between
      listing and kill is refused;
  I4  LIVE: real processes in a temp tree — two ghosts (absolute and
      relative path) are listed and killed with a record; the row's own
      measured case, a loop path passed as an argument and a copy tree's
      loop are left running; and the LIVE tree's walker lists none of them.

Rules compared on the same worlds (the table is in the report): HEAD's
substring pattern (read from `scripts/daemon_manager.py`'s own source), a
naive "first argument without a dash is the script", a basename-only anchor,
relative paths read against ROOT instead of the process's directory, and no
standing-mode check. Each is also a PLANT: it replaces the real rule.

Usage:
    py -3.14 scripts/mc_f69_ghost_identity.py
    py -3.14 scripts/mc_f69_ghost_identity.py --worlds 120 --recorded-on 2026-10-13 --write
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as _dt
import importlib.util
import json
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from adaptive_apex.runtime import process_identity as PI          # noqa: E402

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "--plant-substring: HEAD's unanchored pattern as the identity rule: "
        "the row's own case and a -c string literal are named loops (I1, I4)",
        "--plant-first-nondash: the first dash-less argument taken as the "
        "script: -W ignore / -X utf8 read 'ignore'/'utf8' as the script and "
        "miss a real ghost (I1)",
        "--plant-basename: the script's file name compared without ROOT: a "
        "copy tree's loop is named this tree's (I1)",
        "--plant-assume-root: a relative script read against ROOT when the "
        "working directory is unreadable: a loop run from another tree is "
        "named this one's (I2)",
        "--plant-no-standing: the --continuous mode ignored: a one-shot run "
        "of a loop script is a ghost (I1)",
        "--plant-no-recheck: no time-of-use check: a reused pid is killed (I3)",
    ],
    "green": [
        "I1/I2 the same worlds through process_identity.loop_of: zero "
        "disagreements with the interpreter, zero false LOOP when blind",
        "I3 the same changed-pid pairs through process_identity.same_process: "
        "each refused",
        "I4 the same live processes through daemon_manager._unmanaged and "
        "clear_unmanaged: exactly the two ghosts listed, killed and recorded",
    ],
    "same_path": (
        "every rule, plant or real, is called with the same (argv, cwd, root, "
        "LOOPS) on the same worlds and scored against the same interpreter "
        "run; the live leg runs the real daemon_manager with ROOT redirected, "
        "differing only in which identity rule it calls"
    ),
    "seeds": {"fixed": [7, 11], "fresh": "the run day"},
}

LOOPS = None          # filled from scripts/daemon_manager.py at run time
STUB = (
    "import json, os, sys, time\n"
    "print(json.dumps({'main': os.path.realpath(__file__), 'argv': sys.argv[1:]}))\n"
    "sys.stdout.flush()\n"
    "if os.environ.get('F69_SLEEP') and '--continuous' in sys.argv:\n"
    "    time.sleep(120)\n"
    "elif os.environ.get('F69_SLEEP') and len(sys.argv) == 1:\n"
    "    time.sleep(120)\n"
)
CODE = "import json, sys; x = {lit!r}; print(json.dumps({{'main': None, 'argv': sys.argv[1:]}}))"


def _load_dm():
    spec = importlib.util.spec_from_file_location(
        "f69_daemon_manager", str(REPO / "scripts" / "daemon_manager.py"))
    dm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dm)
    return dm


def head_pattern() -> str:
    """HEAD's substring pattern, read from the manager's own source."""
    src = (REPO / "scripts" / "daemon_manager.py").read_text(encoding="utf-8")
    m = re.search(r"-match \"\s*\n?\s*\"'([^']+)' \}", src)
    return m.group(1).replace("\\\\", "\\")


# ─────────────────────────────────────────────────────────────── trees ─────
def build_trees(base: pathlib.Path) -> dict:
    root, other = base / "root", base / "other"
    for t in (root, other):
        (t / "scripts").mkdir(parents=True)
        (t / "scripts" / "__init__.py").write_text("", encoding="utf-8")
        (t / "tests").mkdir()
        (t / "tests" / "test_venue_fee_measure.py").write_text(STUB, encoding="utf-8")
        for argv, _log in LOOPS.values():
            (t / argv[0]).write_text(STUB, encoding="utf-8")
    return {"root": str(root), "other": str(other)}


# ──────────────────────────────────────────────────────────────── worlds ────
OPTS = [["-u"], ["-B"], ["-X", "utf8"], ["-Xutf8"], ["-W", "ignore"],
        ["-Wignore"], ["-uB"], ["-E"], ["-s"],
        ["--check-hash-based-pycs", "never"], ["-P"], ["-I"], ["-O"]]


def draw_world(rng: random.Random, trees: dict) -> dict:
    root, other = trees["root"], trees["other"]
    name = rng.choice(sorted(LOOPS))
    script = LOOPS[name][0][0]
    base = os.path.basename(script)
    opts = [t for o in rng.sample(OPTS, rng.randint(0, 3)) for t in o]
    tail = []
    if rng.random() < 0.6:
        tail.append("--continuous")
    if rng.random() < 0.4:
        tail += ["--run-on", "2026-10-13"]
    if rng.random() < 0.3:
        tail.append(rng.choice([script, os.path.join(root, script),
                                "tests/test_venue_fee_measure.py"]))
    if rng.random() < 0.2:
        tail += ["-k", base]
    rng.shuffle(tail)
    shape = rng.choice(["abs_root", "rel_root", "rel_root_odd", "rel_other",
                        "abs_other", "case_root", "test_file", "c_code",
                        "m_root", "m_other"])
    cwd = root
    if shape == "abs_root":
        iface = [os.path.join(root, script)]
    elif shape == "rel_root":
        iface = [script.replace("/", rng.choice(["/", "\\"]))]
    elif shape == "rel_root_odd":
        iface = ["./scripts/../" + script]
    elif shape == "rel_other":
        iface, cwd = [script], other
    elif shape == "abs_other":
        iface = [os.path.join(other, script)]
    elif shape == "case_root":
        iface = [os.path.join(root, script).upper()]
    elif shape == "test_file":
        iface = ["tests/test_venue_fee_measure.py"]
    elif shape == "c_code":
        iface = ["-c", CODE.format(lit=rng.choice([base, "x", script]))]
    elif shape == "m_root":
        iface = ["-m", "scripts." + base[:-3]]
    else:
        iface, cwd = ["-m", "scripts." + base[:-3]], other
    argv = [sys.executable] + opts + iface + tail
    return {"argv": argv, "cwd": cwd, "shape": shape}


def oracle(world: dict) -> dict:
    """What the interpreter actually ran, and the args that reached it."""
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONPATH", "PYTHONSAFEPATH", "PYTHONSTARTUP",
                        "F69_SLEEP")}
    p = subprocess.run(world["argv"], cwd=world["cwd"], env=env,
                       capture_output=True, text=True, timeout=60)
    main, args = None, []
    for line in p.stdout.splitlines()[::-1]:
        try:
            d = json.loads(line)
            main, args = d.get("main"), d.get("argv", [])
            break
        except ValueError:
            continue
    return {"main": main, "args": args, "rc": p.returncode}


def truth(world: dict, ran: dict, root: str):
    if not ran["main"]:
        return None
    key = PI._canon(ran["main"])
    for name, (argv, _log) in LOOPS.items():
        if key == PI._canon(os.path.join(root, argv[0])):
            if PI.STANDING_FLAG in argv and PI.STANDING_FLAG not in ran["args"]:
                return None
            return name
    return None


# ───────────────────────────────────────────────────────────────── rules ────
def rule_real(argv, cwd, root):
    i = PI.loop_of(argv, cwd, root, {k: v[0] for k, v in LOOPS.items()})
    return i.loop if i.verdict == PI.LOOP else None


def rule_substring(argv, cwd, root):
    m = re.search(head_pattern(), " ".join(argv))
    if not m:
        return None
    for name, (largv, _l) in LOOPS.items():
        if os.path.basename(largv[0]) == m.group(0):
            return name
    return None


def _anchor(path, cwd, root, args, *, basename_only=False):
    for name, (largv, _l) in LOOPS.items():
        if basename_only:
            hit = os.path.basename(path).lower() == os.path.basename(largv[0]).lower()
        else:
            hit = PI._canon(path) == PI._canon(os.path.join(root, largv[0]))
        if hit:
            if PI.STANDING_FLAG in largv and PI.STANDING_FLAG not in args:
                return None
            return name
    return None


def rule_first_nondash(argv, cwd, root):
    rest = list(argv[1:])
    for i, a in enumerate(rest):
        if a in ("-c", "-m"):
            return None
        if not a.startswith("-"):
            p = a if os.path.isabs(a) else os.path.join(cwd or root, a)
            return _anchor(p, cwd, root, rest[i + 1:])
    return None


def rule_basename(argv, cwd, root):
    t = PI.interpreter_target(argv)
    if t.kind != "script":
        return rule_real(argv, cwd, root)
    return _anchor(t.value, cwd, root, list(t.args), basename_only=True)


def rule_assume_root(argv, cwd, root):
    """As real, but a relative script is read against ROOT — only differs
    when the working directory is unreadable."""
    t = PI.interpreter_target(argv)
    if t.kind == "script" and not os.path.isabs(t.value) and cwd is None:
        return _anchor(os.path.join(root, t.value), root, root, list(t.args))
    return rule_real(argv, cwd, root)


def rule_no_standing(argv, cwd, root):
    loops = {k: [v[0][0]] for k, v in LOOPS.items()}        # flag dropped
    i = PI.loop_of(argv, cwd, root, loops)
    return i.loop if i.verdict == PI.LOOP else None


RULES = {"real": rule_real, "substring": rule_substring,
         "first_nondash": rule_first_nondash, "basename": rule_basename,
         "assume_root": rule_assume_root, "no_standing": rule_no_standing}
PLANT_RULE = {"plant_substring": "substring", "plant_first_nondash": "first_nondash",
              "plant_basename": "basename", "plant_assume_root": "assume_root",
              "plant_no_standing": "no_standing"}


def score(rows, rule, root, blind=False):
    fk = miss = 0
    examples = []
    for w, t in rows:
        got = rule(w["argv"], None if blind else w["cwd"], root)
        if got is not None and got != t:
            fk += 1
            if len(examples) < 3:
                examples.append({"kind": "false_kill", "shape": w["shape"],
                                 "argv": w["argv"][1:], "said": got, "truth": t})
        elif got is None and t is not None and not blind:
            miss += 1
            if len(examples) < 6:
                examples.append({"kind": "miss", "shape": w["shape"],
                                 "argv": w["argv"][1:], "truth": t})
    return {"false_kill": fk, "miss": miss, "examples": examples}


# ───────────────────────────────────────────────────────── I3 time of use ───
def i3_recheck(plant: bool) -> dict:
    same = (lambda a, b: (True, "planted")) if plant else PI.same_process
    a = PI.Proc(101, "python.exe", ("python.exe", "x/loop_tester.py", "--continuous"), "x", 1000.0)
    cases = {
        "argv_changed": (a, PI.Proc(101, "python.exe", ("python.exe", "-c", "pass"), "x", 1000.0)),
        "create_time_changed": (a, PI.Proc(101, "python.exe", a.argv, "x", 1999.0)),
        "gone": (a, None),
    }
    refused = {k: not same(b, n)[0] for k, (b, n) in cases.items()}
    kept = same(a, PI.Proc(101, "python.exe", a.argv, "x", 1000.0))[0]
    return {"refused": refused, "identical_kept": kept,
            "ok": all(refused.values()) and kept}


# ─────────────────────────────────────────────────────────────── I4 live ────
def i4_live(trees: dict, plant_rule) -> dict:
    root, other = trees["root"], trees["other"]
    env = dict(os.environ, F69_SLEEP="1")
    env.pop("PYTHONPATH", None)
    py = sys.executable
    loop_a = LOOPS["regime"][0][0] if "regime" in LOOPS else sorted(v[0][0] for v in LOOPS.values())[0]
    cont = [n for n, (a, _l) in LOOPS.items() if PI.STANDING_FLAG in a]
    loop_b = LOOPS[cont[0]][0][0] if cont else loop_a
    specs = {
        "ghost_abs": ([py, os.path.join(root, loop_a)], root, True),
        "ghost_rel": ([py, loop_b, "--continuous"], root, True),
        "row_case": ([py, "-c", "import time; time.sleep(120)",
                      "tests/test_venue_fee_measure.py"], root, False),
        "loop_path_as_arg": ([py, "-c", "import time; time.sleep(120)",
                              os.path.join(root, loop_b), "--continuous"], root, False),
        "copy_tree_loop": ([py, os.path.join(other, loop_b), "--continuous"], other, False),
    }
    procs = {k: subprocess.Popen(a, cwd=c, env=env, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL) for k, (a, c, _g) in specs.items()}
    try:
        time.sleep(2.0)
        dm = _load_dm()
        pid_dir = os.path.join(root, "data", "daemon")
        dm.ROOT, dm.PID_DIR, dm.LOOPS = root, pid_dir, dict(LOOPS)
        if plant_rule is not None:
            dm._identity_rule = plant_rule
        listed = set(dm._unmanaged())
        want = {procs[k].pid for k, (_a, _c, g) in specs.items() if g}
        real_dm = _load_dm()
        live_tree_listed = set(real_dm._unmanaged()) & {p.pid for p in procs.values()}
        cleared = set(dm.clear_unmanaged())
        time.sleep(0.5)
        alive = {k: procs[k].poll() is None for k in specs}
        rec_path = os.path.join(pid_dir, "ghost_kills.jsonl")
        recs = [json.loads(l) for l in open(rec_path, encoding="utf-8")] if os.path.exists(rec_path) else []
        killed_recorded = {r["pid"] for r in recs if r.get("action") == "killed"}
        ok = (listed == want and cleared == want and not live_tree_listed
              and all(alive[k] != g for k, (_a, _c, g) in specs.items())
              and killed_recorded == want)
        return {"ok": ok, "listed": sorted(listed), "wanted": sorted(want),
                "cleared": sorted(cleared), "alive_after": alive,
                "live_tree_listed": sorted(live_tree_listed),
                "kill_records": recs, "pids": {k: p.pid for k, p in procs.items()}}
    finally:
        for p in procs.values():
            if p.poll() is None:
                p.kill()


# ──────────────────────────────────────────────────────────────── main ──────
def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    global LOOPS
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=120, help="worlds per seed")
    ap.add_argument("--seeds", default="7,11")
    ap.add_argument("--recorded-on", default=None)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--skip-live", action="store_true")
    for p in list(PLANT_RULE) + ["plant_no_recheck"]:
        ap.add_argument("--" + p.replace("_", "-"), dest=p, action="store_true")
    a = ap.parse_args(argv)
    LOOPS = dict(_load_dm().LOOPS)
    if not PI.available():
        print("MC F69 ERROR: psutil is not importable; the working directory "
              "cannot be read, so the gate cannot run its real rule")
        return 2
    day = a.recorded_on or _dt.date.today().isoformat()
    seeds = [int(s) for s in a.seeds.split(",") if s.strip()]
    seeds.append(int(day.replace("-", "")))          # the fresh seed: the run day
    planted = [p for p in list(PLANT_RULE) + ["plant_no_recheck"] if getattr(a, p)]
    under_test = RULES["real"]
    for p in planted:
        if p in PLANT_RULE:
            under_test = RULES[PLANT_RULE[p]]

    base = pathlib.Path(tempfile.mkdtemp(prefix="f69_"))
    try:
        trees = build_trees(base)
        root = trees["root"]
        per_seed = {}
        ok = True
        for seed in seeds:
            rng = random.Random(seed)
            worlds = [draw_world(rng, trees) for _ in range(a.worlds)]
            with cf.ThreadPoolExecutor(8) as ex:
                ran = list(ex.map(oracle, worlds))
            rows = [(w, truth(w, r, root)) for w, r in zip(worlds, ran)]
            table = {n: score(rows, f, root) for n, f in RULES.items()}
            blind = {n: score(rows, f, root, blind=True)
                     for n, f in (("real", RULES["real"]), ("assume_root", RULES["assume_root"]))}
            t1 = score(rows, under_test, root)
            t2 = score(rows, under_test, root, blind=True)
            i1 = t1["false_kill"] == 0 and t1["miss"] == 0
            i2 = t2["false_kill"] == 0
            ok = ok and i1 and i2
            shapes = {}
            for w, t in rows:
                shapes.setdefault(w["shape"], [0, 0])
                shapes[w["shape"]][0 if t else 1] += 1
            per_seed[seed] = {"I1": i1, "I2": i2, "under_test": t1,
                              "under_test_blind": t2, "table": table,
                              "blind_table": blind, "shapes_loop_vs_not": shapes,
                              "loops_true": sum(1 for _w, t in rows if t),
                              "worlds": len(rows)}
            print(f"seed {seed}: {len(rows)} worlds, {per_seed[seed]['loops_true']} "
                  f"true loops; I1 {'ok' if i1 else 'FAIL'} I2 {'ok' if i2 else 'FAIL'}; "
                  + "; ".join(f"{n} fk={v['false_kill']} miss={v['miss']}" for n, v in table.items()))
        i3 = i3_recheck("plant_no_recheck" in planted)
        ok = ok and i3["ok"]
        print(f"I3 time of use: {'ok' if i3['ok'] else 'FAIL'} {i3['refused']}")
        i4 = None
        if not a.skip_live:
            plant_rule = None
            if any(p in PLANT_RULE for p in planted):
                pr = RULES[PLANT_RULE[[p for p in planted if p in PLANT_RULE][-1]]]

                def plant_rule(argv, cwd, root_, loops, _pr=pr):
                    name = _pr(list(argv or ()), cwd, root_)
                    return PI.Identity(PI.LOOP, name, "planted") if name else PI.Identity(PI.NOT_LOOP)
            i4 = i4_live(trees, plant_rule)
            ok = ok and i4["ok"]
            print(f"I4 live: {'ok' if i4['ok'] else 'FAIL'} listed={i4['listed']} "
                  f"wanted={i4['wanted']} alive_after={i4['alive_after']} "
                  f"live_tree_listed={i4['live_tree_listed']}")
    finally:
        shutil.rmtree(base, ignore_errors=True)

    verdict = "GREEN" if ok else "RED"
    report = {"gate": "mc_f69_ghost_identity", "recorded_on": day, "seeds": seeds,
              "worlds_per_seed": a.worlds, "planted": planted, "verdict": verdict,
              "per_seed": per_seed, "I3": i3, "I4": i4,
              "head_pattern": head_pattern()}
    from adaptive_apex.governance import gate_report
    rec = (f"artifacts/mc_f69_ghost_identity_{day}.json"
           if a.write and not planted else None)
    out = gate_report.write_report(report, "mc_f69_ghost_identity.json", record=rec)
    print(f"report: {out}")
    print(f"MC F69 GHOST-IDENTITY {verdict} — {len(seeds)} seeds x {a.worlds} worlds, "
          f"interpreter-judged; plants run: {len(planted)} ({', '.join(planted) or 'none'})")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
