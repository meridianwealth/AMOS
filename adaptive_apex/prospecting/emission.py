"""One measurement-lane tick: screen on touch, sentinel, ledger, table.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Stage 0 built the ledger and the
table; stage 1 built the graph, the gate and the sentinel. Nothing RUNS
them: there is no act that takes a universe, routes every node through the
ruled lookup order, computes L0 statistics on what may be looked at, writes
every look to the fabric ledger at decision time, folds Hussain's pins and
parks, and emits the shadow-mode targeting table. This module is that act.
What the system does in its absence: five modules that each refuse
correctly, and no targeting table.

WHAT A TICK DOES, IN ORDER
===========================
1. Route every universe node through the screen-on-touch gate (fail is a
   routing event; the loop continues).
2. For nodes whose bucket allows statistics (approved AND pending — Q5:
   sentinel on pending is allowed, hand-over is not), read the DISPOSABLE
   CACHE ONLY. A node with no cached series is never silently skipped: it
   gets an ACQUISITION_PROPOSAL row (P-R9's route) because a fetch is a
   costed act and the envelope is not yet ruled (Q1 draft pending).
3. Write one LOOK per sentinel reading to the fabric ledger, stage
   "sentinel", cost vector alongside findings (cost_accounting). Cache
   reads cost 0 data fetch; compute is unmetered this phase and SAYS SO in
   the findings rather than claiming a measured zero.
4. Fold the manual lane from the ledger (P-R29): the last PIN or PARK per
   patch governs. Parked patches leave the table; pinned patches rank
   first, reason shown.
5. Emit the targeting table, mode="shadow" (Q3: the sole-source contract
   needs the pre-registered comparison; this module cannot claim it).

RANKING, DECLARED (R1): stage 2's attention index does not exist yet. The
v1 order is pinned-first, then daily volatility descending — chosen a
priori as the crudest attention proxy, named on every row's rank_basis so
no reader mistakes it for the index.

DETERMINISM: no clock; `on` (ISO date) threads through everything.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Callable, Mapping, Optional, Sequence, Tuple

from adaptive_apex.compliance.crypto_screening import (
    GROUP_A_SPOT_ROUTE,
    GROUP_B_RESEARCH_ONLY,
    RATIFIED_EXTENSION_2026_08_30,
)
from adaptive_apex.compliance.equity_screen import TABLE as EQUITY_TABLE
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEntry,
    FabricEvent,
    FabricLedger,
)
from adaptive_apex.prospecting.screening_gate import (
    APPROVED,
    PENDING,
    ScreenOnTouchGate,
)
from adaptive_apex.prospecting.sentinel import SentinelReading, compute_sentinel
from adaptive_apex.prospecting.targeting_table import (
    TargetingRow,
    TargetingTable,
    save as save_table,
)
from adaptive_apex.prospecting.universe_graph import (
    InstrumentNode,
    UniverseSnapshot,
)

_ZERO_COST = {k: 0.0 for k in BUDGET_TYPES}

#: A series provider: node -> [(iso_date, close), ...] or None when no data
#: is available WITHOUT a costed act. The caller owns fetch decisions.
SeriesProvider = Callable[[InstrumentNode], Optional[Sequence[Tuple[str, float]]]]


def build_universe_v1(*, version: str, taken_on: str) -> UniverseSnapshot:
    """Current vendor scope: §8 crypto (Groups A and B — B enters the graph
    and stalls at the gate, which is the ruled posture, not an exclusion)
    plus the certified-equity v1 table. FX and commodities enter when their
    envelope slice is ruled (the spec's near-term working set)."""
    nodes = []
    for asset in GROUP_A_SPOT_ROUTE + RATIFIED_EXTENSION_2026_08_30:
        nodes.append(InstrumentNode(
            instrument=f"{asset}-USD", venue="kraken", asset_class="crypto",
            market="global", segment="spot-route",
            catalogue={"research_symbol": f"{asset}-USD.CC",
                       "bar_sizes": ["1d", "1h", "15m"],
                       "source": "eodhd/binance-public"}))
    for asset in GROUP_B_RESEARCH_ONLY:
        nodes.append(InstrumentNode(
            instrument=f"{asset}-USD", venue="kraken", asset_class="crypto",
            market="global", segment="research-only",
            catalogue={"research_symbol": f"{asset}-USD.CC",
                       "bar_sizes": ["1d", "1h", "15m"],
                       "source": "eodhd/binance-public"}))
    for row in EQUITY_TABLE:
        ticker, region, sector = row[0], row[1], row[2]
        nodes.append(InstrumentNode(
            instrument=ticker, venue="ibkr", asset_class="equity",
            market=region, segment=sector,
            catalogue={"research_symbol": ticker, "bar_sizes": ["1d"],
                       "source": "eodhd"}))
    return UniverseSnapshot(version=version, taken_on=taken_on,
                            all_nodes=tuple(nodes))


def cache_only_series_provider(cache_dir) -> SeriesProvider:
    """Reads `market_data`'s disposable cache and NOTHING else — no network,
    no fetch cost. Absence returns None; the tick routes it to P-R9."""
    cache = Path(cache_dir)

    def provide(node: InstrumentNode):
        symbol = str(node.catalogue.get("research_symbol") or node.instrument)
        safe = symbol.replace("/", "-").replace(".", "_")
        path = cache / f"{safe}_daily.csv"
        if not path.exists():
            return None
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
        return [(r["date"], float(r["value"])) for r in rows]

    return provide


def cache_only_dollar_volume_provider(cache_dir):
    """Dollar volumes from the stage-8 OHLCV cache (close x volume per
    bar). Reads disk only; absence returns None and the sentinel declares
    the gap rather than faking a zero."""
    cache = Path(cache_dir)

    def provide(node: InstrumentNode):
        symbol = str(node.catalogue.get("research_symbol") or node.instrument)
        safe = symbol.replace("/", "-").replace(".", "_")
        path = cache / f"{safe}_ohlcv.csv"
        if not path.exists():
            return None
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
        return [float(r["close"]) * float(r["volume"]) for r in rows]

    return provide


def manual_lane_state(ledger_path) -> Mapping[str, FabricEntry]:
    """The last PIN or PARK per patch governs (P-R29). Reads the ledger —
    the lane has no store of its own, deliberately: a second store of pin
    state beside the ledger would be R-002's shape."""
    state: dict = {}
    for e in FabricLedger.read_all(ledger_path):
        if e.event in (FabricEvent.PIN, FabricEvent.PARK) and e.patch_id:
            state[e.patch_id] = e
    return state


def run_tick(*, snapshot: UniverseSnapshot, gate: ScreenOnTouchGate,
             ledger: FabricLedger, provider: SeriesProvider,
             on: str, table_path, top_n: int = 25,
             tick_id: Optional[str] = None,
             patch_rank: Optional[Mapping[str, int]] = None,
             allocator: Optional[Callable[[list, FabricLedger],
                                          Optional[Mapping[str, int]]]] = None,
             volume_provider: Optional[Callable[[InstrumentNode],
                                                Optional[Sequence[float]]]] = None,
             bucket_of: Optional[Mapping[str, str]] = None,
             bucket_weight: Optional[Mapping[str, float]] = None
             ) -> dict:
    """`tick_id` defaults to `on` — one tick per day is the cadence. A
    second same-day tick (a re-run after a mechanism fix) supplies its own
    id so its looks append rather than collide; the ledger keeps both,
    which is the append-only rule doing its job."""
    tick = tick_id or on
    lane = manual_lane_state(ledger.path)
    buckets_seen: dict = {}
    readings: list = []
    unfetched: list = []

    for node in snapshot.all_nodes:
        verdict = gate.route(node.instrument, node.venue, node.asset_class,
                             on=on)
        buckets_seen.setdefault(verdict.bucket, []).append(node.node_id)
        if verdict.bucket not in (APPROVED, PENDING):
            continue  # a FAIL routes on; the loop continues (P-R6)
        series = provider(node)
        if series is None:
            unfetched.append(node.node_id)
            ledger.append(FabricEntry(
                entry_id=f"{tick}-acq-{node.instrument}@{node.venue}",
                event=FabricEvent.ACQUISITION_PROPOSAL,
                recorded_on=on, occurred_at=on,
                patch_id=node.patch_id,
                findings=(f"{node.instrument}: no cached daily series; a "
                          "fetch is a costed act and the envelope is not "
                          "yet ruled (Q1 draft pending). P-R9: reported, "
                          "not silently skipped."),
                reason="data absent without a costed fetch"))
            continue
        volumes = volume_provider(node) if volume_provider else None
        reading = compute_sentinel(series, instrument=node.instrument,
                                   venue=node.venue, computed_on=on,
                                   dollar_volumes=volumes)
        readings.append((node, verdict, reading))
        ledger.append(FabricEntry(
            entry_id=f"{tick}-sentinel-{node.instrument}@{node.venue}",
            event=FabricEvent.LOOK,
            recorded_on=on, occurred_at=on,
            patch_id=node.patch_id, stage="sentinel",
            cost_vector=dict(_ZERO_COST),
            findings=(f"bars={reading.bars_used} "
                      f"vol={reading.daily_vol} "
                      f"quality={'PASS' if reading.quality_passed else reading.quality_reasons} "
                      f"anomaly={reading.anomaly_flag}; cache read: data "
                      "fetch 0 measured; compute UNMETERED this phase "
                      "(envelope draft gap), not a measured zero")))

    if allocator is not None:
        # Stage 2: the allocator sees the tick's readings, writes its own
        # INDEX_VALUE / FOCUS_DECISION / SHADOW rows, and returns the patch
        # focus order the table build below obeys.
        ranked = allocator(readings, ledger)
        if ranked is not None:
            patch_rank = ranked

    rows = []
    for node, verdict, reading in readings:
        if verdict.bucket != APPROVED or not reading.quality_passed:
            continue  # Q5 fail-closed and P-R30 both end at the table's edge
        lane_entry = lane.get(node.patch_id)
        if lane_entry is not None and lane_entry.event is FabricEvent.PARK:
            continue
        pinned = lane_entry is not None and lane_entry.event is FabricEvent.PIN
        rows.append((node, verdict, reading, pinned,
                     lane_entry.reason if pinned else None))

    if patch_rank is None:
        rows.sort(key=lambda r: (not r[3], -(r[2].daily_vol or 0.0)))
    else:
        # The allocator's focus order governs across patches; volatility
        # only breaks ties inside one patch. Unfocused patches sort last.
        rows.sort(key=lambda r: (not r[3],
                                 patch_rank.get(r[0].patch_id, 10 ** 6),
                                 -(r[2].daily_vol or 0.0)))
    rows = rows[:top_n]
    n = len(rows)
    # P-R38 stamps — computed AFTER the sort and the top_n cut, so they
    # structurally cannot gate or rank anything (the spec's own clause;
    # the strip-stamps mutation test pins it). Universe context comes
    # from every quality-passed reading this tick.
    from adaptive_apex.prospecting.condition_stamps import stamps_for
    _vols = [r.daily_vol for _, _, r in readings
             if r.quality_passed and r.daily_vol is not None]
    _amihuds = [r.amihud_illiquidity for _, _, r in readings
                if r.amihud_illiquidity is not None]
    _rt_cost = {"crypto": 2 * 80.0 / 1e4, "equity": 2 * 5.51 / 1e4}
    ordering_note = (
        "a-priori vol ordering — the stage-2 index does not exist yet"
        if patch_rank is None else
        "allocator focus order across patches (attention index v1, grade E), "
        "vol tie-break within a patch")
    table_rows = tuple(
        TargetingRow(
            instrument=node.instrument, venue=node.venue,
            patch_id=node.patch_id, asset_class=node.asset_class,
            rank_basis=(f"L0 sentinel v1 rank {i + 1}/{n}: "
                        f"{'PINNED; ' if pinned else ''}daily vol "
                        f"{reading.daily_vol:.5f} over {reading.bars_used} "
                        f"bars; {ordering_note}"),
            screen_ref=(f"{verdict.bucket}:{verdict.basis} "
                        f"({verdict.screened_on})"),
            index_value=reading.daily_vol,
            pinned=pinned, pin_reason=pin_reason,
            recorded_on=on,
            bucket_id=(bucket_of or {}).get(node.instrument),
            bucket_weight=(bucket_weight or {}).get(node.instrument),
            stamps=stamps_for(
                reading, universe_vols=_vols, universe_amihuds=_amihuds,
                round_trip_cost=_rt_cost.get(node.asset_class, 0.032)))
        for i, (node, verdict, reading, pinned, pin_reason) in enumerate(rows))

    table = TargetingTable(generated_on=on, ledger_ref=str(ledger.path),
                           rows=table_rows, mode="shadow")
    save_table(table, table_path)
    return {
        "universe": len(snapshot.all_nodes),
        "buckets": {k: len(v) for k, v in sorted(buckets_seen.items())},
        "sentinel_readings": len(readings),
        "quality_failed": sum(1 for _, _, r in readings
                              if not r.quality_passed),
        "unfetched_p_r9": len(unfetched),
        "table_rows": len(table_rows),
        "table_mode": table.mode,
        #: The tick's raw material, for the allocator's evidence fold —
        #: in-memory hand-off, not a second store.
        "readings": readings,
    }
