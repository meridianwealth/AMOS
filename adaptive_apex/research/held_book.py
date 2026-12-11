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
flips to a number the day a decay lesson resolves. *(Dated note,
2026-12-11, F17 / CL-1138: until this date it could not flip. It joined on
a lesson's `edge_class`/`family`, which no writer sets, and read the row's
own `resolved`, which no writer updates, so the class's count read 0 on
every verdict. It now joins through the tester registry, folds both
closing stores, and counts CONDITIONS, not filing days; see the function.)*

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

WHICH BARS, AND WHICH MEMBERS — `F03`, fault CL-308 (2026-10-26, addendum
of that date; `research/R-CL308-held-book-data-verdict.md`). THE GAP, NAMED
(R3): the loader replayed every admitted member on its series as read. No
defect reading reached it, though `research/data_defects.py` is the one
implementation and station 1 and T2's dial both refuse MXNZAR.FOREX; and it
never read `config/void_evidence.yaml`, though Hussain voided S-BG-7900 on
2026-10-09 (*"void them"*, addendum 665 §1: *"out of the forward book"*), so a
void member stayed the book's third-heaviest weight. Measured: the void member
lowered every other member's g4 by 0.08 to 0.12, in the permissive direction.
The damage was QUANTISATION (97% zero returns, its tenth percentile 0.0), not
the seam, which its replay never held across.

What the loader does now:
  * a VOIDED strategy is excluded and named with its ruling (the act addendum
    665 owed; `testing/forward_holds.voided`, the reader intake, T0 and T1
    already use);
  * every member's series passes station 1's own defect pipeline,
    `member_data`: a seam goes through CL-40's repair; then station 1's
    GATING quantised and frozen checks, at its own lines and window
    (`data_gate.MIN_HISTORY_BARS`), are read on EVERY window the replay
    reads (newest-anchored, never straddling a seam, so the newest window is
    station 1's own);
  * the series is replayed WHOLE (CL-40-repaired where CL-40 repairs it),
    and the returns a defect made are DROPPED: an unrepaired seam's step bar,
    and every bar of a quantised window (R-CL308-1, RULED by Hussain
    2026-10-26, *"yes"*, ledger addendum 882; `DATA_POLICY`). A frozen window is RECORDED and drops nothing. What is
    left too thin for a pair is g4's to read as unmeasured (R-CL-25), not the
    loader's to drop. A member with nothing left is excluded and named.
    `report["data"]` carries every member's verdict.

WHY DROP, AND WHY ONLY THOSE BARS — measured, not argued, three times
(`scripts/mc_cl308_held_book_data.py`; the pre-registration and every run
under the CL-308 folder in `artifacts/`; the note's §4). v1 REFUTED cutting at
the last defect: on a 22-bar frozen run and a unit step UP, the series read as
is errs by 0.001 to 0.009 (neither reaches g4's LOWER tail) while a cut errs
by 0.04 to 0.06, discarding clean history. v2 chose splitting the series and
restarting the rule; the gate on THIS path refuted it for seams, because the
estate's rule re-warms for `run_specifications.WARMUP` = 252 bars a segment
(step up: 0.015 to 0.023 against 0.002 to 0.006 as read). v3, on fresh seeds:
drop the step's return and the quantised window's returns. Quantisation 0.04
to 0.06 against 0.20 to 0.22 as read (which fabricates measurements), a step
DOWN 0.002 to 0.006 against 0.010 to 0.034, and nothing worse anywhere.

DETERMINISM: pure over the rows and series given; no clock; no randomness.
"""

from __future__ import annotations

import json
import pathlib
from typing import Callable, Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

from adaptive_apex.series import adjusted_source
from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS, asset_class_of
from adaptive_apex.testing.t0_parity import _rule_signals, research_symbol
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672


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


#: R-CL308-1 — RULED by Hussain 2026-10-26, *"yes"* (ledger addendum 882;
#: presented by amos-assistant). "station1" drops the returns station 1's defects made
#: (below); "as_read" restores the pre-CL-308 reading in one word. R1 — BASIS:
#: the lines and the window are station 1's own, pre-registered in
#: `config/data_gate_checks.yaml`; WHICH defects drop WHAT was chosen by the
#: pre-registered simulation's v3 rule on fresh seeds, on this path
#: (`scripts/mc_cl308_held_book_data.py`); cut (v1) and split (v2) refuted.
DATA_POLICY = "station1"
DATA_POLICIES = ("station1", "as_read")

CLEAN, REPAIRED, MASKED, REFUSED = "CLEAN", "REPAIRED", "MASKED", "REFUSED"

#: The station-1 window checks that MASK a held-book series, and those it
#: only RECORDS. R1 — derived from the simulation above: a frozen run moved
#: g4's pair by at most 0.0045 read as is, against 0.02 to 0.05 for any
#: remedy that dropped it.
MASKING_CHECKS = ("quantised",)
RECORDED_CHECKS = ("frozen_feed",)

#: What an unrepaired seam does to the replay, and what a quantised window
#: does: "split" restarts the rule on each side (it re-warms for
#: `run_specifications.WARMUP` bars); "drop_step" / "drop" replay the series
#: whole and drop the step's return / the window's returns. Chosen by the gate
#: on the shipped path (see the R1 note above).
SEAM_ACTION = "drop_step"
QUANT_ACTION = "drop"


class MemberData(NamedTuple):
    """One member series' defect verdict and the segments the replay reads."""
    verdict: str                                   # CLEAN|REPAIRED|MASKED|REFUSED
    segments: Tuple[List[Tuple[str, float]], ...]  # each replayed separately
    drop: Tuple[str, ...]                          # dates whose return is dropped
    dropped: Tuple[str, ...]                       # what masked it, dated
    recorded: Tuple[str, ...]                      # findings that masked nothing
    repair: Optional[dict] = None

    @property
    def rows(self) -> List[Tuple[str, float]]:
        return [r for seg in self.segments for r in seg]

    def as_record(self) -> dict:
        return {"verdict": self.verdict, "segments": len(self.segments),
                "bars_kept": sum(len(s) for s in self.segments),
                "spans": [[s[0][0], s[-1][0]] for s in self.segments][:6],
                "returns_dropped": len(self.drop),
                "dropped": list(self.dropped)[:6],
                "recorded": list(self.recorded)[:6], "repair": self.repair,
                "basis": "station 1's GATING defect checks on every window the "
                         "replay reads; CL-40 repair first; the returns of an "
                         "unrepaired seam's step bar and of quantised windows "
                         "dropped (CL-308, R-CL308-1)"}


def _gating_breaches(registry, closes: Sequence[float]) -> List[Tuple[str, str]]:
    """(check, measured) for every GATING breach of the window checks."""
    from adaptive_apex.research import data_defects as dd
    from adaptive_apex.research.data_gate import finding
    out = []
    for name, r in (("quantised", dd.quantised(closes, len(closes))),
                    ("frozen_feed", dd.frozen(closes, len(closes)))):
        fd = finding(registry, name, r.value, r.detail or r.why, "1d")
        if fd.breach and fd.state == "GATING":
            out.append((name, fd.measured))
    return out


def member_data(symbol: str, rows: Sequence[Tuple[str, float]], *,
                registry, records: Sequence = (), usd_leg=None,
                policy: Optional[Mapping] = None,
                window_bars: Optional[int] = None) -> MemberData:
    """Station 1's defect verdict on a held-book series over the WHOLE span
    the replay reads (CL-308): CL-40's repair for a seam; then station 1's
    window checks on every window, newest first, inside each seam-free piece;
    the dates whose returns those defects made (`SEAM_ACTION`,
    `QUANT_ACTION`)."""
    from adaptive_apex.research import data_defects as dd
    from adaptive_apex.research.data_gate import MIN_HISTORY_BARS
    s = [(d, float(p)) for d, p in rows]
    rr = None
    if dd.seam_indices([p for _, p in s]):
        from adaptive_apex.series.seam_repair import REPAIRED as _REP, repair
        rr = repair(symbol, s, records=records, usd_leg=usd_leg,
                    interval="1d", policy=policy)
        if rr.verdict == _REP and rr.series:
            s = list(rr.series)
    px = [p for _, p in s]
    w = int(window_bars or MIN_HISTORY_BARS)
    seams = list(dd.seam_indices(px))
    dropped: List[str] = [f"seam on {s[i][0]} unrepaired (CL-40 "
                          f"{rr.verdict if rr else 'not run'})" for i in seams]
    recorded: List[str] = []
    cuts: List[Tuple[int, int]] = ([(i, i) for i in seams]      # (lo, hi): drop [lo, hi)
                                   if SEAM_ACTION == "split" else [])
    drop = set() if SEAM_ACTION == "split" else {s[i][0] for i in seams}
    bounds = [0] + seams + [len(px)]
    for s0, s1 in zip(bounds, bounds[1:]):
        end = s1
        while end > s0:
            lo = max(s0, end - w)
            hits = _gating_breaches(registry, px[lo:end]) if end - lo >= 3 else []
            span = f"bars {s[lo][0]}..{s[end - 1][0]}"
            for name, measured in hits:
                if name in MASKING_CHECKS:
                    dropped.append(f"{span}: {name}: {measured}")
                    if QUANT_ACTION == "split":
                        cuts.append((lo, end))
                    else:
                        drop.update(d for d, _ in s[lo:end])
                elif name in RECORDED_CHECKS:
                    recorded.append(f"{span}: {name}: {measured} (recorded, not split)")
            end = lo
    segs, cur = [], 0
    for lo, hi in sorted(cuts):
        if lo - cur >= 2:
            segs.append(s[cur:lo])
        cur = max(cur, hi)
    if len(s) - cur >= 2:
        segs.append(s[cur:])
    rep = rr.as_dict() if rr is not None else None
    drop_t = tuple(sorted(drop))
    if not segs or sum(len(g) for g in segs) - len(drop) < 2:
        return MemberData(REFUSED, (), (), tuple(dropped) or ("no bars",),
                          tuple(recorded), rep)
    if cuts or drop:
        return MemberData(MASKED, tuple(segs), drop_t, tuple(dropped),
                          tuple(recorded), rep)
    return MemberData(REPAIRED if rr is not None else CLEAN, tuple(segs), (),
                      tuple(dropped), tuple(recorded), rep)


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
                      symbol_of: Optional[Callable[[str], tuple]] = None,
                      voided: Mapping[str, str] = None,
                      data_of: Optional[Callable[[str, list], MemberData]] = None,
                      data_out: Optional[dict] = None
                      ) -> Tuple[list, dict]:
    """The book: [(strategy_id, {date: ret}, weight)] for every admitted
    strategy with a declared positive score, frozen params and a series;
    plus the excluded with reasons.

    `voided` maps a voided strategy id to its ruling: excluded first, named
    (CL-308). `data_of(instrument, rows)` is the member's defect verdict
    (`member_data`); the replay reads its segments and drops its dates, and a
    REFUSED verdict is an exclusion naming the defect. Every verdict lands in `data_out`. Omitted,
    both behave as before.


    `symbol_of(instrument) -> (symbol, declared)` is used ONLY to word an
    exclusion: where the series looked up was a declared substitute, the
    reason names both keys and the declaration, so an absence under a
    declared key can never again read as the registry instrument's own
    (CL-147). Omitted, the reason is the one it always was."""
    frozen = {r["strategy_id"]: r for r in frozen_rows}
    book, excluded = [], {}
    for row in registry_rows:
        sid = row["strategy_id"]
        if voided and sid in voided:
            excluded[sid] = f"VOID by ruling: {voided[sid]}"
            continue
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
        segments, drops = [series], ()
        if data_of is not None:
            md = data_of(inst, series)
            if data_out is not None:
                data_out[sid] = md.as_record()
            if md.verdict == REFUSED:
                excluded[sid] = ("data REFUSED by station 1's defect checks: "
                                 + "; ".join(md.dropped)[:200])
                continue
            segments, drops = list(md.segments), md.drop
        cost = cost_of(inst)
        if cost is None:
            excluded[sid] = f"no side cost for class of {inst!r}"
            continue
        rets: Dict[str, float] = {}
        for seg in segments:        # CL-308: no signal reads across a defect
            r_, _ = replay_daily_returns(fz["family"], fz.get("params", {}),
                                         seg, cost)
            rets.update(r_)
        for d in drops:             # CL-308: a defective bar's return
            rets.pop(d, None)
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
        for l in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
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

    # CL-308: the void list is a ruling, read always; a broken list RAISES
    # (forward_holds refuses an entry without its ruling) and the loop's
    # own guard names it, never an empty void.
    from adaptive_apex.testing.forward_holds import VOID_CONFIG, voided
    void = {sid: f"listed in {VOID_CONFIG} (testing/forward_holds.voided)"
            for sid in voided(str(repo))}
    data_of, data, data_policy = None, {}, DATA_POLICY
    if DATA_POLICY == "station1":
        try:
            from adaptive_apex.research import gate_authority
            from adaptive_apex.research.outlier_policy import load_policy
            from adaptive_apex.series.seam_repair import cache_usd_leg, load_records
            reg = gate_authority.load(str(repo))
            recs = load_records(str(repo))
            pol = load_policy(str(repo))
            leg = cache_usd_leg(str(cache))
            verdicts: Dict[str, MemberData] = {}

            def data_of(inst, rows):
                if inst not in verdicts:
                    sym = loaded[inst].symbol if inst in loaded else inst
                    verdicts[inst] = member_data(sym, rows, registry=reg,
                                                 records=recs.get(sym, ()),
                                                 usd_leg=leg, policy=pol)
                return verdicts[inst]
        except Exception as exc:      # named, never silent (R4 (b))
            data_of, data_policy = None, (f"NOT CHECKED: {type(exc).__name__}: "
                                          f"{exc}"[:200])
    elif DATA_POLICY not in DATA_POLICIES:
        raise ValueError(f"DATA_POLICY {DATA_POLICY!r} not in {DATA_POLICIES}")

    book, excluded = held_book_members(
        registry, frozen, scores,
        series_of=series_of,
        cost_of=lambda inst: SIDE_COST_BY_CLASS.get(asset_class_of(inst) or ""),
        symbol_of=research_symbol, voided=void, data_of=data_of,
        data_out=data)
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
              "data": data, "data_policy": data_policy,
              "voided": sorted(void),
              "basis":"full-history replay via t0_parity._rule_signals "
                       "over the newest ADJUSTED cached source "
                       "(adjusted_source.resolve, CL-279) of each instrument's "
                       "DECLARED research series (t0_parity.research_symbol, "
                       "CL-147); weight = latest declared running score "
                       "(13A); absences, ambiguous zeros and negatives "
                       "excluded (held_book.py)"}
    return book, report


#: The decay-CANDIDATE causes g5 counts: a falling score with no dial crossed
#: (decay_monitor, routed to T-R14) and the drawdown-envelope cause. A T-R14
#: or refused-mean RETIREMENT lesson is an OUTCOME, not a candidate: it is
#: what IMPLEMENTED looks like, so counting it too would count a fade twice.
FADE_CAUSES = ("none crossed", "drawdown outside")


def fade_rate_for(edge_class: str, lessons_rows: Sequence[Mapping], *,
                  registry: Sequence[Mapping] = (),
                  resolutions: Sequence[Mapping] = ()
                  ) -> Tuple[Optional[float], str]:
    """g5's historical fade rate per edge class from RESOLVED decay
    lessons — the share of the class's resolved decay conditions that were
    IMPLEMENTED as a retirement. None with its reason until any exist.

    F17 / CL-1138, three readings the estate's own writers require:
      * the CLASS: a lesson row carries `strategy_id` and neither
        `edge_class` nor `family` (decay_monitor, forward_judge), so the
        class is joined through `registry` (the tester registry's live
        rows, `family`); a row that names its own class is read on it.
      * RESOLVED: a row is written `resolved: False` and never updated; it
        closes by a RESOLUTION event row or a `lesson_resolutions.jsonl`
        row (`resolutions`), folded by `lesson_resolution.fold_closures`.
        A rule closure carries no resolution: resolved, not implemented.
      * the UNIT is a CONDITION, (strategy_id, cause), not a lesson id:
        the monitor files a new id each day a condition persists (CL-1240),
        so ids count filing days. A condition is implemented if any of its
        lessons is; else resolved when its latest-dated lesson is closed.
        A row with no strategy_id is its own condition."""
    from adaptive_apex.testing.lesson_resolution import fold_closures
    fam = {str(r.get("strategy_id")): str(r.get("family") or "")
           for r in registry if r.get("strategy_id")}
    conds: Dict[object, List[Mapping]] = {}
    n = 0
    # (a synthetic id only gives an id-less row a place in the fold)
    rows_in = [({"lesson_id": f"#row{k}", **r} if "lesson_id" not in r
                and r.get("event") != "RESOLUTION" else r)
               for k, r in enumerate(lessons_rows)]
    for k, r in enumerate(fold_closures(rows_in, resolutions).values()):
        if not str(r.get("cause", "")).startswith(FADE_CAUSES):
            continue
        sid = r.get("strategy_id")
        cls = str(r.get("edge_class") or r.get("family")
                  or (fam.get(str(sid), "") if sid is not None else ""))
        if cls != edge_class:
            continue
        n += 1
        key = (str(sid), str(r.get("cause"))) if sid is not None else ("#", k)
        conds.setdefault(key, []).append(r)
    impl, resolved = 0, 0
    for rows in conds.values():
        if any(str(r.get("resolution", "")).upper() == "IMPLEMENTED"
               for r in rows if r.get("resolved")):
            impl += 1
            resolved += 1
        elif max(rows, key=lambda r: str(r.get("date", ""))).get("resolved"):
            resolved += 1
    if not resolved:
        return None, (f"UNMEASURED: {n} decay lesson(s) on {len(conds)} "
                      f"condition(s) for edge class {edge_class!r}, 0 "
                      "resolved — no matured forward outcome yet (addendum "
                      "308); not a rate of zero")
    return impl / resolved, (f"{impl} of {resolved} resolved decay "
                             f"condition(s) for {edge_class!r} implemented as "
                             f"retirement ({n} lesson(s) on {len(conds)} "
                             "condition(s))")
