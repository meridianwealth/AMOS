"""RUNNER — one prospecting measurement-lane tick, cache-only.

Invokes the fabric's stage-1 machinery end to end: builds the v1 universe
(§8 crypto groups + certified-equity table), routes every node through the
screen-on-touch gate (bucket store persists across ticks), computes L0
sentinel statistics from the DISPOSABLE CACHE ONLY (no network, no fetch
cost — absent series become P-R9 acquisition proposals), writes every look
to the fabric ledger at decision time, folds Hussain's pins/parks, and
emits the SHADOW-mode targeting table (Q3: the sole-source contract needs
the pre-registered comparison in data/prospecting/cutover_preregistration.md).

    python scripts/run_prospecting.py --as-of 2026-09-01 [--top-n 25]

`--as-of` is required and threads through everything — this runner reads no
clock. Outputs under data/prospecting/: fabric_ledger.jsonl (append-only),
screen_buckets.json, universe_u-<date>.json, targeting_table.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.prospecting.emission import (  # noqa: E402
    build_universe_v1,
    cache_only_dollar_volume_provider,
    cache_only_series_provider,
    run_tick,
)
from adaptive_apex.prospecting.fabric_ledger import FabricLedger  # noqa: E402
from adaptive_apex.prospecting.screening_gate import (  # noqa: E402
    ScreeningBuckets,
    ScreenOnTouchGate,
    crypto_screener_v1,
    equity_screener_v1,
)
from adaptive_apex.prospecting.universe_graph import save as save_universe  # noqa: E402

OUT = REPO / "data" / "prospecting"


def _bucket_handover() -> dict:
    """The current P-R33 cut, stamped onto every table row so the creation
    loop can pool by bucket OR take singles — both grains, one table.
    No cut on disk = no bucket fields, declared by absence."""
    path = OUT / "bucket_cut_v1.json"
    if not path.exists():
        return {}
    from adaptive_apex.prospecting.bucket_admission import load as load_cut
    cut = load_cut(path)
    return {"bucket_of": dict(cut.bucket_of),
            "bucket_weight": dict(cut.membership_weight)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--as-of", required=True,
                    help="ISO date of this tick; no clock is read")
    ap.add_argument("--top-n", type=int, default=25)
    ap.add_argument("--tick", default=None,
                    help="tick id for the ledger entry namespace; defaults "
                         "to --as-of. Supply a distinct id only for a "
                         "legitimate second same-day tick (e.g. a re-run "
                         "after a mechanism fix)")
    ap.add_argument("--allocate", action="store_true",
                    help="run the stage-2 focus allocator over this tick: "
                         "indices and focus decisions land in the fabric "
                         "ledger, the frontier is saved, and the table "
                         "ranks by focus order instead of raw volatility")
    ap.add_argument("--top-k", type=int, default=8,
                    help="focused patches when --allocate is set (a priori "
                         "default, declared in the focus basis)")
    ap.add_argument("--pass-valid-until", default=None,
                    help="validity window end for PASS verdicts; defaults to "
                         "the next quarterly rebalance boundary after --as-of")
    args = ap.parse_args()
    on = args.as_of

    if args.pass_valid_until:
        valid_until = args.pass_valid_until
    else:
        year, month = int(on[:4]), int(on[5:7])
        qend = {1: "03-31", 2: "03-31", 3: "03-31", 4: "06-30", 5: "06-30",
                6: "06-30", 7: "09-30", 8: "09-30", 9: "09-30"}
        valid_until = (f"{year}-{qend[month]}" if month <= 9
                       else f"{year}-12-31")

    buckets_path = OUT / "screen_buckets.json"
    buckets = (ScreeningBuckets.load(buckets_path) if buckets_path.exists()
               else ScreeningBuckets())
    gate = ScreenOnTouchGate(buckets, {
        "equity": equity_screener_v1(pass_valid_until=valid_until),
        "crypto": crypto_screener_v1(pass_valid_until=valid_until),
    })

    snapshot = build_universe_v1(version=f"u-{on}", taken_on=on)
    save_universe(snapshot, OUT / f"universe_u-{on}.json")

    allocator = None
    focus_ranks: dict = {}
    if args.allocate:
        from adaptive_apex.prospecting.attention_index import PatchEvidence
        from adaptive_apex.prospecting.budget_governor import (
            BudgetGovernor, Envelope)
        from adaptive_apex.prospecting.focus_allocator import (
            allocate_attention)
        from adaptive_apex.prospecting.frontier import save as save_frontier

        def allocator(readings, ledger):
            # Evidence fold, L0 grade: a "find" is a quality-passed anomaly
            # flag; spend is normalised to one unit per look (chosen a
            # priori — compute is unmetered this phase and the declared
            # normalisation beats a false zero). Grade E, stated here and
            # in every index basis. Stage 8: crowding measured by the
            # comomentum proxy where a patch has the members for it, and
            # capacity from the OHLCV cache's dollar volumes — both None
            # (declared) where unmeasured.
            import math as _math
            per_patch: dict = {}
            patch_members: dict = {}
            patch_capacity: dict = {}
            provider = cache_only_series_provider(REPO / "data" / "cache")
            market_sums: dict = {}
            for node, _verdict, reading in readings:
                looks, finds = per_patch.get(node.patch_id, (0, 0))
                per_patch[node.patch_id] = (
                    looks + 1,
                    finds + (1 if (reading.quality_passed
                                   and reading.anomaly_flag) else 0))
                series = provider(node)
                if series and len(series) > 251:
                    rets = {series[i][0]:
                            _math.log(series[i][1] / series[i - 1][1])
                            for i in range(len(series) - 250, len(series))
                            if series[i - 1][1] > 0 and series[i][1] > 0}
                    patch_members.setdefault(node.patch_id, {})[
                        node.instrument] = rets
                    for d, r in rets.items():
                        s, c = market_sums.get(d, (0.0, 0))
                        market_sums[d] = (s + r, c + 1)
                if reading.median_dollar_volume:
                    # capacity_i = min(1, 1% of ADV / £1,000 envelope);
                    # USD~GBP 1:1 a priori, conservative direction.
                    patch_capacity.setdefault(node.patch_id, []).append(
                        min(1.0, 0.01 * reading.median_dollar_volume / 1000.0))
            # Crowding stays UNMEASURED in the index: tick 2026-09-02d
            # showed the sector-comovement artifact (crowding.py's
            # limitation note) — semantic patches comove by construction,
            # which is not arbitrage crowding. patch_crowding remains for
            # the router's holdings-level call at stage 4.
            del market_sums, patch_members
            capacity_of = {
                p: sorted(vals)[len(vals) // 2]
                for p, vals in patch_capacity.items()}
            from adaptive_apex.prospecting.cold_start import seeded
            evidence = seeded([
                PatchEvidence(patch_id=p, looks=looks, finds=float(finds),
                              spend=float(looks), trials_in_cluster=0,
                              capacity=capacity_of.get(p))
                for p, (looks, finds) in sorted(per_patch.items())])
            gov = BudgetGovernor(Envelope.load(OUT / "envelope_phase1.json"))
            spend = BudgetGovernor.spend_from_ledger(ledger.path)
            tick = args.tick or on
            result = allocate_attention(
                evidence=evidence, governor=gov, spend_so_far=spend,
                ledger=ledger, on=on, tick_id=tick, top_k=args.top_k,
                rotation_seed=sum(ord(c) for c in tick))
            save_frontier(result.frontier, OUT / "frontier.json")
            print("focus:", list(result.focus))
            if result.promoted:
                print(f"shadow promotion: {result.promoted} displaced "
                      f"{result.displaced}")
            ranks = {p: i for i, p in enumerate(result.focus)}
            focus_ranks.update(ranks)
            return ranks

    summary = run_tick(
        snapshot=snapshot,
        gate=gate,
        ledger=FabricLedger(OUT / "fabric_ledger.jsonl"),
        provider=cache_only_series_provider(REPO / "data" / "cache"),
        on=on,
        table_path=OUT / "targeting_table.json",
        top_n=args.top_n,
        tick_id=args.tick,
        allocator=allocator,
        volume_provider=cache_only_dollar_volume_provider(
            REPO / "data" / "cache"),
        **_bucket_handover(),
    )
    # P-R36: the background pre-screener runs LAST — after every look is
    # funded — on the same gate, ledger and bucket store. Patch order comes
    # from this tick's focus ranks where the allocator ran.
    from adaptive_apex.prospecting.budget_governor import (
        BudgetGovernor as _Gov, Envelope as _Env)
    from adaptive_apex.prospecting.pre_screener import pre_screen_tick
    _ledger = FabricLedger(OUT / "fabric_ledger.jsonl")
    _gov = _Gov(_Env.load(OUT / "envelope_phase1.json"))
    prescreen = pre_screen_tick(
        snapshot=snapshot, gate=gate, governor=_gov,
        spend_so_far=_Gov.spend_from_ledger(_ledger.path),
        ledger=_ledger, on=on, tick_id=(args.tick or on),
        patch_rank=focus_ranks)
    buckets.save(buckets_path)

    summary.pop("readings", None)  # in-memory hand-off, not for the report
    summary["prescreen"] = prescreen
    print(json.dumps(summary, indent=2))
    print(f"table -> {OUT / 'targeting_table.json'} (mode: {summary['table_mode']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
