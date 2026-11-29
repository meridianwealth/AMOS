"""MC gate for F17 (charter build order addendum 44, 2026-09-30): the module
<-> spec-component CANDIDATE map.

Random worlds — modules across the implementer and observer packages, random
store paths with decoy neighbours whose names CONTAIN a real store's, stores
shared by two to four components, components with no store at all, labels
cited by none / one / several modules, and nothing on disk at all — against
six invariants:

  I1  the counts PARTITION: with_candidate + unimplemented = components, and
      named_by_a_component + unnamed_parts = modules;
  I2  EXACT REFERENCE: a module is linked by store iff its literals name that
      store anchored at the basename — a name that merely CONTAINS another's
      is not a link (the fallacy R-Q2 rejected, one level down);
  I3  SOURCE NOT DISK: the links do not depend on any store existing; every
      world here has an empty disk, so a channel that consulted it empties;
  I4  OBSERVER PER LOOP: a health/reporting module is an `observers` read for
      a loop component and a `by_store` implementer for a CROSS-CUTTING one
      (the global rule was measured wrong — it emptied 48, 49 and 50);
  I5  NO EXCLUSIVITY: a store shared by k components links the same module
      set to each of them and reports store_shared_by == k;
  I6  WORD HONESTY: AGREED iff the channels share a module, CONFLICT iff both
      name modules and share none, WEAK iff exactly one names any, else NONE.

Plants, each of which must make the gate go RED:
  --plant-substring   the store channel matches a substring            (I2)
  --plant-disk        the store channel requires the file on disk      (I3)
  --plant-observer    `observes` ignores the component's loop          (I4)
  --plant-exclusive   a shared store is given to one component only    (I5)
  --plant-agreed      a CONFLICT is reported as AGREED                 (I6)

Usage:
  python scripts/mc_component_implementation.py [--worlds 300] [--seed 20260930]
  python scripts/mc_component_implementation.py --plant-substring
"""
from __future__ import annotations

import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import component_implementation as ci   # noqa: E402
from adaptive_apex.health.question_bank import COMPONENTS         # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-agreed: exit 1 on seed 20261003",
        "--plant-disk: exit 1 on seed 20261003",
        "--plant-exclusive: exit 1 on seed 20261003",
        "--plant-observer: exit 1 on seed 20261003",
        "--plant-substring: exit 1 on seed 20261003"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed 20261003"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20260930
        ],
        "fresh": "--seed 20261003 run on 2026-10-03"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

IMPL_PKGS = ["prospecting", "research", "testing", "runtime", "execution"]
OBS_PKGS = ["health", "reporting"]
LOOPS = [n for n, (_l, lp) in COMPONENTS.items() if lp != ci.CROSS_CUTTING]
CROSS = [n for n, (_l, lp) in COMPONENTS.items() if lp == ci.CROSS_CUTTING]


class _W:
    def __init__(self, artifact):
        self.artifact = artifact


def world(rng: random.Random):
    """A synthetic tree and wiring table, plus the TRUTH computed
    independently of the module under test."""
    n_store = rng.randint(1, 6)
    stores = ["data/d%d/s%d.jsonl" % (rng.randint(0, 2), i) for i in range(n_store)]

    # wirings: some components share a store, some have none
    picked = rng.sample(LOOPS, min(len(LOOPS), rng.randint(1, 8)))
    if rng.random() < 0.6 and CROSS:
        picked = picked + rng.sample(CROSS, rng.randint(1, len(CROSS)))
    wirings = {}
    for no in picked:
        wirings[no] = _W(rng.choice(stores))

    # modules: writers of a store, decoys naming a CONTAINING path, and
    # label-citers. Nothing is written to disk.
    mods, lits, texts = [], {}, {}

    def add(pkg, name, chains, text=""):
        rel = "adaptive_apex/%s/%s.py" % (pkg, name)
        mods.append(rel)
        lits[rel] = (set(chains), set())
        texts[rel] = text
        return rel

    writers = {}
    for i, s in enumerate(stores):
        for k in range(rng.randint(0, 2)):
            pkg = rng.choice(IMPL_PKGS)
            writers.setdefault(s, []).append(add(pkg, "w%d_%d" % (i, k), [s]))
        if rng.random() < 0.5:
            # an observer package reading the same store
            writers.setdefault(s, []).append(
                add(rng.choice(OBS_PKGS), "o%d" % i, [s]))
        if rng.random() < 0.5:
            # a DECOY: a path whose basename CONTAINS the real one's stem
            decoy = s[:-6] + "_extra.jsonl"
            add(rng.choice(IMPL_PKGS), "decoy%d" % i, [decoy])

    labelled = {}
    for no in rng.sample(list(COMPONENTS), rng.randint(0, 6)):
        label = COMPONENTS[no][0]
        pkg = rng.choice(IMPL_PKGS + OBS_PKGS)
        rel = add(pkg, "lab%d" % no, [], "about the %s here" % label)
        labelled.setdefault(no, []).append(rel)
    # a module that BOTH writes a store and cites its component's label
    for no in list(wirings):
        if rng.random() < 0.3:
            s = wirings[no].artifact
            rel = add(rng.choice(IMPL_PKGS), "both%d" % no, [s],
                      "the %s" % COMPONENTS[no][0])
            writers.setdefault(s, []).append(rel)
            labelled.setdefault(no, []).append(rel)

    return mods, lits, texts, wirings, stores, writers, labelled


def expected(mods, lits, texts, wirings, stores):
    """The truth, recomputed here from the world rather than from the module
    under test: exact basename-anchored reference, per-loop observer rule."""
    out = {}
    shares = {}
    for no, w in wirings.items():
        shares[w.artifact] = shares.get(w.artifact, 0) + 1
    for no, (label, loop) in COMPONENTS.items():
        s = wirings[no].artifact if no in wirings else None
        hits = set()
        if s:
            base = s.rsplit("/", 1)[-1]
            for m in mods:
                chains, bare = lits[m]
                if s in chains or base in bare or any(
                        c.endswith("/" + base) for c in chains):
                    hits.add(m)
        obs_pred = (lambda m: False) if loop == ci.CROSS_CUTTING else (
            lambda m: m.startswith(ci.OBSERVER_PREFIXES))
        by_store = sorted(m for m in hits if not obs_pred(m))
        observers = sorted(m for m in hits if obs_pred(m))
        by_label = sorted(m for m in mods
                          if not obs_pred(m) and label.lower() in texts[m].lower())
        agreed = sorted(set(by_store) & set(by_label))
        if by_store and by_label:
            word = "CANDIDATE_AGREED" if agreed else "CANDIDATE_CONFLICT"
        elif by_store or by_label:
            word = "CANDIDATE_WEAK"
        else:
            word = "NONE"
        out[no] = {"by_store": by_store, "by_label": by_label,
                   "observers": observers, "agreed": agreed, "word": word,
                   "shared": shares.get(s or "", 0)}
    return out


def check(d, mods, exp):
    bad = []
    # I1 partition
    if d["with_candidate"] + len(d["unimplemented"]) != d["components"]:
        bad.append("I1 components do not partition")
    if d["named_by_a_component"] + d["unnamed_parts"] != d["modules"]:
        bad.append("I1 modules do not partition")
    for no, e in exp.items():
        row = d["per_component"][no]
        # I2 exact reference (and I3: the expectation never consulted disk)
        if row["by_store"] != e["by_store"]:
            bad.append("I2/I3 c%d store links %r != %r"
                       % (no, row["by_store"], e["by_store"]))
        # I4 observer per loop
        if row["observers"] != e["observers"]:
            bad.append("I4 c%d observers %r != %r"
                       % (no, row["observers"], e["observers"]))
        if row["by_label"] != e["by_label"]:
            bad.append("I4 c%d label links %r != %r"
                       % (no, row["by_label"], e["by_label"]))
        # I5 no exclusivity
        if row["store_shared_by"] != e["shared"]:
            bad.append("I5 c%d share %r != %r"
                       % (no, row["store_shared_by"], e["shared"]))
        # I6 word honesty
        if row["word"] != e["word"]:
            bad.append("I6 c%d word %r != %r" % (no, row["word"], e["word"]))
    return bad


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    p = argparse.ArgumentParser()
    p.add_argument("--worlds", type=int, default=300)
    p.add_argument("--seed", type=int, default=20260930)
    p.add_argument("--plant-substring", action="store_true")
    p.add_argument("--plant-disk", action="store_true")
    p.add_argument("--plant-observer", action="store_true")
    p.add_argument("--plant-exclusive", action="store_true")
    p.add_argument("--plant-agreed", action="store_true")
    a = p.parse_args()
    planted = [k for k in ("substring", "disk", "observer", "exclusive", "agreed")
               if getattr(a, "plant_" + k)]

    orig_names = ci._names_store
    orig_observes = ci.observes
    orig_shares = ci.store_shares

    if a.plant_substring:
        # the fallacy: a path CONTAINING the store's stem reads as a link
        def sub(literals, store):
            chains, bare = literals
            stem = store.rsplit("/", 1)[-1][:-6]
            return any(stem in c for c in chains) or any(stem in b for b in bare)
        ci._names_store = sub
    if a.plant_disk:
        # the store must exist on disk — nothing does here, so links vanish
        def disk(literals, store):
            return orig_names(literals, store) and os.path.exists(store)
        ci._names_store = disk
    if a.plant_observer:
        # the GLOBAL rule: a health module never implements anything
        ci.observes = lambda m, no: m.startswith(ci.OBSERVER_PREFIXES)
    if a.plant_exclusive:
        # a shared store reads as owned by one component
        ci.store_shares = lambda stores: {v: 1 for v in stores.values()}
    if a.plant_agreed:
        # a CONFLICT reported as AGREED
        _od = ci.derive

        def cheerful(*args, **kw):
            d = _od(*args, **kw)
            for row in d["per_component"].values():
                if row["word"] == "CANDIDATE_CONFLICT":
                    row["word"] = "CANDIDATE_AGREED"
            return d
        ci.derive = cheerful

    rng = random.Random(a.seed)
    red, first, n_conflict = 0, None, 0
    for i in range(a.worlds):
        mods, lits, texts, wirings, stores, _w, _l = world(rng)
        exp = expected(mods, lits, texts, wirings, stores)
        n_conflict += sum(1 for e in exp.values() if e["word"] == "CANDIDATE_CONFLICT")
        ci.census_modules = lambda root, _m=mods: list(_m)
        try:
            d = ci.derive(".", wirings,
                          lambda r, _l=lits: _l[r], lambda r, _t=texts: _t[r])
        except RuntimeError:
            continue           # the silent-pass guard firing is correct
        bad = check(d, mods, exp)
        if bad:
            red += 1
            first = first or (i, bad[:2])

    ci._names_store, ci.observes, ci.store_shares = orig_names, orig_observes, orig_shares
    tag = ("PLANTED[" + ",".join(planted) + "] ") if planted else ""
    if red:
        print("MC %sRED — %d of %d worlds broke an invariant; first: %s"
              % (tag, red, a.worlds, first))
        return 1
    if planted:
        print("MC %sGREEN — the plant was NOT caught in %d worlds. The gate is "
              "not proving what it claims." % (tag, a.worlds))
        return 1
    print("MC GREEN — seed %d, %d worlds (%d conflicting components seen): "
          "I1 partition, I2 exact reference, I3 source-not-disk, I4 observer "
          "per loop, I5 no exclusivity, I6 word honesty"
          % (a.seed, a.worlds, n_conflict))
    return 0


if __name__ == "__main__":
    sys.exit(main())
