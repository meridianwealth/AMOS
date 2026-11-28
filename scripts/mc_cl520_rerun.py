"""The CL-520 re-run, end to end on the REAL loop judge and REAL judged rows,
in a scratch estate: does it re-read the same bytes, does it change only the
delay, and does 642's clamp hold where it counts.

    py -3.14 scripts/mc_cl520_rerun.py --out DIR [--ids S-BG-23197,...]

F153 / CL-520 (RULED, notes under ledger addenda 1148 and 1155). Nothing live
is written: the passes and failures ledgers are COPIES of the chosen rows, the
KC4 pool a copy of the live one, and the loop module's own data paths are
redirected by the runner (`research/loop_sandbox.redirect_loop_paths`), as
F70's runner does. The cache is READ.

R24 — PRE-REGISTERED ~~2026-11-12~~ 2026-11-11, before the first run (session A6). Rows: the
four cheapest of the 17 a-priori-priced failures on the live ledger (8h and
4h, two venues), chosen by their recorded judge duration only, before any
re-run was seen. Two worlds, each a fresh scratch estate:

  NULL  the venue's figure is planted DERIVED and EQUAL to the a-priori bound
        each row was priced on (3,660 s ibkr, 3,600 s kraken). Only the label
        of the delay changes, not its value.
  FAST  the figure is planted DERIVED at 60 s for both venues.

I1  SAME BYTES. Every row either reproduces its original's consumed digest
    (F29) and is judged, or is REFUSED by name as RESTATED before any spawn.
    GREEN if at least one row is judged in each world and every other row is
    a named refusal.
I2  ONLY THE DELAY CHANGES (NULL). Every judged row's eight G1 door states
    equal the original's, and its holdout Sharpe (`g2_inputs.sharpe`) equals
    the original's within 1e-9. KC4 and `final_pass` are RECORDED, not gated:
    the pool has grown since, so the deflation's bar may differ.
I3  642 HOLDS (FAST). No re-run row of a FAIL of record reaches the passes
    ledger; each judged row has one outcome row; an admission record exists
    exactly where the re-run computed a pass, and every admission verifies
    against the ledgers (`testing/reentry.verify`).
I4  COUNTED. The pool copy gains exactly one REGISTERED episode per judged row.
P1  PLANT: one bar of the first row's series moved by one part in a million.
    RED unless that row is refused RESTATED with no spawn and no judge.

A world that cannot run (the cache cannot prepare a row) reads INCOMPLETE,
never GREEN.

AMENDMENTS, each made after a trial run on ONE row (S-BG-23197) and before
any grading of the four, each stated with what forced it:
  1. I2's Sharpe: `g2_inputs` is None on BOTH the original and the re-run of
     a cell that fails before G2, so the clause could never read true there.
     It now compares `g2_inputs.sharpe` where both carry it, else the
     venue-executable reading's `sharpe_bar` (`fill_convention.readings`),
     and adds every door's recorded VALUE to the states (stricter).
  2. I4 counted every trial the pool gained (6 for one judgement: the judge
     registers its batch and cluster trials too); the text says one
     REGISTERED episode per judged row, and the code now counts that.
  3. P1's plant assigned to an immutable cell; it now builds a replaced cell.
  4. After run 1 (RED on I2 alone, ~~2026-11-12~~ 2026-11-11): (a) a GATE defect, the
     Sharpe fallback looked for a reading named `venue_executable`, while a
     bound-priced row names its verdict's reading `close_plus_bound`; it now
     takes the FIRST reading, the one the row says the verdict stands on.
     (b) a RUNNER defect the gate exists to catch: the re-run rebuilt the
     cost from the rounded `round_trip_bps` and moved `cost_speed_limit` in
     its last digit on two rows; the runner now charges the exact float the
     judge charged (`judged_object.cost`). The criterion is unchanged.

Dated correction, 2026-11-11 (session A6, after commit 4fa37000): every run
of this gate was made on 2026-11-11 by the system clock (`date -u`). The
date 2026-11-12 written above, in this gate's committed record names
and in the scratch trial date below was this
session's error; the record files keep their names (append-only). The
scratch trial date is inert: it dates trials in a mkdtemp pool only.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (REPO, REPO / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

DEFAULT_IDS = ("S-BG-23197", "S-BG-23243", "S-BG-23177", "S-BG-23207")
DOORS = "g1_door_values"


def _live() -> Path:
    """The live tree (a worktree carries only the tracked fixtures under
    `data/`), and the vendor cache READ from it: `market_data`'s cache paths
    are repointed there, so a re-run prepares the series the loop judged."""
    from adaptive_apex.governance import live_root as L
    from adaptive_apex.data_vendors import market_data as md
    live = Path(L.live_root(str(REPO)))
    if live != REPO:
        here, there = str(REPO / "data"), str(live / "data")
        for k, v in list(vars(md).items()):
            if isinstance(v, (str, Path)) and str(v).startswith(here):
                setattr(md, k, type(v)(there + str(v)[len(here):]))
    return live


def _rows(p: Path):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] \
        if p.exists() else []


def _estate(live: Path, ids, tmp: Path):
    ls = tmp / "data" / "loop_state"
    ls.mkdir(parents=True)
    fails = [r for r in _rows(live / "data" / "loop_state" / "bg_failures.jsonl")
             if r.get("strategy_id") in ids]
    # the ledger COPIES go through the store's own append, as the runner's do;
    # an absent passes ledger reads as empty (jsonl_rows), so none is written
    from adaptive_apex.governance.locked_append import append_line
    for r in fails:
        append_line(str(ls / "bg_failures.jsonl"), json.dumps(r))
    pool = tmp / "kc4_pool.jsonl"
    # appended into a NEW file in the mkdtemp estate: an append replaces nothing
    with open(live / "data" / "trials" / "kc4_pool.jsonl", "rb") as src, open(pool, "ab") as dst:
        shutil.copyfileobj(src, dst)
    return fails, pool


def _world(name, ids, seconds_of, out_dir, plant=False):
    import loop_background as lb
    import run_bound_rejudge as rbr
    from adaptive_apex.research import fill_convention as fc
    from adaptive_apex.research import rejudge_bound as rb
    from adaptive_apex.research.trial_registry import read as read_pool

    live = _live()
    tmp = Path(tempfile.mkdtemp(prefix=f"mc_cl520_{name}_"))
    fails, pool = _estate(live, ids, tmp)
    n_pool0 = len(read_pool(pool))

    def derived(venue, root=None):
        s = seconds_of(venue)
        return s, (f"DERIVED BOUND (R-CL629-1 (iii)): PLANTED by mc_cl520_rerun ({name}), "
                   f"{s:.0f} s; n 150; ln-sd 0.0500")
    fc.derived_latency_s = derived
    fig = {v: rb.Figure(seconds_of(v), rb.DERIVED, 150, 0.05, derived(v)[1])
           for v in ("ibkr", "kraken")}
    targets = rb.targets([], fails, lambda v: fig.get(v, rb.Figure(None, None)))
    if plant:
        orig_prep = lb.prepare_instrument

        def prep(spec, **kw):
            cell = orig_prep(spec, **kw)
            if cell is not None and spec.get("symbol") == targets[0]["instrument"]:
                s = list(cell.series)
                d, v = s[len(s) // 3]
                s[len(s) // 3] = (d, v * (1 + 1e-6))
                import dataclasses
                cell = (cell._replace(series=s) if hasattr(cell, "_replace")
                        else dataclasses.replace(cell, series=s))
            return cell
        lb.prepare_instrument = prep
        targets = targets[:1]
    res = rbr.run("2026-11-12", root=tmp, lb=lb, targets=targets, pool=str(pool))
    ls = tmp / "data" / "loop_state"
    rec = {"world": name, "scratch": str(tmp), "targets": len(targets), "results": res,
           "pool_added": len(read_pool(pool)) - n_pool0,
           "failures": _rows(ls / "bg_failures.jsonl"),
           "passes": _rows(ls / "bg_passes.jsonl"),
           "store": _rows(ls / "bg_rejudge_bound.jsonl"),
           "admissions": _rows(ls / "bg_t1_reentry.jsonl"), "pool": str(pool),
           "episodes_added": sum(1 for t in read_pool(pool)[n_pool0:]
                                 if t.trial_type.value == "episode"
                                 and str(t.trial_id).endswith(("-RB", "-RB2", "-RB3")))}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1, default=str)[:4_000_000], out_dir / f"{name}.json")
    return rec


def _door_states(row):
    return {k: ((v or {}).get("state"), (v or {}).get("value"))
            for k, v in (row.get(DOORS) or {}).items()}


def _sharpe(row):
    g2 = (row.get("g2_inputs") or {}).get("sharpe")
    if g2 is not None:
        return ("g2", g2)
    readings = (row.get("fill_convention") or {}).get("readings") or ()
    if readings:
        return (readings[0].get("convention"), readings[0].get("sharpe_bar"))
    return (None, None)


def grade(null, fast, plant):
    from adaptive_apex.testing import reentry as re_
    v = {}
    judged = lambda w: [r for r in w["results"] if r["outcome"] != "REFUSED"]   # noqa: E731
    named = lambda w: all(r.get("refusal") for r in w["results"] if r["outcome"] == "REFUSED")  # noqa: E731
    v["I1"] = bool(judged(null) and judged(fast) and named(null) and named(fast))
    origs = {r["strategy_id"]: r for r in null["failures"] if not r["strategy_id"].endswith("-RB")}
    i2 = []
    for r in null["failures"]:
        o = origs.get((r.get("bound_rejudge") or {}).get("of"))
        if o is None:
            continue
        (ka, a), (kb, b) = _sharpe(r), _sharpe(o)
        i2.append({"of": o["strategy_id"], "doors_equal": _door_states(r) == _door_states(o),
                   "sharpe_kind": [ka, kb], "sharpe_rerun": a, "sharpe_orig": b,
                   "sharpe_equal": (ka == kb and a is not None and b is not None
                                    and abs(a - b) <= 1e-9),
                   "doors_rerun": _door_states(r), "doors_orig": _door_states(o),
                   "kc4_rerun": r.get("kc4_pass"), "kc4_orig": o.get("kc4_pass")})
    v["I2"] = bool(i2) and all(x["doors_equal"] and x["sharpe_equal"] for x in i2)
    pass_ids = {r["strategy_id"] for r in fast["passes"]}
    adm_ids = {a["strategy_id"] for a in fast["admissions"]}
    computed = {r["rejudged_as"] for r in fast["results"] if r.get("computed_pass")}
    outs = [r for r in fast["results"] if r["outcome"] != "REFUSED"]
    ok_verify = []
    for a in fast["admissions"]:
        try:
            re_.verify(a, passes=fast["passes"], failures=fast["failures"],
                       pool_path=fast["pool"], verified_on="2026-11-12")
            ok_verify.append(True)
        except re_.ReentryRefused as exc:
            ok_verify.append(str(exc))
    v["I3"] = (not pass_ids and adm_ids == computed and len(fast["store"]) == len(fast["results"])
               - sum(1 for r in fast["results"] if r.get("refusal") in ("NOT_PREPARED", "NOT_IN_UNIVERSE", "NO_COST"))
               and all(x is True for x in ok_verify) and len(outs) > 0)
    v["I4"] = (null["episodes_added"] == len(judged(null))
               and fast["episodes_added"] == len(judged(fast)))
    p = plant["results"][0] if plant["results"] else {}
    v["P1_red"] = p.get("refusal") == "RESTATED" and plant["pool_added"] == 0
    return v, {"I2_rows": i2, "I3_verify": ok_verify, "computed_pass": sorted(computed)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids", default=",".join(DEFAULT_IDS))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ids = tuple(a.ids.split(","))
    a_priori = {"ibkr": 3660.0, "kraken": 3600.0}
    null = _world("null", ids, lambda v: a_priori.get(v, 3660.0), out)
    fast = _world("fast", ids, lambda v: 60.0, out)
    plant = _world("plant_restated", ids, lambda v: 60.0, out, plant=True)
    v, detail = grade(null, fast, plant)
    verdict = "GREEN" if all(v.values()) else "RED"
    summary = {"verdict": verdict, "checks": v, "detail": detail,
               "pre_registered": "R24 in this file's docstring, 2026-11-11"}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(summary, indent=1, default=str), out / "verdict.json")
    print(json.dumps(summary, indent=1, default=str)[:6000])
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
