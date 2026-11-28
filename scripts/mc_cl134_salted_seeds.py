r"""CL-134 (cluster F37-SALTED-HASH-SEEDS): do the two harness seed sites now draw the same streams in
every interpreter, and does anything in the estate still derive a value from the salted builtin hash()?

    py -3.14 scripts/mc_cl134_salted_seeds.py --run-on 2026-10-08

THE DEFECT. `scripts/mc_decay_predictors.py` seeded each plant cell with
`default_rng([seed, hash(sym) % 10**6, len(fam)])` and
`adaptive_apex/research/design_sims/remediation_authority_sim.py` seeded each world's per-type
multipliers with `random.Random(hash(("types", seed)) & 0xffffffff)`. Python salts the hash of a str
(and of a tuple holding one) per interpreter, so both drew a different stream on every fresh run.

INVARIANTS (each runs ONE checker over the shipped rule and over its plants):
  I1 cross-process  the shipped seeding yields the SAME streams in child interpreters under
                    PYTHONHASHSEED 7, 11, the run day's ordinal and `random` -- over all 204 plant
                    cells of leg A and all 200 worlds of the sim.
  I2 injective      no two cells share a stream key, over the plant symbols x the estate's 20 single
                    families (where 14 families share a name LENGTH with another).
  I3 guard          `adaptive_apex/governance/salted_hash_scan.py` finds no unexplained builtin hash()
                    call and no stale allowance in the real tree, and it sees a planted one.
  I4 resume         `read_store` refuses a store drawn under another seed scheme, and accepts its own.
  I5 end-to-end     the REAL computation -- `cell_predictors` on 6 plant cells, and the sim's whole
                    `__main__` -- writes byte-identical output under two different salts.

PLANTS (each must go RED): the old decay seed (I1), the old sim seed (I1), `len(fam)` as the family's
key (I2), a seed taken from hash() in a scratch tree (I3), an allowance whose call text moved (I3),
the old resume that accepts any row (I4), the old decay seed through the real `cell_predictors` (I5).

DETERMINISM: the run day is a parameter; no clock is read. Plant DIGESTS are never written, only their
counts, because a `random` salt makes them differ run to run by design.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

R24 = {
    "red": ["old decay seed [seed, hash(sym) % 10**6, len(fam)]: streams differ across interpreters (I1)",
            "old sim seed hash(('types', seed)): rotten types differ across interpreters (I1)",
            "len(fam) as the family key: 14 of the 20 single families share a stream key (I2)",
            "a seed taken from hash() in a scratch tree: the guard reports it unexplained (I3)",
            "an allowance whose call text moved: the guard reports it stale (I3)",
            "the old resume that accepts any cached row: a mixed store is accepted (I4)",
            "the old decay seed through the real cell_predictors: rows differ across salts (I5)"],
    "green": ["cell_seed_entropy and read_store as shipped in mc_decay_predictors.py",
              "types_seed as shipped in remediation_authority_sim.py",
              "the guard over the real tree"],
    "same_path": ("I1 and I5 run the same child-interpreter harness over the shipped rule and each plant; "
                  "I2 the same duplicate count over one population; I3 the same scan; I4 the same store"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}

OUT = REPO / "artifacts" / "mc_cl134_salted_seeds.json"
DECAY_SEED = 20261002     # mc_decay_predictors' default root seed, the one addendum 510 ran
E2E_CELLS = 6             # cells of leg A the I5 child computes in full (each reads a series and a grid)


# ------------------------------------------------------------ the rules, shipped and planted

def _decay():
    import scripts.mc_decay_predictors as dp
    return dp


def _decay_shipped(sym, fam, seed):
    return _decay().cell_seed_entropy(sym, fam, seed)


def _decay_salted(sym, fam, seed):
    return [seed, hash(sym) % 10 ** 6, len(fam)]


def _sim():
    from adaptive_apex.research.design_sims import remediation_authority_sim as ras
    return ras


def _sim_tmult_shipped(seed):
    return _sim().build_world(seed)[1]


def _sim_tmult_salted(seed):
    ras = _sim()
    trng = random.Random(hash(("types", seed)) & 0xffffffff)
    return {(c, t): ras.ROTTEN_MULT if trng.random() < ras.ROTTEN_SHARE else 1.0
            for c in ras.CLASS_MIX for t in range(ras.TYPES_PER_CLASS)}


def _digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode("utf-8")).hexdigest()


def child_output(rule):
    """What one child interpreter computes for a rule: a digest over the whole population."""
    import numpy as np
    if rule in ("decay_shipped", "decay_salted"):
        f = _decay_shipped if rule == "decay_shipped" else _decay_salted
        out = []
        for _, sym, _, fam in _decay().plant_cells():
            out.append([sym, fam, [round(float(x), 15) for x in np.random.default_rng(f(sym, fam, DECAY_SEED)).random(4)]])
        return _digest(out)
    if rule in ("sim_shipped", "sim_salted"):
        ras = _sim()
        f = _sim_tmult_shipped if rule == "sim_shipped" else _sim_tmult_salted
        out = [sorted(f(ras.BASE_SEED + s * 7919).items()) for s in range(ras.N_SEEDS)]
        return _digest([[[list(k), v] for k, v in w] for w in out])
    if rule in ("decay_e2e_shipped", "decay_e2e_salted"):
        dp = _decay()
        import scripts.plant_strategies as ps
        import scripts.loop_background as lb
        f = _decay_shipped if rule == "decay_e2e_shipped" else _decay_salted
        rows = []
        for _, sym, code, fam in dp.plant_cells()[:E2E_CELLS]:
            x = dp.cell_predictors(ps._series(code), fam, ps.DEV_N, lb.DEFAULT_COST,
                                   np.random.default_rng(f(sym, fam, DECAY_SEED)))
            rows.append([sym, fam, x])
        return _digest(rows)
    raise SystemExit(f"unknown rule {rule}")


def _run_child(args, hash_seed, timeout=1800):
    env = dict(os.environ, PYTHONHASHSEED=str(hash_seed), PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable] + args, cwd=str(REPO), env=env, capture_output=True,
                       text=True, encoding="utf-8", timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"child {args} under PYTHONHASHSEED={hash_seed} failed: {p.stderr[-2000:]}")
    return p.stdout


def i1_cross_process(rule, hash_seeds):
    """GREEN when every interpreter computed the same digest for the rule."""
    outs = [_run_child([__file__, "--child", rule], h).strip() for h in hash_seeds]
    distinct = len(set(outs))
    return {"rule": rule, "interpreters": len(outs), "distinct_digests": distinct,
            "digest": outs[0] if distinct == 1 else None,
            "verdict": "GREEN" if distinct == 1 else "RED"}


# ------------------------------------------------------------ I2

def i2_population():
    import scripts.run_specifications as rs
    syms = sorted({sym for _, sym, _, _ in _decay().plant_cells()})
    return [(s, f) for s in syms for f in sorted(rs.SINGLE)]


def i2_injective(keyfn, cells):
    """GREEN when no two cells share a stream key. The plant isolates len(fam) by holding the
    symbol's part of the key exact, so only the family's part can collide."""
    keys = [json.dumps(keyfn(s, f)) for s, f in cells]
    dup = len(keys) - len(set(keys))
    return {"cells": len(cells), "duplicates": dup, "verdict": "GREEN" if dup == 0 else "RED"}


def _key_shipped(sym, fam):
    return _decay_shipped(sym, fam, DECAY_SEED)


def _key_len_fam(sym, fam):
    return [DECAY_SEED, sym, len(fam)]


# ------------------------------------------------------------ I3

def i3_guard_real():
    from adaptive_apex.governance import salted_hash_scan as sc
    sites = sc.scan(str(REPO))
    bad, stale = sc.unexplained(sites), sc.stale_allowances(sites)
    return {"calls": len(sites), "unexplained": [f"{s.path}:{s.line}" for s in bad],
            "stale": [f"{p}  {t}" for p, t in stale],
            "verdict": "GREEN" if not bad and not stale else "RED"}


def i3_guard_planted(kind):
    """The same scan over a scratch tree holding one planted defect. RED = the guard saw it."""
    from adaptive_apex.governance import salted_hash_scan as sc
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "scripts"))
        p = os.path.join(d, "scripts", "mc_planted.py")
        if kind == "seed":
            src = "import random\n\ndef world(name):\n    return random.Random(hash(name))\n"
        elif kind == "moved_allowance":
            # the row_integrity call with its argument edited: the allowance no longer matches it
            os.makedirs(os.path.join(d, "adaptive_apex", "health"))
            p = os.path.join(d, "adaptive_apex", "health", "row_integrity.py")
            src = "def k(raw):\n    return hash(raw.strip())\n"
        else:  # the twin: the word in a comment and a docstring is not a call
            src = '"""never hash() a seed"""\n# hash(x) is salted\nX = 1\n'
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(src)
        sites = sc.scan(d)
        bad = sc.unexplained(sites)
    return {"kind": kind, "calls": len(sites), "unexplained": len(bad),
            "verdict": "GREEN" if not bad else "RED"}


# ------------------------------------------------------------ I4

def _legacy_resume(store, seed):
    return [json.loads(l) for l in store.read_text(encoding="utf-8").splitlines() if l.strip()]


def i4_resume(reader, rows):
    """GREEN when the reader refuses a store mixing two draws and accepts a store of its own."""
    dp = _decay()
    with tempfile.TemporaryDirectory() as d:
        mixed = Path(d) / "mixed.jsonl"
        own = Path(d) / "own.jsonl"
        own_rows = [dict(r, seed=DECAY_SEED, seed_scheme=dp.SEED_SCHEME) for r in rows]
        mixed.write_text("\n".join(json.dumps(r) for r in own_rows[:1] + rows[1:2]) + "\n", encoding="utf-8")
        own.write_text("\n".join(json.dumps(r) for r in own_rows) + "\n", encoding="utf-8")
        try:
            reader(mixed, DECAY_SEED)
            refused = False
        except SystemExit:
            refused = True
        accepted_own = len(reader(own, DECAY_SEED)) == len(own_rows)
    return {"mixed_refused": refused, "own_accepted": accepted_own,
            "verdict": "GREEN" if refused and accepted_own else "RED"}


# ------------------------------------------------------------ I5

def i5_sim_main(hash_seeds):
    outs = [_run_child([str(REPO / "adaptive_apex" / "research" / "design_sims" / "remediation_authority_sim.py")], h)
            for h in hash_seeds]
    distinct = len(set(outs))
    return {"rule": "sim __main__", "interpreters": len(outs), "distinct_outputs": distinct,
            "verdict": "GREEN" if distinct == 1 else "RED"}


# ------------------------------------------------------------ the run

def run(run_on: str) -> dict:
    fresh = date.fromisoformat(run_on).toordinal()
    seeds = R24["seeds"]["fixed"] + [fresh]
    hash_seeds = seeds + ["random"]
    res = {"run_on": run_on, "hash_seeds": seeds + ["random"], "decay_seed": DECAY_SEED,
           "invariants": {}, "plants": {}}
    inv, pl = res["invariants"], res["plants"]
    inv["I1_decay"] = i1_cross_process("decay_shipped", hash_seeds)
    inv["I1_sim"] = i1_cross_process("sim_shipped", hash_seeds)
    pop = i2_population()
    inv["I2_injective"] = i2_injective(_key_shipped, pop)
    inv["I3_guard_real"] = i3_guard_real()
    inv["I3_guard_twin"] = i3_guard_planted("comment_only")
    sample = [json.loads(l) for l in (REPO / "data" / "plants" / "decay_predictors_20261002.jsonl")
              .read_text(encoding="utf-8").splitlines()[:3]]
    inv["I4_resume"] = i4_resume(_decay().read_store, sample)
    inv["I5_decay_e2e"] = i1_cross_process("decay_e2e_shipped", seeds[:2])
    inv["I5_sim_main"] = i5_sim_main(seeds[:2])
    pl["old_decay_seed_I1"] = i1_cross_process("decay_salted", hash_seeds)
    pl["old_sim_seed_I1"] = i1_cross_process("sim_salted", hash_seeds)
    pl["len_fam_key_I2"] = i2_injective(_key_len_fam, pop)
    pl["hash_seed_in_tree_I3"] = i3_guard_planted("seed")
    pl["moved_allowance_I3"] = i3_guard_planted("moved_allowance")
    pl["legacy_resume_I4"] = i4_resume(_legacy_resume, sample)
    pl["old_decay_seed_e2e_I5"] = i1_cross_process("decay_e2e_salted", seeds[:2])

    green = all(v["verdict"] == "GREEN" for v in inv.values())
    red = [k for k, v in pl.items() if v["verdict"] == "RED"]
    res["plants_ran"] = len(pl)
    res["plants_red"] = len(red)
    res["verdict"] = ("GREEN" if green and len(red) == len(pl) else "RED") + \
        f": {sum(v['verdict'] == 'GREEN' for v in inv.values())} of {len(inv)} invariants GREEN, " \
        f"{len(red)} of {len(pl)} plants RED ({len(pl)} ran)"
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", help="the run day (YYYY-MM-DD); the fresh seed is its ordinal")
    ap.add_argument("--child", help=argparse.SUPPRESS)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if a.child:
        print(child_output(a.child))
        return 0
    if not a.run_on:
        ap.error("--run-on is required: the gate reads no clock")
    res = run(a.run_on)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for k, v in list(res["invariants"].items()) + list(res["plants"].items()):
        print(f"  {k:26s} {v['verdict']}  " + json.dumps({x: y for x, y in v.items() if x not in ('verdict', 'digest')}))
    print(res["verdict"])
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
