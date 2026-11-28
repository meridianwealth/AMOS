"""F239 / CL-894, R-CL894-1 step 4 gate: does the no-op gate's planted world buy power on the regime stage?

Pre-registration: `research/R-CL894-1-world-inputs-ask.md`, section 5 "Step 4 — pre-registration" (826c3c68).

    py -3.14 scripts/mc_cl894_world_inputs.py [--seed N] [--plant-null-regime | --plant-no-repoint]

Drives the existing gate `scripts/mc_loop_stage_noop.py` under four options, each its edited source run from memory under the
gate's own path (nothing written to disk): (P) unchanged; (S) `sweep_once` pinned to a stub, no plant, no re-point; (E) the re-point kept,
nothing planted; (L) the live tree's daily pairs copied into the world. Every copy gains one plant,
`regime-drop-instrument`. Each edit is a literal find-and-replace that refuses if its anchor has moved. Read-only:
no option passes `--record`, so no artifact is written (CL-204). Prints one JSON record.
"""
from __future__ import annotations

import argparse, json, os, pathlib, re, subprocess, sys

R24 = {
    "red": [
        "--plant-null-regime: the regime plant's replacement equals its anchor; J2 must fail",
        "--plant-no-repoint: (P) loses its market_data.CACHE re-point; J1 must fail",
    ],
    "green": ["no plant: J1 to J4 hold on every seed; J5 is reported and is not a bar"],
    "same_path": "the same gate source, copied per option; one literal edit per option",
    "seeds": {"fixed": [20261007, 894], "fresh": "--seed"},
}
REPO = pathlib.Path(__file__).resolve().parents[1]
GATE = REPO / "scripts" / "mc_loop_stage_noop.py"
PLANTS_HEAD = "PLANTS: Dict[str, Tuple[str, str, str]] = {\n"
REGIME_FIND = "instruments=sorted(set(_RL_PAIRS.values())))"
REGIME_REPL = "instruments=sorted(set(_RL_PAIRS.values()))[:-1])"
PLANT_CALL = "    plant_data_cache(root, seed)\n"
REPOINT = '    _md894.CACHE = root / "data" / "cache"\n'
RESTORE = "        _md894.CACHE = _cache_saved\n"
LIVE_CACHE = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/cache"


def edit(src: str, find: str, repl: str) -> str:
    if src.count(find) != 1:
        raise SystemExit(f"ANCHOR MOVED: {find!r} found {src.count(find)} times; refusing to run")
    return src.replace(find, repl)


def materialise(option: str, plant: str | None) -> str:
    src = GATE.read_text(encoding="utf-8")
    repl = REGIME_FIND if plant == "null_regime" else REGIME_REPL
    src = edit(src, PLANTS_HEAD, PLANTS_HEAD + "    \"regime-drop-instrument\": (\n"
               "        \"drops one instrument from what the loop passes to the regime stage (R-CL894-1)\",\n"
               f"        {REGIME_FIND!r},\n        {repl!r}),\n")
    if option == "P" and plant == "no_repoint":
        src = edit(src, REPOINT, "")
    elif option == "S":
        src = edit(src, PLANT_CALL, "")
        src = edit(src, REPOINT, "    import adaptive_apex.research.regime_proposals as _rpx_v\n"
                                 "    _sweep_saved_v = _rpx_v.sweep_once\n"
                                 "    _rpx_v.sweep_once = lambda *a, **k: {\"pinned\": True}   # option S\n")
        src = edit(src, RESTORE, RESTORE + "        _rpx_v.sweep_once = _sweep_saved_v\n")
    elif option == "E":
        src = edit(src, PLANT_CALL, '    (root / "data" / "cache").mkdir(parents=True, exist_ok=True)   # option E\n')
    elif option == "L":
        src = edit(src, PLANT_CALL, "    _plant_live_snapshot_v(root)\n")
        src = edit(src, "def plant_data_cache(", (
            "def _plant_live_snapshot_v(root):\n"
            "    # option L: the live tree's own pairs for the same symbols, copied byte for byte\n"
            "    import shutil\n"
            "    from adaptive_apex.research import regime_proposals as rpx\n"
            "    from scripts.regime_loop import PAIRS\n"
            f"    live = pathlib.Path({LIVE_CACHE!r})\n"
            "    cache = root / \"data\" / \"cache\"\n"
            "    cache.mkdir(parents=True, exist_ok=True)\n"
            "    for inst in sorted(set(PAIRS.values())):\n"
            "        stem = rpx.vendor_symbol(inst).replace(\"/\", \"-\").replace(\".\", \"_\") + \"_daily\"\n"
            "        for suffix in (\".csv\", \".provenance.json\"):\n"
            "            f = live / (stem + suffix)\n"
            "            if f.exists():\n"
            "                shutil.copy2(f, cache / f.name)\n\n\n"
            "def plant_data_cache("))
    return src


def run_option(option: str, seed: int, args: list, plant: str | None) -> dict:
    # The edited source runs from memory under the gate's own path and name; nothing is written to disk.
    loader = ("import sys; src = sys.stdin.read(); p = sys.argv[1]; sys.argv = [p] + sys.argv[2:]; "
              "sys.path.insert(0, str(__import__('pathlib').Path(p).resolve().parents[1])); "
              "exec(compile(src, p, 'exec'), {'__name__': '__main__', '__file__': p})")
    r = subprocess.run([sys.executable, "-c", loader, str(GATE), "--seed", str(seed)] + args, cwd=str(REPO),
                       input=materialise(option, plant), capture_output=True, text=True, encoding="utf-8")
    out = [l for l in (r.stdout + "\n" + r.stderr).splitlines() if not l.startswith("2026-09-30")]
    plants = {m.group(1): ("RED (caught)" in l) for l in out
              for m in [re.match(r"PLANT (\S+)\s", l)] if m}
    return {"option": option, "args": args, "rc": r.returncode,
            "i5_holds": any(l.startswith("I5 HERMETIC: HOLDS") for l in out),
            "baseline_identical": any(l.startswith("BASELINE") and "IDENTICAL" in l for l in out),
            "network_refused": any("reached for the network (refused)" in l for l in out),
            "counts": next((l.split("(", 1)[1].rstrip(")") for l in out if l.startswith("BASELINE")), None),
            "plants": plants, "last": next((l for l in reversed(out) if l.startswith(("GREEN", "RED"))), None)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--plant-null-regime", action="store_true")
    ap.add_argument("--plant-no-repoint", action="store_true")
    a = ap.parse_args(argv)
    plant = "null_regime" if a.plant_null_regime else "no_repoint" if a.plant_no_repoint else None
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    report, ok = {"prereg": "826c3c68", "plant": plant, "seeds": {}}, True
    for seed in seeds:
        P = run_option("P", seed, ["--all-plants"], plant)
        S = run_option("S", seed, ["--plant-regime-drop-instrument"], plant)
        E = run_option("E", seed, [], plant)
        L = run_option("L", seed, ["--plant-regime-drop-instrument"], plant)
        six = [k for k in P["plants"] if k != "regime-drop-instrument"]
        j = {"J1": P["i5_holds"] and P["baseline_identical"],
             "J2": P["plants"].get("regime-drop-instrument") is True,
             "J3": len(six) == 6 and all(P["plants"][k] for k in six),
             "J4": (not E["baseline_identical"]) and E["network_refused"]}
        j5 = {"S_catches_regime": S["plants"].get("regime-drop-instrument"),
              "L_catches_regime": L["plants"].get("regime-drop-instrument"),
              "P_counts": P["counts"], "L_counts": L["counts"], "S_counts": S["counts"], "E_counts": E["counts"]}
        report["seeds"][str(seed)] = {"invariants": j, "J5": j5, "runs": [P, S, E, L]}
        ok = ok and all(j.values())
    report["verdict"] = "PASS" if ok else "FAIL"
    print(json.dumps(report, indent=1, default=str))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
