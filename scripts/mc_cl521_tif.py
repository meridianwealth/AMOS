"""CL-521 / R-CL521-3 (iv): break-test the TIME-IN-FORCE of a live sub-day order.

    py -3.14 scripts/mc_cl521_tif.py [--seeds 521 1065 20261111] [--out DIR]

Asked by Hussain through amos-assistant, 2026-11-11: *"break test all 3 as i
think option 2 holds"*. Session A6 (F153), fork. Nothing is built on TIF by
this gate; it measures.

R24 — PRE-REGISTERED 2026-11-11, before the first run.

DATA (our own, read-only through `durable_replace.read_shared_text`): the
1-minute CLOSE stores under the live tree's minute cache folder for BTC-USD.CC,
EURUSD.FOREX and SPY.US, keyed by each minute's CLOSE instant, one week
(2026-10-26 to 2026-10-31). They carry CLOSES ONLY: no high, low, bid, ask or
size. The minute close is read as the MID. 15m bars are built from it at
:00/:15/:30/:45, so decisions and fills read one series.

DECISIONS: at every 15m bar close inside the venue's trading hours (SPY:
09:30-16:00 New York, and only where the exit decision is inside the same
session; EURUSD and BTC: every bar), a position of side s is opened and held
H = 4 bars. World (a) REVERSAL: s = -sign(last 15m return); world (b)
MOMENTUM: s = +sign. Every decision is its own entry and exit order
(overlapping trades are independent orders).

DELAY (the twin's): BTC 2 s (Kraken's measured publication lag, with 0 s
accept-to-fill); EURUSD and SPY 60 s (IBKR a priori). With minute closes the
order is SENT at the first minute close at or after decision plus delay, the
next minute for all three, the same for every option.

HALF-SPREAD h (the per-side crossing cost): the cost registry's per-side
`spread_bps` where registered (EURUSD 1.40; SPY 7.11, a one-sided 99% UPPER
BOUND); BTC is registered at 0.0, so h = 0.5 bps CHOSEN A PRIORI (Kraken
BTC/USD's touch spread is of that order). SPY is ALSO run at h = 0.20 bps,
a priori, because an upper bound flatters a resting limit (it earns h).
Venue commissions are EXCLUDED (equal across options on IBKR; on Kraken the
maker fee is lower than the taker fee, which favours limits; stated, not
modelled).

THE OPTIONS
(1) IOC with a 10 s deadline: fills at once at mid(send) * (1 + s h); never
    rests.
(2) DAY limit at the touch: a buy rests at mid(send) * (1 - h) (the bid), a
    sell at the ask. QUEUE (primary, pre-registered): BACK of the queue, so a
    rest fills only when the opposite touch reaches it, a later minute's mid
    with mid*(1+h) <= L (buy) or mid*(1-h) >= L (sell): the level traded
    THROUGH. Sensitivity "touch" (FRONT of the queue, favours limits): fills on
    any later minute with mid <= mid(send) (buy) / >= (sell). Fill at L.
    Cancelled at the session close: SPY 16:00 New York; EURUSD 17:00 New York;
    BTC the UTC day end (Kraken has no DAY; GTD is the analogue). An unfilled
    ENTRY is a MISSED trade. An unfilled EXIT is closed by IOC at the session
    close minute and charged h. Literal reading: an entry is NOT cancelled at
    the strategy's own exit decision; a fill after it is a stale entry, exited
    at once by the option's own exit order. Variant (2c), the sane design:
    the entry IS cancelled at the exit decision.
(3) GTC: the same limit, never cancelled: rests across closes (SPY fills only
    in regular hours) and weekends; at the data's end a resting order is
    closed by IOC. A rest that fills on the first minute after a non-trading
    gap fills at the better of L and the gap price (the honest gap fill).

CRITERIA, each against its own noise (seeded block bootstrap BY DAY, 2,000
resamples, 95%):
C1  IMPLEMENTATION SHORTFALL per decision, bps: ideal = s * ln(mid at exit
    decision / mid at entry decision) (zero delay, zero cost); actual = s *
    ln(exit fill / entry fill) if entered, else 0 (so a MISS costs its ideal).
    SF = ideal - actual. An option BEATS another only if the CI of the
    difference of mean SF excludes 0; otherwise TIE, and ties go to IOC.
C2  ADVERSE SELECTION (options 2, 3): mean ideal | entry filled  minus  mean
    ideal | all decisions, bps.
C3  STALENESS: share of fills more than one bar (15 min) after their send;
    share of fills after the first session close following the send.
C4  EXIT RISK: the 1st percentile of actual round-trip returns (entered
    trades), bps; the CI of its difference with IOC's.
OPTION 2 "HOLDS" on a world where C1 beats or ties IOC and C4 is not worse
than IOC's with a CI excluding 0. (Its C3 across-close share is 0 by
construction and is checked.)

THE GATE'S OWN INVARIANTS (synthetic worlds, 60 days, minute vol matched to
each symbol's own minute returns; seeds 521, 1065, 20261111):
G1  TWIN, a pure random walk: IOC's mean SF CI contains its expected 2h
    (accounting check).
G2  P3, a MOMENTUM world (drift in the momentum signal's direction), momentum
    rule: option 2 minus IOC C1 CI lies ABOVE 0 (the limit misses winners).
G3  P4, a MEAN-REVERTING world (transient AR(1) deviations), reversal rule:
    option 2 minus IOC C1 CI lies BELOW 0 (Harris and Hasbrouck 1996's case).
    If not, the simulation is biased against limits: RED.
G4  P1, a "limit" scored on its FILLS ONLY (misses dropped): in the P3 world
    its C1 is below the honest C1 with the CI of the difference excluding 0
    (the oracle reads it as overstating).
    AMENDMENT 1 (gate, after trial 1 RED on G4 alone, seed 521): G4 assumed
    the miss-dropping reading is BELOW the honest one. It read ABOVE (+3.15
    bps, CI 1.57 to 5.27): in the momentum world the FILLED trades' DAY exits
    rested to the session close and were forced out by IOC into the trend,
    costing more than the misses forgave. The direction is a property of the
    world, not of the fault. G4 now holds the fault's two observable effects:
    (i) the fills-only reading DIFFERS from the honest one, CI of the
    difference excluding 0, either sign; (ii) the MISSED decisions' mean
    ideal exceeds all decisions' mean ideal, CI above 0 (the limit misses the
    winners). No option-comparing criterion changed. Trial 1 is kept
    (trial1_RED file).
G5  P2, a weekend-gap world (FX-like, Friday 21:00 to Sunday 21:00 UTC shut,
    gap 3x the daily sd): GTC's across-close fill share has a CI above 0,
    DAY's is exactly 0, and GTC's C4 is worse than IOC's.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

UTC = dt.timezone.utc
NY = ZoneInfo("America/New_York")
LIVE = Path("C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
MIN_DIR = LIVE / "data" / "cache" / "minutes"
H_BARS = 4
BAR = 900
REPS = 2000
SYMBOLS = {"BTC-USD.CC": ("BTC-USD_CC_1m.csv", 0.5, 2, "utc_day"),
           "EURUSD.FOREX": ("EURUSD_FOREX_1m.csv", 1.40, 60, "fx"),
           "SPY.US": ("SPY_US_1m.csv", 7.11, 60, "us")}


# ── venues ────────────────────────────────────────────────────────────────

def _ny(t):
    return dt.datetime.fromtimestamp(t, UTC).astimezone(NY)


def tradable(venue, t):
    if venue == "us":
        n = _ny(t)
        if n.weekday() >= 5:
            return False
        m = n.hour * 60 + n.minute
        return 9 * 60 + 30 < m <= 16 * 60
    if venue in ("fx", "fxw"):
        d = dt.datetime.fromtimestamp(t, UTC)
        wd, m = d.weekday(), d.hour * 60 + d.minute
        if wd == 5 or (wd == 4 and m > 21 * 60) or (wd == 6 and m <= 21 * 60):
            return False
        return True
    return True


def session_end(venue, t):
    """The close of the session the instant t trades in (epoch s)."""
    if venue == "utc_day":
        d = dt.datetime.fromtimestamp(t - 1, UTC).date()
        return dt.datetime.combine(d + dt.timedelta(days=1), dt.time(), UTC).timestamp()
    if venue == "us":
        n = _ny(t - 1)
        return dt.datetime(n.year, n.month, n.day, 16, 0, tzinfo=NY).timestamp()
    # fx: 17:00 New York (synthetic weekend world uses 21:00 UTC)
    if venue == "fxw":
        d = dt.datetime.fromtimestamp(t - 1, UTC)
        e = dt.datetime(d.year, d.month, d.day, 21, 0, tzinfo=UTC)
        return (e if e.timestamp() >= t else e + dt.timedelta(days=1)).timestamp()
    n = _ny(t - 1)
    e = dt.datetime(n.year, n.month, n.day, 17, 0, tzinfo=NY)
    return (e if e.timestamp() >= t else e + dt.timedelta(days=1)).timestamp()


# ── data ──────────────────────────────────────────────────────────────────

def load_real(sym):
    from adaptive_apex.runtime.durable_replace import read_shared_text
    fn = SYMBOLS[sym][0]
    lines = read_shared_text(MIN_DIR / fn).splitlines()
    assert lines[0].strip() == "close_at,close", lines[0]
    ts, px = [], []
    for ln in lines[1:]:
        a, b = ln.split(",")
        ts.append(dt.datetime.strptime(a, "%Y-%m-%d %H:%M").replace(tzinfo=UTC).timestamp())
        px.append(float(b))
    return np.array(ts), np.array(px)


def synth(rng, venue, days, sigma, kind, p0=100.0):
    """Minute mids for `days` days; kind: walk | momentum | revert | weekend."""
    start = dt.datetime(2025, 1, 6, tzinfo=UTC).timestamp()        # a Monday
    ts = start + 60.0 * np.arange(1, days * 1440 + 1)
    trad = np.array([tradable(venue, t) for t in ts])
    keep = trad if venue in ("us",) else np.ones_like(trad)
    n = len(ts)
    eps = rng.standard_normal(n) * sigma
    if kind == "momentum":
        r = np.empty(n)
        for i in range(n):
            lb = r[max(0, i - 15):i].sum() if i else 0.0
            r[i] = eps[i] + 0.35 * sigma * math.copysign(1.0, lb) if lb else eps[i]
        eff = np.cumsum(r)
        mid = p0 * np.exp(eff)
    elif kind == "revert":
        eff = np.cumsum(eps * 0.5)
        u = np.empty(n)
        u[0] = 0.0
        for i in range(1, n):
            u[i] = 0.95 * u[i - 1] + rng.standard_normal() * sigma * 1.5
        mid = p0 * np.exp(eff + u)
    else:
        eff = np.cumsum(eps)
        if kind == "weekend":
            gap_days = 0
            prev = True
            for i in range(n):
                if trad[i] and not prev:
                    eff[i:] += rng.standard_normal() * 3 * sigma * math.sqrt(1440)
                    gap_days += 1
                prev = trad[i]
        mid = p0 * np.exp(eff)
    m = keep.astype(bool) if venue == "us" else (trad if venue == "fxw" else np.ones(n, bool))
    return ts[m], mid[m]


# ── the simulation ───────────────────────────────────────────────────────

def decisions(ts, mid, venue, rule):
    idx = {t: i for i, t in enumerate(ts)}
    out = []
    for i, t in enumerate(ts):
        if int(t) % BAR or not tradable(venue, t):
            continue
        j = idx.get(t - BAR)
        e = idx.get(t + H_BARS * BAR)
        if j is None or e is None or e + 1 >= len(ts) or i + 1 >= len(ts):
            continue
        if venue == "us" and t + H_BARS * BAR > session_end(venue, t + 1):
            continue
        r = math.log(mid[i] / mid[j])
        if r == 0:
            continue
        s = (1 if r > 0 else -1) * (1 if rule == "momentum" else -1)
        out.append((i, e, s))
    return out


def rest_fill(ts, mid, venue, send, side, h, until_t, queue, tradable_mask):
    """First fill of a resting limit sent at index `send`, side +1 buy / -1
    sell, valid while ts <= until_t: (index, price) or None."""
    L = mid[send] * (1 - side * h)
    hi = np.searchsorted(ts, until_t, side="right")
    if hi <= send + 1:
        return None
    seg = mid[send + 1:hi]
    if queue == "touch":
        hit = seg <= mid[send] if side > 0 else seg >= mid[send]
    else:
        hit = seg * (1 + h) <= L if side > 0 else seg * (1 - h) >= L
    hit &= tradable_mask[send + 1:hi]
    if not hit.any():
        return None
    k = send + 1 + int(np.argmax(hit))
    px = L
    if k > 0 and ts[k] - ts[k - 1] > 120:            # first minute after a gap
        gap_px = mid[k] * (1 + side * h)
        px = min(L, gap_px) if side > 0 else max(L, gap_px)
    return k, px


def simulate(ts, mid, venue, rule, h_bps, option, queue="through", gap_credit="honest"):
    h = h_bps / 1e4
    trad = np.array([tradable(venue, t) for t in ts])
    rows = []
    end_t = ts[-1]
    for i, e, s in decisions(ts, mid, venue, rule):
        ideal = s * math.log(mid[e] / mid[i])
        send = i + 1
        stale = cross = False
        if option == "ioc":
            ein, epx = send, mid[send] * (1 + s * h)
        else:
            if option == "gtc":
                until = end_t
            else:
                until = session_end(venue, ts[send])
                if option == "day_c":
                    until = min(until, ts[e])
            f = rest_fill(ts, mid, venue, send, s, h, until, queue, trad)
            if f is None:
                rows.append(dict(day=int(ts[i] // 86400), ideal=ideal, entered=False,
                                 actual=0.0, sf=ideal * 1e4, stale=False, cross=False))
                continue
            ein, epx = f
            if gap_credit == "limit":
                epx = mid[send] * (1 - s * h)
            stale |= ts[ein] - ts[send] > BAR
            cross |= ts[ein] > session_end(venue, ts[send])
        xsend = max(e + 1, ein + 1)
        if xsend >= len(ts):
            xsend = len(ts) - 1
        if option == "ioc":
            xpx = mid[xsend] * (1 - s * h)
        else:
            until = end_t if option == "gtc" else session_end(venue, ts[xsend])
            f = rest_fill(ts, mid, venue, xsend, -s, h, until, queue, trad)
            if f is None:
                ci = min(np.searchsorted(ts, until, side="right") - 1, len(ts) - 1)
                xpx = mid[ci] * (1 - s * h)
            else:
                xk, xpx = f
                stale |= ts[xk] - ts[xsend] > BAR
                cross |= ts[xk] > session_end(venue, ts[xsend])
        actual = s * math.log(xpx / epx)
        rows.append(dict(day=int(ts[i] // 86400), ideal=ideal, entered=True, actual=actual,
                         sf=(ideal - actual) * 1e4, stale=stale, cross=cross))
    return rows


# ── statistics (block bootstrap BY DAY; means from per-day sums) ─────────

def _days(rows, all_days):
    """Per-day sums: sf, n, ideal|filled, n filled, ideal all, cross|filled."""
    ix = {d: k for k, d in enumerate(all_days)}
    a = np.zeros((len(all_days), 6))
    for r in rows:
        k = ix[r["day"]]
        a[k, 0] += r["sf"]
        a[k, 1] += 1
        a[k, 4] += r["ideal"]
        if r["entered"]:
            a[k, 2] += r["ideal"]
            a[k, 3] += 1
            a[k, 5] += r["cross"]
    return a


def _picks(rng, ndays, reps=REPS):
    return rng.integers(0, ndays, (reps, ndays))


def _ci(vals, point):
    v = np.asarray(vals, float)
    v = v[~np.isnan(v)]
    lo, hi = (np.percentile(v, [2.5, 97.5]) if len(v) else (float("nan"),) * 2)
    return {"point": float(point), "lo": float(lo), "hi": float(hi)}


def _mean_sf(a):
    return a[..., 0].sum(-1) / a[..., 1].sum(-1)


def _adverse(a):
    with np.errstate(invalid="ignore", divide="ignore"):
        return (a[..., 2].sum(-1) / a[..., 3].sum(-1) - a[..., 4].sum(-1) / a[..., 1].sum(-1)) * 1e4


def _cross(a):
    with np.errstate(invalid="ignore", divide="ignore"):
        return a[..., 5].sum(-1) / a[..., 3].sum(-1)


def boot1(picks, a, f):
    return _ci(f(a[picks]), f(a))


def boot2(picks, a, b, f):
    return _ci(f(a[picks]) - f(b[picks]), f(a) - f(b))


def mean_sf(rows):
    return float(np.mean([r["sf"] for r in rows])) if rows else float("nan")


def fills_only_sf(rows):
    x = [r["sf"] for r in rows if r["entered"]]
    return float(np.mean(x)) if x else float("nan")


def q01(rows):
    x = [r["actual"] * 1e4 for r in rows if r["entered"]]
    return float(np.percentile(x, 1)) if len(x) >= 20 else float("nan")


def boot_q01(rng, a_rows, b_rows, days, reps=400):
    ga = {d: [] for d in days}
    gb = {d: [] for d in days}
    for r in a_rows:
        ga[r["day"]].append(r)
    for r in b_rows:
        gb[r["day"]].append(r)
    vals = []
    for _ in range(reps):
        pick = rng.integers(0, len(days), len(days))
        aa = [r for k in pick for r in ga[days[k]]]
        bb = [r for k in pick for r in gb[days[k]]]
        vals.append(q01(aa) - q01(bb))
    return _ci(vals, q01(a_rows) - q01(b_rows))


def share(rows, k):
    f = [r for r in rows if r["entered"]]
    return float(np.mean([r[k] for r in f])) if f else float("nan")


def compare(rng, arms):
    """arms: {option: rows}, every option on the same decisions and days."""
    days = sorted({r["day"] for r in arms["ioc"]})
    A = {k: _days(v, days) for k, v in arms.items()}
    picks = _picks(rng, len(days))
    out = {}
    for k, rows in arms.items():
        out[k] = {"n": len(rows), "days": len(days),
                  "fill_rate": float(np.mean([r["entered"] for r in rows])),
                  "C1_sf_bps": boot1(picks, A[k], _mean_sf),
                  "C2_adverse_bps": None if k == "ioc" else boot1(picks, A[k], _adverse),
                  "C3_stale_share": share(rows, "stale"),
                  "C3_cross_close_share": boot1(picks, A[k], _cross),
                  "C4_q01_bps": q01(rows)}
        if k != "ioc":
            d = out[k]["C1_minus_ioc"] = boot2(picks, A[k], A["ioc"], _mean_sf)
            c4 = out[k]["C4_minus_ioc"] = boot_q01(rng, rows, arms["ioc"], days)
            out[k]["C1_verdict"] = ("BEATS IOC" if d["hi"] < 0 else
                                    "WORSE THAN IOC" if d["lo"] > 0 else "TIE (goes to IOC)")
            out[k]["holds"] = bool(d["lo"] <= 0 and not (c4["hi"] < 0))
    return out


OPTIONS = ("ioc", "day", "day_c", "gtc")


def run_world(rng, ts, mid, venue, rule, h, queue="through"):
    arms = {o: simulate(ts, mid, venue, rule, h, o, queue) for o in OPTIONS}
    return compare(rng, arms), arms


def gate(seed):
    rng = np.random.default_rng(seed)
    res = {"seed": seed}
    sig = {}
    for sym in SYMBOLS:
        t, p = load_real(sym)
        r = np.diff(np.log(p))[np.diff(t) == 60]
        sig[sym] = float(np.std(r))
    # G1 twin
    ts, mid = synth(rng, "utc_day", 60, sig["BTC-USD.CC"], "walk", 80000.0)
    rows = simulate(ts, mid, "utc_day", "reversal", 0.5, "ioc")
    days = sorted({r["day"] for r in rows})
    ci = boot1(_picks(rng, len(days)), _days(rows, days), _mean_sf)
    res["G1"] = {"ok": ci["lo"] <= 1.0 <= ci["hi"], "expected_bps": 1.0, "ci": ci}
    # G2 + G4 momentum world
    ts, mid = synth(rng, "fx", 60, sig["EURUSD.FOREX"], "momentum", 1.1)
    cmp_, arms = run_world(rng, ts, mid, "fx", "momentum", 1.40)
    d = cmp_["day"]["C1_minus_ioc"]
    res["G2"] = {"ok": d["lo"] > 0, "day_minus_ioc": d}
    dd = sorted({r["day"] for r in arms["day"]})
    A = _days(arms["day"], dd)
    F = _days([r for r in arms["day"] if r["entered"]], dd)
    pk = _picks(rng, len(dd))
    g4 = boot2(pk, F, A, _mean_sf)

    def _missed_edge(a):
        with np.errstate(invalid="ignore", divide="ignore"):
            nm = a[..., 1].sum(-1) - a[..., 3].sum(-1)
            im = a[..., 4].sum(-1) - a[..., 2].sum(-1)
            return (im / nm - a[..., 4].sum(-1) / a[..., 1].sum(-1)) * 1e4
    me = boot1(pk, A, _missed_edge)
    res["G4"] = {"ok": (g4["lo"] > 0 or g4["hi"] < 0) and me["lo"] > 0,
                 "fills_only_minus_honest": g4, "missed_minus_all_ideal_bps": me}
    # G3 mean-reverting world
    ts, mid = synth(rng, "fx", 60, sig["EURUSD.FOREX"], "revert", 1.1)
    cmp_, _ = run_world(rng, ts, mid, "fx", "reversal", 1.40)
    d = cmp_["day"]["C1_minus_ioc"]
    res["G3"] = {"ok": d["hi"] < 0, "day_minus_ioc": d}
    # G5 weekend world
    ts, mid = synth(rng, "fxw", 60, sig["EURUSD.FOREX"], "weekend", 1.1)
    cmp_, _ = run_world(rng, ts, mid, "fxw", "reversal", 1.40)
    gx = cmp_["gtc"]["C3_cross_close_share"]
    res["G5"] = {"ok": gx["lo"] > 0 and cmp_["day"]["C3_cross_close_share"]["point"] == 0.0
                 and cmp_["gtc"]["C4_q01_bps"] < cmp_["ioc"]["C4_q01_bps"],
                 "gtc_cross": gx, "day_cross": cmp_["day"]["C3_cross_close_share"]["point"],
                 "gtc_q01": cmp_["gtc"]["C4_q01_bps"], "ioc_q01": cmp_["ioc"]["C4_q01_bps"]}
    res["GREEN"] = all(res[k]["ok"] for k in ("G1", "G2", "G3", "G4", "G5"))
    return res


def real(seed):
    rng = np.random.default_rng(seed)
    out = {}
    for sym, (_, h, _d, venue) in SYMBOLS.items():
        ts, mid = load_real(sym)
        for rule in ("reversal", "momentum"):
            hs = [h] + ([0.20] if sym == "SPY.US" else [])
            for hh in hs:
                for q in ("through", "touch"):
                    key = f"{sym}|{rule}|h={hh}|{q}"
                    out[key], _ = run_world(rng, ts, mid, venue, rule, hh, q)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", default=[521, 1065, 20261111])
    ap.add_argument("--out", default=str(ROOT / "artifacts" / "mc_cl521_tif"))
    ap.add_argument("--tag", default="run")
    a = ap.parse_args(argv)
    from adaptive_apex.governance.gate_report import write_record
    gates = [gate(s) for s in a.seeds]
    ok = all(g["GREEN"] for g in gates)
    rec = {"gate": "mc_cl521_tif", "verdict": "GREEN" if ok else "RED",
           "gates": gates, "real": real(a.seeds[0])}
    Path(a.out).mkdir(parents=True, exist_ok=True)
    write_record(json.dumps(rec, indent=1, default=float) + "\n",
                 str(Path(a.out) / f"{a.tag}_2026-11-11.json"))
    for g in gates:
        print(g["seed"], {k: g[k]["ok"] for k in ("G1", "G2", "G3", "G4", "G5")})
    print("GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
