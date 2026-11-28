"""F72 / CL-227 gate — the venue fill capture as a standing loop whose RUN
RECORD is the book's coverage, never the fills themselves.

Pre-registered in `research/R-F72-fill-capture-schedule.md` §0 before this
ran. Planted venues only (no network, no credential): the code under test is
the SHIPPED `connectors/fill_capture.coverage_for` / `capture_once`,
`connectors/venue_telemetry.fetch_kraken_fills` (with an injected venue) and
`testing/venue_book.read_book`. Every plant is the shipped reader with ONE
rule made wrong — the rule the estate ran before this fold — on the same
planted worlds as its twin. Nothing here writes a file except the record,
through `write_record`, and a scratch holding store under the system temp
directory for J5.

Legs (§0): J1 the quiet day, J2 a failed run never advances, J3 paging,
J4 the lookback hole, J5 idempotence and determinism, J6 cadence (recorded).

DETERMINISM: fixed seeds below plus the run day as the fresh seed; no clock
inside a rule. The planted calendar starts at the framework's grant.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.connectors import fill_capture as fc  # noqa: E402
from adaptive_apex.connectors.venue_telemetry import (  # noqa: E402
    VenueFill, attribute_fill, fetch_kraken_fills, fill_to_telemetry_row,
    hold_unattributed, normalise_kraken)
from adaptive_apex.testing.capital_framework import limits_for  # noqa: E402
from adaptive_apex.testing.venue_book import read_book  # noqa: E402

R24 = {
    "red": [
        "J1 coverage read off the fill rows' captured_on (the rule before F72): UNMEASURED on every quiet day",
        "J2 a failed (UNREACHABLE) run counted as covering: MEASURED with fills the store does not hold",
        "J3 a one-page TradesHistory read (the fetcher before F72): fills past the page lost",
        "J4 the venue's lookback ignored: MEASURED after a hole, the hole's fills never held",
    ],
    "green": [
        "J1 the shipped coverage_for over the run record: MEASURED on every quiet day with an OK run",
        "J2 the shipped reader: never MEASURED on a day whose fills the store does not hold",
        "J3 the shipped paged fetch_kraken_fills: every planted fill held",
        "J4 the shipped reader names the HOLE and refuses every later as-of",
    ],
    "same_path": ("each plant is the shipped read_book / coverage_for / fetcher with one rule made "
                  "wrong, on the same planted fill stream, run schedule and calendar as its twin"),
    "seeds": {"fixed": [7272, 7273], "fresh": "the run day"},
}

ARTIFACT_DIR = REPO / "artifacts" / "f72_fill_capture_2026-10-15"
ARTIFACT = ARTIFACT_DIR / "mc_f72_fill_capture.json"

GRANT = "2026-10-09"                       # config/capital_framework.yaml v1
DAYS = 120
WORLDS = 40
NOTIONAL_GBP = 4_000.0                     # a priori: pairs large enough to reach the rungs
RET_MEAN, RET_SD = -0.0015, 0.03           # a priori: a losing book, so rungs are crossed
P_FAIL = 0.2                               # J2: one run in five does not reach the venue
CAPTURE_H, CAPTURE_M = 23, 30              # the daily cycle's instant for J1/J2/J4
SYMBOL = "XXLMZGBP"                        # GBP-quoted: no rate needed, the bankroll's currency
#: a pair cut by a capture instant leaves its buy open: marked at cost, so no P&L is invented
MARKS = {SYMBOL: 1.0}


def _read(venue, day, fills, runs):
    return read_book(venue, day, fills=fills, runs=runs, marks=MARKS)

_T0 = datetime.strptime(GRANT, "%Y-%m-%d").replace(tzinfo=timezone.utc)


def _day(i: int) -> str:
    return (_T0 + timedelta(days=i)).date().isoformat()


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _epoch(day_i: int, h: int, m: int, s: float = 0.0) -> float:
    return (_T0 + timedelta(days=day_i, hours=h, minutes=m, seconds=s)).timestamp()


# ------------------------------------------------------------------ worlds

def world(rng: random.Random, venue: str) -> dict:
    """A fill stream: round-trip PAIRS (buy then sell 60 s later) at a Poisson
    daily rate, each pair's return N(RET_MEAN, RET_SD), P&L realised in cash."""
    lam = rng.uniform(0.05, 2.0)
    fills = []
    n = 0
    for d in range(DAYS):
        k = _poisson(rng, lam)
        for _ in range(k):
            t = _epoch(d, rng.randrange(24), rng.randrange(60), rng.random() * 60)
            r = rng.gauss(RET_MEAN, RET_SD)
            px_b = 1.0
            px_s = max(0.01, px_b * (1.0 + r))
            q = NOTIONAL_GBP / px_b
            n += 1
            fills.append({"venue": venue, "fill_id": f"P{n:05d}B", "symbol": SYMBOL,
                          "side": "buy", "executed_at": f"{t:.6f}", "quantity": q,
                          "price": px_b, "fee": 0.0})
            fills.append({"venue": venue, "fill_id": f"P{n:05d}S", "symbol": SYMBOL,
                          "side": "sell", "executed_at": f"{t + 60:.6f}", "quantity": q,
                          "price": px_s, "fee": 0.0})
    fills.sort(key=lambda f: float(f["executed_at"]))
    return {"lam": lam, "fills": fills}


def _poisson(rng: random.Random, lam: float) -> int:
    import math
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def schedule(rng: random.Random, venue: str, *, p_fail: float, outage=None) -> list:
    """One daily run record per day; failed with `p_fail`, or forced
    UNREACHABLE over the `outage` (start, length) block."""
    runs = []
    for d in range(DAYS):
        failed = rng.random() < p_fail
        if outage and outage[0] <= d < outage[0] + outage[1]:
            failed = True
        runs.append({"venue": venue, "captured_on": _day(d),
                     "captured_at": _iso(_epoch(d, CAPTURE_H, CAPTURE_M)),
                     "status": fc.UNREACHABLE if failed else fc.OK})
    return runs


def held_store(fills: list, runs: list, lookback_days) -> list:
    """What the capture would HOLD given the runs: a fill is held by the
    first OK run whose instant is at or after it and — for a bounded venue —
    within the lookback; `captured_on` is that run's day."""
    oks = [(datetime.strptime(r["captured_at"], "%Y-%m-%dT%H:%M:%SZ")
            .replace(tzinfo=timezone.utc).timestamp(), r["captured_on"])
           for r in runs if r["status"] == fc.OK]
    out = []
    for f in fills:
        t = float(f["executed_at"])
        for at, on in oks:
            if at >= t and (lookback_days is None or at - t <= lookback_days * 86_400):
                out.append(dict(f, captured_on=on))
                break
    return out


def _as_of(store: list, d: int) -> list:
    day = _day(d)
    return [f for f in store if f["captured_on"] <= day]


def truth_dd(fills: list, upto_epoch: float) -> float:
    """The book's drawdown from its grant peak on every fill at or before
    `upto_epoch` — the reader itself, fully covered."""
    sub = [dict(f, captured_on="2099-01-01") for f in fills if float(f["executed_at"]) <= upto_epoch]
    r = _read("kraken", _day(DAYS - 1), sub, [{"venue": "kraken", "captured_on": "2099-01-01",
                         "captured_at": "2099-01-01T00:00:00Z", "status": fc.OK}])
    assert r.state == "MEASURED", r.why
    return r.drawdown


# -------------------------------------------------------------------- legs

def leg_j1_j2(rng: random.Random, venue: str) -> dict:
    """J1 on an always-OK schedule; J2 on a failing one. Both per world."""
    out = {"J1_quiet_days": 0, "J1_twin_measured": 0, "J1_plant_unmeasured": 0,
           "J2_opps": 0, "J2_plant_red": 0, "J2_twin_measured_on_opps": 0,
           "J2_understatement": [], "worlds": 0}
    for _ in range(WORLDS):
        w = world(rng, venue)
        # J1 — every run OK
        runs_ok = schedule(rng, venue, p_fail=0.0)
        store = held_store(w["fills"], runs_ok, None)
        for d in range(DAYS):
            today = [f for f in store if f["captured_on"] == _day(d)]
            if today:
                continue                       # not a quiet day
            out["J1_quiet_days"] += 1
            st = _as_of(store, d)
            rr = runs_ok[:d + 1]
            twin = _read(venue, _day(d), st, rr)
            plant = _read(venue, _day(d), st, [])        # fills-only coverage
            out["J1_twin_measured"] += twin.state == "MEASURED"
            out["J1_plant_unmeasured"] += plant.state == "UNMEASURED"
        # J2 — one run in five fails
        runs = schedule(rng, venue, p_fail=P_FAIL)
        store = held_store(w["fills"], runs, None)
        lied = [dict(r, status=fc.OK) for r in runs]
        for d in range(DAYS):
            if runs[d]["status"] == fc.OK:
                continue
            at = _epoch(d, CAPTURE_H, CAPTURE_M)
            st = _as_of(store, d)
            held_ids = {f["fill_id"] for f in st}
            missing = [f for f in w["fills"] if float(f["executed_at"]) <= at
                       and f["fill_id"] not in held_ids]
            if not missing:
                continue
            out["J2_opps"] += 1
            plant = _read(venue, _day(d), st, lied[:d + 1])
            twin = _read(venue, _day(d), st, runs[:d + 1])
            out["J2_twin_measured_on_opps"] += twin.state == "MEASURED"
            if plant.state == "MEASURED":
                out["J2_plant_red"] += 1
                out["J2_understatement"].append(truth_dd(w["fills"], at) - plant.drawdown)
        out["worlds"] += 1
    u = out.pop("J2_understatement")
    out["J2_understatement_pp"] = {
        "n": len(u),
        "mean": round(100 * sum(u) / len(u), 3) if u else None,
        "max": round(100 * max(u), 3) if u else None,
        "share_over_1pp": round(sum(x > 0.01 for x in u) / len(u), 3) if u else None}
    return out


def leg_j3(rng: random.Random) -> dict:
    """A window of 250 fills behind a venue that pages at 100; the shipped
    fetcher follows the cursor, the one-page read (the capture before F72,
    default page 50) does not."""
    n = 250
    t0 = _epoch(0, 0, 0) + rng.random() * 1000
    trades = {f"TX{i:04d}": {"pair": SYMBOL, "type": "buy", "time": t0 + i, "vol": "1",
                             "price": "1", "cost": "1", "fee": "0.001"} for i in range(n)}

    def post(payload):
        rows = sorted(trades.items(), key=lambda kv: -float(kv[1]["time"]))
        lim = min(int(payload.get("limit", 50)), 100)
        off = int(payload.get("cursor") or 0)
        res = {"count": 0, "trades": dict(rows[off:off + lim])}
        if off + lim < len(rows) and payload.get("with_cursor") == "true":
            res["cursor"] = {"next": str(off + lim)}
        return {"error": [], "result": res}
    twin = fetch_kraken_fills(api_key="k", api_secret="s", nonce=1, post=post)
    plant = normalise_kraken(post({"nonce": "1"})["result"]["trades"])
    return {"J3_planted": n, "J3_twin_held": len(twin), "J3_plant_held": len(plant),
            "J3_plant_red": len(plant) < n, "J3_twin_ok": len(twin) == n}


def leg_j4(rng: random.Random) -> dict:
    """IBKR-like venue, lookback 7: an outage of 8-20 days then OK runs."""
    venue = "ibkr"
    out = {"J4_worlds": 0, "J4_opps": 0, "J4_plant_red": 0, "J4_twin_named_hole": 0,
           "J4_plant_dd_error_pp": []}
    for _ in range(WORLDS):
        w = world(rng, venue)
        start, length = rng.randrange(10, 60), rng.randrange(8, 21)
        runs = schedule(rng, venue, p_fail=0.0, outage=(start, length))
        store = held_store(w["fills"], runs, fc.LOOKBACK_DAYS[venue])
        lost = [f for f in w["fills"] if f["fill_id"] not in {x["fill_id"] for x in store}]
        if not lost:
            continue                           # no fill fell in the hole: nothing to miss
        out["J4_worlds"] += 1
        for d in range(start + length, DAYS):
            st = _as_of(store, d)
            rr = runs[:d + 1]
            twin = _read(venue, _day(d), st, rr)
            as_kraken = [dict(f, venue="kraken") for f in st]
            plant = _read("kraken", _day(d), as_kraken, [dict(r, venue="kraken") for r in rr])   # lookback ignored
            if plant.state != "MEASURED" and twin.state != "UNMEASURED":
                continue
            out["J4_opps"] += 1
            out["J4_twin_named_hole"] += twin.state == "UNMEASURED" and "HOLE" in twin.why
            if plant.state == "MEASURED":
                out["J4_plant_red"] += 1
                at = _epoch(d, CAPTURE_H, CAPTURE_M)
                out["J4_plant_dd_error_pp"].append(
                    100 * abs(truth_dd([dict(f, venue="kraken") for f in w["fills"]], at)
                              - plant.drawdown))
    e = out.pop("J4_plant_dd_error_pp")
    out["J4_plant_dd_error_pp"] = {"n": len(e), "mean": round(sum(e) / len(e), 3) if e else None,
                                   "max": round(max(e), 3) if e else None}
    return out


def leg_j5(rng: random.Random) -> dict:
    """Capturing the same stream twice holds nothing new; the run record
    says so; the gate's own world generator is deterministic per seed."""
    w = world(rng, "kraken")
    vf = [VenueFill(venue="kraken", fill_id=f["fill_id"], symbol=SYMBOL, side=f["side"],
                    executed_at=f["executed_at"], quantity=f["quantity"], price=f["price"],
                    notional=f["quantity"] * f["price"], fee=0.0) for f in w["fills"][:40]]
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        kw = dict(fetchers={"kraken": lambda s: vf}, credentials_present={"kraken": True},
                  holding_path=t / "h.jsonl", telemetry_path=t / "t.jsonl",
                  runs_path=t / "r.jsonl", attribute=attribute_fill,
                  to_telemetry_row=fill_to_telemetry_row, hold=hold_unattributed)
        a = fc.capture_once(captured_on=GRANT, captured_at=f"{GRANT}T10:00:00Z", **kw)
        n1 = len(fc.read_rows(t / "h.jsonl"))
        b = fc.capture_once(captured_on=GRANT, captured_at=f"{GRANT}T11:00:00Z", **kw)
        n2 = len(fc.read_rows(t / "h.jsonl"))
        runs = len(fc.read_rows(t / "r.jsonl"))
    return {"J5_first_held": a[0].n_held_new, "J5_second_held": b[0].n_held_new,
            "J5_store_unchanged": n1 == n2 == len(vf), "J5_runs_recorded": runs,
            "J5_ok": a[0].n_held_new == len(vf) and b[0].n_held_new == 0 and n1 == n2 and runs == 2}


def leg_j6(rng: random.Random) -> dict:
    """Cadence, RECORDED: the share of rung crossings the hourly tester read
    sees the same day under an hourly capture against a daily one. The
    drawdown here is computed directly from the pairs' realised P&L (the
    reader is not what is measured, the latency is)."""
    L = limits_for("kraken", GRANT).loss_limit
    cap = limits_for("kraken", GRANT).capital_gbp
    rungs = (0.5, 0.75, 1.0)
    seen = {"hourly": 0, "daily": 0}
    lat = {"hourly": [], "daily": []}
    crossings = 0
    for _ in range(WORLDS):
        w = world(rng, "kraken")
        eq, peak, crossed = cap, cap, set()
        for f in w["fills"]:
            if f["side"] != "sell":
                continue
            t = float(f["executed_at"])
            eq += f["quantity"] * (f["price"] - 1.0)
            peak = max(peak, eq)
            frac = (peak - eq) / peak / L
            for r in rungs:
                if frac >= r and r not in crossed:
                    crossed.add(r)
                    crossings += 1
                    day_end = (int((t - _T0.timestamp()) // 86_400) + 1) * 86_400 + _T0.timestamp()
                    nxt_hour = (int(t // 3600) + 1) * 3600
                    if nxt_hour < day_end:
                        seen["hourly"] += 1
                    lat["hourly"].append((nxt_hour - t) / 3600)
                    day_start = day_end - 86_400
                    daily_at = day_start + CAPTURE_H * 3600 + CAPTURE_M * 60
                    if daily_at >= t:
                        seen["daily"] += 1
                        lat["daily"].append((daily_at - t) / 3600)
                    else:
                        lat["daily"].append((daily_at + 86_400 - t) / 3600)
    # J6b — POST-HOC, added after the first run (2026-10-16) and marked so:
    # the pre-registered "seen the same day" could not tell a 23:30 daily
    # capture from an hourly one (0.97 against 0.94), because it ignores the
    # READER's rule — `read_book` covers a day only once a run has happened
    # on it. What the consumer sees is the share of its hourly reads, as of
    # the day they are made, that find the book MEASURED. Deterministic by
    # construction and reported per cadence; the interval decision is read
    # off this and the latency, never off the refuted statistic.
    reads = 24 * DAYS
    hourly_measured = sum(1 for d in range(DAYS) for h in range(24) if h >= 1)   # a run at h:00 before a read at h:05
    daily_measured = sum(1 for d in range(DAYS) for h in range(24)
                         if (h, 5) >= (CAPTURE_H, CAPTURE_M))
    return {"J6_crossings": crossings,
            "J6_seen_same_day": {k: round(v / crossings, 3) if crossings else None
                                 for k, v in seen.items()},
            "J6_mean_latency_h": {k: round(sum(v) / len(v), 2) if v else None
                                  for k, v in lat.items()},
            "J6b_hourly_reads_measured": {"hourly": round(hourly_measured / reads, 3),
                                          "daily": round(daily_measured / reads, 3)}}


def run_seed(seed: int) -> dict:
    rng = random.Random(seed)
    out = {"seed": seed}
    out.update(leg_j1_j2(rng, "kraken"))
    out.update(leg_j3(rng))
    out.update(leg_j4(rng))
    out.update(leg_j5(rng))
    out.update(leg_j6(rng))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", default=None, help="the run day, YYYY-MM-DD (fresh seed)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    seeds = list(R24["seeds"]["fixed"])
    if a.fresh:
        fresh = int(a.fresh.replace("-", ""))
        if fresh in seeds:
            raise SystemExit(f"the fresh seed {fresh} equals a fixed seed: refused")
        seeds.append(fresh)
    per = {str(s): run_seed(s) for s in seeds}
    # J5 determinism: a second run of the first seed must reproduce it
    again = run_seed(seeds[0])
    deterministic = json.dumps(again, sort_keys=True) == json.dumps(per[str(seeds[0])], sort_keys=True)
    twins, plants = [], {}
    for s, r in per.items():
        twins += [
            (f"J1 twin MEASURED on every quiet day (seed {s})",
             r["J1_quiet_days"] > 0 and r["J1_twin_measured"] == r["J1_quiet_days"]),
            (f"J2 twin never MEASURED with fills missing (seed {s})",
             r["J2_opps"] > 0 and r["J2_twin_measured_on_opps"] == 0),
            (f"J3 paged fetch holds every fill (seed {s})", r["J3_twin_ok"]),
            (f"J4 twin names the HOLE on every later as-of (seed {s})",
             r["J4_opps"] > 0 and r["J4_twin_named_hole"] == r["J4_opps"]),
            (f"J5 idempotent capture (seed {s})", r["J5_ok"]),
        ]
    twins.append(("J5 the gate is deterministic (first seed re-run)", deterministic))
    plants = {
        "J1": {"opportunities": sum(r["J1_quiet_days"] for r in per.values()),
               "red": sum(r["J1_plant_unmeasured"] for r in per.values())},
        "J2": {"opportunities": sum(r["J2_opps"] for r in per.values()),
               "red": sum(r["J2_plant_red"] for r in per.values())},
        "J3": {"opportunities": len(seeds), "red": sum(r["J3_plant_red"] for r in per.values())},
        "J4": {"opportunities": sum(r["J4_opps"] for r in per.values()),
               "red": sum(r["J4_plant_red"] for r in per.values())},
    }
    for v in plants.values():
        v["RED"] = v["opportunities"] > 0 and v["red"] == v["opportunities"]
    j6 = {s: {"seen_same_day": r["J6_seen_same_day"], "mean_latency_h": r["J6_mean_latency_h"],
              "crossings": r["J6_crossings"],
              "hourly_reads_measured": r["J6b_hourly_reads_measured"]} for s, r in per.items()}
    green = all(ok for _, ok in twins) and all(v["RED"] for v in plants.values())
    rec = {"gate": "F72 fill capture as a standing loop; coverage is the run record",
           "verdict": "GREEN" if green else "RED", "seeds": seeds, "per_seed": per,
           "twins": [{"leg": n, "ok": ok} for n, ok in twins], "plants": plants,
           "J6_cadence": j6,
           "prereg": "research/R-F72-fill-capture-schedule.md section 0"}
    body = json.dumps(rec, sort_keys=True)
    rec["digest"] = hashlib.sha256(body.encode()).hexdigest()[:16]
    text = json.dumps(rec, indent=1, sort_keys=True) + "\n"
    n_plants = sum(v["RED"] for v in plants.values())
    print(f"{rec['verdict']}: twins {sum(ok for _, ok in twins)}/{len(twins)}, plants RED "
          f"{n_plants}/{len(plants)} ({sum(v['opportunities'] for v in plants.values())} plant "
          f"opportunities ran), digest {rec['digest']}")
    for n, ok in twins:
        if not ok:
            print("  TWIN FAILED:", n)
    for k, v in plants.items():
        print(f"  {k}: {v['red']}/{v['opportunities']} RED")
    for s, r in j6.items():
        print(f"  J6 seed {s}: crossings {r['crossings']}, seen same day {r['seen_same_day']}, "
              f"mean latency h {r['mean_latency_h']}, hourly reads MEASURED "
              f"{r['hourly_reads_measured']} (J6b, post-hoc)")
    for s, r in per.items():
        print(f"  J2 seed {s}: understatement pp {r['J2_understatement_pp']}; "
              f"J4 plant dd error pp {r['J4_plant_dd_error_pp']}")
    from adaptive_apex.governance.gate_report import write_record
    write_record(text, Path(a.out).resolve() if a.out else ARTIFACT)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
