"""mc_f16_holder_restatement — can the forward stage SEE a restatement under a
holder, without crying wolf on a re-scaled history? (F16, CL-480)

Pre-registered in `research/R-F16-holder-restatement.md` §0 BEFORE the first
run: the worlds, the truth, the four arms, the adoption rule (I1-I6) and the
five plants. Read §0 before changing anything here.

On the SHIPPED path: every reading is `adaptive_apex.testing.holder_restatement`'s
own functions, the signals are `t0_parity._rule_signals` on the families'
cited grid points, and the identities are `series.fingerprint`'s. The plants
replace ONE module attribute each for the duration of a run.

    py -3.14 scripts/mc_f16_holder_restatement.py [--seeds 16,480] [--fresh]
        [--worlds 40] [--out PATH] [--no-plants]
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import random
import sys
import tempfile
from datetime import date, timedelta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.run_specifications as rs                              # noqa: E402
from adaptive_apex.series import fingerprint as fp                   # noqa: E402
from adaptive_apex.testing import holder_restatement as hr           # noqa: E402
from adaptive_apex.testing.t0_parity import _rule_signals            # noqa: E402

#: THE TRUTH NEVER USES THE ARM UNDER TEST. Captured before any plant swaps a
#: module attribute: design 1 of this gate read the bound through `hr` and P1
#: (zero tolerance) then moved the truth with the arm, so its false alarms were
#: relabelled true positives and the plant read GREEN (note §Simulation).
_TRUE_BOUND = hr.return_tolerance
#: Every attribute a plant may swap, as shipped; `truth` runs on these.
_SHIPPED = {n: getattr(hr, n) for n in (
    "return_tolerance", "compare_consumed", "anchor_for", "new_consumed_rows",
    "recorded_flips", "flip_causes")}


@contextlib.contextmanager
def _as_shipped():
    live = {n: getattr(hr, n) for n in _SHIPPED}
    for n, f in _SHIPPED.items():
        setattr(hr, n, f)
    try:
        yield
    finally:
        for n, f in live.items():
            setattr(hr, n, f)

R24 = {
    "red": ["P1 zero tolerance: the rounding of a re-scaled print reads as a "
            "divergence (I1 FPR)",
            "P2 levels not returns: a dividend re-scale reads as a divergence (I1 FPR)",
            "P3 anchor on the newest vintage: a restated history reads unchanged (I2)",
            "P4 the trusted flag not recorded: a provisional bar cannot be told "
            "from a restatement (I4)",
            "P5 the last 30 recorded signals and no consumed compare: material "
            "forward changes go unseen (I1 TPR)"],
    "green": ["the shipped reading on the same worlds: I1-I6 hold"],
    "same_path": ("every arm and plant runs the same worlds through the same "
                  "holder_restatement functions; a plant swaps one attribute"),
    "seeds": {"fixed": [16, 480], "fresh": "the run day"},
}

KINDS = ("W0_none", "W1_hist_rescale", "W2_div_prompt", "W3_div_late",
         "W4_fwd_correction", "W5_hist_correction", "W6_partial",
         "W7_partial_trusted")
FAMILIES = ("ma_cross", "breakout", "rsi_reversion", "stretch_reversion",
            "buy_and_hold")
HIST = rs.WARMUP + 250
FETCHES = 60
T0_WINDOW = 30           # the status quo's REVISION_WINDOW, read as a constant here
START = date(2021, 1, 4)
FILE, VENDOR = "SIM_daily.csv", "SIM"


# ----------------------------------------------------------------- the worlds

def make_world(rnd: random.Random, kind: str) -> dict:
    n = HIST + FETCHES
    sigma = rnd.uniform(0.008, 0.025)
    p0 = math.exp(rnd.uniform(math.log(0.5), math.log(500.0)))
    path, lp = [], math.log(p0)
    for _ in range(n):
        lp += rnd.gauss(0.0, sigma)
        path.append(math.exp(lp))
    w = {"kind": kind, "P": path, "dp": rnd.choice((2, 4, 6)),
         "family": rnd.choice(FAMILIES),
         "dates": [(START + timedelta(days=i)).isoformat() for i in range(n)],
         "A": HIST - 1}
    A = w["A"]
    if kind == "W1_hist_rescale":
        w.update(je=rnd.randint(5, FETCHES - 5), xh=rnd.randint(50, A - 300),
                 f=rnd.uniform(0.90, 0.99))
    elif kind in ("W2_div_prompt", "W3_div_late"):
        jx = rnd.randint(5, FETCHES - 12)
        w.update(jx=jx, y=rnd.uniform(0.005, 0.02),
                 aware=jx if kind == "W2_div_prompt" else jx + rnd.randint(1, 5))
    elif kind == "W4_fwd_correction":
        jb = rnd.randint(3, FETCHES - 12)
        c = rnd.uniform(0.003, 0.03) * rnd.choice((-1, 1))
        w.update(jb=jb, m=rnd.randint(1, 10), c=c)
    elif kind == "W5_hist_correction":
        w.update(je=rnd.randint(5, FETCHES - 5), i=rnd.randint(50, A - 300),
                 c=rnd.uniform(0.003, 0.03) * rnd.choice((-1, 1)))
    elif kind in ("W6_partial", "W7_partial_trusted"):
        w["eps"] = [rnd.gauss(0.0, 0.004) for _ in range(FETCHES + 1)]
    return w


def view(w: dict, j: int, rounded: bool) -> list:
    """The vendor's series at fetch j: bars 0..A+j."""
    A, k, P = w["A"], w["kind"], w["P"]
    last = A + j
    base = list(P[:last + 1])
    if k == "W1_hist_rescale" and j >= w["je"]:
        for t in range(w["xh"]):
            base[t] *= w["f"]
    elif k in ("W2_div_prompt", "W3_div_late"):
        x = A + w["jx"]
        if last < x or j < w["aware"]:
            for t in range(min(x, last + 1)):
                base[t] /= (1.0 - w["y"])
    elif k == "W4_fwd_correction":
        b = A + w["jb"]
        if w["jb"] <= j < w["jb"] + w["m"]:
            base[b] *= (1.0 + w["c"])
    elif k == "W5_hist_correction" and j >= w["je"]:
        base[w["i"]] *= (1.0 + w["c"])
    elif k in ("W6_partial", "W7_partial_trusted"):
        base[last] *= (1.0 + w["eps"][j])
    dates = w["dates"]
    if rounded:
        return [(dates[t], round(base[t], w["dp"])) for t in range(last + 1)]
    return [(dates[t], base[t]) for t in range(last + 1)]


def trusted_count(w: dict, series: list) -> int:
    return len(series) - 1 if w["kind"] in ("W6_partial", "W7_partial_trusted") \
        else len(series)


def csv_text(series: list) -> str:
    return "date,value\n" + "\n".join(f"{d},{v!r}" for d, v in series)


# ----------------------------------------------------------------- one run

def run_world(w: dict, *, rounded: bool, record_trust: bool = True) -> dict:
    """The tester over 60 fetches, then the reading on the last fetch."""
    params = rs.GRIDS[w["family"]][1] if w["family"] in rs.GRIDS else {}
    trusted_only = w["kind"] == "W7_partial_trusted"
    adm = w["dates"][w["A"]]
    key = hr.series_key("SIM", "1d")
    rows, rec_sig, vint = [], {}, []
    a0_hit = False
    for j in range(0, FETCHES + 1):
        v = view(w, j, rounded)
        tc = trusted_count(w, v)
        consumed = v[:tc] if trusted_only else v
        vint.append({**fp.fingerprint_text(csv_text(v)).as_record(),
                     "file": FILE, "vendor": VENDOR,
                     "fetched_on": v[-1][0], "observed_at": v[-1][0]})
        if j == 0:
            continue
        rows += hr.new_consumed_rows(
            key, consumed, start_after=adm,
            trusted=(tc if record_trust and not trusted_only else
                     (len(consumed) if record_trust else None)),
            consumed_on=v[-1][0], known_dates=[r["date"] for r in rows])
        sig = _rule_signals(w["family"], params, consumed)
        newest = consumed[-1][0]
        if newest in sig and newest not in rec_sig and newest > adm:
            rec_sig[newest] = sig[newest]
        window = sorted(rec_sig)[-T0_WINDOW:]
        if any(rec_sig[d] != sig.get(d, rec_sig[d]) for d in window):
            a0_hit = True
    final = view(w, FETCHES, rounded)
    fin_cons = final[:trusted_count(w, final)] if trusted_only else final
    sig_f = _rule_signals(w["family"], params, fin_cons)
    flips = hr.flip_causes(hr.recorded_flips(rec_sig, sig_f), rows)
    fwd = hr.compare_consumed(rows, final)
    anchor = hr.anchor_for(None, vint, vendor=VENDOR, file=FILE,
                           judged_on=adm, run_on=final[-1][0])
    change = hr.history_change(anchor, fp.csv_body_lines(csv_text(final)))
    rd = hr.reading(holder="SIM", instrument="SIM", admitted_on=adm,
                    anchor=anchor, change=change, flips=flips, forward=fwd,
                    run_on=final[-1][0])
    return {"reading": rd, "rows": rows, "final": final, "a0": a0_hit,
            "flips": flips, "fwd": fwd, "change": change,
            "anchor_view": view(w, 0, rounded)}


def truth(w: dict, rnd_run: dict) -> dict:
    """Forward and history truth, from the UNROUNDED run (module §0)."""
    with _as_shipped():
        raw = run_world(w, rounded=False)
    now = dict(raw["final"])
    diffs, bounds = [], []
    rnow = dict(rnd_run["final"])
    for r in raw["rows"]:
        d, pd_ = r["date"], r["prev_date"]
        if d in now and pd_ in now:
            diffs.append(abs(math.log(r["value"] / r["prev_value"])
                             - math.log(now[d] / now[pd_])))
        if d in rnow and pd_ in rnow:
            bounds.append(_TRUE_BOUND(
                (rnow[d], rnow[pd_], rnow[d], rnow[pd_]), w["dp"]))
    bound = sorted(bounds)[len(bounds) // 2] if bounds else 0.0
    worst = max(diffs) if diffs else 0.0
    flipped = bool(raw["flips"])
    material = flipped or worst > 2.0 * bound
    below = (not material) and worst > 1e-12
    anchor_v = dict(rnd_run["anchor_view"])
    final_v = dict(rnd_run["final"])
    hist_changed = any(final_v.get(d) != v for d, v in anchor_v.items())
    return {"material": material, "below": below, "hist": hist_changed,
            "worst": worst, "bound": bound}


# ----------------------------------------------------------------- one seed

def run_seed(seed: int, per_kind: int) -> dict:
    rnd = random.Random(seed)
    tally = {k: {"n": 0} for k in KINDS}
    agg = {"mat": 0, "imm": 0, "below": 0, "a3_tp": 0, "a3_fp": 0, "a0_tp": 0,
           "a1_fp": 0, "a2_tp": 0, "hist_n": 0, "hist_hit": 0, "nohist_n": 0,
           "nohist_fp": 0, "w6_div": 0, "w6_incomplete": 0, "w6_restated": 0,
           "w4_div": 0, "w4_restated": 0}
    for kind in KINDS:
        for _ in range(per_kind):
            w = make_world(rnd, kind)
            run = run_world(w, rounded=True)
            t = truth(w, run)
            rd = run["reading"]
            div = rd["verdict"] == hr.DIVERGED
            restated = bool(run["change"] and run["change"]["kind"] in
                            ("BACK_ADJUSTED", "CORRECTED", "RESPANNED"))
            tally[kind]["n"] += 1
            tally[kind][rd["verdict"]] = tally[kind].get(rd["verdict"], 0) + 1
            if t["below"]:
                agg["below"] += 1
            elif t["material"]:
                agg["mat"] += 1
                agg["a3_tp"] += div
                agg["a0_tp"] += run["a0"]
                agg["a2_tp"] += bool(run["flips"])
            else:
                agg["imm"] += 1
                agg["a3_fp"] += div
                agg["a1_fp"] += restated
            if t["hist"]:
                agg["hist_n"] += 1
                agg["hist_hit"] += restated
            else:
                agg["nohist_n"] += 1
                agg["nohist_fp"] += restated
            causes = rd["forward"]["causes"]
            if kind == "W6_partial" and div:
                agg["w6_div"] += 1
                agg["w6_incomplete"] += bool(causes.get(hr.INCOMPLETE))
                agg["w6_restated"] += bool(causes.get(hr.RESTATED))
            if kind == "W4_fwd_correction" and div:
                agg["w4_div"] += 1
                agg["w4_restated"] += bool(causes.get(hr.RESTATED))
    r = lambda a, b: (a / b) if b else None                         # noqa: E731
    rates = {"a3_tpr": r(agg["a3_tp"], agg["mat"]), "a3_fpr": r(agg["a3_fp"], agg["imm"]),
             "a0_tpr": r(agg["a0_tp"], agg["mat"]), "a2_tpr": r(agg["a2_tp"], agg["mat"]),
             "a1_fpr": r(agg["a1_fp"], agg["imm"]),
             "hist_tpr": r(agg["hist_hit"], agg["hist_n"]),
             "hist_fpr": r(agg["nohist_fp"], agg["nohist_n"]),
             "w6_incomplete_share": r(agg["w6_incomplete"], agg["w6_div"]),
             "w6_restated_count": agg["w6_restated"],
             "w4_restated_share": r(agg["w4_restated"], agg["w4_div"])}
    return {"seed": seed, "per_kind": per_kind, "counts": agg, "rates": rates,
            "by_kind": tally}


def invariants(res: dict) -> dict:
    x = res["rates"]
    ok = lambda v, cond: v is not None and cond(v)                   # noqa: E731
    return {
        "I1": ok(x["a3_tpr"], lambda v: v >= 0.95) and ok(x["a3_fpr"], lambda v: v <= 0.01),
        "I2": ok(x["hist_tpr"], lambda v: v == 1.0) and ok(x["hist_fpr"], lambda v: v == 0.0),
        "I3": ok(x["a0_tpr"], lambda v: x["a3_tpr"] is not None and x["a3_tpr"] - v >= 0.10),
        "I4": (ok(x["w6_incomplete_share"], lambda v: v >= 0.95)
               and x["w6_restated_count"] == 0
               and ok(x["w4_restated_share"], lambda v: v >= 0.95)),
    }


# ----------------------------------------------------------------- the plants

@contextlib.contextmanager
def patched(name: str):
    saved = {}

    def put(attr, val):
        saved[attr] = getattr(hr, attr)
        setattr(hr, attr, val)
    if name == "P1_zero_tolerance":
        put("return_tolerance", lambda values, dp: 0.0)
    elif name == "P2_levels":
        orig = hr.compare_consumed

        def levels(rows, series):
            out = orig(rows, series)
            now = dict(series)
            for r in rows:
                if r["date"] in now and abs(now[r["date"]] / r["value"] - 1) > 1e-9:
                    out["differs"].append({"date": r["date"], "diff": 1.0,
                                           "cause": hr.RESTATED})
            return out
        put("compare_consumed", levels)
    elif name == "P3_newest_anchor":
        orig = hr.anchor_for

        def newest(pass_row, vintages, **kw):
            a = orig(pass_row, vintages, **kw)
            if a and vintages:
                a = dict(a, record=vintages[-1], digest=vintages[-1]["digest"])
            return a
        put("anchor_for", newest)
    elif name == "P4_trust_unrecorded":
        orig = hr.new_consumed_rows
        put("new_consumed_rows", lambda key, series, **kw:
            orig(key, series, **dict(kw, trusted=None)))
    elif name == "P5_window_only":
        origf = hr.recorded_flips
        put("recorded_flips", lambda prior, signals, dates=None:
            origf(prior, signals, sorted(prior)[-T0_WINDOW:]))
        put("compare_consumed", lambda rows, series:
            {"compared": 0, "reproduced": 0, "differs": [], "vanished": [],
             "decimals": None})
    try:
        yield
    finally:
        for k, v in saved.items():
            setattr(hr, k, v)


PLANT_TARGET = {"P1_zero_tolerance": "I1", "P2_levels": "I1",
                "P3_newest_anchor": "I2", "P4_trust_unrecorded": "I4",
                "P5_window_only": "I1"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="16,480")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--worlds", type=int, default=40)
    ap.add_argument("--plant-worlds", type=int, default=20)
    ap.add_argument("--run-day", default=None,
                    help="the fresh seed's day (YYYY-MM-DD); required with --fresh")
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-plants", action="store_true")
    a = ap.parse_args(argv)
    seeds = [int(s) for s in a.seeds.split(",") if s]
    if a.fresh:
        if not a.run_day:
            ap.error("--fresh needs --run-day (no clock in a gate)")
        seeds.append(int(a.run_day.replace("-", "")))
    out = {"gate": "mc_f16_holder_restatement", "prereg": "research/R-F16-holder-restatement.md §0",
           "seeds": {}, "plants": {}, "determinism": None}
    green = True
    for s in seeds:
        res = run_seed(s, a.worlds)
        inv = invariants(res)
        res["invariants"] = inv
        out["seeds"][str(s)] = res
        green = green and all(inv.values())
        print(f"seed {s}: {json.dumps(res['rates'])}  {inv}")
    again = run_seed(seeds[0], a.worlds)
    out["determinism"] = (again["counts"] == out["seeds"][str(seeds[0])]["counts"])
    green = green and out["determinism"]
    if not a.no_plants:
        for p, target in PLANT_TARGET.items():
            with patched(p):
                res = run_seed(seeds[0], a.plant_worlds)
            inv = invariants(res)
            red = not inv[target]
            out["plants"][p] = {"target": target, "red": red, "rates": res["rates"]}
            green = green and red
            print(f"plant {p}: target {target} {'RED' if red else 'NOT RED'}")
    plants_run = len(out["plants"])
    out["verdict"] = (("GREEN" if green else "RED") +
                      f" — {len(seeds)} seed(s), {plants_run} plant(s) run")
    print(out["verdict"])
    text = json.dumps(out, indent=2, sort_keys=True)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
