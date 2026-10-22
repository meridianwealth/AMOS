"""The held book, fed — and the g5 fade rate, declared. Build-order item
14 S2, the two STUBBED call sites (addendum 308).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `scripts/loop_background.py`
called `g4_correlation_to_book(held_map, held_book=())` and
`G5Annotation(edge_class=family, historical_fade_rate=None)` on EVERY
cell — the judge's two feedback inputs were literal constants at the call
site (audit, addendum 302: grade STUBBED, a grade that did not exist
before). What the estate did in its absence: every one of the 12 passes
carries `trivially_passed=True` on g4 — zero diversification evidence,
honestly labelled and never counted — and g5's fade rate was "not
measured" indistinguishably from "not looked for".

WHAT THIS BUILDS. `load_held_book` assembles, for every strategy the
tester has ADMITTED (`data/tester/registry.jsonl`), its FULL-HISTORY
daily net returns replayed from the same registered family rule the
specs were judged with (`t0_parity._rule_signals`, R-002) over the same
cached adjusted-close series, weighted by its latest DECLARED running
score (13A). A member whose score is a declared absence or a pre-13A
ambiguous zero is EXCLUDED and counted, never weighted by a number it
does not have; a negative score is excluded (the judge refuses it as a
weight). The book is built once per run, not per cell.

Why full history and not the paper twin's forward returns: g4 correlates
the CANDIDATE's held-out window against each book member on ALIGNED
dates (`tail_correlation.aligned_observations`, floor 60). The paper
window began 2026-08-30 and overlaps a candidate's historical held-out by
a handful of bars, so every pair would read `unmeasured`; the replayed
history overlaps every candidate window. The forward returns are the
RUNNING SCORE's evidence, and that is the weight.

`fade_rate_for` — g5's input, computed from RESOLVED decay lessons per
edge class. Today there are none (5 filled trades against a floor of 30;
0 resolved lessons), so it returns None WITH ITS REASON, and the reason
travels onto `G5Annotation.note`. The difference between this and the
constant it replaces is that the absence is now a measured fact that
flips to a number the day a decay lesson resolves.

R1 — BASES. Replay accumulation is the SAME arithmetic as `scripts/
measure_strategy_metrics.measure` (net equity, side cost on entry and
exit) — a second copy, DELIBERATE and PINNED: `tests/test_held_book.py`
asserts this module's net reproduces `measure()`'s `net` for a real
strategy, so the two cannot drift silently. ~~Series preference (adjusted
`ohlcv` over raw `daily`) follows R-A1 as `measure_strategy_metrics.
_series` does.~~ *(Struck 2026-10-17, CL-279, ruled by Hussain — "switch to
option a", ledger addendum 751: R-A1's premise, that the daily value is RAW,
was false for every `.US` file. Both readers now stand on the newest ADJUSTED
cached source by its own record, `series/adjusted_source.py` `resolve`; see
WHICH FILE below.)*

WHICH SERIES — `F47 HELD-BOOK-SERIES-KEY` (fault CL-147, 2026-10-08).
A member is replayed on the series `t0_parity.SERIES_SPEC` DECLARES for its
registry instrument, read through `t0_parity.research_symbol` — the same
series T0 checks, T1's paper twin trades and `measure_strategy_metrics`
measures, so a member's returns and the running score that weights it stand
on ONE series. Before this the loader keyed the cache on the registry
instrument, so BH-ISUS-001 (declared SPY.US, 8,480 cached bars) was excluded
as "no cached series for 'ISUS'" — a lookup under the wrong key reported as
an absence of data, and the book was 3 members of 15 admitted. The report
now says, per member, which series it stands on and whether that is a
declared proxy (`report["series"]`), and an exclusion names the key it
looked up. WHAT THIS DOES NOT SETTLE: whether the declared proxy is FAITHFUL
to the traded instrument — measured 2026-10-08, SPY.US in GBP tracks the
cached ISUS.LSE at weekly correlation 0.82 with 9.3% annualised tracking
error since 2016 — is the declaration's question, logged as its own fault and
never answered by a lookup.

WHICH FILE — `F47`, fault CL-279 (RULED 2026-10-16, ledger addendum 751:
*"switch to option a"*; built 2026-10-17 under addendum 777). The loader
used to read `<stem>_ohlcv.csv` whenever it had rows: a one-off fetch nothing
refreshes, so nine of fifteen members and registry rows stood on series
ending 2026-09-01..09-21 while T0 and T1 traded files current to 2026-10-16.
It now reads `adjusted_source.resolve`: the newest candidate whose OWN record
says it is adjusted, never a raw file while an adjusted one exists, a tie to
`_ohlcv` so a tie reads byte-identically, a raw-only stem returned RAW and
named. `load_adjusted_source` returns the rule's record with the rows, and
the report carries it per member (`report["series"][sid]["source"]`), so a
held-book reading names the file it stood on. The before/after was recorded
BEFORE this change, as the ruling requires:
`artifacts/cl279_money_path_source_2026-10-17/before_after.json`. The gate
is `scripts/mc_cl279_money_path_source.py`.

DETERMINISM: pure over the rows and series given; no clock; no randomness.
"""

from __future__ import annotations

import json
import pathlib
from typing import Callable, Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

from adaptive_apex.series import adjusted_source
from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS, asset_class_of
from adaptive_apex.testing.t0_parity import _rule_signals, research_symbol


def load_adjusted_source(instrument: str, cache_dir) -> "adjusted_source.AdjustedSource":
    """The newest ADJUSTED cached source for a cache-stem symbol, with the
    rule's record of what it stood on and passed over (CL-279, addendum 751).
    The stem transform is the cache writer's:
    `instrument.replace("/", "-").replace(".", "_")`."""
    safe = instrument.replace("/", "-").replace(".", "_")
    return adjusted_source.resolve(safe, pathlib.Path(cache_dir))


def load_adjusted_series(instrument: str, cache_dir) -> List[Tuple[str, float]]:
    """(date, close) rows from the newest ADJUSTED cached source by its own
    record (`adjusted_source.resolve`, ruled for this reader under CL-279):
    never a raw file while an adjusted one exists; a tie reads the `_ohlcv`
    file, byte-identical to the old order; a raw-only stem returns its raw
    `_daily` rows (the old fallback); no candidate file returns []."""
    return load_adjusted_source(instrument, cache_dir).rows


class ResearchSeries(NamedTuple):
    """The series a registry instrument is replayed on, and how it was found."""
    instrument: str
    symbol: str
    declared: bool          # True where t0_parity.SERIES_SPEC substituted it
    rows: List[Tuple[str, float]]
    #: `adjusted_source.AdjustedSource.as_record()` — the file the rows came
    #: from, the files it superseded, each one's last bar (CL-279)
    source: Optional[dict] = None


def load_research_series(instrument: str, cache_dir) -> ResearchSeries:
    """`load_adjusted_series` under the key the declaration names (CL-147).

    For an undeclared instrument this is `load_adjusted_series(instrument)`
    exactly; for a declared one it reads the declared symbol's cache file and
    says so. `load_adjusted_series` itself stays a pure cache-stem reader:
    `scripts/measure_pit_replay.py` and `scripts/measure_pilot_trade_unit.py`
    pass it SWEEP symbols, which are never registry keys, and
    `scripts/mc_live_edge_monitor.py`'s proxy flag relies on it NOT
    substituting (callers measured 2026-10-08)."""
    symbol, declared = research_symbol(instrument)
    src = load_adjusted_source(symbol, cache_dir)
    return ResearchSeries(instrument, symbol, declared, src.rows, src.as_record())


def replay_daily_returns(family: str, params: Mapping,
                         series: Sequence[Tuple[str, float]],
                         cost_side: float) -> Tuple[Dict[str, float], float]:
    """{date: net daily return} and the final net equity, by the SAME
    accumulation as measure_strategy_metrics.measure (pinned by test).

    F102 (fault CL-348, 2026-10-22): a STATION strategy (its frozen params
    carry the judged averaged rule) is replayed as the averaged position it
    is, by the forward scheme (`averaged_position.replay_equity`, decided and
    executed at the same close as this replay's convention), never as a bit:
    `_rule_signals` refuses a station spec rather than round it. The
    station's charge is the exact form, an entry costing 1/(1 + c) of the
    traded value where this loop charges (1 - c); the two differ by c squared
    per full entry."""
    from adaptive_apex.testing.averaged_position import (
        is_station, position_path, replay_equity)
    if is_station(params):
        return replay_equity(position_path(family, params, list(series)),
                             list(series), cost_side)
    signals = _rule_signals(family, dict(params), list(series))
    equity, pos = 1.0, 0
    curve: List[float] = []
    rets: Dict[str, float] = {}
    prev_px = None
    for d, px in series:
        sig = signals.get(d)
        ret = 0.0
        if prev_px is not None and pos:
            ret = px / prev_px - 1
        if sig is not None:
            if sig and not pos:
                equity *= (1 + ret)
                equity *= (1 - cost_side)
                pos = 1
                ret = None
            elif not sig and pos:
                equity *= (1 + ret)
                equity *= (1 - cost_side)
                pos = 0
                ret = None
        if ret is not None:
            equity *= (1 + ret)
        if prev_px is not None:
            rets[d] = equity / curve[-1] - 1 if curve else 0.0
        curve.append(equity)
        prev_px = px
    return rets, equity


def latest_declared_scores(period_rows: Sequence[Mapping]) -> Dict[str, Tuple[Optional[float], str]]:
    """strategy_id -> (score, reason-if-absent) from the LATEST period row."""
    latest: Dict[str, Tuple[str, object]] = {}
    for r in period_rows:
        if r.get("shape") != "period":
            continue
        sid = r["strategy_id"]
        pe = str(r.get("period_end", ""))
        if sid not in latest or pe >= latest[sid][0]:
            latest[sid] = (pe, r.get("running_score"))
    out: Dict[str, Tuple[Optional[float], str]] = {}
    for sid, (_, v) in latest.items():
        if isinstance(v, Mapping):
            out[sid] = (None, "declared absence (13A): "
                        + str(v.get("not_applicable", ""))[:80])
        elif isinstance(v, bool) or not isinstance(v, (int, float)):
            out[sid] = (None, f"not a number: {v!r}")
        elif v == 0.0:
            out[sid] = (None, "ambiguous zero (pre-13A silent zero)")
        elif v < 0:
            out[sid] = (None, "negative score is not a weight (judge.py)")
        else:
            out[sid] = (float(v), "")
    return out


def held_book_members(registry_rows: Sequence[Mapping],
                      frozen_rows: Sequence[Mapping],
                      scores: Mapping[str, Tuple[Optional[float], str]],
                      series_of, cost_of,
                      symbol_of: Optional[Callable[[str], tuple]] = None
                      ) -> Tuple[list, dict]:
    """The book: [(strategy_id, {date: ret}, weight)] for every admitted
    strategy with a declared positive score, frozen params and a series;
    plus the excluded with reasons.

    `symbol_of(instrument) -> (symbol, declared)` is used ONLY to word an
    exclusion: where the series looked up was a declared substitute, the
    reason names both keys and the declaration, so an absence under a
    declared key can never again read as the registry instrument's own
    (CL-147). Omitted, the reason is the one it always was."""
    frozen = {r["strategy_id"]: r for r in frozen_rows}
    book, excluded = [], {}
    for row in registry_rows:
        sid = row["strategy_id"]
        w, why = scores.get(sid, (None, "no period row"))
        if w is None:
            excluded[sid] = why
            continue
        fz = frozen.get(sid)
        if fz is None:
            excluded[sid] = "no frozen params (t0_frozen.jsonl)"
            continue
        inst = row.get("instrument") or (row.get("instruments") or [None])[0]
        series = series_of(inst) if inst else []
        if not series:
            sym, declared = symbol_of(inst) if (symbol_of and inst) else (inst, False)
            excluded[sid] = (f"no cached series for {inst!r}" if not declared else
                             f"no cached series for {inst!r} (looked up {sym!r}, "
                             "its research series declared by "
                             "t0_parity.SERIES_SPEC)")
            continue
        cost = cost_of(inst)
        if cost is None:
            excluded[sid] = f"no side cost for class of {inst!r}"
            continue
        rets, _ = replay_daily_returns(fz["family"], fz.get("params", {}),
                                       series, cost)
        if not rets:
            excluded[sid] = "replay produced no returns"
            continue
        book.append((sid, rets, w))
    return book, excluded


def load_held_book(repo) -> Tuple[list, dict]:
    """From the estate's stores. Returns (book, report)."""
    repo = pathlib.Path(repo)

    def rows(rel):
        p = repo / rel
        if not p.exists():
            return []
        out = []
        for l in p.read_text(encoding="utf-8").splitlines():
            if l.strip():
                try:
                    out.append(json.loads(l))
                except ValueError:
                    continue
        return out

    registry = rows("data/tester/registry.jsonl")
    frozen = rows("data/tester/t0_frozen.jsonl")
    periods = rows("data/tester/telemetry.jsonl")
    scores = latest_declared_scores(periods)
    cache = repo / "data" / "cache"
    loaded: Dict[str, ResearchSeries] = {}

    def series_of(inst):
        if inst not in loaded:
            loaded[inst] = load_research_series(inst, cache)
        return loaded[inst].rows

    book, excluded = held_book_members(
        registry, frozen, scores,
        series_of=series_of,
        cost_of=lambda inst: SIDE_COST_BY_CLASS.get(asset_class_of(inst) or ""),
        symbol_of=research_symbol)
    inst_of = {r["strategy_id"]: (r.get("instrument")
                                  or (r.get("instruments") or [None])[0])
               for r in registry}
    series = {}
    for sid, _r, _w in book:
        rs_ = loaded[inst_of[sid]]
        series[sid] = {"instrument": rs_.instrument,
                       "series_symbol": rs_.symbol,
                       "declared": rs_.declared, "bars": len(rs_.rows),
                       "source": rs_.source}
    report = {"members": [(sid, len(r), w) for sid, r, w in book],
              "excluded": excluded, "admitted": len(registry),
              "series": series,
              "basis": "full-history replay via t0_parity._rule_signals "
                       "over the newest ADJUSTED cached source "
                       "(adjusted_source.resolve, CL-279) of each instrument's "
                       "DECLARED research series (t0_parity.research_symbol, "
                       "CL-147); weight = latest declared running score "
                       "(13A); absences, ambiguous zeros and negatives "
                       "excluded (held_book.py)"}
    return book, report


def fade_rate_for(edge_class: str, lessons_rows: Sequence[Mapping]
                  ) -> Tuple[Optional[float], str]:
    """g5's historical fade rate per edge class from RESOLVED decay
    lessons — the share of the class's resolved decay lessons that were
    IMPLEMENTED as a retirement. None with its reason until any exist."""
    mine = [r for r in lessons_rows
            if str(r.get("cause", "")).startswith(("none crossed", "drawdown outside"))
            and str(r.get("edge_class") or r.get("family") or "") == edge_class]
    resolved = [r for r in mine if r.get("resolved")]
    if not resolved:
        return None, (f"UNMEASURED: {len(mine)} decay lesson(s) for edge class "
                      f"{edge_class!r}, {len(resolved)} resolved — no matured "
                      "forward outcome yet (addendum 308); not a rate of zero")
    retired = sum(1 for r in resolved
                  if str(r.get("resolution", "")).upper() == "IMPLEMENTED")
    return retired / len(resolved), (f"{retired} of {len(resolved)} resolved "
                                     f"decay lessons for {edge_class!r} "
                                     "implemented as retirement")
