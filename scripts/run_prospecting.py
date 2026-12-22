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


def measure_table_k(pool_path, state_path, on: str) -> int:
    """The boundary-ruled dynamic table size (addendum 233).

    DECLARED CROSS-LOOP READ (H40): the Look side reads the Make side's
    trial pool to measure CONSUMPTION — distinct instruments per day,
    last 7 recorded days — because the table is the buffer between them
    and a buffer is sized by its consumer (Little's law; tablesim revs
    1-2). k = clamp(round(1.15 * p75), 20, 120); recomputed only when
    the ISO week changes (boundary cadence, H16), held and persisted
    with its basis between boundaries. Unreadable pool -> the ruled
    static 40 (addendum 232), stated in the persisted basis.
    """
    import datetime as _dt
    import json as _json
    week = "%d-W%02d" % _dt.date.fromisoformat(on).isocalendar()[:2]
    if state_path.exists():
        try:
            st = _json.loads(state_path.read_text(encoding="utf-8"))
            if st.get("week") == week:
                return int(st["k"])
        except (OSError, ValueError, KeyError):
            pass
    per_day = {}
    k, basis = 40, "fallback: consumption ledger unreadable -> ruled static 40"
    try:
        from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
        with open(pool_path, encoding="utf-8") as fh:
            _reg = _jr.rows_from_lines(
                (line for line in fh if '"REGISTERED"' in line), str(pool_path))
        for r in _reg:
            day = str(r.get("date", ""))[:10]
            ibs = str(r.get("instrument_bar_size") or "")
            inst = ibs.split(".", 1)[0].split(" ", 1)[0]
            if day and inst:
                per_day.setdefault(day, set()).add(inst)
        window = [len(v) for d, v in sorted(per_day.items())[-7:]]
        if window:
            p75 = sorted(window)[min(len(window) - 1,
                                     (3 * len(window)) // 4)]
            k = max(20, min(120, round(1.15 * p75)))
            basis = (f"p75 of last {len(window)} recorded days' distinct "
                     f"instruments {sorted(window)} -> {p75}; x1.15, "
                     "clamp [20,120] (tablesim rev 2)")
    except OSError:
        pass
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(state_path, _json.dumps(
        {"week": week, "k": k, "ruled_on": on, "basis": basis},
        indent=1), encoding="utf-8")
    return k


def _load_reference_prices() -> dict:
    """The venue reference snapshot (edge-fetched by
    scripts/fetch_kraken_reference.py), loaded at the RUNNER's edge and
    threaded into run_tick — emission never reads files implicitly
    (addendum 226; the H40 undeclared-read lesson). Absent -> {} and the
    identity check is a named gap."""
    import json as _json
    p = REPO / "data" / "cache" / "kraken_reference_prices.json"
    if not p.exists():
        return {}
    try:
        from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
        return dict(_json.loads(
            read_shared_text(p, encoding="utf-8")).get("prices") or {})
    except (OSError, ValueError):
        return {}


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--as-of", required=True,
                    help="ISO date of this tick; no clock is read")
    # Table size: DYNAMIC AT BOUNDARY CADENCE (addendum 233; tablesim
    # rev 2, pre-registered rule: dynamic adopted iff no stationary loss
    # and >=2pt non-stationary gain — measured +2.1 stationary, +6.0
    # speedup, +7.8 trend; boundary within 1pt of daily everywhere, so
    # the H16-lawful cadence wins). k = clamp(1.15 * p75(last 7 days'
    # measured creation consumption), 20, 120), re-ruled once per ISO
    # week, held between boundaries, persisted with its basis. Explicit
    # --top-n overrides (operator hand). Fallback when the consumption
    # ledger is unreadable: the rev-1 ruled static 40 (addendum 232).
    ap.add_argument("--top-n", type=int, default=None)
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
    ap.add_argument("--index-terms", choices=("fh300", "shipped"),
                    default="fh300",
                    help="F208 / CL-729 PROVISIONAL: fh300 (judged-pass "
                         "yield, depletion 300) or shipped (rung-1 yield, "
                         "depletion 24 a priori)")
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
    # Hand-ruled classes (addendum 228) + catalogue DISCOVERY (addendum
    # 231): the operator's file is the senior membership source; the
    # machine-discovered file merges UNDER it (hand wins collisions).
    # Discovery itself runs here, at the runner's edge, from snapshots —
    # a pure pass, then the tick proceeds on the merged view.
    import yaml as _yaml
    _hand = _yaml.safe_load((REPO / "config" / "instrument_universe.yaml"
                             ).read_text(encoding="utf-8")) or {}
    from adaptive_apex.compliance.equity_screen import TABLE as _ETABLE
    from adaptive_apex.prospecting.catalogue_discovery import (
        DISCOVERED_BASENAME, discover, write_discovered)
    from adaptive_apex.prospecting.creation_universe_sync import (
        merge_universes as _merge)
    _discovered, _disc_report = discover(
        _hand, root=str(REPO),
        equity_table_symbols={row[0] for row in _ETABLE})
    from adaptive_apex.prospecting import universe_files as _UF
    _disc_path = _UF.machine_path(_UF.DISCOVERED, REPO)   # R-CL244-5: under data/, never config/
    write_discovered(_discovered, str(_disc_path), on=on)
    _merged = _merge(_hand, _discovered)
    if _disc_report.get("gaps"):
        print("discovery gaps:", "; ".join(_disc_report["gaps"]))
    print("discovery:",
          {k: len(v) for k, v in _discovered.items() if v} or "none new")
    # F133 / CL-527, CL-528: a symbol discovery now REFUSES (a cash row of
    # a holdings file, a self-pair, a spelling the venue does not list as an
    # equity) loses the approval an earlier pass gave it, so the synced
    # universe drops it this tick instead of when the approval expires. A
    # hand-file or equity-table approval rests on a ruling and is untouched.
    from adaptive_apex.prospecting.catalogue_discovery import (
        withdraw_refused as _withdraw)
    _withdrawn = _withdraw(
        buckets, _disc_report, on=on, valid_until=valid_until,
        protected={str(s.get("symbol")) for v in _hand.values()
                   for s in (v or []) if isinstance(s, dict)}
        | {row[0] for row in _ETABLE})
    _refused_n = (len(_disc_report.get("equities_refused") or [])
                  + len(_disc_report.get("forex_refused") or []))
    if _refused_n or _withdrawn:
        print(f"discovery refused {_refused_n}; approvals withdrawn: "
              f"{', '.join(_withdrawn) or 'none'}")

    _notes = {str(s.get("symbol")): str(s.get("screening", ""))
              for cls in ("commodities", "forex", "equities_singles")
              for s in _merged.get(cls, [])}
    from adaptive_apex.prospecting.screening_gate import (
        discovered_aware, rebase_misattributed, universe_screener)
    # F156 / CL-652: commodities and forex are screened from the TWO files,
    # not their merge, so a discovered approval names discovery (231 under
    # 229) and only what addenda 136-137 named reads as ratified; the
    # standing approvals that said otherwise are corrected in place, with
    # no bucket, screening date or window moved.
    _ruled = universe_screener(_hand, _discovered,
                               pass_valid_until=valid_until)
    _rebased = rebase_misattributed(buckets, _ruled, on=on)
    if _rebased:
        print(f"screening basis corrected (CL-652): {len(_rebased)} "
              "approvals no ruling named had read as ratified")
    gate = ScreenOnTouchGate(buckets, {
        "equity": discovered_aware(
            equity_screener_v1(pass_valid_until=valid_until), _notes,
            pass_valid_until=valid_until),
        "crypto": crypto_screener_v1(pass_valid_until=valid_until,
                                     review_queue_path=REPO / "data" /
                                     "compliance" / "review_queue.jsonl"),
        "commodity": _ruled,
        "forex": _ruled,
    })

    snapshot = build_universe_v1(version=f"u-{on}", taken_on=on,
                                 hand_universe=_merged)
    # F314 / CL-1367: the dated record is written through the departure
    # derivation (statuses from each venue's cached listing, delisted nodes
    # retained, departures carried). `snapshot` stays the BUILT one for every
    # reading below, so nothing the loop looks at moves.
    from adaptive_apex.prospecting.departures import write_snapshot
    write_snapshot(snapshot, out_dir=OUT, cache_dir=REPO / "data" / "cache")

    allocator = None
    focus_ranks: dict = {}
    # F327 / CL-1408: the allocation's tier grid, kept for the learner
    # report's one row per phase (it was computed and discarded).
    alloc_out: dict = {}
    if args.allocate:
        from adaptive_apex.prospecting.attention_index import PatchEvidence
        from adaptive_apex.prospecting.budget_governor import (
            BudgetGovernor, Envelope)
        from adaptive_apex.prospecting.focus_allocator import (
            allocate_attention, tick_ordinal)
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
            patch_series: dict = {}
            provider = cache_only_series_provider(REPO / "data" / "cache")
            market_sums: dict = {}
            for node, _verdict, reading in readings:
                looks, finds = per_patch.get(node.patch_id, (0, 0))
                per_patch[node.patch_id] = (
                    looks + 1,
                    finds + (1 if (reading.quality_passed
                                   and reading.anomaly_flag) else 0))
                series = provider(node)
                # F321 / CL-1433: the FULL cached history per member, for the
                # patch basket C-O10's downside correlation is measured on.
                if series and len(series) > 1:
                    patch_series.setdefault(node.patch_id, {})[
                        node.instrument] = series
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
            # Crowding: the raw v1 proxy was withdrawn at tick 2026-09-02d
            # (sector comovement). Its ratified v2 replacement is measured
            # once per phase below (F341 / CL-1436), not from these returns.
            del market_sums, patch_members
            capacity_of = {
                p: sorted(vals)[len(vals) // 2]
                for p, vals in patch_capacity.items()}
            # THE PROXY LADDER'S EARLY RUNGS (P-R1), wired 2026-09-04
            # after the operator caught their absence: the creation
            # loop's screen-station outcomes flow into patch evidence —
            # presence HITS are "edge concentration found" (rung 1) and
            # every attempt is spend, so a patch whose instruments keep
            # failing screens sees its yield FALL; and the patch's own
            # KC4 attempts feed P-R24's depletion, so heavily-mined
            # patches drain instead of coasting on their seed. Presence
            # counts are structural (P-R35-clean: gate outcomes and
            # survival counts, never returns).
            import json as _json
            inst_patch = {n.instrument: n.patch_id
                          for n in snapshot.all_nodes}
            research_to_inst = {
                str(n.catalogue.get("research_symbol") or n.instrument):
                n.instrument for n in snapshot.all_nodes}
            patch_att: dict = {}
            patch_hits: dict = {}
            # F183 / CL-718: the judged passes comparator d decides on, from
            # the same recut rows. A patch absent here (no store, or no recut
            # row) carries passes None: UNMEASURED, never zero.
            patch_pass: dict = {}
            _presence_rows: list = []
            try:
                pr = _json.loads((OUT / "presence_records.json"
                                  ).read_text(encoding="utf-8"))
                _presence_rows = pr.get("records", [])
                from adaptive_apex.prospecting.presence import patch_pass_counts
                patch_pass = patch_pass_counts(
                    pr.get("records", []),
                    lambda i: inst_patch.get(research_to_inst.get(i)))
                for r in pr.get("records", []):
                    if r.get("tier") != "recut":
                        continue
                    inst = research_to_inst.get(r["instrument"])
                    patch = inst_patch.get(inst)
                    if patch is None:
                        continue
                    patch_att[patch] = patch_att.get(patch, 0) \
                        + r["n_attempts"]
                    patch_hits[patch] = patch_hits.get(patch, 0) \
                        + r["n_hits"]
            except FileNotFoundError:
                pass  # first phase before any seeding: declared by absence
            # F321 / CL-1402 (PROVISIONAL R-CL1402-1): each patch's long-leg
            # share, pooled from its present screens' legs in the KC4 pool
            # (C-O8, ruled: a short-leg-only effect scores EXACTLY zero). A
            # patch with no legs on record stays None: the index keeps its
            # prior and its basis says C-O8 is unenforced there.
            from adaptive_apex.prospecting.long_leg import (patch_long_leg,
                                                            read_pool)
            _legs = patch_long_leg(
                read_pool(REPO / "data" / "trials" / "kc4_pool.jsonl"),
                lambda i: inst_patch.get(research_to_inst.get(i)))
            _measured = sum(1 for v in _legs.values() if v.share is not None)
            print(f"long-leg share: {_measured} of {len(_legs)} screened "
                  f"patch(es) measured; "
                  f"{sum(1 for v in _legs.values() if v.share == 0.0)} "
                  "exactly zero (C-O8)")
            # F321 / CL-1433 (PROVISIONAL R-CL1433-1): C-O10, each patch's
            # 1 - downside correlation of its equal-weight basket to the held
            # book (g4's estimator and book; the slot score's D), None where
            # g4 reads unmeasured; C-O9, the creation-half latency measured and
            # the factor left on its prior (edge half-life unmeasured).
            from adaptive_apex.prospecting.diversification import (
                basket_returns, patch_diversification)
            from adaptive_apex.prospecting.life_remaining import (
                creation_latency, forward_fold, life_basis)
            from adaptive_apex.research.held_book import load_held_book
            _book, _ = load_held_book(REPO)
            # Each patch basket is built once: C-O10 above and the taxonomy
            # below read the same series (basket_returns({}) is {}, as before).
            _baskets = {p: basket_returns(m) for p, m in patch_series.items()}
            # F327 / CL-1407 (PROVISIONAL R-CL1407-1): the L0 work each patch
            # cost this tick, in bars read (C-D4's deterministic unit).
            _l0_work = {p: sum(len(s) for s in m.values())
                        for p, m in patch_series.items()}
            _div = {p: patch_diversification(
                        p, _baskets.get(p, {}),
                        held_book=_book)
                    for p in sorted(per_patch)}
            # F341 / CL-1436 (PROVISIONAL R-CL1436-1, research/R-CL1436-1-
            # crowding-measure.md): crowding v2 (C-O13) measured ONCE per phase
            # on each family's selected instruments (a present recut record),
            # ranked against its own prior boundaries, folded per patch and
            # recorded; every tick of the phase reads that frozen record. The
            # term is HELD OFF (crowding.APPLY_TO_INDEX, the gate's RED branch)
            # until R-CL1436-1 is ruled, so the index is unchanged today.
            # (Dated note, 2026-12-22, F348 / CL-1465: R-CL1436-1 RULED yes,
            # ledger addendum 1834; APPLY_TO_INDEX is True, so each phase
            # recorded from now on is applied to the index.)
            from adaptive_apex.prospecting import crowding as _cr
            from adaptive_apex.prospecting.phase_calendar import (
                phase_of as _phase_of)
            _cphase = _phase_of(on)
            _cpath = OUT / "crowding_boundaries.jsonl"
            if not any(r.get("phase") == _cphase
                       for r in _cr.boundary_rows(_cpath)):
                _cwk = {i: _cr.weekly_returns(s)
                        for _m in patch_series.values() for i, s in _m.items()}
                _csel: dict = {}
                for r in _presence_rows:
                    inst = research_to_inst.get(r.get("instrument"))
                    if (r.get("tier") == "recut" and r.get("present")
                            and inst in _cwk):
                        _csel.setdefault((inst_patch[inst], r["family"]),
                                         []).append(inst)
                _chyg = _cr.hygiene_filter(
                    sorted(_cwk),
                    last_price={i: s[-1][1] for _m in patch_series.values()
                                for i, s in _m.items()},
                    median_dollar_volume={
                        n.instrument: rd.median_dollar_volume
                        for n, _v, rd in readings})
                _cr.record_boundary(_cpath, _cr.boundary_record(
                    phase=_cphase, on=on, weekly=_cwk, patch_of=inst_patch,
                    class_of={n.instrument: n.asset_class
                              for n in snapshot.all_nodes},
                    selected=_csel, eligible=_chyg.eligible))
            _crowd, _cbasis = _cr.phase_crowding(_cpath, _cphase)
            print(f"crowding: {_cbasis}; "
                  f"{sum(1 for v in _crowd.values() if v is not None)} of "
                  f"{len(_crowd)} patch(es) applied (C-O13)")
            del patch_series
            # F327 / CL-1409 part 1: P-R20's dual versioned taxonomy, cut on
            # the same baskets and recorded as a version only when it drifts
            # (taxonomy.record_version). The linkage is the module's own
            # (a priori 0.85, unchanged); the strongest measured link is
            # recorded beside it, so a cut that groups nothing says so.
            # Nothing decides on the history yet (CL-1408's question).
            from adaptive_apex.prospecting import taxonomy as _tx
            from adaptive_apex.research.tail_correlation import (
                TailCorrelationMisuse)
            _tx_in = {p: b for p, b in _baskets.items() if b}
            try:
                _cut = _tx.cut_return_taxonomy(_tx_in, version=f"tx-{on}",
                                               taken_on=on)
                _row = _tx.record_version(
                    _cut, OUT / "taxonomy_history.jsonl",
                    strongest=_tx.strongest_link(_tx_in))
            except (_tx.TaxonomyMisuse, TailCorrelationMisuse) as _exc:
                print(f"taxonomy: not cut ({type(_exc).__name__}: {_exc})")
            else:
                print(f"taxonomy: {_tx.effective_patch_count(_cut)} bloc(s) "
                      f"over {len(_cut.cluster_of)} patch(es) at linkage "
                      f"{_cut.linkage}; "
                      + (f"version {_row['version']} recorded "
                         f"(strongest link {_row['strongest_link']}; "
                         f"moved {len(_row['drift']['moved'])})"
                         if _row else "unchanged, no version recorded"))
            del _tx_in  # _baskets stays for the ladder's L1 scans (CL-1407)
            # CL-395 (F74): tester rows through the void list; a voided
            # strategy never passed, so it is no latency sample.
            from adaptive_apex.testing import forward_registry as _FR
            _registry = _FR.read(REPO).live
            _lat = creation_latency(
                read_pool(REPO / "data" / "trials" / "kc4_pool.jsonl"),
                _registry, lambda i: inst_patch.get(research_to_inst.get(i)))
            # F321 / CL-1440 (PROVISIONAL R-CL1440-1): the forward edge-life
            # fold, read once per tick and REPORTED in each patch's C-O9
            # basis; never applied as the factor (life_remaining.NOT_APPLIED).
            _fwd, _fwd_why = forward_fold(REPO)
            print("edge life: " + (_fwd.text() if _fwd is not None
                                   else f"forward fold unread ({_fwd_why})"))
            print(f"diversification: "
                  f"{sum(1 for v in _div.values() if v.value is not None)} of "
                  f"{len(_div)} patch(es) measured against a held book of "
                  f"{len(_book)} (C-O10)")
            # F338 / CL-1427: the seed is DECLARED in every patch's index
            # basis (seeded, deliberately not, or a class outside the
            # vocabulary), so the ledger rows that follow carry it.
            from adaptive_apex.prospecting.cold_start import (
                seed_coverage, seeded_and_declared)
            _cov = seed_coverage(sorted(per_patch))
            print(f"cold start: seeded {dict(_cov['seeded'])}; deliberately "
                  f"unseeded {list(_cov['unseeded'])}; outside the class "
                  f"vocabulary {list(_cov['unknown'])}")
            evidence = seeded_and_declared([
                PatchEvidence(
                    patch_id=p,
                    looks=looks + patch_att.get(p, 0),
                    finds=float(finds + patch_hits.get(p, 0)),
                    spend=float(looks + patch_att.get(p, 0)),
                    trials_in_cluster=patch_att.get(p, 0),
                    capacity=capacity_of.get(p),
                    long_leg_share=(_legs[p].share if p in _legs else None),
                    diversification=_div[p].value,
                    crowding=_crowd.get(p),
                    factor_basis=(("diversification", _div[p].basis),
                                  ("life_remaining", life_basis(
                                      p, _lat, forward=_fwd,
                                      forward_why=_fwd_why)),
                                  ("crowding", _cbasis)),
                    passes=patch_pass.get(p, (None, None))[0],
                    pass_attempts=patch_pass.get(p, (None, None))[1])
                for p, (looks, finds) in sorted(per_patch.items())])
            # F245 / CL-1142 + CL-1424 (PROVISIONAL R-CL1142-1): prices
            # replayed from the ledger by each line's period; spend read as
            # each ceiling means it (a per-day line: today's).
            _env1 = Envelope.load(OUT / "envelope_phase1.json")
            gov = BudgetGovernor.for_tick(_env1, ledger.path, on)
            spend = BudgetGovernor.spend_by_period(_env1, ledger.path, on)
            for _k in sorted(gov.dual_basis):
                if _env1.lines[_k].ceiling is not None:
                    print(f"dual price {_k}: {gov.dual_prices[_k]:.4f} "
                          f"({gov.dual_basis[_k]})")
            tick = args.tick or on
            # I27 HC-FREEZE (2026-10-03, R-7): level moves are the focus
            # allocation. The board is read before it; fail-open; a freeze
            # skips the allocation this tick, recorded, and the tick's other
            # work (looks, index values already appended) stands.
            try:
                from adaptive_apex.health.freeze_board import frozen, record_refusal
                _frz, _why = frozen("level_moves", health_root=str(REPO / "data" / "health"), today=on)
            except Exception as _exc:                           # noqa: BLE001
                _frz, _why = False, f"freeze board unreadable ({_exc}); fail-open"
            if _frz:
                print(_why)
                record_refusal("level_moves", "PROSPECTING LOOP", _why, on,
                               detail=f"allocate_attention skipped for tick {tick}",
                               health_root=str(REPO / "data" / "health"))
                # F322 / CL-1426: None is run_tick's "no allocation this
                # tick" (the a-priori order); 0 was read as a rank map and
                # crashed the cut, so the freeze cost the day's table.
                return None
            # F208 / CL-729, PROVISIONAL (R-CL729-1 unruled; built under
            # ledger 0766b79b from research/R-CL729-fresh-four-steps.md):
            # the index's yield becomes fh, each patch's judged-pass rate
            # shrunk toward a within-class regression on its hit yield,
            # fitted once per phase and frozen, and depletion uses the
            # measured scale 300. --index-terms shipped restores the
            # rung-1 yield and the a-priori 24 exactly. A fit that cannot
            # be made (no measured patch) falls back to shipped, said.
            dscale = dbasis = None
            if args.index_terms == "fh300":
                from adaptive_apex.prospecting import pass_yield as _py
                from adaptive_apex.prospecting.phase_calendar import phase_of
                try:
                    _fit = _py.frozen_fit(OUT / "index_boundary_fits.jsonl",
                                          evidence, phase=phase_of(on), on=on)
                except _py.PassYieldMisuse as _exc:
                    print(f"index terms: shipped, because {_exc}")
                else:
                    evidence = _py.apply(evidence, _fit)
                    dscale = _py.DEPLETION_SCALE_MEASURED
                    dbasis = "derived from data (CL-729 M6), PROVISIONAL"
                    print(f"index terms: {_fit.basis}")
                    for _r in _fit.report:
                        print(f"index report (iv): {_r['patch_id']} 0 passes in "
                              f"{_r['attempts']}, {_r['expected']} expected")
            result = allocate_attention(
                evidence=evidence, governor=gov, spend_so_far=spend,
                ledger=ledger, on=on, tick_id=tick, top_k=args.top_k,
                # F330 / CL-1411: "seed = tick ordinal", as pre-registered
                # (shadow_preregistration.md); the character sum of the tick
                # string left 10 of 25 always-passive patches unchallenged.
                rotation_seed=tick_ordinal(ledger.path, tick),
                tick_looks={p: lk for p, (lk, _f) in per_patch.items()},
                depletion_scale=dscale, depletion_basis=dbasis)
            save_frontier(result.frontier, OUT / "frontier.json")
            # F327 / CL-1407 and CL-1494, PROVISIONAL on R-CL1407-1 (O2c
            # refined): the attention ladder after the allocation, under the
            # same level_moves freeze. L0 and L1 only, every L2 climb held on
            # the record; P-R40's drop_attention_level read from the last
            # table and the stamp weights. Focus and the table are unchanged;
            # the L1 finding feeds nothing.
            from adaptive_apex.prospecting.attention_ladder import (
                read_drop_flags, run_ladder)
            _flags, _fwhy = read_drop_flags(OUT / "targeting_table.json",
                                            OUT / "stamp_weights.json")
            print(_fwhy)
            _ladder = run_ladder(
                ledger=ledger, on=on, tick_id=tick,
                index_values=result.index_values, baskets=_baskets,
                l0_work=_l0_work, governor=gov, spend_so_far=spend,
                seed=tick_ordinal(ledger.path, tick), flags=_flags)
            print(_ladder.summary())
            alloc_out["tier_grid"] = result.tier_grid
            print("focus:", list(result.focus))
            if result.applied:
                # F170 / CL-687: the allocator applied the last allocating
                # tick's promotion from the ledger; the FOCUS_DECISION row
                # is the record, this line only reports it.
                print(f"shadow promotion applied: {result.applied}")
            if result.promoted:
                print(f"shadow promotion: {result.promoted} displaced "
                      f"{result.displaced}")
            # F322 / CL-1403: the cut gets every indexed patch's order and
            # index (focus first, then by index), not the focus alone, so
            # no unfocused patch is placed by raw volatility. The
            # pre-screener keeps the focus ranks it always read.
            from adaptive_apex.prospecting.emission import PatchOrder
            order = PatchOrder.from_allocation(result)
            focus_ranks.update(order.focus_ranks)
            return order

    # Envelope Q1 executed (ruled 2026-09-02 addendum 166, ratified
    # verbatim 2026-09-07 addendum 209): acquisition fetches run GOVERNED
    # — EODHD metered against the per-day line, Binance-public unmetered
    # — instead of parking every uncached instrument as a proposal.
    from adaptive_apex.prospecting.budget_governor import (
        BudgetGovernor as _AcqGov, Envelope as _AcqEnv)
    from adaptive_apex.prospecting.emission import governed_series_provider
    _acq_ledger = FabricLedger(OUT / "fabric_ledger.jsonl")
    summary = run_tick(
        snapshot=snapshot,
        gate=gate,
        ledger=FabricLedger(OUT / "fabric_ledger.jsonl"),
        provider=governed_series_provider(
            REPO / "data" / "cache",
            governor=_AcqGov.for_tick(_AcqEnv.load(OUT / "envelope_phase1.json"),
                                      _acq_ledger.path, on),
            ledger=_acq_ledger, on=on, tick_id=(args.tick or on)),
        on=on,
        table_path=OUT / "targeting_table.json",
        top_n=(args.top_n if args.top_n is not None else
               measure_table_k(REPO / "data" / "trials" / "kc4_pool.jsonl",
                               OUT / "table_k.json", on)),
        tick_id=args.tick,
        allocator=allocator,
        volume_provider=cache_only_dollar_volume_provider(
            REPO / "data" / "cache"),
        reference_prices=_load_reference_prices(),
        **_bucket_handover(),
    )
    # P-R36: the background pre-screener runs LAST — after every look is
    # funded — on the same gate, ledger and bucket store. Patch order comes
    # from this tick's focus ranks where the allocator ran.
    from adaptive_apex.prospecting.budget_governor import (
        BudgetGovernor as _Gov, Envelope as _Env)
    from adaptive_apex.prospecting.pre_screener import pre_screen_tick
    _ledger = FabricLedger(OUT / "fabric_ledger.jsonl")
    _env3 = _Env.load(OUT / "envelope_phase1.json")
    _gov = _Gov.for_tick(_env3, _ledger.path, on)
    prescreen = pre_screen_tick(
        snapshot=snapshot, gate=gate, governor=_gov,
        spend_so_far=_Gov.spend_by_period(_env3, _ledger.path, on),
        ledger=_ledger, on=on, tick_id=(args.tick or on),
        patch_rank=focus_ranks)
    # Kraken listings feed (addendum 213): the venue proposes, the board
    # rules — fail-closed for uncategorised names. Guarded: a vendor
    # outage must never break the tick.
    try:
        from adaptive_apex.prospecting.kraken_listing_feed import run_feed
        feed = run_feed(on)
        if feed.get("newly_queued"):
            print(f"kraken listing feed: {feed}")
    except Exception as exc:
        print(f"kraken listing feed skipped ({type(exc).__name__}: "
              f"{str(exc)[:80]})")
    # Lineage probe (addendum 210) — guarded, never breaks the tick.
    try:
        from adaptive_apex.health.lineage_probe import (
            FABRIC_READS, FABRIC_WRITES, record_cycle)
        record_cycle("fabric.loop", on, FABRIC_READS, FABRIC_WRITES)
    except Exception:
        pass
    # F325 / CL-1405 (R-CL1405-1, RULED yes, ledger addendum 1701): every
    # PASS past its window is re-screened now, on this tick's gate and
    # shelf, whether or not the snapshot still carries the instrument;
    # touch alone re-screens only snapshot nodes. BEFORE buckets.save, so
    # the bridge below reads the re-screened verdicts from disk. A sweep
    # failure is PRINTED and the tick's other verdicts still save: the
    # bridge refuses a lapsed PASS on its own (R4), so a failed sweep
    # leaves the lapsed rows out of creation, never in it.
    from adaptive_apex.prospecting.screening_gate import sweep_lapsed
    try:
        _swept = sweep_lapsed(gate, on, snapshot_dir=OUT, hand=_hand)
        if _swept:
            print(f"lapsed approvals re-screened (CL-1405): {len(_swept)}: "
                  + ", ".join(_swept[:12])
                  + (" ..." if len(_swept) > 12 else ""))
    except Exception as exc:
        print(f"lapsed-approval sweep FAILED (CL-1405; the bridge still "
              f"refuses every lapsed PASS): {type(exc).__name__}: "
              f"{str(exc)[:160]}")
    buckets.save(buckets_path)

    # The fabric's learning edges (item 14 S2, 2026-09-18). Three acts,
    # each guarded so a learning failure never breaks the tick and each
    # failure is PRINTED, never swallowed silently:
    #   1. hand_off rows — the ledger's record that a table row became a
    #      strategy (the join P1/P3/P6 all run through; it had 0 rows);
    #   2. the two ledger folds — data-gate feedback (P6, the spec's
    #      `data_gate_feedback` node) and pipeline latency (P-R23) —
    #      written as a report; feeding the ready-rate into the index is
    #      a change to a ruled formula and is NOT taken here;
    #   3. boundary learning — decay flags and the odds refold every
    #      tick; router credits, bucket vindication, the stamp-weight
    #      step and the cut recompute at a phase boundary only.
    learning: dict = {}
    _tick_id = args.tick or on
    # DEFECT FOUND BY THE FIRST LIVE TICK (2026-09-18-s2), KEPT AS A NOTE:
    # the rows were first loaded through targeting_table.load, which
    # returns the TABLE object, not its rows; the guard reported the
    # TypeError instead of swallowing it. The dict-row loader the creation
    # loop already uses is the one to share.
    from adaptive_apex.prospecting.creation_universe_sync import (
        load_targeting_rows as _load_rows)
    _rows = _load_rows(str(OUT / "targeting_table.json"))
    try:
        from adaptive_apex.prospecting.handoff import sync as handoff_sync
        _gate_path = REPO / "data" / "loop_state" / "bg_data_gate.json"
        _gate = (json.loads(_gate_path.read_text(encoding="utf-8"))
                 .get("records", {}) if _gate_path.exists() else {})
        learning["handoff"] = handoff_sync(
            ledger=FabricLedger(OUT / "fabric_ledger.jsonl"), on=on,
            tick=_tick_id, pool_path=REPO / "data" / "trials" / "kc4_pool.jsonl",
            table_rows=_rows, snapshot_nodes=snapshot.all_nodes,
            gate_records=_gate)
    except Exception as exc:
        learning["handoff_error"] = f"{type(exc).__name__}: {exc}"[:200]
    try:
        from adaptive_apex.prospecting.ledger_folds import (
            gate_feedback, pipeline_latency)
        _entries = FabricLedger.read_all(OUT / "fabric_ledger.jsonl")
        _rates, _rates_basis = gate_feedback(_entries)
        _lat, _lat_basis = pipeline_latency(_entries)
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(OUT / "gate_feedback.json", json.dumps({
            "on": on, "ready_rate_by_patch": dict(_rates),
            "basis": _rates_basis,
            "use": ("P6 / data_gate_feedback: recorded; the index term is "
                    "a ruled-formula change, not taken here"),
            "pipeline_latency": {k: dict(v) for k, v in _lat.items()},
            "latency_basis": _lat_basis}, indent=1, sort_keys=True), encoding="utf-8")
        learning["gate_feedback"] = {"patches": len(_rates)}
    except Exception as exc:
        learning["gate_feedback_error"] = f"{type(exc).__name__}: {exc}"[:200]
    # F327 / CL-1408, PROVISIONAL on R-CL1408-1: every fabric learner
    # RECORDED each tick and FED TO NOTHING (the calibrated forgetting
    # rate, the ready rate with proposals apart and shrunk, the screening
    # yield; the tier grid once a phase). Each feed is a boundary ruling.
    try:
        from adaptive_apex.prospecting import learner_report as _LR
        from adaptive_apex.prospecting.focus_allocator import tick_ordinal
        from adaptive_apex.prospecting.phase_calendar import (
            phase_of as _lr_phase)
        from adaptive_apex.runtime import durable_replace as _dr2
        _lrep = _LR.build_report(
            entries=_entries, on=on,
            seed=tick_ordinal(OUT / "fabric_ledger.jsonl", _tick_id),
            nodes=snapshot.all_nodes, get_verdict=gate.buckets.get)
        _dr2.write_text(OUT / _LR.REPORT_NAME,
                        json.dumps(_lrep, indent=1, sort_keys=True),
                        encoding="utf-8")
        if alloc_out.get("tier_grid") is not None:
            _LR.record_tier_grid(OUT / _LR.TIER_HISTORY_NAME,
                                 phase=_lr_phase(on), on=on, tick_id=_tick_id,
                                 grid=alloc_out["tier_grid"])
        print(_LR.summary(_lrep))
        learning["learners"] = "recorded"
    except Exception as exc:
        learning["learners_error"] = f"{type(exc).__name__}: {exc}"[:200]
    try:
        from adaptive_apex.prospecting.boundary_learning import (
            run as boundary_run)
        from adaptive_apex.prospecting.phase_calendar import (
            previous_tick_on)
        _prev = previous_tick_on(OUT / "loop_progress.jsonl", before=on)
        learning["boundary"] = boundary_run(
            REPO, on=on, previous_on=_prev,
            ledger_path=OUT / "fabric_ledger.jsonl",
            table_rows=_rows)
    except Exception as exc:
        learning["boundary_error"] = f"{type(exc).__name__}: {exc}"[:200]
    print("learning:", json.dumps(learning, default=str)[:1200])

    # The Look->Make universe bridge (addendum 210): derive the creation
    # loop's synced universe from the screened graph — AFTER buckets.save,
    # because the sync reads the verdicts from DISK (ordering bug caught
    # live by Q1.C2 on the batch tick, 2026-09-08: the sync ran against
    # the pre-tick file and left 149 fresh approvals unhuntable until the
    # next tick). The fabric is the SINGLE WRITER of the synced file; the
    # operator's hand file is never touched and wins on collision.
    from adaptive_apex.prospecting.creation_universe_sync import (
        sync_and_report)
    changed, counts = sync_and_report(
        str(OUT / "screen_buckets.json"),
        str(_UF.machine_path(_UF.SYNCED, REPO)), on=on)      # R-CL244-5: under data/
    if changed:
        print(f"universe bridge: synced file updated {counts}")

    # R-A's last clause (build order line 6): "the fabric's targeting
    # table follows the same yield measure for its CLASS MIX" — the class
    # shares of the creation loop's latest allocation plan interleave the
    # saved table's rows by class. A REORDER, never a drop; a class the
    # plan does not know keeps the smallest positive share. No plan yet ->
    # the table stands as ranked, and the report says so.
    try:
        import dataclasses as _dc
        from adaptive_apex.prospecting.targeting_table import (
            load as _load_table, save as _save_table)
        from adaptive_apex.research.hunt_allocation import (
            interleave_by_class, read_plans)
        _plans = [q for q in read_plans(REPO / "data" / "loop_state" /
                                        "bg_hunt_allocation.jsonl")
                  if q.get("kind") == "plan"]
        if _plans and _plans[-1].get("class_mix"):
            _mix = dict(_plans[-1]["class_mix"])
            _floor = min(v for v in _mix.values() if v > 0) if any(
                v > 0 for v in _mix.values()) else 0.0
            _table = _load_table(OUT / "targeting_table.json")
            _mix["__other__"] = _floor
            _rows2 = interleave_by_class(
                list(_table.rows), _mix,
                class_of_row=lambda r: r.asset_class
                if r.asset_class in _mix else "__other__")
            _save_table(_dc.replace(_table, rows=tuple(_rows2)),
                        OUT / "targeting_table.json")
            summary["class_mix"] = {"applied": True, "shares": _mix,
                                    "plan_tick": _plans[-1].get("tick_ordinal"),
                                    "basis": "R-A: class shares of the "
                                             "creation loop's latest plan"}
        else:
            summary["class_mix"] = {"applied": False,
                                    "note": "no allocation plan on disk yet"}
    except Exception as exc:
        summary["class_mix"] = {"applied": False,
                                "error": f"{type(exc).__name__}: {exc}"[:200]}
    summary.pop("readings", None)  # in-memory hand-off, not for the report
    summary["prescreen"] = prescreen
    print(json.dumps(summary, indent=2))
    print(f"table -> {OUT / 'targeting_table.json'} (mode: {summary['table_mode']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
