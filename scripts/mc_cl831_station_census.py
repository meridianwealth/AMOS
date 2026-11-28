"""F214 / CL-831: a MUTATION simulation of the tester cycle's stub census.

It writes its record to artifacts/mc_cl831_station_census.json (with --write).

The question (research/R-CL831-cycle-station-stubs.md): does the pair of legs in
tests/test_cl831_cycle_stations_stubbed.py catch the next station someone adds to
`scripts/loop_tester.py` `one_cycle` without a stub? The pair is:
  - the source CENSUS: `_timed` names and in-body imports against tests/tester_cycle_stubs.py;
  - the BEHAVIOURAL leg: the real cycle over a planted root, where nothing may change.

Each world is a copy of `one_cycle`'s real source with ONE station added that WRITES under
the cycle's root. The station is drawn from four shapes:
  timed    a `_timed(timing, NAME)` block, the cycle's own idiom;
  bare     the same block with no `_timed` wrapper;
  aliased  `import M as _x` and a call, with no `_timed`;
  moved    an existing station's import retargeted to another module (the table's
           name kept, its target dead), so a stub by name misses it.
The anchor (which station block it goes before), the station name and the store path are
drawn per world. The mutated function is executed in the real module's namespace, under
the real stub set, over a fresh planted root.

Pre-registered bar, fixed before the first run:
  I1  the PAIR catches 100% of worlds in every shape;
  I2  the unmutated cycle under the stub set: no leg alarms;
  I3  PLANT `--plant-head-stubs`: the HEAD hand list (no stub for regime_sizing_shadow) on
      the unmutated cycle is RED on the behavioural leg. That is the CL-831 fault, reproduced
      in any tree.
A shape caught by one leg only is recorded as that leg's reason to exist.
"""
from __future__ import annotations

import argparse
import ast
import json
import pathlib
import random
import sys
import tempfile
import types

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))



def _legs():
    """The test's own legs, imported when the gate RUNS, never at import: the landed-tree
    import check (CL-533) exports the code roots only, not tests/."""
    from tests import tester_cycle_stubs as stubs
    from tests import test_cl831_cycle_stations_stubbed as legs
    return stubs, legs

R24 = {
    "red": [
        "--plant-head-stubs: the HEAD hand list, every station stubbed except "
        "regime_sizing_shadow, on the UNMUTATED cycle over a planted root. I3 RED: the "
        "behavioural leg sees the shadow's appends. That proves the leg sees the CL-831 "
        "fault itself, in a tree with no live stores, where the old drivers read green.",
    ],
    "green": [
        "the unmutated cycle under tests/tester_cycle_stubs.py: no census or behavioural "
        "alarm (I2), and every mutated world, over four shapes, is caught by the pair (I1).",
    ],
    "same_path": (
        "Every world, the healthy run and the plant run through the same run_world(): the "
        "real one_cycle source (mutated or not), exec'd in scripts.loop_tester's own "
        "namespace under the same stub_cycle, over a planted root from the test's own _plant."),
    "seeds": {
        "fixed": [831, 20261118],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

SHAPES = ("timed", "bare", "aliased", "moved")
SIM_MOD = "cl831_sim_station"
_RS_IMPORT = "from adaptive_apex.testing.regime_sizing_shadow import measure as _rs_measure"


def _sim_module(name: str) -> types.ModuleType:
    """A station module whose functions append under the root they are given."""
    from adaptive_apex.governance.locked_append import append_line
    mod = types.ModuleType(name)

    def write(root, on):
        append_line(str(pathlib.Path(root, "data", "sim", f"{name}.jsonl")),
                    json.dumps({"on": on}))
        return {"written": 1}
    mod.write = write
    mod.measure = write
    return mod


def _source():
    lt = __import__("scripts.loop_tester", fromlist=["one_cycle"])
    text = pathlib.Path(lt.__file__).read_text(encoding="utf-8")
    node = next(n for n in ast.parse(text).body
                if isinstance(n, ast.FunctionDef) and n.name == "one_cycle")
    return lt, "\n".join(text.splitlines()[node.lineno - 1:node.end_lineno]) + "\n"


def mutate(src: str, shape: str, rng: random.Random) -> tuple:
    """(mutated source, station module name) for one world."""
    if shape == "moved":
        assert _RS_IMPORT in src, "the moved shape's anchor is gone: re-read the cycle"
        mod = f"{SIM_MOD}_moved"
        return src.replace(_RS_IMPORT, f"from {mod} import measure as _rs_measure"), mod
    name = f"sim_{rng.randrange(10**6):06d}"
    mod = f"{SIM_MOD}_{name}"
    if shape == "timed":
        block = (f'    with _timed(timing, "{name}"):\n'
                 f"        try:\n"
                 f"            from {mod} import write as _sw\n"
                 f'            row["{name}"] = _sw(str(REPO), on)\n'
                 f"        except Exception as exc:\n"
                 f'            row["{name}"] = {{"error": str(exc)}}\n')
    elif shape == "bare":
        block = (f"    try:\n"
                 f"        from {mod} import write as _sw\n"
                 f'        row["{name}"] = _sw(str(REPO), on)\n'
                 f"    except Exception as exc:\n"
                 f'        row["{name}"] = {{"error": str(exc)}}\n')
    else:
        block = (f"    try:\n"
                 f"        import {mod} as _sm\n"
                 f'        row["{name}"] = _sm.write(str(REPO), on)\n'
                 f"    except Exception as exc:\n"
                 f'        row["{name}"] = {{"error": str(exc)}}\n')
    lines = src.splitlines(keepends=True)
    # anchors: a station block that runs after `row` exists, at the function's own indent
    first = next(i for i, l in enumerate(lines) if l.startswith("    row = {"))
    anchors = [i for i, l in enumerate(lines)
               if i > first and l.startswith("    with _timed(timing, ")]
    at = rng.choice(anchors)
    return "".join(lines[:at]) + block + "".join(lines[at:]), mod


def census(src: str) -> dict:
    stubs, legs = _legs()
    timed_names, body_imports = legs.timed_names, legs.body_imports
    node = ast.parse(src).body[0]
    names = timed_names(node)
    targets = set(stubs.STATIONS.values()) | set(stubs.INERT.values())
    whole = {m for m, a in targets if a == "run"}
    missing = [(m, a) for m, a in body_imports(node)
               if (m, a) not in targets and not (a is None and m in whole)
               and not (a and a.isupper())]
    return {"timed": names != set(stubs.STATIONS), "imports": bool(missing)}


def run_world(src: str, mod: str = None, head_stubs: bool = False) -> bool:
    """True when the real cycle, mutated as `src`, changed a file under a planted root."""
    stubs, legs = _legs()
    _plant, _snapshot = legs._plant, legs._snapshot
    mp = pytest.MonkeyPatch()
    try:
        with tempfile.TemporaryDirectory(prefix="cl831_") as d:
            root = pathlib.Path(d)
            _plant(root)
            before = _snapshot(root)
            lt = stubs.stub_cycle(mp)
            if head_stubs:
                import adaptive_apex.testing.regime_sizing_shadow as rs
                mp.setattr(rs, "measure", REAL_RS_MEASURE)
            if mod:
                mp.setitem(sys.modules, mod, _sim_module(mod))
            mp.setattr(lt, "REPO", root)
            mp.setattr(lt, "_TIMING_CLOCK", None)
            mp.setattr(lt, "_CYCLE_NOW", None)
            ns: dict = {}
            exec(compile(src, "<one_cycle world>", "exec"), lt.__dict__, ns)
            ns["one_cycle"]("2026-11-05")
            return _snapshot(root) != before
    finally:
        mp.undo()


REAL_RS_MEASURE = __import__("adaptive_apex.testing.regime_sizing_shadow",
                             fromlist=["measure"]).measure


def run(seeds, worlds: int) -> dict:
    _lt, src = _source()
    out = {"healthy": {}, "plant_head_stubs": {}, "by_seed": {}, "invariants": {}}
    c = census(src)
    out["healthy"] = {"census_timed": c["timed"], "census_imports": c["imports"],
                      "behavioural": run_world(src)}
    out["plant_head_stubs"] = {"behavioural": run_world(src, head_stubs=True)}
    i1 = True
    for seed in seeds:
        rng = random.Random(seed)
        tally = {s: {"n": 0, "census": 0, "behavioural": 0, "pair": 0, "census_only": 0,
                     "behavioural_only": 0} for s in SHAPES}
        for _ in range(worlds):
            shape = rng.choice(SHAPES)
            msrc, mod = mutate(src, shape, rng)
            cz = census(msrc)
            caught_c = cz["timed"] or cz["imports"]
            caught_b = run_world(msrc, mod)
            t = tally[shape]
            t["n"] += 1
            t["census"] += caught_c
            t["behavioural"] += caught_b
            t["pair"] += caught_c or caught_b
            t["census_only"] += caught_c and not caught_b
            t["behavioural_only"] += caught_b and not caught_c
        out["by_seed"][str(seed)] = tally
        i1 = i1 and all(t["pair"] == t["n"] for t in tally.values())
    h = out["healthy"]
    out["invariants"] = {
        "I1_pair_catches_every_shape": i1,
        "I2_healthy_no_alarm": not (h["census_timed"] or h["census_imports"] or h["behavioural"]),
        "I3_plant_head_stubs_red": out["plant_head_stubs"]["behavioural"],
    }
    out["verdict"] = "GREEN" if all(out["invariants"].values()) else "RED"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, action="append",
                    help="a fresh seed (repeatable); default the two fixed seeds")
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--write", action="store_true",
                    help="write the record artifacts/mc_cl831_station_census.json")
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    out = run(seeds, a.worlds)
    out["seeds"] = seeds
    out["worlds_per_seed"] = a.worlds
    text = json.dumps(out, indent=1, sort_keys=True)
    print(text)
    if a.write:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", "artifacts/mc_cl831_station_census.json")
    return 0 if out["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
