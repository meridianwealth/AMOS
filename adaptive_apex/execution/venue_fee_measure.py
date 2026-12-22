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
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from adaptive_apex.execution.cost_registry import (
    MEASUREMENT_FEE_TOLERANCE_BPS as FEE_TOLERANCE_BPS,
    MEASUREMENT_SPREAD_TOLERANCE_REL as SPREAD_TOLERANCE_REL,
    CostRegistry, CostScheduleAbsent, build_default_registry)
from adaptive_apex.health import HEALTH_DATA_DIR
from adaptive_apex.governance.locked_append import open_append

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
                        post: Optional[Callable] = None, turn=None) -> List[dict]:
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
    # F269 / CL-1456 (2026-12-14): `fee_schedule` as well as `fee-info`. Kraken's
    # reference calls `fee-info` a "legacy parameter, accepted for backwards
    # compatibility" and added `fee_schedule` on 2026-06-16; only under it does
    # the response carry `inputs`, whose `domain_assets_on_platform` is the
    # account's Assets-on-Platform value the tier is assessed on. `fee-info` is
    # kept, so the fields every reader already parses are asked for exactly as
    # before.
    if post is None:
        import requests
        post = lambda url, data, headers: requests.post(url, data=data, headers=headers, timeout=20).json()  # noqa: E731

    def _signed(n: int) -> dict:
        payload = {"nonce": str(n), "pair": ",".join(pairs), "fee-info": "true",
                   "fee_schedule": "true"}
        headers = {"API-Key": api_key, "API-Sign": _kraken_sign(path, payload, api_secret)}
        return post(KRAKEN_BASE + path, payload, headers)

    # F28 / CL-1109 (2026-12-22): a live call (no `nonce`) takes the KEY's
    # machine-wide turn, held across sign-and-send (`execution/key_turn.py`),
    # never a bare clock read that another process's counter can outrun.
    if nonce is not None:
        data = _signed(nonce)
    else:
        if turn is None:
            from adaptive_apex.execution.key_turn import KeyTurn
            turn = KeyTurn(api_key)
        with turn.turn() as n:
            data = _signed(n)
    if data.get("error"):
        raise VenueFeeMisuse(f"Kraken TradeVolume error: {data['error']} (credentials not printed)")
    res = data.get("result") or {}
    fees, makers = res.get("fees") or {}, res.get("fees_maker") or {}
    aop_usd = _aop_usd(res)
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
            # F269 / CL-1456: the account's Assets on Platform in USD, as the
            # venue states it, or None where the response carries no `inputs`
            # (never 0.0: an absent figure is not a zero balance).
            "aop_usd": aop_usd,
            "basis": "Kraken private TradeVolume: the account's own current fee per pair "
                     "(percent x 100 = bps); a query, nothing traded",
            "raw": {"fees": f, "fees_maker": m, "volume": res.get("volume"),
                    "currency": res.get("currency"), "inputs": res.get("inputs")}})
    return rows


def _aop_usd(res: dict) -> Optional[float]:
    """`inputs.domain_assets_on_platform` as a float, or None.

    F269 / CL-1456. Kraken's TradeVolume reference: `inputs` is
    *"Domain-aggregated input values evaluated against fee-schedule tier
    conditions"* and `domain_assets_on_platform` is *"Assets on platform."* The
    response's numbers are strings elsewhere (`fee`, `volume`), so a string is
    parsed. Anything absent or unparseable is None and never zero: the no-silent-
    zero rule, because a zero would read as "no AoP held".
    """
    inputs = res.get("inputs")
    if not isinstance(inputs, dict):
        return None
    v = inputs.get("domain_assets_on_platform")
    if v in (None, ""):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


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
    from adaptive_apex.execution.spread_estimate import _nearest_rank as _se_nearest_rank
    out = []
    for inst, pair in zip(instruments, pairs):
        sp = [x["spread_bps"] for x in series[inst] if x["spread_bps"] is not None]
        out.append({"run_on": run_on, "venue": "kraken", "instrument": inst, "venue_pair": pair,
                    "source": "public Ticker", "measured": bool(sp), "samples": len(series[inst]),
                    "two_sided": len(sp),
                    "median_spread_bps": (round(statistics.median(sp), 3) if sp else None),
                    # F85 / CL-711: nearest-rank, the registry's p90 convention
                    "p90_spread_bps": (round(_se_nearest_rank(sorted(sp), 0.9), 3) if sp else None),
                    "min_spread_bps": (round(min(sp), 3) if sp else None),
                    "series": series[inst],
                    "basis": "Kraken public Ticker bid/ask, no credentials; a one-sided or "
                             "empty quote is recorded and never counted as zero"})
    return out


# ------------------------------------------------------------------ ledger

def append_rows(rows: Sequence[dict], root: str = HEALTH_DATA_DIR) -> str:
    os.makedirs(root, exist_ok=True)
    path = os.path.join(root, LEDGER_BASENAME)
    from adaptive_apex.governance.live_root import stamp_row
    with open_append(path, "a", encoding="utf-8") as fh:
        for r in rows:
            r = stamp_row(dict(r))  # CL-244, addendum 717 ruling 1: every record row carries the release id
            fh.write(json.dumps(r, sort_keys=True, ensure_ascii=False, default=str) + "\n")
            fh.flush()  # F98 / CL-336: one write call per record
    return path


def _rows(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    from adaptive_apex.governance import jsonl_rows as _jr
    return _jr.rows(path)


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
        # F10 / CL-152 (2026-10-12): a row is a MEASUREMENT when the venue
        # quoted a commission at all. Y08 withholds `commission_bps` where the
        # contract's currency differs from the request (`commission_bps_absent`
        # says why) — that row still carries a commission in MONEY, which is
        # what `_fee_verdict` compares, against the venue's own band.
        if r.get("commission_bps") is None and r.get("commission_usd") is None:
            continue
        # CL-805 (2026-11-20): a preview whose listing is not in dollars
        # carries `notional_usd` None with the asked figure in `notional` and
        # `notional_currency`. Its key takes that figure and currency, so two
        # sizes stay two measurements; a dollar row's key is unchanged.
        usd = r.get("notional_usd")
        size = usd if usd is not None else f"{r.get('notional')} {r.get('notional_currency')}"
        keep(("ibkr", r["symbol"], f"fee@{size}@{r['side']}"), {
            "run_on": r["run_on"], "venue": "ibkr", "instrument": r["symbol"],
            "source": "what-if preview", "measured": True, "side": r["side"],
            "notional_usd": usd, "share_price_usd": r.get("last_price"),
            "fee_bps": r.get("commission_bps"),
            "ordered_amount": r.get("ordered_amount"),
            "ordered_currency": r.get("ordered_currency"),
            "commission_bps_absent": r.get("commission_bps_absent"),
            "raw": r.get("raw_response")})
    for r in _rows(os.path.join(root, IBKR_SPREADS_BASENAME)):
        keep(("ibkr", r["symbol"], "spread"), {
            "run_on": r["run_on"], "venue": "ibkr", "instrument": r["symbol"],
            "source": "quote sample", "measured": r.get("median_spread_bps") is not None,
            "median_spread_bps": r.get("median_spread_bps"),
            # F85 / CL-711: the statistic a p90-declared schedule is read at
            "p90_spread_bps": r.get("p90_spread_bps"),
            "two_sided": r.get("two_sided"), "samples": r.get("samples")})
    return list(latest.values())


# ------------------------------------------------------------------ drift
#
# F10 (fault rows CL-198 and the engineering half of CL-152; ledger addendum of
# 2026-10-12). THREE defects in the drift reader, each re-measured on the live
# stores before this was written:
#
#   1. THE JOIN. `_instrument_key` normalised only `.CC`, so the quote sampler's
#      bare `CHFZAR` (2026-10-01, 12 realtime samples, median 1.226 bps) never
#      met the registry's `CHFZAR.FOREX` and the nightly read a registered
#      instrument as ABSENT — an AMBER naming a registration nobody needs, which
#      trains its reader to ignore ABSENT, the one verdict meant to stop an
#      unpriced instrument trading. Now a bare symbol is resolved against the
#      registry's own ids AT THAT VENUE by the part before the venue suffix;
#      one match is the instrument, two or more are AMBIGUOUS and refused —
#      never a guess (IBKR itself needs symbol, type, currency and exchange to
#      name a contract; research note §3).
#   2. THE UNITS. The three ISUS "drifts" (10.6 vs 18.0, 106 vs 135, 0.106 vs
#      5.13) were 2026-10-01 preview rows written before Y08 `CP-PREVIEW-UNITS`:
#      their `commission_bps` divides by the notional REQUESTED while the venue
#      priced one hundredth of it, in pence. Y08's own row forbids reading such
#      a figure. A fee is now compared IN MONEY, in the contract's currency, at
#      the amount the VENUE says it priced (Y08's `parse_ordered_amount`, read
#      back from the raw response where the row predates Y08), against the
#      venue's returned BAND (`1.00 ... 1.06 GBP`) — as G37's eight measured
#      points are pinned. A row whose priced amount or band cannot be read is
#      UNMEASURED: an absence, never a disagreement (R4 (b)).
#   3. THE DATE OF KNOWLEDGE. The registry was resolved with `known_by` equal
#      to the MEASUREMENT day, so a correction registered since (ISUS v2 -> v3,
#      addendum 677, confirmed as a CORRECTION by Hussain under 665) was
#      invisible and every check compared against the superseded v2. Every
#      lookup now resolves as of the measurement day KNOWN BY THE CHECK DAY,
#      and the spread path asks `resolve()` — which reads correction rows —
#      instead of scanning `schedules`, which lists versions only.

#: The band's ends carry the rounding of the venue's own display: half a unit in
#: the last decimal place it printed (`1.00 ... 1.06` -> 0.005). R1 — DERIVED from
#: the response itself, so no tolerance figure is written down here.
#:
#: A pre-Y08 row whose priced amount cannot be read is still a measurement where
#: the contract's currency is provably the request's: Y08's own rule forbids
#: reading `commission_bps` only where the quote currency or unit DIFFERS from
#: the request. A `.US` listing is USD-quoted on IBKR and the preview requests in
#: USD, so its requested notional IS what the venue priced; an LSE line (ISUS,
#: quoted in pence) is not, and stays UNMEASURED.
USD_QUOTED_SUFFIXES = (".US",)

#: The writer is scheduled once per 86,400 seconds.  A row may cross one
#: schedule boundary while the next run is in progress; after that it has not
#: measured the value being queried.  This is a cadence, not a market-value
#: tolerance (CL-553).
MEASUREMENT_MAX_AGE_DAYS = 1


def _instrument_key(inst: str) -> str:
    return inst[:-3] if inst.upper().endswith(".CC") else inst


def _registry_identity(inst: str, venue: str, reg: CostRegistry):
    """`(registry instrument id, None)` or `(None, reason)` for a measured row.

    Exact id first; then the crypto vendor alias (`.CC`); then, for a symbol
    with NO venue suffix, the registry's own ids at THIS venue whose part
    before the suffix equals it. Two such ids are refused by name.
    """
    key = _instrument_key(str(inst))
    ids = sorted({s.instrument_id for s in reg.schedules if s.venue == venue})
    if key in ids:
        return key, None
    if "." not in key:
        hits = [i for i in ids if i.split(".")[0] == key]
        if len(hits) == 1:
            return hits[0], None
        if len(hits) > 1:
            return None, (f"AMBIGUOUS: bare {key!r} names {hits} at {venue}; the "
                          "join is refused rather than guessed — the sampler must "
                          "write the venue-suffixed symbol")
    return None, (f"no {venue} schedule for {key!r}: the act is a dated registration "
                  "in execution/cost_registry.build_default_registry (addendum "
                  "266/267 route)")


def _venue_amount(r: dict):
    """`(amount, currency, shares)` the VENUE says it priced, or Nones.

    The row's own Y08 fields where present; otherwise Y08's parser over the
    raw response the row kept. Shares are read from the same statement
    (`"10.03 GBP (0.1222 Shares)"`)."""
    import re
    amount, ccy = r.get("ordered_amount"), r.get("ordered_currency")
    text = str(((r.get("raw") or {}).get("amount") or {}).get("amount") or "")
    if amount is None:
        try:
            from scripts.ibkr_cost_preview import parse_ordered_amount
            amount, ccy = parse_ordered_amount(r.get("raw") or {})
        except Exception:                                  # noqa: BLE001
            amount, ccy = None, None
    m = re.search(r"\(([0-9][0-9,]*\.?[0-9]*)\s+Shares?\)", text)
    shares = float(m.group(1).replace(",", "")) if m else None
    return (float(amount) if amount is not None else None), ccy, shares


def _venue_band(r: dict):
    """`(lo, hi, currency, tolerance)` of the venue's quoted commission, or
    Nones. The tolerance is half a unit in the last decimal place printed."""
    import re
    text = str(((r.get("raw") or {}).get("amount") or {}).get("commission") or "")
    raw_nums = re.findall(r"[0-9][0-9,]*\.?[0-9]*", text)
    nums = [float(x.replace(",", "")) for x in raw_nums]
    m = re.search(r"\b([A-Z]{3})\b", text)
    if not nums:
        return None, None, None, None
    places = max(len(x.split(".")[1]) if "." in x else 0 for x in raw_nums)
    return min(nums), max(nums), (m.group(1) if m else None), 0.5 * 10.0 ** (-places)


def _fee_verdict(r: dict, verdict: dict, *, reg: CostRegistry, inst: str,
                 venue: str, acct: str, day: date, known: date) -> dict:
    side = r.get("side", "BUY")
    if side not in ("BUY", "SELL_TO_CLOSE"):
        side = "SELL_TO_CLOSE" if str(side).upper().startswith("S") else "BUY"
    if r.get("source") == "what-if preview":
        amount, ccy, shares = _venue_amount(r)
        lo, hi, band_ccy, tol = _venue_band(r)
        usd_quoted = str(r.get("instrument") or "").upper().endswith(USD_QUOTED_SUFFIXES)
        if (amount is None or lo is None) and usd_quoted and r.get("fee_bps") is not None:
            # the contract's currency is the request's: the row's own bps is
            # read, exactly as before F10, at the requested notional
            return _bps_verdict(r, verdict, reg=reg, inst=inst, venue=venue,
                                acct=acct, day=day, known=known, side=side)
        if amount is None or lo is None:
            verdict.update(status="UNMEASURED", kind="fee", detail=(
                "the venue's priced amount or its commission band cannot be read "
                "from this row (a pre-Y08 preview); an absence, never a "
                "disagreement"))
            return verdict
        if band_ccy and ccy and band_ccy != ccy:
            verdict.update(status="UNMEASURED", kind="fee", detail=(
                f"the band is in {band_ccy} and the priced amount in {ccy}; no "
                "rate is assumed to convert them"))
            return verdict
        price = (amount / shares) if shares else r.get("share_price_usd")
        try:
            est = reg.resolve(instrument_id=inst, venue_id=venue, account_class=acct,
                              side=side, size_usd=amount, as_of_timestamp=day,
                              known_by=known, share_price_usd=price)
        except CostScheduleAbsent as exc:
            verdict.update(status="ABSENT", detail=" ".join(str(exc).split())[:200])
            return verdict
        except Exception as exc:                       # noqa: BLE001
            verdict.update(status="UNRESOLVED", detail=f"{type(exc).__name__}: {str(exc)[:160]}")
            return verdict
        money = est.commission.bps / 1e4 * amount
        equal = (lo - tol) <= money <= (hi + tol)
        sched = f"{est.schedule_id}@{est.schedule_version}"
        verdict.update(
            kind="fee", status="EQUAL" if equal else "DRIFT", schedule=sched,
            side=side, priced_amount=amount, priced_currency=ccy,
            measured_band=[lo, hi], registered_money=round(money, 4),
            measured_bps=round((hi + lo) / 2 / amount * 1e4, 4),
            registered_bps=round(est.commission.bps, 4),
            detail=(f"venue band {lo:.2f}-{hi:.2f} {ccy} vs registered commission "
                    f"{money:.4f} {ccy} on {sched} ({side}, {amount:,.2f} {ccy} as "
                    f"the venue priced it; registry known by {known})"
                    + ("" if equal else " — the act: a new dated version of the "
                       "schedule, or a CORRECTION if the old figure was never true "
                       "(R-COST-CORRECTIONS)")))
        return verdict
    return _bps_verdict(r, verdict, reg=reg, inst=inst, venue=venue, acct=acct,
                        day=day, known=known, side=side)


def _bps_verdict(r: dict, verdict: dict, *, reg: CostRegistry, inst: str, venue: str,
                 acct: str, day: date, known: date, side: str) -> dict:
    """A fee measured in bps at the notional the row requested (Kraken's
    TradeVolume; a USD-quoted IBKR preview) against the registry's commission."""
    size = float(r.get("notional_usd") or 1000.0)
    try:
        est = reg.resolve(instrument_id=inst, venue_id=venue, account_class=acct,
                          side=side, size_usd=size, as_of_timestamp=day,
                          known_by=known, share_price_usd=r.get("share_price_usd"))
    except CostScheduleAbsent as exc:
        verdict.update(status="ABSENT", detail=" ".join(str(exc).split())[:200])
        return verdict
    except Exception as exc:                           # noqa: BLE001 — a per-share row without a price
        verdict.update(status="UNRESOLVED", detail=f"{type(exc).__name__}: {str(exc)[:160]}")
        return verdict
    sched = f"{est.schedule_id}@{est.schedule_version}"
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
    return verdict


#: F85 / CL-741 (R-CL741-1 option (c'), RULED by Hussain, "both", ledger note
#: d374390f under addendum 1421): the statuses a consumer of the drift verdicts
#: ACTS on. The third state is here so that it is noticed: a refusal nothing
#: raises is the unsafe kind (research note section 11, Saltzer & Schroeder).
#: Both consumers read this one tuple; neither keeps its own list.
ACTED_STATUSES: Tuple[str, ...] = ("DRIFT", "ABSENT", "STATISTIC_DEPENDENT")

#: The two sample statistics an UNDECLARED registered spread is read against.
UNDECLARED_READ_STATISTICS: Tuple[str, ...] = ("median", "p90")


def _spread_equal(measured: float, registered: float) -> bool:
    """One statistic against a registered spread: the reader's 25% tolerance,
    or, for a zero-spread schedule (the spread folded into the taker figure),
    the 1 bp touch bound. Unchanged by CL-741; it is now read once per
    statistic."""
    tol = SPREAD_TOLERANCE_REL * max(registered, 1e-9)
    return abs(measured - registered) <= tol or (registered == 0 and measured <= 1.0)


def _undeclared_spread_verdict(r: dict, verdict: dict, *, registered: float,
                               sched: str, known: date) -> dict:
    """F85 / CL-741, option (c'), as ruled: a schedule that does not say which
    statistic its spread is gets a verdict only where the sample's median AND
    its p90 agree on it. Where they disagree the verdict is STATISTIC_DEPENDENT
    and carries both figures; a row lacking either is NOT_COMPARABLE, and
    neither statistic is read alone in its place. A DRIFT names no statistic
    to register: which statistic the point is has to be said first.

    What it does not do (research note sections 13 and 15): it does not make a
    Roll estimate comparable with a quote, so a DRIFT under both on such a
    point is a finding about the charge, not evidence the market moved; and on
    a wide sample (p90 above 1.25 times the median) it reads the third state on
    most healthy nights."""
    med, p90 = (r.get(f"{s}_spread_bps") for s in UNDECLARED_READ_STATISTICS)
    if med is None or p90 is None:
        lacking = " and ".join(s for s, x in zip(UNDECLARED_READ_STATISTICS, (med, p90))
                               if x is None)
        verdict.update(status="NOT_COMPARABLE", detail=(
            f"{sched} does not declare its spread's statistic, so it is read against "
            f"both the median and the p90 of the sample; this row carries no {lacking}, "
            "and neither statistic is read alone in its place"))
        return verdict
    med, p90 = float(med), float(p90)
    eq_med, eq_p90 = _spread_equal(med, registered), _spread_equal(p90, registered)
    status = ("EQUAL" if eq_med and eq_p90 else
              "DRIFT" if not (eq_med or eq_p90) else "STATISTIC_DEPENDENT")
    figures = (f"quote-sampled median {med:.3f} bps and p90 {p90:.3f} bps vs registered "
               f"{registered} on {sched} (known by {known}; the schedule's statistic is "
               "UNDECLARED, so both are read)")
    tail = {"EQUAL": "",
            "DRIFT": (" — DRIFT under both statistics. The act: say which statistic the "
                      "registered point is, then a new dated version at that statistic; "
                      "no statistic is prescribed here"),
            "STATISTIC_DEPENDENT": (
                f" — the median reads {'EQUAL' if eq_med else 'DRIFT'} and the p90 reads "
                f"{'EQUAL' if eq_p90 else 'DRIFT'}: the verdict depends on which statistic the "
                "point is, which its schedule does not say. The act: say which statistic it is")}
    verdict.update(measured_bps=round(med, 3), measured_median_bps=round(med, 3),
                   measured_p90_bps=round(p90, 3), status=status,
                   detail=figures + tail[status])
    return verdict


def drift_vs_registry(rows: Sequence[dict], *, on: str,
                      registry: Optional[CostRegistry] = None,
                      max_age_days: Optional[int] = MEASUREMENT_MAX_AGE_DAYS
                      ) -> List[dict]:
    """Every measured row against the registry AS OF the measurement day,
    KNOWN BY the check day `on`. Never applies anything; names the act."""
    reg = registry or build_default_registry()
    known = date.fromisoformat(str(on)[:10])
    if max_age_days is not None and max_age_days < 0:
        raise ValueError("max_age_days must be non-negative or None")
    out = []
    for r in rows:
        venue = r["venue"]
        day = date.fromisoformat(str(r.get("run_on") or on)[:10])
        age_days = (known - day).days
        verdict = {"venue": venue, "instrument": r["instrument"], "run_on": str(day),
                   "source": r.get("source"), "measured": bool(r.get("measured")),
                   "age_days": age_days}
        if max_age_days is not None and (age_days < 0 or age_days > max_age_days):
            why = (f"measurement {day} is {age_days} day(s) old at query day {known}"
                   if age_days >= 0 else
                   f"measurement {day} is {-age_days} day(s) after query day {known}")
            verdict.update(status="SKIPPED", detail=why +
                           f"; the daily cadence allows at most {max_age_days} day(s)")
            out.append(verdict)
            continue
        if not r.get("measured"):
            verdict.update(status="UNMEASURED", detail=r.get("note") or "no figure in the measurement")
            out.append(verdict)
            continue
        inst, why = _registry_identity(str(r["instrument"]), venue, reg)
        if inst is None:
            verdict.update(status="AMBIGUOUS" if why.startswith("AMBIGUOUS") else "ABSENT",
                           detail=why)
            out.append(verdict)
            continue
        if inst != str(r["instrument"]):
            verdict["registry_instrument"] = inst
        cands = [s for s in reg.schedules if s.instrument_id == inst and s.venue == venue]
        acct = cands[0].account_class
        if "median_spread_bps" in r:
            # a spread needs neither size nor share price, but the ROW that
            # answers is resolve()'s — which reads correction rows — never a
            # scan of `schedules`. A per-share schedule wants a price to
            # resolve at all; 100 locates the row and moves no spread.
            try:
                est = reg.resolve(instrument_id=inst, venue_id=venue, account_class=acct,
                                  side="BUY", size_usd=1000.0, as_of_timestamp=day,
                                  known_by=known, share_price_usd=100.0)
            except CostScheduleAbsent:
                verdict.update(status="ABSENT", detail=f"no {venue} schedule for {inst!r} covers {day}")
                out.append(verdict)
                continue
            sched_obj = reg.row_for(est)
            sched = f"{sched_obj.schedule_id}@{sched_obj.version}"
            registered = sched_obj.spread_bps
            # F85 / CL-711: read the statistic the schedule DECLARES; an
            # undeclared schedule keeps the median read and the verdict says
            # so. A declared statistic the row does not carry is refused,
            # never substituted (the median is not a p90).
            declared = getattr(sched_obj, "spread_statistic", "") or ""
            verdict.update(kind="spread", registered_bps=registered, schedule=sched,
                           statistic=declared or "UNDECLARED")
            if not declared:
                out.append(_undeclared_spread_verdict(r, verdict, registered=registered,
                                                      sched=sched, known=known))
                continue
            stat = declared
            raw = r.get(f"{stat}_spread_bps")
            if raw is None:
                verdict.update(status="NOT_COMPARABLE", detail=(
                    f"{sched} declares its spread the sample's {stat}; this row carries "
                    f"no {stat}_spread_bps, and no other statistic is read in its place"))
                out.append(verdict)
                continue
            measured = float(raw)
            equal = _spread_equal(measured, registered)
            verdict.update(measured_bps=round(measured, 3),
                           status="EQUAL" if equal else "DRIFT",
                           detail=(f"quote-sampled {stat} spread {measured:.3f} bps vs registered "
                                   f"{registered} on {sched} (known by {known})" + ("" if equal else
                                   f" — the act: a new dated version with the measured {stat} "
                                   "spread (spread_spread from the sample's p90-min)")))
            out.append(verdict)
            continue
        out.append(_fee_verdict(r, verdict, reg=reg, inst=inst, venue=venue, acct=acct,
                                day=day, known=known))
    return out


def one_line(verdicts: Sequence[dict], *, walk_drift: Optional[str] = None) -> str:
    """The nightly COST DRIFT line. Since CL-433 (ruled, ledger addendum 965
    and its dated note of 2026-10-28) it also names the kappa bound that
    decided each Kraken instrument's creation walk charge, whatever was
    measured tonight — the decision is declared, so it has no SKIPPED state.

    `walk_drift` (CL-456, ruled in addendum 988: a reading that records and
    never blocks) is `kappa_estimate.walk_drift_line`'s clause, how far each
    declared figure has moved since its run day. The caller supplies it
    because it reads the kappa store; left None, the line is unchanged."""
    from adaptive_apex.execution.kappa_estimate import walk_charge_line
    return (_drift_text(verdicts) + "; " + walk_charge_line()
            + (f"; {walk_drift}" if walk_drift else ""))


def _drift_text(verdicts: Sequence[dict]) -> str:
    if not verdicts:
        return "nothing measured yet — scripts/venue_fee_measure.py (Kraken TradeVolume + Ticker), scripts/ibkr_cost_preview.py, scripts/ibkr_quote_spread.py"
    by_venue: Dict[str, Dict[str, int]] = {}
    dates: Dict[str, List[str]] = {}
    for v in verdicts:
        by_venue.setdefault(v["venue"], {}).setdefault(v["status"], 0)
        by_venue[v["venue"]][v["status"]] += 1
        if v.get("run_on"):
            dates.setdefault(v["venue"], []).append(str(v["run_on"])[:10])
    parts = []
    for venue, counts in sorted(by_venue.items()):
        ds = sorted(set(dates.get(venue, ())))
        date_text = (ds[0] if len(ds) == 1 else f"{ds[0]}..{ds[-1]}") if ds else "unknown"
        parts.append(f"{venue}: " + ", ".join(
            f"{k}={n}" for k, n in sorted(counts.items())) +
            f" (measured {date_text})")
    drift = [f"{v['venue']}/{v['instrument']}@{v.get('run_on')} {v.get('kind', '')} {v.get('measured_bps')} vs {v.get('registered_bps')}"
             for v in verdicts if v["status"] == "DRIFT"]
    if drift:
        parts.append("DRIFT: " + "; ".join(drift[:6]))
    split = [f"{v['venue']}/{v['instrument']}@{v.get('run_on')} median "
             f"{v.get('measured_median_bps')} p90 {v.get('measured_p90_bps')} vs "
             f"{v.get('registered_bps')}"
             for v in verdicts if v["status"] == "STATISTIC_DEPENDENT"]
    if split:
        parts.append("STATISTIC_DEPENDENT: " + "; ".join(split[:6]))
    absent = [f"{v['venue']}/{v['instrument']}" for v in verdicts if v["status"] == "ABSENT"]
    if absent:
        parts.append("ABSENT: " + ", ".join(absent[:6]))
    skipped = [f"{v['venue']}/{v['instrument']} measured {v.get('run_on')} "
               f"({v.get('age_days')}d old)"
               for v in verdicts if v["status"] == "SKIPPED"]
    if skipped:
        parts.append("SKIPPED: " + "; ".join(skipped[:6]))
    nc = [f"{v['venue']}/{v['instrument']} (needs the {v.get('statistic')})"
          for v in verdicts if v["status"] == "NOT_COMPARABLE"]
    if nc:
        parts.append("NOT_COMPARABLE: " + ", ".join(nc[:6]))
    return "; ".join(parts) + "; the registry changes by a dated commit, never here"
