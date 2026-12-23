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
     *Dated repair, 2026-12-22 (§46.3; RULED by Hussain, ledger addendum
     1845, R-CL1114-1 and S4-B' "YES FOR 8"; session A7, F70; grounds
     research/R-F70-S4-S5-check-wording.md section 3, predicate
     scripts/mc_f70_s4s5_wording.py s4_judge "S4-B'"):* S4 reads S4-B'.
     Where the noise rule alone decides, a raw split deep under the noise
     line is never applied at a guess and the series comes back unchanged;
     where a WITNESS reading decides a factor that small, it is applied
     only EXACTLY (S1's standard). A series whose basis could carry a
     dividend of that size (W3) is a stated limit, reported, deciding
     nothing. The scope is unchanged.
  S6 with the vendor's ADJUSTED daily series as witness (a 2% dividend
     planted inside its window half the time), every intraday raw split of
     |log factor| >= WITNESS_MIN_LOG on the right day that the ruled match
     finds, and that stands >= WITNESS_PLACE_K deviations of the event bar's
     noise, is applied exactly (below that it is refused: placement would be
     a guess). Between 1x and 2x the multiple (S1's "well above the noise")
     a FAIL-CLOSED refusal with the series unchanged also passes - the code
     places on the estimated deviation, the scope is nominal (CL-274,
     2026-10-15); ALREADY_ADJUSTED is RED at every z.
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
  S8 THE PRINT FROM THE OTHER SIDE (F70 follow-up, 2026-10-15). The break
     test's thin first sessions (m of 7 bars kept, the last c the stale
     pre-split price), read as of n = 1..6 sessions, witness lag 0..2: (a) a
     raw world with a stale print, its record APPLIED at its own bar or the
     next session's first, its split at least WITNESS_PLACE_K of the nominal
     overnight noise, serves no false split-size step within two sessions of
     the seam - an application elsewhere is the bar placement's, reported (a
     pre-existing fault, HEAD identical), and inside the noise the deletion
     refuses, reported; (b) the twin - nothing stale (c = 0) - loses no bar
     to a deletion. An adjusted world loses a bar only where the READING has
     applied it, which HEAD does identically (a logged fault): reported, not
     a separate invariant. Reported:
     the real bars a deletion
     takes where the adjustment landed on the next session (either bar
     choice leaves one print wrong).
  S9 THE WITNESS NOT YET RESCALED (CL-261). The witness is the RAW daily
     close for u = 0, 1, 3, 99 sessions after the split, then the rescaled
     one: (a) a raw world the rescaled witness would apply, its split at
     least 2 x WITNESS_PLACE_K of the witness's daily deviations (S1's
     "well above the noise"), read while its
     witness carries the split and in its first WITNESS_GAP + 3 sessions, is
     applied exactly or held, never served raw; (b) an adjusted world is
     never applied or changed except by a hold's cut; (c) the twin (u = 0)
     is never refused. Reported: rows after the hold (a vendor lagging past
     it reads as on HEAD - the same data as a real move of the split's
     size), and rows whose split sits inside the witness's daily noise
     (indistinguishable from a market day - the stated limit, as on HEAD).
  P1 the pre-sample store never writes the loop's series file, and a block
     never overlaps the series it precedes (its last bar < the boundary).
  P2 the boundary is the date the loop's series began on when the block was
     fetched, recorded on the block; a later re-read keeps it.
  D  two runs on one seed print one digest.

PLANTS (each must turn its own invariant RED):
  --plant ruled_only       conditions 2 and 3 removed           -> S2
  --plant wide_window      the match window widened to 10 bars  -> S3
  --plant guess_small      the noise line removed (k = 0 and its
                           floor NOISE_MIN_LOG = 0; CL-1485)     -> S4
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
  --plant no_drop          no print from the other side deleted      -> S8
  --plant drop_unclosed    a deletion that needs no step back        -> S8
  --plant trust_witness    the witness's own split never checked     -> S9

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
import statistics
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.series import seam_repair as sr          # noqa: E402
from adaptive_apex.series import split_adjust as sa          # noqa: E402

# CL-1485 (F02, session A14, 2026-12-21): the invariants' SCOPES are read at
# the noise line the rule DECLARES, captured here before any plant runs. A
# plant changes the rule under test, never which rows an invariant judges:
# --plant guess_small set sa.NOISE_K = 0, and S4's scope (z < 0.25 * NOISE_K)
# then selected nothing, so S4 read RED by starvation, not by a guess applied.
# Unplanted, these equal sa.NOISE_K, and no healthy verdict or digest moves.
SCOPE_NOISE_K = sa.NOISE_K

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
        "--plant no_drop: with no deletion a print from the other side of an applied split serves two false split-size returns (S8)",
        "--plant drop_unclosed: a deletion that needs no step back takes bars from worlds with nothing stale (S8)",
        "--plant trust_witness: neither the witness's rescale check nor the step's young hold stands: a young raw split reads ALREADY_ADJUSTED (S9)",
    ],
    "green": [
        "S1-S9, P1-P2, D: the shipped modules on the same planted worlds and the same temp cache",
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
                                     "by": a.readings[0].by,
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
            and r["z_nominal"] >= 2 * SCOPE_NOISE_K]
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
    # S4 (S4-B', §46.3 repair under ledger addendum 1845): where the NOISE
    # RULE alone decides (daily, or a factor too small for the witness), a
    # raw split under the noise line is never applied and never changes the
    # series; where a WITNESS reading decided it, an application must be
    # exact (S1's standard) and a non-application leaves the series unchanged.
    small = [r for r in rows if r["state"] == "RAW" and r["off"] <= 3
             and r["z_nominal"] < 0.25 * SCOPE_NOISE_K
             and (r.get("shape") != "intraday"
                  or abs(math.log(r["ratio"])) < sa.WITNESS_MIN_LOG)]

    def s4_ok(r):
        if not (r.get("by") or "").startswith("witness"):
            return r["verdict"] != sa.APPLIED and not r["changed"]
        if r["verdict"] == sa.APPLIED:
            return r["exact"] is True
        return not r["changed"]
    s4 = len(small) > 0 and all(s4_ok(r) for r in small)
    ruled_false = sum(1 for r in adj if r["ruled"] and r["off"] <= 3)
    wit = [r for r in rows if r.get("shape") == "intraday" and r["state"] == "RAW"
           and r["off"] == 0 and abs(math.log(r["ratio"])) >= sa.WITNESS_MIN_LOG
           and r["ruled"] and r["z_nominal"] >= sa.WITNESS_PLACE_K]
    # CL-274 (2026-10-15): the code places on the ESTIMATED deviation, the
    # scope is NOMINAL; between 1x and 2x the multiple (S1's "well above the
    # noise") a fail-closed refusal with the series unchanged is correct, and
    # only ALREADY_ADJUSTED or an inexact application is RED there
    # (`artifacts/f70_close_2026-10-15/prereg_cl274.md`)
    def s6_ok(r):
        if r["verdict"] == sa.APPLIED:
            return bool(r["exact"])
        return (r["z_nominal"] < 2 * sa.WITNESS_PLACE_K and not r["changed"]
                and r["verdict"] in (sa.NOT_THE_RATIO, sa.UNDISCRIMINATED, sa.DISAGREES))
    s6 = len(wit) > 0 and all(s6_ok(r) for r in wit)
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
                                # compared BY DATE (2026-10-15): a print the
                                # adjustment deletes is absent, never shifted.
                                # Only the stale bar may be absent; every
                                # other bar up to the last served is present.
                                pos = {d: j for j, d in enumerate(dd)}
                                sj = [pos[d] for d, _ in a.series]
                                served = [v for _, v in a.series]
                                kept = (sj[-1] + 1) if sj else 0
                                gaps = sorted(set(range(kept)) - set(sj))
                                exact = None
                                if state == "RAW" and r.verdict == sa.APPLIED:
                                    # the stale bar is the vendor's bad print
                                    # (kept or deleted); every other bar is
                                    # exact and none other is missing
                                    exact = (gaps in ([], [stale_at]) and max(
                                        abs(math.log(q / clean[j]))
                                        for j, q in zip(sj, served)
                                        if j != stale_at) < 1e-6)
                                rows.append({
                                    "sigma": sigma, "ratio": ratio, "state": state,
                                    "variant": variant, "n": n, "lag": lag,
                                    "verdict": r.verdict, "by": r.by, "bar": r.bar,
                                    "ref": ref.verdict, "ref_bar": ref.bar,
                                    "exact": exact, "kept": kept, "len": len(pp),
                                    "ref_index": (dates.index(ref.bar)
                                                  if ref.bar else None),
                                    "values_changed": bool(gaps) or served != [
                                        pp[j] for j in sj]})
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


#: S8's first sessions: (m bars of the 7 kept, c of them stale at its end).
#: R1 - the break test's own grid (`artifacts/breaktest_provisionals_2026-10-14/
#: thresholds/seam_planted.py`, `MC`), unchanged, so S8 reads the cells it
#: counted; c = 0 rows are the twin (no stale print: nothing may be deleted).
S8_MC = ((1, 0), (2, 0), (2, 1), (3, 0), (3, 1), (3, 2), (4, 0), (4, 1), (4, 2),
         (4, 3), (7, 0), (7, 1), (7, 2), (7, 3))


def _split_size_steps(dates, served, clean_by_date, e: float, around: str) -> int:
    """Served one-bar returns within two sessions of `around` that are a
    split's size (within WITNESS_TOL of |e|) where the CLEAN walk between the
    same two dates is not - a false return the series carries."""
    days = sorted({d[:10] for d in dates if d[:10] >= around[:10]})[:2]
    n = 0
    for (d0, p0), (d1, p1) in zip(served, served[1:]):
        if d1[:10] not in days and d1 < around:
            continue
        if d1[:10] not in days:
            continue
        step = math.log(p1 / p0)
        true = math.log(clean_by_date[d1] / clean_by_date[d0])
        if (abs(abs(step) - abs(e)) <= sa.WITNESS_TOL * abs(e)
                and abs(step - true) > sa.WITNESS_TOL * abs(e)):
            n += 1
    return n


def part_s8(seed: int) -> dict:
    """THE PRINT FROM THE OTHER SIDE. The break test's thin-first-session
    worlds: the event session keeps m of its 7 bars, the last c of them the
    stale PRE-split price (VWDRY.US 2021-05-07 19:30), read as of n = 1..6
    sessions with the witness lagging L = 0..2. Measured per row: the served
    series' false split-size steps, and which bars were deleted."""
    rng = random.Random(seed ^ 0xB7EA)
    rows = []
    k = 700_000
    for sigma in SIGMAS:
        for ratio in S7_RATIOS:
            for rep in range(4):
                k += 1
                dates, clean = _world(seed, k, sigma, "intraday")
                e = BARS_PER_DAY * rng.randrange(300 // BARS_PER_DAY,
                                                 (N_BARS - 300) // BARS_PER_DAY)
                wit = _witness(dates, clean, e, div=(rep % 2 == 1))
                lo, hi = max(0, e - 600), e + 8 * BARS_PER_DAY
                D0, C0 = dates[lo:hi], clean[lo:hi]
                ee = e - lo
                rec = _record(D0, ee, ratio)
                le = math.log(rec.factor)
                for m, c in S8_MC:
                    keep = [i for i in range(len(D0))
                            if not (ee + m <= i < ee + BARS_PER_DAY)]
                    for state in ("RAW", "ADJ"):
                        px0 = [p * ratio if (state == "RAW" and i < ee) else p
                               for i, p in enumerate(C0)]
                        stale = set()
                        if c:
                            for j in range(ee + m - c, ee + m):
                                px0[j] = px0[ee - 1]
                                stale.add(D0[j])
                        dk = [D0[i] for i in keep]
                        pk = [px0[i] for i in keep]
                        cl = {D0[i]: C0[i] for i in keep}
                        days = sorted({d[:10] for d in dk})
                        d0 = days.index(D0[ee][:10])
                        # the two bars a stale first session places a split
                        # at: its own, or the next session's first
                        placed_at = (D0[ee], next(d for d in dk if d[:10] == days[d0 + 1]))
                        for n in S7_DAYS:
                            cut = max(i for i, d in enumerate(dk)
                                      if d[:10] <= days[d0 + n - 1]) + 1
                            for lag in S7_LAGS:
                                wend = days[d0 + n - 1 - lag] if n - 1 - lag >= 0 \
                                    else days[d0 - 1]
                                w = {d: v for d, v in wit.items() if d <= wend}
                                a = sa.adjust("PLANT.US", list(zip(dk[:cut], pk[:cut])),
                                              [rec], witness=w)
                                r = a.readings[0]
                                gone = set(dk[:cut]) - {d for d, _ in a.series}
                                held_cut = r.verdict == sa.PENDING
                                rows.append({
                                    "world": k,
                                    "placed": r.bar in placed_at,
                                    # the split against the NOMINAL overnight
                                    # noise (S6's scope, in nominal units)
                                    "above_noise": abs(le) >= sa.WITNESS_PLACE_K
                                                   * sigma * OPEN_MULT,
                                    "changed": (state == "ADJ" and (
                                        r.verdict == sa.APPLIED
                                        or (r.verdict != sa.PENDING and list(a.series)
                                            != list(zip(dk[:cut], pk[:cut]))))),
                                    "sigma": sigma, "ratio": ratio, "state": state,
                                    "m": m, "c": c, "n": n, "lag": lag,
                                    "verdict": r.verdict, "by": r.by,
                                    "steps": (0 if state == "ADJ" and not c else
                                              _split_size_steps(dk[:cut], a.series,
                                                                cl, le, D0[ee])),
                                    "dropped": len(r.dropped),
                                    "dropped_real": (0 if held_cut else
                                                     len(gone - stale)),
                                    "dropped_stale": len(gone & stale)})
    return {"rows": rows}


def judge_s8(res: dict) -> dict:
    """S8 (a) a RAW world with a stale print whose record is APPLIED at one
    of the two bars a stale first session places it at (its own, the next
    session's first), its split at least WITNESS_PLACE_K of the NOMINAL
    overnight noise (S6's scope), serves no false split-size step within two
    sessions of the seam; below that the deletion's guard refuses and the
    print stays (reported - the fail-safe direction); an application
    elsewhere is the bar PLACEMENT's, a fault HEAD shares, reported; (b) the
    twin: where nothing is stale (c = 0), no bar of an applied or adjusted
    world is deleted. (c) is not a separate invariant: a deletion follows
    only an application, so an ADJUSTED world loses a bar only where the
    READING has already applied it - which HEAD does identically (a fault of
    the seam reading, logged; S7a's and S2's domain); both are reported.
    Reported, not barred:
    how many REAL bars a deletion took where the adjustment landed on the
    next session's bar (either choice leaves one wrong; the deletion takes
    the real print instead of the stale one there)."""
    rows = res["rows"]
    applied = [r for r in rows if r["state"] == "RAW" and r["verdict"] == sa.APPLIED]
    # an application at neither bar a stale first session places a split at
    # (its own, the next session's first) is the PLACEMENT's - a split whose
    # own bar carries a large opposite move, applied at a quiet bar, which
    # HEAD does identically: reported, and logged as its own fault
    placement = [r for r in applied if not r["placed"]]
    a_bad = [r for r in applied if r["placed"] and r["c"] and r["steps"]
             and r["above_noise"]]
    twin = [r for r in rows if r["c"] == 0]
    b_bad = [r for r in twin if r["dropped"]]
    adj = [r for r in rows if r["state"] == "ADJ"]
    c_bad = [r for r in adj if r["dropped"]]
    return {"S8": bool(applied and twin and not a_bad and not b_bad),
            "_counts": {
                "s8_rows": len(rows),
                "s8a_raw_applied_rows": len(applied),
                "s8a_false_split_steps_served": len(a_bad),
                "s8_limit_inside_noise_false_steps": sum(
                    1 for r in applied if r["placed"] and r["c"] and r["steps"]
                    and not r["above_noise"]),
                "s8_misplaced_applied_reported": len(placement),
                "s8_misplaced_with_false_step": sum(1 for r in placement if r["steps"]),
                "s8a_with_stale": sum(1 for r in applied if r["c"]),
                "s8b_twin_rows": len(twin),
                "s8b_twin_deleted": len(b_bad),
                "s8c_adj_deleted_after_reading_applied": len(c_bad),
                # the READING's own: HEAD applies the same adjusted worlds
                # (a majority-stale thin first session at 4% hourly noise -
                # the seam median reads the session's move as the split);
                # S7a/S2's domain, logged as its own fault
                "s8_adj_applied_by_reading_reported": sum(
                    1 for r in adj if r["verdict"] == sa.APPLIED),
                "s8_stale_bars_deleted": sum(r["dropped_stale"] for r in rows),
                "s8_real_bars_deleted": sum(r["dropped_real"] for r in rows),
                "s8_raw_applied_by": {b: sum(1 for r in applied if r["by"] == b)
                                      for b in sorted({r["by"] for r in applied})}}}


#: S9: how many sessions after the split the vendor's adjusted close stays
#: un-rescaled (the witness built from the RAW series up to there).
#: R1 - chosen a priori: EODHD documents no lag; 0 is the twin (rescaled at
#: once), 99 never within the worlds' span.
S9_LAGS = (0, 1, 3, 99)


def part_s9(seed: int) -> dict:
    """CL-261. Intraday worlds whose daily witness the vendor has NOT yet
    rescaled for the split: up to `u` sessions after it, the witness is the
    RAW daily close (it carries the split), from then on the rescaled one -
    and, as a refetch rewrites the whole file, a read as of day n sees the
    whole witness in the state it had on day n."""
    rng = random.Random(seed ^ 0x2610)
    rows = []
    k = 800_000
    for sigma in SIGMAS:
        for ratio in S7_RATIOS:
            for rep in range(3):
                k += 1
                dates, clean = _world(seed, k, sigma, "intraday")
                e = BARS_PER_DAY * rng.randrange(300 // BARS_PER_DAY,
                                                 (N_BARS - 300) // BARS_PER_DAY)
                raw = [p * ratio if i < e else p for i, p in enumerate(clean)]
                w_adj = _witness(dates, clean, e, div=(rep % 2 == 1))
                w_raw = _witness(dates, raw, e, div=(rep % 2 == 1))
                rec = _record(dates, e, ratio)
                days = sorted({d[:10] for d in dates})
                d0 = days.index(dates[e][:10])
                # computed HERE, not by the function under test: does the
                # split stand WITNESS_PLACE_K of the witness's own daily
                # robust deviations? Below it a lagging witness's move is an
                # ordinary day's, and S9a does not bar it (the stated limit)
                wd = sorted(d for d in w_raw if d < dates[e][:10])[-(sa.SIGMA_BARS + 1):]
                wr = [math.log(w_raw[b] / w_raw[a]) for a, b in zip(wd, wd[1:])]
                # the textbook median (the mean of the middle two for an
                # even count) - an upper-middle element here disagreed with
                # the definition on a knife edge (seed 20261644)
                wm = statistics.median(wr)
                wsd = 1.4826 * statistics.median(abs(x - wm) for x in wr)
                # "well above" the noise, S1's own scope: twice the multiple.
                # At WITNESS_PLACE_K itself the midpoint rule errs on a day
                # the market moves half the split against it - by design,
                # and on fat tails it happens (seed 20261644, a 3.7 sd day)
                discernible = abs(math.log(rec.factor)) >= 2 * sa.WITNESS_PLACE_K * wsd
                for state in ("RAW", "ADJ"):
                    px = raw if state == "RAW" else clean
                    ref = sa.adjust("PLANT.US", list(zip(dates, px)), [rec],
                                    witness=w_adj).readings[0]
                    for u in S9_LAGS:
                        for n in (1, 2, 3, 5, 8, 12):
                            cut = e + n * BARS_PER_DAY
                            wend = days[d0 + n - 1]
                            src = w_raw if n <= u else w_adj
                            w = {d: v for d, v in src.items() if d <= wend}
                            a = sa.adjust("PLANT.US", list(zip(dates[:cut], px[:cut])),
                                          [rec], witness=w)
                            r = a.readings[0]
                            served = [v for _, v in a.series]
                            exact = None
                            if r.verdict == sa.APPLIED:
                                exact = max(abs(math.log(q / c0))
                                            for q, c0 in zip(served, clean)) < 1e-6
                            rows.append({
                                "sigma": sigma, "ratio": ratio, "state": state,
                                "u": u, "n": n, "verdict": r.verdict, "by": r.by,
                                "ref": ref.verdict, "exact": exact,
                                "unrescaled_now": n <= u,
                                "discernible": discernible,
                                "kept": len(served),
                                "changed": served != px[:len(served)]})
    return {"rows": rows}


def judge_s9(res: dict) -> dict:
    """S9 (a) a RAW world the rescaled witness would apply, whose split
    stands 2 x WITNESS_PLACE_K of the witness's own daily deviations - well
    above the noise, S1's scope; at the multiple itself the midpoint errs on
    a day the market moves half the split against it (computed in
    `part_s9`, never by the function under test), read while its witness is
    un-rescaled and YOUNG (n < WITNESS_GAP + 3, the primary not yet able to
    read) is never served with the raw jump: applied exactly, or held (cut
    before the event); (b) an ADJUSTED world is never applied or changed, a
    hold's cut excepted; (c) the twin (u = 0, a witness rescaled from the
    start) reads by no refusal - no row says witness_unrescaled. Reported:
    the rows after the hold (a vendor lagging past it reads as on HEAD -
    indistinguishable from a real move of the split's size, design 2's
    failure), and the LIMIT - rows whose split is within the witness's daily
    noise, where nothing in the witness tells a lagging rescale from a
    market day (as on HEAD, not worse)."""
    rows = res["rows"]
    raw_all = [r for r in rows if r["state"] == "RAW" and r["ref"] == sa.APPLIED
               and r["unrescaled_now"]]
    raw_un = [r for r in raw_all if r["discernible"]]
    hidden = [r for r in raw_all if not r["discernible"]]
    young = [r for r in raw_un if r["n"] < sa.WITNESS_GAP + 3]
    wrong_adj = [r for r in young if r["verdict"] == sa.ALREADY_ADJUSTED]

    def safe(r):
        return ((r["verdict"] == sa.APPLIED and r["exact"])
                or r["verdict"] == sa.PENDING)
    jumps = [r for r in young if not safe(r)]
    adj_bad = [r for r in rows if r["state"] == "ADJ"
               and (r["verdict"] == sa.APPLIED or r["changed"]
                    and r["verdict"] != sa.PENDING)]
    twin = [r for r in rows if r["u"] == 0]
    twin_bad = [r for r in twin if r["by"] == sa.BY_WITNESS_UNRESCALED]
    return {"S9": bool(raw_un and twin and not wrong_adj and not jumps
                       and not adj_bad and not twin_bad),
            "_counts": {
                "s9_rows": len(rows),
                "s9a_raw_unrescaled_rows": len(raw_un),
                "s9_limit_indiscernible_rows": len(hidden),
                "s9_limit_indiscernible_read_already_adjusted": sum(
                    1 for r in hidden if r["verdict"] == sa.ALREADY_ADJUSTED),
                "s9a_young_rows": len(young),
                "s9a_young_read_already_adjusted": len(wrong_adj),
                "s9_after_hold_read_already_adjusted_reported": sum(
                    1 for r in raw_un if r["n"] >= sa.WITNESS_GAP + 3
                    and r["verdict"] == sa.ALREADY_ADJUSTED),
                "s9a_young_raw_jump_served": len(jumps),
                "s9a_applied_by_noise": sum(1 for r in raw_un
                                            if r["verdict"] == sa.APPLIED),
                "s9a_held": sum(1 for r in raw_un if r["verdict"] == sa.PENDING),
                "s9a_left_raw_after_hold": sum(
                    1 for r in raw_un if r["n"] >= sa.WITNESS_GAP + 3
                    and r["verdict"] not in (sa.APPLIED, sa.PENDING)),
                "s9b_adj_applied_or_changed": len(adj_bad),
                "s9c_twin_rows": len(twin),
                "s9c_twin_refused": len(twin_bad)}}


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
    s8 = part_s8(seed)
    ok8 = judge_s8(s8)
    counts.update(ok8.pop("_counts"))
    ok.update(ok8)
    s9 = part_s9(seed)
    ok9 = judge_s9(s9)
    counts.update(ok9.pop("_counts"))
    ok.update(ok9)
    ok["S5"] = part_s5()
    p = part_p()
    ok["P1"], ok["P2"] = p["P1"], p["P2"]
    digest = hashlib.sha256(
        json.dumps([s, s7, s8, s9], sort_keys=True).encode()).hexdigest()[:16]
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
        # CL-1485: the WHOLE noise line removed: the multiple AND the floor
        # (condition 3 refuses |e| < NOISE_MIN_LOG on its own, so k = 0 alone
        # applied 0 of 150 small rows; both at 0 applied 144 of 150, A7,
        # research/R-F70-S4-S5-check-wording.md section 4, arm s4_guess)
        sa.NOISE_K = 0.0
        sa.NOISE_MIN_LOG = 0.0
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
    elif name == "no_drop":
        sa.misplaced_prints = lambda dates, px, bj, e: []
    elif name == "drop_unclosed":
        # the run need not step back: any split-size step near the seam
        # takes the bars after it (what the twin exists to refuse)
        def unclosed(dates, px, bj, e):
            out = []
            for j in range(max(1, bj - sa.MATCH_WIN), min(len(px), bj + 2 * BARS_PER_DAY)):
                if j != bj and abs(abs(math.log(px[j] / px[j - 1])) - abs(e)) <= 3 * abs(e):
                    out.append(j)
            return out
        sa.misplaced_prints = unclosed
    elif name == "trust_witness":
        # CL-1520 (R-CL1520-1, RULED by Hussain 2026-12-23, ledger addendum 1916; a section 46.3 repair, landed
        # alone): S9 has two defences since the round-5d split fix, the witness's rescale check and the step's
        # young hold, so planting one alone no longer reds S9 with the step on. Both are planted off; each keeps
        # its own unit plants in the suite (research/R-CL1520-s9-plant-two-defences.md sections 7 and 11).
        sa.witness_unrescaled = lambda witness, effective_date, e: False
        sa._young_seam = lambda *a, **k: False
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
    # F14 / CL-984 (c1), RULED 2026-12-02 (ledger addendum 1542 item 19; session
    # A9, dated 2026-12-03): with NON_US_ADJUSTED_DEFAULT on, a non-US daily
    # series is the vendor's ADJUSTED close and split records are never applied
    # to it, so this gate's daily raw-close scenarios became unreachable and its
    # no_hold plant stopped firing. The gate is PINNED to the raw-close path it
    # was written for (the off/revert path, and any reader on `close`); no
    # invariant, line, seed or plant changes. c1's own "never touched" twin is
    # tests/test_f70_data_acts.py::test_a_non_us_daily_series_is_the_adjusted_close_and_is_never_touched.
    from adaptive_apex.data_vendors import market_data as _md
    _md.NON_US_ADJUSTED_DEFAULT = False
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
