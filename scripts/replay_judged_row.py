"""CL-827 (F09): replay ONE judged row on the code that judged it, then on
today's code, and attribute any disagreement to DATA, CODE, INPUT or
INTERACTION (`adaptive_apex/research/judged_replay.py`, the ladder).

    py -3.14 scripts/replay_judged_row.py S-BG-22042 [--today-root PATH]

THE ARMS, each one fenced process (the re-judge's sandbox and write fence,
`counterfactual_cost_rejudge._init_worker`; scratch pools only, the live pool
unreachable; a run the fence refused anything reads NOT HERMETIC and its
doors are withheld):

  R  the RECORDED code (the release the journal's run_start names, under
     `releases/`), on the RECORDED inputs
  N  TODAY's code (`releases/current` unless --today-root), on the RECORDED
     inputs
  F  TODAY's code on TODAY's inputs, built as the loop builds them now (the
     fill plan, the per-order charge)

RECORDED INPUTS are read from the row's `inputs` manifest. A row written
before the manifest has none, so its inputs are RECONSTRUCTED: no fill plan
where the row's `fill_convention` is null, trips from the candidate's flip
count, the family's cited grid point. The output names every reconstructed
input, and a reproduction on reconstructed inputs is evidence, not proof.
Measured first on S-BG-22042 (research/R-CL827-judged-row-replay.md §2).

READ-ONLY: reads the live judged-row stores and the journal, writes no file,
and prints its answer. The live root is `governance/live_root.live_root`.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parents[1]
SENTINEL = "REPLAY-RESULT "
STORES = ("data/loop_state/bg_failures.jsonl", "data/loop_state/bg_passes.jsonl")
EVENTS = "data/loop_state/bg_events.jsonl"


# ------------------------------------------------------------------ child

def step_view(root: str):
    """(StepView, which) for an arm run inside `root` (F199 / CL-851 (a)).

    `root`'s own `stepping_view` where that code ships one. A release built
    before F199 ships none, so the view is then CARRIED from the tree this
    script runs in, loaded by file path (stdlib only, it imports nothing of
    either tree). Either way no arm hands a rule the whole series: a rule
    that reads past its own bar raises `FutureRead`, which names the bar, and
    the arm reads as an error and not as a reproduction. For a causal rule
    the positions are those of a whole-series loop (the F199 gate: 0
    differences)."""
    import importlib.util
    own = pathlib.Path(root) / "adaptive_apex" / "research" / "stepping_view.py"
    path, which = (own, "root") if own.is_file() else (
        HERE / "adaptive_apex" / "research" / "stepping_view.py",
        "carried (root predates F199)")
    spec = importlib.util.spec_from_file_location(
        "_cl827_stepping_view", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.StepView, which


# F01 / CL-1294 (2026-12-24, session A12): the arm runs THIS script's child against
# ANOTHER tree's loop, so every name it calls on that loop must exist there or be
# read the way that code read it. F17 / CL-1625 (d7cd61107) made the child call
# `spawn_candidate` and `e_fields_for`, which no release built before it ships, and
# from then on every arm of every replay raised AttributeError (measured 2026-12-24
# on the live store, research/cl1294/replay/). The reservation branch below already
# took this form (a release without the argument is handed none). For an older root
# the fallback IS what that code did: the R arm replays the recorded code, so
# reading that code's own rule is the replay, not an approximation of it.

class RootPredatesConvention(RuntimeError):
    """The row stored no candidate and the root ships no `spawn_candidate`."""


def candidate_for(lb, rs, family: str, sym: str, iv: str, run_on: str) -> dict:
    """The candidate where the row stored none: the root's `spawn_candidate` (the
    convention in force on the day, CL-1625). A root that ships none is REFUSED,
    by name, and the arm reads as its error: no creation path reads the book's
    candidate (tests/test_cl1624_convention_in_force.py), and a guess would be a
    reconstruction the ladder could not name. Every manifest row stores its
    candidate, so the nightly (manifest rows only) never reaches this."""
    fn = getattr(lb, "spawn_candidate", None)
    if fn is None:
        raise RootPredatesConvention(
            f"{family}: the row stored no candidate and this root predates "
            "spawn_candidate (F17 / CL-1625); not reconstructed")
    return fn(family, sym, iv, run_on)


def e_fields_for(lb, family: str, candidate) -> dict:
    """The §E fields AS RUN: the root's `e_fields_for` where it ships one, else
    its `E_FIELDS[family]` (the book), as a root before CL-1625 spawned."""
    fn = getattr(lb, "e_fields_for", None)
    return fn(family, candidate) if fn is not None else lb.E_FIELDS[family]


def shape_for(lb, family: str) -> str:
    """The spawn shape the loop gives `family`, by the loop's own three branches
    (`loop_background` cell screen): `faber_sma` is the known-unknown `ma_cross`
    by name (no KU_HYPS row, not in the KK inventory), a KU_HYPS effect takes its
    own shape, a known-known its inventory's. The faber branch was missing here,
    so every ma_cross row raised KeyError (5 of the 93 manifest rows)."""
    eff = [e for e, f in dict(lb.EFFECTS).items() if f == family][0]
    if eff == "faber_sma":
        return "ma_cross"
    if eff in getattr(lb, "KU_HYPS", {}):
        return lb.KU_HYPS[eff][0]
    return lb.known_knowns.by_name(eff).shape


def child(root: str, arm: str, spec: dict) -> dict:
    """One arm, run INSIDE `root`'s code. Never imports this tree's modules."""
    sys.path.insert(0, root)
    sys.path.insert(0, os.path.join(root, "scripts"))
    os.chdir(root)
    scratch = tempfile.mkdtemp(prefix="cl827_replay_")
    import counterfactual_cost_rejudge as cf
    cf._init_worker(scratch, spec["cost_bps"], "CL827", spec["run_on"])
    W = cf._W
    if not W.get("proven"):
        return {"arm": arm, "error": "isolation not proven"}
    lb, rs = W["lb"], W["rs"]
    sym, iv, family, run_on = (spec["instrument"], spec["interval"],
                               spec["family"], spec["run_on"])
    uni = W["universe"].get(sym)
    if uni is None:
        return {"arm": arm, "error": f"{sym} not in this code's universe"}
    series = W["get_bars"](uni, interval=iv, fetched_on=run_on, refresh=False)
    series = [b for b in series if b[0] <= spec["data_last"]]
    from adaptive_apex.series import fingerprint as fp
    digest = fp.judged_data_block(series, source=None,
                                  prior_rows=None)["consumed"]["digest"]
    labels = W["labels"]([{"ts": d, "close": p} for d, p in series])
    # F17 / CL-1625: without a stored candidate, the convention in force on the row's day
    candidate = spec.get("candidate") or candidate_for(lb, rs, family, sym, iv, run_on)
    trips = spec.get("trips")
    stepping = None
    if trips is None:
        fn = rs.SINGLE[family]
        _StepView, stepping = step_view(root)
        pos = flips = n = 0
        for i in range(rs.WARMUP, len(series)):
            nxt = fn(_StepView(series, i), i, candidate, pos)
            flips += nxt != pos
            pos, n = nxt, n + 1
        trips = (flips / n if n else 0.0) or lb.TURNOVER.get(family, 0.02)
    cost = spec["cost_bps"] / 1e4
    kw = dict(interval=iv, bars_per_year=lb.BARS_PER_YEAR[iv],
              judged_object=spec.get("judged_object")
              or getattr(lb, "JUDGED_OBJECT", "candidate"))
    if spec.get("fill_plan"):
        kw["fill_plan"] = lb._judge_fill_plan(sym, series, iv, run_on,
                                              continuous=True)
    if spec.get("order_charge"):
        from adaptive_apex.research import cell_cost as ccs
        kw["order_charge"] = ccs.order_charge(
            sym, as_of=run_on, round_trip=cost,
            share_price_usd=series[-1][1] if series else None)
    # F62 / CL-1269: the reservation the row was judged at, rebuilt from its
    # manifest, handed only to code whose judge takes one (a release from
    # before the build has no such argument and cut at the rolling boundary).
    _res = spec.get("reservation")
    if _res and "reservation" in __import__("inspect").signature(
            lb.judge_survivor).parameters:
        from adaptive_apex.research.holdout_reservation import Reservation
        kw["reservation"] = Reservation(
            **{k: _res[k] for k in ("instrument", "bar_size", "series_end",
                                    "total_bars", "boundary_index",
                                    "boundary_date", "reserved_on")},
            basis="replayed from the judged row's inputs manifest (CL-827)")
    shape = shape_for(lb, family)
    from adaptive_apex.research import write_fence
    write_fence.arm(cf._fence_roots(scratch), coordination=True)
    sid = f"S-CL827-{arm}-{spec['strategy_id']}"
    try:
        lb.spawn(lb.POOL, strategy_id=sid, spawned_on=run_on, shape=shape,
                 convention_cutoff="2026-08-25", instrument=sym, bar_size=iv,
                 origin=__import__("adaptive_apex.research.spawn", fromlist=["origin_for"]
                                   ).origin_for(shape, family),     # F05 / CL-80
                 origin_reference=f"CL-827 replay arm {arm} of "
                                  f"{spec['strategy_id']} (scratch, never counted)",
                 mechanism_stated=True, route="harness",
                 e_fields={**lb.E_COMMON, **e_fields_for(lb, family, candidate)})
        W["pool_ids"].add(sid)
        final, row = lb.judge_survivor(sid, family, sym, series, labels, cost,
                                       trips, candidate, run_on, W["pool_ids"],
                                       "CL-827 replay", **kw)
    finally:
        fence = write_fence.disarm()
    out = {"arm": arm, "root": root, "digest": digest, "bars": len(series),
           "hermetic": bool(fence["hermetic"]), "g1_state": row.get("g1_state"),
           "inputs": row.get("inputs")}
    if stepping:
        out["stepping_view"] = stepping
    if fence["hermetic"]:
        out["doors"] = {k: [v.get("state"), v.get("value"), v.get("threshold")]
                        for k, v in (row.get("g1_door_values") or {}).items()
                        if isinstance(v, dict)}
    return out


# ----------------------------------------------------------------- parent

def _rows(path: pathlib.Path, needle: str):
    if not path.is_file():
        return []
    # F01 (2026-12-24): replay_nightly is a standing loop, so a NUL tail or a torn
    # row (a hard stop mid-append) is skipped and named, never raised (CL-544).
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    from adaptive_apex.governance import jsonl_rows as JR
    out, bad = [], 0
    with path.open(encoding="utf-8", errors="replace") as fh:
        for l in JR.lines(fh, str(path)):          # CL-672: a NUL run split off
            if needle not in l:
                continue
            try:
                out.append(json.loads(l))
            except ValueError:
                bad += 1
    if bad:
        print(f"replay_judged_row: {bad} unreadable row(s) naming {needle} in {path} "
              "skipped", file=sys.stderr, flush=True)
    return out


def recorded_spec(row: dict) -> tuple:
    """The recorded inputs, and the names of those RECONSTRUCTED."""
    m = row.get("inputs") if isinstance(row.get("inputs"), dict) else None
    data = (row.get("data") or {}).get("consumed") or {}
    spec = {"strategy_id": row["strategy_id"], "instrument": row["instrument"],
            "interval": row.get("interval", "1d"), "family": row["family"],
            "run_on": row["run_on"], "data_last": data.get("last") or row["run_on"],
            "cost_bps": float((row.get("cost") or {}).get("round_trip_bps")
                              or ((m or {}).get("cost") or 0) * 1e4)}
    made = []
    if m:
        spec["trips"] = m.get("trips")
        spec["candidate"] = m.get("candidate")
        spec["judged_object"] = m.get("judged_object")
        spec["fill_plan"] = bool((m.get("fill_plan") or {}).get("supplied"))
        spec["order_charge"] = bool((m.get("order_charge") or {}).get("supplied"))
        _res = m.get("reservation")
        if isinstance(_res, dict) and _res.get("supplied"):
            spec["reservation"] = {k: v for k, v in _res.items() if k != "supplied"}
    else:
        spec["fill_plan"] = row.get("fill_convention") is not None and \
            (row.get("fill_convention") or {}).get("plan") not in (None, "close")
        spec["order_charge"] = False
        made = ["trips (flip count)", "candidate (GRIDS[family][1])",
                "fill_plan (" + ("rebuilt" if spec["fill_plan"] else
                                 "none: the row's fill_convention is null") + ")",
                "order_charge (none)", "labels (rebuilt, labeller unrecorded)"]
    return spec, made


def run_arm(root: str, arm: str, spec: dict) -> dict:
    p = subprocess.run([sys.executable, "-I", str(pathlib.Path(__file__)),
                        "--child", root, arm, json.dumps(spec)],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    from adaptive_apex.governance import jsonl_rows as JR
    for line in JR.lines(reversed(p.stdout.splitlines())):   # identity on a clean stream
        if line.startswith(SENTINEL):
            try:
                return json.loads(line[len(SENTINEL):])
            except ValueError as exc:            # a torn child line is the arm's error
                return {"arm": arm, "error": f"unreadable child result: {exc}"}
    return {"arm": arm, "error": f"exit {p.returncode}: "
                                 + (p.stderr or p.stdout)[-600:]}


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("strategy_id", nargs="?")
    ap.add_argument("--today-root")
    ap.add_argument("--child", nargs=3, metavar=("ROOT", "ARM", "SPEC"))
    a = ap.parse_args(argv)
    if a.child:
        root, arm, spec = a.child
        print(SENTINEL + json.dumps(child(root, arm, json.loads(spec)),
                                    default=str))
        return 0
    sys.path.insert(0, str(HERE))
    from adaptive_apex.governance.live_root import live_root
    out = replay(a.strategy_id, pathlib.Path(live_root(HERE)), a.today_root)
    if "refused" in out:
        print(out["refused"])
        return 2
    print(json.dumps(out, indent=1, default=str))
    return 0


def replay(strategy_id: str, live, today_root=None, *, run=None) -> dict:
    """The three arms and the ladder for ONE judged row of the live root
    `live`, as a dict (F01 / CL-1294: the nightly replay calls this; `main`
    prints it). `run` is the arm runner, `run_arm` unless a test hands one.
    A row not found returns {"refused": ...}."""
    sys.path.insert(0, str(HERE))
    from adaptive_apex.research import judged_replay as jr
    from adaptive_apex.research.loop_record import read_events
    run = run or run_arm
    live = pathlib.Path(live)
    needle = f'"{strategy_id}"'
    rows = [r for s in STORES for r in _rows(live / s, needle)
            if r.get("strategy_id") == strategy_id]
    if not rows:
        return {"refused": f"REFUSED: no judged row for {strategy_id} in {STORES}"}
    row = rows[-1]
    code = jr.code_of(row, read_events(live / EVENTS))
    releases = live.parent / "releases"
    rec_root = (releases / code["release_id"]) if code.get("release_id") else None
    today = pathlib.Path(today_root) if today_root else (releases / "current")
    spec, made = recorded_spec(row)
    arms = {}
    if rec_root is not None and rec_root.is_dir():
        arms["R"] = run(str(rec_root), "R", spec)
    arms["N"] = run(str(today), "N", spec)
    fspec = {**spec, "fill_plan": True,
             "order_charge": (row.get("cost") or {}).get("source") == "registry"}
    arms["F"] = run(str(today), "F", fspec)
    def doors(x):
        return None if x is None or "doors" not in x else x["doors"]
    verdict = jr.attribute(
        row, data_digest=(arms.get("R") or arms["N"]).get("digest"),
        recorded_code=doors(arms.get("R")),
        today_recorded_inputs=doors(arms["N"]),
        today_today_inputs=doors(arms["F"]),
        today_manifest=(arms["F"] or {}).get("inputs"),
        swapped=[k for k in ("fill_plan", "order_charge")
                 if bool(fspec.get(k)) != bool(spec.get(k))])
    return {"strategy_id": strategy_id, "code": code,
            "recorded_root": str(rec_root) if rec_root else None,
            "today_root": str(today), "reconstructed": made,
            "arms": arms, "attribution": verdict}


if __name__ == "__main__":
    raise SystemExit(main())
