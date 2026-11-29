"""Station 1 for the L07 cluster (fault log CL-80, CL-81, and CL-43's record
half): what does a frozen spawn record actually say about how its strategy was
born?

WHERE THE FIGURES COME FROM, and why a field grep finds nothing. `spawn()`
freezes `origin`, `origin_reference` and `tier` on a `SpawnedStrategy`, then
registers a `Trial` whose only carrier for them is ONE FREE-TEXT FIELD:

    basis = f"spawned from shape {shape!r} via {map_version} (cutoff ...); "
            f"origin {origin}: {origin_reference}; tier {tier}"

So `data/trials/kc4_pool.jsonl` has no `tier` key at all — 164,672 rows, one
key-shape, and `tier` is not among them. CL-80 quotes that store for a tier
count, which is right about the number and wrong about the form: the tier is
PROSE inside `basis`. This parses it rather than grepping for a field.

WHAT IT MEASURES:

  1  TIER, parsed from `basis`, over every registered spawn — CL-80's
     "18,598 of 18,598 read tier known_known".
  2  ORIGIN and ORIGIN_REFERENCE, likewise — CL-81's "11,328 of 18,598 carry
     Faber (2007)", AND the split the row explicitly says was NOT re-derived:
     how many of those sit on a shape other than `ma_cross`.
  3  THE CONTRADICTION (R4 clause a). The loop's own progress rows DO carry a
     `tier` field, written by `mark(...)` from a locally computed value. Both
     are counted, so "two owners disagree" is a measurement rather than a
     claim.
  4  HOW MANY DERIVATIONS of the tier rule exist, by AST — the rule is written
     out in `loop_background` and also derived, differently, inside
     `spawn._derive_tier`, which cannot see the family at all.
  5  WHAT CAN BE GROUPED ON (CL-43): whether any closed, machine-readable field
     carries the route, or only prose.

It asserts nothing and fixes nothing. No clock in any decision; the only dates
are each row's own.

Usage:  py -3.14 scripts/measure_spawn_provenance.py [--json PATH]
"""

from __future__ import annotations

import argparse
import ast
import collections
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # F200: never rebind; a dropped wrapper closes the shared buffer
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

POOL = os.path.join("data", "trials", "kc4_pool.jsonl")
PROGRESS = os.path.join("data", "loop_state", "bg_progress.jsonl")
LOOP = os.path.join("scripts", "loop_background.py")
SPAWN = os.path.join("adaptive_apex", "research", "spawn.py")

#: the three spans `spawn()` writes into one `basis` string
RE_ORIGIN = re.compile(r"origin ([a-z-]+): (.*?); tier ([a-z_]+)", re.S)
RE_SHAPE = re.compile(r"spawned from shape '([^']+)'")


def from_pool(root: str = ".") -> dict:
    out = {"rows": 0, "spawn_rows": 0, "tier": collections.Counter(),
           "origin": collections.Counter(), "shape": collections.Counter(),
           "faber": 0, "faber_by_shape": collections.Counter(),
           "unparsed_basis": 0, "events": collections.Counter(),
           "citation_by_shape": collections.defaultdict(collections.Counter)}
    path = os.path.join(root, POOL)
    if not os.path.isfile(path):
        return out
    with open(path, "rb") as fh:
        for raw in fh:
            if b"spawned from shape" not in raw:
                # not a spawn registration: a retrospective or resolved row
                try:
                    r = json.loads(raw)
                except ValueError:
                    continue
                out["rows"] += 1
                out["events"][str(r.get("event"))] += 1
                continue
            try:
                r = json.loads(raw)
            except ValueError:
                continue
            out["rows"] += 1
            out["spawn_rows"] += 1
            out["events"][str(r.get("event"))] += 1
            basis = str(r.get("basis") or "")
            m = RE_ORIGIN.search(basis)
            s = RE_SHAPE.search(basis)
            shape = s.group(1) if s else "?"
            out["shape"][shape] += 1
            if not m:
                out["unparsed_basis"] += 1
                continue
            origin, ref, tier = m.group(1), m.group(2), m.group(3)
            out["origin"][origin] += 1
            out["tier"][tier] += 1
            # the citation is the tail of the reference, after the screen id
            cite = ref.split("; ")[-1].strip()
            out["citation_by_shape"][shape][cite[:60]] += 1
            if "Faber" in ref:
                out["faber"] += 1
                out["faber_by_shape"][shape] += 1
    out["citation_by_shape"] = {k: dict(v) for k, v
                               in out["citation_by_shape"].items()}
    return out


def from_progress(root: str = ".") -> dict:
    """The OTHER owner of the tier: the loop's own progress rows."""
    out = {"rows": 0, "tier": collections.Counter(),
           "tier_by_family": collections.defaultdict(collections.Counter)}
    path = os.path.join(root, PROGRESS)
    if not os.path.isfile(path):
        return out
    with open(path, "rb") as fh:
        for raw in fh:
            if b'"tier"' not in raw:
                continue
            try:
                r = json.loads(raw)
            except ValueError:
                continue
            out["rows"] += 1
            t = str(r.get("tier"))
            out["tier"][t] += 1
            out["tier_by_family"][str(r.get("family"))][t] += 1
    out["tier_by_family"] = {k: dict(v) for k, v in out["tier_by_family"].items()}
    return out


def tier_derivations(root: str = ".") -> list:
    """Every place the tier rule is written out, by AST.

    A rule with one owner has one derivation. This counts them rather than
    asserting there is more than one.
    """
    found = []
    for rel in (LOOP, SPAWN):
        path = os.path.join(root, rel)
        src = open(path, encoding="utf-8").read()
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            seg = ast.get_source_segment(src, node) or ""
            if not isinstance(node, (ast.Assign, ast.Return, ast.IfExp)):
                continue
            if "known_unknown" not in seg or "known_known" not in seg:
                continue
            # the innermost expression only: skip the enclosing statement when
            # its child already matched
            found.append({"file": rel.replace("\\", "/"), "line": node.lineno,
                          "kind": type(node).__name__,
                          "reads_family": ("eff_name" in seg
                                           or "family" in seg),
                          "source": " ".join(seg.split())[:120]})
    # keep the outermost per line, so one rule is counted once
    best = {}
    for f in found:
        key = (f["file"], f["line"])
        if key not in best or len(f["source"]) > len(best[key]["source"]):
            best[key] = f
    return sorted(best.values(), key=lambda f: (f["file"], f["line"]))


def groupable(root: str = ".") -> dict:
    """CL-43: is there any CLOSED field to fold performance by route?"""
    src = open(os.path.join(root, SPAWN), encoding="utf-8").read()
    tree = ast.parse(src)
    fields = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "SpawnedStrategy":
            for st in node.body:
                if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
                    fields.append(st.target.id)
    # which of them reach the registered Trial as their OWN key?
    trial_keys = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Trial":
            trial_keys = [k.arg for k in node.keywords]
    return {"spawned_strategy_fields": fields, "trial_keys": trial_keys,
            "provenance_fields_with_their_own_trial_key":
                [f for f in ("origin", "origin_reference", "tier", "shape")
                 if f in trial_keys]}


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    pool, prog = from_pool(a.root), from_progress(a.root)
    der, grp = tier_derivations(a.root), groupable(a.root)

    print(f"1. THE FROZEN RECORD, parsed from the Trial's `basis` prose "
          f"({pool['rows']} rows in the pool, {pool['spawn_rows']} of them "
          f"spawn registrations; {pool['unparsed_basis']} unparsed)")
    print(f"   tier:   {dict(pool['tier'])}")
    print(f"   origin: {dict(pool['origin'])}")
    print(f"   shapes: {dict(pool['shape'].most_common(8))}")

    print(f"\n2. CL-81 — the Faber citation: {pool['faber']} of "
          f"{pool['spawn_rows']} spawn rows carry it")
    other = {k: v for k, v in pool["faber_by_shape"].items() if k != "ma_cross"}
    print(f"   ON A SHAPE OTHER THAN ma_cross (the split the row says was NOT "
          f"re-derived): {sum(other.values())}")
    for k, v in sorted(other.items(), key=lambda kv: -kv[1])[:10]:
        print(f"      {v:>6}  {k}")

    print(f"\n3. THE OTHER OWNER — the loop's own progress rows "
          f"({prog['rows']} carry a tier FIELD)")
    print(f"   tier: {dict(prog['tier'])}")
    print("   >> the frozen record and the progress row are two owners of one "
          "fact; the counts above are what each says")

    print(f"\n4. DERIVATIONS OF THE TIER RULE: {len(der)}")
    for d in der:
        print(f"   {d['file']}:{d['line']:<5} {d['kind']:<6} "
              f"reads the family: {d['reads_family']}")
        print(f"      {d['source']}")

    print(f"\n5. CL-43 — what can be GROUPED on")
    print(f"   SpawnedStrategy fields: {grp['spawned_strategy_fields']}")
    print(f"   Trial keys:             {grp['trial_keys']}")
    print(f"   provenance fields with their own Trial key: "
          f"{grp['provenance_fields_with_their_own_trial_key'] or 'NONE — '
             'origin, origin_reference, tier and shape reach disk only inside '
             'the one `basis` string'}")

    if a.json:
        out = {"pool": {k: (dict(v) if isinstance(v, collections.Counter) else v)
                        for k, v in pool.items()},
               "progress": {k: (dict(v) if isinstance(v, collections.Counter)
                                else v) for k, v in prog.items()},
               "tier_derivations": der, "groupable": grp}
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str)
        print("\nwrote", a.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
