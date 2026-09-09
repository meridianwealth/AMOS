"""Lineage probes for the standing loops — feeding S-R5's measured
dependency graph. Built 2026-09-08 (addendum 210), closing the Q48
starvation amber the harness has reported nightly since it went live —
and the reason it matters is now proven by its own absence: the
dead-end read "creation hunts instrument_universe.yaml, which nothing
writes" sat invisible for want of exactly these records.

One call per loop cycle, COARSE by design: the graph needs which fact
types each loop read and wrote, not per-row detail. GUARDED: a lineage
probe must never break a loop — any failure is swallowed after a
best-effort note, because the probe is telemetry about the estate, not
part of it.
"""

from __future__ import annotations


def record_cycle(loop_name: str, on: str, reads, writes) -> bool:
    """Append read/write lineage events for one loop cycle. Returns True
    when recorded, False when swallowed (never raises)."""
    try:
        from adaptive_apex.health.graphs import LineageRecorder
        tick = int(str(on)[:10].replace("-", ""))
        rec = LineageRecorder()
        for fact in reads:
            rec.record_read(tick, loop_name, str(fact))
        for fact in writes:
            rec.record_write(tick, loop_name, str(fact))
        return True
    except Exception:
        return False


#: The fact types each loop touches, coarse-grained. A loop that gains a
#: store adds it here — and the S-R5 reconciliation flags any observed
#: read that is missing, so drift is measured rather than trusted.
FABRIC_READS = ("universe_graph", "screen_buckets", "market_cache",
                "envelope", "presence_records")
FABRIC_WRITES = ("fabric_ledger", "targeting_table", "frontier",
                 "screen_buckets", "presence_records",
                 "instrument_universe_synced")

CREATION_READS = ("instrument_universe", "instrument_universe_synced",
                  "hunt_config", "market_cache", "regime_dials")
CREATION_WRITES = ("kc4_pool", "bg_passes", "bg_failures", "scorecard",
                   "bg_progress")

TESTER_READS = ("bg_passes", "scorecard", "kc4_pool", "tester_registry")
TESTER_WRITES = ("tester_registry", "t0_parity", "t1_state",
                 "telemetry", "t2_status", "tester_progress")
