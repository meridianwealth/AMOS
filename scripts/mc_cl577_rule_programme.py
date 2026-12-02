"""CL-577 gate: the rule programme's bench, its register, its first admissions and CL-576's bound (F142).

Invariants, on the SHIPPED code:

  I1  CAUSAL: each admitted rule's position at a decision bar is unmoved when everything after it changes, on two
      real series each (`rule_bench.causal`), and a rule that reads the next bar is CAUGHT by the same check.
  I2  PUBLISHED FORM: the expiry calendar against dates read off independently (Good Friday 2019 and 2025 moved it);
      each rule against an independent reference on a planted series.
  I3  THE BENCH REFUSES: a leak, a copy of a book family, a daily turner and a one-trade-a-year rule, each measured
      through the bench itself and refused by its own door; and a clean planted reading passes.
  I4  SCOPE: each rule on its admitted cells only; seasonality off FX and on equity and crypto (CL-576).
  I5  THE REGISTER: a refused structure cannot return, a refusal without its evidence cannot stand, every admitted
      family reads ADMITTED there and every library admission is on its record, and an empty cell owes research.
      *(Dated note, 2026-12-02, F142 / CL-996, session A3; research/R-CL996-cl577-gate-register-drift.md:)* I5
      pinned two STATES of the live register, "1d fx owes RESEARCH" and "1h crypto is CLOSED", where it meant the
      RULE "an empty cell owes research". Wave 3 (111def18, 2026-11-18) admitted abnormal_fall_fx on fx 1d, so the
      ruled register read RED in every promotion from 2026-11-21. I5 now reads the rule on the live register (every
      cell is FULL, or CLOSED with its reason and what reopens it, or owes work) and proves it on a planted register
      with empty and short cells, so a ruled change to the register cannot red it and a broken `owed` still does
      (--plant noowe). CL-577's own admissions are still pinned: 1d equity reads FULL.

  THE WORLD (same note): I1 and I4 read the daily bars and the US listing record under data/cache. Where those are
  absent (a session's worktree carries no data/, ARCH-06 28.F) no check means anything: before this I1 read
  "checked 0" and I4 "no listing record", a RED that named the rule programme. The gate now names the absence and
  exits release_gates.HARNESS_ERROR_RC, which the release reader reads ERROR, still failing, never a pass.
  I6  ADMISSION (pre-registered): CL-254's family false pass at the admitted count, per (cell, theme), read from
      the bench's own book and median phi. The bar is the ruled 0.05 on its one-sided 95% upper bound.
  I7  THE PRE-REGISTRATION is the file its hash says.
  I8  DETERMINISM: two runs of I1 to I5 give one digest.

Plants (each must read RED):
  --plant leak      the causal check's changed future changes nothing, so a next-bar rule reads clean (I1)
  --plant holiday   the expiry ignores a holiday on the third Friday (I2)
  --plant nocost    the bench's cost door never refuses (I3)
  --plant wide      every programme family runs everywhere (I4)
  --plant fxback    seasonality returns to FX (I4)
  --plant reprop    a refused structure may be re-proposed (I5)
  --plant noowe     `owed` names no work for a short cell (I5; CL-996, 2026-12-02)
  --plant nodoor   the door's bar is a single look's one-sided 5% (I6)
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import family_scope as fs  # noqa: E402
from adaptive_apex.research import rule_bench as rb  # noqa: E402
from adaptive_apex.research import rule_library as rl  # noqa: E402
from adaptive_apex.research import rule_programme as rp  # noqa: E402

R24 = {
    "red": ["--plant leak: a next-bar rule read as clean breaks I1",
            "--plant holiday: an expiry ignoring Good Friday breaks I2",
            "--plant nocost: a cost door that never refuses breaks I3",
            "--plant wide: every family everywhere breaks I4",
            "--plant fxback: seasonality back on FX breaks I4",
            "--plant reprop: a refused structure re-proposed breaks I5",
            "--plant noowe: an owed list that forgets a short cell breaks I5 (CL-996)",
            "--plant nodoor: a single-look bar breaks CL-254's 0.05 (I6)"],
    "green": ["I1-I8 on the shipped rules, bench, scope, register and door, on the same series and seeds"],
    "same_path": "each plant swaps exactly one shipped function or number; everything else is shared",
    "seeds": {"fixed": [20261106, 577], "fresh": "the run day's ordinal"},
}
OUT = os.path.join(REPO, "artifacts", "rule_programme_2026-11-06")
SERIES = {"opex_week": ("SPY.US", "AAPL.US"), "nr7_close": ("SPY.US", "XOM.US"),
          "abnormal_drop": ("BTC-USD.CC", "ETH-USD.CC")}
#: Read off independently of the rule: the OCC's standard monthly dates, with Good Friday on the third Friday.
EXPIRIES = {(2019, 4): "2019-04-18", (2025, 4): "2025-04-17", (2024, 3): "2024-03-15",
            (2020, 4): "2020-04-17", (2026, 11): "2026-11-20", (2022, 4): "2022-04-14",
            (2026, 6): "2026-06-18"}


def _bars(sym, n=1500):
    import scripts.run_rule_bench as b
    return b.read_rows(sym, "1d")[-n:]


def i1_causal(plant):
    moved = checked = 0
    per = {}
    for fam, syms in SERIES.items():
        rule = rl.CANDIDATES[fam]
        for sym in syms:
            got = rb.causal(rule.fn, _bars(sym), {**rule.candidate, "symbol": sym, "interval": "1d"},
                            warmup=252, max_cuts=80)
            per[f"{fam}|{sym}"] = got
            moved += got["moved"]
            checked += got["checked"]

    def leak(s, i, p, pos):
        return 1 if i + 1 < len(s) and s[i + 1][1] < s[i][1] else 0
    real_future = rb._changed_future
    if plant == "leak":                     # the check's changed future no longer changes anything
        rb._changed_future = lambda s, cut: list(s)
    try:
        caught = rb.causal(leak, _bars("SPY.US", 700), {}, warmup=252, max_cuts=80)["moved"]
    finally:
        rb._changed_future = real_future
    return moved == 0 and checked > 0 and caught > 0, {"moved": moved, "checked": checked,
                                                       "leak_caught_at": caught, "per": per}


def _planted(n=500, seed=7):
    rng = random.Random(seed)
    px, out = 100.0, []
    start = dt.date(2015, 1, 1)
    for k in range(n):
        px *= math.exp(rng.gauss(0.0, 0.015))
        out.append(((start + dt.timedelta(days=k)).isoformat(), px))
    return out


def i2_published(plant):
    wrong = {}
    for (y, m), want in EXPIRIES.items():
        got = rl.expiry_of(y, m).isoformat()
        if plant == "holiday":
            first = dt.date(y, m, 1)
            got = (first + dt.timedelta(days=(4 - first.weekday()) % 7 + 14)).isoformat()
        if got != want:
            wrong[f"{y}-{m}"] = got
    s = _planted()
    # abnormal_drop against an independent reference
    fn, p = rl.r_abnormal_drop, {"n": 63, "k": 1.5, "hold": 3}
    bad = 0
    for i in range(70, len(s)):
        fire = False
        for j in (i, i - 1, i - 2):
            r = [math.log(s[t][1] / s[t - 1][1]) for t in range(j - 63, j)]
            mu = sum(r) / 63
            sd = (sum((x - mu) ** 2 for x in r) / 63) ** 0.5
            fire = fire or math.log(s[j][1] / s[j - 1][1]) < mu - 1.5 * sd
        bad += bool(fn(s, i, p, 0)) != fire
    # nr7_close against an independent reference, on a planted range
    table = {}
    rng = random.Random(11)
    for d, c in s:
        table[d] = rb_bar(c * (1 - 0.001), c * (1 + rng.uniform(0.001, 0.03)), c * (1 - rng.uniform(0.001, 0.03)))
    real = rl._range
    rl._range = lambda s_, i_, p_: table.get(s_[i_][0])
    try:
        nbad = 0
        for i in range(10, len(s)):
            spans = [table[s[j][0]].high - table[s[j][0]].low for j in range(i - 6, i + 1)]
            want = 1 if s[i][1] > s[i - 1][1] and spans[-1] < min(spans[:-1]) else 0
            nbad += rl.r_nr7_close(s, i, {"n": 7}, 0) != want
    finally:
        rl._range = real
    return not wrong and not bad and not nbad, {"expiry_wrong": wrong, "abnormal_mismatch": bad,
                                                "nr7_mismatch": nbad}


def rb_bar(o, h, l):
    from adaptive_apex.series.range_input import BarRange
    return BarRange(o, h, l)


def i3_bench(plant):
    s = _planted(2200, seed=3)

    def daily_turner(s_, i, p, pos):
        return 1 if i % 2 else 0

    def rare(s_, i, p, pos):
        return 1 if s_[i][0][5:7] == "01" else 0
    yrs = rb.years_of(s)

    def turner_reading():
        path = rb.positions(daily_turner, s, {})
        m = rb.mechanics(path, yrs)
        return m, rb.cost_sharpe(m.trades_per_year, 180.0, rb.annual_vol(s), m.exposure)
    m, cs = turner_reading()
    real_limit = rb.COST_SHARPE_LIMIT
    if plant == "nocost":                   # the door itself, not the reading
        rb.COST_SHARPE_LIMIT = float("inf")
    base = dict(family="x", causal_moved=0, causal_checked=10, median_trades_per_year=20.0,
                max_excess_phi=0.05, nearest="y", median_cost_sharpe=0.2, breadth_state="ok",
                breadth_delta=0.7, door_clears=True)
    states = {
        "clean": rb.verdict(rb.BenchReading(**base))[0],
        "leak": rb.verdict(rb.BenchReading(**{**base, "causal_moved": 3}))[0],
        "turner": rb.verdict(rb.BenchReading(**{**base, "median_trades_per_year": m.trades_per_year,
                                                "median_cost_sharpe": cs}))[0],
        "rare": rb.verdict(rb.BenchReading(**{**base, "median_trades_per_year": rb.mechanics(
            rb.positions(rare, s, {}), yrs).trades_per_year}))[0],
        "copy": rb.verdict(rb.BenchReading(**{**base, "max_excess_phi": rb.phi(
            rb.positions(rare, s, {}), rb.positions(rare, s, {}))}))[0],
        "no_breadth": rb.verdict(rb.BenchReading(**{**base, "breadth_delta": 0.1}))[0],
        "door": rb.verdict(rb.BenchReading(**{**base, "door_clears": False}))[0],
    }
    rb.COST_SHARPE_LIMIT = real_limit
    want = {"clean": rb.ADMIT, "leak": rb.REFUSE_CAUSAL, "turner": rb.REFUSE_COST, "rare": rb.REFUSE_THIN,
            "copy": rb.REFUSE_DUPLICATE, "no_breadth": rb.REFUSE_BREADTH, "door": rb.REFUSE_DOOR}
    return states == want, {"states": states, "turner_cost_sharpe": None if cs is None else round(cs, 2)}


CASES = {("opex_week", "SPY.US", "1d"): True, ("opex_week", "ISUS.LSE", "1d"): False,
         ("opex_week", "BTC-USD.CC", "1d"): False, ("opex_week", "SPY.US", "1h"): False,
         ("nr7_close", "SPY.US", "1d"): True, ("nr7_close", "BTC-USD.CC", "1d"): False,
         ("nr7_close", "EURUSD.FOREX", "1d"): False, ("nr7_close", "SPY.US", "1h"): False,
         ("nr7_close", "TCEHY.US", "1d"): False,
         ("abnormal_drop", "BTC-USD.CC", "1d"): True, ("abnormal_drop", "BTC-USD.CC", "4h"): False,
         ("abnormal_drop", "SPY.US", "1d"): False, ("abnormal_drop", "EURUSD.FOREX", "1d"): False,
         ("seasonality", "SPY.US", "1d"): True, ("seasonality", "BTC-USD.CC", "1d"): True,
         ("seasonality", "EURUSD.FOREX", "1d"): False, ("seasonality", "CHFZAR.FOREX", "1d"): False,
         ("seasonality", "SPY.US", "1h"): False}


def i4_scope(plant):
    ctx = fs.ScopeContext(root=REPO, pass_equities=(), aux={}, vix={})
    decide = ctx.decide
    if plant == "wide":
        def decide(f, s, iv, d):                       # noqa: E306
            return fs.Scope(True, "planted")
    got = {}
    saved = dict(fs.OUT_OF_CLASS)
    if plant == "fxback":
        fs.OUT_OF_CLASS.clear()
    try:
        for (f, s, iv), want in CASES.items():
            got[f"{f}|{s}|{iv}"] = (decide(f, s, iv, "2026-11-06").applies, want)
    finally:
        fs.OUT_OF_CLASS.update(saved)
    wrong = {k: v[0] for k, v in got.items() if v[0] != v[1]}
    params = ctx.decide("nr7_close", "SPY.US", "1d", "2026-11-06").params
    ok = not wrong and params == {"symbol": "SPY.US", "interval": "1d"}
    return ok, {"cases": len(got), "wrong": wrong, "params": params}


def i5_register(plant):
    prog = rp.load(REPO)
    states = {c.family: c.state for c in prog.candidates if c.family}
    named = all(states.get(f) == rp.ADMITTED for f in rl.ADMITTED)
    refused_reproposal = False
    doc = {"target_designed_per_cell": 2, "target_basis": "x", "candidates": [
        {"id": "A", "structure": "S", "state": "REFUSED", "dated": "2026-11-06", "markets": ["fx"],
         "intervals": ["1d"], "reason": "r", "evidence": "e", "reopen_when": "w"},
        {"id": "B", "structure": "S", "state": "OPEN", "dated": "2026-11-06", "markets": ["fx"],
         "intervals": ["1d"]}]}
    try:
        rp.programme_from(doc)
    except rp.ProgrammeMisuse:
        refused_reproposal = True
    if plant == "reprop":
        refused_reproposal = False
    unevidenced = False
    try:
        rp.programme_from({"target_designed_per_cell": 2, "target_basis": "x", "candidates": [
            {"id": "A", "structure": "S", "state": "REFUSED", "dated": "2026-11-06", "markets": ["fx"],
             "intervals": ["1d"]}]})
    except rp.ProgrammeMisuse:
        unevidenced = True
    owed = rp.owed
    if plant == "noowe":                    # the work list forgets every short cell
        owed = lambda prog_, holds=None: ()    # noqa: E731
    work = owed(prog)
    cells = {(c.interval, c.market): c.state for c in rp.coverage(prog)}
    # CL-996: the RULE on the live register, never a pinned state of it (a ruled wave moves the states)
    unaccounted = _unaccounted(prog, work)
    # ... and the rule PROVEN on a planted register, since the live one may hold no short cell to prove it on
    planted = rp.programme_from(_PLANTED_SHORT)
    planted_work = owed(planted)
    planted_unaccounted = _unaccounted(planted, planted_work)
    planted_research = any(o.act == "RESEARCH" and (o.interval, o.market) == ("1d", "fx") for o in planted_work)
    ok = (named and refused_reproposal and unevidenced and cells[("1d", "equity")] == rp.FULL
          and not unaccounted and not planted_unaccounted and planted_research)
    return ok, {"admitted_on_record": named, "reproposal_refused": refused_reproposal,
                "refusal_needs_evidence": unevidenced, "line": rp.summary_line(prog),
                "owed": [f"{o.act} {o.interval} {o.market}" for o in work],
                "unaccounted": unaccounted,
                "planted_owed": [f"{o.act} {o.interval} {o.market}" for o in planted_work],
                "planted_unaccounted": planted_unaccounted}


#: CL-996: a planted register with one admitted rule on 1d equity (target 2), so 1d equity is THIN and every other
#: cell EMPTY with no candidate: each must owe RESEARCH, 1d fx among them.
_PLANTED_SHORT = {"target_designed_per_cell": 2, "target_basis": "planted (CL-996)", "candidates": [
    {"id": "P1", "structure": "S1", "state": "ADMITTED", "dated": "2026-12-02", "markets": ["equity"],
     "intervals": ["1d"], "family": "planted_family", "evidence": "planted"}]}


def _unaccounted(prog, work):
    """Every cell that is neither FULL, nor CLOSED with its reason and what reopens it, nor owed work."""
    owed_at = {(o.interval, o.market) for o in work}
    out = []
    for c in rp.coverage(prog):
        if c.state == rp.FULL:
            continue
        if c.state == rp.CLOSED and c.closed_reason and c.reopen_when:
            continue
        if (c.interval, c.market) not in owed_at:
            out.append(f"{c.interval} {c.market}")
    return out


def absent_world():
    """CL-996: the cause, in words, when the gate's world is not on disk, else None. I1 and I4 read the daily bars
    and the US listing record under data/cache; a session's worktree carries neither (ARCH-06 28.F)."""
    missing = [s for syms in SERIES.values() for s in syms if not _bars(s, 300)]
    if missing:
        return f"no daily bars for {', '.join(sorted(set(missing)))} under data/cache"
    from adaptive_apex.series import range_input as ri
    if not ri._venues():
        return "no US listing record (data/cache/catalogue_us_listing.json)"
    return None


def _door_inputs():
    """(cell, theme, k_old, others, rho_new_old) from the bench's own records. k_new 1 on every cell and theme."""
    from adaptive_apex.research import shape_family_map as sfm
    rows = []
    for fam, market in (("opex_week", "equity"), ("nr7_close", "equity"), ("abnormal_drop", "crypto")):
        with open(os.path.join(OUT, "bench", f"{fam}__{market}__1d.json"), encoding="utf-8") as fh:
            rec = json.load(fh)
        theme = sfm.FAMILY_THEME[fam]
        book = [f for f in rec["book"] if f != fam]
        same = [f for f in book if sfm.FAMILY_THEME.get(f) == theme]
        phis = sorted(rec["median_phi"][f] for f in same if f in rec["median_phi"])
        median = phis[len(phis) // 2] if phis else 0.0
        rows.append({"family": fam, "cell": f"{market} 1d", "theme": theme, "k_old": len(same),
                     "others": len(book) - len(same), "rho_new_old": round(max(0.25, median), 3)})
    return rows


def i6_door(seed, plant, reps=rb.DOOR_REPS):
    import numpy as np
    out, ok = {}, True
    for row in _door_inputs():
        got = rb.family_false_pass(k_old=max(row["k_old"], 1), k_new=1, others=row["others"], rho_old=0.45,
                                   rho_new_old=row["rho_new_old"], rho_new_new=0.37, rho_other=0.20,
                                   seed=seed, reps=reps)
        if plant == "nodoor":
            L = rb.door_cholesky(max(row["k_old"], 1), 1, row["others"], 0.45, row["rho_new_old"], 0.37, 0.20)
            rng = np.random.default_rng([seed, 1])
            fw, _ = rb.door_run(L, max(row["k_old"], 1) + 1, 1.6449, None, rng, reps)
            got["clears"] = rb.upper95(fw, reps) <= rb.CL254_FWER_BAR
            got["nodoor_fwer"] = round(fw, 4)
        out[row["family"]] = {**row, **got}
        ok = ok and got["clears"]
    return ok, out


def i7_prereg():
    want = open(os.path.join(OUT, "prereg_sha1.txt"), encoding="utf-8").read().split()
    got = []
    for name in ("preregistration.md", "preregistration_wave2.md"):
        with open(os.path.join(OUT, name), "rb") as fh:
            got.append(hashlib.sha1(fh.read().replace(b"\r\n", b"\n")).hexdigest())
    return got == want, {"want": want, "got": got}


def run(seed, plant, door=True, reps=rb.DOOR_REPS):
    ok, res = {}, {}
    steps = {"I1": lambda: i1_causal(plant), "I2": lambda: i2_published(plant), "I3": lambda: i3_bench(plant),
             "I4": lambda: i4_scope(plant), "I5": lambda: i5_register(plant), "I7": i7_prereg}
    if door:
        steps["I6"] = lambda: i6_door(seed, plant, reps)
    for k, f in steps.items():
        ok[k], res[k] = f()
    return ok, res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", choices=["leak", "holiday", "nocost", "wide", "fxback", "reprop", "noowe", "nodoor"])
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    why = absent_world()                    # CL-996: no world, no verdict on the rule programme
    if why:
        from adaptive_apex.governance import release_gates as RG
        print(f"VERDICT ERROR: the gate's own world is absent, so no check ran: {why}")
        return RG.HARNESS_ERROR_RC
    ok, res = run(a.seed, a.plant, door=a.plant in (None, "nodoor"))
    blob = json.dumps({k: v for k, v in res.items() if k != "I6"}, sort_keys=True, default=str)
    if a.plant is None:
        ok2, res2 = run(a.seed, a.plant, door=False)
        ok["I8"] = blob == json.dumps({k: v for k, v in res2.items() if k != "I6"}, sort_keys=True, default=str)
    digest = hashlib.sha1(json.dumps(res, sort_keys=True, default=str).encode()).hexdigest()[:12]
    for k in sorted(ok):
        print(f"  {k}: {'OK' if ok[k] else 'FAIL'}  {json.dumps(res.get(k), default=str)[:300]}")
    verdict = "GREEN" if all(ok.values()) else "RED"
    print(f"VERDICT {verdict} ({sum(ok.values())} of {len(ok)}; plant={a.plant}; seed={a.seed}; digest {digest})")
    if a.write and a.plant is None:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps({"verdict": verdict, "ok": ok, "digest": digest, "result": res},
                                            indent=1, sort_keys=True, default=str),
                                 os.path.join(OUT, f"gate_seed{a.seed}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
