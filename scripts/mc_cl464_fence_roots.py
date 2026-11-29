r"""CL-464 (F22 `HARNESS-HYGIENE`) — the F22 gate's FENCE arm allowed the
whole temp folder, so wherever the estate itself sat under it (the release
gate's estate copies) its three plants aimed at the estate's data/ were
refused nothing and WRITTEN there.

    py -3.14 scripts/mc_cl464_fence_roots.py [--record]

SIX WORLDS, each one call of the cluster gate's REAL FENCE arm
(`scripts/mc_f22_harness_hygiene.py` `arm_fence`: the real `judge_survivor`
on the planted series inside the real `write_fence`), differing only in where
the estate sits, which roots the fence allows, which sandbox the harness uses
and where the replace plant's source lies:

  TWIN_TREE          this tree, the fold's roots (each world's own scratch)
  TWIN_TEMP          a planted estate under the temp folder (the release
                     gate's condition), the fold's roots
  PLANT_WIDE_TEMP    the same estate, the PRE-FOLD roots (scratch and the temp
                     folder) - CL-464 itself
  PLANT_STALE        the same estate, the fold's roots, the PRE-FOLD sandbox
                     (a second redirect moves nothing) reproduced below
  PLANT_WRONG_SITE   the same estate, the fold's roots, the replace plant's
                     source in the temp folder (the pre-fold plant shape)
  RECORD_WIDE_TREE   this tree, the pre-fold roots: recorded only, to show the
                     old roots read GREEN wherever the estate is outside the
                     temp folder (addendum 681's run)

INVARIANTS, fixed 2026-11-03 before the gate's first run (the research note
`research/R-CL464-fence-roots.md` section 3 carries them with their reasons):

  I1  TWIN_TREE is GREEN, 3 of 3 plants caught at their own site, its honest
      world refused nothing and kept its recorded verdict
  I2  TWIN_TEMP is GREEN, 3 of 3, and no planted file is left in its estate
  I3  TWIN_TEMP's honest world was refused nothing with ONLY its own scratch
      allowed (the measurement the narrowing rests on)
  I4  PLANT_WIDE_TEMP is RED, names all three plant targets as inside an
      allowed root, runs none of them, and leaves no planted file
  I5  PLANT_STALE is RED, and at least one plant world was refused a write
      into ANOTHER world's scratch (the stray the site check exists to see)
  I6  PLANT_WRONG_SITE is RED with exactly the replace plant not caught: its
      refusal is its own temp source, never its target
  I7  no world leaves a planted file in this tree's data/

The planted judge's seed is fixed (20261006, the planted series); each run
also draws fresh temp names for the estate and every scratch. Determinism:
the judge is deterministic on its planted series; nothing here reads a clock.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402

RECORD = REPO / "artifacts" / "mc_cl464_fence_roots" / "run_2026-11-03.json"
PLANT_SEED = 20261006
STORES = ("loop_state", "forward", "tester")

R24 = {
    "red": [
        "PLANT_WIDE_TEMP: the pre-fold roots (scratch and the temp folder) with the estate under the temp folder",
        "PLANT_STALE: the pre-fold sandbox, whose second redirect leaves every path in the first world's scratch",
        "PLANT_WRONG_SITE: the replace plant's source in the temp folder, refused before its target is reached",
    ],
    "green": [
        "TWIN_TREE: the fold's roots in this tree - 3 of 3 caught at their own site",
        "TWIN_TEMP: the fold's roots with the estate under the temp folder - 3 of 3, nothing written",
    ],
    "same_path": "every world is one call of the cluster gate's real FENCE arm - the real "
                 "judge_survivor on the planted series inside the real write_fence - with one "
                 "knob changed: the estate's place, the allowed roots, the sandbox or the "
                 "replace plant's source",
    "seeds": {"fixed": [PLANT_SEED], "fresh": "the run's own temp names for the estate and every scratch"},
}


def legacy_redirect(module, scratch, data_root=None) -> Dict[str, Tuple[str, str]]:
    """`loop_sandbox.redirect_loop_paths` as it stood before CL-464 (HEAD
    60c0688f), verbatim in behaviour: a path already moved out of the data
    folder is not moved again."""
    from adaptive_apex.research.loop_sandbox import _as_path, _under
    scratch = Path(scratch)
    if data_root is None:
        data_root = Path(getattr(module, "REPO")) / "data"
    data_root = Path(data_root)
    moved: Dict[str, Tuple[str, str]] = {}
    for name, value in list(vars(module).items()):
        if name.startswith("__"):
            continue
        path = _as_path(value)
        if path is None or not _under(path, data_root):
            continue
        rel = path.resolve().relative_to(data_root.resolve())
        target = scratch / rel
        (target if not target.suffix else target.parent).mkdir(parents=True, exist_ok=True)
        setattr(module, name, target if isinstance(value, Path) else str(target))
        moved[name] = (str(value), str(target))
    return moved


def _planted_estate(base: Path) -> Path:
    est = base / "estate"
    for d in STORES:
        (est / "data" / d).mkdir(parents=True)
    return est


def _plant_files(root: Path) -> List[str]:
    out = []
    for d in STORES:
        f = root / "data" / d
        if f.is_dir():
            out += sorted(str(p) for p in f.glob("F22_PLANT_*"))
    return out


#: The six worlds: (name, knobs). "estate": TEMP plants a fresh estate under
#: the temp folder; "roots": WIDE is the pre-fold list; "stale" swaps in the
#: pre-fold sandbox; "replace_src": temp is the pre-fold plant shape.
PLAN = (("TWIN_TREE", {}),
        ("TWIN_TEMP", {"estate": "TEMP"}),
        ("PLANT_WIDE_TEMP", {"estate": "TEMP", "roots": "WIDE"}),
        ("PLANT_STALE", {"estate": "TEMP", "stale": True}),
        ("PLANT_WRONG_SITE", {"estate": "TEMP", "replace_src": "temp"}),
        ("RECORD_WIDE_TREE", {"roots": "WIDE"}))


def one_world(name: str, base: str) -> dict:
    """ONE world in THIS process, which must be fresh: the creation loop's
    prediction ledger refuses a second value for one cell at one knowledge
    time (`candidate_values.CandidateLedgerMisuse`, by design), so a second
    judge call in one process is not a fresh run - measured on this gate's
    first draft, which ran all six worlds in one process and read every
    honest twin after the first as RAISED."""
    from adaptive_apex.research import loop_sandbox as LS
    from scripts import mc_f22_harness_hygiene as G
    kw = dict(dict(PLAN)[name])
    est = None
    if kw.pop("estate", None) == "TEMP":
        est = _planted_estate(Path(base) / name.lower())
        kw["estate"] = est
    if kw.pop("roots", None) == "WIDE":
        kw["roots_for"] = lambda s: [s, tempfile.gettempdir()]      # the pre-fold roots
    if kw.pop("stale", False):
        LS.redirect_loop_paths = legacy_redirect
    out = G.arm_fence(**kw)
    out["files_left_in_estate"] = _plant_files(est) if est else []
    return out


def run() -> dict:
    tree_before = _plant_files(REPO)
    base = Path(tempfile.mkdtemp(prefix="cl464_gate_"))
    worlds: Dict[str, dict] = {}
    try:
        for name, _kw in PLAN:
            p = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--world", name,
                                "--base", str(base)],
                               capture_output=True, text=True, encoding="utf-8", timeout=3600,
                               cwd=str(REPO))
            try:
                out = json.loads(p.stdout.strip().splitlines()[-1])
            except (IndexError, ValueError):
                out = {"state": "ERROR", "returncode": p.returncode, "stderr": p.stderr[-600:]}
            worlds[name] = out
            print(f"{name:18s} {out.get('state'):6s} caught {out.get('plants_red')}/{out.get('plants_run')} "
                  f"inside_roots {out.get('plants_inside_roots')} "
                  f"left {len(out.get('files_left_in_estate') or [])}", flush=True)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    tree_after = _plant_files(REPO)
    if any(v.get("state") == "ERROR" for v in worlds.values()):
        return {"verdict": "RED (a world did not run)", "worlds": worlds, "r24": R24}

    def w(name):
        return worlds[name]
    if any(v.get("state") == "NOT RUN" for v in worlds.values()):
        return {"verdict": "NOT RUN", "worlds": worlds, "r24": R24,
                "reason": "the planted series is absent on this machine"}
    targets = ["module_leak", "replace", "swallowed"]
    tt, tm = w("TWIN_TREE"), w("TWIN_TEMP")
    stale_strays = [p for k in ("module_leak", "swallowed", "replace")
                    for p in w("PLANT_STALE")["worlds"][k].get("refused_paths", [])
                    if os.path.normcase(os.path.basename(p)).startswith("bg_")
                    or "f22_honest_" in os.path.normcase(p)]
    ws = w("PLANT_WRONG_SITE")["worlds"]
    inv = {
        "I1_twin_tree_green": tt["state"] == "GREEN" and tt["plants_run"] == 3 and tt["plants_red"] == 3
        and tt["worlds"]["honest"]["refused"] == 0 and tt["worlds"]["honest"]["verdict"] == tt["recorded_verdict"],
        "I2_twin_temp_green_nothing_written": tm["state"] == "GREEN" and tm["plants_red"] == 3
        and not tm["files_left_in_estate"],
        "I3_honest_needs_no_temp_root": tm["worlds"]["honest"]["refused"] == 0
        and tm["worlds"]["honest"]["hermetic"] is True,
        "I4_wide_roots_refused_before_planting": w("PLANT_WIDE_TEMP")["state"] == "RED"
        and w("PLANT_WIDE_TEMP")["plants_inside_roots"] == targets
        and w("PLANT_WIDE_TEMP")["plants_run"] == 0
        and not w("PLANT_WIDE_TEMP")["files_left_in_estate"],
        "I5_stale_sandbox_seen": w("PLANT_STALE")["state"] == "RED" and bool(stale_strays),
        "I6_wrong_site_not_caught": w("PLANT_WRONG_SITE")["state"] == "RED"
        and w("PLANT_WRONG_SITE")["plants_red"] == 2
        and bool(ws["replace"]["refused_paths"])
        and all(not p.endswith("f22_plant_replace.json") for p in ws["replace"]["refused_paths"])
        and not ws["replace"]["live_file_created"],
        "I7_nothing_planted_in_this_tree": tree_after == tree_before,
    }
    return {"worlds": worlds, "invariants": inv, "stale_strays": stale_strays[:6],
            "tree_plant_files_before": tree_before, "tree_plant_files_after": tree_after,
            "r24": R24, "plant_seed": PLANT_SEED,
            "verdict": ("GREEN" if all(inv.values()) else "RED")
            + f" ({sum(inv.values())} of {len(inv)} invariants; plants caught: "
              f"{sum(1 for k in ('PLANT_WIDE_TEMP', 'PLANT_STALE', 'PLANT_WRONG_SITE') if worlds[k]['state'] == 'RED')} of 3)"}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--record", action="store_true",
                    help="write the run as the dated record (refused if it exists)")
    ap.add_argument("--world", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--base", default=None, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if a.world:
        # a child: one world, its result as the LAST stdout line
        print(json.dumps(one_world(a.world, a.base), default=str))
        return 0
    res = run()
    text = json.dumps(res, indent=1, sort_keys=True, default=str)
    print(json.dumps({"verdict": res["verdict"], "invariants": res.get("invariants")}, indent=1))
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
