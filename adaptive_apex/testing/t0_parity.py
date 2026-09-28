"""T0 — the shadow parity runner. The strategy must COMPUTE correctly
live: signals recomputed from fresh data must match the frozen spec bar
for bar, and yesterday's recorded signals must still be true today.

**WHAT PARITY MEANS HERE, AND WHY (design choice, traced):** in this
estate the creation loop and the runtime share one rule implementation,
so naively recomputing "both paths" would compare a function with
itself and prove nothing. The parity risks that are REAL are drift:

1. **Recipe drift** — the spec hash recomputed from the pool's spawn
   registration must equal the hash frozen at intake; and the runtime
   PARAMS (frozen into the T0 record on first sight, from the family
   convention the daemon spawned with) must equal the frozen copy —
   so a later edit to a convention table cannot silently re-parameterise
   a running strategy.
2. **Data revision** — the vendor restating a close flips yesterday's
   signal retroactively. Each run recomputes the last K bars' signals
   and diffs them against the signals RECORDED on previous runs for the
   same dates; any flip is a parity defect (filed against the runner
   and the data, never the recipe — the recipe is frozen).
3. **The new bar's signal** is computed and recorded, extending the
   streak the promotion gate will read.

R-CL-19 binds: shadow is paper-from-spawn with NO capital and NO
learning weight — this module writes no running score and simulates no
fill; a parity streak is a correctness record, not a track record.

DETERMINISM: the data date is the series' own last bar; no clock in any
decision; identical data produces identical records.
"""

from __future__ import annotations

import json
import pathlib
from typing import Mapping, Optional, Sequence

REPO = pathlib.Path(__file__).resolve().parents[2]

#: How many trailing bars are re-checked against previously recorded
#: signals each run. R1 — chosen a priori: vendor restatements land
#: within days; 30 bars covers a month of revisions while keeping the
#: check O(1) per strategy per day.
REVISION_WINDOW = 30

#: research series per registry instrument, where they differ.
SERIES_SPEC = {"ISUS": {"symbol": "SPY.US", "field": "adjusted_close"}}


class ParityDefect(Exception):
    """The live computation and the frozen record disagree."""


def _rule_signals(family: str, params: Mapping,
                  series: Sequence) -> dict:
    """date -> position signal, via the SAME registered family rules the
    spec was judged with (wired, not duplicated — R-002)."""
    if family == "buy_and_hold":
        return {d: 1 for d, _ in series}
    import scripts.run_specifications as rs
    fn = rs.SINGLE[family]
    pos, out = 0, {}
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, params, pos)
        out[series[i][0]] = int(bool(pos))
    return out


def _read_jsonl(path) -> list:
    p = pathlib.Path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in
            p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _append(path, row) -> None:
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def freeze_params(frozen_path, strategy_id: str, family: str,
                  instrument: str, params: Mapping,
                  spec_hash: str) -> Mapping:
    """First sight freezes; every later call COMPARES and refuses drift.

    The convention table a strategy was spawned from may change later —
    the frozen copy is what the strategy IS, and a mismatch is a parity
    defect, not an update."""
    for row in _read_jsonl(frozen_path):
        if row["strategy_id"] == strategy_id:
            if row["params"] != dict(params) or \
                    row["spec_hash"] != spec_hash:
                raise ParityDefect(
                    f"{strategy_id}: runtime spec drifted from the "
                    f"frozen copy (frozen {row['params']}/"
                    f"{row['spec_hash']}, offered {dict(params)}/"
                    f"{spec_hash}). The recipe is frozen; the defect is "
                    "filed against the runner and its inputs.")
            return row
    row = {"strategy_id": strategy_id, "family": family,
           "instrument": instrument, "params": dict(params),
           "spec_hash": spec_hash}
    _append(frozen_path, row)
    return row


def run_parity(parity_path, frozen_path, *, strategy_id: str,
               family: str, instrument: str, params: Mapping,
               spec_hash: str, series: Sequence,
               lessons_path=None, run_on: str = None) -> dict:
    """One strategy's parity run on one series snapshot."""
    frozen = freeze_params(frozen_path, strategy_id, family, instrument,
                           params, spec_hash)
    signals = _rule_signals(frozen["family"], frozen["params"], series)
    if not signals:
        raise ParityDefect(f"{strategy_id}: the rule produced no "
                           "signals — nothing to be in parity with")
    dates = sorted(signals)
    data_date = dates[-1]

    # data-revision check: recorded history must still be true today
    prior = {r["data_date"]: r["signal"]
             for r in _read_jsonl(parity_path)
             if r["strategy_id"] == strategy_id}
    flips = []
    for d in dates[-REVISION_WINDOW:]:
        if d in prior and prior[d] != signals[d]:
            flips.append({"date": d, "recorded": prior[d],
                          "recomputed": signals[d]})
    verdict = "PARITY_OK" if not flips else "DEFECT_DATA_REVISION"
    if flips and lessons_path is not None:
        # F20 (2026-09-28): filed through the shared rule. This id embeds the
        # DATA date, so the same lesson is re-derived on every later cycle -
        # one of them reached 88 filings.
        from adaptive_apex.testing.lesson_filing import file_lesson
        file_lesson(str(lessons_path), {
            "lesson_id": f"T0-PARITY-{strategy_id}-{data_date}",
            "kind": "REAL", "date": data_date,
            "source": "t0_parity (filed against the runner and the "
                      "data, never the recipe)",
            "strategy_id": strategy_id, "cause": "data_revision",
            "statement": (f"[REAL] {strategy_id}: {len(flips)} recorded "
                          f"signal(s) flipped on recomputation, first "
                          f"{flips[0]}")[:400]}, on=run_on or data_date)
    if data_date not in prior:
        _append(parity_path, {
            "strategy_id": strategy_id, "data_date": data_date,
            "signal": signals[data_date], "spec_hash": spec_hash,
            "verdict": verdict, "flips": flips})
    streak = sum(1 for r in _read_jsonl(parity_path)
                 if r["strategy_id"] == strategy_id
                 and r["verdict"] == "PARITY_OK")
    return {"strategy_id": strategy_id, "data_date": data_date,
            "signal": signals[data_date], "verdict": verdict,
            "flips": flips, "parity_streak": streak}
