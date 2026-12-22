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
   *(Dated note, 2026-12-11, F327 / CL-1409: "leave the table" read as
   "vanish" contradicted the spec's own manual_lane text, "shown on the
   targeting table". A parked patch's instruments still leave the ROWS;
   every PIN and PARK in force is shown in the table's `manual_lane`
   block with its reason and the count of instruments it held out.)*
5. Emit the targeting table, mode="shadow" (Q3: the sole-source contract
   needs the pre-registered comparison; this module cannot claim it).

RANKING, DECLARED (R1): stage 2's attention index does not exist yet. The
v1 order is pinned-first, then daily volatility descending — chosen a
priori as the crudest attention proxy, named on every row's rank_basis so
no reader mistakes it for the index.
*(F322 / CL-1403, 2026-12-11: with the allocator wired, the cut follows
`PatchOrder` — the focus, then every other patch by its attention index;
vol breaks ties inside a patch only, and `index_value` is the patch's
index, never the vol. The a-priori path above writes `index_value` None.)*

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
from adaptive_apex.prospecting.budget_governor import EnvelopeBreach
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEntry,
    FabricEvent,
    FabricLedger,
    LOOK_COST,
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
from adaptive_apex.series.fingerprint import fingerprint_rows, fingerprint_text


#: F323 / CL-1417: this process's code identity, read once (the code a
#: process runs cannot change under it — `live_root.release_id_here`'s rule).
_CODE_REF: dict = {}


def code_ref_here() -> dict:
    """Contract Q1 field 5, WHICH CODE WROTE THE ROW: `live_root.code_identity`
    of the root that holds this very module — a release's id and commit from
    its stamp, or a tree's HEAD. In a tree, edits not yet committed are not
    named here; `why` says so, and `run_identity` is where they are named."""
    if "v" not in _CODE_REF:
        from adaptive_apex.governance import live_root as _lr
        try:
            ident = _lr.code_identity(_lr.root_of(__file__))
        except Exception as exc:  # never blocks the tick: says why instead
            ident = {"kind": "tree", "release_id": None, "commit": None,
                     "why": f"code identity unreadable: "
                            f"{type(exc).__name__}: {exc}"[:200]}
        ref = {"kind": ident.get("kind"), "release_id": ident.get("release_id"),
               "commit": ident.get("commit")}
        if ident.get("why"):
            ref["why"] = ident["why"]
        elif ref["kind"] == "tree":
            ref["why"] = ("a working tree: HEAD is named; edits not yet "
                          "committed are not (run_identity names them)")
        _CODE_REF["v"] = ref
    return dict(_CODE_REF["v"])


def _cache_file(cache: Path, node: InstrumentNode) -> Path:
    symbol = str(node.catalogue.get("research_symbol") or node.instrument)
    safe = symbol.replace("/", "-").replace(".", "_")
    return cache / f"{safe}_daily.csv"


def _data_ref(series, source) -> dict:
    """Contract Q1 field 6, WHICH DATA THE ROW STOOD ON (F323 / CL-1417): the
    series exactly as the sentinel consumed it, fingerprinted the way a judged
    row is (`fingerprint_rows`, F29), and the provider's source file with the
    csv-text digest of the bytes it read — comparable with the cache
    sidecar's `content_digest`. A provider that names no file gets `file`
    None and a reason, never an empty identity."""
    src = dict(source) if source else {
        "file": None, "digest": None,
        "why": "the series provider names no source file"}
    return {"consumed": fingerprint_rows(series).compact(), "source": src}


class PatchOrder:
    """The patch order the table cut obeys, with each patch's index
    (F322 / CL-1403).

    THE GAP (R3, named): the allocator indexed every patch each tick and
    wrote each index to the ledger, but handed the cut a rank for the
    FOCUSED patches only. Every other patch tied at 10**6, so raw daily
    volatility decided which unfocused patches filled the rest of the table
    (2026-12-10: 73 of 120 rows the most volatile crypto, while forex
    0.2192 and spot metals 0.1142 out-indexed the crypto patches that took
    66 of them), and each row wrote its volatility as `index_value`.

    This carries the order across EVERY indexed patch (focus first, then
    by index) and the index itself, so the cut places a patch by the
    fabric's own measure of it, each row's `index_value` is that measure,
    and its `rank_basis` says which order placed it. What it does that the
    check does not require: creation's attention order
    (`creation_universe_sync`, ranked by the row's `index_value`) now reads
    the index the fabric computed instead of a volatility labelled as one.
    """

    __slots__ = ("ranks", "index_values", "focused")

    def __init__(self, ranks: Mapping[str, int],
                 index_values: Optional[Mapping[str, float]] = None,
                 focused: Sequence[str] = ()):
        self.ranks = dict(ranks)
        self.index_values = dict(index_values or {})
        self.focused = frozenset(focused)

    @classmethod
    def from_allocation(cls, result) -> "PatchOrder":
        """From a `focus_allocator.AllocationResult` (its `cut_order`)."""
        order = result.cut_order()
        return cls(ranks={p: i for i, p in enumerate(order)},
                   index_values=result.index_values, focused=result.focus)

    @property
    def focus_ranks(self) -> Mapping[str, int]:
        """The focused patches' ranks alone: the pre-screener's order."""
        return {p: r for p, r in self.ranks.items() if p in self.focused}

#: A series provider: node -> [(iso_date, close), ...] or None when no data
#: is available WITHOUT a costed act. The caller owns fetch decisions.
SeriesProvider = Callable[[InstrumentNode], Optional[Sequence[Tuple[str, float]]]]


def build_universe_v1(*, version: str, taken_on: str,
                      hand_universe: Optional[Mapping] = None
                      ) -> UniverseSnapshot:
    """Current vendor scope: §8 crypto (Groups A and B — B enters the graph
    and stalls at the gate, which is the ruled posture, not an exclusion)
    plus the certified-equity v1 table.

    ~~FX and commodities enter when their envelope slice is ruled~~ —
    ENTERED 2026-09-09 (addendum 228, operator ruling): when
    ``hand_universe`` (the operator's config/instrument_universe.yaml,
    threaded in by the runner — never read implicitly here, the H40
    lesson) carries ``commodities``/``forex`` classes, their instruments
    join the graph. The twenty were screened and ratified at addenda
    136-137; membership stays SINGLE-SOURCED in the hand file — this
    builder copies nothing, it reads what the runner hands it."""
    nodes = []
    seen_instruments = set()
    # Hand/discovered SINGLE EQUITIES beyond the certified table (the
    # catalogue-discovery lane, addendum 231): they enter the graph and
    # route through the equity screen; a discovered-aware screener
    # resolves their certified-index notes, else they stall PENDING.
    _table_syms = {row[0] for row in EQUITY_TABLE}
    for spec in (hand_universe or {}).get("equities_singles", []):
        sym = str(spec.get("symbol", ""))
        if not sym or sym in seen_instruments or sym in _table_syms:
            continue     # certified-table rows keep their own route below
        seen_instruments.add(sym)
        nodes.append(InstrumentNode(
            instrument=sym, venue="ibkr", asset_class="equity",
            market=str(spec.get("region", "US")),
            segment=str(spec.get("sector", "unclassified")),
            catalogue={"research_symbol": sym, "bar_sizes": ["1d"],
                       "source": "eodhd"}))
    for cls_key, asset_class in (("commodities", "commodity"),
                                 ("forex", "forex")):
        for spec in (hand_universe or {}).get(cls_key, []):
            sym = str(spec.get("symbol", ""))
            if not sym:
                continue
            if asset_class == "commodity":
                segment = ("physical-etf" if sym.endswith(".US")
                           else "spot-metals")
            else:
                segment = "majors"
            nodes.append(InstrumentNode(
                instrument=sym, venue="ibkr", asset_class=asset_class,
                market="global", segment=segment,
                catalogue={"research_symbol": sym, "bar_sizes": ["1d"],
                           "source": "eodhd"}))
    for asset in GROUP_A_SPOT_ROUTE + RATIFIED_EXTENSION_2026_08_30:
        nodes.append(InstrumentNode(
            instrument=f"{asset}-USD", venue="kraken", asset_class="crypto",
            market="global", segment="spot-route",
            catalogue={"research_symbol": f"{asset}-USD.CC",
                       "bar_sizes": ["1d", "1h", "15m"],
                       "source": "eodhd/binance-public"}))
    # 2026-09-04 governance amendment: the screening board's PASS
    # verdicts admit assets §8 does not name — the universe grows by
    # board verdict, operator review queued, never awaited. Group A and
    # the extension stay first; Group B's standing ruling is untouched.
    from adaptive_apex.compliance.crypto_category_screen import (
        CANDIDATES, CATEGORY_RULES)
    ratified = set(GROUP_A_SPOT_ROUTE + RATIFIED_EXTENSION_2026_08_30
                   + GROUP_B_RESEARCH_ONLY)
    # 2026-09-08 operator ruling (addendum 216): only FAIL is barred.
    # NEEDS_LOOKTHROUGH names enter the graph admitted-pending-lookthrough.
    # Addendum 217 (same day): the STABLE carve-out was overruled — the
    # operator ruled nothing may be left out of the universe on strategy
    # grounds; stables enter like every other lookthrough, and if their
    # cells never clear the gate, that is the gate's arithmetic speaking,
    # not an exclusion.
    for sym, cat, _rank in CANDIDATES:
        verdict = CATEGORY_RULES[cat][0]
        if sym in ratified or verdict == "FAIL":
            continue
        if verdict not in ("PASS", "NEEDS_LOOKTHROUGH"):
            continue
        segment = ("board-admitted" if verdict == "PASS"
                   else "lookthrough-admitted")
        # 2026-09-09 operator ruling (addendum 227): commodities enter
        # the fabric as their own patch. The permitted commodity
        # instruments are the AAOIFI No. 57 gold tokens (addendum 218);
        # they keep asset_class "crypto" — their SCREENING route is the
        # crypto category screen and must not silently change — and the
        # commodity nature lives in the segment, so the fabric's patch
        # machinery (ladder, coverage quota, focus) sees a commodities
        # corner: crypto/global/commodity-gold. Further commodity
        # admissions (silver tokens, allocated-metal ETCs) are new
        # screen acts, never a reclassification here.
        if cat == "GOLD_ALLOCATED":
            segment = "commodity-gold"
        nodes.append(InstrumentNode(
            instrument=f"{sym}-USD", venue="kraken", asset_class="crypto",
            market="global", segment=segment,
            catalogue={"research_symbol": f"{sym}-USD.CC",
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


def _cut_position(node, verdict, *, lane, kept, eligible, top_n, patch_rank):
    """Where an unfetched node's patch sits against the daily cut, and
    whether that makes it a PROPOSAL: returns (reason, is_proposal).
    F326 / CL-1406; contract Q9, ruled: "high value" means the patch would
    rank inside the daily table cut but for missing data; each proposal is
    costed and the spend is Hussain's call; below the cut the shortfall is
    recorded, not proposed.

    The node has no series, so its own volatility (the cut's tie-break
    inside a patch) is unknown: a node whose patch ties the last kept row's
    patch is AT the cut, and is proposed, because only the missing data
    could place it out."""
    cut = f"top {top_n}"
    if verdict.bucket != APPROVED:
        return (f"SHORTFALL RECORDED, not proposed (Q9): screening "
                f"{verdict.bucket}, so it cannot reach the table, below or "
                f"above the daily cut ({cut})", False)
    entry = lane.get(node.patch_id)
    if entry is not None and entry.event is FabricEvent.PARK:
        return ("SHORTFALL RECORDED, not proposed (Q9): its patch is PARKED, "
                f"so it is below the daily cut ({cut})", False)
    pinned = entry is not None and entry.event is FabricEvent.PIN
    proposal = ("PROPOSED (Q9): {}; the fetch is costed in cost_vector and "
                "the spend is Hussain's call")
    if pinned:
        return proposal.format(
            f"its patch is PINNED, so it ranks inside the daily cut ({cut})"
        ), True
    if eligible < top_n or not kept:
        return proposal.format(
            f"the table has room ({eligible} eligible rows, {cut}), so it "
            "ranks inside the daily cut but for missing data"), True
    if patch_rank is None:
        return proposal.format(
            f"at the daily cut ({cut}): with no allocator order the cut is "
            "by volatility, the missing data itself, so its place is "
            "UNDECIDABLE"), True
    last = kept[-1]
    last_key = (not last[3], patch_rank.get(last[0].patch_id, 10 ** 6))
    key = (True, patch_rank.get(node.patch_id, 10 ** 6))
    if key < last_key:
        return proposal.format(
            f"its patch ranks inside the daily cut ({cut}) but for missing "
            "data"), True
    if key == last_key:
        return proposal.format(
            f"its patch sits at the daily cut ({cut}), where its own "
            "volatility, the missing data, would place it inside or out"), True
    return (f"SHORTFALL RECORDED, not proposed (Q9): its patch ranks below "
            f"the daily cut ({cut})", False)


def cache_only_series_provider(cache_dir) -> SeriesProvider:
    """Reads `market_data`'s disposable cache and NOTHING else — no network,
    no fetch cost. Absence returns None; the tick routes it to P-R9."""
    cache = Path(cache_dir)
    import threading
    lock = threading.Lock()
    sources: dict = {}

    def provide(node: InstrumentNode):
        path = _cache_file(cache, node)
        if not path.exists():
            return None
        from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
        text = read_shared_text(path, encoding="utf-8")
        rows = list(csv.DictReader(text.splitlines()))
        # F323 / CL-1417: the source is the digest of the very text parsed,
        # so file and series are one pair by construction.
        with lock:
            sources[f"{node.instrument}@{node.venue}"] = {
                "file": str(path), "digest": fingerprint_text(text).digest,
                "basis": "csv-text digest of the bytes this tick read"}
        return [(r["date"], float(r["value"])) for r in rows]

    def source_of(node: InstrumentNode):
        with lock:
            return sources.get(f"{node.instrument}@{node.venue}")

    provide.source_of = source_of
    return provide


def governed_series_provider(cache_dir, *, governor, ledger, on,
                             tick_id=None, fetch_fn=None) -> SeriesProvider:
    """Cache first; on a miss, a GOVERNED fetch — envelope Q1 executed.

    Q1 was ruled 2026-09-02 (addendum 166) and ratified verbatim by the
    operator 2026-09-07: EODHD fetches meter against the 100,000
    calls-PER-DAY line; Binance-public klines are uncapped at zero cost.
    Metering is BY VENDOR, faithful to the ruling's own mechanism: daily
    bars — crypto included — route via EODHD (get_daily) and cost one
    call; only Binance kline paths are the zero-cost lane.

    PER-DAY SEMANTICS: the envelope line's own unit is
    eodhd_api_calls_per_day, so the fetch authorisation compares against
    TODAY's ledgered spend (entries occurred_at == on), not lifetime —
    the governor's lifetime spend_from_ledger stays untouched for the
    lines whose units are lifetime quantities.

    Every executed fetch is LEDGERED as a LOOK with stage
    "acquisition_fetch" carrying its true cost vector, so
    spend_from_ledger and the audit trail see it; a ceiling refusal is
    ledgered once per (instrument, day) rather than silently absorbed.
    ``fetch_fn`` is injectable for tests; production default is the data
    layer's get_daily."""
    cache_read = cache_only_series_provider(cache_dir)

    def _fetch(node: InstrumentNode):
        if fetch_fn is not None:
            return fetch_fn(node)
        from adaptive_apex.data_vendors.market_data import get_daily
        sym = str(node.catalogue.get("research_symbol") or node.instrument)
        # get_daily returns [(iso_date, close)] and writes the same
        # {safe}_daily.csv the cache-only provider reads — one format,
        # no translation (verified against market_data.py 2026-09-07).
        return get_daily({"symbol": sym}, fetched_on=on, refresh=False)

    import threading

    # Entry ids key by TICK, not date (2026-09-08: a second same-day
    # tick collided on the date-keyed ids — the ledger's own once-only
    # rule catching this provider's first convention miss).
    tick = tick_id or on

    # THREAD DISCIPLINE: run_tick calls providers from a worker pool, and
    # the parallel-tick contract is byte-identical ledgers across runs
    # (results commit in node order). So this provider NEVER appends from
    # a worker: fetch entries queue in `pending` under a lock, and
    # run_tick drains them serially in node order via drain_pending().
    lock = threading.Lock()
    pending: dict = {}
    spent_state = {"today": None}

    def _spend_today_base() -> float:
        total = 0.0
        for e in FabricLedger.read_all(ledger.path):
            if e.occurred_at == on and e.cost_vector:
                total += float(e.cost_vector.get("data_fetch_cost", 0.0))
        return total

    def fetch_cost(node: InstrumentNode) -> dict:
        '''What one governed fetch of `node` spends: one EODHD call
        (envelope Q1), compute UNMETERED (F326 / CL-1406). Also the cost an
        ACQUISITION_PROPOSAL for `node` carries.'''
        cost = dict(LOOK_COST)
        cost["data_fetch_cost"] = 1.0     # one EODHD call per daily fetch
        return cost

    def _queue(node, entry: FabricEntry) -> None:
        with lock:
            pending.setdefault(f"{node.instrument}@{node.venue}",
                               []).append(entry)

    def provide(node: InstrumentNode):
        series = cache_read(node)
        if series is not None:
            return series
        cost = fetch_cost(node)
        with lock:
            if spent_state["today"] is None:
                spent_state["today"] = _spend_today_base()
            spend_snapshot = spent_state["today"]
        try:
            ok, why = governor.authorise_look(
                cost_vector=cost,
                # Expected gain of an acquisition is UNMEASURED; 1.0 a
                # priori lets the fresh governor's zero dual prices pass
                # (the ceiling check is what binds here), and the reserve
                # re-prices it once finds data exists.
                expected_gain=1.0,
                spend_so_far={"data_fetch_cost": spend_snapshot})
        except EnvelopeBreach as exc:
            _queue(node, FabricEntry(
                entry_id=f"{tick}-acqfetch-refused-"
                         f"{node.instrument}@{node.venue}",
                event=FabricEvent.ACQUISITION_FETCH, recorded_on=on,
                occurred_at=on, patch_id=node.patch_id,
                cost_vector=dict(LOOK_COST),
                findings=(f"{node.instrument}: fetch REFUSED — "
                          f"{str(exc)[:200]}")))
            return None
        if not ok:
            return None
        try:
            series = _fetch(node)
        except Exception as exc:
            # F245 / CL-1425: the vendor charges a failed lookup (EODHD's
            # limits page, quoted in data_vendors/fetch_memory.py: "Failed
            # lookups are charged"), so a failed fetch costs its one call on
            # the per-day line. A failure that never reached the vendor is
            # counted too: an over-count makes the ceiling refuse earlier,
            # never later.
            with lock:
                spent_state["today"] += cost["data_fetch_cost"]
            _queue(node, FabricEntry(
                entry_id=f"{tick}-acqfetch-failed-"
                         f"{node.instrument}@{node.venue}",
                event=FabricEvent.ACQUISITION_FETCH, recorded_on=on,
                occurred_at=on, patch_id=node.patch_id,
                cost_vector=dict(cost),
                findings=(f"{node.instrument}: fetch FAILED "
                          f"({type(exc).__name__}: {str(exc)[:150]}) — "
                          "vendor error, not an envelope refusal; one call "
                          "charged (CL-1425)")))
            return None
        with lock:
            spent_state["today"] += cost["data_fetch_cost"]
            fetched_sources[f"{node.instrument}@{node.venue}"] = \
                _fetched_source(node)
        _queue(node, FabricEntry(
            entry_id=f"{tick}-acqfetch-{node.instrument}@{node.venue}",
            event=FabricEvent.ACQUISITION_FETCH, recorded_on=on,
            occurred_at=on, patch_id=node.patch_id,
            cost_vector=cost,
            findings=(f"{node.instrument}: fetched "
                      f"{len(series) if series else 0} daily bars under "
                      "envelope Q1 (ruled 2026-09-02, ratified "
                      "2026-09-07): EODHD metered per day, Binance-public "
                      "unmetered")))
        return series

    def drain_pending(node: InstrumentNode):
        with lock:
            return pending.pop(f"{node.instrument}@{node.venue}", [])

    # F323 / CL-1417: the source of a FETCHED series is the cache file the
    # data layer published it to, with the sidecar text served WITH that
    # series (market_data.served_sidecar, CL-359) — never a later re-read.
    # An injected fetch_fn (tests) publishes nothing, and says so.
    fetched_sources: dict = {}
    cache = Path(cache_dir)

    def _fetched_source(node: InstrumentNode) -> dict:
        path = _cache_file(cache, node)
        if fetch_fn is not None:
            return {"file": None, "digest": None,
                    "why": "an injected fetch published no cache file"}
        try:
            from adaptive_apex.data_vendors.market_data import served_sidecar
            from adaptive_apex.series.fingerprint import SIDECAR_DIGEST
            import json as _json
            served, text = served_sidecar(path)
            digest = (_json.loads(text).get(SIDECAR_DIGEST)
                      if served and text else None)
        except Exception as exc:
            return {"file": str(path), "digest": None,
                    "why": f"sidecar unreadable: {type(exc).__name__}"}
        out = {"file": str(path), "digest": digest,
               "basis": "the sidecar's content_digest served with the "
                        "fetched series (CL-359)"}
        if not digest:
            out["why"] = ("the data layer served no sidecar digest with "
                          "this fetch")
        return out

    def source_of(node: InstrumentNode):
        key = f"{node.instrument}@{node.venue}"
        with lock:
            if key in fetched_sources:
                return fetched_sources[key]
        return cache_read.source_of(node)

    provide.drain_pending = drain_pending
    provide.fetch_cost = fetch_cost
    provide.source_of = source_of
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
        from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
        rows = list(csv.DictReader(read_shared_text(path, encoding="utf-8").splitlines()))
        return [float(r["close"]) * float(r["volume"]) for r in rows]

    return provide


def manual_lane_state(ledger_path) -> Mapping[str, FabricEntry]:
    """The last PIN or PARK per patch governs (P-R29). Reads the ledger —
    the lane has no store of its own, deliberately: a second store of pin
    state beside the ledger would be R-002's shape. A LIFT (F327 / CL-1409,
    R-CL1409-1, PROVISIONAL) returns its patch to neutral: it leaves the lane."""
    state: dict = {}
    for e in FabricLedger.read_all(ledger_path):
        if not e.patch_id:
            continue
        if e.event in (FabricEvent.PIN, FabricEvent.PARK):
            state[e.patch_id] = e
        elif e.event is FabricEvent.LIFT:
            state.pop(e.patch_id, None)
    return state


def carried_mode(table_path) -> Tuple[str, Optional[str], str]:
    """(mode, cutover_ref, why) the next table carries from the one on disk
    (F336 / CL-1416, the O-B reader's writer side; built PROVISIONAL).

    The tick wrote `mode="shadow"` on every table, so a cutover written onto
    the table (the pre-registration: "the table's `mode` flips to
    `sole_source` with `cutover_ref` naming this file plus the comparison
    record's id") was overwritten on the next tick and never reached
    creation. A flip now persists until it is flipped back, which is also
    the rollback. Only a flip the constructor accepts is carried: a
    `sole_source` without a reference, or an unknown mode, is carried as
    shadow with the reason, never a crash of the tick."""
    import json as _json
    p = Path(table_path)
    if not p.exists():
        return "shadow", None, "no previous table: shadow"
    try:
        prev = _json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return "shadow", None, f"previous table unreadable ({type(exc).__name__}): shadow"
    if not isinstance(prev, dict):
        return "shadow", None, "previous table has no header: shadow"
    mode = prev.get("mode", "shadow")
    ref = str(prev.get("cutover_ref") or "").strip()
    if mode == "shadow":
        return "shadow", None, "carried"
    if mode == "sole_source" and ref:
        return "sole_source", ref, "carried"
    return "shadow", None, (f"REFUSED: previous mode {mode!r} with cutover_ref "
                            f"{ref!r} is not a valid cutover; carried as shadow")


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
             bucket_weight: Optional[Mapping[str, float]] = None,
             reference_prices: Optional[Mapping[str, float]] = None,
             code_ref: Optional[Mapping[str, object]] = None
             ) -> dict:
    """`tick_id` defaults to `on` — one tick per day is the cadence. A
    second same-day tick (a re-run after a mechanism fix) supplies its own
    id so its looks append rather than collide; the ledger keeps both,
    which is the append-only rule doing its job.

    `code_ref` (F323 / CL-1417) is contract Q1's field 5 for every row;
    None takes `code_ref_here()`, the code this process runs."""
    tick = tick_id or on
    code = dict(code_ref) if code_ref is not None else code_ref_here()
    # F323 / CL-1417: where this tick's appends begin, so field 7's pointers
    # are read from what THIS tick wrote, never rebuilt from an id
    # convention an earlier same-day tick also satisfies.
    import os as _os
    _ledger_start = (_os.path.getsize(ledger.path)
                     if Path(ledger.path).exists() else 0)
    lane = manual_lane_state(ledger.path)
    buckets_seen: dict = {}
    readings: list = []
    unfetched: list = []
    unfetched_nodes: list = []

    # PARALLEL COMPUTE, ORDERED COMMIT (operator directive 2026-09-04:
    # the fabric's tasks run simultaneously, not linearly). Screening
    # verdicts stay serial (the bucket store is one shared shelf and the
    # lookup order is ruled); the EXPENSIVE per-node work — cache reads
    # and sentinel statistics — fans out across a thread pool; then
    # results commit to the ledger in node order, so two runs of the
    # same tick produce byte-identical ledgers. Parallelism changes the
    # wall clock, never the record.
    routed = []
    for node in snapshot.all_nodes:
        verdict = gate.route(node.instrument, node.venue, node.asset_class,
                             on=on)
        buckets_seen.setdefault(verdict.bucket, []).append(node.node_id)
        if verdict.bucket in (APPROVED, PENDING):
            routed.append((node, verdict))

    from concurrent.futures import ThreadPoolExecutor

    # Identity-check reference: the venue's own prices, edge-fetched by
    # scripts/fetch_kraken_reference.py and THREADED IN by the runner
    # (addendum 226). Deliberately a parameter, never an implicit cwd
    # read — the first wiring read the file here and the live snapshot
    # leaked into planted test worlds, which is the H40 undeclared-read
    # class caught by this module's own tests the same hour. Absent ->
    # the sentinel's identity check is a named gap, never a verdict.
    _ref_prices = dict(reference_prices or {})
    data_refs: dict = {}   # one key per node, each written by one worker
    look_ids: dict = {}

    def _compute(pair):
        node, verdict = pair
        series = provider(node)
        if series is None:
            return (node, verdict, None, None)
        # F323 / CL-1417: field 6, fingerprinted on the worker (pure).
        _source_of = getattr(provider, "source_of", None)
        data_refs[f"{node.instrument}@{node.venue}"] = _data_ref(
            series, _source_of(node) if _source_of else None)
        volumes = volume_provider(node) if volume_provider else None
        reading = compute_sentinel(series, instrument=node.instrument,
                                   venue=node.venue, computed_on=on,
                                   dollar_volumes=volumes,
                                   reference_price=_ref_prices.get(
                                       node.instrument))
        return (node, verdict, series, reading)

    with ThreadPoolExecutor(max_workers=8) as pool:
        computed = list(pool.map(_compute, routed))

    for node, verdict, series, reading in computed:
        # Governed-fetch entries (queued thread-safe by the provider)
        # commit HERE, serially, in node order — the parallel-tick
        # contract's byte-identical-ledger rule.
        if hasattr(provider, "drain_pending"):
            for entry in provider.drain_pending(node):
                ledger.append(entry)
        if series is None:
            # F326 / CL-1406: the proposal is written AFTER the cut below,
            # so it can say whether its patch ranks inside the cut (Q9).
            unfetched.append(node.node_id)
            unfetched_nodes.append((node, verdict))
            continue
        readings.append((node, verdict, reading))
        look_ids[f"{node.instrument}@{node.venue}"] = \
            f"{tick}-sentinel-{node.instrument}@{node.venue}"
        ledger.append(FabricEntry(
            entry_id=f"{tick}-sentinel-{node.instrument}@{node.venue}",
            event=FabricEvent.LOOK,
            recorded_on=on, occurred_at=on,
            patch_id=node.patch_id, stage="sentinel",
            cost_vector=dict(LOOK_COST),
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
            if not isinstance(ranked, (PatchOrder, Mapping)):
                # F322 / CL-1426: an allocator skips by returning None; any
                # other non-order is a caller error, named here rather than
                # surfacing as an AttributeError inside the sort.
                raise TypeError(
                    f"allocator returned {type(ranked).__name__} "
                    f"({ranked!r}); return None to skip the allocation, or "
                    "a PatchOrder / patch-rank mapping")
            patch_rank = ranked

    # F323 / CL-1417: the allocator's INDEX_VALUE and FOCUS_DECISION ids per
    # patch, from the bytes this tick appended (the newest per patch wins).
    tick_index: dict = {}
    tick_focus: dict = {}
    import json as _json
    _tail = b""
    if Path(ledger.path).exists():   # a tick that appended nothing
        from adaptive_apex.runtime.durable_replace import open_shared  # CL-351
        with open_shared(str(ledger.path), binary=True) as _fh:
            _fh.seek(_ledger_start)
            _tail = _fh.read()
    # CL-544 / CL-672: a hard stop's NUL residue is split off by the one line
    # reader, and a line that still does not parse is skipped.
    from adaptive_apex.governance import jsonl_rows as _jsonl_rows
    for _line in _jsonl_rows.lines(_tail.decode("utf-8").splitlines(),
                                   str(ledger.path)):
        if not _line.strip():
            continue
        try:
            _e = _json.loads(_line)
        except ValueError:
            continue
        if _e.get("event") == FabricEvent.INDEX_VALUE.value:
            tick_index[_e.get("patch_id")] = _e.get("entry_id")
        elif _e.get("event") == FabricEvent.FOCUS_DECISION.value:
            tick_focus[_e.get("patch_id")] = _e.get("entry_id")

    def _ledger_record(node, pinned: bool) -> dict:
        """Contract Q1 field 7: the row's pointers into the fabric ledger,
        and `decision`, the record that placed it — the PIN that ranked it
        first, else the FOCUS_DECISION, else its patch's INDEX_VALUE, else
        the sentinel LOOK the a-priori vol order stood on."""
        lane_e = lane.get(node.patch_id)
        rec = {"ledger": str(ledger.path),
               "look": look_ids[f"{node.instrument}@{node.venue}"],
               "index": tick_index.get(node.patch_id),
               "focus": tick_focus.get(node.patch_id),
               "lane": lane_e.entry_id if pinned else None}
        rec["decision"] = (rec["lane"] or rec["focus"] or rec["index"]
                           or rec["look"])
        return rec

    # F322 / CL-1403: a PatchOrder carries every indexed patch's rank and
    # index; a bare mapping (the pre-F322 shape, or `patch_rank`) carries
    # ranks only, so its rows claim no index.
    if isinstance(patch_rank, PatchOrder):
        order, patch_rank = patch_rank, patch_rank.ranks
    elif patch_rank is not None:
        order = PatchOrder(ranks=patch_rank, focused=tuple(patch_rank))
    else:
        order = None

    rows = []
    held_out: dict = {}
    for node, verdict, reading in readings:
        if verdict.bucket != APPROVED or not reading.quality_passed:
            continue  # Q5 fail-closed and P-R30 both end at the table's edge
        lane_entry = lane.get(node.patch_id)
        if lane_entry is not None and lane_entry.event is FabricEvent.PARK:
            # Shown in the table's manual_lane block, never dropped silently.
            held_out[node.patch_id] = held_out.get(node.patch_id, 0) + 1
            continue
        pinned = lane_entry is not None and lane_entry.event is FabricEvent.PIN
        rows.append((node, verdict, reading, pinned,
                     lane_entry.reason if pinned else None))

    if patch_rank is None:
        rows.sort(key=lambda r: (not r[3], -(r[2].daily_vol or 0.0)))
    else:
        # The allocator's order governs across patches: the focus, then
        # every other indexed patch by its own index (F322 / CL-1403).
        # Volatility only breaks ties inside one patch. A patch with no
        # rank (no index this tick) sorts last.
        rows.sort(key=lambda r: (not r[3],
                                 patch_rank.get(r[0].patch_id, 10 ** 6),
                                 -(r[2].daily_vol or 0.0)))
    eligible = len(rows)
    rows = rows[:top_n]
    n = len(rows)
    # F326 / CL-1406: P-R9's proposals, costed and placed against the cut.
    _fetch_cost = getattr(provider, "fetch_cost", None)
    proposed = shortfall = 0
    for node, verdict in unfetched_nodes:
        where, is_proposal = _cut_position(
            node, verdict, lane=lane, kept=rows, eligible=eligible,
            top_n=top_n, patch_rank=patch_rank)
        if callable(_fetch_cost):
            cost = dict(_fetch_cost(node))
        else:
            cost = dict(LOOK_COST)
            cost["data_fetch_cost"] = None   # no costed fetch route here
        proposed += is_proposal
        shortfall += not is_proposal
        ledger.append(FabricEntry(
            entry_id=f"{tick}-acq-{node.instrument}@{node.venue}",
            event=FabricEvent.ACQUISITION_PROPOSAL,
            recorded_on=on, occurred_at=on,
            patch_id=node.patch_id,
            cost_vector=cost,
            findings=(f"{node.instrument}: no cached daily series and "
                      "no governed fetch succeeded this tick — see "
                      "the acquisition_fetch entries for the refusal "
                      "or failure (envelope Q1 ruled 2026-09-02, "
                      "ratified 2026-09-07). P-R9: reported, not "
                      "silently skipped. cost_vector is the fetch's own "
                      "cost (None = UNMETERED; F326 / CL-1406)."),
            reason=where))
    # P-R38 stamps — computed AFTER the sort and the top_n cut, so they
    # structurally cannot gate or rank anything (the spec's own clause;
    # the strip-stamps mutation test pins it). Universe context comes
    # from every quality-passed reading this tick.
    from adaptive_apex.prospecting.condition_stamps import stamps_for
    # F327 / CL-1410: P-R34's 5-day hysteresis reads the per-day raw-label
    # history beside the table; today's raw reads are appended after the
    # table is saved (timeframe_label_history.py).
    from adaptive_apex.prospecting import timeframe_label_history as _tlh
    _label_store = _tlh.store_beside(table_path)
    _label_hist, _label_bad = _tlh.load(_label_store)
    _vols = [r.daily_vol for _, _, r in readings
             if r.quality_passed and r.daily_vol is not None]
    _amihuds = [r.amihud_illiquidity for _, _, r in readings
                if r.amihud_illiquidity is not None]
    _rt_cost = {"crypto": 2 * 80.0 / 1e4, "equity": 2 * 5.51 / 1e4}
    def _ordering_note(patch_id: str) -> str:
        # F322 / CL-1403: each row names the order that placed it, never
        # one note for every row (R1: the stated basis is the applied one).
        if order is None:
            return "a-priori vol ordering — the stage-2 index does not exist yet"
        iv = order.index_values.get(patch_id)
        iv_txt = (f"attention index {iv:.4f} (v1, grade E)" if iv is not None
                  else "no attention index this tick")
        if patch_id in order.focused:
            return (f"focused patch, allocator focus rank "
                    f"{order.ranks[patch_id] + 1}; {iv_txt}; "
                    "vol tie-break within a patch")
        if patch_id in order.ranks and iv is not None:
            return (f"unfocused patch, placed by its {iv_txt}, after the "
                    "focus; vol tie-break within a patch")
        return (f"unfocused patch with {iv_txt}: placed after every ranked "
                "patch, by daily vol")

    table_rows = tuple(
        TargetingRow(
            instrument=node.instrument, venue=node.venue,
            patch_id=node.patch_id, asset_class=node.asset_class,
            rank_basis=(f"L0 sentinel v1 rank {i + 1}/{n}: "
                        f"{'PINNED; ' if pinned else ''}daily vol "
                        f"{reading.daily_vol:.5f} over {reading.bars_used} "
                        f"bars; {_ordering_note(node.patch_id)}"),
            screen_ref=(f"{verdict.bucket}:{verdict.basis} "
                        f"({verdict.screened_on})"),
            # F322 / CL-1403: the patch's attention index, or None where
            # none was computed — never the row's volatility, which
            # rank_basis already carries.
            index_value=(order.index_values.get(node.patch_id)
                         if order is not None else None),
            pinned=pinned, pin_reason=pin_reason,
            recorded_on=on,
            bucket_id=(bucket_of or {}).get(node.instrument),
            bucket_weight=(bucket_weight or {}).get(node.instrument),
            stamps=stamps_for(
                reading, universe_vols=_vols, universe_amihuds=_amihuds,
                round_trip_cost=_rt_cost.get(node.asset_class, 0.032),
                label_history=_label_hist.get(
                    (node.instrument, node.venue, "1d"), ())),
            # F323 / CL-1417: contract Q1's ruled fields 5 to 7.
            code_ref=code,
            data_ref=data_refs[f"{node.instrument}@{node.venue}"],
            ledger_record=_ledger_record(node, pinned))
        for i, (node, verdict, reading, pinned, pin_reason) in enumerate(rows))

    # F336 / CL-1416: a ruled cutover survives the tick (carried_mode).
    _mode, _cutover_ref, _mode_why = carried_mode(table_path)
    table = TargetingTable(
        generated_on=on, ledger_ref=str(ledger.path), rows=table_rows,
        mode=_mode, cutover_ref=_cutover_ref,
        manual_lane=tuple(
            {"patch_id": pid, "event": e.event.value, "reason": e.reason,
             "recorded_on": e.recorded_on, "entry_id": e.entry_id,
             # R-CL1409-1 (PROVISIONAL): on whose word the row stands, as
             # tools/manual_lane.py wrote it; None for a row written before.
             "authority": e.findings,
             "instruments_held_out": held_out.get(pid, 0)}
            for pid, e in sorted(lane.items())))
    save_table(table, table_path)
    _labels_recorded = _tlh.record(_label_store, day=on, rows=(
        (r.instrument, r.venue, "1d",
         r.stamps["timeframe_labels"]["1d"]["raw"],
         r.stamps["timeframe_labels"]["1d"]["basis"])
        for r in table_rows))
    # F336 / CL-1416 G3: the tick's membership, so a phase can be read by the
    # pre-registration's "rows at each tick" (cutover_comparison). Recorded,
    # never a stopped tick.
    try:
        from adaptive_apex.prospecting import cutover_comparison as _cc
        _members = _cc.record_membership(
            _cc.membership_store(table_path), on=on, mode=table.mode,
            cutover_ref=table.cutover_ref,
            rows=((r.instrument, r.venue) for r in table_rows))
    except Exception as exc:                                # noqa: BLE001
        _members = f"FAILED {type(exc).__name__}: {exc}"[:200]
    return {
        "table_membership_recorded": _members,
        "universe": len(snapshot.all_nodes),
        "buckets": {k: len(v) for k, v in sorted(buckets_seen.items())},
        "sentinel_readings": len(readings),
        "quality_failed": sum(1 for _, _, r in readings
                              if not r.quality_passed),
        "unfetched_p_r9": len(unfetched),
        "p_r9_proposed": proposed,
        "p_r9_shortfall_recorded": shortfall,
        "table_rows": len(table_rows),
        "table_mode": table.mode,
        "table_cutover_ref": table.cutover_ref,
        "table_mode_basis": _mode_why,
        #: F327 / CL-1410: raw 1d label reads appended this tick, and
        #: history lines that did not parse (counted, never dropped silently).
        "label_history_recorded": _labels_recorded,
        "label_history_unparsed": _label_bad,
        #: The tick's raw material, for the allocator's evidence fold —
        #: in-memory hand-off, not a second store.
        "readings": readings,
    }
