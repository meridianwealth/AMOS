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

AMENDMENT 3 (CL-1665, 2026-12-24, session A9; recorded in the note, section
6, and research/R-CL1665-v5-pre-fold-baseline.md): V5 read RED on the live
stores and GREEN in a worktree on the same code, and its two "lost"
attributions were the PRE-FOLD resolver's str.endswith misattributions
(data/aux/breadth_pit/L.json, ticker L's prices, to l_emitter's charter
state/L.json; data/aux/breadth_pit/vintages.jsonl to aux_feeds, which names
data/aux/vintages.jsonl). V5 treated the pre-fold attribution as truth. Now:
  V5  live: the stores are read from the LIVE tree (`stores_root`); no loop
      derives an ambiguous name or names no store; no pre-fold attribution
      is LOST. A dropped attribution is a CORRECTION, printed, only when the
      shipped parser finds evidence in the file against the store and none
      for it (every same-basename chain contradicts it by whole components,
      or a bare name's directory chains fit another store of the name and
      not this one: `is_correction`); anything else is lost.
  P6  the resolver drops every chain-resolved attribution         (V5)
  P7  the parser drops every path chain, keeping bare names       (V5)
Nothing else is changed: V1-V4, V6, V7 and P1-P5 are as registered.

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


def stores_root() -> str:
    """AMENDMENT 3 (CL-1665): the tree whose `data/` V5 reads. The closure
    (the CODE) is this tree's; the STORES are the live tree's, asked of the
    estate's one resolver (`live_root`: a release's stamp, a linked
    worktree's main tree, else this tree). Before it, V5 read this tree's own
    `data/`, so a worktree (tracked files only) read GREEN while a close or
    release (`data/` junctioned onto the live tree) read RED on the same code."""
    from adaptive_apex.governance.live_root import live_root
    try:
        return str(live_root(REPO))
    except (OSError, ValueError):
        return REPO


def is_correction(mod, path: str, rel: str, rels=()) -> bool:
    """AMENDMENT 3 (CL-1665): a pre-fold attribution of store `rel` to the
    file at `path` that the shipped resolver drops is a CORRECTION, not a
    loss, only when the shipped parser finds in that file positive evidence
    AGAINST `rel` and none for it:
      (a) the file names the basename by path chains, and EVERY such chain
          contradicts `rel` by whole components (neither is a tail of the
          other): l_emitter's charter state/L.json against the live
          data/aux/breadth_pit/L.json, which is ticker L's prices; or
      (b) the file names the basename bare, `rels` (every store of the
          basename) holds more than one, and the file's DIRECTORY chains fit
          the directory of another store and not `rel`'s: aux_feeds' bare
          "vintages.jsonl" beside its "data/aux" against
          data/aux/breadth_pit/vintages.jsonl.
    The pre-fold resolver matched with a plain str.endswith (b2eace58 line
    213), so it gave every store of a basename to any file naming the
    basename anywhere. A basename named by no chain and not bare (the parser
    lost it), a chain or directory that still fits `rel`, or a bare name
    with no directory evidence, is a LOSS: those are the regressions V5
    exists to catch."""
    base = rel.rsplit("/", 1)[-1]
    chains, bare = mod.path_literals(path)
    chains = {c.replace("\\", "/") for c in chains}
    same = [c for c in chains if c.rsplit("/", 1)[-1] == base]
    if any(mod.path_ends_with(rel, c) or mod.path_ends_with(c, rel) for c in same):
        return False
    if base in bare:
        others = [r for r in rels if r != rel]
        if not others:
            return False
        dirs = [d for d in chains if not d.endswith(mod.STORE_SUFFIXES)]

        def fits(r):
            dr = os.path.dirname(r)
            return any(mod.path_ends_with(dr, d) or mod.path_ends_with(d, dr) for d in dirs)
        return not fits(rel) and any(fits(r) for r in others)
    return bool(same)


def split_lost(pre, mod, files, repo: str, stores, old_named=None
               ) -> Tuple[list, list, list, bool]:
    """(lost, corrected, ambiguous, named_any) for one closure: every
    pre-fold attribution `mod` drops, split by `is_correction`. `old_named`
    is the pre-fold reading when the caller already has it."""
    if old_named is None:
        old_named, _ = pre.stores_named_by(files, repo, stores)
    new_named, amb = mod.stores_named_by(files, repo, stores)
    lost, corrected = [], []
    for rel, by in sorted(old_named.items()):
        for f in sorted(set(by) - set(new_named.get(rel, set()))):
            rels = stores.get(rel.rsplit("/", 1)[-1], ())
            (corrected if is_correction(mod, os.path.join(repo, f), rel, rels)
             else lost).append((rel, f))
    return lost, corrected, list(amb), bool(new_named)


#: one live reading per gate run, shared by the shipped arm and the V5 plants:
#: the stores, each loop's closure and the pre-fold attributions do not
#: depend on the arm (the closure is import_closure's, not the resolver's)
_LIVE: Dict[str, object] = {}


def live_check(pre, mod=SHIPPED) -> Tuple[bool, str]:
    if not _LIVE:
        _LIVE["root"] = stores_root()
        _LIVE["stores"] = SHIPPED.discover_stores(_LIVE["root"])
        _LIVE["loops"] = {}
        for loop, spec in SHIPPED.LOOPS.items():
            files = SHIPPED.closure_files(REPO, spec["entries"])
            _LIVE["loops"][loop] = (files, pre.stores_named_by(files, REPO, _LIVE["stores"])[0])
    root, stores = _LIVE["root"], _LIVE["stores"]
    amb, lost, corrected, empty = {}, [], set(), []
    for loop, (files, old_named) in _LIVE["loops"].items():
        lo, co, am, named_any = split_lost(pre, mod, files, REPO, stores, old_named)
        if am:
            amb[loop] = am
        if not named_any:
            empty.append(loop)                 # derive's silent-pass guard
        lost += [(loop, rel, f) for rel, f in lo]
        corrected |= set(co)
    ok = not amb and not lost and not empty
    return ok, (f"stores read from {root} ({sum(len(v) for v in stores.values())}); "
                f"ambiguous={amb or 'none'}; loops naming no store={empty or 'none'}; "
                f"attributions lost vs pre-fold={lost or 'none'}; "
                f"pre-fold basename-only misattributions corrected={sorted(corrected) or 'none'}")


def v5_plant(tag: str) -> types.ModuleType:
    """AMENDMENT 3 plants, each RED on V5 by a LOSS (never by a correction):
    P6 the resolver drops every chain-resolved attribution; P7 the parser
    drops every path chain (keeps bare names)."""
    m = shipped_copy(tag)
    if tag == "P6":
        orig = m.stores_named_by

        def bare_only(files, repo, stores):
            named, amb = orig(files, repo, stores)
            keep, bare_of = {}, {}
            for rel, by in named.items():
                base = rel.rsplit("/", 1)[-1]
                for f in by:
                    if f not in bare_of:
                        bare_of[f] = m.path_literals(os.path.join(repo, f))[1]
                fs = {f for f in by if base in bare_of[f]}
                if fs:
                    keep[rel] = fs
            return keep, amb
        m.stores_named_by = bare_only
    elif tag == "P7":
        orig = m.path_literals
        m.path_literals = lambda path: (set(), orig(path)[1])
    return m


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
        for tag in ("P6", "P7"):
            pok, pnote = live_check(pre, v5_plant(tag))
            print(f"plant {tag} (V5): {'RED (fires)' if not pok else 'GREEN (DID NOT FIRE)'}: "
                  f"{pnote[:400]}")
            if pok:
                red.append(f"plant {tag} did not fire")
    print("RED: " + "; ".join(red) if red else "GREEN")
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
