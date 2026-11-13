"""Gate for F80 (CL-280, CL-712): does a venue statement over a capture hole
make the IBKR book read the TRUTH, and does nothing short of it?

Planted worlds: the grant 2026-10-09 (the ruled framework, read through the
real `limits_for`), 60 days, the hourly capture OK except one outage of 8-20
days (longer than IBKR's 7-day reach, so a hole opens), round-trip pairs on
one GBP instrument at a Poisson rate of 0.05-2 a day, prices a random walk
(a priori, as F72's gate: N(-0.15%, 3%) a day on GBP 4,000 pairs). The
capture holds what the Web API's 7-day reach saw, in the API's own form; the
Flex statement is built from the same executions, stamped in New York time,
at the EXECUTION level with an ORDER row beside each.

TRUTH: the real reader over every fill with an unbroken run record.
SHIPPED: the real reader over the capture's fills plus the statement read by
`fill_backfill.parse_flex`, held by `fill_backfill.hold`, its window recorded.

Invariants:
  I1 after a covering statement, every reading is MEASURED and equals the truth
  I2 with a statement that stops short of the hole, no reading is MEASURED
"""
from __future__ import annotations

import json
import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.connectors import fill_backfill as fb      # noqa: E402
from adaptive_apex.testing import venue_book as vb            # noqa: E402

R24 = {
    "red": [
        "P1 the window recorded, the statement's fills not held: MEASURED and wrong (I1)",
        "P2 ORDER rows read as fills beside their EXECUTIONs: the book doubled (I1)",
        "P3 the book's day rule before CL-712 (epoch or the first ten characters): IBKR fills dropped (I1)",
        "P4 the book's side rule before CL-712 (only 'buy' is a buy): IBKR buys signed as sales (I1)",
        "P5 the window not clipped and stretched to the statement's whole period plus a day: "
        "a short statement read as covering (I2)",
    ],
    "green": ["the shipped parse, hold, backfill record, coverage and book: I1 and I2 on every world"],
    "same_path": ("each plant is the shipped arm with one rule made wrong, on the same planted "
                  "executions, run record and statement as the twin"),
    "seeds": {"fixed": [280, 712], "fresh": "the run day"},
}

GRANT = date(2026, 10, 9)
DAYS, WORLDS = 60, 20
ACCOUNT = "U0000001"
NY = ZoneInfo("America/New_York")
TOL = 1e-9


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def world(rng):
    t0 = datetime(GRANT.year, GRANT.month, GRANT.day, tzinfo=timezone.utc)
    out_start = rng.randint(3, 25)
    out_len = rng.randint(8, 20)
    runs, full = [], []
    for h in range(DAYS * 24):
        at = t0 + timedelta(hours=h)
        r = {"venue": "ibkr", "status": "OK", "captured_at": _iso(at), "captured_on": _iso(at)[:10]}
        full.append(r)
        if not (out_start * 24 <= h < (out_start + out_len) * 24):
            runs.append(r)
    rate, px, execs, k = rng.uniform(0.05, 2.0), 50.0, [], 0
    for d in range(DAYS - 1):
        for _ in range(_poisson(rng, rate)):
            a = t0 + timedelta(days=d, seconds=rng.randint(0, 86_000))
            b = a + timedelta(seconds=rng.randint(60, 3_000))
            q = round(4000 / px, 4)
            px2 = px * (1 + rng.gauss(-0.0015, 0.03))
            for at, side, p in ((a, "B", px), (b, "S", px2)):
                k += 1
                execs.append({"id": f"0000e0d5.{k:08x}.01.01", "at": at, "side": side,
                              "q": q, "px": round(p, 4), "fee": 3.0})
            px = px2
    last = t0 + timedelta(days=DAYS - 1)
    return {"runs": runs, "full": full, "execs": execs, "out": (out_start, out_len),
            "last": last, "mark": px}


def _poisson(rng, lam):
    n, p, L = 0, 1.0, pow(2.718281828459045, -lam)
    while True:
        p *= rng.random()
        if p <= L:
            return n
        n += 1


def api_row(e):
    return {"venue": "ibkr", "fill_id": e["id"], "symbol": "ISUS", "side": e["side"],
            "executed_at": e["at"].strftime("%Y%m%d-%H:%M:%S"), "quantity": e["q"],
            "price": e["px"], "fee": e["fee"], "quote_ccy": "GBP",
            "captured_on": _iso(e["at"])[:10]}


def captured(w):
    """What the hourly capture held: executions inside some OK run's reach."""
    ats = [datetime.strptime(r["captured_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
           for r in w["runs"]]
    out = []
    for e in w["execs"]:
        if any(timedelta(0) <= a - e["at"] <= timedelta(days=7) for a in ats[::24] + ats[-1:]):
            out.append(api_row(e))
    return out


def statement(w, from_d, to_d, *, order_rows=True):
    rows = []
    for e in w["execs"]:
        loc = e["at"].astimezone(NY)
        if not (from_d <= loc.date() <= to_d):
            continue
        a = {"accountId": ACCOUNT, "currency": "GBP", "symbol": "ISUS",
             "dateTime": loc.strftime("%Y%m%d;%H%M%S"), "quantity": e["q"] * (1 if e["side"] == "B" else -1),
             "tradePrice": e["px"], "ibCommission": -e["fee"],
             "buySell": "BUY" if e["side"] == "B" else "SELL", "ibExecID": e["id"],
             "levelOfDetail": "EXECUTION"}
        rows.append(a)
        if order_rows:
            rows.append({**a, "levelOfDetail": "ORDER", "ibExecID": ""})
    body = "".join("<Trade " + " ".join(f'{k}="{v}"' for k, v in r.items()) + " />" for r in rows)
    return (f'<FlexQueryResponse><FlexStatements count="1"><FlexStatement accountId="{ACCOUNT}" '
            f'fromDate="{from_d:%Y%m%d}" toDate="{to_d:%Y%m%d}" period="Custom" '
            f'whenGenerated="20261213;000000"><Trades>{body}</Trades></FlexStatement>'
            f"</FlexStatements></FlexQueryResponse>").encode()


def shipped(w, data, held, *, plant=None):
    read = fb.parse_flex(data, account_id=ACCOUNT)
    fills = list(held)
    if plant == "P2":
        fills += [api_row({**e, "id": e["id"] + "-order"}) for e in w["execs"]
                  if read.window_from <= _iso(e["at"]) <= read.window_to]
    if plant != "P1":
        seen = {r["fill_id"] for r in fills}
        for f in read.fills:
            if f.fill_id not in seen:
                fills.append({"venue": "ibkr", "fill_id": f.fill_id, "symbol": f.symbol,
                              "side": f.side, "executed_at": f.executed_at, "quantity": f.quantity,
                              "price": f.price, "fee": f.fee, "quote_ccy": read.quote_ccy[f.fill_id],
                              "captured_on": "2026-12-13"})
    row = fb.backfill_row(read, recorded_at="2026-12-13T00:00:00Z", origin="gate", n_held_new=0)
    if plant == "P5":
        f0 = date.fromisoformat(read.statement_from)
        row = {**row, "window_from": f"{(f0 - timedelta(days=30)).isoformat()}T00:00:00Z",
               "window_to": f"{(date.fromisoformat(read.statement_to) + timedelta(days=30)).isoformat()}T00:00:00Z"}
    return fills, [row]


def _old_day(executed_at):
    try:
        return datetime.fromtimestamp(float(executed_at), tz=timezone.utc).date().isoformat()
    except (TypeError, ValueError, OverflowError, OSError):
        s = str(executed_at or "")
        return s[:10] if len(s) >= 10 else None


def run(seeds):
    out = {"green": {"I1": 0, "I2": 0}, "plants_red": {}, "readings": 0, "worlds": 0,
           "hole_fills": 0, "max_plant_err_pp": {}}
    red = {p: 0 for p in ("P1", "P2", "P3", "P4", "P5")}
    err = {p: 0.0 for p in red}
    for seed in seeds:
        rng = random.Random(seed)
        for _ in range(WORLDS):
            w = world(rng)
            out["worlds"] += 1
            held = captured(w)
            out["hole_fills"] += len(w["execs"]) - len(held)
            start = GRANT - timedelta(days=2)
            end = w["last"].date()
            data = statement(w, start, end)
            os_, ol = w["out"]
            # stops BEFORE the hole: the hole runs from the last OK run before the
            # outage (day os_ - 1, 23:00) to the first OK run after it less 7 days
            short = statement(w, start, GRANT + timedelta(days=os_ - 1))
            marks = {"ISUS": w["mark"]}
            as_ofs = [(GRANT + timedelta(days=d)).isoformat() for d in range(os_ + ol + 1, DAYS - 1)]
            for as_of in as_ofs:
                out["readings"] += 1
                mk = {"ISUS": _mark_at(w, as_of)}
                truth = vb.read_book("ibkr", as_of, fills=[api_row(e) for e in w["execs"]],
                                     runs=w["full"], marks=mk)
                fills, bf = shipped(w, data, held)
                got = vb.read_book("ibkr", as_of, fills=fills, runs=w["runs"], backfills=bf, marks=mk)
                if not (got.state == vb.MEASURED and truth.state == vb.MEASURED
                        and abs(got.drawdown - truth.drawdown) <= TOL):
                    out["green"]["I1"] += 1
                fs, bs = shipped(w, short, held)
                if vb.read_book("ibkr", as_of, fills=fs, runs=w["runs"], backfills=bs,
                                marks=mk).state == vb.MEASURED:
                    out["green"]["I2"] += 1
                for p in red:
                    if p == "P5":
                        fs, bs = shipped(w, short, held, plant="P5")
                        r = vb.read_book("ibkr", as_of, fills=fs, runs=w["runs"], backfills=bs, marks=mk)
                        if r.state == vb.MEASURED:
                            red[p] += 1
                        continue
                    fs, bs = shipped(w, data, held, plant=p if p in ("P1", "P2") else None)
                    saved_day, saved_side = vb._day, dict(vb._SIDE)
                    try:
                        if p == "P3":
                            vb._day = _old_day
                        if p == "P4":
                            vb._SIDE.update({"b": -1.0, "s": -1.0})
                        r = vb.read_book("ibkr", as_of, fills=fs, runs=w["runs"], backfills=bs, marks=mk)
                    except Exception:
                        r = None
                    finally:
                        vb._day = saved_day
                        vb._SIDE.clear()
                        vb._SIDE.update(saved_side)
                    if r is not None and r.state == vb.MEASURED and abs(r.drawdown - truth.drawdown) > TOL:
                        red[p] += 1
                        err[p] = max(err[p], 100 * abs(r.drawdown - truth.drawdown))
    out["plants_red"] = {p: n > 0 for p, n in red.items()}
    out["plant_counts"] = red
    out["max_plant_err_pp"] = {p: round(v, 3) for p, v in err.items()}
    out["GREEN"] = all(v == 0 for v in out["green"].values()) and out["readings"] > 0
    out["PASS"] = out["GREEN"] and all(out["plants_red"].values())
    return out


def _mark_at(w, as_of):
    px = 50.0
    for e in w["execs"]:
        if _iso(e["at"])[:10] <= as_of:
            px = e["px"]
    return px


def main(argv=None) -> int:
    fresh = int(date.today().strftime("%Y%m%d"))
    res = {"fixed": run(R24["seeds"]["fixed"]), "fresh": run([fresh]), "fresh_seed": fresh}
    ok = res["fixed"]["PASS"] and res["fresh"]["PASS"]
    print(json.dumps(res, indent=1, default=str))
    print("PASS" if ok else "FAIL")
    if "--write" in (argv if argv is not None else sys.argv[1:]):
        from adaptive_apex.governance.gate_report import write_record
        out = REPO / "artifacts" / "f80_hole_backfill" / f"mc_f80_{date.today().isoformat()}.json"
        print(f"wrote {write_record(json.dumps(res, indent=1, default=str), out)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
