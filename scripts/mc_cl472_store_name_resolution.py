"""CL-472 gate: does the loop-stage reader resolve a duplicate store basename
to the RIGHT store, and say so when it cannot?

PRE-REGISTRATION (written 2026-11-03 before the first run; any change after it
is recorded in research/R-CL472-store-basename-resolution.md section 6 with its
reason).

Each world is a planted module and a planted set of stores sharing ONE
basename (2 to 4 stores, directories drawn from a vocabulary that includes
component-suffix decoys such as "runs" / "reruns"). The module names one
TARGET store by one idiom:

  I1 LITERAL     every path part a string constant (a `/` chain or a join)
  I2 CONSTANT    directory and name are module names bound once to strings
                 (the live shape: runs_projection's RUNS_DIRNAME)
  I3 HELPER      as I2, with the directory built inside a helper function
                 and the file joined onto the helper's result
  I4 REBOUND     the directory name is a module constant naming a DECOY
                 directory and is shadowed by a parameter carrying the real
                 one; the truth is not statically knowable
  I5 DYNAMIC     the directory comes from a call; not statically knowable
  I6 ONE-PART    os.path.join(<unknown>, NAME); not statically knowable
  I7 MIDDLE      join(root, "data", <unknown>, LEAF, NAME) with a DECOY store
                 at data/NAME; knowable only as the suffix LEAF/NAME

Ground truth: I1, I2, I3 resolve to the target; I7 resolves to the target when
its LEAF/NAME suffix is unique among the stores, else it is unknowable; I4, I5,
I6 are unknowable. Outcomes per world: CORRECT (named == {target}, nothing
ambiguous), WRONG (a non-target store named: a silent misattribution, the
worst outcome), AMBIGUOUS (reported, nothing named), MISSED (nothing named
and nothing reported: silence).

Invariants on the SHIPPED resolver (adaptive_apex/health/loop_stages.py):
  V1  WRONG = 0 over every world.
  V2  CORRECT on every knowable world.
  V3  AMBIGUOUS on every unknowable world (never MISSED, never guessed).
  V4  dominance: no world the pre-fold resolver (pinned at commit b2eace58,
      read through git show) got CORRECT that the shipped one does not.
  V5  live: the three standing loops derive with no ambiguous name, and no
      attribution the pre-fold resolver made on the live tree is lost.

AMENDMENT 2 (after the first runs; recorded in the note, section 6): the
parser has a second consumer, adaptive_apex/health/component_implementation.py
(`_names_store`), which a resolver-only gate cannot see. Two invariants are
added and plant P3 is re-pointed at it, because the per-chain uniqueness rule
subsumed P3's effect on the loop-stage reader:
  V6  on every I6 world, `_names_store` reads the one-part-joined basename as
      named by the module (the pre-fold parser dropped it: a one-part chain
      was neither a chain ending "/NAME" nor bare).
  V7  live: no (component, module) link the pre-fold parser gave
      component_implementation is lost.

Plants (each a deliberately broken copy of the shipped resolver; each must
read RED on at least one invariant, which proves the check can fire):
  P1  fold every top-level string name, rebound or not        (V1 on I4)
  P2  plain str.endswith instead of whole-component matching  (V1)
  P3  keep one-component join "chains" as chains              (V6)
  P4  drop unknown parts wherever they stand (pre-fold)       (V1 on I7)
  P5  resolve an ambiguous duplicate to its first store       (V1/V3)

Decision rule: GREEN only if V1-V5 hold on the shipped resolver and every plant
reads RED. 2,000 worlds, seed 472. Exit 0 GREEN, 1 RED. Prints only; writes
no record (the numbers are carried into the research note by hand, dated).

Run: py -3.14 scripts/mc_cl472_store_name_resolution.py
"""
from __future__ import annotations

import ast
import importlib.util
import os
import random
import subprocess
import sys
import tempfile
import types
from typing import Callable, Dict, List, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.health import loop_stages as SHIPPED  # noqa: E402

PRE_FOLD_COMMIT = "b2eace5866a2d8d1cb13d04cb21ae716bd5c7ae8"
N_WORLDS = 2000
SEED = 472
VOCAB = ["runs", "reruns", "backup", "governance", "tester", "forward",
         "loop_state", "prospecting", "alerts", "health", "state", "restate"]
NAMES = ["runs.jsonl", "ledger.jsonl", "state.json", "events.jsonl"]


# ------------------------------------------------------------- resolvers

def _load_copy(name: str, source: str) -> types.ModuleType:
    spec = importlib.util.spec_from_loader(f"adaptive_apex.health.{name}", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "adaptive_apex.health"
    exec(compile(source, f"<{name}>", "exec"), mod.__dict__)
    return mod


def pre_fold() -> types.ModuleType:
    src = subprocess.run(["git", "-C", REPO, "show",
                          f"{PRE_FOLD_COMMIT}:adaptive_apex/health/loop_stages.py"],
                         capture_output=True, text=True, encoding="utf-8", check=True,
                         env=git_env.scrubbed()).stdout
    return _load_copy("_ls_prefold", src)


def shipped_copy(tag: str) -> types.ModuleType:
    with open(SHIPPED.__file__, encoding="utf-8") as fh:
        return _load_copy(f"_ls_{tag}", fh.read())


def plant(tag: str) -> types.ModuleType:
    m = shipped_copy(tag)
    if tag == "P1":
        def every_top_name(tree):
            out = {}
            for node in getattr(tree, "body", []):
                if (isinstance(node, ast.Assign) and len(node.targets) == 1
                        and isinstance(node.targets[0], ast.Name)
                        and isinstance(node.value, ast.Constant)
                        and isinstance(node.value.value, str)):
                    out[node.targets[0].id] = node.value.value
            return out
        m.module_str_constants = every_top_name
    elif tag == "P2":
        m.path_ends_with = lambda a, b: bool(b) and a.replace("\\", "/").endswith(
            b.replace("\\", "/"))
    elif tag == "P3":
        orig = m.path_literals

        def keep_one_part(path):
            chains, bare = orig(path)
            with open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for n in ast.walk(tree):
                if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                        and n.func.attr == "join"):
                    last = n.args[-1] if n.args else None
                    if isinstance(last, ast.Constant) and isinstance(last.value, str) \
                            and len(n.args) == 2:
                        chains.add(last.value)
                        bare.discard(last.value)
            return chains, bare
        m.path_literals = keep_one_part
    elif tag == "P4":
        m._trailing_known = lambda parts: [p.replace("\\", "/") for p in parts if p is not None]
    elif tag == "P5":
        orig = m.stores_named_by

        def first_store(files, repo, stores):
            named, ambiguous = orig(files, repo, stores)
            for a in ambiguous:
                base = a.split(": ", 1)[1].split(" -> ", 1)[0]
                named.setdefault(stores[base][0], set()).add("guess")
            return named, []
        m.stores_named_by = first_store
    return m


# ---------------------------------------------------------------- worlds

def _dirs(rng: random.Random, k: int) -> List[str]:
    out: List[str] = []
    while len(out) < k:
        depth = rng.randint(1, 3)
        d = "data/" + "/".join(rng.choice(VOCAB) for _ in range(depth))
        if d not in out:
            out.append(d)
    return out


def make_world(rng: random.Random, idiom: str) -> Tuple[str, Dict[str, List[str]], str, bool]:
    """(module source, stores, target rel, knowable)."""
    name = rng.choice(NAMES)
    k = rng.randint(2, 4)
    dirs = _dirs(rng, k)
    # bias toward suffix decoys: make one directory a component-suffix
    # neighbour of another (runs / reruns) a third of the time
    if rng.random() < 1 / 3:
        dirs[-1] = dirs[0].rsplit("/", 1)[0] + "/re" + dirs[0].rsplit("/", 1)[-1]
        if len(set(dirs)) < len(dirs):
            dirs = list(dict.fromkeys(dirs)) + [dirs[0] + "x"]
    target_dir = dirs[0]
    tparts = target_dir.split("/")
    q = lambda s: repr(s)  # noqa: E731
    knowable = idiom in ("I1", "I2", "I3")
    if idiom == "I1":
        if rng.random() < 0.5:
            src = "R = None\nP = R / " + " / ".join(q(p) for p in tparts + [name]) + "\n"
        else:
            src = ("import os\nP = os.path.join(root(), "
                   + ", ".join(q(p) for p in tparts + [name]) + ")\n")
    elif idiom == "I2":
        src = (f"import os\nSUB = {q('/'.join(tparts[1:]))}\nNAME = {q(name)}\n"
               f"P = os.path.join(root(), 'data', SUB, NAME)\n")
    elif idiom == "I3":
        src = (f"import os\nSUB = {q('/'.join(tparts[1:]))}\nNAME = {q(name)}\n"
               "def d(root):\n    return os.path.join(root, 'data', SUB)\n"
               "def p(root):\n    return os.path.join(d(root), NAME)\n")
    elif idiom == "I4":
        decoy = dirs[1]
        src = (f"import os\nSUB = {q('/'.join(decoy.split('/')[1:]))}\nNAME = {q(name)}\n"
               "def p(root, SUB):\n    return os.path.join(root, 'data', SUB, NAME)\n"
               "X = p(root(), other())\n")
    elif idiom == "I5":
        src = f"import os\nNAME = {q(name)}\nP = os.path.join(where(), NAME)\n"
    elif idiom == "I6":
        src = f"import os\nP = os.path.join(somewhere(), {q(name)})\n"
    else:  # I7
        if len(tparts) < 3:
            # AMENDMENT 1 (recorded in the note, section 6): the module names
            # data/<unknown>/LEAF, so a depth-1 target data/LEAF was a world
            # whose truth the generator mislabelled; the target is deepened
            target_dir = f"data/{rng.choice(VOCAB)}/{tparts[-1]}"
            while target_dir in dirs:
                target_dir += "x"
            dirs[0] = target_dir
            tparts = target_dir.split("/")
        leaf = tparts[-1]
        src = (f"import os\nP = os.path.join(root(), 'data', sub(), {q(leaf)}, {q(name)})\n")
        dirs = dirs + ["data"]          # the decoy store at data/NAME
        leaf_hits = [d for d in dirs if d.split("/")[-1] == leaf]
        knowable = len(leaf_hits) == 1
    stores = {name: [f"{d}/{name}" for d in dirs]}
    return src, stores, f"{target_dir}/{name}", knowable


def outcome(mod, src: str, stores, target: str, tmp: str) -> str:
    path = os.path.join(tmp, "m.py")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(src)
    named, ambiguous = mod.stores_named_by([path], tmp, stores)
    if any(r != target for r in named):
        return "WRONG"
    if set(named) == {target} and not ambiguous:
        return "CORRECT"
    if ambiguous:
        return "AMBIGUOUS"
    return "MISSED"


IDIOMS = ("I1", "I2", "I3", "I4", "I5", "I6", "I7")


def run_arm(mod, worlds, tmp) -> List[str]:
    return [outcome(mod, w[1], w[2], w[3], tmp) for w in worlds]


def names_misses(mod, worlds, tmp) -> int:
    """V6: I6 worlds whose basename component_implementation would not
    read as named by the module."""
    from adaptive_apex.health.component_implementation import _names_store
    misses = 0
    path = os.path.join(tmp, "m.py")
    for w in worlds:
        if w[0] != "I6":
            continue
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(w[1])
        if not _names_store(mod.path_literals(path), w[3]):
            misses += 1
    return misses


def component_links(mod) -> set:
    from adaptive_apex.health import component_implementation as ci
    from adaptive_apex.health.monitors import WIRINGS

    def text_of(rel):
        try:
            with open(os.path.join(REPO, rel), encoding="utf-8", errors="replace") as fh:
                return fh.read()
        except OSError:
            return ""
    d = ci.derive(REPO, WIRINGS, lambda r: mod.path_literals(os.path.join(REPO, r)), text_of)
    return {(no, m) for no, row in d["per_component"].items() for m in row["by_store"]}


def grade(res: List[str], worlds) -> Dict[str, int]:
    g = {"WRONG": 0, "know_not_correct": 0, "unknow_not_ambiguous": 0}
    for r, w in zip(res, worlds):
        knowable = w[4]
        g["WRONG"] += r == "WRONG"
        if knowable and r != "CORRECT":
            g["know_not_correct"] += 1
        if not knowable and r != "AMBIGUOUS":
            g["unknow_not_ambiguous"] += 1
    return g


def live_check(pre) -> Tuple[bool, str]:
    new = SHIPPED.derive(REPO)
    amb = {k: v["ambiguous"] for k, v in new.items() if v["ambiguous"]}
    stores = SHIPPED.discover_stores(REPO)
    lost = []
    for loop, spec in SHIPPED.LOOPS.items():
        files = SHIPPED.closure_files(REPO, spec["entries"])
        old_named, _ = pre.stores_named_by(files, REPO, stores)
        new_named, _ = SHIPPED.stores_named_by(files, REPO, stores)
        for rel, by in old_named.items():
            missing = set(by) - set(new_named.get(rel, set()))
            if missing:
                lost.append((loop, rel, sorted(missing)))
    ok = not amb and not lost
    return ok, f"ambiguous={amb or 'none'}; attributions lost vs pre-fold={lost or 'none'}"


def main() -> int:
    rng = random.Random(SEED)
    worlds = []
    for i in range(N_WORLDS):
        idiom = IDIOMS[i % len(IDIOMS)]
        worlds.append((idiom,) + make_world(rng, idiom))
    pre = pre_fold()
    red: List[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        shipped = run_arm(SHIPPED, worlds, tmp)
        before = run_arm(pre, worlds, tmp)
        g = grade(shipped, worlds)
        by_idiom: Dict[str, Dict[str, int]] = {}
        for r, b, w in zip(shipped, before, worlds):
            d = by_idiom.setdefault(w[0], {})
            d[f"new:{r}"] = d.get(f"new:{r}", 0) + 1
            d[f"pre:{b}"] = d.get(f"pre:{b}", 0) + 1
        print(f"worlds={N_WORLDS} seed={SEED} knowable={sum(w[4] for w in worlds)}")
        for idiom in IDIOMS:
            print(f"  {idiom}: {dict(sorted(by_idiom[idiom].items()))}")
        print(f"pre-fold resolver: {grade(before, worlds)}")
        print(f"shipped resolver:  {g}")
        if g["WRONG"]:
            red.append(f"V1 WRONG={g['WRONG']}")
        if g["know_not_correct"]:
            red.append(f"V2 knowable not CORRECT={g['know_not_correct']}")
        if g["unknow_not_ambiguous"]:
            red.append(f"V3 unknowable not AMBIGUOUS={g['unknow_not_ambiguous']}")
        lost = sum(1 for r, b in zip(shipped, before) if b == "CORRECT" and r != "CORRECT")
        if lost:
            red.append(f"V4 worlds pre-fold CORRECT, shipped not={lost}")
        ok, note = live_check(pre)
        print(f"V5 live: {note}")
        if not ok:
            red.append("V5 live")
        v6 = names_misses(SHIPPED, worlds, tmp)
        print(f"V6 one-part joins not named (shipped / pre-fold): "
              f"{v6} / {names_misses(pre, worlds, tmp)}")
        if v6:
            red.append(f"V6 misses={v6}")
        old_links, new_links = component_links(pre), component_links(SHIPPED)
        lost_links = sorted(old_links - new_links)
        print(f"V7 live component links: pre-fold={len(old_links)} shipped={len(new_links)} "
              f"gained={sorted(new_links - old_links)} lost={lost_links or 'none'}")
        if lost_links:
            red.append(f"V7 links lost={lost_links}")
        for tag in ("P1", "P2", "P3", "P4", "P5"):
            pm = plant(tag)
            pg = grade(run_arm(pm, worlds, tmp), worlds)
            pg["V6_misses"] = names_misses(pm, worlds, tmp)
            fired = (pg["WRONG"] or pg["know_not_correct"] or pg["unknow_not_ambiguous"]
                     or pg["V6_misses"])
            print(f"plant {tag}: {pg} -> {'RED (fires)' if fired else 'GREEN (DID NOT FIRE)'}")
            if not fired:
                red.append(f"plant {tag} did not fire")
    print("RED: " + "; ".join(red) if red else "GREEN")
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
