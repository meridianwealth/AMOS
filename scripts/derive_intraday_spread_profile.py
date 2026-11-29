"""Derive the intraday spread profile from Apex's recorded market events.

    python scripts/derive_intraday_spread_profile.py           # report only
    python scripts/derive_intraday_spread_profile.py --emit    # write artifact

Open item #57. Reads `data/market_events_*.jsonl`, buckets every quoted spread
by UTC hour and reduces each bucket to median / mean / p99 / max.

**The output is evidence, not code.** `--emit` writes JSON under `artifacts/`
and deliberately does not generate a module: Apex's only intraday observations
come from a venue that was de-registered on 2026-07-29 for never having been
costed, and
`tests/test_single_venue_discipline.py::test_no_module_hardcodes_coinbase`
forbids naming it in executable code anywhere in the package. That guard is
right — pricing against an unregistered venue is R-002 itself — so the
measurement is recorded where evidence belongs instead of being smuggled in as
a registered profile.

Deterministic: no clock is read into the output, no sampling, no randomness.
The `--emit` payload is identical across runs for identical inputs.
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.execution.intraday_spread_profile import (  # noqa: E402
    IntradaySpreadProfile, PhaseBasis, summarise)

DATA_GLOB = str(REPO_ROOT / "data" / "market_events_*.jsonl")
OUT_PATH = (REPO_ROOT / "artifacts" / "intraday"
            / "btc_usd_source_venue_utc_hour.json")

#: The instrument these observations describe. The venue they were taken at is
#: read from the data rather than written here, so that this script names no
#: de-registered venue either.
INSTRUMENT = "BTC-USD"

#: Why this profile may not price anything. Facts about provenance, not
#: judgements, and each names its source.
NON_PRICING = (
    "the source venue below was DE-REGISTERED by Apex on 2026-07-29 because it "
    "'was never costed under M4' (execution/fees.py, open item #31). Apex "
    "executes BTC-USD at kraken, so these observations describe a book Apex "
    "does not trade against",
    "kraken's registered schedules model spread_bps = 0.0 — 'not zero because "
    "they were measured at zero, zero because they were not measured' "
    "(cost_registry.py) — so there is no spread component at the execution "
    "venue for an observation to condition even if the venues matched",
)

GAPS = (
    "three capture runs only, spanning six UTC dates. No single UTC date is "
    "fully covered and hour coverage is uneven",
    "basis is UTC_HOUR and not SESSION, because a 24-hour venue has no open, "
    "mid or close. E2-3 asks for session phases, so this profile cannot "
    "satisfy it whatever its provenance",
    "the overwhelming majority of quotes sit at the venue's minimum tick, so "
    "the median is near-flat across every hour and only the tail carries the "
    "intraday signal",
)


def load():
    """Bucket every usable quoted spread by UTC hour."""
    by_bucket, days, venues = defaultdict(list), set(), set()
    files = sorted(glob.glob(DATA_GLOB))
    if not files:
        raise SystemExit(f"no market event files matched {DATA_GLOB}")
    skipped = 0
    for path in files:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    skipped += 1
                    continue
                spread, ts = event.get("spread_bps"), event.get("ts")
                if spread is None or ts is None:
                    skipped += 1
                    continue
                try:
                    value = float(spread)
                    when = datetime.fromtimestamp(float(ts), tz=timezone.utc)
                except (TypeError, ValueError, OSError, OverflowError):
                    skipped += 1
                    continue
                # Same rejections as SpreadMonitor.observe, for the same
                # reason: a single NaN poisons a mean silently.
                if value != value or value in (float("inf"), float("-inf")):
                    skipped += 1
                    continue
                if value < 0:
                    skipped += 1
                    continue
                by_bucket[f"{when.hour:02d}"].append(value)
                days.add(when.date())
                if event.get("source"):
                    venues.add(str(event["source"]))
    return by_bucket, sorted(days), sorted(venues), skipped, files


def build_profile(by_bucket, days, venues) -> IntradaySpreadProfile:
    if len(venues) != 1:
        raise SystemExit(
            f"expected exactly one source venue, found {venues}. A profile "
            "pooling two venues would be the substitution this exists to stop.")
    return IntradaySpreadProfile(
        instrument_id=INSTRUMENT,
        source_venue=venues[0],
        basis=PhaseBasis.UTC_HOUR,
        observed_from=days[0],
        observed_to=days[-1],
        buckets={b: summarise(b, v) for b, v in by_bucket.items()},
        non_pricing_reasons=NON_PRICING,
        stated_gaps=GAPS,
    )


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--emit", action="store_true",
                    help="write the JSON evidence artifact")
    args = ap.parse_args()

    by_bucket, days, venues, skipped, files = load()
    profile = build_profile(by_bucket, days, venues)
    stats = profile.buckets

    print(f"files    : {len(files)}")
    print(f"quotes   : {profile.observation_count} usable, {skipped} skipped")
    print(f"dates    : {len(days)}  {days[0]} .. {days[-1]}")
    print(f"venue    : {profile.source_venue}   "
          f"pricing_eligible={profile.pricing_eligible}")
    print(f"basis    : {profile.basis.value}  ({len(stats)} buckets)")
    for b in sorted(stats):
        print("  " + stats[b].summary())

    p99s = [s.p99_bps for s in stats.values()]
    meds = [s.median_bps for s in stats.values()]
    print(f"\np99    across hours: {min(p99s):.5f} .. {max(p99s):.5f} bps "
          f"({max(p99s)/min(p99s):.1f}x)")
    print(f"median across hours: {min(meds):.5f} .. {max(meds):.5f} bps "
          f"({max(meds)/min(meds):.2f}x)")
    print("\nagainst kraken's 80.0 bps/side taker fee, the widest hour's p99 "
          f"is {100*max(p99s)/80.0:.2f}% of one side's commission")

    if not args.emit:
        print("\nreport only — pass --emit to write the evidence artifact")
        return 0

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "instrument_id": profile.instrument_id,
        "source_venue": profile.source_venue,
        "basis": profile.basis.value,
        "observed_from": profile.observed_from.isoformat(),
        "observed_to": profile.observed_to.isoformat(),
        "observation_count": profile.observation_count,
        "skipped": skipped,
        "source_files": [Path(f).name for f in files],
        "pricing_eligible": profile.pricing_eligible,
        "non_pricing_reasons": list(profile.non_pricing_reasons),
        "stated_gaps": list(profile.stated_gaps),
        "buckets": {
            b: {"n": s.n, "median_bps": s.median_bps, "mean_bps": s.mean_bps,
                "p99_bps": s.p99_bps, "max_bps": s.max_bps}
            for b, s in sorted(stats.items())
        },
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2, sort_keys=True),
                        encoding="utf-8")
    print(f"\nwrote {OUT_PATH.relative_to(REPO_ROOT).as_posix()}")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
