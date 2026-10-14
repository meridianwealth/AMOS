"""F70 `DATA-GAP-OPEN-ITEMS` — the planted-world gate for the two data acts.

Part S (CL-213): the split adjustment (`series/split_adjust.py`) and its
data-layer read (`data_vendors/market_data._split_adjusted`).
Part P (CL-212): the pre-sample block (`series/presample.py`) — that it never
touches the series the loop reads, and that its boundary is fixed by date.

WORLDS. A fat-tailed log random walk (Student t, 4 df, scaled to per-bar sd
0.005 / 0.01 / 0.02 / 0.04), 1,500 bars, seeded per world from the gate seed
and the world's index (never `hash()`). A split of ratio r is planted at bar
e in one of two STATES: RAW (every bar before e multiplied by r — the vendor
did not adjust) or ADJUSTED (no jump — the vendor already did). The record's
date is drifted 0..3 bars from e (stamp drift, the ruled window), or 5 bars
(outside it). A MASKED world adds a real +-30% move on the event bar.

INVARIANTS
  S1 a raw split standing well above the noise (z >= 2 NOISE_K), its record
     within the ruled +-3 bars: every APPLICATION equals the clean walk
     (max |log diff| < 1e-6), and every refusal is one of the rule's stated
     reasons — the ruled match, the residual line, the noise floor
     (fail-closed; the rate is reported).
  S2 an ALREADY-ADJUSTED series is never touched, at any ratio and noise
     (the reason conditions 2 and 3 exist; the ruled match alone is measured
     and reported beside it).
  S3 a record 5 bars off is never applied (the ruled window).
  S4 where the noise rule alone decides (daily, or a factor too small for
     the witness), a raw split DEEP under the noise line (nominal z under a
     quarter of NOISE_K: two deviations, which no data separate from noise)
     is never applied at a guess; the series comes back unchanged. (The rule
     reads an ESTIMATED sd, so near the line a split may be applied — S1
     holds every application exact.)
  S6 with the vendor's ADJUSTED daily series as witness (a 2% dividend
     planted inside its window half the time), every intraday raw split of
     |log factor| >= WITNESS_MIN_LOG on the right day that the ruled match
     finds, and that stands >= WITNESS_PLACE_K deviations of the event bar's
     noise, is applied exactly (below that it is refused: placement would be
     a guess).
  S5 the data layer: no record file -> the raw series, a corrupt record file
     -> the raw series and no exception, a confirmed record -> adjusted; and
     a .US DAILY series (the vendor's adjusted close) is never touched.
  S7 THE WINDOW (CL-243). Intraday worlds read as of n = 1..6 sessions at or
     after the event, the witness lagging L = 0, 1, 2 sessions, in three
     variants - clean; a STALE pre-split last bar on the event day (VWDRY.US
     2021-05-07); the post-split price printed EARLY on the previous
     session's last bar (SMERY.US 2026-06-22). (a) an adjusted world is never
     applied or changed, and is held only while the primary witness cannot
     read (fewer than WITNESS_GAP + 3 witnessed sessions after it); (b) a raw
     world the full series applies never serves the raw jump - applied
     exactly at the full series' bar, or held with the series cut at or
     before it; (c) it never reads ALREADY_ADJUSTED. How often a raw world
     is applied from the first session with the witness current is REPORTED
     (s7d_*), not barred: design C barred it and failed it, and design D
     answers it by holding (`artifacts/cl243_2026-10-14/
     preregistration_prod18.md` sections 2-3).
  P1 the pre-sample store never writes the loop's series file, and a block
     never overlaps the series it precedes (its last bar < the boundary).
  P2 the boundary is the date the loop's series began on when the block was
     fetched, recorded on the block; a later re-read keeps it.
  D  two runs on one seed print one digest.

PLANTS (each must turn its own invariant RED):
  --plant ruled_only       conditions 2 and 3 removed           -> S2
  --plant wide_window      the match window widened to 10 bars  -> S3
  --plant guess_small      the noise line removed (k = 0)        -> S4
  --plant raise_on_corrupt the data layer re-raises              -> S5
  --plant overlap_block    the block's end not cut at the boundary -> P1
  --plant raw_witness      the witness built from the raw series    -> S6
  --plant no_hold          the CL-243 hold disabled                  -> S7
  --plant seam_never       NOT a red plant - a LIVENESS probe. With the
                           seam reading never admitted S7 stays GREEN by
                           design (the hold covers the window, nothing is
                           served raw); what falls is liveness: s7d_not_
                           applied_at_lag0 rose from 1 to 268 of 1,386 on
                           seed 20261013. Pre-registered as red for a design
                           whose S7 barred liveness; recorded, not re-aimed.
  --plant last_bar_seam    the seam read from each day's LAST bar, one
                           day enough (the refuted first form)       -> S7
  --plant cut_after        the hold's cut keeps the matched bar      -> S7

Usage: py -3.14 scripts/mc_f70_data_acts.py [--seed N] [--plant NAME] [--out DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import shutil
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.series import seam_repair as sr          # noqa: E402
from adaptive_apex.series import split_adjust as sa          # noqa: E402

R24 = {
    "red": [
        "--plant ruled_only: the ruled match without conditions 2 and 3 writes a false jump into an adjusted series (S2)",
        "--plant wide_window: a 10-bar match window applies a record 5 bars off (S3)",
        "--plant guess_small: the noise line removed applies sub-noise records at a guess (S4)",
        "--plant raise_on_corrupt: the data layer re-raising on a corrupt record file breaks S5",
        "--plant overlap_block: a pre-sample block not cut at its boundary overlaps the loop's series (P1)",
        "--plant raw_witness: a witness built from the unadjusted series reads every raw split as adjusted (S6)",
        "--plant no_hold: with the hold disabled a split the primary witness cannot read yet is served raw (S7)",
        "--plant last_bar_seam: a seam read from each day's last bar reads a stale pre-split print as already adjusted (S7)",
        "--plant cut_after: a cut that keeps the matched bar serves the raw jump while the record is held (S7)",
    ],
    "green": [
        "S1-S7, P1-P2, D: the shipped modules on the same planted worlds and the same temp cache",
    ],
    "same_path": ("each plant is the same world through the same production "
                  "function with one guard removed; the twin is the guard intact"),
    "seeds": {"fixed": [20261013, 71], "fresh": "the run day's ordinal"},
}

RATIOS = (1.02, 1.05, 1.1, 1.25, 1.5, 2.0, 3.0, 4.0, 10.0, 0.5)
SIGMAS = (0.005, 0.01, 0.02, 0.04)
N_BARS = 1500
REPS = 6
BARS_PER_DAY = 7
OPEN_MULT = 3.0
#: record offsets in bars (daily) / in whole sessions (intraday); >= 5 is OUTSIDE the ruled window
OFFSETS = {"daily": (0, 1, -2, 3, 5), "intraday": (0, 5)}


def _world(seed: int, k: int, sigma: float, shape: str = "daily"):
    """A fat-tailed log walk. `daily`: one bar a calendar day. `intraday`:
    BARS_PER_DAY bars a day, the session-opening bar at OPEN_MULT x sigma (the
    overnight move a real split lands on — the scenario the first design of
    this gate did not model and the real records exposed)."""
    rng = random.Random(seed * 1_000_003 + k + (500_000 if shape == "intraday" else 0))
    import datetime as dt
    d0 = dt.date(2000, 1, 1)
    lp, out, dates = math.log(100.0), [], []
    for i in range(N_BARS):
        # Student t(4) scaled to unit variance: t / sqrt(2)
        z = rng.gauss(0, 1) / math.sqrt(max(1e-12, sum(rng.gauss(0, 1) ** 2 for _ in range(4)) / 4))
        if shape == "intraday":
            day, h = divmod(i, BARS_PER_DAY)
            sd = sigma * (OPEN_MULT if h == 0 else 1.0)
            dates.append(f"{(d0 + dt.timedelta(days=day)).isoformat()} {13 + h:02d}:30")
        else:
            sd = sigma
            dates.append((d0 + dt.timedelta(days=i)).isoformat())
        lp += sd * z / math.sqrt(2.0)
        out.append(math.exp(lp))
    return dates, out


def _witness(dates, clean, e: int, div: bool) -> dict:
    """The vendor's ADJUSTED daily series for an intraday world: each day's
    last clean bar, with 5 bp of closing noise, and — when `div` — a 2%
    dividend adjustment on every day before a date four sessions before the
    event (inside the witness's before-window: the confounder)."""
    rng = random.Random(e * 7919 + int(div))
    last = {}
    for d, p in zip(dates, clean):
        last[d[:10]] = p
    ex = dates[max(0, e - 4 * BARS_PER_DAY)][:10]
    return {d: p * math.exp(rng.gauss(0, 0.0005)) * (0.98 if (div and d < ex) else 1.0)
            for d, p in last.items()}


def _clean_witness(dates, raw, clean, e, rep):
    return _witness(dates, clean, e, div=(rep % 2 == 1))


#: Plant hook: where the witness is built from (`--plant raw_witness`).
WITNESS_FROM = _clean_witness


def _record(dates, bar: int, ratio: float) -> sr.Record:
    return sr.Record("PLANT.US", dates[bar][:10], "2026-10-13", 1.0 / ratio,
                     "split", "planted", "E")


def part_s(seed: int) -> dict:
    rng = random.Random(seed)
    rows = []
    k = 0
    for shape in ("daily", "intraday"):
      for sigma in SIGMAS:
        for ratio in RATIOS:
            for rep in range(REPS):
                k += 1
                dates, clean = _world(seed, k, sigma, shape)
                if shape == "intraday":
                    e = BARS_PER_DAY * rng.randrange(300 // BARS_PER_DAY, (N_BARS - 300) // BARS_PER_DAY)
                    event_sd = sigma * OPEN_MULT
                else:
                    e = rng.randrange(300, N_BARS - 300)
                    event_sd = sigma
                raw = [p * ratio if i < e else p for i, p in enumerate(clean)]
                wit = _witness(dates, clean, e, div=(rep % 2 == 1)) if shape == "intraday" else None
                for state, px in (("RAW", raw), ("ADJ", clean)):
                    for off in OFFSETS[shape]:
                        bar = e + off * (BARS_PER_DAY if shape == "intraday" else 1)
                        rec = _record(dates, bar, ratio)
                        a = sa.adjust("PLANT.US", list(zip(dates, px)),
                                      [rec], witness=(WITNESS_FROM(dates, raw, clean, e, rep) if wit is not None else None))
                        v = a.readings[0].verdict
                        z = abs(math.log(ratio)) / event_sd   # nominal, the event bar's sd
                        exact = None
                        if state == "RAW" and v == sa.APPLIED:
                            exact = max(abs(math.log(p / c)) for (_, p), c in
                                        zip(a.series, clean)) < 1e-6
                        i = next(j for j, d in enumerate(dates) if d[:10] >= rec.effective_date)
                        bj, resid = sr.matched_index(px, i, rec.factor)
                        ruled = bj is not None and resid <= sr.MATCH_TOL
                        rows.append({"shape": shape, "sigma": sigma, "ratio": ratio,
                                     "state": state, "off": 5 if off >= 5 else off,
                                     "verdict": v, "exact": exact,
                                     "z_nominal": round(z, 2), "ruled": ruled,
                                     "changed": a.series != list(zip(dates, px))})
    # masked: a real +-30% move ON the event bar of a RAW world
    masked = []
    for j in range(40):
        k += 1
        dates, clean = _world(seed, k, 0.01)
        e = 700
        shock = 1.3 if j % 2 else 0.7
        base = [p * shock if i >= e else p for i, p in enumerate(clean)]
        raw = [p * 2.0 if i < e else p for i, p in enumerate(base)]
        a = sa.adjust("PLANT.US", list(zip(dates, raw)), [_record(dates, e, 2.0)])
        masked.append(a.readings[0].verdict)
    return {"rows": rows, "masked": masked}


def judge_s(res: dict) -> dict:
    rows = res["rows"]
    seen = [r for r in rows if r["state"] == "RAW" and r["off"] <= 3
            and r["z_nominal"] >= 2 * sa.NOISE_K]
    # S1: an application is never wrong, and a refusal of a seen raw split
    # is only ever the ruled match's or the residual line's stated reason.
    s1 = (len(seen) > 0
          and all(r["exact"] for r in seen if r["verdict"] == sa.APPLIED)
          and all(r["verdict"] in (sa.APPLIED, sa.NOT_THE_RATIO, sa.DISAGREES,
                                   sa.UNDISCRIMINATED)
                  for r in seen))
    adj = [r for r in rows if r["state"] == "ADJ"]
    s2 = all(not r["changed"] for r in adj)
    off5 = [r for r in rows if r["off"] == 5]
    s3 = all(r["verdict"] != sa.APPLIED for r in off5)
    # S4: where the NOISE RULE alone decides (daily, or a factor too small
    # for the witness), a raw split under the noise line is never applied.
    small = [r for r in rows if r["state"] == "RAW" and r["off"] <= 3
             and r["z_nominal"] < 0.25 * sa.NOISE_K
             and (r.get("shape") != "intraday"
                  or abs(math.log(r["ratio"])) < sa.WITNESS_MIN_LOG)]
    s4 = len(small) > 0 and all(r["verdict"] != sa.APPLIED and not r["changed"]
                                for r in small)
    ruled_false = sum(1 for r in adj if r["ruled"] and r["off"] <= 3)
    wit = [r for r in rows if r.get("shape") == "intraday" and r["state"] == "RAW"
           and r["off"] == 0 and abs(math.log(r["ratio"])) >= sa.WITNESS_MIN_LOG
           and r["ruled"] and r["z_nominal"] >= sa.WITNESS_PLACE_K]
    s6 = len(wit) > 0 and all(r["verdict"] == sa.APPLIED and r["exact"] for r in wit)
    return {"S1": s1, "S2": s2, "S3": s3, "S4": s4, "S6": s6,
            "_counts": {"raw_seen": len(seen),
                        "raw_seen_applied": sum(r["verdict"] == sa.APPLIED for r in seen),
                        "adj_worlds": len(adj),
                        "adj_touched": sum(r["changed"] for r in adj),
                        "ruled_only_would_touch_adj": ruled_false,
                        "off5_applied": sum(r["verdict"] == sa.APPLIED for r in off5),
                        "small_raw": len(small), "witness_raw": len(wit),
                        "witness_raw_applied": sum(r["verdict"] == sa.APPLIED for r in wit),
                        "masked_verdicts": {v: res["masked"].count(v)
                                            for v in sorted(set(res["masked"]))}}}


#: S7's ratios: the witness path only (|log factor| >= WITNESS_MIN_LOG). R1 -
#: derived from the real census: the windowed real records sit at ratios
#: 0.5, 0.8889, 1.128..1.327, 2, 3, 4, 5, 6, 6.665 and 10.
S7_RATIOS = (0.5, 1.128, 1.25, 2.0, 5.0, 10.0)
S7_DAYS = (1, 2, 3, 4, 5, 6)
S7_LAGS = (0, 1, 2)
S7_VARIANTS = ("clean", "stale", "early")


def part_s7(seed: int) -> dict:
    """CL-243's window: each world read as of n sessions at or after the
    event with the witness lagging L sessions, in three variants - `clean`;
    `stale`, the event day's LAST bar carrying the day before's price
    (VWDRY.US 2021-05-07 19:30); `early`, the post-split price printed on
    the previous session's last bar (SMERY.US 2026-06-22 20:00)."""
    rng = random.Random(seed ^ 0x5EA3)
    rows = []
    k = 900_000
    for sigma in SIGMAS:
        for ratio in S7_RATIOS:
            for rep in range(REPS):
                k += 1
                dates, clean = _world(seed, k, sigma, "intraday")
                e = BARS_PER_DAY * rng.randrange(300 // BARS_PER_DAY,
                                                 (N_BARS - 300) // BARS_PER_DAY)
                wit = WITNESS_FROM(dates, [p * ratio if i < e else p
                                           for i, p in enumerate(clean)],
                                   clean, e, rep)
                rec = _record(dates, e, ratio)
                days = sorted({d[:10] for d in dates})
                d0 = days.index(dates[e][:10])
                for variant in S7_VARIANTS:
                    for state in ("RAW", "ADJ"):
                        # RAW: every bar before the jump at the pre-split
                        # level; `early` moves the jump one bar sooner (the
                        # previous session's last bar already post-split).
                        jump = e - 1 if variant == "early" else e
                        px = ([p * ratio if i < jump else p
                               for i, p in enumerate(clean)]
                              if state == "RAW" else list(clean))
                        stale_at = None
                        if variant == "stale":
                            stale_at = e + BARS_PER_DAY - 1
                            px[stale_at] = px[e - 1]
                        ref = sa.adjust("PLANT.US", list(zip(dates, px)), [rec],
                                        witness=wit).readings[0]
                        for n in S7_DAYS:
                            cut = e + n * BARS_PER_DAY
                            dd, pp = dates[:cut], px[:cut]
                            for lag in S7_LAGS:
                                wend = days[d0 + n - 1 - lag] if n - 1 - lag >= 0 \
                                    else days[d0 - 1]
                                w = {d: v for d, v in wit.items() if d <= wend}
                                a = sa.adjust("PLANT.US", list(zip(dd, pp)), [rec],
                                              witness=w)
                                r = a.readings[0]
                                served = [v for _, v in a.series]
                                kept = len(served)
                                exact = None
                                if state == "RAW" and r.verdict == sa.APPLIED:
                                    # the stale bar is the vendor's bad print
                                    # and stays one; every other bar is exact
                                    exact = max(abs(math.log(q / c)) for j, (q, c)
                                                in enumerate(zip(served, clean))
                                                if j != stale_at) < 1e-6
                                rows.append({
                                    "sigma": sigma, "ratio": ratio, "state": state,
                                    "variant": variant, "n": n, "lag": lag,
                                    "verdict": r.verdict, "by": r.by, "bar": r.bar,
                                    "ref": ref.verdict, "ref_bar": ref.bar,
                                    "exact": exact, "kept": kept, "len": len(pp),
                                    "ref_index": (dates.index(ref.bar)
                                                  if ref.bar else None),
                                    "values_changed": served != pp[:kept]})
    return {"rows": rows}


def judge_s7(res: dict) -> dict:
    rows = res["rows"]
    adj = [r for r in rows if r["state"] == "ADJ"]
    need = sa.WITNESS_GAP + 3
    a_ok = (len(adj) > 0
            and all(r["verdict"] != sa.APPLIED and not r["values_changed"] for r in adj)
            and not any(r["verdict"] == sa.PENDING and r["n"] - r["lag"] >= need
                        for r in adj))
    seen = [r for r in rows if r["state"] == "RAW" and r["ref"] == sa.APPLIED]

    def safe(r):
        if r["verdict"] == sa.APPLIED:
            return r["bar"] == r["ref_bar"] and r["exact"] is True
        if r["verdict"] == sa.PENDING:
            return r["kept"] <= r["ref_index"]
        return False
    jumps = [r for r in seen if not safe(r)]
    b_ok = len(seen) > 0 and not jumps
    wrong_adj = [r for r in seen if r["verdict"] == sa.ALREADY_ADJUSTED]
    live = [r for r in seen if r["lag"] == 0 and r["variant"] in ("clean", "early")]
    late = [r for r in live if r["verdict"] != sa.APPLIED]
    return {"S7": bool(a_ok and b_ok and not wrong_adj),
            "_counts": {
                "s7_rows": len(rows),
                "s7a_adj_rows": len(adj),
                "s7a_adj_applied_or_changed": sum(
                    r["verdict"] == sa.APPLIED or r["values_changed"] for r in adj),
                "s7a_adj_held": sum(r["verdict"] == sa.PENDING for r in adj),
                "s7a_adj_held_once_primary_reads": sum(
                    r["verdict"] == sa.PENDING and r["n"] - r["lag"] >= need
                    for r in adj),
                "s7b_raw_ref_applied_rows": len(seen),
                "s7b_raw_jump_served": len(jumps),
                "s7c_raw_read_already_adjusted": len(wrong_adj),
                "s7d_live_rows": len(live),
                "s7d_not_applied_at_lag0": len(late),
                "s7_raw_held": sum(r["verdict"] == sa.PENDING for r in seen),
                "s7_applied_by": {b: sum(1 for r in seen if r["verdict"] == sa.APPLIED
                                         and r["by"] == b)
                                  for b in sorted({r["by"] for r in seen})}}}


def part_s5() -> bool:
    """The data layer, on a temp cache: absent, corrupt, confirmed."""
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.data_vendors import split_records as srec
    import pathlib
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="f70_s5_"))
    old_cache, old_dir = md.CACHE, srec.SPLITS_DIR
    try:
        md.CACHE, srec.SPLITS_DIR = tmp, tmp / "splits"
        dates, clean = _world(5, 5, 0.01)
        raw = [p * 4.0 if i < 800 else p for i, p in enumerate(clean)]
        series = list(zip(dates, raw))
        sym = "PLANT.LSE"            # a non-US daily close: the noise path
        ok_absent = md._split_adjusted(sym, series) == series
        srec.SPLITS_DIR.mkdir(parents=True, exist_ok=True)
        srec.path_for(sym).write_text("date,split\nnot-a-date,x/y\n", encoding="utf-8")
        try:
            ok_corrupt = md._split_adjusted(sym, series) == series
        except Exception:
            ok_corrupt = False
        rec_text = f"date,split\n{dates[800]},4.000000/1.000000"
        md._publish(srec.path_for(sym), rec_text, {"fetched_on": "2026-10-13"})
        got = md._split_adjusted(sym, series)
        ok_conf = max(abs(math.log(p / c)) for (_, p), c in zip(got, clean)) < 1e-6
        # a .US DAILY series is the vendor's adjusted close: never touched,
        # even with a record its data would confirm
        md._publish(srec.path_for("PLANT.US"), rec_text, {"fetched_on": "2026-10-13"})
        ok_us_daily = md._split_adjusted("PLANT.US", series) == series
        return ok_absent and ok_corrupt and ok_conf and ok_us_daily
    finally:
        md.CACHE, srec.SPLITS_DIR = old_cache, old_dir
        shutil.rmtree(tmp, ignore_errors=True)


def part_p() -> dict:
    """The pre-sample store on a temp cache: never the loop's file, never an
    overlap, the boundary fixed by date on the block."""
    try:
        from adaptive_apex.series import presample as ps
    except ImportError:
        return {"P1": False, "P2": False, "_why": "series/presample.py absent"}
    import pathlib
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="f70_p_"))
    try:
        loop_file = tmp / "PLANT_US_daily.csv"
        loop_file.write_text("date,value\n2000-01-03,1.0\n2000-01-04,1.1\n", encoding="utf-8")
        before = loop_file.read_bytes()
        vendor = [{"date": f"199{y}-0{m}-1{d}", "adjusted_close": 1.0 + y / 10, "close": 2.0}
                  for y in range(0, 10) for m in range(1, 10) for d in range(0, 3)]
        vendor += [{"date": "2000-01-03", "adjusted_close": 1.0, "close": 2.0},
                   {"date": "2000-01-04", "adjusted_close": 1.1, "close": 2.0}]
        blk = ps.fetch_block("PLANT.US", boundary="2000-01-03", fetched_on="2026-10-13",
                             cache=tmp, fetch=lambda s, a, b: vendor)
        p1 = (loop_file.read_bytes() == before and blk.last < "2000-01-03"
              and all(d < "2000-01-03" for d, _ in blk.series))
        again = ps.read_block("PLANT.US", cache=tmp)
        p2 = again is not None and again.boundary == "2000-01-03" and again.series == blk.series
        return {"P1": p1, "P2": p2, "_bars": len(blk.series)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run(seed: int) -> dict:
    s = part_s(seed)
    ok = judge_s(s)
    counts = ok.pop("_counts")
    s7 = part_s7(seed)
    ok7 = judge_s7(s7)
    counts.update(ok7.pop("_counts"))
    ok.update(ok7)
    ok["S5"] = part_s5()
    p = part_p()
    ok["P1"], ok["P2"] = p["P1"], p["P2"]
    digest = hashlib.sha256(
        json.dumps([s, s7], sort_keys=True).encode()).hexdigest()[:16]
    return {"ok": ok, "counts": counts, "presample": p, "digest": digest}


def _apply_plant(name: str) -> None:
    if name == "ruled_only":
        def ruled(px, dates, rec, witness=None):
            ratio = 1.0 / rec.factor
            i = next((k for k, d in enumerate(dates) if d[:10] >= rec.effective_date), None)
            if not i:
                return sa.RecordReading(rec.effective_date, ratio, sa.OUTSIDE, None, None, None), None
            bj, resid = sr.matched_index(px, i, rec.factor)
            if bj is None or resid > sr.MATCH_TOL:
                return sa.RecordReading(rec.effective_date, ratio, sa.DISAGREES, None, resid, None), None
            return sa.RecordReading(rec.effective_date, ratio, sa.APPLIED, dates[bj], resid, None), bj
        sa.read_record = ruled
    elif name == "wide_window":
        sr.MATCH_WIN = 10
    elif name == "guess_small":
        sa.NOISE_K = 0.0
    elif name == "raise_on_corrupt":
        from adaptive_apex.data_vendors import market_data as md
        from adaptive_apex.data_vendors import split_records as srec
        from adaptive_apex.series.split_adjust import adjust

        def raising(symbol, series):
            st, recs = srec.records_for(symbol)
            return adjust(symbol, series, recs).series if recs else series
        md._split_adjusted = raising
    elif name == "raw_witness":
        global WITNESS_FROM
        WITNESS_FROM = lambda dates, raw, clean, e, rep: _witness(dates, raw, e, div=False)
    elif name == "no_hold":
        sa._primary_waits = lambda dates, px, witness, effective_date: False
    elif name == "seam_never":
        sa.SEAM_MIN_BARS = 10 ** 6
    elif name == "last_bar_seam":
        def last_bar(dates, px, witness, seam):
            last = {}
            for d, q in zip(dates, px):
                last[d[:10]] = q
            day = dates[seam][:10]
            days = sorted(x for x in last if (witness.get(x) or 0) > 0 and last[x] > 0)
            b = [x for x in days if x < day][-sa.WITNESS_DAYS:]
            a = [x for x in days if x >= day][:sa.WITNESS_DAYS]
            if not b or not a:
                return None
            med = lambda xs: sorted(xs)[len(xs) // 2]
            return (med([math.log(last[x] / witness[x]) for x in a])
                    - med([math.log(last[x] / witness[x]) for x in b]),
                    sa.SEAM_MIN_BARS, sa.SEAM_MIN_BARS)
        sa.witness_shift_at_seam = last_bar
    elif name == "cut_after":
        real_adjust = sa.adjust

        def adjust_keeping_bar(symbol, dated, records, witness=None):
            out = real_adjust(symbol, dated, records, witness)
            held = [r for r in out.readings if r.verdict == sa.PENDING]
            if held:
                dates = [d for d, _ in dated]
                cut = min(dates.index(r.bar) for r in held) + 1
                out.series = [(d, float(v)) for d, v in dated][:cut]
            return out
        sa.adjust = adjust_keeping_bar
    elif name == "overlap_block":
        from adaptive_apex.series import presample as ps
        ps.CUT_AT_BOUNDARY = False
    else:
        raise SystemExit(f"unknown plant {name!r}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--plant", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.plant:
        _apply_plant(a.plant)
    res = run(a.seed)
    ok = res["ok"]
    verdict = "GREEN" if all(ok.values()) else "RED"
    print(f"VERDICT {verdict} ({sum(ok.values())} of {len(ok)} invariants; "
          f"seed {a.seed}; plant {a.plant or 'none'}; digest {res['digest']})")
    print(f"  {ok}")
    print(f"  counts {res['counts']}")
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        tag = f"seed{a.seed}" + (f"_plant_{a.plant}" if a.plant else "")
        # through the record guard (CL-176/F66): a rerun never overwrites a
        # record that says something else
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"verdict": verdict, **res}, indent=1, sort_keys=True),
                     os.path.join(a.out, f"{tag}.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
