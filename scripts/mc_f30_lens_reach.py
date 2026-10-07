"""MC gate for F30-LENS-REACH-STALE (CL-129) — a reader of the reach census
says "reached" only from a positive record that still describes the tree.

THE GAP (R3). `adaptive_apex/health/protocol_lens.py` `reach_of` read *"a
module on disk and in the census's unreached list is unreached; otherwise it
is in a running closure"*. The census recorded only what it found
UNREACHED, so every reader had to infer presence from absence, and a module
born after the census was graded reached. The repair: the census records its
POSITIVE list and the content digest of the tree it read; a reader trusts it
only while the digest matches, recomputes the closure by the same walker
when it does not, and grades a file it can neither verify nor recompute as
UNCENSUSED, never reached (`reach.verified_reach`).

THE WORLDS. Each world is a real tree on disk: a nightly entry importing a
random subset of N modules, a census taken by the shipped `reach.survey`,
then one day of edits drawn at the rates MEASURED on this tree on 2026-10-07
(18 modules born in the day the census covered, 5 of them wired; 4 modules
wired since; cut-offs, which the row did not name, at a rate chosen a priori
of one module in fifty — no store records them). Truth is the closure
recomputed after the edits. Three readers are graded against it on the
SAME tree:

  P0  the old rule: on disk and not on the unreached list => reached
  P1  the row's remedy taken literally: reached only if on the census's
      positive list; never recompute
  P2  the shipped view: `reach.verified_reach`

WHAT IS CHECKED:
  I1  P2 makes no false-safe call (graded reached, truly unreached) and no
      false alarm, in every world.
  I2  P0 makes false-safe calls (the defect reproduces off the real code).
  I3  P1 is NOT sufficient: it raises false alarms on modules born-and-wired
      or wired since, AND false-safe calls on modules cut off since — the
      direction the row did not name. The remedy the row suggests is refuted
      on its own measurement, which is why the build recomputes.
  I4  in worlds with NO edits P2 reads basis "census" (the record is used,
      not recomputed) — the digest does not cry wolf.
  I5  the gate is deterministic: the whole run twice, figures identical.

THE PLANTS, each MUST read RED on the same worlds: P0 in place of P2 (I1);
a digest that ignores content (cut-offs and touches missed, I1); the digest
taken AFTER the closure while a file changes mid-census (I1); the fallback
that counts an uncensused file reached (I1, in no-entry worlds); a digest
that hashes mtimes rather than content (I4, a touch reads as a change).

DETERMINISM: no clock in a verdict; seeds fixed and stated; the fresh seed is
derived from the run day passed in, never read from the wall clock.

    py -3.14 scripts/mc_f30_lens_reach.py --run-on 2026-10-07 [--worlds 60]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
import shutil
import sys
import tempfile
from typing import Callable, Dict, List

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import reach  # noqa: E402

R24 = {
    "red": ["the old absence rule in place of the verified view (I1 false-safe)",
            "a digest that ignores content: a cut-off since the census is trusted (I1)",
            "the digest taken after the closure while a file changes mid-census (I1)",
            "a fallback that counts an uncensused file reached (I1, no-entry worlds)",
            "a digest over mtimes: a touch without change reads stale (I4)"],
    "green": ["the shipped reach.verified_reach: no false-safe call and no false "
              "alarm in any world, and basis 'census' in every unedited world"],
    "same_path": "one tree per world on disk, one census by reach.survey, one set of "
                 "edits; every reader and every plant graded against the same "
                 "recomputed closure",
    "seeds": {"fixed": [7, 11, 29], "fresh": "derived from --run-on"},
}

NIGHTLY = "scripts/run_health_checker.py"
#: MEASURED 2026-10-07 on this tree (station 1): 532 modules in the census,
#: 550 on disk the same day — 18 born; of those 5 were in a running closure.
#: 4 census-unreached modules were reached by then.
BIRTH_RATE = 18 / 532
BIRTH_WIRED = 5 / 18
WIRE_RATE = 4 / 258
#: CHOSEN A PRIORI: no store records a cut-off; one in fifty reached
#: modules a day is a stress rate, not a measurement.
CUT_RATE = 1 / 50


def _w(root: pathlib.Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _nightly(root: pathlib.Path, wired: List[str]) -> None:
    _w(root, NIGHTLY, "".join(f"import adaptive_apex.mods.{m}\n" for m in sorted(wired)) or "X = 0\n")


def _rel(m: str) -> str:
    return f"adaptive_apex/mods/{m}.py"


def build_world(root: pathlib.Path, rng: random.Random, n: int, edit: bool,
                entry_after: bool = True) -> Dict[str, object]:
    _w(root, "adaptive_apex/__init__.py", "")
    _w(root, "adaptive_apex/mods/__init__.py", "")
    mods = [f"m{i:03d}" for i in range(n)]
    for m in mods:
        _w(root, _rel(m), f"X = {rng.randrange(1000)}\n")
    wired = [m for m in mods if rng.random() < 0.5]
    _nightly(root, wired)
    census = reach.survey(str(root))
    if not edit:
        return {"census": census, "kinds": {}}
    kinds: Dict[str, str] = {}
    unwired = [m for m in mods if m not in wired]
    for m in list(unwired):
        if rng.random() < WIRE_RATE * 8:          # stressed so a world sees a few
            wired.append(m)
            kinds[_rel(m)] = "wired_since"
    for m in [x for x in wired if _rel(x) not in kinds]:
        if rng.random() < CUT_RATE * 4:
            wired.remove(m)
            kinds[_rel(m)] = "cut_since"
    born = max(1, int(round(n * BIRTH_RATE * 4)))
    for i in range(born):
        m = f"b{i:03d}"
        _w(root, _rel(m), "Y = 1\n")
        if rng.random() < BIRTH_WIRED:
            wired.append(m)
            kinds[_rel(m)] = "born_wired"
        else:
            kinds[_rel(m)] = "born_unwired"
    _nightly(root, wired)
    if not entry_after:
        (root / NIGHTLY).unlink()
    return {"census": census, "kinds": kinds}


# ---- the readers --------------------------------------------------------

def p0_old(root: str, census: dict) -> Callable[[str], bool]:
    un = set(census.get("unreached") or ())
    return lambda m: m not in un


def p1_positive_only(root: str, census: dict) -> Callable[[str], bool]:
    pos = set(census.get("reached_files") or ())
    return lambda m: m in pos


def p2_shipped(root: str, census: dict) -> Callable[[str], bool]:
    view = reach.verified_reach(root, census)
    return lambda m: view.state(m) == "reached"


def score(root: pathlib.Path, census: dict, reader, kinds: Dict[str, str]) -> Dict[str, object]:
    truth = set(reach.reached_files(str(root)))
    said = reader(str(root), census)
    fs, fa, by_kind = 0, 0, {}
    for m in reach.package_modules(str(root)):
        r, t = said(m), m in truth
        k = kinds.get(m, "unchanged")
        if r and not t:
            fs += 1
            by_kind.setdefault(k, [0, 0])[0] += 1
        elif t and not r:
            fa += 1
            by_kind.setdefault(k, [0, 0])[1] += 1
    return {"false_safe": fs, "false_alarm": fa, "by_kind": by_kind}


# ---- the plants -----------------------------------------------------------

def _with(patches: Dict[str, object], fn):
    saved = {k: getattr(reach, k) for k in patches}
    try:
        for k, v in patches.items():
            setattr(reach, k, v)
        return fn()
    finally:
        for k, v in saved.items():
            setattr(reach, k, v)


def _mtime_digest(root: str = ".") -> str:
    h = hashlib.sha256()
    for p in sorted(pathlib.Path(root).rglob("*.py")):
        h.update(p.as_posix().encode() + str(p.stat().st_mtime_ns).encode())
    return h.hexdigest()


class _Uncensused:
    """Fallback plant: unverified view where an uncensused file reads reached."""

    def __init__(self, view):
        self.view = view

    def state(self, rel):
        s = self.view.state(rel)
        return "reached" if s == "uncensused" else s


def run(seeds: List[int], worlds: int, n: int) -> Dict[str, object]:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="mc_f30_"))
    out: Dict[str, object] = {"readers": {}, "plants": {}, "unedited_basis": {}}
    try:
        agg = {k: {"false_safe": 0, "false_alarm": 0, "by_kind": {}} for k in ("P0", "P1", "P2")}
        plants = {k: {"false_safe": 0, "false_alarm": 0, "unedited_not_census": 0}
                  for k in ("old_rule", "content_blind_digest", "digest_after_closure",
                            "uncensused_reads_reached", "mtime_digest")}
        unedited = {"census": 0, "other": 0}
        wid = 0
        for seed in seeds:
            for w in range(worlds):
                wid += 1
                rng = random.Random(f"F30:{seed}:{w}")
                root = tmp / f"w{wid}"
                world = build_world(root, rng, n, edit=True)
                census, kinds = world["census"], world["kinds"]
                for name, reader in (("P0", p0_old), ("P1", p1_positive_only), ("P2", p2_shipped)):
                    s = score(root, census, reader, kinds)
                    a = agg[name]
                    a["false_safe"] += s["false_safe"]
                    a["false_alarm"] += s["false_alarm"]
                    for k, (fs, fa) in s["by_kind"].items():
                        cur = a["by_kind"].setdefault(k, [0, 0])
                        cur[0] += fs
                        cur[1] += fa
                # plant: the old rule shipped as the view
                s = score(root, census, p0_old, kinds)
                plants["old_rule"]["false_safe"] += s["false_safe"]
                # plant: a digest blind to content (constant) — trusts any census
                s = _with({"tree_digest": lambda r=".": "const"},
                          lambda: score(root, dict(census, tree_digest="const"), p2_shipped, kinds))
                plants["content_blind_digest"]["false_safe"] += s["false_safe"]
                plants["content_blind_digest"]["false_alarm"] += s["false_alarm"]
                # plant: digest taken after the closure while a file changes mid-census
                r2 = tmp / f"w{wid}x"
                build_world(r2, random.Random(f"F30:{seed}:{w}"), n, edit=False)
                real_rf = reach.reached_files

                def _changing(r, _real=real_rf, _root=r2):
                    got = _real(r)
                    _nightly(_root, [])                      # every import cut mid-census
                    return got

                def _late_survey(_root=r2, _real=real_rf):
                    reach.reached_files = _changing
                    try:
                        live = reach.reached_files(str(_root))
                    finally:
                        reach.reached_files = _real
                    mods = reach.package_modules(str(_root))
                    return {"unreached": [m for m in mods if m not in live],
                            "reached_files": sorted(live),
                            "tree_digest": reach.tree_digest(str(_root))}   # AFTER
                late = _late_survey()
                s = score(r2, late, p2_shipped, {})
                plants["digest_after_closure"]["false_safe"] += s["false_safe"]
                # the shipped survey on the same mid-census change must stay honest
                r3 = tmp / f"w{wid}y"
                build_world(r3, random.Random(f"F30:{seed}:{w}"), n, edit=False)
                reach.reached_files = lambda r, _real=real_rf, _root=r3: (
                    _real(r), _nightly(_root, []))[0]
                try:
                    honest = reach.survey(str(r3))
                finally:
                    reach.reached_files = real_rf
                s = score(r3, honest, p2_shipped, {})
                agg["P2"]["false_safe"] += s["false_safe"]
                agg["P2"]["false_alarm"] += s["false_alarm"]
                # plant: no entry to recompute from, uncensused read as reached
                r4 = tmp / f"w{wid}z"
                wz = build_world(r4, random.Random(f"F30:{seed}:{w}"), n, edit=True,
                                 entry_after=False)

                def _fallback_plant(root_s, c):
                    v = _Uncensused(reach.verified_reach(root_s, c))
                    return lambda m: v.state(m) == "reached"

                truth_z = set()    # nothing runs under r4: nothing is reached
                said = _fallback_plant(str(r4), wz["census"])
                plants["uncensused_reads_reached"]["false_safe"] += sum(
                    1 for m in reach.package_modules(str(r4))
                    if said(m) and m not in truth_z and wz["kinds"].get(m, "").startswith("born"))
                said2 = p2_shipped(str(r4), wz["census"])
                agg["P2"]["false_safe"] += sum(
                    1 for m in reach.package_modules(str(r4))
                    if said2(m) and m not in truth_z and wz["kinds"].get(m, "").startswith("born"))
                # I4: an unedited world, then a touch without change
                r5 = tmp / f"w{wid}u"
                wu = build_world(r5, random.Random(f"F30:{seed}:{w}"), n, edit=False)
                p = r5 / _rel("m000")
                p.write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
                b = reach.verified_reach(str(r5), wu["census"]).basis
                unedited["census" if b == "census" else "other"] += 1
                mt_census = dict(wu["census"])
                b2 = _with({"tree_digest": _mtime_digest},
                           lambda: (mt_census.update(tree_digest="recorded-before-touch"),
                                    reach.verified_reach(str(r5), mt_census).basis)[1])
                if b2 != "census":
                    plants["mtime_digest"]["unedited_not_census"] += 1
                for d in (root, r2, r3, r4, r5):
                    shutil.rmtree(d, ignore_errors=True)
        out["readers"] = agg
        out["plants"] = plants
        out["unedited_basis"] = unedited
        out["worlds"] = wid
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def verdict(res: Dict[str, object]) -> Dict[str, object]:
    a, p, u = res["readers"], res["plants"], res["unedited_basis"]
    inv = {
        "I1_shipped_exact": a["P2"]["false_safe"] == 0 and a["P2"]["false_alarm"] == 0,
        "I2_old_rule_false_safe": a["P0"]["false_safe"] > 0,
        "I3_row_remedy_insufficient": (a["P1"]["false_alarm"] > 0
                                       and a["P1"]["by_kind"].get("cut_since", [0, 0])[0] > 0),
        "I4_unedited_uses_census": u["other"] == 0 and u["census"] == res["worlds"],
    }
    red = {
        "old_rule": p["old_rule"]["false_safe"] > 0,
        "content_blind_digest": p["content_blind_digest"]["false_safe"] > 0,
        "digest_after_closure": p["digest_after_closure"]["false_safe"] > 0,
        "uncensused_reads_reached": p["uncensused_reads_reached"]["false_safe"] > 0,
        "mtime_digest": p["mtime_digest"]["unedited_not_census"] > 0,
    }
    return {"invariants": inv, "plants_red": red}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--worlds", type=int, default=12)
    ap.add_argument("--modules", type=int, default=40)
    ap.add_argument("--out", default=str(REPO / "artifacts" / "mc_f30_lens_reach.json"))
    args = ap.parse_args()
    fresh = int(hashlib.sha256(args.run_on.encode()).hexdigest()[:8], 16) % 10_000
    seeds = R24["seeds"]["fixed"] + [fresh]
    first = run(seeds, args.worlds, args.modules)
    second = run(seeds, args.worlds, args.modules)
    v = verdict(first)
    v["invariants"]["I5_deterministic"] = json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    n_plants = len(v["plants_red"])
    n_red = sum(v["plants_red"].values())
    ok = all(v["invariants"].values()) and n_red == n_plants
    rec = {"run_on": args.run_on, "seeds": seeds, "worlds": first["worlds"],
           "modules_per_world": args.modules, "result": first, **v,
           "verdict": (f"{'GREEN' if ok else 'RED'} — {sum(v['invariants'].values())} of "
                       f"{len(v['invariants'])} invariants hold; {n_red} of {n_plants} plants "
                       f"ran and read RED, over {first['worlds']} worlds")}
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(args.out).write_text(json.dumps(rec, indent=1, sort_keys=True), encoding="utf-8")
    print(rec["verdict"])
    print(json.dumps({k: first["readers"][k] for k in ("P0", "P1", "P2")}, sort_keys=True))
    print(json.dumps(v, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
