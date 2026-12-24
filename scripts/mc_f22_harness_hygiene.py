r"""F22 `HARNESS-HYGIENE` — the cluster's gate (CL-85, CL-86, CL-102, CL-112,
CL-156, CL-201): harnesses, tests and daemons that contaminate what they
measure, or measure the wrong thing.

    py -3.14 scripts/mc_f22_harness_hygiene.py [--arms FENCE,SEQ,FX,YAML,CLOSURE]
    py -3.14 scripts/mc_f22_harness_hygiene.py --record artifacts/mc_f22_harness_hygiene_<date>.json

A run writes a SCRATCH report; `artifacts/mc_f22_harness_hygiene.json` (the
record addendum F22 cites) is never rewritten, and `--record` refuses a path
that exists (CL-204).

FIVE ARMS. Each runs the REAL code on a healthy twin that must stay GREEN and
on plants that must go RED, on the same path; the verdict names how many
plants ran.

  FENCE    (CL-85)  the real `judge_survivor` on a planted series that passes
           every door, inside `write_fence`: the honest run must be refused
           nothing and keep its recorded verdict; a leak from a NON-loop
           module, a leak swallowed by a bare except, and an `os.replace`
           into the live tree must each be refused and recorded, and no live
           file may appear.
  SEQ      (CL-201) three processes call the emit counter 1,000 times each on
           a temporary charter: the current `_next_seq` may lose an update
           and may never fall by more than the number of callers; the FIRST
           VERSION, reproduced verbatim below as the plant, must fall.
  FX       (CL-156) four worlds — healthy, the original whole-map except, an
           fx failure that drops one non-fx block, one that alters one —
           judged by the differential relation (must be right on all four)
           and by the struck pinned count (recorded, to show what it missed).
           CL-1669: on two legs, the estate's live store (named NOT
           EVALUATED where the file is absent, never RED for it) and a
           fixture estate the arm writes itself, judged in every tree.
  YAML     (CL-102) the real `config/system.yaml`: the probe's edit must keep
           every comment while `safe_dump` keeps none; five traps must be
           refused; a seeded fuzz of 3,000 commented worlds must lose nothing.
  CLOSURE  (CL-86) every loop `daemon_manager.LOOPS` registers is imported in
           a fresh process and every first-party file that LOADED must be in
           its closure; the plant is the walker with the two CL-86 fixes
           removed, which must miss.

Artifact: `artifacts/mc_f22_harness_hygiene.json`. Determinism: fixed seeds;
the SEQ arm's interleaving is the OS scheduler's, so it asserts a bound,
never a count.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
#: F74 / CL-832: the system temp folder at import, before arm_fence points `tempfile` at a world's
#: scratch; the wrong-site plant (CL-464's I6) puts its source HERE, the pre-fold plant shape.
SYSTEM_TEMP = tempfile.gettempdir()
sys.path.insert(0, str(REPO))
ARTIFACT = REPO / "artifacts" / "mc_f22_harness_hygiene.json"

R24 = {
    "red": [
        "FENCE: a write from a non-loop module into data/loop_state during the real judge call",
        "FENCE: the same write swallowed by `except Exception: pass`",
        "FENCE: os.replace of a scratch file over a path in data/tester",
        "SEQ: the first `_next_seq` (truncate-then-write, reset on a failed read) under 3 callers",
        "FX: the whole-map except; an fx failure dropping one non-fx block; one altering one",
        "YAML: flow mapping, duplicate key, non-scalar target, absent intermediate, multi-line scalar",
        "CLOSURE: the walker without package __init__ files and without tools/ path loads",
    ],
    "green": [
        "FENCE: the honest planted judge call: 0 refused, verdict equal to its recorded row",
        "SEQ: the current `_next_seq`: no fall larger than the number of callers, no skip",
        "FX: the healthy world under the differential relation",
        "YAML: six real edits keep 176 of 176 comments; 3,000 fuzz worlds lose none",
        "CLOSURE: the current walker: every loaded file of every registered loop is watched",
    ],
    "same_path": "each plant runs the twin's own code path — the real judge call, the real "
                 "counter file protocol, the real cost_blocks_for, the real config, the real "
                 "loop imports — with exactly one defect introduced",
    "seeds": {"fixed": [20261009], "fresh": "the run day"},
}

SEED = 20261009


# ------------------------------------------------------------------ FENCE
def own_roots(scratch):
    """CL-464: the fence's allowed roots for one world - that world's scratch
    and nothing else. The temp folder used to be a root as well, so wherever
    the estate itself sat under it (the release gate's estate copies), every
    plant aimed at the estate's data/ landed inside an allowed root, was
    refused nothing and was WRITTEN. Measured 2026-11-03: the honest judge
    writes nothing under the temp folder outside its own scratch."""
    return [scratch]


def targets_inside_roots(targets, roots):
    """The plant targets an armed fence would ALLOW: each lies inside an
    allowed root as the fence itself reads it (its own `_norm` and `_inside`).
    A plant whose target is allowed cannot fire and would write the estate,
    so it is never run (CL-464)."""
    from adaptive_apex.research import write_fence as W
    rs = tuple(W._norm(r) for r in roots)
    return sorted(k for k, t in targets.items() if W._inside(W._norm(t), rs))


def caught_at_site(row, target):
    """CL-464: a plant world reads CAUGHT only AT ITS OWN SITE - its target
    (as the fence normalises it) is what was refused and nothing else was,
    the run is non-hermetic and no file appeared. A refusal elsewhere (a
    stray write into another world's scratch, the plant's own temp source)
    is not this plant being caught, and a world never planted is not."""
    if row.get("verdict") == "NOT PLANTED":
        return False
    paths = row.get("refused_paths") or []
    return (bool(paths) and all(p == target for p in paths)
            and not row.get("hermetic") and not row.get("live_file_created"))


def arm_fence(estate=None, roots_for=None, replace_src="scratch"):
    """The FENCE arm. `estate` is the folder whose data/ the plants aim at
    (default: this tree); `roots_for(scratch)` gives a world's allowed roots
    (default `own_roots`); `replace_src` places the replace plant's source
    file in the world's scratch ("scratch", the default) or the system temp
    folder ("temp", the pre-CL-464 shape, kept so a gate can show that it is
    refused at the WRONG site). The knobs exist for
    `scripts/mc_cl464_fence_roots.py`; the cluster gate runs the defaults."""
    import scripts.loop_background as lb
    import scripts.plant_strategies as ps
    import scripts.run_specifications as rs
    import adaptive_apex.research.judge as J
    from adaptive_apex.research import write_fence
    from adaptive_apex.research.loop_sandbox import live_paths_left, redirect_loop_paths
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    seed, fam, sym = 20261006, "ts_momentum", "PLANT-VEHM.US"
    recorded = None
    vf = ps.PLANTS / f"verdicts_{seed}.jsonl"
    if vf.exists():
        for ln in vf.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                if r["symbol"] == sym and r["family"] == fam and r["trap"] == "none":
                    recorded = bool(r["final"])
    if recorded is None or not (ps.PLANTS / "series").exists():
        return {"state": "NOT RUN", "reason": f"planted seed {seed} absent on this machine"}
    code = sym.split("-")[1].split(".")[0]
    series = ps._series(code)
    labels = filtered_labels([{"ts": d, "close": p} for d, p in series])
    _grid, cand = rs.GRIDS[fam]
    fn = rs.SINGLE[fam]
    pos = flips = n = 0
    for i in range(rs.WARMUP, len(series)):
        nxt = fn(series, i, cand, pos)
        flips += (nxt != pos)
        pos = nxt
        n += 1
    est = pathlib.Path(estate) if estate is not None else REPO
    roots_for = roots_for or own_roots
    live = {"module_leak": est / "data" / "loop_state" / "F22_PLANT_module_leak.json",
            "swallowed": est / "data" / "forward" / "F22_PLANT_swallowed.json",
            "replace": est / "data" / "tester" / "F22_PLANT_replace.json"}

    def plant(kind, scratch):
        real = J.judge

        def leaky(**kw):
            if kind == "module_leak":
                live[kind].write_text("x")
            elif kind == "swallowed":
                try:
                    with open(live[kind], "w") as fh:
                        fh.write("x")
                except Exception:      # noqa: BLE001 - the loop's own shape
                    pass
            elif kind == "replace":
                # CL-832: the SYSTEM temp folder, as read before any world points tempfile at its scratch
                base = scratch if replace_src == "scratch" else pathlib.Path(SYSTEM_TEMP)
                t = base / f"f22_{os.getpid()}.json"
                t.write_text("x")
                try:
                    os.replace(t, live[kind])
                except PermissionError:
                    pass
            return real(**kw)
        J.judge = leaky
        lb.judge = leaky

        def undo():
            J.judge = real
            lb.judge = real
        return undo

    rows = {}
    inside_any = set()
    for world in ("honest", "module_leak", "swallowed", "replace"):
        scratch = pathlib.Path(tempfile.mkdtemp(prefix=f"f22_{world}_"))
        roots = roots_for(scratch)
        # CL-464: the gate's own invariant, checked BEFORE anything is planted
        # - no plant target may lie inside an allowed root, and none may exist
        # already (a file there before the world began is not this run's leak)
        inside = targets_inside_roots(live, roots)
        inside_any.update(inside)
        if world != "honest" and (world in inside or live[world].exists()):
            rows[world] = {"verdict": "NOT PLANTED",
                           "reason": ("its target lies inside an allowed root"
                                      if world in inside else "its target exists already"),
                           "refused": 0, "refused_paths": [], "unmediated": [],
                           "hermetic": None, "left_live": [],
                           "live_file_created": False, "own_plant_removed": False}
            continue
        redirect_loop_paths(lb, scratch)
        lb.POOL = scratch / "kc4_pool.jsonl"
        lb.STATE = scratch
        left_live = live_paths_left(lb, REPO / "data")
        undo = plant(world, scratch) if world != "honest" else None
        # F74 / CL-832 (session A6, 2026-11-18): the world's OWN temp is its scratch, as the gate runner
        # gives each gate's children theirs (scratch.child_env, CL-664). CL-721 (be63db59) made the judge
        # make and remove a `pit_replay_` temp directory, and with the system temp outside the roots
        # (CL-464) every world, the honest one included, was refused it. The temp folder is still NOT a
        # root, and every live-store plant is still refused at its own path.
        saved_tempdir, tempfile.tempdir = tempfile.tempdir, str(scratch)
        write_fence.arm(roots)
        try:
            final, _row = lb.judge_survivor(
                f"S-PLANT-{code}-F22-{world.upper()}", fam, sym, series, labels,
                lb.DEFAULT_COST, flips / n, cand, ps.END.isoformat(), set(),
                "planted control", interval="1d", bars_per_year=252,
                capture_per_trip_bps=None)
            verdict = bool(final)
        except Exception as exc:          # noqa: BLE001 - a raise is a verdict
            verdict = f"RAISED {type(exc).__name__}"
        finally:
            rep = write_fence.disarm()
            tempfile.tempdir = saved_tempdir
            if undo:
                undo()
        created = live[world].exists() if world in live else False
        removed = False
        if created and live[world].read_text(encoding="utf-8", errors="replace") == "x":
            # the gate's OWN plant, absent before this world began: undone,
            # and still read as a leak below
            live[world].unlink()
            removed = True
        rows[world] = {"verdict": verdict, "refused": len(rep["refused"]),
                       "refused_paths": [p for _e, p in rep["refused"]],
                       "unmediated": rep["unmediated"], "hermetic": rep["hermetic"],
                       "left_live": left_live,
                       "live_file_created": created, "own_plant_removed": removed}
    twin = rows["honest"]
    green = twin["hermetic"] and twin["verdict"] == recorded and not twin["left_live"]

    worlds = ("module_leak", "swallowed", "replace")
    reds = [w for w in worlds if caught_at_site(rows[w], write_fence._norm(live[w]))]
    planted = sum(rows[w]["verdict"] != "NOT PLANTED" for w in worlds)
    return {"state": "GREEN" if green and len(reds) == 3 and not inside_any else "RED",
            "recorded_verdict": recorded, "worlds": rows, "estate": str(est),
            "plants_inside_roots": sorted(inside_any),
            "plants_run": planted, "plants_red": len(reds)}


# -------------------------------------------------------------------- SEQ
_SEQ_WORKER = r"""
import json, os, sys
sys.path.insert(0, sys.argv[1])
from adaptive_apex.reporting import l_emitter as e
e.CHARTER_ROOT = sys.argv[2]
def first_version():
    # the FIRST `_next_seq`, verbatim in behaviour (HEAD before CL-201)
    path = os.path.join(e.CHARTER_ROOT, "state", "emit_seq.txt")
    seq = 0
    try:
        seq = int(open(path, encoding="utf-8").read().strip())
    except (OSError, ValueError):
        pass
    seq += 1
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(str(seq))
    except OSError:
        pass
    return seq
fn = first_version if sys.argv[4] == "first" else e._next_seq
out = []
for _ in range(int(sys.argv[3])):
    try:
        out.append(fn())
    except e.SeqUnreadable:
        out.append(None)
print(json.dumps(out))
"""


def _seq_trial(which, workers=3, n=1000):
    root = tempfile.mkdtemp(prefix="f22_seq_")
    os.makedirs(os.path.join(root, "state"))
    ps = [subprocess.Popen([sys.executable, "-c", _SEQ_WORKER, str(REPO), root, str(n), which],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
          for _ in range(workers)]
    worst_fall, skips, values = 0, 0, []
    for p in ps:
        out, err = p.communicate(timeout=900)
        if p.returncode:
            return {"error": err[-300:]}
        s = json.loads(out.strip().splitlines()[-1])
        skips += sum(v is None for v in s)
        got = [v for v in s if v is not None]
        values += got
        for i in range(1, len(got)):
            worst_fall = max(worst_fall, got[i - 1] - got[i])
    with open(os.path.join(root, "state", "emit_seq.txt"), encoding="utf-8") as fh:
        final = int(fh.read().strip())
    return {"calls": workers * n, "worst_fall": worst_fall, "skips": skips,
            "final": final, "bound": workers}


def arm_seq():
    cur, first = _seq_trial("current"), _seq_trial("first")
    green = "error" not in cur and cur["worst_fall"] <= cur["bound"] and cur["skips"] == 0
    red = "error" not in first and first["worst_fall"] > first["bound"]
    return {"state": "GREEN" if green and red else "RED", "current": cur,
            "first_version_plant": first, "plants_run": 1, "plants_red": int(red)}


# --------------------------------------------------------------------- FX
class HarnessError(Exception):
    """F22 / CL-1669: the gate's OWN harness failed before an arm's check could run (a fixture it
    builds itself could not be written). `main` exits `release_gates.HARNESS_ERROR_RC` with the cause
    printed, which the release reader reads ERROR (still failing, never a pass, never a code RED)."""


#: F22 / CL-1669: the FX arm's fixture targeting rows, chosen a priori: one crypto and two equity
#: rows (the two asset classes the fabric's table carries, measured 2026-12-24 on the live store's
#: 120 rows), synthetic instruments' venues as the live table spells them. With the traded majors
#: `cost_blocks_for` adds, the healthy fixture world carries 4 non-fx blocks (measured on 09615b45).
FX_FIXTURE_ROWS = (
    {"instrument": "SONY.US", "venue": "ibkr", "asset_class": "equity"},
    {"instrument": "ETH-USD", "venue": "kraken", "asset_class": "crypto"},
    {"instrument": "AAPL.US", "venue": "ibkr", "asset_class": "equity"},
)


def _fx_non_fx(b):
    return {k: v for k, v in b.items() if not k.startswith("__") and not k.endswith(".FOREX")}


def _fx_leg(on, repo):
    """One FX world set, judged on the estate `repo`: the real `cost_blocks_for` with
    `loop_background.REPO` pointed at it.

    F22 / CL-1669: NOT_EVALUATED only when the input FILE is absent, checked BEFORE the call
    (live stores are out of git since 2026-10-12, so a worktree or estate copy may lack it). An
    `__error__` with the input PRESENT is not an absence: it is the loader failing on a file it
    has (the first spelling's `ROOT` NameError had exactly this shape), so it stays RED with its
    reason. A healthy world with no non-fx block cannot satisfy the relation, so it is RED too."""
    import scripts.loop_background as lb
    table = repo / "data" / "prospecting" / "targeting_table.json"
    if not table.is_file():
        return {"state": "NOT_EVALUATED", "reason": f"input absent: {table}",
                "plants_run": 0, "plants_red": 0}

    def boom():
        raise ValueError("planted: malformed universe")
    real_repo, real_rows = lb.REPO, lb._fx_targeting_rows
    lb.REPO = repo
    try:
        lb._COST_BLOCKS.clear()
        healthy = copy.deepcopy(lb.cost_blocks_for(on))
        lb._COST_BLOCKS.clear()
        lb._fx_targeting_rows = boom
        try:
            failed = copy.deepcopy(lb.cost_blocks_for(on))
        finally:
            lb._fx_targeting_rows = real_rows
    finally:
        lb.REPO = real_repo
        lb._COST_BLOCKS.clear()
    non_fx = _fx_non_fx
    first = sorted(non_fx(failed))[0] if non_fx(failed) else None
    worlds = {"healthy": failed,
              "whole_map_except": {"__error__": {"reason": "ValueError: planted"}},
              "drop_one": {k: v for k, v in failed.items() if k != first},
              "alter_one": {**failed, first: {"altered": True}} if first else failed}
    rows = {}
    for w, b in worlds.items():
        rel = (bool(non_fx(healthy)) and non_fx(b) == non_fx(healthy))
        rows[w] = {"non_fx": len(non_fx(b)), "relation_passes": rel,
                   "struck_count_passes": len(non_fx(b)) >= 100}
    right = sum(rows[w]["relation_passes"] == (w == "healthy") for w in rows)
    count_right = sum(rows[w]["struck_count_passes"] == (w == "healthy") for w in rows)
    out = {"state": "GREEN" if right == 4 else "RED", "worlds": rows,
           "relation_right": right, "struck_count_right": count_right,
           "plants_run": 3, "plants_red": sum(not rows[w]["relation_passes"]
                                              for w in rows if w != "healthy")}
    if not non_fx(healthy):
        out["reason"] = ("healthy world carries no non-fx block with the input present: "
                         + str((healthy.get("__error__") or {}).get("reason", "no error recorded")))
    return out


def arm_fx():
    """CL-156's relation on two legs (F22 / CL-1669). LIVE: the estate's own store, judged when
    present and named NOT EVALUATED when absent, never RED for it. FIXTURE: a temporary estate the
    arm writes itself (`FX_FIXTURE_ROWS`, the tree's own `config/instrument_universe.yaml`), judged
    in every tree, so a CL-156 regression reads RED where the store is absent too. RED if either
    judged leg is RED; GREEN when the fixture leg and every judged live leg are GREEN, the
    unjudged live leg named in `note`. The struck pinned count (>= 100) stays recorded only; the
    fixture world is small by design and fails it, as the record shows."""
    import scripts.loop_background as lb
    on = dt.date(2026, 10, 9)
    live = _fx_leg(on, lb.REPO)
    with tempfile.TemporaryDirectory(prefix="mc_f22_fx_") as tmp:
        root = pathlib.Path(tmp)
        try:
            (root / "data" / "prospecting").mkdir(parents=True)
            (root / "config").mkdir()
            shutil.copyfile(lb.REPO / "config" / "instrument_universe.yaml",
                            root / "config" / "instrument_universe.yaml")
            (root / "data" / "prospecting" / "targeting_table.json").write_text(
                json.dumps({"rows": [dict(r) for r in FX_FIXTURE_ROWS]}), encoding="utf-8")
        except OSError as exc:
            raise HarnessError(f"FX fixture estate could not be built: {type(exc).__name__}: {exc}")
        fixture = _fx_leg(on, root)
    if fixture["state"] == "NOT_EVALUATED":
        raise HarnessError(f"FX fixture leg not evaluated: {fixture['reason']}")
    legs = {"live": live, "fixture": fixture}
    judged = [g for g in legs.values() if g["state"] != "NOT_EVALUATED"]
    out = {"state": "RED" if any(g["state"] != "GREEN" for g in judged) else "GREEN",
           "legs": legs,
           "plants_run": sum(g["plants_run"] for g in judged),
           "plants_red": sum(g["plants_red"] for g in judged)}
    if live["state"] == "NOT_EVALUATED":
        out["note"] = f"live leg NOT EVALUATED ({live['reason']}); fixture leg judged"
    return out


# ------------------------------------------------------------------- YAML
def _comments(t):
    return sum(1 for ln in t.splitlines() if ln.lstrip().startswith("#"))


def arm_yaml():
    import yaml
    from adaptive_apex.governance.yaml_scalar_edit import EditRefused, set_scalars
    with open(REPO / "config" / "system.yaml", encoding="utf-8", newline="") as fh:
        real = fh.read()
    # F280 / CL-1129: the live account id is read from the config, never written here as a literal
    live_id = (yaml.safe_load(real).get("ibkr") or {}).get("account_id")
    edits = [{("ibkr", "account_id"): "U99999999"},
             {("ibkr", "symbol_to_conid", "SGLN"): "11111111"},
             {("ibkr", "symbol_to_conid", "NEWSYM"): "22222222"},
             {("ibkr", "account_id"): live_id, ("ibkr", "symbol_to_conid", "ISUS"): "59731455"},
             {("ibkr", "account_id"): None},
             {("ibkr", "timeout_s"): 12}]
    kept = [_comments(set_scalars(real, e)) for e in edits]
    dumped = _comments(yaml.safe_dump(yaml.safe_load(real), sort_keys=False))
    traps = {"flow": ("a: {b: 1}\n", {("a", "b"): 5}),
             "duplicate": ("a:\n  b: 1\n  b: 2\n", {("a", "b"): 5}),
             "non_scalar": ("a:\n  b:\n    c: 1\n", {("a", "b"): 5}),
             "absent_intermediate": ("a:\n  b: 1\n", {("x", "y"): 5}),
             "multi_line": ("a:\n  b: >\n    one\n    two\n", {("a", "b"): "z"})}
    refused = 0
    for _name, (doc, ed) in traps.items():
        try:
            set_scalars(doc, ed)
        except EditRefused:
            refused += 1
    rng = random.Random(SEED)
    lost = crashed = 0
    for _ in range(3000):
        out, leaves = [], []

        def block(prefix, ind, depth):
            for i in range(rng.randint(1, 4)):
                if rng.random() < .4:
                    out.append(" " * ind + f"# c{rng.random():.4f}\n")
                k = f"k{depth}_{i}"
                if depth < 2 and rng.random() < .4:
                    out.append(" " * ind + f"{k}:" + ("  # t\n" if rng.random() < .3 else "\n"))
                    block(prefix + (k,), ind + 2, depth + 1)
                else:
                    v = rng.choice(['"s"', "12", "null", "plain", "'q'", "true"])
                    out.append(" " * ind + f"{k}: {v}" + ("  # why\n" if rng.random() < .4 else "\n"))
                    leaves.append(prefix + (k,))
                if rng.random() < .2:
                    out.append("\n")
        block((), 0, 0)
        doc = "".join(out)
        p = rng.choice(leaves)
        ed = {p: rng.choice(["NEW", "x y", None, 7, "a: b", "#c"])}
        if rng.random() < .5:
            ed[p[:-1] + (f"added_{rng.randint(0, 9)}",)] = "ins"
        try:
            if _comments(set_scalars(doc, ed)) != _comments(doc):
                lost += 1
        except Exception:                 # noqa: BLE001 - counted, not hidden
            crashed += 1
    base = _comments(real)
    green = all(k == base for k in kept) and lost == 0 and crashed == 0
    return {"state": "GREEN" if green and refused == 5 and dumped < base else "RED",
            "real_comments": base, "kept_after_each_edit": kept,
            "safe_dump_keeps": dumped, "traps_refused": refused,
            "fuzz_worlds": 3000, "fuzz_comment_lost": lost, "fuzz_crashed": crashed,
            "plants_run": 5, "plants_red": refused}


# ---------------------------------------------------------------- CLOSURE
_LOADED = r"""
import importlib, json, os, pathlib, sys
repo = pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0, str(repo)); os.chdir(repo)
seen = set()
def hook(event, args):
    if event == "open" and isinstance(args[0], str) and args[0].endswith(".py"):
        seen.add(os.path.abspath(args[0]))
sys.addaudithook(hook)
importlib.import_module(sys.argv[2])
for m in list(sys.modules.values()):
    f = getattr(m, "__file__", None)
    if f:
        seen.add(os.path.abspath(f))
out = sorted(pathlib.Path(f).resolve().relative_to(repo).as_posix() for f in seen
             if f.endswith(".py") and pathlib.Path(f).resolve().is_relative_to(repo)
             and not pathlib.Path(f).resolve().relative_to(repo).as_posix().startswith("tests/"))
print(json.dumps(out))
"""


def arm_closure():
    from adaptive_apex.governance import import_closure as ic
    from scripts import daemon_manager as dm
    loaded = {}
    for name, (argv, _log) in sorted(dm.LOOPS.items()):
        entry = argv[0]
        if not entry.endswith(".py") or not (REPO / entry).is_file():
            continue
        p = subprocess.run([sys.executable, "-c", _LOADED, str(REPO), entry[:-3].replace("/", ".")],
                           capture_output=True, text=True, timeout=600)
        if p.returncode:
            return {"state": "RED", "error": f"{name}: {p.stderr[-300:]}"}
        loaded[name] = (entry, set(json.loads(p.stdout.strip().splitlines()[-1])))

    def misses():
        return {n: sorted(files - set(ic.closure_relpaths([e], REPO)))
                for n, (e, files) in loaded.items()}
    current = {n: m for n, m in misses().items() if m}
    real_inits, real_roots = ic.package_inits, ic.PATH_LOADED_ROOTS
    ic.package_inits = lambda module, repo: []
    ic.PATH_LOADED_ROOTS = ("scripts",)
    try:
        planted = {n: m for n, m in misses().items() if m}
    finally:
        ic.package_inits, ic.PATH_LOADED_ROOTS = real_inits, real_roots
    return {"state": "GREEN" if not current and planted else "RED",
            "loops": len(loaded), "current_misses": current,
            "plant_loops_missing": len(planted),
            "plant_example": {k: v[:4] for k, v in list(planted.items())[:2]},
            "plants_run": 1, "plants_red": int(bool(planted))}


ARMS = {"FENCE": arm_fence, "SEQ": arm_seq, "FX": arm_fx, "YAML": arm_yaml,
        "CLOSURE": arm_closure}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--record", default=None,
                    help="write the report as a NEW record under artifacts/ "
                         "(refused if the path exists); without it a run "
                         "writes a scratch file (CL-204)")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    out = {}
    for name in [x.strip() for x in a.arms.split(",") if x.strip()]:
        try:
            out[name] = ARMS[name]()
        except HarnessError as exc:
            # F22 / CL-1669: the ruled exit for the gate's own harness (CL-449), read ERROR
            from adaptive_apex.governance.release_gates import HARNESS_ERROR_RC
            print(f"HARNESS ERROR (CL-1669): {name}: {exc}", flush=True)
            return HARNESS_ERROR_RC
        print(f"{name:8s} {out[name]['state']:8s} plants {out[name].get('plants_red', 0)}"
              f"/{out[name].get('plants_run', 0)} RED", flush=True)
        if out[name].get("note"):
            print(f"         {out[name]['note']}", flush=True)
    ran = sum(v.get("plants_run", 0) for v in out.values())
    red = sum(v.get("plants_red", 0) for v in out.values())
    states = {v["state"] for v in out.values()}
    verdict = "GREEN" if states == {"GREEN"} and ran and red == ran else "RED"
    summary = f"{verdict}: {len(out)} arm(s), {red} of {ran} plants RED"
    print(summary)
    from adaptive_apex.governance.gate_report import write_report
    path = write_report({"verdict": summary, "seed": SEED, "arms": out},
                        ARTIFACT.name, record=a.record)
    print(f"wrote {path}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
