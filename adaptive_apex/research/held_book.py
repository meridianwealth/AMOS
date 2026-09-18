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
strategy, so the two cannot drift silently. Series preference (adjusted
`ohlcv` over raw `daily`) follows R-A1 as `measure_strategy_metrics.
_series` does.

DETERMINISM: pure over the rows and series given; no clock; no randomness.
"""

from __future__ import annotations

import csv
import json
import pathlib
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS, asset_class_of
from adaptive_apex.testing.t0_parity import _rule_signals


def load_adjusted_series(instrument: str, cache_dir) -> List[Tuple[str, float]]:
    """(date, close) rows: adjusted_close from `<sym>_ohlcv.csv` where it
    exists (R-A1: split-corrected), else the raw `<sym>_daily.csv` value."""
    safe = instrument.replace("/", "-").replace(".", "_")
    cache = pathlib.Path(cache_dir)
    ohlcv = cache / f"{safe}_ohlcv.csv"
    out: List[Tuple[str, float]] = []
    if ohlcv.exists():
        with ohlcv.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                v = r.get("adjusted_close") or r.get("close")
                try:
                    out.append((r["date"], float(v)))
                except (KeyError, TypeError, ValueError):
                    continue
        if out:
            return sorted(out)
    daily = cache / f"{safe}_daily.csv"
    if daily.exists():
        with daily.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try:
                    out.append((r["date"], float(r["value"])))
                except (KeyError, TypeError, ValueError):
                    continue
    return sorted(out)


def replay_daily_returns(family: str, params: Mapping,
                         series: Sequence[Tuple[str, float]],
                         cost_side: float) -> Tuple[Dict[str, float], float]:
    """{date: net daily return} and the final net equity, by the SAME
    accumulation as measure_strategy_metrics.measure (pinned by test)."""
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
                      series_of, cost_of) -> Tuple[list, dict]:
    """The book: [(strategy_id, {date: ret}, weight)] for every admitted
    strategy with a declared positive score, frozen params and a series;
    plus the excluded with reasons."""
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
            excluded[sid] = f"no cached series for {inst!r}"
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
    book, excluded = held_book_members(
        registry, frozen, scores,
        series_of=lambda inst: load_adjusted_series(inst, cache),
        cost_of=lambda inst: SIDE_COST_BY_CLASS.get(asset_class_of(inst) or ""))
    report = {"members": [(sid, len(r), w) for sid, r, w in book],
              "excluded": excluded, "admitted": len(registry),
              "basis": "full-history replay via t0_parity._rule_signals "
                       "over cached adjusted closes; weight = latest "
                       "declared running score (13A); absences, ambiguous "
                       "zeros and negatives excluded (held_book.py)"}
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
