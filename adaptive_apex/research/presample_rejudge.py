"""CL-41 (i)'s second re-judgement route: the WHOLE judge, once, on a frozen
pre-sample block — every look counted, written where the judge writes.

F70 `DATA-GAP-OPEN-ITEMS` (CL-212; ledger addendum 665, Hussain "yes",
2026-10-12): *"the re-judgement runs the whole judge, only on data that did
not select the cell: a new-calendar block sized at the registered Sharpe 1.0
(2.71 years), or a frozen pre-sample block with the configuration fixed and
the boundary fixed by date; every look is a counted trial."*

THE GAP, NAMED (R3). The fold ranked 9 tier-1 near-misses — cells that passed
every door and KC4 except sample sufficiency — and nothing could re-judge one:
the forward route waits on years of calendar (643 (2)), and the pre-sample
route had neither data (the cache began at `market_data.DEFAULT_START`, 1990)
nor a judge path that would honour it (`holdout_discipline` knew only the
forward retry, and its 642 floor would have clamped any pass). F70 sources
the blocks (`series/presample.py`) and teaches the discipline the ruled case
(`holdout_discipline.PRESAMPLE_RETRY`). This module selects the cells and
assembles everything the loop's judge needs, from the loop's own records.

THE JUDGE IS THE LOOP'S. `scripts/run_presample_rejudge.py` calls
`loop_background.judge_survivor` itself — the eight doors, SPA, the creation
score — never a copy, with:

* the CONFIGURATION FIXED: the family's grid point the loop judges,
  `rs.GRIDS[family][1]` (the loop's own choice at its candidate line);
* the COST the loop charges today: `prepare_instrument`'s own cell, in a
  sandbox (the F10 order lives inline there, pinned by source tests, so it is
  CALLED, never re-stated);
* the regime labels by the loop's labeller on the block, and the trips
  measured from the fixed rule's positions on the block (the loop measures
  them on the series it judges; on the block, the block is that series);
* `PRESAMPLE_RETRY` as the discipline, so 642's same-data floor does not
  clamp, and the look is a new strategy id spawned and a new held-out batch,
  both registered in the LIVE trial pool before any statistic is read.

ONE LOOK PER CELL PER BLOCK. A cell already re-judged on a pre-sample block
(a row in either store whose discipline is `PRESAMPLE_RETRY`) is never
re-judged on it again: a second read of the same block is 642's re-read.

WHAT IS NOT DONE HERE. A pass is written to `bg_passes.jsonl` exactly as the
loop writes one, and from there it takes the estate's existing path
(screening, the tester's intake, T2's pricing); this module promotes nothing.

DETERMINISM. Pure selection and assembly; the driver carries the run date.
"""

from __future__ import annotations

import os
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import holdout_discipline as hd
from adaptive_apex.research import required_depth as rd
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)

STATE_DIR = os.path.join("data", "loop_state")
PASSES = os.path.join(STATE_DIR, "bg_passes.jsonl")
FAILURES = os.path.join(STATE_DIR, "bg_failures.jsonl")
SUFFIX = "-PRE"


def _rows(root: str) -> Tuple[List[dict], List[dict]]:
    return (list(rd.read_jsonl(os.path.join(root, PASSES))),
            list(rd.read_jsonl(os.path.join(root, FAILURES))))


def cell_rows(rows: Iterable[Mapping], *, instrument: str, family: str,
              interval: str) -> List[dict]:
    return [dict(r) for r in rows
            if r.get("instrument") == instrument and r.get("family") == family
            and (r.get("interval") or "1d") == interval]


def already_presampled(rows: Iterable[Mapping]) -> bool:
    for r in rows:
        d = r.get("holdout_discipline")
        if isinstance(d, Mapping) and d.get("decision") == hd.PRESAMPLE_RETRY:
            return True
    return False


def targets(root: str = ".", *, blocks: Mapping[str, object],
            tier1_only: bool = True,
            seams: Optional[Mapping[str, object]] = None) -> List[dict]:
    """The judged SHORT cells a block can serve, tier 1 first (the fold's
    ranking): each with its prior rows, block, seam and why it is or is not
    run. `seams` (CL-285) maps instrument -> `series.presample.Seam`, the
    block read against the loop series NOW; a block whose seam may not be
    judged is skipped by the seam's name."""
    from adaptive_apex.research import data_gaps as gaps
    passes, fails = _rows(root)
    return targets_from_rows(gaps._sufficiency_failures(fails), passes + fails,
                             blocks=blocks, seams=seams, tier1_only=tier1_only)


def targets_from_rows(sufficiency_failures: Iterable[Mapping], allrows: Sequence[Mapping],
                      *, blocks: Mapping[str, object],
                      seams: Optional[Mapping[str, object]] = None,
                      tier1_only: bool = True) -> List[dict]:
    """`targets` over rows already read: `sufficiency_failures` is
    `data_gaps._sufficiency_failures`' list, `allrows` every judged row."""
    seams = seams or {}
    out = []
    for f in sufficiency_failures:
        if tier1_only and not f["near_miss"]:
            continue
        if f["interval"] != "1d":
            # F70 / CL-816 (i): an intraday tier-1 cell is LISTED, never run, and
            # never handed the instrument's DAILY block. Before, a bare `continue`
            # dropped it without a word.
            out.append({"strategy_id": f["strategy_id"], "instrument": f["instrument"],
                        "family": f["family"], "near_miss": f["near_miss"],
                        "calendar_multiple": f["calendar_multiple"],
                        "block": None, "seam": None, "prior_rows": [],
                        "skip": (f"no intraday pre-sample block at {f['interval']}: "
                                 "CL-816 (i), NOT BUILT (US 1m from 2004 would serve it; "
                                 "FX 1m is another feed and never can)")})
            continue
        blk = blocks.get(f["instrument"])
        seam = seams.get(f["instrument"])
        prior_rows = cell_rows(allrows, instrument=f["instrument"],
                               family=f["family"], interval="1d")
        state = getattr(blk, "state", None)
        why = None
        if blk is None:
            why = "no pre-sample block fetched"
        elif state != "ELIGIBLE":
            why = f"block {state} ({getattr(blk, 'years', 0):.2f} years)"
        elif seam is not None and not seam.may_judge:
            why = f"seam {seam.verdict}: {seam.reason}"
        elif already_presampled(prior_rows):
            why = "already re-judged on this block (one look per cell per block)"
        out.append({"strategy_id": f["strategy_id"], "instrument": f["instrument"],
                    "family": f["family"], "near_miss": f["near_miss"],
                    "calendar_multiple": f["calendar_multiple"],
                    "block": blk, "seam": seam, "prior_rows": prior_rows, "skip": why})
    return sorted(out, key=lambda t: (not t["near_miss"],
                                      t["calendar_multiple"] or 1e9))


def decision_for(t: Mapping) -> hd.HoldoutDecision:
    blk = t["block"]
    prior = hd.read_prior(t["prior_rows"])
    return hd.presample_decision(prior, block_first=blk.first,
                                 block_last=blk.last, boundary=blk.boundary,
                                 seam=t.get("seam"))


def fixed_rule_trips(series: Sequence[Tuple[str, float]], fn, candidate,
                     warmup: int, labels: Mapping) -> float:
    """COMPLETED round trips per bar of the FIXED rule over the block's
    DEVELOPMENT span: the unit `judge_survivor`'s `trips` is read in
    (`cost_sr = trips x bars_per_year x cost`, `cost` a round trip), and the
    figure the live loop hands it since F198.

    F240 / CL-895 (2026-11-20, session A4; research/R-CL895-pilot-unit-other-
    callers.md): ~~position FLIPS per bar over the WHOLE block, holdout
    included, and ~~`default`~~ (the flips-unit `loop_background.TURNOVER`
    table) when the rule never moved~~. Flips are two per round trip for a
    long/flat rule, so the judge's cost door read about twice the charged
    cost (measured 1.87x to 2.10x on the four recorded re-judgements). A rule
    with no completed trip in its development span reads 0.0, the true count,
    never a table's figure. One copy: `pilot_test.dev_trips_per_bar`."""
    from adaptive_apex.research.pilot_test import dev_trips_per_bar
    return dev_trips_per_bar(series, fn, candidate, warmup=warmup,
                             labels=labels)


def effect_for(progress_rows: Iterable[Mapping], *, instrument: str,
               family: str, effects: Mapping[str, str]) -> Optional[str]:
    """The effect the original cell ran, read from the loop's own progress
    rows (cell key `SYM|effect|@iv`), checked against the effect map."""
    for r in progress_rows:
        cell = str(r.get("cell") or "")
        parts = cell.split("|")
        if (len(parts) >= 2 and parts[0] == instrument
                and r.get("family") == family
                and str(r.get("outcome") or "").startswith("judged")
                and effects.get(parts[1]) == family):
            return parts[1]
    cands = [e for e, f in effects.items() if f == family]
    return cands[0] if len(cands) == 1 else None
