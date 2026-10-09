r"""CL-40 ATTRIBUTION BREAK-TEST — the record, not the repair (2026-10-09).

RESEARCH + BREAK-TEST ONLY. Writes nothing outside
``artifacts/splice_seam_2026-10-09/``. Changes no estate file. Reads the price
caches under ``data/cache/``, the venue reference snapshot, the background
loop's pass store, and calls the estate's OWN code read-only:
``research/outlier_policy.neighbour_flags`` (rule 1, at the dated policy's
values), ``data_vendors/pit_reconstructor.reconstruct``,
``runtime/corporate_actions`` (bitemporal register), ``research/holdout.
boundary_for_dated`` and ``scripts/run_specifications.single_returns``.

The 2026-10-08 break-test (``scripts/mc_splice_seam_repair.py``) gave policy
(g) an ORACLE record: 1.00 agreement there tests the REPAIR given correct
attribution. This tests the ATTRIBUTION — records that are missing, mis-dated,
wrong in ratio, about another listing, or about an event the vendor already
adjusted — and each of the proposal's five steps against real cached data.

Sections (each a subcommand; ``all`` runs every one):
  attribution  record-error modes x policies on planted series
  prints       step 1 (k-bar revert) vs outlier_policy rule 1 (BNHLS Q4)
  fx           step 3 on every cached FX cross with both USD legs
  identity     step 4: the 3x band's chance rate; truncate-on-last-match
  coverage     the revised pipeline over today's 85 seam series
  pit          look-ahead and the two corporate-action owners
  mxnzar       the four MXNZAR passes: window, quantisation, re-run
  alignment    FX cross date offset vs USD legs; resolution census

Deterministic: every draw from ``random.Random`` seeded by crc32 of the
case's own key; no clock is read.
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
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.mc_splice_seam_repair import (  # noqa: E402
    SEAM, REVERT_BARS, REVERT_TOL, clean_pool, judge, prices_from,
    read_series, regime_edge, seams_of, symbol_of)

CACHE = ROOT / "data" / "cache"
OUT = ROOT / "artifacts" / "splice_seam_2026-10-09"

# ---------------------------------------------------------------------------
# THRESHOLDS — basis stated with each (R1)
# ---------------------------------------------------------------------------
#: Record-to-data match window, bars. Chosen a priori: the failure the task
#: names is a split feed off by 1-3 days; a wider window starts to pick up a
#: different seam.
MATCH_WIN = 3
#: Record-to-data ratio tolerances SWEPT (not chosen): 5% is
#: runtime/corporate_actions.DEFAULT_RESIDUAL_TOLERANCE (a priori, theirs);
#: 25%, 50%, 100% bracket the residuals the estate's own swaps show
#: (VET +21%, BTT -11%, SUN -5%, measured in the 2026-10-08 scan).
TOLS = {"5pct": math.log(1.05), "25pct": math.log(1.25),
        "50pct": math.log(1.5), "100pct": math.log(2.0)}
#: FX discrepancy bound for the revised step 3: |r_cross - r_tri| > D. Chosen
#: a priori as HALF the seam bound (1.5 in log, a 4.5x discrepancy) — it is
#: then checked against the measured residual tail of every cached cross
#: (section fx), never tuned to it.
FX_DISC = 1.5
#: The proposal's own step-3 tolerance: triangulation moved < 1%.
FX_TRI_MOVE = 0.01
REPS = 4
#: RESOLUTION check for a repaired segment (the MXNZAR finding): a segment
#: whose consecutive closes are UNCHANGED on more than this share of bars
#: carries less information than its own price increment, and a scale repair
#: cannot restore it. Chosen a priori (half the bars); on the cache the
#: daily FX distribution is bimodal at the extremes (MXNZAR pre-seam 0.955,
#: ordinary crosses < 0.1), measured in resolution_census.json.
RESOLUTION_MAX_ZERO_SHARE = 0.5


def resolution_starved(seg):
    if len(seg) < 3:
        return False
    z = sum(1 for a, b in zip(seg, seg[1:]) if a == b)
    return z / (len(seg) - 1) > RESOLUTION_MAX_ZERO_SHARE


def _out(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, indent=1, sort_keys=True,
                                       default=str), encoding="utf-8")


def _rets(px):
    return [math.log(b / a) for a, b in zip(px, px[1:])]


def _same(a, b, eps=1e-6):
    """Two price paths carry the same RETURNS (scale-free)."""
    if a is None or b is None or len(a) != len(b):
        return False
    return all(abs(x - y) < eps for x, y in zip(_rets(a), _rets(b)))


def base_series():
    """The 2026-10-08 pool, the same null/edge construction and seeds."""
    pool = clean_pool()
    out = []
    for si, (name, rs0) in enumerate(pool):
        for rep in range(REPS):
            for variant in ("null", "edge"):
                seed = zlib.crc32(f"{name}|{rep}|{variant}".encode())
                rng = random.Random(seed)
                m = sum(rs0) / len(rs0)
                rs = [x - m for x in rs0]
                rng.shuffle(rs)
                if variant == "edge":
                    sd = statistics.pstdev(rs)
                    rs = [a + b for a, b in
                          zip(rs, regime_edge(len(rs), sd, rng, 0.12))]
                out.append((f"{name}|{rep}|{variant}", seed, prices_from(rs)))
    return out


# ===========================================================================
# A. ATTRIBUTION — realistic records
# ===========================================================================
# A record: (index, price_factor_for_bars_BEFORE_index). Back-adjusting
# multiplies every bar before `index` by the factor (CRSP form, base = last).
def apply_at(px, i, f):
    return [v * f if j < i else v for j, v in enumerate(px)]


def plant_attr(kind, px, rng):
    """(planted, reference, true_records). Reference is what a correct
    attribution produces; true_records what a correct feed would say."""
    n = len(px)
    s = rng.randint(int(0.3 * n), int(0.7 * n))
    q = list(px)
    if kind == "swap_1000":
        return apply_at(q, s, 1000.0), px, [(s, 1 / 1000)]
    if kind == "split_25":
        return [v / 25 if j >= s else v for j, v in enumerate(q)], px, [(s, 1 / 25)]
    if kind == "split_4":
        return [v / 4 if j >= s else v for j, v in enumerate(q)], px, [(s, 1 / 4)]
    if kind == "split_25_plus_crash":
        # a real -40% move on the split day; the reference KEEPS it
        crash = math.log(0.6)
        ref = [v if j < s else v * math.exp(crash) for j, v in enumerate(q)]
        return ([v / 25 if j >= s else v for j, v in enumerate(ref)], ref,
                [(s, 1 / 25)])
    if kind == "two_events":
        s2 = s + 5
        p = [v / 25 if j >= s else v for j, v in enumerate(q)]
        p = [v / 4 if j >= s2 else v for j, v in enumerate(p)]
        return p, px, [(s, 1 / 25), (s2, 1 / 4)]
    if kind == "already_adjusted_25":
        # the vendor ALREADY back-adjusted (GOOGL/BKNG daily; USDMXN after
        # 1990-05-30). The record is TRUE about the world; the data need nothing.
        return list(px), px, [(s, 1 / 25)]
    if kind == "already_adjusted_4":
        return list(px), px, [(s, 1 / 4)]
    raise ValueError(kind)


KINDS_A = ["swap_1000", "split_25", "split_4", "split_25_plus_crash",
           "two_events", "already_adjusted_25", "already_adjusted_4"]
MODES = ["correct", "missing", "date_m3", "date_m1", "date_p1", "date_p3",
         "ratio_x2", "ratio_x10", "ratio_x1.2", "other_listing",
         "drop_one_of_two"]


def corrupt(records, mode, n, rng):
    if mode == "correct":
        return list(records)
    if mode == "missing":
        return []
    if mode.startswith("date_"):
        d = int(mode[5:].replace("m", "-").replace("p", ""))
        return [(i + d, f) for i, f in records]
    if mode.startswith("ratio_x"):
        m = float(mode[7:])
        return [(i, f * m) for i, f in records]
    if mode == "other_listing":
        # a record for a different listing: right shape, wrong place
        out = []
        for i, f in records:
            j = i
            while abs(j - i) < 50:
                j = rng.randint(int(0.1 * n), int(0.9 * n))
            out.append((j, f))
        return out
    if mode == "drop_one_of_two":
        return list(records[:1])
    raise ValueError(mode)


def pol_naive(px, records):
    """The proposal AS WRITTEN: step 1 prints, step 2 apply every record at
    its stated date regardless of the bound, step 5 refuse any seam left."""
    from scripts.mc_splice_seam_repair import _remove_prints
    q = _remove_prints(px)
    for i, f in sorted(records):
        if 0 < i < len(q):
            q = apply_at(q, i, f)
    return None if seams_of(q) else q


def pol_matched(px, records, tol):
    """REVISED step 2: a record is applied only where the DATA show its
    predicted jump within +-MATCH_WIN bars and within `tol` (log); the
    residual is kept as the genuine move. A record the data contradict is
    NOT applied and is reported; a seam no applied record explains is
    refused. Prints by the neighbour rule's revert test (step 1)."""
    from scripts.mc_splice_seam_repair import _remove_prints
    q = _remove_prints(px)
    flags = []
    for i, f in sorted(records):
        best, bj = None, None
        for j in range(max(1, i - MATCH_WIN), min(len(q), i + MATCH_WIN + 1)):
            obs = math.log(q[j] / q[j - 1])
            pred = math.log(f)       # pre side x f closes a jump of exactly log(f)
            res = abs(obs - pred)
            if best is None or res < best:
                best, bj = res, j
        if best is not None and best <= tol:
            q = apply_at(q, bj, f)
        else:
            flags.append(("record_disagrees_with_data", i, f))
    return (None if seams_of(q) else q), flags


def section_attribution():
    bases = base_series()
    pols = {"naive": None, **{f"matched_{k}": v for k, v in TOLS.items()}}
    res = {}
    for name, seed, px in bases:
        for kind in KINDS_A:
            krng = random.Random(zlib.crc32(f"{seed}|A|{kind}".encode()))
            q, ref, rec = plant_attr(kind, px, krng)
            ref_v = judge(ref)
            for mode in MODES:
                if mode == "drop_one_of_two" and kind != "two_events":
                    continue
                mrng = random.Random(zlib.crc32(f"{seed}|{kind}|{mode}".encode()))
                r2 = corrupt(rec, mode, len(q), mrng)
                for pname, tol in pols.items():
                    out = (pol_naive(q, r2) if tol is None
                           else pol_matched(q, r2, tol)[0])
                    v = "REFUSED" if out is None else judge(out)
                    c = res.setdefault((kind, mode, pname), dict(
                        n=0, agree=0, refused=0, false_pass=0, missed_pass=0,
                        exact=0, corrupt_kept=0))
                    c["n"] += 1
                    c["agree"] += v == ref_v
                    c["refused"] += out is None
                    c["false_pass"] += v == "PASS" and ref_v != "PASS"
                    c["missed_pass"] += ref_v == "PASS" and v != "PASS"
                    ex = _same(out, ref)
                    c["exact"] += ex
                    c["corrupt_kept"] += (out is not None and not ex)
    table = {}
    for (kind, mode, pname), c in res.items():
        n = c["n"]
        table.setdefault(kind, {}).setdefault(mode, {})[pname] = {
            "n": n, "agree": round(c["agree"] / n, 3),
            "refused": c["refused"], "false_pass": c["false_pass"],
            "missed_pass": c["missed_pass"],
            "exact_returns": round(c["exact"] / n, 3),
            "kept_but_corrupt": c["corrupt_kept"]}
    # error-rate sweep: verdict accuracy is LINEAR in p for a mixture of the
    # correct record (1-p) and a uniformly drawn error mode (p) — computed
    # from the per-mode table, stated as such.
    sweep = {}
    for kind in KINDS_A:
        modes = [m for m in table[kind] if m != "correct"]
        for pname in pols:
            a0 = table[kind]["correct"][pname]["agree"]
            ae = statistics.mean(table[kind][m][pname]["agree"] for m in modes)
            k0 = table[kind]["correct"][pname]["kept_but_corrupt"] / table[kind]["correct"][pname]["n"]
            ke = statistics.mean(table[kind][m][pname]["kept_but_corrupt"] /
                                 table[kind][m][pname]["n"] for m in modes)
            for p in (0.0, 0.05, 0.1, 0.2, 0.4, 1.0):
                sweep.setdefault(kind, {}).setdefault(pname, {})[str(p)] = {
                    "agree": round((1 - p) * a0 + p * ae, 3),
                    "silently_corrupt_rate": round((1 - p) * k0 + p * ke, 3)}
    _out("attribution.json", {"meta": {
        "cases_per_cell": len(bases), "match_window_bars": MATCH_WIN,
        "tolerances_log": TOLS, "modes": MODES,
        "sweep_basis": "linear mixture of the per-mode table: (1-p)*correct + p*mean(error modes)"},
        "table": table, "error_rate_sweep": sweep})
    for kind in KINDS_A:
        print(f"\n[A] {kind}")
        for mode in table[kind]:
            row = "  ".join(f"{p}:{table[kind][mode][p]['agree']:.2f}/r{table[kind][mode][p]['refused']}/c{table[kind][mode][p]['kept_but_corrupt']}"
                            for p in pols)
            print(f"   {mode:16s} {row}")


# ===========================================================================
# B. STEP 1 — the print rule vs outlier_policy rule 1
# ===========================================================================
def _policy():
    from adaptive_apex.research.outlier_policy import load_policy
    return load_policy(str(ROOT))


def q4_repair(px, policy, lo=None, hi=None):
    """outlier_policy rule 1 at the dated policy's values; each flagged bar
    replaced by the last UNflagged close before it. Optionally only bars in
    [lo, hi) are scanned (the rule is local: a +-60 window reproduces it
    for every bar inside +-35)."""
    from adaptive_apex.research.outlier_policy import scan_with_policy
    a = 0 if lo is None else max(0, lo)
    b = len(px) if hi is None else min(len(px), hi)
    scan = scan_with_policy(px[a:b], policy)
    flagged = {a + e.index for e in scan.exclusions}
    q = list(px)
    for i in sorted(flagged):
        if i > 0:
            q[i] = q[i - 1]
    return q, sorted(flagged)


def step1(px, k=REVERT_BARS, tol=REVERT_TOL):
    """The proposal's step 1 with k and tol as arguments (sensitivity)."""
    q = list(px)
    changed, touched = True, []
    while changed:
        changed = False
        for i in seams_of(q):
            if 1 < i < len(q) - 1:
                kk = next((kk for kk in range(1, k + 1) if i + kk < len(q)
                           and abs(math.log(q[i + kk] / q[i - 1])) < tol), None)
                if kk is not None:
                    for j in range(i, i + kk):
                        q[j] = q[i - 1]
                    touched.append(i)
                    changed = True
                    break
    return q, touched


def plant_print(kind, px, rng):
    n = len(px)
    s = rng.randint(int(0.3 * n), int(0.7 * n))
    q = list(px)
    sgn = rng.choice([-1, 1])
    mag = rng.uniform(3.2, 5.0)
    if kind.startswith("bad_print_"):
        L = int(kind.rsplit("_", 1)[1])
        for j in range(s, s + L):
            q[j] = px[j] * math.exp(sgn * mag)
        return q, px, s, "error"
    if kind == "print_then_real_move":
        # a bad print at s AND a genuine +60% move at s+1 (does not revert)
        mv = math.log(1.6)
        ref = [v if j <= s else v * math.exp(mv) for j, v in enumerate(px)]
        q = list(ref)
        q[s] = ref[s] * math.exp(sgn * mag)
        return q, ref, s, "error"
    if kind == "genuine_flash_1":
        # a REAL venue flash crash, -95%..-98% at one close, recovered next
        q[s] = px[s] * math.exp(-rng.uniform(3.0, 4.0))
        return q, q, s, "real"
    if kind == "genuine_flash_3":
        d = -rng.uniform(3.0, 4.0)
        for j, w in zip(range(s, s + 3), (1.0, 0.6, 0.25)):
            q[j] = px[j] * math.exp(d * w)
        return q, q, s, "real"
    if kind == "genuine_nonrevert":
        d = math.exp(-rng.uniform(3.1, 4.0))
        q = [v if j < s else v * d for j, v in enumerate(px)]
        return q, q, s, "real"
    raise ValueError(kind)


KINDS_B = ["bad_print_1", "bad_print_2", "bad_print_3", "bad_print_4",
           "bad_print_5", "print_then_real_move", "genuine_flash_1",
           "genuine_flash_3", "genuine_nonrevert"]


def section_prints():
    policy = _policy()
    bases = base_series()
    grid = [(k, t) for k in (1, 2, 3, 5) for t in (1.2, 1.5, 2.0, 3.0)]
    res = {}
    for name, seed, px in bases:
        for kind in KINDS_B:
            krng = random.Random(zlib.crc32(f"{seed}|B|{kind}".encode()))
            q, ref, s, truth = plant_print(kind, px, krng)
            ref_v = judge(ref)
            cands = {f"step1_k{k}_x{t}": step1(q, k, math.log(t))[0]
                     for k, t in grid}
            # rule 1 scanned on a local window (exact for bars within +-35)
            qq, _ = q4_repair(q, policy, s - 60, s + 66)
            cands["outlier_policy_rule1"] = qq
            for pname, out in cands.items():
                left = seams_of(out)
                final = None if left else out          # step 5: refuse the rest
                v = "REFUSED" if final is None else judge(final)
                c = res.setdefault((kind, pname), dict(
                    n=0, agree=0, refused=0, exact=0, altered_real=0,
                    false_pass=0, missed_pass=0))
                c["n"] += 1
                c["agree"] += v == ref_v
                c["refused"] += final is None
                c["exact"] += _same(final, ref, 1e-9)
                c["altered_real"] += (truth == "real" and not _same(out, q, 1e-12))
                c["false_pass"] += v == "PASS" and ref_v != "PASS"
                c["missed_pass"] += ref_v == "PASS" and v != "PASS"
    table = {}
    for (kind, pname), c in res.items():
        n = c["n"]
        table.setdefault(kind, {})[pname] = {
            "n": n, "agree": round(c["agree"] / n, 3), "refused": c["refused"],
            "repaired_exactly": round(c["exact"] / n, 3),
            "real_event_erased": c["altered_real"],
            "false_pass": c["false_pass"], "missed_pass": c["missed_pass"]}
    real = real_print_comparison(policy)
    _out("prints.json", {"table": table, "real_cache": real})
    for kind in KINDS_B:
        t = table[kind]
        print(f"\n[B] {kind}: step1(k3,1.5x) agree {t['step1_k3_x1.5']['agree']:.2f} "
              f"exact {t['step1_k3_x1.5']['repaired_exactly']:.2f} refused {t['step1_k3_x1.5']['refused']} "
              f"erased {t['step1_k3_x1.5']['real_event_erased']} | rule1 agree {t['outlier_policy_rule1']['agree']:.2f} "
              f"exact {t['outlier_policy_rule1']['repaired_exactly']:.2f} refused {t['outlier_policy_rule1']['refused']} "
              f"erased {t['outlier_policy_rule1']['real_event_erased']}")
    print("[B] real cache:", json.dumps(real["summary"]))


def _cache_index():
    idx = {}
    for p in sorted(CACHE.glob("*.csv")):
        sym, iv = symbol_of(p)
        if sym:
            idx[(sym, iv)] = p
    return idx


def _load(p, iv):
    s, _ = read_series(p, "close" if iv == "1d-ohlcv" else None)
    return s


def real_print_comparison(policy):
    """On every real cached seam: which bars step 1 (as proposed) touches
    and which rule 1 flags, in a +-60 window around the seam."""
    idx = _cache_index()
    seam_rows = [json.loads(l) for l in (ROOT / "artifacts" / "splice_seam_2026-10-08"
                                         / "scan_seams.jsonl").open(encoding="utf-8")]
    by = {}
    for r in seam_rows:
        by.setdefault((r["symbol"], r["interval"]), []).append(r)
    rows, both = [], {"both": 0, "step1_only": 0, "rule1_only": 0, "neither": 0}
    for (sym, iv), rs in sorted(by.items()):
        p = idx.get((sym, iv))
        if not p:
            continue
        s = _load(p, iv)
        px = [v for _, v in s]
        dates = [d for d, _ in s]
        _, touched = step1(px)
        touched = set(touched)
        for r in rs:
            try:
                i = dates.index(r["date"])
            except ValueError:
                continue
            _, fl = q4_repair(px, policy, i - 60, i + 61)
            fl = set(fl)
            s1 = i in touched
            # rule 1 "handles" an up/down print pair if it flags the print
            # bar: for a down-seam that closes a print, the print bar is i-1
            r1 = i in fl or (i - 1) in fl
            key = ("both" if s1 and r1 else "step1_only" if s1 else
                   "rule1_only" if r1 else "neither")
            both[key] += 1
            rows.append({"symbol": sym, "interval": iv, "date": r["date"],
                         "class_2026_10_08": r["class"], "step1": s1,
                         "rule1": r1})
    return {"summary": both, "rows": rows}


# ===========================================================================
# C. STEP 3 — FX triangulation on real cached legs
# ===========================================================================
def _usd_rate(ccy, idx, cache={}):
    """USD per one unit of ccy, {yyyy-mm-dd: value}, from a cached daily leg,
    with the leg's OWN seams listed (a leg with a seam is not a clean leg)."""
    if ccy in cache:
        return cache[ccy]
    if ccy == "USD":
        cache[ccy] = ("ONE", [], None)
        return cache[ccy]
    for sym, inv in ((f"{ccy}USD.FOREX", False), (f"USD{ccy}.FOREX", True)):
        p = idx.get((sym, "1d"))
        if p:
            s = _load(p, "1d")
            m = {d[:10]: (1 / v if inv else v) for d, v in s}
            px = [v for _, v in s]
            sm = [s[i][0][:10] for i in seams_of(px)]
            cache[ccy] = (m, sm, sym)
            return cache[ccy]
    cache[ccy] = (None, [], None)
    return cache[ccy]


def section_fx():
    idx = _cache_index()
    crosses = sorted(sym for (sym, iv) in idx if iv == "1d"
                     and sym.endswith(".FOREX") and len(sym.split(".")[0]) == 6
                     and "USD" not in sym)
    per, pooled_res, pooled_tri = {}, [], []
    for sym in crosses:
        pair = sym.split(".")[0]
        A, B = pair[:3], pair[3:]
        (ma, sa, la), (mb, sb, lb) = _usd_rate(A, idx), _usd_rate(B, idx)
        if ma is None or mb is None:
            per[sym] = {"legs": "not cached"}
            continue
        s = _load(idx[(sym, "1d")], "1d")
        def lv(m, d):
            return 1.0 if m == "ONE" else m.get(d)
        res, tri, missing, leg_seam_overlap = [], [], 0, []
        cross_seams = {s[i][0][:10] for i in seams_of([v for _, v in s])}
        for (d0, v0), (d1, v1) in zip(s, s[1:]):
            d0, d1 = d0[:10], d1[:10]
            a0, a1, b0, b1 = lv(ma, d0), lv(ma, d1), lv(mb, d0), lv(mb, d1)
            if None in (a0, a1, b0, b1):
                missing += 1
                continue
            rt = math.log((a1 / b1) / (a0 / b0))
            rc = math.log(v1 / v0)
            if d1 in sa or d1 in sb:
                leg_seam_overlap.append(d1)
            if d1 in cross_seams or d1 in sa or d1 in sb:
                continue
            res.append(abs(rc - rt))
            tri.append(abs(rt))
        res.sort()
        tri.sort()
        if not res:
            per[sym] = {"legs": f"{la}/{lb}", "aligned_days": 0, "missing": missing}
            continue
        q = lambda xs, f: xs[min(len(xs) - 1, int(f * len(xs)))]
        per[sym] = {
            "legs": f"{la}/{lb}", "aligned_days": len(res),
            "days_a_leg_lacks": missing,
            "leg_seam_dates": sorted(set(sa) | set(sb))[:6],
            "cross_dates_on_a_leg_seam": leg_seam_overlap[:6],
            "resid_median": round(q(res, 0.5), 5), "resid_p99": round(q(res, 0.99), 4),
            "resid_p999": round(q(res, 0.999), 4), "resid_max": round(res[-1], 4),
            "share_resid_gt_1pct": round(sum(r > 0.01 for r in res) / len(res), 4),
            "share_tri_move_gt_1pct": round(sum(t > FX_TRI_MOVE for t in tri) / len(tri), 4),
        }
        pooled_res += res
        pooled_tri += tri
    pooled_res.sort()
    pooled_tri.sort()
    q = lambda xs, f: xs[min(len(xs) - 1, int(f * len(xs)))]
    pooled = {"crosses": sum(1 for v in per.values() if v.get("aligned_days")),
              "days": len(pooled_res),
              "resid_p99": round(q(pooled_res, .99), 4),
              "resid_p9999": round(q(pooled_res, .9999), 4),
              "resid_max": round(pooled_res[-1], 4),
              "share_resid_gt_1pct": round(sum(r > .01 for r in pooled_res) / len(pooled_res), 4),
              "share_tri_move_gt_1pct": round(sum(t > .01 for t in pooled_tri) / len(pooled_tri), 4),
              "days_resid_gt_FX_DISC": sum(r > FX_DISC for r in pooled_res)}
    # PLANT: a x1000 vendor scale error on a random REAL day of each cross;
    # does each rule attribute it?  Proposal: |r_tri| < 1%.  Revised:
    # |r_cross - r_tri| > FX_DISC with both legs seam-free that day.
    det = {"proposal_tri_lt_1pct": 0, "revised_discrepancy": 0, "n": 0}
    for sym, v in per.items():
        if not v.get("aligned_days"):
            continue
        pair = sym.split(".")[0]
        (ma, sa, _), (mb, sb, _) = _usd_rate(pair[:3], idx), _usd_rate(pair[3:], idx)
        s = _load(idx[(sym, "1d")], "1d")
        rng = random.Random(zlib.crc32(f"fx|{sym}".encode()))
        for _ in range(40):
            k = rng.randint(1, len(s) - 1)
            d0, d1 = s[k - 1][0][:10], s[k][0][:10]
            lv = lambda m, d: 1.0 if m == "ONE" else m.get(d)
            a0, a1, b0, b1 = lv(ma, d0), lv(ma, d1), lv(mb, d0), lv(mb, d1)
            if None in (a0, a1, b0, b1):
                continue
            rt = math.log((a1 / b1) / (a0 / b0))
            rc = math.log(s[k][1] / s[k - 1][1]) + math.log(1000)
            det["n"] += 1
            det["proposal_tri_lt_1pct"] += abs(rt) < FX_TRI_MOVE
            det["revised_discrepancy"] += (abs(rc - rt) > FX_DISC
                                           and d1 not in sa and d1 not in sb)
    det = {k: (round(v / det["n"], 3) if k != "n" else v) for k, v in det.items()}
    # the real FX seams, read through both rules
    seams = []
    for r in (json.loads(l) for l in (ROOT / "artifacts" / "splice_seam_2026-10-08"
                                       / "scan_seams.jsonl").open(encoding="utf-8")):
        if r["symbol"].endswith(".FOREX") and r["interval"] in ("1d", "1d-ohlcv"):
            pair = r["symbol"].split(".")[0]
            entry = {k: r.get(k) for k in ("symbol", "interval", "prev_date", "date",
                                           "prev", "at", "implied_r", "inverse_pair_r",
                                           "triangulation")}
            ir = r.get("implied_r")
            entry["proposal_step3"] = ("vendor error" if ir is not None and abs(ir) < FX_TRI_MOVE
                                       else "no attribution")
            entry["revised_step3"] = ("vendor error" if ir is not None and
                                      abs(math.log(r["at"] / r["prev"]) - ir) > FX_DISC
                                      else "no attribution")
            if "USD" in pair:
                entry["note"] = "a USD pair: triangulation through USD legs is the pair itself; only the inverse pair can attribute"
            seams.append(entry)
    _out("fx.json", {"per_cross": per, "pooled_clean_days": pooled,
                     "planted_x1000_detection": det, "real_fx_seams": seams,
                     "thresholds": {"FX_DISC_log": FX_DISC, "FX_TRI_MOVE": FX_TRI_MOVE}})
    print("[C] pooled:", pooled)
    print("[C] planted x1000:", det)
    for e in seams:
        print("[C]", e["symbol"], e["interval"], e["date"], e["proposal_step3"], "|", e["revised_step3"], e.get("note", ""))


# ===========================================================================
# D. STEP 4 — identity
# ===========================================================================
def section_identity():
    ref = json.loads((CACHE / "kraken_reference_prices.json").read_text(encoding="utf-8"))
    pr = [(k, v) for k, v in ref["prices"].items() if v and v > 0]
    L = math.log(3.0)
    hits = tot = 0
    for i, (_, a) in enumerate(pr):
        for _, b in pr[i + 1:]:
            tot += 1
            hits += abs(math.log(a / b)) < L
    chance = hits / tot
    # truncate-on-last-match (step 4 as implementable: the venue snapshot is
    # CURRENT, so only the LAST price can be checked) vs a launch-date record
    bases = base_series()
    res = {}
    for name, seed, px in bases:
        for kind in ("genuine_crash", "collision"):
            rng = random.Random(zlib.crc32(f"{seed}|D|{kind}".encode()))
            n = len(px)
            s = rng.randint(int(0.3 * n), int(0.7 * n))
            if kind == "genuine_crash":
                f = math.exp(-rng.uniform(3.1, 4.0))
                rs = _rets(px)
                out, lp = list(px[:s]), math.log(px[s - 1]) + math.log(f)
                out.append(math.exp(lp))
                for r in rs[s:]:
                    lp += 1.5 * r
                    out.append(math.exp(lp))
                q, ref_px, launch = out, out, None
            else:
                drng = random.Random(seed ^ 0xD0)
                dr = _rets(px)
                drng.shuffle(dr)
                d = prices_from(dr[:s - 1], 1.0)
                fct = px[s] / d[-1] * math.exp(rng.choice([-1, 1]) * rng.uniform(3.2, 5.0))
                q = [v * fct for v in d] + px[s:]
                ref_px, launch = px[s:], s
            ref_v = judge(ref_px)
            # last price always matches the venue in both kinds (same asset at the end)
            pols = {
                "truncate_if_last_matches": q[seams_of(q)[-1]:] if seams_of(q) else q,
                "launch_record_exact": (q[launch:] if launch is not None else None),
                "launch_record_off_by_5": (q[launch + 5:] if launch is not None else None),
                "launch_record_early_by_5": (q[launch - 5:] if launch is not None else None),
            }
            for pn, out in pols.items():
                if out is not None and seams_of(out):
                    out = None
                v = "REFUSED" if out is None else judge(out)
                c = res.setdefault((kind, pn), dict(n=0, agree=0, false_pass=0, refused=0))
                c["n"] += 1
                c["agree"] += v == ref_v
                c["false_pass"] += v == "PASS" and ref_v != "PASS"
                c["refused"] += out is None
    table = {f"{k}|{p}": {**c, "agree": round(c["agree"] / c["n"], 3)} for (k, p), c in res.items()}
    # real crypto seam series: what step 4 (last-match) would do
    rows = []
    for r in (json.loads(l) for l in (ROOT / "artifacts" / "splice_seam_2026-10-08"
                                       / "scan_seams.jsonl").open(encoding="utf-8")):
        if r["symbol"].endswith(".CC") and r["interval"] == "1d":
            rows.append((r["symbol"], r["date"], r.get("identity"), r["class"]))
    _out("identity.json", {"venue_snapshot_fetched_on": ref["fetched_on"],
                           "venue_pairs": len(pr),
                           "chance_two_distinct_assets_within_3x": round(chance, 4),
                           "planted": table, "real_cc_daily_seams": rows})
    print(f"[D] chance a different asset sits within 3x of the venue price: {chance:.3f} over {len(pr)} pairs")
    for k, v in table.items():
        print("[D]", k, v)


# ===========================================================================
# E. COVERAGE — the revised pipeline over today's cache
# ===========================================================================
#: The hand register the proposal names. Dates are the VENDOR'S seam dates
#: read from the cache (2026-10-08 scan), not the world event dates — the
#: section pit shows why that difference matters. Ratios: published (VET
#: 1:100 read at origin 2026-10-08; BTT, SUN 1:1000 grade C, cited).
HAND = {"VET-USD.CC": [("2018-08-04", 1 / 100)],
        "BTT-USD.CC": [("2022-01-11", 1 / 1000)],
        "SUN-USD.CC": [("2021-06-18", 1 / 1000)],
        # MXN 1993-01-01, 1000 old pesos = 1 new peso, a WORLD date
        "USDMXN.FOREX": [("1993-01-01", 1 / 1000)]}
#: loop_background.TRUNCATE (hand launch dates) read as identity records.
LAUNCH = {"TON-USD.CC": "2021-08-01", "APT-USD.CC": "2022-10-19",
          "ARB-USD.CC": "2023-03-23"}


def revised_pipeline(sym, iv, s, ref_prices, idx, tol=TOLS["25pct"]):
    """Returns (verdict, steps_used, notes). verdict CLEAN / REPAIRED /
    REFUSED:<step>. Order: identity FIRST (a repair on another asset's bars
    is meaningless), then edge, prints (rule-1-equivalent revert test kept
    as the proposal's step 1 for comparability), matched records, FX
    discrepancy, refuse."""
    dates = [d for d, _ in s]
    px = [v for _, v in s]
    used, notes = [], []
    if sym.endswith(".CC"):
        base = sym.replace(".CC", "")
        rp = ref_prices.get(base)
        if rp and abs(math.log(px[-1] / rp)) > math.log(3.0):
            return "REFUSED:identity_last_mismatch", used, notes
        if sym in LAUNCH:
            k = next((i for i, d in enumerate(dates) if d[:10] >= LAUNCH[sym]), len(dates))
            dates, px = dates[k:], px[k:]
            used.append("launch_record")
    if not seams_of(px):
        return ("REPAIRED" if used else "CLEAN"), used, notes
    if seams_of(px)[0] == 1:
        dates, px = dates[1:], px[1:]
        used.append("edge_first")
    px2, t = step1(px)
    if t:
        used.append("print")
        px = px2
    for d, f in HAND.get(sym, []):
        i = next((j for j, dd in enumerate(dates) if dd[:10] >= d), None)
        if i is None or i == 0:
            continue
        rec = [(i, f)]
        _, flags = pol_matched(px, rec, tol)
        if flags:
            notes.append(f"record {d} x{1/f:g} disagrees with data")
        else:
            best = min(range(max(1, i - MATCH_WIN), min(len(px), i + MATCH_WIN + 1)),
                       key=lambda j: abs(math.log(px[j] / px[j - 1]) - math.log(f)))
            if resolution_starved(px[:best]):
                notes.append("pre-event segment resolution-starved")
                return "REFUSED:resolution", used, notes
            px = apply_at(px, best, f)
            used.append("record")
    if sym.endswith(".FOREX") and iv in ("1d", "1d-ohlcv"):
        pair = sym.split(".")[0]
        if "USD" not in pair:
            (ma, sa, _), (mb, sb, _) = _usd_rate(pair[:3], idx), _usd_rate(pair[3:], idx)
            for i in list(seams_of(px)):
                d0, d1 = dates[i - 1][:10], dates[i][:10]
                if ma is None or mb is None:
                    break
                lv = lambda m, d: 1.0 if m == "ONE" else m.get(d)
                a0, a1, b0, b1 = lv(ma, d0), lv(ma, d1), lv(mb, d0), lv(mb, d1)
                if None in (a0, a1, b0, b1) or d1 in sa or d1 in sb:
                    continue
                rt = math.log((a1 / b1) / (a0 / b0))
                rc = math.log(px[i] / px[i - 1])
                if abs(rc - rt) > FX_DISC:
                    if resolution_starved(px[:i]):
                        notes.append(f"pre-seam segment resolution-starved "
                                     f"(> {RESOLUTION_MAX_ZERO_SHARE:.0%} unchanged closes)")
                        return "REFUSED:resolution", used, notes
                    px = apply_at(px, i, math.exp(rc - rt))
                    used.append("fx_triangulation")
    if seams_of(px):
        return "REFUSED:unexplained", used, notes
    return "REPAIRED", used, notes


def section_coverage():
    idx = _cache_index()
    ref = json.loads((CACHE / "kraken_reference_prices.json").read_text(encoding="utf-8"))["prices"]
    seam_rows = [json.loads(l) for l in (ROOT / "artifacts" / "splice_seam_2026-10-08"
                                         / "scan_seams.jsonl").open(encoding="utf-8")]
    series = sorted({(r["symbol"], r["interval"]) for r in seam_rows})
    passes = [json.loads(l) for l in (ROOT / "data" / "loop_state" / "bg_passes.jsonl").open(encoding="utf-8")]
    pass_inst = sorted({p["instrument"] for p in passes})
    traded = ["BTC-USD.CC", "XRP-USD.CC"]
    out, counts = [], {}
    for sym, iv in series:
        p = idx.get((sym, iv))
        if not p:
            continue
        s = _load(p, iv)
        v, used, notes = revised_pipeline(sym, iv, s, ref, idx)
        counts[v] = counts.get(v, 0) + 1
        for u in used:
            counts["step:" + u] = counts.get("step:" + u, 0) + 1
        out.append({"symbol": sym, "interval": iv, "verdict": v, "steps": used,
                    "notes": notes, "passing": sym in pass_inst,
                    "traded": sym in traded})
    seam_syms = {sym for sym, _ in series}
    exposure = {"pass_rows": len(passes), "pass_cells": len({(p["instrument"], p["family"]) for p in passes}),
                "pass_instruments": pass_inst,
                "pass_instruments_with_a_seam": sorted(set(pass_inst) & seam_syms),
                "traded_with_a_seam": sorted(set(traded) & seam_syms)}
    _out("coverage.json", {"counts": counts, "series": out, "exposure": exposure,
                           "records_available_today": {"hand": HAND, "launch": LAUNCH,
                                                       "eodhd_splits_cached": False}})
    print("[E]", counts)
    print("[E]", exposure)
    for r in out:
        if r["verdict"] != "REFUSED:unexplained" or r["passing"]:
            print("[E]", r["symbol"], r["interval"], r["verdict"], r["steps"], r["notes"])


# ===========================================================================
# F. POINT-IN-TIME — the two owners, and double adjustment
# ===========================================================================
def section_pit():
    from adaptive_apex.data_vendors.base import CanonicalBar, CorporateAction as VCA
    from adaptive_apex.data_vendors.pit_reconstructor import reconstruct
    from adaptive_apex.runtime import corporate_actions as ca
    res = {}
    # 1. the two owners disagree on WHEN a record is usable
    rec_rt = ca.CorporateAction(instrument_id="GOOGL.US",
                                action_type=ca.CorporateActionType.SPLIT,
                                effective_date=date(2022, 7, 18),
                                recorded_at=date(2026, 10, 9),   # fetched today
                                source="EODHD splits feed (hypothetical fetch today)",
                                ratio=20.0)
    reg = ca.CorporateActionRegistry([rec_rt])
    known_2023 = reg.actions_for("GOOGL.US", as_of=date(2022, 7, 18), known_by=date(2023, 1, 1))
    res["corporate_actions_known_by_2023"] = len(known_2023)
    # 2. pit_reconstructor applied to the cache AS IT IS (adjusted closes)
    s = _load(CACHE / "GOOGL_US_daily.csv", "1d")
    bars = [CanonicalBar(symbol="GOOGL.US", date=date.fromisoformat(d[:10]), open=v, high=v,
                         low=v, close=v, adjusted_close=v, volume=0.0, source_vendor="cache")
            for d, v in s]
    act = [VCA(symbol="GOOGL.US", ex_date=date(2022, 7, 18), action_type="split",
               split_factor=20.0, dividend_amount=None, source_vendor="EODHD")]
    out = reconstruct("GOOGL.US", date(2023, 1, 1), bars, act)
    pxo = [b.adjusted_close for b in out]
    pxi = [b.close for b in out]
    res["googl_daily_seams_before"] = len(seams_of(pxi))
    res["googl_daily_seams_after_pit"] = len(seams_of(pxo))
    k = next(i for i, b in enumerate(out) if b.date >= date(2022, 7, 18))
    res["googl_daily_jump_at_split_before"] = round(math.log(pxi[k] / pxi[k - 1]), 4)
    res["googl_daily_jump_at_split_after_pit"] = round(math.log(pxo[k] / pxo[k - 1]), 4)
    res["pit_reads_recorded_at"] = False
    # 3. the GOOGL raw close (ohlcv `close`) — where a record IS the remedy
    so, _ = read_series(CACHE / "GOOGL_US_ohlcv.csv", "close")
    braw = [CanonicalBar(symbol="GOOGL.US", date=date.fromisoformat(d[:10]), open=v, high=v,
                         low=v, close=v, adjusted_close=v, volume=0.0, source_vendor="cache")
            for d, v in so]
    outr = reconstruct("GOOGL.US", date(2023, 1, 1), braw, act)
    res["googl_raw_seams_before"] = len(seams_of([b.close for b in outr]))
    res["googl_raw_seams_after_pit"] = len(seams_of([b.adjusted_close for b in outr]))
    # 4. the matched rule on the same two series
    dd = [d for d, _ in s]
    i = next(j for j, d in enumerate(dd) if d[:10] >= "2022-07-18")
    _, fl = pol_matched([v for _, v in s], [(i, 1 / 20)], TOLS["25pct"])
    res["matched_rule_on_adjusted_daily"] = "record NOT applied: " + str(fl[:1]) if fl else "applied"
    dd2 = [d for d, _ in so]
    i2 = next(j for j, d in enumerate(dd2) if d[:10] >= "2022-07-18")
    q2, fl2 = pol_matched([v for _, v in so], [(i2, 1 / 20)], TOLS["25pct"])
    res["matched_rule_on_raw_close"] = ("applied, no seam left" if q2 is not None
                                        else f"not clean: flags {fl2[:1]}")
    # 5. back-adjusting by an EXACT ratio is a constant on the pre segment:
    # every return inside a window that excludes the event is unchanged, so a
    # record dated after the window cannot move a scale-free verdict.
    bases = base_series()[:32]
    same = 0
    for _, _, px in bases:
        w = px[:1500]
        same += judge(w) == judge([v * 1000 for v in w])
    res["scale_invariance_of_verdict"] = f"{same}/{len(bases)}"
    # 6. USDMXN: the hand record at its WORLD date vs the vendor's seam date
    su = _load(CACHE / "USDMXN_FOREX_daily.csv", "1d")
    pu = [v for _, v in su]
    du = [d for d, _ in su]
    i93 = next(j for j, d in enumerate(du) if d[:10] >= "1993-01-01")
    naive = apply_at(pu, i93, 1 / 1000)
    res["usdmxn_seams_before"] = [du[j] for j in seams_of(pu)]
    res["usdmxn_seams_after_naive_1993_record"] = [du[j] for j in seams_of(naive)]
    _, flu = pol_matched(pu, [(i93, 1 / 1000)], TOLS["25pct"])
    res["usdmxn_matched_rule"] = "record NOT applied (no 1000x jump within 3 bars of 1993-01-01)" if flu else "applied"
    _out("pit.json", res)
    for k, v in res.items():
        print("[F]", k, "=", v)


# ===========================================================================
# G. MXNZAR — the four passes
# ===========================================================================
def section_mxnzar():
    import scripts.run_specifications as rs
    from adaptive_apex.research.holdout import boundary_for_dated
    from adaptive_apex.research.deflated_sharpe import probabilistic_sharpe
    idx = _cache_index()
    s = _load(CACHE / "MXNZAR_FOREX_daily.csv", "1d")
    seam_i = next(i for i, (d, _) in enumerate(s) if d >= "2025-05-02")
    (mm, _, _), (mz, _, _) = _usd_rate("MXN", idx), _usd_rate("ZAR", idx)
    tri = [(d, mm[d[:10]] / mz[d[:10]]) for d, _ in s if d[:10] in mm and d[:10] in mz]
    tri_map = dict(tri)
    r = {}
    pre = [v for _, v in s[:seam_i]]
    r["bars_total"] = len(s)
    r["seam_date"] = s[seam_i][0]
    r["pre_seam_bars"] = seam_i
    r["post_seam_bars"] = len(s) - seam_i
    r["pre_distinct_levels"] = len(set(pre))
    pr = _rets(pre)
    r["pre_share_zero_returns"] = round(sum(x == 0 for x in pr) / len(pr), 4)
    r["pre_mean_abs_nonzero_return"] = round(statistics.mean(abs(x) for x in pr if x), 4)
    # step-3 repair (scale the pre segment to the triangulated return)
    d0, d1 = s[seam_i - 1][0], s[seam_i][0]
    rt = math.log(tri_map[d1] / tri_map[d0])
    f = math.exp(math.log(s[seam_i][1] / s[seam_i - 1][1]) - rt)
    rep = [(d, v * f) if i < seam_i else (d, v) for i, (d, v) in enumerate(s)]
    r["repair_factor"] = round(f, 2)
    # how close is the repaired series to the asset's true history?
    def corr(a, b):
        ma_, mb_ = statistics.mean(a), statistics.mean(b)
        num = sum((x - ma_) * (y - mb_) for x, y in zip(a, b))
        den = math.sqrt(sum((x - ma_) ** 2 for x in a) * sum((y - mb_) ** 2 for y in b))
        return num / den if den else float("nan")
    for label, lo, hi in (("pre", 1, seam_i), ("post", seam_i + 1, len(s))):
        a, b = [], []
        for i in range(lo, hi):
            dd0, dd1 = rep[i - 1][0], rep[i][0]
            if dd0 in tri_map and dd1 in tri_map:
                a.append(math.log(rep[i][1] / rep[i - 1][1]))
                b.append(math.log(tri_map[dd1] / tri_map[dd0]))
        r[f"{label}_return_corr_repaired_vs_triangulated"] = round(corr(a, b), 4)
        r[f"{label}_days_compared"] = len(a)
        lv = [abs(math.log(rep[i][1] / tri_map[rep[i][0]])) for i in range(lo, hi)
              if rep[i][0] in tri_map]
        r[f"{label}_level_gap_median_log"] = round(statistics.median(lv), 4)
    # holdout boundary as the loop computes it (labels filter ignored: it
    # drops ~0.2-0.3% of bars, measured in loop_background's own comment)
    dated = [(d, 0.0) for d, _ in s[rs.WARMUP:]]
    b = boundary_for_dated(dated)
    r["holdout_first_date"] = dated[b.index][0]
    r["holdout_bars"] = len(dated) - b.index
    r["holdout_spans_seam"] = dated[b.index][0] < s[seam_i][0]
    r["holdout_bars_before_seam"] = sum(1 for d, _ in dated[b.index:] if d < s[seam_i][0])
    # the two strategies, on each version of the series
    specs = {"stretch_reversion": {"N": 20, "k": 2.0},
             "stoch_rsi": {"n": 14, "lower": 0.2, "upper": 0.8}}
    versions = {"vendor_raw": s, "step3_repaired": rep, "triangulated": tri,
                "post_seam_only": s[seam_i:]}
    COST = 0.0060   # round trip, a priori: 2 x ~29.25 bps registered spread + commission
    runs = {}
    for fam, params in specs.items():
        for vn, ser in versions.items():
            if len(ser) < rs.WARMUP + 504 - 252:
                runs[f"{fam}|{vn}"] = {"bars": len(ser), "verdict": "UNTESTABLE: below the 504-bar daily floor"}
                continue
            out = {}
            for cn, c in (("gross", 0.0), ("net60bps", COST)):
                rets = rs.single_returns({"X": ser}, fam, params, c)
                dt = [(ser[i][0], rets[i - rs.WARMUP]) for i in range(rs.WARMUP, len(ser))]
                bb = boundary_for_dated(dt)
                held = [x for _, x in dt[bb.index:]]
                dev = [x for _, x in dt[:bb.index]]
                def sh(xs):
                    m = statistics.mean(xs)
                    sd = statistics.pstdev(xs)
                    return (m / sd * math.sqrt(252)) if sd > 0 else 0.0
                n = len(held)
                m = statistics.mean(held)
                sd = statistics.pstdev(held)
                if sd > 0:
                    sk = sum((x - m) ** 3 for x in held) / n / sd ** 3
                    ku = sum((x - m) ** 4 for x in held) / n / sd ** 4
                    psr = probabilistic_sharpe(sharpe=m / sd, threshold=0.0, observations=n,
                                               skewness=sk, kurtosis=ku)
                else:
                    psr = None
                out[cn] = {"dev_sharpe_ann": round(sh(dev), 3), "holdout_sharpe_ann": round(sh(held), 3),
                           "holdout_psr": round(psr, 4) if psr is not None else None,
                           "holdout_bars": n, "holdout_first": dt[bb.index][0]}
            runs[f"{fam}|{vn}"] = {"bars": len(ser), **out}
    r["strategy_runs"] = runs
    r["cost_basis"] = "0.0060 round trip, a priori: two sides of the registry's 29.25 bps Corwin-Schultz MXNZAR spread plus commission, rounded; gross shown beside it"
    _out("mxnzar.json", r)
    for k, v in r.items():
        if k != "strategy_runs":
            print("[G]", k, "=", v)
    for k, v in runs.items():
        print("[G]", k, json.dumps(v))


# ===========================================================================
# H. DATE ALIGNMENT and RESOLUTION — found while testing step 3
# ===========================================================================
def section_alignment():
    """Which lag of the USD-leg triangulation a cross's daily returns track
    (since 2018), and which daily series are resolution-starved."""
    idx = _cache_index()
    C = {}
    def ser(sym, inv=False):
        if (sym, inv) not in C:
            C[(sym, inv)] = {d[:10]: (1 / v if inv else v) for d, v in _load(idx[(sym, "1d")], "1d")}
        return C[(sym, inv)]
    def corr(p, q):
        mp, mq = statistics.mean(p), statistics.mean(q)
        den = math.sqrt(sum((a - mp) ** 2 for a in p) * sum((b - mq) ** 2 for b in q))
        return sum((a - mp) * (b - mq) for a, b in zip(p, q)) / den if den else float("nan")
    counts = {"aligned": 0, "late_by_1": 0, "early_by_1": 0, "unclear": 0}
    rows = []
    for (sym, iv), p in sorted(idx.items()):
        if iv != "1d" or not sym.endswith(".FOREX") or "USD" in sym or len(sym.split(".")[0]) != 6:
            continue
        pr = sym.split(".")[0]
        try:
            A, B = ser("USD" + pr[:3] + ".FOREX", True), ser("USD" + pr[3:] + ".FOREX", True)
        except KeyError:
            continue
        s = {d[:10]: v for d, v in _load(p, "1d")}
        ds = sorted(d for d in s if d in A and d in B and d >= "2018-01-01")
        if len(ds) < 300:
            continue
        rc = [math.log(s[b] / s[a]) for a, b in zip(ds, ds[1:])]
        rt = [math.log((A[b] / B[b]) / (A[a] / B[a])) for a, b in zip(ds, ds[1:])]
        c0, cp, cm = corr(rc, rt), corr(rc[1:], rt[:-1]), corr(rc[:-1], rt[1:])
        k = ("aligned" if c0 > 0.7 else "late_by_1" if cp > 0.7 else
             "early_by_1" if cm > 0.7 else "unclear")
        counts[k] += 1
        rows.append({"symbol": sym, "class": k, "lag0": round(c0, 3),
                     "lag_plus1": round(cp, 3), "lag_minus1": round(cm, 3)})
    _out("fx_date_alignment.json", {
        "basis": "daily returns since 2018-01-01, cross vs 1/USD-base legs; class by which lag correlates > 0.7 (a priori)",
        "counts": counts, "crosses": rows})
    print("[H] alignment:", counts)
    flagged, n = [], 0
    for (sym, iv), p in sorted(idx.items()):
        if iv != "1d":
            continue
        px = [v for _, v in _load(p, iv)]
        if len(px) < 300:
            continue
        n += 1
        r = [0 if b == a else 1 for a, b in zip(px, px[1:])]
        c = sum(r[:252])
        worst = 1 - c / 252
        for i in range(252, len(r)):
            c += r[i] - r[i - 252]
            worst = max(worst, 1 - c / 252)
        if worst > RESOLUTION_MAX_ZERO_SHARE:
            flagged.append((sym, round(1 - sum(r) / len(r), 3), round(worst, 3), len(px)))
    _out("resolution_census.json", {
        "basis": "share of zero daily returns, whole series and worst rolling 252-bar window; flag > 0.5 chosen a priori",
        "flagged": flagged, "n": n})
    print("[H] resolution-starved somewhere:", len(flagged), "of", n)


SECTIONS = {"alignment": section_alignment, "attribution": section_attribution, "prints": section_prints,
            "fx": section_fx, "identity": section_identity,
            "coverage": section_coverage, "pit": section_pit,
            "mxnzar": section_mxnzar}

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "all":
        for fn in SECTIONS.values():
            fn()
    elif cmd in SECTIONS:
        SECTIONS[cmd]()
    else:
        raise SystemExit(f"unknown section {cmd!r}; one of {list(SECTIONS)} or all")
