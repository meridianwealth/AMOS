r"""CL-40 SPLICE SEAMS — identify, classify, and break-test repair policies.

RESEARCH + BREAK-TEST ONLY. This script writes nothing outside
``artifacts/splice_seam_2026-10-08/`` and imports nothing it changes. It
READS the price caches under ``data/cache/`` and the estate's own PSR
(``adaptive_apex/research/deflated_sharpe.probabilistic_sharpe``).

Two parts:

  scan       every cached series (1d ``_daily``/``_ohlcv``, intraday ``_1h``
             and ``_15m``; 4h/8h are resampled from 1h and inherit its
             seams) is scanned for a single-bar |log return| > 3.0 — the
             SAME bound as ``research/data_gate.py`` splice_seam and
             ``prospecting/sentinel.SPLICE_LOG_RETURN`` (a priori, theirs,
             not re-chosen). Each seam is classified by ``classify_seam``
             with its evidence, and cross-checked where a second record
             exists: FX triangulation through USD legs, the inverse pair,
             the 1h series of the same symbol, the OHLCV raw close vs
             adjusted close, and the venue reference price (sentinel's
             identity check, re-read here, not re-implemented).

  breaktest  real clean daily series -> seeded shuffled-null and
             planted-edge variants -> one seam type planted -> six repair
             policies -> the judge's verdict compared with the reference
             verdict, and history lost.

Deterministic: every random draw is from ``random.Random(seed)`` with the
seed derived from the plant's own key; no clock is read.

Usage:
    py -3.14 scripts/mc_splice_seam_repair.py scan
    py -3.14 scripts/mc_splice_seam_repair.py breaktest
"""

from __future__ import annotations

import csv
import json
import math
import pathlib
import random
import statistics
import sys
import zlib
from datetime import datetime

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adaptive_apex.research.deflated_sharpe import (  # noqa: E402
    DeflatedSharpeMisuse, probabilistic_sharpe)

CACHE = ROOT / "data" / "cache"
OUT = ROOT / "artifacts" / "splice_seam_2026-10-08"

# --------------------------------------------------------------------------
# THRESHOLDS — each with its basis (R1)
# --------------------------------------------------------------------------
#: The seam bound. NOT chosen here: data_gate.py splice_seam and
#: sentinel.SPLICE_LOG_RETURN both use 3.0, a priori (sentinel docstring).
SEAM = 3.0
#: Spike-and-revert: the price is back within log(1.5) of the pre-seam close
#: within REVERT_BARS bars. Chosen a priori: a bad print is ONE to a few
#: bars; 1.5x is an order of magnitude inside the 20x seam, so a revert
#: cannot be mistaken for a level that merely kept moving. Brownlees-Gallo
#: (2006) clean on a neighbourhood of the tick — the neighbour idea is
#: theirs (cited, not quoted); the k and the 1.5x are mine.
REVERT_BARS = 3
REVERT_TOL = math.log(1.5)
#: "Round" ratios a split, reverse split or redenomination produces. Chosen
#: a priori from the ratios actually used (10^k redenominations: MXN 1993
#: 1000:1, VEN->VET 100:1; reverse splits 1:20..1:100). Tolerance 1% in
#: log. CHANCE RATE, stated: a log-uniform ratio on [20, 1e4] lands within
#: 1% of one of these ~ NICE_CHANCE of the time (computed below).
NICE = sorted({20, 25, 30, 40, 50, 60, 75, 80, 100, 120, 125, 150, 200, 250,
               300, 400, 500, 1000, 2000, 2500, 5000, 10000, 100000,
               1000000})
NICE_TOL = 0.01
#: Volatility continuity across the seam: median |log return| over
#: VOL_WIN bars each side, ratio inside [1/VOL_BAND, VOL_BAND] = same asset
#: plausibly. Chosen a priori (a quarter of daily bars; a 2x band is wide
#: enough for vol clustering — GARCH half-lives are weeks — and narrow
#: enough that a stablecoin-vs-alt or FX-vs-crypto collision falls out).
VOL_WIN = 60
VOL_BAND = 2.0
#: A time gap at the seam: delta > GAP_MULT x the series' median bar
#: delta AND > GAP_MIN_DAYS calendar days. A priori: weekends and holidays
#: are <= 4 days; a vendor stitching two sources usually leaves a hole.
GAP_MULT = 10
GAP_MIN_DAYS = 7
#: Identity ceiling — sentinel.IDENTITY_MAX_RATIO (3.0, grade D there),
#: re-read, not re-chosen.
IDENTITY_MAX_RATIO = 3.0
#: Judge: PSR(SR > 0) >= 0.95 over at least MIN_EVAL evaluated bars after
#: WARMUP. 0.95 is MINTRL_CONFIDENCE in deflated_sharpe.py; WARMUP 252 is
#: run_specifications.WARMUP; MIN_EVAL 500 chosen a priori (two trading
#: years) — a test harness parameter, not a proposal.
WARMUP = 252
MIN_EVAL = 500
PSR_PASS = 0.95
MA = 50


def nice_chance() -> float:
    lo, hi = math.log(20), math.log(1e4)
    cover = 0.0
    for n in NICE:
        a, b = max(lo, math.log(n) - NICE_TOL), min(hi, math.log(n) + NICE_TOL)
        cover += max(0.0, b - a)
    return cover / (hi - lo)


# --------------------------------------------------------------------------
# IO
# --------------------------------------------------------------------------
def symbol_of(path: pathlib.Path):
    stem = path.stem
    for suf, iv in (("_daily", "1d"), ("_ohlcv", "1d-ohlcv"), ("_1h", "1h"),
                    ("_15m", "15m")):
        if stem.endswith(suf):
            base = stem[: -len(suf)]
            if "_" in base:
                i = base.rfind("_")
                return base[:i] + "." + base[i + 1:], iv
            return base, iv
    return None, None


def read_series(path: pathlib.Path, column=None):
    out = []
    with path.open(encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh)
        head = next(rd, None)
        if not head:
            return out, None
        if column is None:
            column = "value" if "value" in head else (
                "close" if "close" in head else head[-1])
        if column not in head:
            return out, None
        j, extra = head.index(column), None
        for row in rd:
            try:
                v = float(row[j])
            except (ValueError, IndexError):
                continue
            if v > 0 and math.isfinite(v):
                out.append((row[0], v))
    return out, head


def parse_dt(s: str):
    s = s.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d"):
        try:
            return datetime.strptime(s[:19], fmt)
        except ValueError:
            continue
    return None


# --------------------------------------------------------------------------
# CLASSIFIER — the one function both the scan and policy (f) use
# --------------------------------------------------------------------------
def seams_of(px):
    return [i for i in range(1, len(px))
            if abs(math.log(px[i] / px[i - 1])) > SEAM]


def _medabs(rs):
    rs = [abs(r) for r in rs if r == r]
    return statistics.median(rs) if rs else float("nan")


def classify_seam(px, i, dates=None, med_delta=None, identity=None,
                  corroborated=None):
    """Return (class, evidence dict). Classes:
    EDGE_FIRST  seam at bar 1 — an isolated first print
    EDGE_LAST   seam at the last bar — unrepairable until refetch
    PRINT       spike that reverts within REVERT_BARS
    ADJUSTABLE  round ratio AND vol-continuous AND no gap: split / swap /
                redenomination — ratio back-adjust is exact
    STRUCTURAL  non-round, with a vol break, a gap, or an identity
                mismatch on the PRE segment: collision / vendor splice
    GENUINE     non-round, no structural evidence, a second source
                CORROBORATES the move
    UNEXPLAINED none of the above
    """
    n = len(px)
    r = math.log(px[i] / px[i - 1])
    ev = {"r": round(r, 3), "ratio": round(math.exp(abs(r)), 3), "index": i,
          "n": n}
    if i == 1:
        return "EDGE_FIRST", ev
    if i == n - 1:
        return "EDGE_LAST", ev
    # spike-and-revert
    for k in range(1, REVERT_BARS + 1):
        if i + k < n and abs(math.log(px[i + k] / px[i - 1])) < REVERT_TOL:
            ev["revert_after"] = k
            return "PRINT", ev
    # round ratio
    R = math.exp(abs(r))
    near = min(NICE, key=lambda m: abs(math.log(R) - math.log(m)))
    ev["nearest_nice"] = near
    ev["round"] = abs(math.log(R) - math.log(near)) < NICE_TOL
    pre = [math.log(px[j] / px[j - 1]) for j in range(max(1, i - VOL_WIN), i)]
    post = [math.log(px[j] / px[j - 1])
            for j in range(i + 1, min(n, i + 1 + VOL_WIN))]
    a, b = _medabs(pre), _medabs(post)
    vr = (b / a) if a and a == a and b == b and a > 0 else float("nan")
    ev["vol_ratio_post_pre"] = round(vr, 3) if vr == vr else None
    ev["vol_break"] = (vr != vr) or vr > VOL_BAND or vr < 1 / VOL_BAND
    gap = False
    if dates is not None and med_delta:
        d0, d1 = parse_dt(dates[i - 1]), parse_dt(dates[i])
        if d0 and d1:
            delta = (d1 - d0).total_seconds()
            ev["delta_days"] = round(delta / 86400, 2)
            gap = delta > GAP_MULT * med_delta and delta > GAP_MIN_DAYS * 86400
    ev["gap"] = gap
    if identity is not None:
        ev["identity"] = identity
    if ev["round"] and not ev["vol_break"] and not gap:
        return "ADJUSTABLE", ev
    if ev["vol_break"] or gap or identity == "PRE_MISMATCH":
        return "STRUCTURAL", ev
    if corroborated:
        return "GENUINE", ev
    return "UNEXPLAINED", ev


# --------------------------------------------------------------------------
# PART 1 — SCAN
# --------------------------------------------------------------------------
def _fx_rate_usd(ccy, idx):
    """USD per one unit of ccy, as {date: value}, from a cached leg."""
    if ccy == "USD":
        return "ONE"
    for sym, inv in ((f"{ccy}USD.FOREX", False), (f"USD{ccy}.FOREX", True)):
        p = idx.get((sym, "1d"))
        if p:
            s, _ = read_series(p)
            return {d[:10]: (1 / v if inv else v) for d, v in s}
    return None


def fx_triangulate(sym, date_prev, date_seam, idx):
    pair = sym.split(".")[0]
    if len(pair) != 6:
        return None
    A, B = pair[:3], pair[3:]
    ra, rb = _fx_rate_usd(A, idx), _fx_rate_usd(B, idx)
    if ra is None or rb is None:
        return {"triangulation": "legs not cached"}
    def val(m, d):
        return 1.0 if m == "ONE" else m.get(d)
    p0a, p1a = val(ra, date_prev[:10]), val(ra, date_seam[:10])
    p0b, p1b = val(rb, date_prev[:10]), val(rb, date_seam[:10])
    if None in (p0a, p1a, p0b, p1b):
        return {"triangulation": "a leg lacks the seam dates"}
    imp = math.log((p1a / p1b) / (p0a / p0b))
    return {"triangulation": "via USD legs", "implied_r": round(imp, 4),
            "implied_level": round(p1a / p1b, 6)}


def scan():
    idx = {}
    for p in sorted(CACHE.glob("*.csv")):
        sym, iv = symbol_of(p)
        if sym:
            idx[(sym, iv)] = p
    try:
        ref = json.loads((CACHE / "kraken_reference_prices.json")
                         .read_text(encoding="utf-8"))
        refp, ref_on = ref.get("prices", {}), ref.get("fetched_on")
    except (OSError, ValueError):
        refp, ref_on = {}, None
    rows, n_series, n_with = [], 0, 0
    for (sym, iv), p in sorted(idx.items()):
        col = "close" if iv == "1d-ohlcv" else None
        s, head = read_series(p, col)
        if len(s) < 2:
            continue
        n_series += 1
        dates, px = [d for d, _ in s], [v for _, v in s]
        sm = seams_of(px)
        if not sm:
            continue
        n_with += 1
        # median bar delta from a strided sample (cheap, deterministic)
        step = max(1, len(dates) // 2000)
        ds = [parse_dt(d) for d in dates[::step]]
        deltas = [(b - a).total_seconds() / step for a, b in zip(ds, ds[1:])
                  if a and b and b > a]
        med_delta = statistics.median(deltas) if deltas else None
        adj = None
        if iv == "1d-ohlcv" and head and "adjusted_close" in head:
            sa, _ = read_series(p, "adjusted_close")
            adj = dict(sa)
        for i in sm:
            identity = None
            base = sym.replace(".CC", "")
            if sym.endswith(".CC") and base in refp and refp[base] > 0:
                last_ok = abs(math.log(px[-1] / refp[base])) <= math.log(IDENTITY_MAX_RATIO)
                pre_ok = abs(math.log(px[i - 1] / refp[base])) <= math.log(IDENTITY_MAX_RATIO * 10)
                identity = ("LAST_MATCHES" if last_ok else "LAST_MISMATCH")
            cls, ev = classify_seam(px, i, dates, med_delta, identity)
            row = {"symbol": sym, "interval": iv, "file": p.name,
                   "date": dates[i], "prev_date": dates[i - 1],
                   "prev": px[i - 1], "at": px[i],
                   "next": px[i + 1] if i + 1 < len(px) else None,
                   "first": dates[0], "last": dates[-1],
                   "seams_in_series": len(sm), "class": cls, **ev}
            if adj is not None:
                a0, a1 = adj.get(dates[i - 1]), adj.get(dates[i])
                if a0 and a1:
                    row["adjusted_close_r"] = round(math.log(a1 / a0), 4)
            if sym.endswith(".FOREX") and iv in ("1d", "1d-ohlcv"):
                t = fx_triangulate(sym, dates[i - 1], dates[i], idx)
                if t:
                    row.update(t)
                pair = sym.split(".")[0]
                inv = idx.get((pair[3:] + pair[:3] + ".FOREX", "1d"))
                if inv:
                    si, _ = read_series(inv)
                    m = dict((d[:10], v) for d, v in si)
                    v0, v1 = m.get(dates[i - 1][:10]), m.get(dates[i][:10])
                    if v0 and v1:
                        row["inverse_pair_r"] = round(math.log(v1 / v0), 4)
            if iv in ("1d", "1d-ohlcv") and (sym, "1h") in idx:
                sh, _ = read_series(idx[(sym, "1h")])
                d0 = dates[i][:10]
                day = [v for d, v in sh if d[:10] in (dates[i - 1][:10], d0)]
                if len(day) >= 2:
                    row["intraday_1h_maxabs_r_on_seam_days"] = round(max(
                        abs(math.log(b / a)) for a, b in zip(day, day[1:])), 4)
                    row["intraday_1h_span"] = [sh[0][0], sh[-1][0]]
                else:
                    row["intraday_1h_covers_seam"] = False
            rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "scan_seams.jsonl").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    by = {}
    for r in rows:
        by.setdefault(r["class"], set()).add((r["symbol"], r["interval"]))
    summary = {"series_scanned": n_series, "series_with_seam": n_with,
               "seams": len(rows),
               "series_by_class": {k: len(v) for k, v in sorted(by.items())},
               "seams_by_class": {k: sum(1 for r in rows if r["class"] == k)
                                  for k in sorted(by)},
               "nice_ratio_chance": round(nice_chance(), 4),
               "reference_prices_fetched_on": ref_on}
    (OUT / "scan_summary.json").write_text(json.dumps(summary, indent=1),
                                           encoding="utf-8")
    print(json.dumps(summary, indent=1))


# --------------------------------------------------------------------------
# PART 2 — BREAK-TEST
# --------------------------------------------------------------------------
def judge(px):
    """Long/flat 50-bar MA filter (Faber-shaped, the loop's FABER family
    shape), PSR(SR>0) via the estate's own probabilistic_sharpe."""
    if px is None or len(px) < WARMUP + MIN_EVAL + 1:
        return "UNTESTABLE"
    rets = []
    run = sum(px[WARMUP - MA:WARMUP])
    for t in range(WARMUP, len(px) - 1):
        ma = run / MA
        pos = 1 if px[t] > ma else 0
        rets.append(pos * math.log(px[t + 1] / px[t]))
        run += px[t + 1] - px[t + 1 - MA]
    n = len(rets)
    m = sum(rets) / n
    v = sum((x - m) ** 2 for x in rets) / (n - 1)
    if v <= 0:
        return "FAIL"
    sd = math.sqrt(v)
    sk = sum((x - m) ** 3 for x in rets) / n / sd ** 3
    ku = sum((x - m) ** 4 for x in rets) / n / sd ** 4
    try:
        p = probabilistic_sharpe(sharpe=m / sd, threshold=0.0,
                                 observations=n, skewness=sk, kurtosis=ku)
    except DeflatedSharpeMisuse:
        return "FAIL"
    return "PASS" if p >= PSR_PASS else "FAIL"


def prices_from(rets, p0=100.0):
    px, lp = [p0], math.log(p0)
    for r in rets:
        lp += r
        px.append(math.exp(lp))
    return px


def clean_pool():
    pool = []
    for p in sorted(CACHE.glob("*_daily.csv")):
        s, _ = read_series(p)
        if len(s) < 2500:
            continue
        px = [v for _, v in s]
        rs = [math.log(b / a) for a, b in zip(px, px[1:])]
        if max(abs(x) for x in rs) > 0.5:
            continue
        pool.append((p.name, rs))
    # deterministic, spread across classes by name order: every k-th
    k = max(1, len(pool) // 16)
    return pool[::k][:16]


def regime_edge(n, sd, rng, mu_k):
    z, out = 1, []
    for _ in range(n):
        if rng.random() < 1 / 200:
            z = -z
        out.append(mu_k * sd * z)
    return out


def plant(kind, px, rng, donor_rets):
    """Return (planted px, reference px, seam index, record).

    ``record`` is what the estate's SECOND RECORD would say about the seam
    if it were consulted: a corporate-action ratio (vendor split feed /
    a declared token swap), a second source's return over the seam (FX
    triangulation, a second vendor), an identity break (sentinel's venue
    reference), or a corroboration that the move was real. It is an ORACLE
    for the record's content — the break-test of policy (g) tests the
    REPAIR given correct attribution, not the attribution itself.
    """
    n = len(px)
    s = rng.randint(int(0.3 * n), int(0.7 * n))
    q = list(px)
    true_r = math.log(px[s] / px[s - 1])
    if kind == "none":
        return q, px, s, {}
    if kind == "swap_1000":                        # redenomination/token swap
        return ([v * 1000 if i < s else v for i, v in enumerate(q)], px, s,
                {s: ("corporate_action", 1 / 1000)})
    if kind == "split_25_unadjusted":              # 25:1 split
        return ([v / 25 if i >= s else v for i, v in enumerate(q)], px, s,
                {s: ("corporate_action", 1 / 25)})
    if kind == "split_4_unadjusted":               # below the 3.0 bound
        return ([v / 4 if i >= s else v for i, v in enumerate(q)], px, s,
                {s: ("corporate_action", 1 / 4)})
    if kind == "vendor_splice_same_asset":        # non-round level shift
        f = math.exp(rng.uniform(3.2, 5.0))
        return ([v * f if i < s else v for i, v in enumerate(q)], px, s,
                {s: ("second_source_r", true_r)})
    if kind == "bad_print":
        q[s] = q[s] * math.exp(rng.choice([-1, 1]) * rng.uniform(3.2, 5.0))
        return q, px, s, {}
    if kind == "collision":                        # different asset before s
        dr = (donor_rets * (s // max(1, len(donor_rets)) + 2))[:s - 1]
        d = prices_from(dr, 1.0)
        f = px[s] / d[-1] * math.exp(rng.choice([-1, 1]) * rng.uniform(3.2, 5.0))
        pre = [v * f for v in d]
        return pre + q[s:], q[s:], s, {s: ("identity_break", None)}
    if kind == "genuine_event":                    # a real 20x+ crash
        f = math.exp(-rng.uniform(3.1, 4.0))
        rs = [math.log(b / a) for a, b in zip(px, px[1:])]
        out = px[:s]
        lp = math.log(px[s - 1]) + math.log(f)
        out.append(math.exp(lp))
        for r in rs[s:]:
            lp += 1.5 * r
            out.append(math.exp(lp))
        return out, out, s, {s: ("corroborated", None)}
    raise ValueError(kind)


def _segments(px):
    cuts = [0] + seams_of(px) + [len(px)]
    return [(a, b) for a, b in zip(cuts, cuts[1:]) if b - a > 1]


def pol_waiver(px, **_):
    return px


def pol_hardfail(px, **_):
    return None if seams_of(px) else px


def pol_truncate(px, **_):
    segs = _segments(px)
    a, b = max(segs, key=lambda ab: ab[1] - ab[0])
    return px[a:b]


def pol_backadjust(px, **_):
    q = list(px)
    for i in seams_of(px):
        r = math.log(q[i] / q[i - 1])
        f = math.exp(r)
        for j in range(i):
            q[j] *= f
    return q


def _remove_prints(px):
    q = list(px)
    changed = True
    while changed:
        changed = False
        for i in seams_of(q):
            if 1 < i < len(q) - 1:
                cls, _ = classify_seam(q, i)
                if cls == "PRINT":
                    k = next(k for k in range(1, REVERT_BARS + 1)
                             if abs(math.log(q[i + k] / q[i - 1])) < REVERT_TOL)
                    for j in range(i, i + k):
                        q[j] = q[i - 1]
                    changed = True
                    break
    return q


def pol_badprint(px, **_):
    return _remove_prints(px)


def pol_cause(px, corroborated=False, unexplained="refuse", **_):
    q = _remove_prints(px)
    while True:
        sm = seams_of(q)
        if not sm:
            return q
        i = sm[0]
        cls, _ = classify_seam(q, i, corroborated=corroborated)
        if cls == "EDGE_FIRST":
            q = q[1:]
        elif cls == "EDGE_LAST":
            return None
        elif cls == "ADJUSTABLE":
            f = q[i] / q[i - 1]
            q = [v * f if j < i else v for j, v in enumerate(q)]
        elif cls == "STRUCTURAL":
            q = q[i:]
        elif cls == "GENUINE":
            return q if len(sm) == 1 else None
        else:   # UNEXPLAINED
            if unexplained == "truncate":
                q = q[i:]
            else:
                return None


def pol_records(px, record=None, **_):
    """(g) cause-aware WITH the second record. Prints by the neighbour rule;
    then every recorded event is applied whether or not it crossed the
    3.0 bound (a 4:1 split is invisible to the bound, not to the record);
    a seam no record explains is REFUSED."""
    record = record or {}
    q = list(px)
    for i, (typ, val) in sorted(record.items()):
        if typ == "corporate_action":
            q = [v * val if j < i else v for j, v in enumerate(q)]
        elif typ == "second_source_r":
            f = q[i] / q[i - 1] / math.exp(val)
            q = [v * f if j < i else v for j, v in enumerate(q)]
    q = _remove_prints(q)
    off = 0
    for i, (typ, _v) in sorted(record.items()):
        if typ == "identity_break":
            q, off = q[i - off:], i
    sm = seams_of(q)
    if not sm:
        return q
    if sm[0] == 1:
        q = q[1:]
        sm = seams_of(q)
    explained = {i - off for i, (typ, _v) in record.items()
                 if typ == "corroborated"}
    return q if set(sm) <= explained else None


POLICIES = {
    "a_waiver": pol_waiver,
    "b_hardfail": pol_hardfail,
    "c_truncate_longest": pol_truncate,
    "d_ratio_backadjust": pol_backadjust,
    "e_badprint_removal": pol_badprint,
    "f_cause_aware": lambda px, **k: pol_cause(px, corroborated=False),
    "f2_cause_aware_2nd_source": lambda px, **k: pol_cause(
        px, corroborated=k.get("genuine", False)),
    "f3_cause_aware_truncate_unexplained": lambda px, **k: pol_cause(
        px, unexplained="truncate"),
    "g_cause_aware_with_records": pol_records,
}
KINDS = ["none", "swap_1000", "split_25_unadjusted", "split_4_unadjusted",
         "vendor_splice_same_asset", "bad_print", "collision", "genuine_event"]


def breaktest(reps=4, mu_k=0.12):
    pool = clean_pool()
    res = {}
    rows = []
    for si, (name, rs0) in enumerate(pool):
        donor = pool[(si + 7) % len(pool)][1]
        for rep in range(reps):
            for variant in ("null", "edge"):
                seed = zlib.crc32(f"{name}|{rep}|{variant}".encode())
                rng = random.Random(seed)
                m = sum(rs0) / len(rs0)
                rs = [x - m for x in rs0]
                rng.shuffle(rs)                         # the shuffle plant
                if variant == "edge":
                    sd = statistics.pstdev(rs)
                    rs = [a + b for a, b in zip(rs, regime_edge(len(rs), sd, rng, mu_k))]
                base = prices_from(rs)
                for kind in KINDS:
                    krng = random.Random(zlib.crc32(f"{seed}|{kind}".encode()))
                    dr = [x - sum(donor) / len(donor) for x in donor]
                    random.Random(seed ^ 0x5EED).shuffle(dr)
                    q, ref, s, rec = plant(kind, base, krng, dr)
                    ref_v = judge(ref)
                    for pname, pol in POLICIES.items():
                        out = pol(q, genuine=(kind == "genuine_event"), record=rec)
                        v = "REFUSED" if out is None else judge(out)
                        lost = 1.0 if out is None else 1 - len(out) / len(q)
                        key = (kind, pname)
                        c = res.setdefault(key, {"n": 0, "agree": 0,
                                                 "refused": 0, "false_pass": 0,
                                                 "missed_pass": 0, "lost": 0.0,
                                                 "label_right": 0})
                        c["n"] += 1
                        c["agree"] += (v == ref_v)
                        c["refused"] += (v == "REFUSED")
                        c["false_pass"] += (v == "PASS" and ref_v != "PASS")
                        c["missed_pass"] += (ref_v == "PASS" and v != "PASS")
                        c["label_right"] += ((v == "PASS") == (variant == "edge")
                                             and v not in ("REFUSED", "UNTESTABLE"))
                        c["lost"] += lost
                        rows.append({"series": name, "rep": rep,
                                     "variant": variant, "kind": kind,
                                     "seam_at": s, "policy": pname,
                                     "verdict": v, "reference": ref_v,
                                     "history_lost": round(lost, 4)})
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "breaktest_rows.jsonl").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    table = {}
    for (kind, pname), c in res.items():
        table.setdefault(kind, {})[pname] = {
            "n": c["n"],
            "agree_with_reference": round(c["agree"] / c["n"], 3),
            "false_pass": c["false_pass"], "missed_pass": c["missed_pass"],
            "refused": c["refused"],
            "mean_history_lost": round(c["lost"] / c["n"], 3)}
    meta = {"pool": [n for n, _ in pool], "reps": reps, "edge_mu_k": mu_k,
            "judge": "long/flat 50-MA; PSR(SR>0)>=0.95; warmup 252; min 500",
            "reference": {"collision": "judge(post-seam segment: the asset's own)",
                          "genuine_event": "judge(as planted: the move is real)",
                          "other": "judge(clean underlying series)"}}
    (OUT / "breaktest_summary.json").write_text(
        json.dumps({"meta": meta, "table": table}, indent=1), encoding="utf-8")
    for kind in KINDS:
        print(f"\n{kind}")
        for pname in POLICIES:
            t = table[kind][pname]
            print(f"  {pname:38s} agree {t['agree_with_reference']:.2f}  "
                  f"falsePASS {t['false_pass']:3d}  missedPASS "
                  f"{t['missed_pass']:3d}  refused {t['refused']:3d}  "
                  f"lost {t['mean_history_lost']:.2f}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "scan"
    if cmd == "scan":
        scan()
    elif cmd == "breaktest":
        breaktest()
    elif cmd == "calibrate":
        # clean-series pass rate for null vs edge at a few mu_k: picks the
        # planted edge strength the break-test uses (reported, not hidden)
        pool = clean_pool()
        for mu_k in (0.06, 0.09, 0.12, 0.15):
            hits = {"null": 0, "edge": 0}
            for name, rs0 in pool:
                for variant in hits:
                    rng = random.Random(zlib.crc32(f"{name}|cal|{variant}".encode()))
                    m = sum(rs0) / len(rs0)
                    rs = [x - m for x in rs0]
                    rng.shuffle(rs)
                    if variant == "edge":
                        sd = statistics.pstdev(rs)
                        rs = [a + b for a, b in zip(rs, regime_edge(len(rs), sd, rng, mu_k))]
                    hits[variant] += judge(prices_from(rs)) == "PASS"
            print(mu_k, len(pool), hits)
    else:
        raise SystemExit(f"unknown command {cmd!r}")
