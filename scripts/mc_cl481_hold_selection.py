r"""F15 / CL-481 — a hold verdict chosen with hindsight does not nominate.
Gated on simulated worlds that drive the REAL
`adaptive_apex/research/hold_selection.py` and, for the wiring, the REAL
`adaptive_apex/testing/forward_holds.py` `hold_reason`. Research record and gate.

    py -3.14 scripts/mc_cl481_hold_selection.py                  # the gate, fixed seeds
    py -3.14 scripts/mc_cl481_hold_selection.py --seed 20261102  # plus one fresh seed
    py -3.14 scripts/mc_cl481_hold_selection.py --plant-admit-any
    py -3.14 scripts/mc_cl481_hold_selection.py --record         # the dated record

The worlds, invariants I1-I6 and plants were fixed BEFORE the decisive runs in
`artifacts/mc_cl481_hold_selection/preregistration.md`, which discloses the
scratch runs that preceded it; read it, not this docstring. The decision this gate does NOT make, what a hold pass is worth, was
measured on real point-in-time data by the two pre-registered measurements
archived, scripts and runs together, under the cl481_pit_hold folder.

  ORACLE  written here, independently of the module: a row is held iff it is a
          single-name buy_and_hold pass AND (no dated record carries the
          instrument, OR its holdout names no start, OR the first record is
          AFTER the holdout's first date)

Writes only inside its own tempfile.mkdtemp folders (removed after), and its
record only with --record, through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import hold_selection as hs  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl481_hold_selection"
FIXED_SEEDS = (20261102, 481, 7)
N_WORLDS = 300                   # pre-registered
FAMILIES = ("buy_and_hold", "ma_crossover", "stretch_reversion", "breakout")
PLANTS = ("admit-any", "absent-as-pit", "hold-all", "instrument-key-only")

R24 = {
    "red": ["--plant-admit-any: the hold never fires (I1)",
            "--plant-absent-as-pit: an undated instrument reads point-in-time (I1)",
            "--plant-hold-all: every family's pass is held (I3)",
            "--plant-instrument-key-only: admission ignores the research symbol (I4)"],
    "green": ["I1-I6 as built: 3 fixed seeds x 300 worlds, every row"],
    "same_path": "the real hold_selection.nomination_hold over the same drawn worlds and the "
                 "real forward_holds.hold_reason on the live tree; each plant swaps exactly one "
                 "function of hold_selection",
    "seeds": {"fixed": [20261102, 481, 7], "fresh": "--seed, the run day"},
}

_ORIG_NOM = hs.nomination_hold
_ORIG_ADM = hs.admission_dates
_ORIG_CLS = hs.classify


def _date(rng, lo=2010, hi=2027):
    return f"{rng.randint(lo, hi)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"


def _world(rng, root: Path):
    """Snapshots over a random calendar, nodes keyed by venue symbol with a
    research symbol beside half of them; rows over every family."""
    syms = [f"S{i}" for i in range(rng.randint(5, 25))]
    first = {}
    days = sorted({_date(rng, 2026, 2027) for _ in range(rng.randint(1, 6))})
    pdir = root / "data" / "prospecting"
    pdir.mkdir(parents=True)
    research = {s: (f"{s}.RS" if rng.random() < 0.5 else None) for s in syms}
    for d in days:
        nodes = []
        for s in syms:
            if rng.random() < 0.6:
                n = {"instrument": s, "status": "listed"}
                if research[s]:
                    n["catalogue"] = {"research_symbol": research[s]}
                nodes.append(n)
                for name in (s, research[s]):
                    if name and (name not in first or d < first[name]):
                        first[name] = d
        (pdir / f"universe_u-{d}.json").write_text(
            json.dumps({"taken_on": d, "nodes": nodes}), encoding="utf-8")
    rows = []
    for _ in range(rng.randint(10, 40)):
        s = rng.choice(syms)
        inst = research[s] if research[s] and rng.random() < 0.5 else s
        fam = rng.choice(FAMILIES)
        row = {"strategy_id": f"X-{len(rows)}", "family": fam, "instrument": inst,
               "holdout_first": (_date(rng) if rng.random() < 0.95 else None)}
        if fam == "buy_and_hold" and rng.random() < 0.1:
            row["members"] = [inst, rng.choice(syms)]
        rows.append(row)
    return rows, first, research


def _oracle(row, first) -> bool:
    if row.get("family") != "buy_and_hold":
        return False
    if row.get("members") and len(row["members"]) > 1:
        return False
    adm = first.get(row["instrument"])
    hf = row.get("holdout_first")
    return adm is None or not hf or adm > hf


# ------------------------------------------------------------ the plants
def _plant_admit_any(row, *, root="."):
    return None


def _plant_absent_as_pit(instrument, holdout_first, *, admitted_on):
    if admitted_on is None:
        return hs.SelectionReading(instrument, hs.POINT_IN_TIME, None, holdout_first, "planted")
    return _ORIG_CLS(instrument, holdout_first, admitted_on=admitted_on)


def _plant_hold_all(row, *, root="."):
    return f"{hs.HOLD_WAIT} — planted"


def _plant_instrument_key_only(root=None):
    import glob
    import os
    root = hs._root(root)
    first = {}
    for p in sorted(glob.glob(os.path.join(root, hs.SNAPSHOTS))):
        snap = json.load(open(p, encoding="utf-8"))
        for n in snap.get("nodes") or ():
            name = n.get("instrument")
            if name and (name not in first or snap["taken_on"] < first[name]):
                first[name] = snap["taken_on"]
    return first


def _install(plant):
    hs.nomination_hold, hs.admission_dates, hs.classify = _ORIG_NOM, _ORIG_ADM, _ORIG_CLS
    if plant == "admit-any":
        hs.nomination_hold = _plant_admit_any
    elif plant == "absent-as-pit":
        hs.classify = _plant_absent_as_pit
    elif plant == "hold-all":
        hs.nomination_hold = _plant_hold_all
    elif plant == "instrument-key-only":
        hs.admission_dates = _plant_instrument_key_only


def _wiring(plant) -> dict:
    """I6 — the REAL forward_holds.hold_reason on the live tree: a planted
    hindsight hold row on a live, screened instrument is held under HOLD_WAIT
    and its twin, admitted before its holdout (a holdout that starts after
    every universe record), is not held under HOLD_WAIT."""
    from adaptive_apex.testing import forward_holds as fh
    adm = hs.admission_dates(str(REPO))
    if not adm:
        return {"ok": False, "reason": "no universe record in this tree: the wiring cannot be read"}
    inst = "AAPL.US" if "AAPL.US" in adm else sorted(adm)[0]
    late = {"strategy_id": "HOLD-PLANT-1d", "family": "buy_and_hold",
            "instrument": inst, "holdout_first": "2017-01-03"}
    twin = dict(late, holdout_first="2099-01-01")
    r1 = fh.hold_reason(late, root=str(REPO)) or ""
    r2 = fh.hold_reason(twin, root=str(REPO)) or ""
    return {"instrument": inst, "late": r1[:200], "twin": r2[:200],
            "ok": hs.HOLD_WAIT in r1 and hs.HOLD_WAIT not in r2}


def _live(plant) -> dict:
    """I5 — the live pass ledger, read only: the module's census equals the
    oracle's on today's records."""
    path = REPO / "data" / "loop_state" / "bg_passes.jsonl"
    if not path.exists():
        return {"ok": True, "absent": str(path)}
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    first = _ORIG_ADM(str(REPO))
    want = sum(_oracle(r, first) for r in rows)
    got = sum(1 for r in rows if hs.nomination_hold(r, root=str(REPO)))
    return {"rows": len(rows), "oracle_held": want, "module_held": got, "ok": want == got}


def run(seeds, plant, n_worlds):
    _install(plant)
    hs._ADMISSIONS.clear()
    res = {"seeds": list(seeds), "worlds": n_worlds, "plant": plant, "per_seed": {}}
    ok = {k: True for k in ("I1", "I2", "I3", "I4", "I5", "I6")}
    try:
        for seed in seeds:
            rng = random.Random(seed)
            c = {"rows": 0, "held_oracle": 0, "pit_holds": 0, "i1_miss": 0,
                 "i2_false": 0, "i3_false": 0, "i4_miss": 0}
            for _ in range(n_worlds):
                root = Path(tempfile.mkdtemp(prefix="cl481_"))
                try:
                    rows, first, research = _world(rng, root)
                    adm = hs.admission_dates(str(root))
                    for s, rs in research.items():
                        if rs and rs in first and adm.get(rs) != first[rs]:
                            c["i4_miss"] += 1
                    for row in rows:
                        c["rows"] += 1
                        want = _oracle(row, first)
                        got = hs.HOLD_WAIT in (hs.nomination_hold(row, root=str(root)) or "")
                        c["held_oracle"] += want
                        c["pit_holds"] += (not want and row["family"] == "buy_and_hold"
                                           and not row.get("members"))
                        if want and not got:
                            c["i1_miss"] += 1
                        if not want and got:
                            if row["family"] == "buy_and_hold":
                                c["i2_false"] += 1
                            else:
                                c["i3_false"] += 1
                finally:
                    hs._ADMISSIONS.clear()
                    shutil.rmtree(root, ignore_errors=True)
            res["per_seed"][str(seed)] = c
            ok["I1"] &= c["i1_miss"] == 0
            # the twin must be EXERCISED: a seed with no point-in-time hold
            # row cannot show the hold leaves one alone
            ok["I2"] &= c["i2_false"] == 0 and c["pit_holds"] > 0
            ok["I3"] &= c["i3_false"] == 0
            ok["I4"] &= c["i4_miss"] == 0
        hs._ADMISSIONS.clear()
        live = _live(plant)
        wiring = _wiring(plant)
        res["live"], res["wiring"] = live, wiring
        ok["I5"], ok["I6"] = live["ok"], wiring["ok"]
    finally:
        _install(None)
        hs._ADMISSIONS.clear()
    res["invariants"] = ok
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=N_WORLDS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant, args.worlds)
    print(json.dumps(res, indent=1, default=str))
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {len(seeds)} seeds x {args.worlds} worlds)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    target = {"admit-any": "I1", "absent-as-pit": "I1", "hold-all": "I3",
              "instrument-key-only": "I4"}[plant]
    fired = not inv[target]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {target} "
          f"({len(seeds)} seeds x {args.worlds} worlds ran)")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
