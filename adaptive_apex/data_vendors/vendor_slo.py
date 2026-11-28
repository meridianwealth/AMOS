r"""Ten SLIs, not three thousand — and exactly two ways to say something.

`HC-DQ-4` (register D04) and `HC-DQ-5` (D05).

      D04's pin   "no SLO is defined per series; the remedy is the primary
                  source's own 'combining smaller services for monitoring
                  purposes'"
      D05's pin   "an actionable vendor finding reaches the work-order
                  ledger, never report text alone"

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** an SLI at a level anything can be measured at, and a
declared set of output channels.

**What the system does today in its absence:** roughly 3,000 series each
fetched a few times, with no aggregation. Google's SRE Workbook names this
exact shape as the low-traffic pathology and gives the remedy in its own
words — *"combining smaller services for monitoring purposes"*. Per-series
SLOs over a handful of requests measure nothing: a single failure swamps
the ratio, and the ratio is noise either way.

**A MEASURED FIGURE IN THE ROW IS WRONG, AND IT IS CORRECTED HERE.** The
register records *"at 10 requests/hour one failure is a 1,000x burn rate
against 99.9%"*. Addendum 412's audit flagged it and the arithmetic
confirms: an error budget of 0.1% consumed at 10% is **0.10 / 0.001 =
100x**, not 1,000x. The row's CONCLUSION is untouched — a hundredfold burn
rate is still the pathology — and `D04`'s sibling `G04` derived its own
figures from the same measurement consistently, which is why this reads as
a slip rather than a wrong model.

WHY THE LEVEL IS (VENDOR, ENDPOINT)
=====================================
It is the level at which a failure means one thing. A symbol that does not
exist and a vendor that is down both appear as "this series failed"; only
at the endpoint does the difference show as a rate. Ten SLIs is also
inside the estate's five-or-fewer-per-component guidance once the vendors
are counted as components, which is where the number comes from rather
than from taste.

**EXACTLY TWO CHANNELS, AND THE THRESHOLDS ARE DEFERRED BY RULING**
====================================================================
Addendum 406 ruled it: build the two channels now under the default **a
FAULT files a work order, everything else reports**, and the two THRESHOLDS
are deferred to `HC-DQ-5b` — *"DEFERRED TO MEASUREMENT, not awaiting a
ruling"*. G04 records why: at 99.9% over four weeks and ~10 requests/hour
the budget is **6.72 failures**, so *"10% of the window's budget"* is
**0.67 failures — below one**, and a burn-rate framing implies a
calibration a discrete count under one cannot express.

So nothing here invents a threshold. The channel is chosen by the
`HC-DQ-1` bucket, which is a classification rather than a rate, and the
rate-based rung arrives when there are counted buckets to derive it from.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .response_taxonomy import FAULT, classify

#: The two channels. Google's SRE definition is the reason there are only
#: two and why a report line is not one of the actionable ones: *"pages and
#: tickets are the only valid ways to get a human to take action."*
WORK_ORDER = "WORK_ORDER"
REPORT_LINE = "REPORT_LINE"
CHANNELS = (WORK_ORDER, REPORT_LINE)

#: The corrected arithmetic. 0.10 of a 0.001 budget is 100x, not the
#: 1,000x the register records — see the module docstring.
BURN_RATE_AT_TEN_PERCENT = 100

#: THE SLI SET. One per (vendor, endpoint), and the endpoints are the ones
#: the estate actually calls.
SLIS: Tuple[Tuple[str, str], ...] = (
    ("binance", "klines"),
    ("binance", "exchangeInfo"),
    ("kraken", "OHLC"),
    ("kraken", "AssetPairs"),
    ("kraken", "TradeVolume"),
    ("eodhd", "eod"),
    ("eodhd", "intraday"),
    ("eodhd", "fundamentals"),
    ("ibkr", "marketdata-snapshot"),
    ("ibkr", "whatif"),
)

#: Above this the SLI set has stopped being a summary. The guidance is the
#: estate's own five-or-fewer-per-component, with the vendors as the
#: components — four vendors, so twenty is the ceiling and ten is the set.
MAX_SLIS = 20


class SLONotDefined(KeyError):
    """Asked for an SLI that is not declared. Never invented on demand."""


@dataclass(frozen=True)
class SLIKey:
    vendor: str
    endpoint: str

    def __str__(self) -> str:
        return f"{self.vendor}/{self.endpoint}"


@dataclass(frozen=True)
class Observation:
    """One counted window for one SLI. Counts, never rates.

    Rates are computed where they are read, so a caller cannot hand in a
    ratio whose denominator nobody can see — which is how a low-traffic
    SLI comes to look precise.
    """

    key: SLIKey
    requests: int
    faults: int
    window_days: int

    @property
    def rate(self) -> Optional[float]:
        """None when there is nothing to divide by. **Never 0.0** — no
        requests is not perfect reliability."""
        return (self.faults / self.requests) if self.requests else None


def sli_for(vendor: str, endpoint: str) -> SLIKey:
    """The declared SLI, or a refusal.

    Inventing one on demand would let the set grow past the point where it
    summarises anything, one caller at a time and invisibly.
    """
    pair = (str(vendor).lower(), str(endpoint))
    if pair not in SLIS:
        raise SLONotDefined(
            f"no SLI is declared for {pair} — the declared set is "
            f"{len(SLIS)} (vendor, endpoint) pairs, and it stays a summary "
            "only because it is not extended on demand")
    return SLIKey(*pair)


def channel_for(record) -> str:
    """WORK_ORDER or REPORT_LINE. Ruled default, no threshold.

    Addendum 406: *"a FAULT files a work order, everything else reports"*.
    The bucket comes from `HC-DQ-1`, so the two cannot drift apart — and
    the rate-based rung is `HC-DQ-5b`, deferred to measurement.
    """
    return WORK_ORDER if classify(record).bucket == FAULT else REPORT_LINE


def route(records: Iterable) -> Dict[str, List]:
    """Every record into exactly one of the two channels.

    Exactly one: a record in neither is a silence, and a record in both is
    a report line that also pretends to be actionable.
    """
    out: Dict[str, List] = {c: [] for c in CHANNELS}
    for record in records:
        out[channel_for(record)].append(record)
    return out


def aggregate(records: Iterable, endpoint_of, window_days: int = 28,
              *, bucket_of=None) -> Dict[str, Observation]:
    """Counts per (vendor, endpoint). **Never per series.**

    `endpoint_of` maps a record to its endpoint, threaded in rather than
    guessed from the symbol — the caller knows which call it made and this
    module does not.

    `bucket_of` (F14 / CL-787, 2026-11-20) maps a record to its bucket where
    the caller holds one already decided; the default is `classify`, as
    before. It exists because two owners disagree on the no-status shapes:
    measured on the creation loop's dated refusal rows, 4,329 EODHD rows read
    FAULT by `classify` and REFUSAL by `fetch_memory.bucket_for` (the vendor
    answered "nothing here" with no status). The live count reads the bucket
    the estate ACTED on, and a success is a request that is no bucket of the
    taxonomy at all.
    """
    counts: Dict[str, List[int]] = {}
    for record in records:
        key = sli_for(record.vendor, endpoint_of(record))
        row = counts.setdefault(str(key), [0, 0])
        row[0] += 1
        bucket = (bucket_of(record) if bucket_of is not None
                  else classify(record).bucket)
        if bucket == FAULT:
            row[1] += 1
    return {name: Observation(SLIKey(*name.split("/", 1)), requests=r,
                              faults=f, window_days=window_days)
            for name, (r, f) in counts.items()}


def slo_line(observations: Dict[str, Observation]) -> str:
    """One line for the whole vendor surface, not one per series."""
    if not observations:
        return ("VENDOR SLIs (HC-DQ-4): nothing counted this window — "
                "no requests is not perfect reliability")
    bits = []
    for name in sorted(observations):
        o = observations[name]
        rate = "unmeasured" if o.rate is None else f"{o.rate:.1%}"
        bits.append(f"{name} {o.faults}/{o.requests} ({rate})")
    return ("VENDOR SLIs (HC-DQ-4): " + "; ".join(bits)
            + f". {len(SLIS)} declared SLIs at the (vendor, endpoint) "
              "level, never per series. Only FAULT files a work order "
              "(HC-DQ-5, ruled default); the rate thresholds are deferred "
              "to HC-DQ-5b until there are counted buckets to derive them "
              "from.")
