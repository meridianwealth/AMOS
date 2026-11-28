"""CL-308's gate: does the held book's data verdict give g4's pair the reading
the CLEAN series would, without fabricating one — through the SHIPPED path?

The design was chosen by a pre-registered simulation in three versions, all
kept under the CL-308 folder in `artifacts/` with their hashes:
v1 REFUTED cutting at the last defect; v2 chose splitting the series and
restarting the rule, and THIS gate, run on the shipped path, refuted that for
seams (the estate's rule re-warms for 252 bars a segment); v3, written after
and declared as such, chose on fresh seeds: replay whole, drop an unrepaired
seam's step return and the quantised windows' returns, record frozen runs.
`research/R-CL308-held-book-data-verdict.md` §4 carries all three. This gate
re-measures the CHOSEN design on the shipped code:
`held_book.held_book_members` with `data_of=held_book.member_data`, against
the as-read path (`data_of=None`) and the clean-series truth, each replayed by
`replay_daily_returns` on the estate's `ma_cross` rule. Nothing is copied.

WORLDS. 6,000 daily bars; candidate and member log returns bivariate
Student-t(4), rho in {0, 0.3, 0.6}; candidate long-only over a recent window
of 1,500-4,000 bars or the whole span; member `ma_cross` N=40. Member plants:
`clean` (the twin), `frozen` (one 22-bar flat run), `quant_seam` (MXNZAR's
shape: a prefix quoted 1/1000 to four decimals, then the unit step), `seam_up`
(a pure x1000 step up), `seam_down` (the bars after a point scaled 1/1000).

INVARIANTS (fixed in the pre-registration, v2 rule):
  I1  twin: on `clean` the shipped pair equals the as-read pair exactly;
  I2  quantised: shipped MAE at most as-read MAE minus 0.05, and fabricated
      measurements (shipped measured, truth unmeasured) at most 0.05;
  I3  no harm: on every planted kind shipped MAE at most as-read MAE + 0.01;
  I4  the step down: shipped MAE below as-read MAE;
  I5  real: on the live stores no voided id is in the book, every member has a
      verdict, and no member's returns carry a date its verdict dropped.

PLANTS (each must go RED on its own invariant): `--plant-as-read` (the verdict
switched off, the pre-CL-308 path: I2), `--plant-split` (v2's refuted design,
the rule restarted at each defect: I3), `--plant-no-void` (the void list not
read: I5).

Usage:  python scripts/mc_cl308_held_book_data.py [--seed N] [--worlds 300]
            [--plant-as-read | --plant-split | --plant-no-void]
            [--no-real] [--out PATH]
DETERMINISM: seeded worlds; no clock.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report               # noqa: E402
from adaptive_apex.research import gate_authority               # noqa: E402
from adaptive_apex.research import held_book as hb              # noqa: E402
from adaptive_apex.research.tail_correlation import tail_correlations  # noqa: E402

R24 = {
    "red": ["--plant-as-read: the verdict off, quantised pairs fabricated (I2)",
            "--plant-split: v2's refuted design, the rule re-warmed at a seam (I3)",
            "--plant-no-void: the void list not read (I5)"],
    "green": ["the shipped held_book_members with member_data on the same "
              "worlds: I1-I5 hold"],
    "same_path": "held_book.held_book_members over the same planted series, "
                 "data_of=member_data against data_of=None",
    "seeds": {"fixed": [101, 202], "fresh": "the run day"},
}
SEEDS = (101, 202)
INVARIANTS = ("I1", "I2", "I3", "I4", "I5")
PLANTS = {"as_read": "I2", "split": "I3", "no_void": "I5"}
KINDS = ("clean", "frozen", "quant_seam", "seam_up", "seam_down")
T = 6000
RULE = ("ma_cross", {"N": 40})


def _dates():
    out, d = [], datetime.date(2000, 1, 3)
    while len(out) < T:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += datetime.timedelta(days=1)
    return out


DATES = _dates()


def _t4(rng):
    z = rng.gauss(0, 1)
    c = sum(rng.gauss(0, 1) ** 2 for _ in range(4))
    return z / math.sqrt(c / 4) / math.sqrt(2)


def draw(rng, rho):
    a, b = [], []
    for _ in range(T):
        x, y = _t4(rng), _t4(rng)
        a.append(0.01 * x)
        b.append(0.01 * (rho * x + math.sqrt(1 - rho * rho) * y))
    px = [1.0]
    for r in b[1:]:
        px.append(px[-1] * math.exp(r))
    return a, px


def plant(kind, px, rng):
    px = list(px)
    if kind == "frozen":
        k = rng.randrange(100, T - 30)
        for j in range(k, k + 22):
            px[j] = px[k]
    elif kind in ("quant_seam", "seam_up"):
        k = int(T * rng.uniform(0.3, 0.8))
        for j in range(k):
            v = px[j] / 1000.0
            px[j] = max(0.0001, round(v, 4)) if kind == "quant_seam" else v
    elif kind == "seam_down":
        k = int(T * rng.uniform(0.3, 0.95))
        for j in range(k, T):
            px[j] = px[j] / 1000.0
    return px


def member_returns(series, data_of, voided=None, sid="M"):
    book, excl = hb.held_book_members(
        [{"strategy_id": sid, "instrument": "M.US"}],
        [{"strategy_id": sid, "family": RULE[0], "params": RULE[1]}],
        {sid: (1.0, "")}, series_of=lambda i: series, cost_of=lambda i: 0.0,
        voided=voided, data_of=data_of)
    return (book[0][1] if book else {}), excl


def pair(cand, mem):
    if len(mem) < 2:
        return None
    p = tail_correlations({"c": cand, "m": mem})
    return None if not p or p[0].unmeasured else p[0].correlation


def shipped_data_of(plant_name, registry):
    if plant_name == "as_read":
        return None
    if plant_name == "split":
        def f(inst, rows):
            old = hb.SEAM_ACTION, hb.QUANT_ACTION
            hb.SEAM_ACTION = hb.QUANT_ACTION = "split"
            try:
                return hb.member_data(inst, rows, registry=registry)
            finally:
                hb.SEAM_ACTION, hb.QUANT_ACTION = old
        return f
    return lambda inst, rows: hb.member_data(inst, rows, registry=registry)


def run_seed(seed, n, plant_name, registry):
    rng = random.Random(seed)
    acc = {k: {"e_s": [], "e_r": [], "fab": 0, "per": 0, "twin_bad": 0} for k in KINDS}
    data_of = shipped_data_of(plant_name, registry)
    for w in range(n):
        rho = (0.0, 0.3, 0.6)[w % 3]
        kind = KINDS[(w // 3) % len(KINDS)]
        full = (w // 15) % 2 == 1
        a, clean = draw(rng, rho)
        lo = 1 if full else T - rng.randrange(1500, 4001)
        cand = {DATES[i]: a[i] for i in range(lo, T)}
        obs = plant(kind, clean, rng)
        truth = pair(cand, member_returns(list(zip(DATES, clean)), None)[0])
        as_read = pair(cand, member_returns(list(zip(DATES, obs)), None)[0])
        shipped = pair(cand, member_returns(list(zip(DATES, obs)), data_of)[0])
        s = acc[kind]
        s["per"] += 1
        if kind == "clean" and shipped != as_read:
            s["twin_bad"] += 1
        if shipped is not None and truth is None:
            s["fab"] += 1
        if truth is not None and shipped is not None and as_read is not None:
            s["e_s"].append(abs(shipped - truth))
            s["e_r"].append(abs(as_read - truth))
    out = {}
    for k, s in acc.items():
        m = lambda xs: round(sum(xs) / len(xs), 5) if xs else None
        out[k] = {"worlds": s["per"], "paired": len(s["e_s"]), "mae_shipped": m(s["e_s"]),
                  "mae_as_read": m(s["e_r"]), "fabricated": round(s["fab"] / max(1, s["per"]), 4),
                  "twin_bad": s["twin_bad"]}
    fails = {i: [] for i in INVARIANTS}
    if out["clean"]["twin_bad"]:
        fails["I1"].append(out["clean"]["twin_bad"])
    q = out["quant_seam"]
    if q["mae_shipped"] is None or q["mae_as_read"] is None or \
            q["mae_shipped"] > q["mae_as_read"] - 0.05 or q["fabricated"] > 0.05:
        fails["I2"].append(q)
    for k in KINDS[1:]:
        o = out[k]
        if o["mae_shipped"] is not None and o["mae_as_read"] is not None and \
                o["mae_shipped"] > o["mae_as_read"] + 0.01:
            fails["I3"].append((k, o))
    d = out["seam_down"]
    if d["mae_shipped"] is None or d["mae_as_read"] is None or \
            d["mae_shipped"] >= d["mae_as_read"]:
        fails["I4"].append(d)
    return {"seed": seed, "kinds": out, "n_fails": {k: len(v) for k, v in fails.items()},
            "fails": {k: v for k, v in fails.items() if v}}


def real_leg(plant_name):
    """I5 on the live stores: void out, a verdict per member, no dropped date."""
    from adaptive_apex.testing.forward_holds import voided
    old = hb.DATA_POLICY
    if plant_name == "as_read":
        hb.DATA_POLICY = "as_read"
    try:
        if plant_name == "no_void":
            import adaptive_apex.testing.forward_holds as fh
            keep = fh.voided
            fh.voided = lambda root=".": set()
            try:
                book, report = hb.load_held_book(REPO)
            finally:
                fh.voided = keep
        else:
            book, report = hb.load_held_book(REPO)
    finally:
        hb.DATA_POLICY = old
    void = voided(str(REPO))
    fails = []
    for sid, rets, _w in book:
        if sid in void:
            fails.append(f"{sid} is VOID and in the book")
        rec = (report.get("data") or {}).get(sid)
        if plant_name != "as_read" and rec is None:
            fails.append(f"{sid} carries no data verdict")
        if rec and plant_name != "as_read":
            ser = report["series"][sid]
            rs = hb.load_research_series(ser["instrument"], REPO / "data" / "cache")
            md = hb.member_data(rs.symbol, rs.rows,
                                registry=gate_authority.load(str(REPO)))
            hit = sorted(set(md.drop) & set(rets))
            if hit:
                fails.append(f"{sid} carries {len(hit)} dropped return(s), "
                             f"first {hit[0]}")
    return {"members": [m[0] for m in book], "voided": sorted(void),
            "data": {k: {"verdict": v["verdict"], "spans": v["spans"]}
                     for k, v in (report.get("data") or {}).items()},
            "fails": fails}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--no-real", action="store_true")
    ap.add_argument("--out", default=None)
    for p in PLANTS:
        ap.add_argument("--plant-" + p.replace("_", "-"), action="store_true")
    a = ap.parse_args()
    plant_name = next((p for p in PLANTS if getattr(a, "plant_" + p)), None)
    registry = gate_authority.load(str(REPO))
    seeds = [a.seed] if a.seed is not None else list(SEEDS)
    runs = [run_seed(s, a.worlds, plant_name, registry) for s in seeds]
    total = {k: sum(r["n_fails"][k] for r in runs) for k in INVARIANTS}
    report = {"gate": "mc_cl308_held_book_data", "plant": plant_name, "seeds": seeds,
              "worlds_per_seed": a.worlds, "rule": list(RULE),
              "preregistered": "the CL-308 folder in artifacts, v2", "runs": runs}
    if not a.no_real:
        report["real"] = real_leg(plant_name)
        total["I5"] += len(report["real"]["fails"])
    report["fails_total"] = total
    red = any(total.values())
    if plant_name:
        own = PLANTS[plant_name]
        report["verdict"] = ("RED on its own invariant " + own if total[own] else
                             "NOT RED ON ITS OWN INVARIANT " + own)
    else:
        report["verdict"] = ("RED" if red else "GREEN") + f" ({len(seeds)} seed(s), " \
                            f"{a.worlds} worlds each)"
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    if a.out:
        print("written:", gate_report.write_record(text, a.out))
    print(report["verdict"], json.dumps(total))
    for r in runs:
        print(json.dumps({"seed": r["seed"], "kinds": r["kinds"]}))
    if "real" in report:
        print("I5", report["real"]["fails"][:6], report["real"]["members"])
    if plant_name:
        return 0 if total[PLANTS[plant_name]] else 1
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
