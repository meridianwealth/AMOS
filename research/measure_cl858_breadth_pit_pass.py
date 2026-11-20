"""CL-858's own-store measurement: ONE real pass of the shipped producer
(`adaptive_apex/data_vendors/breadth_pit_feed.produce`) over a COPY of the live
tree's frozen breadth cache, in a scratch root. It asks the real price vendor
and the real publisher; it writes only under --scratch and never into a tree.

    py -3.14 research/measure_cl858_breadth_pit_pass.py --live PATH --scratch PATH --now 2026-11-20T12:00:00+00:00

All three arguments are required: no tree is guessed and no clock is read.
The vendor key is read from the environment by the estate's own data layer.
"""
import argparse
import json
import pathlib
import shutil
import sys
from datetime import datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from adaptive_apex.data_vendors import breadth_pit_feed as B  # noqa: E402


class Counting:
    """The real adapter, with its asks counted by outcome."""

    def __init__(self, inner):
        self.inner, self.asks, self.errors = inner, 0, {}

    def fetch_ohlcv(self, code, start, end, expect_delisting=False):
        self.asks += 1
        try:
            return self.inner.fetch_ohlcv(code, start, end, expect_delisting=expect_delisting)
        except Exception as exc:                        # noqa: BLE001
            self.errors[type(exc).__name__] = self.errors.get(type(exc).__name__, 0) + 1
            raise


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--now", required=True)
    a = ap.parse_args()
    scratch = pathlib.Path(a.scratch)
    frozen = scratch / B.FROZEN_REL
    if not frozen.exists():
        shutil.copytree(pathlib.Path(a.live) / B.FROZEN_REL, frozen)
    from adaptive_apex.data_vendors import aux_feeds as AF
    adapter = Counting(AF._eodhd())
    out = B.produce(str(scratch), datetime.fromisoformat(a.now), adapter=adapter)
    out["vendor_asks"], out["vendor_errors"] = adapter.asks, adapter.errors
    live = scratch / B.DIR_REL
    v = live / B.VINTAGES
    rows = [json.loads(x) for x in v.read_text(encoding="utf-8").splitlines()] if v.exists() else []
    out["restated_names"] = [r["ticker"] for r in rows if r.get("kind") == "restated"][:40]
    out["replaced_bytes"] = sum(p.stat().st_size for p in (live / B.REPLACED).glob("*.json")) \
        if (live / B.REPLACED).exists() else 0
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
