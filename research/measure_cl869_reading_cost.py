"""CL-869: what does deriving the execution-delay record on read COST?

The research leg graded this a measurement question (grade E): the
event-sourcing sources place replay cost "at large event counts" and give no
threshold. Measured here on this machine: a Kraken journal of N orders
(two rows each) written through `order_event_log.OrderEventLog`, then
`execution_delay.reading` timed cold (journal changed since the last read)
and warm (memo hit: one stat per file).

    py -3.14 research/measure_cl869_reading_cost.py
"""
from __future__ import annotations

import calendar
import os
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.runtime import execution_delay as ed  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402

START = calendar.timegm((2026, 11, 1, 0, 0, 0))


def main() -> int:
    for n in (100, 1000, 5000, 20000):
        with tempfile.TemporaryDirectory() as td:
            live = os.path.join(td, "data", "live")
            os.makedirs(live)
            clock = {"t": START}
            log = oel.OrderEventLog(os.path.join(live, "order_events.jsonl"),
                                    clock=lambda: clock["t"], run_id="cost")
            for i in range(n):
                leg = ed.ENTRY if i % 2 == 0 else ed.EXIT
                bar = START + 60.0 * i
                clock["t"] = bar + 6.0
                log.append(oel.SUBMIT_INTENT, ts_origin=bar + 5.0, durable=False,
                           client_order_id=f"c{i}", venue="kraken", path=leg,
                           bar_close=bar, clock_skew_s=0.0, decision_price=100.0)
                clock["t"] = bar + 31.0
                log.append(oel.FILL, ts_origin=bar + 30.0, durable=False,
                           client_order_id=f"c{i}", price=100.0)
            size = os.path.getsize(os.path.join(live, "order_events.jsonl"))
            t0 = time.perf_counter()
            ed.reading(live, as_of="2026-11-30")
            cold = time.perf_counter() - t0
            t0 = time.perf_counter()
            for _ in range(100):
                ed.reading(live, as_of="2026-11-30")
            warm = (time.perf_counter() - t0) / 100
            print(f"orders {n:>6}  rows {2 * n:>6}  bytes {size:>9}  "
                  f"cold {cold * 1000:9.1f} ms  warm {warm * 1000:7.2f} ms")
    return 0


if __name__ == "__main__":
    sys.exit(main())
