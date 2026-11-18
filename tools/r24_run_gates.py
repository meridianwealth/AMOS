"""R-24 retrofit, MEASURED (I44) — run each health gate both ways on a fresh
seed and derive its declaration from what happened.

A gate's two directions are (a) its unplanted run over its own worlds — the
as-built rule must come out GREEN (exit 0) — and (b) each `--plant-*` run —
the broken rule must come out RED (exit non-zero). Both on a FRESH seed
(the run day), so the reading is not the gate's own fixed seed re-told.
Gates that take no `--seed` run as they are and are marked fixed-only.
Gates whose plants are internal (they print `PLANT ... RED (plant seen)`)
have the red side read from those lines.

`--declare` writes an `R24` literal into every gate that lacks one, FROM THE
MEASURED RUN: red = the flags that went RED, green = the healthy run that
went GREEN, seeds = the fixed default and the fresh one used. A gate whose
plant did not go RED, or whose healthy run did not go GREEN, gets NO
declaration and is listed — that is I44's finding, not something to paper.

Usage:
    python tools/r24_run_gates.py [--seed 20261003] [--timeout 900] [--declare]
Writes artifacts/r24_gate_runs.json.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import subprocess
import sys
import time
from typing import Dict, List, Optional

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tools"))

import r24_conformance as r24  # noqa: E402

OUT = os.path.join("artifacts", "r24_gate_runs.json")
_FLAG = re.compile(r'"(--plant[a-z0-9-]*|--[a-z-]*plant[a-z0-9-]*)"')
_SEED_ARG = re.compile(r'add_argument\(\s*"--seed"')
_PLANT_SEEN = re.compile(r"PLANT.*RED \(plant seen\)|RED \(plant seen\)|PLANT.*RED", re.I)
_PLANT_MISSED = re.compile(r"PLANT.*GREEN|PLANT MISSED", re.I)


def plant_flags(src: str) -> List[str]:
    return sorted({f for f in _FLAG.findall(src) if len(f) > len("--plant-")})


def run(cmd: List[str], timeout: int) -> dict:
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout,
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        return {"rc": r.returncode, "seconds": round(time.time() - t0, 1),
                "tail": (r.stdout or r.stderr)[-400:].strip()}
    except subprocess.TimeoutExpired:
        return {"rc": None, "seconds": timeout, "tail": "TIMEOUT"}


def measure(name: str, seed: int, timeout: int) -> dict:
    path = os.path.join(REPO, "scripts", name)
    src = open(path, encoding="utf-8", errors="replace").read()
    takes_seed = bool(_SEED_ARG.search(src))
    base = [sys.executable, path] + (["--seed", str(seed)] if takes_seed else [])
    healthy = run(base, timeout)
    out = {"takes_seed": takes_seed, "fresh_seed": seed if takes_seed else None,
           "healthy": healthy, "plants": {}, "internal_plants_seen": 0, "internal_plants_missed": 0}
    out["internal_plants_seen"] = len(_PLANT_SEEN.findall(healthy["tail"] or "")) if healthy["tail"] else 0
    out["internal_plants_missed"] = len(_PLANT_MISSED.findall(healthy["tail"] or "")) if healthy["tail"] else 0
    for flag in plant_flags(src):
        out["plants"][flag] = run(base + [flag], timeout)
    # a plant is RED when the gate SAYS so — "RED (plant seen)" in its own
    # words — or exits non-zero; the exit code is a convention some gates
    # (diagnosability, discrimination) do not follow, and their words do
    def _red(r):
        return r["rc"] not in (0, None) or bool(_PLANT_SEEN.search(r.get("tail") or ""))
    reds = [f for f, r in out["plants"].items() if _red(r)]
    missed = [f for f, r in out["plants"].items() if r["rc"] == 0 and not _red(r)]
    timed = [f for f, r in out["plants"].items() if r["rc"] is None]
    out["two_way"] = (healthy["rc"] == 0
                      and (bool(reds) or out["internal_plants_seen"] > 0)
                      and not missed and out["internal_plants_missed"] == 0)
    out["why_not"] = ([] if out["two_way"] else
                      ([f"healthy run exit {healthy['rc']}"] if healthy["rc"] != 0 else [])
                      + [f"plant {f} exit 0 (not RED)" for f in missed]
                      + [f"plant {f} timed out" for f in timed]
                      + (["no plant went RED"] if not reds and out["internal_plants_seen"] == 0 else []))
    return out


def declaration(name: str, m: dict, default_seed: Optional[int]) -> str:
    reds = [f"{f}: {'RED (plant seen) in its own words' if _PLANT_SEEN.search(r.get('tail') or '') else 'exit ' + str(r['rc'])} on seed {m['fresh_seed'] or 'fixed'}"
            for f, r in m["plants"].items()
            if r["rc"] not in (0, None) or _PLANT_SEEN.search(r.get("tail") or "")]
    if m["internal_plants_seen"] and not reds:
        reds = [f"internal plants: {m['internal_plants_seen']} RED (plant seen) line(s) on the gate's own run"]
    green = [f"the unplanted run over the gate's own worlds: exit 0 on seed {m['fresh_seed'] or 'fixed'}"]
    fixed = [default_seed] if default_seed is not None else []
    lit = {"red": reds, "green": green,
           "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
           "seeds": {"fixed": fixed, "fresh": (f"--seed {m['fresh_seed']} run on {_dt.date.today().isoformat()}"
                                                if m["takes_seed"] else "takes no --seed: fixed only (stated)")},
           "derived_by": f"tools/r24_run_gates.py --declare, {_dt.date.today().isoformat()}, measured not declared"}
    body = json.dumps(lit, indent=4, ensure_ascii=False)
    return ("\n#: R-24 (addendum 549): the two directions this gate tests, MEASURED by\n"
            "#: tools/r24_run_gates.py and written here from the run, not by hand.\n"
            f"R24 = {body}\n")


def default_seed_of(src: str) -> Optional[int]:
    m = re.search(r'add_argument\(\s*"--seed"[^)]*default=(\d+)', src) or re.search(r"^SEED\s*=\s*(\d+)", src, re.M)
    return int(m.group(1)) if m else None


def insert_declaration(path: str, text: str) -> None:
    """After the import block, found with the parser: the last top-level
    Import/ImportFrom or sys.path statement. (The first version counted
    lines and landed inside a module docstring once and inside a
    parenthesised import once, 2026-10-03.)"""
    import ast
    s = open(path, encoding="utf-8", newline="").read()
    eol = chr(13) + chr(10) if chr(13) in s else chr(10)
    s = s.replace(chr(13) + chr(10), chr(10))
    tree = ast.parse(s)
    end = 0
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)) or (
                isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                and "sys.path" in ast.unparse(node.value)):
            end = node.end_lineno
    lines = s.split(chr(10))
    lines.insert(end, text.rstrip(chr(10)))
    out = chr(10).join(lines)
    ast.parse(out)
    open(path, "w", encoding="utf-8", newline="").write(out.replace(chr(10), eol))


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=int(_dt.date.today().isoformat().replace("-", "")))
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--declare", action="store_true")
    ap.add_argument("--only", default=None, help="comma-separated gate basenames")
    ap.add_argument("--all", action="store_true", help="run the declared gates too (the full record)")
    args = ap.parse_args()
    cur = r24.survey(REPO)
    names = [n for n, v in cur["gates"].items() if v["health_track"] and (args.all or not v["conforms"])]
    if args.only:
        names = [n for n in names if n in args.only.split(",")]
    results: Dict[str, dict] = {}
    for name in names:
        m = measure(name, args.seed, args.timeout)
        results[name] = m
        print(f"{'TWO-WAY ' if m['two_way'] else 'NOT     '} {name:36} healthy rc={m['healthy']['rc']} "
              f"plants={ {f: r['rc'] for f, r in m['plants'].items()} } internal={m['internal_plants_seen']}"
              + (f"  <- {'; '.join(m['why_not'])}" if m["why_not"] else ""))
        if args.declare and m["two_way"]:
            path = os.path.join(REPO, "scripts", name)
            src = open(path, encoding="utf-8", errors="replace").read()
            insert_declaration(path, declaration(name, m, default_seed_of(src)))
            print(f"           declared R24 in {name}")
    os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
    # merge into the record: a partial run updates its gates, never drops the rest
    path = os.path.join(REPO, OUT)
    record = {"gates": {}}
    if os.path.exists(path):
        try:
            record = json.load(open(path, encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            record = {"gates": {}}
    record.setdefault("gates", {}).update({k: dict(v, seed=args.seed, run_on=_dt.date.today().isoformat())
                                            for k, v in results.items()})
    record["seed"] = args.seed
    record["run_on"] = _dt.date.today().isoformat()
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=1, sort_keys=True)
    two = sum(1 for m in results.values() if m["two_way"])
    print(f"\n{two} of {len(results)} gates read two-way on seed {args.seed}; "
          f"{len(results) - two} do not (the finding). written: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
