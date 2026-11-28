"""Gate for F140 / CL-591, CL-592: a close selects every gate its change reaches, and reads instead of runs only
what cannot have moved.

    py -3.14 scripts/mc_cl591_cl592_close_cost.py                 # the gate
    py -3.14 scripts/mc_cl591_cl592_close_cost.py --seed N        # a fresh seed instead
    py -3.14 scripts/mc_cl591_cl592_close_cost.py --plant NAME    # one plant; RED is success

PRE-REGISTERED in research/R-CL591-CL592-close-selection-and-reuse.md section 5, before the first run.
  I1 SELECT_REACH  random estates: REAL `release_gates.select` over REAL `gate_closure` selects every gate whose
                   TRUE import closure (an independent BFS over the generated edges) holds a changed file
  I2 REUSE_SAFE    random commits, days and closes through REAL `gate_verdicts.split` / `rows_for` with keys from
                   REAL `gate_closure.closure_digest`: no GREEN read where the truth is RED, and no failing base
                   read back where the truth at that base is not failing
  I3 SHIPPED_TREE  this commit's own tree: a change to scripts/run_specifications.py selects mc_f12_station and
                   mc_f102_averaged_trading; no gate is keyless; mc_f49_windowed_rho and mc_tiered_cost_pass_rate
                   are date-keyed
  I4 FAIL_FAST     REAL `handoff_check.verify` with T failing never calls G
PLANTS: legacy-reader (I1, I3), digest-only, undated, base-any-commit, timeout-read (I2), no-fail-fast (I4).
LIMIT (reported only): a dependency neither imported nor named in a string is outside the key.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import gate_closure as GC  # noqa: E402
from adaptive_apex.governance import gate_verdicts as GV  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import handoff_check as HC  # noqa: E402
from adaptive_apex.governance import release_gates as RG  # noqa: E402

R24 = {
    "red": [
        "legacy-reader: the selector before F140 misses gates reached by scripts.x, tools.x, sibling and relative imports",
        "digest-only: a GREEN keyed on the gate script alone is read after its closure changed",
        "undated: a clock or live-store gate's GREEN is read on another day",
        "base-any-commit: a failing base is read back from another base commit",
        "timeout-read: a base TIMEOUT is read back as failing",
        "no-fail-fast: check G runs after T has failed",
    ],
    "green": ["the shipped closure selects every true reach, reads no GREEN where the truth is RED and no false "
              "base, and verify skips G once T failed"],
    "same_path": "the REAL release_gates.select, gate_closure.gate_indices / closure_digest / keys_at, "
                 "gate_verdicts.split / rows_for and handoff_check.verify, unmodified, plants patching one value each",
    "seeds": {"fixed": [591592], "fresh": [7]},
}
PLANTS = ("legacy-reader", "digest-only", "undated", "base-any-commit", "timeout-read", "no-fail-fast")
SEED = 591592
WORLDS = 12
PY = "3.14.3"
#: high enough that the timeout-read plant can fire: at 0.05 a newer GREEN on the same bytes nearly always
#: cancelled the base TIMEOUT row first, and the plant read GREEN (found by running it, 2026-11-09)
BASE_TIMEOUT_RATE = 0.25


# ------------------------------------------------------------------ a random estate
FORMS = ("abs", "scripts_dotted", "scripts_from", "scripts_from_mod", "tools", "relative", "sibling")


def make_estate(rng: random.Random, root: Path, n_mod: int = 14, n_gate: int = 10, hidden: bool = False):
    """Files on disk, and the TRUE edges as data: {file: set(files)} for imports, plus string edges."""
    files, edges = {}, {}
    files["adaptive_apex/__init__.py"] = ""
    files["adaptive_apex/pkg/__init__.py"] = ""
    files["scripts/__init__.py"] = ""
    mods = [f"adaptive_apex/pkg/m{i}.py" for i in range(n_mod // 2)] + \
           [f"adaptive_apex/a{i}.py" for i in range(n_mod - n_mod // 2)]
    scr = [f"scripts/run_{i}.py" for i in range(4)]
    tls = [f"tools/tool_{i}.py" for i in range(3)]
    gates = [f"scripts/mc_g{i}.py" for i in range(n_gate)]
    nodes = mods + scr + tls
    for f in nodes + gates:
        edges[f] = set()
        files[f] = ""
    strings = {g: set() for g in gates}
    dyn = {g: set() for g in gates}

    def stmt(src: str, dst: str) -> str:
        stem = Path(dst).stem
        if dst.startswith("tools/"):
            return f"import tools.{stem}\n"
        if dst.startswith("scripts/mc_"):
            return f"import {stem}\n"
        if dst.startswith("scripts/"):
            return rng.choice([f"import scripts.{stem}\n", f"from scripts import {stem}\n",
                               f"from scripts.{stem} import X\n", f"import {stem}\n"])
        if dst.startswith("adaptive_apex/pkg/") and src.startswith("adaptive_apex/pkg/"):
            return f"from .{stem} import X\n"
        dotted = dst[:-3].replace("/", ".")
        return rng.choice([f"import {dotted}\n", f"from {dotted.rsplit('.', 1)[0]} import {stem}\n"])

    for f in nodes:                                      # a DAG over the non-gate code
        for d in rng.sample(nodes, 2):
            if nodes.index(d) > nodes.index(f) and d != f:
                edges[f].add(d)
    for g in gates:
        for d in rng.sample(nodes, rng.randint(1, 3)):
            edges[g].add(d)
        if rng.random() < 0.3:
            edges[g].add(rng.choice([x for x in gates if x != g]))
        if rng.random() < 0.3:
            strings[g].add(rng.choice(scr))
        if hidden and rng.random() < 0.3:
            dyn[g].add(rng.choice(mods))
    for f, ds in edges.items():
        files[f] = "".join(stmt(f, d) for d in sorted(ds)) + "X = 0\n"
    for g in gates:
        files[g] += "".join(f"RUN = '{s}'\n" for s in sorted(strings[g]))
        files[g] += "import sys\ndef main():\n    return 0\nsys.exit(main())\n"
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return SimpleNamespace(root=root, files=files, edges=edges, strings=strings, dyn=dyn, gates=gates,
                           nodes=nodes, mods=mods)


def true_closure(est, start):
    seen, stack = set(start), list(start)
    while stack:
        for d in est.edges.get(stack.pop(), ()):
            if d not in seen:
                seen.add(d)
                stack.append(d)
    return seen


# ------------------------------------------------------------------ I1
def i1_select_reach(seed: int, plant: str) -> list:
    bad = []
    rng = random.Random(seed)
    for w in range(WORLDS):
        with tempfile.TemporaryDirectory() as td:
            est = make_estate(rng, Path(td))
            GC.SELECTION = "legacy" if plant == "legacy-reader" else "imports"
            try:
                idx = RG.gate_index(est.root)
            finally:
                GC.SELECTION = "imports"
            for changed in rng.sample(est.nodes, 5):
                sel = RG.select([changed], idx)["gates"]
                for g in est.gates:
                    if changed in true_closure(est, est.edges[g]) and g not in sel:
                        bad.append(f"world {w}: {changed} reaches {g}, not selected")
    return bad


# ------------------------------------------------------------------ I2
def i2_reuse(seed: int, plant: str, hidden: bool = False) -> dict:
    """Commits mutate files; a gate is RED while any file it TRULY depends on carries a bug token, or on a bad
    day (clock gates) or a bad store version (live gates). Closes run head and base through the REAL split."""
    rng = random.Random(seed)
    hidden_green, false_base, runs, read = 0, 0, 0, 0
    patches = []
    if plant == "base-any-commit":
        orig = GV.find_closure

        def loose(rows, gate, digest, date, on, side, commit, python=None):
            hit = orig(rows, gate, digest, date, on, side, commit, python)
            if hit is not None:
                return hit
            for r in reversed(list(rows)):
                if r.get("gate") == gate and r.get("side") == "base" and r.get("verdict") == "RED":
                    return r
            return None
        patches.append((GV, "find_closure", loose))
    if plant == "timeout-read":
        patches.append((GV, "FAILING_BASE_READ", frozenset({"RED", "TIMEOUT"})))
    with contextlib.ExitStack() as st:
        for mod, name, val in patches:
            old = getattr(mod, name)
            setattr(mod, name, val)
            st.callback(setattr, mod, name, old)
        for w in range(WORLDS // 2):
            with tempfile.TemporaryDirectory() as td:
                est = make_estate(rng, Path(td), hidden=hidden)
                idx = GC.gate_indices(est.root)["wide"]
                kind = {g: rng.choice(["plain", "plain", "clock", "live"]) for g in est.gates}
                bug = {f: False for f in est.files}
                content = {f: 0 for f in est.files}
                commits = []
                bad_day = {d: rng.random() < 0.3 for d in range(12)}
                bad_store = {d: rng.random() < 0.3 for d in range(12)}
                rows: list = []
                for c in range(10):
                    for f in rng.sample(sorted(est.files), 2):
                        content[f] += 1
                        bug[f] = rng.random() < 0.15
                    commits.append((f"c{w}x{c:02d}", dict(content), dict(bug)))
                for close in range(14):
                    day = close // 2 + 1
                    on = f"2026-11-{day:02d}"
                    hi = rng.randrange(1, len(commits))
                    for side, (cid, cont, bugs) in (("head", commits[hi]), ("base", commits[hi - 1])):
                        blobs = {f: f"{f}:{cont[f]}" for f in est.files}
                        keys = {}
                        for g in est.gates:
                            wide = ([] if plant == "digest-only" else sorted(idx[g]))
                            dated = kind[g] != "plain" and plant != "undated"
                            keys[g] = {"digest": GC.closure_digest(g, wide, blobs), "dated": dated}

                        def truth(g):
                            deps = true_closure(est, est.edges[g] | est.strings[g] | est.dyn[g]) | {g}
                            if any(bugs[d] for d in deps):
                                return "RED"
                            if kind[g] == "clock" and bad_day[day]:
                                return "RED"
                            if kind[g] == "live" and bad_store[day]:
                                return "RED"
                            if side == "base" and rng.random() < BASE_TIMEOUT_RATE:
                                return "TIMEOUT"
                            return "GREEN"
                        sel = {"gates": {g: ["m"] for g in est.gates}}
                        todo, reused = GV.split(sel, commit=cid, on=on, side=side,
                                                read_blob=lambda c, g: est.files[g].encode(),
                                                signal=lambda t: {"date_flags": ()}, declared=(), rows=rows,
                                                python=PY, keys=keys)
                        for g, r in reused.items():
                            read += 1
                            t = truth(g)
                            if r["verdict"] == "GREEN" and t in ("RED", "TIMEOUT") and t == "RED":
                                hidden_green += 1
                            if r["verdict"] != "GREEN" and t not in ("RED",):
                                false_base += 1
                        res = {g: {"verdict": truth(g), "seconds": 1} for g in todo["gates"]}
                        runs += len(res)
                        rows += GV.rows_for(res, commit=cid, on=on, side=side,
                                            read_blob=lambda c, g: est.files[g].encode(),
                                            signal=lambda t: {"date_flags": ()}, python=PY, keys=keys,
                                            source="close")
    return {"hidden_green": hidden_green, "false_base": false_base, "runs": runs, "read": read,
            "read_share": round(read / max(1, read + runs), 3)}


# ------------------------------------------------------------------ I3
def i3_shipped_tree(plant: str) -> list:
    bad = []
    env = git_env.scrubbed()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                          env=env).stdout.strip()
    with tempfile.TemporaryDirectory() as td:
        tree = GC.tree_at(head, ROOT, into=Path(td))
        GC.SELECTION = "legacy" if plant == "legacy-reader" else "imports"
        try:
            sel = RG.select(["scripts/run_specifications.py"], RG.gate_index(tree))["gates"]
        finally:
            GC.SELECTION = "imports"
        for g in ("scripts/mc_f12_station.py", "scripts/mc_f102_averaged_trading.py"):
            if g not in sel:
                bad.append(f"{g} not selected by scripts/run_specifications.py")
        keys = GC.keys_at(head, ROOT, root=tree)
    keyless = sorted(g for g, k in keys.items() if not k["digest"])
    if keyless:
        bad.append(f"{len(keyless)} keyless gates, e.g. {keyless[:3]}")
    for g in ("scripts/mc_f49_windowed_rho.py", "scripts/mc_tiered_cost_pass_rate.py"):
        if not (keys.get(g) or {}).get("dated"):
            bad.append(f"{g} is not date-keyed")
    return bad


# ------------------------------------------------------------------ I4
def i4_fail_fast(plant: str) -> list:
    from adaptive_apex.governance import assignments as AS
    called = []
    old_cg, old_ff = HC.check_gates, HC.FAIL_FAST
    HC.check_gates = lambda *a, **k: called.append(1) or (True, "ok", {})
    HC.FAIL_FAST = plant != "no-fail-fast"
    try:
        with tempfile.TemporaryDirectory() as td:
            AS.hand("F140-X", "s1", by="a", on="2026-11-09", rows=[], root=td)
            clusters = {"F140-X": SimpleNamespace(key="F140-X", rows=(), files=("adaptive_apex/x.py",))}
            HC.verify("F140-X", state=AS.load(td), clusters=clusters, open_rows=set(), ledger="",
                      handoff_rows=[], known_cl=lambda i: False, is_commit_f=lambda t: False,
                      is_ancestor_f=lambda t: False, head="h", run_tests=False, run_gates=True)
    finally:
        HC.check_gates, HC.FAIL_FAST = old_cg, old_ff
    return ["G ran after T had failed"] if called else []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--plant", choices=PLANTS)
    args = ap.parse_args(argv)
    seed = SEED if args.seed is None else args.seed
    plant = args.plant or ""
    out = {}
    i1 = i1_select_reach(seed, plant)
    out["I1_SELECT_REACH"] = {"ok": not i1, "misses": len(i1), "e.g.": i1[:3]}
    i2 = i2_reuse(seed, plant)
    out["I2_REUSE_SAFE"] = {"ok": i2["hidden_green"] == 0 and i2["false_base"] == 0, **i2}
    i3 = i3_shipped_tree(plant)
    out["I3_SHIPPED_TREE"] = {"ok": not i3, "why": i3}
    i4 = i4_fail_fast(plant)
    out["I4_FAIL_FAST"] = {"ok": not i4, "why": i4}
    if not plant:
        out["LIMIT_hidden_dependency_world"] = i2_reuse(seed + 1, "", hidden=True)
    green = all(v["ok"] for k, v in out.items() if k.startswith("I"))
    print(json.dumps({"seed": seed, "plant": plant or None, "verdict": "GREEN" if green else "RED", **out},
                     indent=1, default=str))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
