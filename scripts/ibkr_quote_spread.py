"""Quote-sampled spread from the broker's own bid/ask — the honest spread
for a liquid name, where every bar-based estimator has a noise floor of
tens of bps (ledger addendum 326: on planted worlds at 3% daily
volatility EDGE, Corwin-Schultz and Abdi-Ranaldo all read a 2-bps spread
as 15-100 bps). Research act of 2026-09-22.

WHAT IT DOES: for each symbol it resolves the contract id (configured
first, else secdef search), then takes N market-data snapshots (fields
31 last, 84 bid, 86 ask) spaced by an interval, through the SAME
normalisation the live adapter uses (`connectors.ibkr_adapter.
normalize_quote`), and records every sample and the per-symbol median,
p90 and count to data/health/ibkr_quote_spreads.jsonl. A sample with no
two-sided quote is recorded as such and never counted as a zero spread.

WHAT IT REFUSES: an unauthenticated session; a symbol that does not
resolve; sampling outside the window the caller states ~~(the script
does not know market hours; the operator runs it during the session and
the record carries the wall-clock stamp of each sample)~~ *(struck
2026-11-13, CL-287: each sample now carries its venue's session state at
the quote's own time, and only an in-session sample is counted; the
script still samples whenever it is run)*. It never places an order.

Usage:
  python scripts/ibkr_quote_spread.py --on 2026-09-23 --symbol AMD.US --symbol CHRW.US --samples 30 --interval-s 20
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from typing import Any, Dict, List, Optional

import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.connectors.ibkr_adapter import normalize_quote   # noqa: E402
from adaptive_apex.execution import spread_estimate as se          # noqa: E402
from scripts.ibkr_cost_preview import PreviewRefused, _num, parse_price, resolve_conid  # noqa: E402

CFG = os.path.join(REPO, "config", "system.yaml")
OUT = os.path.join(REPO, "data", "health", "ibkr_quote_spreads.jsonl")

#: The keepalive cadence, matching `connectors/ibkr_adapter.py`'s own 60s. Not
#: chosen here: one cadence for one venue, or the two drift apart.
TICKLE_EVERY_S = 60.0


#: IBKR field 6509, market-data availability. The FIRST character is the grade:
#: R realtime · D delayed · Z frozen · P snapshot · p consolidated-delayed-snapshot.
#: A trailing letter is the source (B book, b top-of-book), which does not bear on
#: whether the quote is live.
#:
#: ~~**ONLY `R` MAY BE COUNTED.**~~ *(Struck 2026-11-13, CL-287: the rule below
#: keyed on GRADE when the defect it guards is SESSION. A sample is now counted when
#: it is two-sided, graded realtime or delayed, and its venue's calendar is
#: tradeable at the stamp minus the grade's delay — `spread_estimate.quote_session`.
#: Frozen, snapshot and absent grades are still never counted; a realtime quote
#: before the open no longer is; the realtime statistic stays realtime-only.)*
#: On 2026-09-27 a Sunday snapshot of CHF/ZAR returned
#: bid 19.38010 / ask 19.91930 identical across six samples with both sizes a
#: placeholder `1M` — a closed-market indicative width of 274.4 bps against a
#: Roll-15m figure of 3.58. It was discarded because a human noticed the repetition.
#: This field would have caught it mechanically and was not being requested.
REALTIME_GRADE = "R"

#: 6509 joins the field list for that reason. 85/88 are the sizes: a placeholder
#: size is the other tell that a quote is not tradeable, and it costs nothing to
#: record it beside the grade.
SNAPSHOT_FIELDS = "31,84,85,86,88,6509"

GRADE_NAMES = {"R": "realtime", "D": "delayed", "Z": "frozen",
               "P": "snapshot", "p": "delayed snapshot"}


def grade_of(row: Dict[str, Any]) -> tuple:
    """(grade letter, human name) for one snapshot row, or ("", "not reported").

    **An absent 6509 is NOT read as realtime.** The venue not saying is the venue
    not saying, and treating silence as the best case is how a frozen quote becomes
    a measurement.
    """
    raw = str(row.get("6509") or "")
    if not raw:
        return "", "not reported"
    letter = raw[0]
    return letter, GRADE_NAMES.get(letter, f"unknown ({raw})")


def sample_once(session, base: str, conid: str, symbol: str, timeout: int,
                stamp: str, calendar=None) -> Dict[str, Any]:
    r = session.get(f"{base}/v1/api/iserver/marketdata/snapshot",
                    params={"conids": conid, "fields": SNAPSHOT_FIELDS},
                    timeout=timeout)
    r.raise_for_status()
    payload = r.json()
    # The shape is checked before it is indexed — `rows[0]` on a dict is the
    # `KeyError: 0` that stopped `resolve_conid` on 2026-09-27.
    if isinstance(payload, dict):
        raise PreviewRefused(
            f"{symbol}: the snapshot endpoint returned an OBJECT, not a list of "
            f"quotes: {str(payload)[:160]}")
    rows = payload if isinstance(payload, list) else []
    row = rows[0] if rows else {}
    bid, ask, last = _num(row.get("84")), _num(row.get("86")), _num(row.get("31"))
    q = normalize_quote(symbol, bid, ask, last, stamp)
    two_sided = bool(bid and ask and bid > 0 and ask > 0 and ask >= bid)
    grade, grade_name = grade_of(row)
    realtime = grade == REALTIME_GRADE
    # **COUNTED when the quote's OWN time is inside its venue's session** (CL-287):
    # two-sided, graded realtime or delayed, and the venue's calendar tradeable at
    # the stamp minus the grade's delay. Every other sample is recorded in full,
    # with the reason it was not counted.
    sess = se.quote_session(symbol, grade, stamp, calendar=calendar)
    counted = bool(two_sided and sess.in_session)
    # CL-805: field 31 may be a previous close (`C`) or a halted price (`H`);
    # `last` keeps the number it always held and `last_kind` says what it is.
    return {"stamp": stamp, "bid": bid, "ask": ask, "last": last,
            "last_kind": parse_price(row.get("31"))[1],
            "bid_size": row.get("88"), "ask_size": row.get("85"),
            "md_grade": grade, "md_grade_name": grade_name, "realtime": realtime,
            "spread_bps": (q["spread_bps"] if two_sided else None),
            "counted": counted,
            "count_reason": ("counted" if counted else
                             "one-sided" if not two_sided else sess.reason),
            "in_session": sess.in_session, "session_venue": sess.venue,
            "session_delay_minutes": sess.delay_minutes,
            "session_read_at": sess.read_at, "session_state": sess.state,
            "two_sided": two_sided, "raw": row}


def run(*, on: str, symbols: List[str], samples: int, interval_s: float, session,
        base: str, timeout: int, configured: Dict[str, str], out_path: str = OUT,
        sleep=time.sleep, clock=time.time) -> List[dict]:
    r = session.post(f"{base}/v1/api/iserver/auth/status", timeout=timeout)
    if r.status_code != 200 or not (r.json() or {}).get("authenticated"):
        raise PreviewRefused(f"session NOT authenticated (http {r.status_code}); "
                             f"log in at {base} first. Nothing written.")
    if samples < 1:
        raise PreviewRefused("samples must be at least 1")
    out = []
    conids = {s: resolve_conid(session, base, s, timeout, configured) for s in symbols}
    from adaptive_apex.runtime.session_calendar import build_default_session_calendar
    calendar = build_default_session_calendar()
    series: Dict[str, List[dict]] = {s: [] for s in symbols}

    # **THE RUN IS KEPT ALIVE AND A FAILURE KEEPS ITS DATA.** Both were learned on
    # 2026-09-29: a ten-minute run died on a 401 partway and every sample already
    # taken went out with the exception, because `raise_for_status` propagated
    # before the write. Ten minutes of live quotes, discarded.
    stopped_after = None
    stop_reason = ""
    last_tickle = clock()
    try:
        for i in range(samples):
            # `/tickle` is the documented keepalive for an idle iserver session —
            # `connectors/ibkr_adapter.py` says so and uses a 60s cadence. This
            # script did not tickle at all, so every run longer than the idle
            # timeout lost the session partway.
            if clock() - last_tickle >= TICKLE_EVERY_S:
                try:
                    session.get(f"{base}/v1/api/tickle", timeout=timeout)
                except Exception:           # a failed tickle is not a failed run
                    pass
                last_tickle = clock()
            stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(clock()))
            for s in symbols:
                series[s].append(
                    sample_once(session, base, conids[s][0], s, timeout, stamp,
                                calendar=calendar))
            if i < samples - 1:
                sleep(interval_s)
    except Exception as exc:
        # The samples taken so far are real measurements and are written. The
        # summary carries how far it got and why it stopped, so a partial run can
        # never be mistaken for a complete one.
        stopped_after = sum(len(v) for v in series.values())
        stop_reason = f"{type(exc).__name__}: {str(exc)[:200]}"

    for s in symbols:
        # The REALTIME statistic stays realtime-only (its consumers — the G17
        # band, the drift reader — read it as such); delayed counted samples get
        # their own statistic, folded exactly as `quote_rth_summary` folds them.
        sp = [x["spread_bps"] for x in series[s] if x.get("counted") and x.get("realtime")]
        dl = [x["spread_bps"] for x in series[s]
              if x.get("counted") and x.get("md_grade") == "D"]
        dstat = se.quote_statistics(dl)
        unknown = sorted({x["count_reason"] for x in series[s]
                          if x.get("two_sided") and not x.get("counted")
                          and x.get("session_state") is None
                          and x.get("md_grade") in se.QUOTE_GRADE_DELAY_MINUTES})
        row = {"run_on": on, "symbol": s, "conid": conids[s][0], "conid_source": conids[s][1],
               "samples": len(series[s]),
               "counted": sum(1 for x in series[s] if x.get("counted")),
               "counted_realtime": len(sp), "counted_delayed": len(dl),
               "count_rule": se.QUOTE_COUNT_RULE,
               "excluded_outside_session": sum(
                   1 for x in series[s] if x.get("two_sided") and not x.get("counted")
                   and x.get("session_state") is not None),
               "session_unknown": unknown,
               "delayed_median_spread_bps": dstat["median_spread_bps"],
               "delayed_p90_spread_bps": dstat["p90_spread_bps"],
               "delayed_min_spread_bps": dstat["min_spread_bps"],
               "two_sided": sum(1 for x in series[s] if x.get("two_sided")),
               "realtime": sum(1 for x in series[s] if x.get("realtime")),
               "grades": sorted({x.get("md_grade_name", "?") for x in series[s]}),
               "complete": stopped_after is None,
               "stopped_after_samples": stopped_after,
               "stop_reason": stop_reason,
               "median_spread_bps": (round(statistics.median(sp), 3) if sp else None),
               # F85 / CL-711: NEAREST-RANK, the convention the registered US p90 was
               # read at (spread_estimate.quote_rth_summary), now that the drift
               # reader compares this field with it; was sorted(sp)[int(0.9*(n-1))].
               "p90_spread_bps": (round(se._nearest_rank(sorted(sp), 0.9), 3) if sp else None),
               "min_spread_bps": (round(min(sp), 3) if sp else None),
               "series": series[s],
               "basis": "IBKR Client Portal API market-data snapshot, fields "
                        + SNAPSHOT_FIELDS + ", normalised by "
                        "connectors.ibkr_adapter.normalize_quote. A one-sided or "
                        "empty quote is recorded and never counted as zero. "
                        "Counting rule " + se.QUOTE_COUNT_RULE + ": a sample is "
                        "counted when two-sided, graded realtime or delayed "
                        "(field 6509), and its venue's calendar is tradeable at "
                        "the stamp minus the grade's delay (delayed: IBKR US 15 "
                        "min, no other venue); frozen, snapshot and absent grades "
                        "are never counted, because a closed-market indicative "
                        "width read 274.4 bps on 2026-09-27 against a Roll-15m "
                        "3.58. median/p90/min are REALTIME counted samples only; "
                        "delayed_* are the delayed counted samples, nearest-rank, "
                        "as spread_estimate.quote_rth_summary folds them."}
        out.append(row)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(out_path, "a", encoding="utf-8") as fh:
        for row in out:
            fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", required=True)
    ap.add_argument("--symbol", action="append", required=True)
    ap.add_argument("--samples", type=int, default=30)
    ap.add_argument("--interval-s", type=float, default=20.0)
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(open(CFG, encoding="utf-8"))
    ib = cfg.get("ibkr") or {}
    base = (ib.get("gateway_url") or "").rstrip("/")
    if not base:
        print("no ibkr.gateway_url in config/system.yaml")
        return 2
    import requests
    s = requests.Session()
    s.verify = bool(ib.get("verify_tls", False))
    s.headers["User-Agent"] = "adaptive-apex-quote-spread"
    try:
        rows = run(on=args.on, symbols=args.symbol, samples=args.samples,
                   interval_s=args.interval_s, session=s, base=base,
                   timeout=int(ib.get("timeout_s", 10)),
                   configured=dict(ib.get("symbol_to_conid") or {}))
    except PreviewRefused as exc:
        print(f"REFUSED: {exc}")
        return 1
    for r in rows:
        print(f"{r['symbol']:10s} median {r['median_spread_bps']} bps, p90 {r['p90_spread_bps']}, "
              f"two-sided {r['two_sided']}/{r['samples']}")
    print(f"{len(rows)} symbol(s) appended to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
