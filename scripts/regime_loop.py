"""A live regime loop — detect, monitor decay, record every call.

**WHAT THIS IS.** The detection half of the regime estate, running continuously
against a live feed instead of a batch. Each tick it appends a live price,
recomputes the causal regime label, and writes the call to a durable log. It
runs until stopped and the log is the simulation record.

**WHY THE DETECTION HALF ONLY.** The forecasting half is not wired in, and
that is deliberate: measured 2026-08-25, the forecaster reproduces persistence
exactly (lift +0.00%, turn accuracy 0.0% across 2,337 turns) unless the decay
monitor feeds it, and even wired it loses 4.02% to persistence. R-EST-16's
haircut recovers that on Brier score but the gain lives in the DISTRIBUTION,
and nothing downstream reads distributions yet. So this records what the
market IS, not what it will be.

WHAT IT REFUSES TO DO
======================
**IT DOES NOT INVENT BARS.** A poll is a price at a moment, not a daily bar.
Ticks are accumulated and only CLOSED into a bar when the UTC date rolls over,
so the regime label is computed on the same kind of series it was fitted on.
Between rolls the loop reports the label from the last closed bar and says the
tick count behind it.

**IT DOES NOT MIX THE FEEDS SILENTLY.** History is EOD adjusted closes from
EODHD; live ticks are Kraken last-trade prices. Those are different series —
different venue, different adjustment, no dividend treatment. Every live bar
is flagged `source=kraken-live` so a reader can see where the seam is.

**IT USES THE CAUSAL LABELLER.** `filtered_labels`, never `smoothed_labels`.
The threshold is recomputed from bars strictly before each labelled one, so a
call could have been made on the day it applies to. A loop using the hindsight
labeller would look excellent and be worthless.

WHAT A ROW IS, AND WHY IT IS NOT ONE PER POLL (CL-123, 2026-10-07)
==================================================================
`hist[sym]` gains a bar ONLY on the UTC date roll, so `filtered_labels`
returns the identical label on every poll in between: at one poll a minute
over twenty series that is the same regime call written 28,800 times a day.
DERIVED FROM DATA: the log on disk held 171,582 rows / 52.4 MB for roughly
six days of running (171,582 / 20 series = 8,579 polls at 60s). `should_record`
is now the rule — the FIRST poll, a LABEL CHANGE, or a BAR ROLL: every
distinct call, and no duplicate of one. `live_price` and
`ticks_since_bar_close` survive on the rows that are written; their
within-day path does not, which is the stated cost of the change. Nothing
reads this log today (measured 2026-10-07: zero code readers), so no
consumer loses a field it was using.

THE SEED STITCH IS NO LONGER SILENT (CL-123, 2026-10-07)
========================================================
The EOD seed ends wherever the price cache ends, and that is weeks behind a
restart: MEASURED 2026-10-07, the cache's newest bars ran from 2026-08-20
(BTC-USD, SPY, UUP) to 2026-08-25 (ETH-USD, XRP-USD) — a 42-day hole, which
the loop then stitches to live Kraken ticks. The docstring above promises the
FEED seam is never silent and `bar_source` carries it; the GAP was silent.
Every row now carries `seed_last_bar` and `seed_gap_days` (`seed_gap_days()`,
whose date is threaded in), recorded, never a decision input.

THE CALL COMES FROM THE REGIME PREDICTOR (F11 / CL-1370, 2026-12-10)
=====================================================================
Hussain ruled "yes" to re-pointing this loop at
`regime_forecast.RegimePredictor`, the ONE regime call
(`cross_asset_loop` was re-pointed the same day). `label_call` asks the
predictor, whose detector is `FilteredLabelDetector`, the same causal
`filtered_labels`: the state, the information set and the bar are its
answer, and every field this loop recorded before reads byte-identical
(`scripts/mc_cl1370_regime_loop_repoint.py`, the replay over the live log;
`research/R-CL1370-regime-predictor.md`). Three fields are new and
recorded only: `predictor` (its version), `regime_age_bars` (the run
length the detector counts) and `predictor_missing` (which components did
not answer, and why). The predictor here carries NO decay monitor and NO
forecaster: none is fitted on a single-asset series, so fragility is
ABSENT and the row says so rather than carrying a number nobody fitted.
**Nothing reads this record into sizing.** The section above, "WHY THE
DETECTION HALF ONLY", still holds: a single-asset forecast waits on a
fitted single-asset monitor.

One behaviour is stated rather than inherited. Before, the call was the
label of the NEWEST LABELLED bar, which could sit before the window's
last bar when that bar carried no causal label. The predictor answers for
the window's LAST bar only and returns no state otherwise, so such a poll
writes no row. The replay counts how often that happened on the record.

DETERMINISM
===========
The clock is read here, at the edge, and threaded into the record — never
inside a decision. Labels depend only on the price series.
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
import urllib.request
from datetime import date, datetime, timezone

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

from adaptive_apex.runtime import regime_estimator as re_  # noqa: E402
from adaptive_apex.runtime import regime_forecast as RF  # noqa: E402

#: F11 / CL-1370: the one regime call. Detector only: no single-asset decay
#: monitor or forecaster is fitted, and the predictor names both as missing.
PREDICTOR = RF.RegimePredictor(detector=RF.FilteredLabelDetector())


def label_call(window, *, predictor=None):
    """The regime call for `window`'s last bar, from the regime predictor.

    Returns the `RegimePrediction`, or None where the predictor has no state
    (too little history, or a last bar with no causal label). The call is
    made AT the last bar (`computed_at` is its date, threaded from the data,
    never a clock)."""
    if not window:
        return None
    p = (PREDICTOR if predictor is None else predictor).predict(
        window=window, computed_at=str(window[-1]["ts"]))
    return p if p.state is not None else None

#: **THE FULL §8 GROUP A SPOT-ROUTE UNIVERSE.** All ten assess CONDITIONAL
#: via `crypto_screening`. Group B (DOGE, ICP, RENDER, SUI) is RESEARCH-ONLY
#: under §8 and is deliberately absent: a regime call on an asset that
#: cannot be traded through the spot route would be a call nobody may act
#: on, and recording it beside actionable ones invites exactly that.
PAIRS = {
    "XXBTZUSD": "BTC-USD", "XETHZUSD": "ETH-USD", "ADAUSD": "ADA-USD",
    "ATOMUSD": "ATOM-USD", "AVAXUSD": "AVAX-USD", "DOTUSD": "DOT-USD",
    "LINKUSD": "LINK-USD", "SOLUSD": "SOL-USD", "XXLMZUSD": "XLM-USD",
    "XXRPZUSD": "XRP-USD",
}
TICKER = ("https://api.kraken.com/0/public/Ticker?pair="
          "XBTUSD,ETHUSD,ADAUSD,ATOMUSD,AVAXUSD,DOTUSD,LINKUSD,SOLUSD,"
          "XLMUSD,XRPUSD")
#: CL-131 (ruled by Hussain in session, 2026-10-07; ledger addendum 633,
#: "adopt it"): the live call store lives under `data/`, because
#: `adaptive_apex/health/store_liveness.py` `stores()` walks `data/<folder>/`
#: only — so a store under `artifacts/` can stop with no signal, which is
#: exactly how CL-123's 42-day silence went unseen. The census picks this up
#: with NO new code and `data/loop_state/` is already in it. The alternative
#: he was given and declined was widening the census to `artifacts/`, which
#: would watch nearly 3,000 one-off files and cry wolf nightly.
#:
#: The old `artifacts/regime_loop_calls.jsonl` is FROZEN in place by the same
#: ruling — not deleted, not rewritten. Its content was copied here
#: byte-identical (171,602 rows) so the record moved rather than restarted.
LOG = REPO / "data" / "loop_state" / "regime_loop_calls.jsonl"


def _release_id_here():
    from adaptive_apex.governance.live_root import release_id_here
    return release_id_here()
POLL_SECONDS = 60


#: The dollar leg to divide out. UUP is the estate's dollar-index ETF.
DEFLATOR = "UUP"
#: F14 / CL-558: how old the dollar leg may be before a USD-deflated twin is refused. A weekend plus
#: one holiday, the same reading `testing/forward_exposure` gives a non-crypto series. CHOSEN A PRIORI.
#: Before this, `artifacts/asset_class_proxies.csv`, which nothing produces, froze UUP at 2026-08-21, so
#: every tick was divided by one constant and half the call record was a scaled copy read as deflated.
DEFLATOR_MAX_AGE_DAYS = 5
#: F32 / CL-739: the dollar leg's vendor code at the ruled data layer (addendum 132).
DEFLATOR_SYMBOL = "UUP.US"


def read_daily(instruments, fetched_on: str, *, loader=None, refresh: bool = False) -> dict:
    """F32 / CL-739: the loop's EOD series through the ruled data layer.

    ~~The seed read `run_specifications.load_prices()`~~ - artifacts price
    files written once (crypto to 2026-08-25, UUP to 2026-08-21) that addendum
    132 retired and nothing rewrites, so every restart stitched an 80+ day hole.
    This is `regime_proposals.load_series`, the SAME reader the regime-proposal
    sweep uses (CL-733): `market_data.get_bars` at 1d with R-TB-4's trusted
    prefix, so the loop's labels and the sweep's scoring stand on one series.
    `loader` is injectable for the tests.
    """
    if loader is None:
        from adaptive_apex.research.regime_proposals import load_series as loader
    return loader(list(instruments), fetched_on=fetched_on, refresh=refresh)


def deflator_series(fetched_on: str, *, loader=None, refresh: bool = False) -> dict:
    """The dollar leg as {iso_date: close}; {} when it cannot be read (the twins
    are then refused by `deflator_reading`, CL-558, never computed on a guess)."""
    got = read_daily([DEFLATOR_SYMBOL], fetched_on, loader=loader, refresh=refresh)
    return {r["ts"]: r["close"] for r in got["series"].get(DEFLATOR_SYMBOL, [])}


def deflator_due(usd: dict, today: str) -> bool:
    """Ask the vendor for a fresher dollar leg? Only when its newest bar is older than
    yesterday. ORCHESTRATION (when to fetch), never a decision input; the caller asks
    at most once per UTC day."""
    if not usd:
        return True
    from datetime import timedelta
    yday = (datetime.fromisoformat(str(today)[:10]) - timedelta(days=1)).date().isoformat()
    return max(usd) < yday


def deflator_reading(usd: dict, today: str) -> tuple:
    """(the leg's last bar, its age in days, whether a twin may be labelled from it)."""
    if not usd:
        return None, None, False
    last = max(usd)
    age = (datetime.fromisoformat(str(today)[:10]) - datetime.fromisoformat(str(last)[:10])).days
    return last, age, age <= DEFLATOR_MAX_AGE_DAYS


def should_record(*, polls: int, changed: bool, rolled: bool) -> bool:
    """Is this poll a CALL worth a row? CL-123.

    Between UTC date rolls no bar is added, so the label cannot move and a row
    per poll is the same answer restated — 28,800 times a day over twenty
    series. A row is earned by the FIRST poll (the opening call), a LABEL
    CHANGE, or a BAR ROLL (a new bar is a new information set even when the
    label it yields is unchanged).

    Named rather than inlined so the gate can exercise the real rule:
    `scripts/mc_cl123_regime_loops.py`.
    """
    return bool(polls == 1 or changed or rolled)


def seed_gap_days(seed_last_bar: str, as_of: date) -> int:
    """Days between the EOD seed's last bar and `as_of` — the stitch's size.

    `as_of` is THREADED IN. No clock is read here: the caller reads it once at
    the edge, which keeps this a recorded field rather than a decision input.
    A negative result would mean a seed bar dated after the day being asked
    about and is returned as it is, not clamped — a clamp would hide it.
    """
    return (as_of - date.fromisoformat(seed_last_bar)).days


def seed_history(fetched_on: str, *, loader=None):
    """Prime each instrument, RAW and DOLLAR-DEFLATED.

    **A USD-QUOTED PRICE IS A RATE BETWEEN TWO ASSETS.** `BTC-USD` moves when
    bitcoin moves and when the DOLLAR moves, and the estimator cannot tell
    which — a dollar rally reads as bitcoin weakness. Dividing by a dollar
    index gives bitcoin measured against everything else, which is what a
    regime call on *the asset* means.

    Both series are kept and both are labelled. The divergence is the point:
    where the raw and deflated calls disagree, the move was the DOLLAR.

    **THE DEFLATOR IS FORWARD-FILLED ACROSS WEEKENDS, AND THAT IS A REAL
    LIMITATION.** UUP is an ETF and trades weekdays; crypto trades every day.
    So a Saturday bitcoin move is deflated by FRIDAY's dollar — the dollar leg
    is stale for two days in seven. Every deflated row carries
    `deflator_bar` so the staleness is visible per row rather than averaged
    away. UUP is also a FUND tracking a dollar basket, not the dollar itself:
    it carries an expense ratio and its own tracking error.
    """
    got = read_daily(list(PAIRS.values()) + [DEFLATOR_SYMBOL], fetched_on, loader=loader)
    prices = {s: {r["ts"]: r["close"] for r in rows}
              for s, rows in got["series"].items()}
    usd = prices.get(DEFLATOR_SYMBOL) or {}
    usd_days = sorted(usd)

    def dollar_at(d):
        """Most recent dollar close AT OR BEFORE `d`. Never a later one."""
        import bisect
        i = bisect.bisect_right(usd_days, d) - 1
        return (usd_days[i], usd[usd_days[i]]) if i >= 0 else (None, None)

    out = {}
    for sym in PAIRS.values():
        if sym not in prices:
            continue
        raw = [{"ts": d, "close": p, "source": "eodhd-eod"}
               for d, p in sorted(prices[sym].items())]
        out[sym] = raw
        if not usd:
            continue
        deflated = []
        for r in raw:
            day, lvl = dollar_at(r["ts"])
            if lvl:
                deflated.append({"ts": r["ts"], "close": r["close"] / lvl,
                                 "source": "eodhd-eod", "deflator_bar": day})
        if deflated:
            out[f"{sym}/USD-DEFLATED"] = deflated
    return out


def poll():
    with urllib.request.urlopen(TICKER, timeout=30) as r:
        d = json.load(r)
    got = {}
    for k, v in (d.get("result") or {}).items():
        if k in PAIRS:
            got[PAIRS[k]] = float(v["c"][0])
    return got


def main() -> int:
    # CL-739: the seed's fetch date is read once, here at the edge.
    _seed_on = datetime.now(timezone.utc).date().isoformat()
    hist = seed_history(_seed_on)
    if not hist:
        print("no seed history; nothing to label")
        return 1
    for sym, rows in hist.items():
        print(f"  seeded {sym:<9}{len(rows)} bars, last {rows[-1]['ts']}")

    LOG.parent.mkdir(parents=True, exist_ok=True)

    # CL-123: the stitch's own size, recorded on every row. ONE clock read,
    # at the edge, for a RECORDED field — never a decision input.
    seed_last = {s: rows[-1]["ts"] for s, rows in hist.items() if rows}
    _start_day = datetime.now(timezone.utc).date()
    seed_gap = {s: seed_gap_days(d, _start_day) for s, d in seed_last.items()}
    if seed_gap:
        print(f"  seed stitch: widest gap {max(seed_gap.values())} day(s) "
              f"between the EOD cache and today, recorded per row as "
              f"seed_gap_days", flush=True)

    pending: dict = {}          # sym -> (utc_date, [ticks])
    # CL-739: the dollar leg, read through the data layer once per UTC day.
    _usd, _usd_read_on = deflator_series(_seed_on), _seed_on
    refused_deflator_bar, refused_said = None, False
    last_state: dict = {}
    polls = 0
    print(f"  polling every {POLL_SECONDS}s -> {LOG.name}\n", flush=True)

    while True:
        try:
            live = poll()
        except Exception as exc:  # noqa: BLE001
            # A dead poll must not end the loop or silently vanish.
            print(f"  poll failed: {type(exc).__name__}: {str(exc)[:70]}",
                  flush=True)
            time.sleep(POLL_SECONDS)
            continue
        polls += 1
        now = datetime.now(timezone.utc)
        today = now.date().isoformat()

        # Deflated twins get the same live tick, divided by the last dollar
        # close. The dollar leg is EOD-only, so intraday it is by definition
        # stale — stated, not hidden.
        if today != _usd_read_on:
            _usd_read_on = today
            _fresh_usd = deflator_series(today, refresh=deflator_due(_usd, today))
            if _fresh_usd:          # a failed read never discards a good leg
                _usd = _fresh_usd
        _last_bar, _age, _fresh = deflator_reading(_usd, today)
        if _fresh:
            _last_usd = _usd[_last_bar]
            for sym in list(live):
                twin = f"{sym}/USD-DEFLATED"
                if twin in hist:
                    live[twin] = live[sym] / _last_usd
        elif _last_bar != refused_deflator_bar or not refused_said:
            # CL-558: a derived series whose input has stopped reads as refused, by name, once per
            # stopped bar. It is a diagnostic: it has no `instrument` and no `as_of_bar`, so it is no call.
            refused_deflator_bar, refused_said = _last_bar, True
            print(f"  USD-deflated twins refused: {DEFLATOR} last bar {_last_bar}, {_age}d old", flush=True)
            from adaptive_apex.governance.locked_append import open_append
            with open_append(LOG, "a", encoding="utf-8") as _fh:
                _fh.write(json.dumps({"recorded_at": now.isoformat(), "event": "deflator-stalled",
                                      "deflator": DEFLATOR, "last_bar": _last_bar, "age_days": _age,
                                      "twins_refused": sorted(s for s in hist if s.endswith("/USD-DEFLATED"))})
                          + "\n")

        for sym, px in live.items():
            if sym not in hist:
                continue
            day, ticks = pending.get(sym, (today, []))
            rolled = False
            if day != today and ticks:
                # **THE BAR CLOSES ON THE DATE ROLL, NOT ON A POLL.** Its
                # close is the last tick of that UTC day.
                hist[sym].append({"ts": day, "close": ticks[-1],
                                  "source": "kraken-live"})
                day, ticks = today, []
                rolled = True
            ticks.append(px)
            pending[sym] = (day, ticks)

            # F11 / CL-1370: the call is the regime predictor's.
            call = label_call(hist[sym])
            if call is None:
                continue
            last_ts = call.computed_at
            state, info_set = call.state, call.detection.information_set
            changed = last_state.get(sym) != state
            last_state[sym] = state

            # CL-123: one row per CALL. `last_state` is updated above on
            # EVERY poll, so skipping the write never makes the next poll
            # read as a change it was not.
            if not should_record(polls=polls, changed=changed, rolled=rolled):
                continue

            rec = {
                "recorded_at": now.isoformat(),
                "instrument": sym,
                "declared_regime": state,
                "information_set": info_set,
                # F60 / CL-171: WHICH labeller made this call. The
                # threshold's sample was bounded on 2026-10-09, so rows
                # before and after are two labellers; without this field
                # the change would read as the market turning volatile.
                "labeller_version": re_.LABELLER_VERSION,
                "as_of_bar": last_ts,
                "live_price": px,
                "ticks_since_bar_close": len(ticks),
                "bars": len(hist[sym]),
                "changed": changed,
                # The seam between the two feeds, on every row.
                "bar_source": hist[sym][-1]["source"],
                # CL-123: and the SIZE of the hole at that seam.
                "seed_last_bar": seed_last.get(sym),
                "seed_gap_days": seed_gap.get(sym),
                "write_reason": ("first-poll" if polls == 1 else
                                 "bar-roll" if rolled else "label-change"),
                "release": _release_id_here(),  # CL-244, addendum 717 ruling 1: every record row carries the release id
                # F11 / CL-1370: recorded only; nothing reads these into sizing.
                "predictor": call.version,
                "regime_age_bars": call.detection.age,
                "predictor_missing": dict(call.missing),
            }
            from adaptive_apex.governance.locked_append import open_append
            with open_append(LOG, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
            if changed or polls == 1:
                print(f"  {now.strftime('%H:%M:%S')}  {sym:<9}{state:<22}"
                      f"px={px:<12.2f} as_of={last_ts}", flush=True)

        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("regime", __file__)
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("regime")
    except Exception:
        pass
    raise SystemExit(main())
