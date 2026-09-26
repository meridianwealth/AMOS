"""Measured venue costs and their drift against the cost registry —
2026-09-22 (ledger addendum 327). Hussain: "because kraken has tiered
costs as well. can we measure costs for each broker like this and add it
to the registry?"

THE GAP, NAMED (R3). The registry's figures are DATED ACTS: Kraken's 80
bps was read from the account's own `TradeVolume` once by hand
(2026-07-31), ISUS's 25 bps and the fx crosses' figures are published-
as-read, the US equities' are published-as-read plus estimated spreads.
Nothing re-asks the venue what the account is charged today, so a tier
change (Kraken's fee falls with 30-day volume; IBKR's per-share rate
falls with monthly shares) or a plan change (addendum 324) is invisible
until someone reads a statement. What the system does in its absence:
prices every trade at the fee that applied when the schedule was
written.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE:
  * ONE MEASURED-FEE LEDGER for every venue, append-only, raw response
    beside the parsed figure: Kraken `TradeVolume` (the account's current
    taker and maker fee per pair, its 30-day volume, the next tier and
    the volume that reaches it — a query, cannot trade), Kraken public
    `Ticker` bid/ask samples (the spread, no credentials), and the IBKR
    what-if previews and quote samples already recorded by their own
    scripts (read here, not duplicated).
  * DRIFT IS COMPUTED, NEVER APPLIED: every measured row is resolved
    against the registry AS OF the measurement day at the measured size
    and side; EQUAL (within a stated tolerance), DRIFT (the registry is
    stale — the row names the registry act: a new dated version of the
    schedule, the addendum-266/267 route), or ABSENT (no schedule: the
    row names the registration act). The registry itself is code with
    provenance; a measurement changes it through a commit, never
    silently — auto-registration is the R-002 shape (a second source of
    truth that drifts) and is refused by design.
  * THE NIGHTLY READS THE LEDGER and prints one line per venue with the
    drift verdicts, AMBER on any DRIFT or ABSENT, SKIPPED with nothing
    measured — so "no measurement" is a condition on the page, never a
    silence.
  * TIER HEADROOM IS ON THE ROW: Kraken's `nextfee` / `nextvolume` say
    what the fee becomes and how much more 30-day volume reaches it —
    the input a "trade more to pay less" decision needs, recorded, not
    acted on.

DETERMINISM: the wall clock is read only at the I/O boundary (a Kraken
nonce, a sample stamp), never in the drift computation; `run_on` is
threaded; HTTP is injectable for tests.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import statistics
import time
import urllib.parse
from datetime import date
from typing import Callable, Dict, List, Optional, Sequence

from adaptive_apex.execution.cost_registry import (
    MEASUREMENT_FEE_TOLERANCE_BPS as FEE_TOLERANCE_BPS,
    MEASUREMENT_SPREAD_TOLERANCE_REL as SPREAD_TOLERANCE_REL,
    CostRegistry, CostScheduleAbsent, build_default_registry)
from adaptive_apex.health import HEALTH_DATA_DIR

LEDGER_BASENAME = "venue_fee_measurements.jsonl"
IBKR_PREVIEWS_BASENAME = "ibkr_cost_previews.jsonl"
IBKR_SPREADS_BASENAME = "ibkr_quote_spreads.jsonl"

#: The measured-vs-registered tolerances are the registry's own
#: (cost_registry.MEASUREMENT_*): the T1b guard permits no cost figure
#: outside that module, and a tolerance on a cost is one.

KRAKEN_BASE = "https://api.kraken.com"
#: The estate's internal symbols to Kraken pairs — the adapter's own map.
#: **The venue's CANONICAL pair key, which is not always the obvious spelling.**
#: Verified against Kraken's own public `AssetPairs` on 2026-09-26, not guessed:
#: XRP/USD is keyed `XXRPZUSD` and `XRPUSD` is merely its *altname*, absent from
#: the key set entirely. The legacy X/Z-prefixed assets (XBT, XETH, XRP) carry
#: it; newer listings such as SOL do not.
#:
#: WHY THE MISSING ROW MATTERED. `XRP-USD` is the SECOND ratified member of
#: `traded_universe` and its registered 80bps is *"NOT verified against a fill
#: on this pair"* (addendum 425). The fallback below spelled it `XRPUSD`, which
#: the venue does not key, so TradeVolume returned nothing for it and the row
#: read *"pair not in the account's fee response"* — a sentence about the
#: ACCOUNT standing in for a defect in this map. Found 2026-09-26 by running the
#: fee arm for the first time (`G11 CP-ENV-DOTENV`), not by reading it.
KRAKEN_PAIRS = {"BTC-USD": "XXBTZUSD", "ETH-USD": "XETHZUSD",
                "XRP-USD": "XXRPZUSD", "SOL-USD": "SOLUSD"}


class VenueFeeMisuse(Exception):
    pass


# ------------------------------------------------------------------ Kraken

def _kraken_sign(path: str, payload: Dict[str, str], api_secret: str) -> str:
    body = urllib.parse.urlencode(payload)
    message = path.encode() + hashlib.sha256((payload["nonce"] + body).encode()).digest()
    return base64.b64encode(
        hmac.new(base64.b64decode(api_secret), message, hashlib.sha512).digest()).decode()


def kraken_trade_volume(*, api_key: str, api_secret: str, instruments: Sequence[str],
                        run_on: str, nonce: Optional[int] = None,
                        post: Optional[Callable] = None) -> List[dict]:
    """Kraken `TradeVolume` — a QUERY of the account's fee schedule per
    pair; cannot trade. Returns one measured row per instrument: taker
    and maker fee in bps, 30-day volume, the next tier. Credentials are
    used for the signature and never written anywhere."""
    if not api_key or not api_secret:
        raise VenueFeeMisuse("Kraken TradeVolume needs the account's API key and secret "
                             "(KRAKEN_API_KEY / KRAKEN_API_SECRET in the environment); "
                             "values are never printed")
    pairs = [KRAKEN_PAIRS.get(i, i.replace("-", "")) for i in instruments]
    path = "/0/private/TradeVolume"
    payload = {"nonce": str(nonce if nonce is not None else int(time.time() * 1000)),
               "pair": ",".join(pairs), "fee-info": "true"}
    headers = {"API-Key": api_key, "API-Sign": _kraken_sign(path, payload, api_secret)}
    if post is None:
        import requests
        post = lambda url, data, headers: requests.post(url, data=data, headers=headers, timeout=20).json()  # noqa: E731
    data = post(KRAKEN_BASE + path, payload, headers)
    if data.get("error"):
        raise VenueFeeMisuse(f"Kraken TradeVolume error: {data['error']} (credentials not printed)")
    res = data.get("result") or {}
    fees, makers = res.get("fees") or {}, res.get("fees_maker") or {}
    rows = []
    for inst, pair in zip(instruments, pairs):
        f = fees.get(pair) or {}
        m = makers.get(pair) or {}
        if not f:
            rows.append({"run_on": run_on, "venue": "kraken", "instrument": inst,
                         "venue_pair": pair, "source": "TradeVolume", "measured": False,
                         "note": f"pair not in the account's fee response under the key {pair!r} — check that key against the venue's AssetPairs before reading this as a fact about the account", "raw": res})
            continue
        rows.append({
            "run_on": run_on, "venue": "kraken", "instrument": inst, "venue_pair": pair,
            "source": "TradeVolume", "measured": True, "liquidity_role": "taker",
            "fee_bps": float(f["fee"]) * 100.0,
            "maker_fee_bps": (float(m["fee"]) * 100.0 if m.get("fee") is not None else None),
            "volume_30d": float(res.get("volume") or 0.0), "volume_currency": res.get("currency"),
            "tier_volume": (float(f["tiervolume"]) if f.get("tiervolume") is not None else None),
            "next_fee_bps": (float(f["nextfee"]) * 100.0 if f.get("nextfee") not in (None, "") else None),
            "next_volume": (float(f["nextvolume"]) if f.get("nextvolume") not in (None, "") else None),
            "basis": "Kraken private TradeVolume: the account's own current fee per pair "
                     "(percent x 100 = bps); a query, nothing traded",
            "raw": {"fees": f, "fees_maker": m, "volume": res.get("volume"),
                    "currency": res.get("currency")}})
    return rows


def kraken_public_spread(*, instruments: Sequence[str], run_on: str, samples: int,
                         interval_s: float, get: Optional[Callable] = None,
                         sleep: Callable = time.sleep,
                         clock: Callable = time.time) -> List[dict]:
    """Public `Ticker` bid/ask samples per pair (no credentials) — the
    quote-sampled spread, recorded like the IBKR sampler: every sample,
    the median / p90 / min, a one-sided quote never counted as zero."""
    if samples < 1:
        raise VenueFeeMisuse("samples must be at least 1")
    if get is None:
        import requests
        get = lambda url, params: requests.get(url, params=params, timeout=10,  # noqa: E731
                                               headers={"User-Agent": "AdaptiveApex/1.0"}).json()
    pairs = [KRAKEN_PAIRS.get(i, i.replace("-", "")) for i in instruments]
    series: Dict[str, List[dict]] = {i: [] for i in instruments}
    for k in range(samples):
        stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(clock()))
        data = get(KRAKEN_BASE + "/0/public/Ticker", {"pair": ",".join(pairs)})
        result = (data or {}).get("result") or {}
        for inst, pair in zip(instruments, pairs):
            row = result.get(pair) or next((v for kk, v in result.items() if kk.startswith(pair[:4])), {})
            try:
                bid, ask = float(row["b"][0]), float(row["a"][0])
            except (KeyError, IndexError, TypeError, ValueError):
                bid = ask = None
            two = bool(bid and ask and bid > 0 and ask >= bid)
            series[inst].append({"stamp": stamp, "bid": bid, "ask": ask,
                                 "spread_bps": ((ask - bid) / ((ask + bid) / 2) * 1e4 if two else None),
                                 "two_sided": two})
        if k < samples - 1:
            sleep(interval_s)
    out = []
    for inst, pair in zip(instruments, pairs):
        sp = [x["spread_bps"] for x in series[inst] if x["spread_bps"] is not None]
        out.append({"run_on": run_on, "venue": "kraken", "instrument": inst, "venue_pair": pair,
                    "source": "public Ticker", "measured": bool(sp), "samples": len(series[inst]),
                    "two_sided": len(sp),
                    "median_spread_bps": (round(statistics.median(sp), 3) if sp else None),
                    "p90_spread_bps": (round(sorted(sp)[int(0.9 * (len(sp) - 1))], 3) if sp else None),
                    "min_spread_bps": (round(min(sp), 3) if sp else None),
                    "series": series[inst],
                    "basis": "Kraken public Ticker bid/ask, no credentials; a one-sided or "
                             "empty quote is recorded and never counted as zero"})
    return out


# ------------------------------------------------------------------ ledger

def append_rows(rows: Sequence[dict], root: str = HEALTH_DATA_DIR) -> str:
    os.makedirs(root, exist_ok=True)
    path = os.path.join(root, LEDGER_BASENAME)
    with open(path, "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True, ensure_ascii=False, default=str) + "\n")
    return path


def _rows(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def latest_measurements(root: str = HEALTH_DATA_DIR) -> List[dict]:
    """The newest measured row per (venue, instrument, kind) across the
    three ledgers: this module's, the IBKR previews, the IBKR quote
    samples. Older rows are history."""
    latest: Dict[tuple, dict] = {}

    def keep(key, row):
        if key not in latest or str(row.get("run_on")) >= str(latest[key].get("run_on")):
            latest[key] = row

    for r in _rows(os.path.join(root, LEDGER_BASENAME)):
        kind = "spread" if r.get("source") == "public Ticker" else "fee"
        keep((r["venue"], r["instrument"], kind), r)
    for r in _rows(os.path.join(root, IBKR_PREVIEWS_BASENAME)):
        if r.get("commission_bps") is None:
            continue
        keep(("ibkr", r["symbol"], f"fee@{r['notional_usd']}@{r['side']}"), {
            "run_on": r["run_on"], "venue": "ibkr", "instrument": r["symbol"],
            "source": "what-if preview", "measured": True, "side": r["side"],
            "notional_usd": r["notional_usd"], "share_price_usd": r.get("last_price"),
            "fee_bps": r["commission_bps"], "raw": r.get("raw_response")})
    for r in _rows(os.path.join(root, IBKR_SPREADS_BASENAME)):
        keep(("ibkr", r["symbol"], "spread"), {
            "run_on": r["run_on"], "venue": "ibkr", "instrument": r["symbol"],
            "source": "quote sample", "measured": r.get("median_spread_bps") is not None,
            "median_spread_bps": r.get("median_spread_bps"), "two_sided": r.get("two_sided"),
            "samples": r.get("samples")})
    return list(latest.values())


# ------------------------------------------------------------------ drift

def _instrument_key(inst: str) -> str:
    return inst[:-3] if inst.upper().endswith(".CC") else inst


def drift_vs_registry(rows: Sequence[dict], *, on: str,
                      registry: Optional[CostRegistry] = None) -> List[dict]:
    """Every measured row against the registry AS OF the measurement day.
    Never applies anything; names the act."""
    reg = registry or build_default_registry()
    out = []
    for r in rows:
        inst = _instrument_key(str(r["instrument"]))
        venue = r["venue"]
        day = date.fromisoformat(str(r.get("run_on") or on)[:10])
        verdict = {"venue": venue, "instrument": r["instrument"], "run_on": str(day),
                   "source": r.get("source"), "measured": bool(r.get("measured"))}
        if not r.get("measured"):
            verdict.update(status="UNMEASURED", detail=r.get("note") or "no figure in the measurement")
            out.append(verdict)
            continue
        cands = [s for s in reg.schedules if s.instrument_id == inst and s.venue == venue]
        if not cands:
            verdict.update(status="ABSENT", detail=(
                f"no {venue} schedule for {inst!r}: the act is a dated registration in "
                "execution/cost_registry.build_default_registry (addendum 266/267 route)"))
            out.append(verdict)
            continue
        acct = cands[0].account_class
        is_spread = "median_spread_bps" in r
        side = r.get("side", "BUY")
        size = float(r.get("notional_usd") or 1000.0)
        if is_spread:
            # a spread needs neither size nor share price: read the schedule
            # that covers the day directly
            live = [s for s in cands if s.covers(day, day)]
            if not live:
                verdict.update(status="ABSENT", detail=f"no {venue} schedule for {inst!r} covers {day}")
                out.append(verdict)
                continue
            sched_obj = live[0]
            measured = float(r["median_spread_bps"])
            registered = sched_obj.spread_bps
            tol = SPREAD_TOLERANCE_REL * max(registered, 1e-9)
            equal = abs(measured - registered) <= tol or (registered == 0 and measured <= 1.0)
            sched = f"{sched_obj.schedule_id}@{sched_obj.version}"
            verdict.update(kind="spread", measured_bps=round(measured, 3),
                           registered_bps=registered, schedule=sched,
                           status="EQUAL" if equal else "DRIFT",
                           detail=(f"quote-sampled median spread {measured:.3f} bps vs registered "
                                   f"{registered} on {sched}" + ("" if equal else
                                   " — the act: a new dated version with the measured spread "
                                   "(spread_spread from the sample's p90-min)")))
            out.append(verdict)
            continue
        try:
            est = reg.resolve(instrument_id=inst, venue_id=venue, account_class=acct,
                              side=side, size_usd=size, as_of_timestamp=day,
                              share_price_usd=r.get("share_price_usd"))
        except CostScheduleAbsent as exc:
            verdict.update(status="ABSENT", detail=" ".join(str(exc).split())[:200])
            out.append(verdict)
            continue
        except Exception as exc:                       # noqa: BLE001 — a per-share row without a price
            verdict.update(status="UNRESOLVED", detail=f"{type(exc).__name__}: {str(exc)[:160]}")
            out.append(verdict)
            continue
        sched = f"{est.schedule_id}@{est.schedule_version}"
        if True:
            measured = float(r["fee_bps"])
            registered = est.commission.bps
            equal = abs(measured - registered) <= FEE_TOLERANCE_BPS
            verdict.update(kind="fee", measured_bps=round(measured, 4),
                           registered_bps=round(registered, 4), schedule=sched,
                           side=side, notional_usd=size,
                           status="EQUAL" if equal else "DRIFT",
                           detail=(f"{r.get('source')} {measured:.4f} bps vs registered commission "
                                   f"{registered:.4f} bps on {sched} ({side}, USD {size:,.0f})"
                                   + ("" if equal else " — the act: a new dated version of the "
                                      "schedule with the measured fee, the old one closed on the "
                                      "measurement day (the Kraken v1->v2 pattern)")))
            if r.get("next_fee_bps") is not None:
                verdict["tier_headroom"] = (f"next tier {r['next_fee_bps']:.2f} bps at 30-day "
                                            f"volume {r.get('next_volume')} (now {r.get('volume_30d')})")
        out.append(verdict)
    return out


def one_line(verdicts: Sequence[dict]) -> str:
    if not verdicts:
        return "nothing measured yet — scripts/venue_fee_measure.py (Kraken TradeVolume + Ticker), scripts/ibkr_cost_preview.py, scripts/ibkr_quote_spread.py"
    by_venue: Dict[str, Dict[str, int]] = {}
    for v in verdicts:
        by_venue.setdefault(v["venue"], {}).setdefault(v["status"], 0)
        by_venue[v["venue"]][v["status"]] += 1
    parts = [f"{venue}: " + ", ".join(f"{k}={n}" for k, n in sorted(c.items()))
             for venue, c in sorted(by_venue.items())]
    drift = [f"{v['venue']}/{v['instrument']} {v.get('kind', '')} {v.get('measured_bps')} vs {v.get('registered_bps')}"
             for v in verdicts if v["status"] == "DRIFT"]
    if drift:
        parts.append("DRIFT: " + "; ".join(drift[:6]))
    absent = [f"{v['venue']}/{v['instrument']}" for v in verdicts if v["status"] == "ABSENT"]
    if absent:
        parts.append("ABSENT: " + ", ".join(absent[:6]))
    return "; ".join(parts) + "; the registry changes by a dated commit, never here"
