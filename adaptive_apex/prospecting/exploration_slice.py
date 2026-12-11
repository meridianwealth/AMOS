"""The exploration slice — the ratified formula that lets the daemon
sample the table's picks so the cutover comparison stays measurable.

RATIFIED by Hussain 2026-09-04 ("okay approving the formula") after the
full derivation chain: measured inputs (772 visits/day, 0.59 screen
reach, incumbent yield 0.567), the precision floor, a 400-seed decision
simulation showing accuracy saturates by ~3% while regret grows
linearly, and a break-test that forced two amendments (the below-floor
refusal; the rank-order draw). Amends the cutover pre-registration —
KC4-counted as a phase re-ruling, registered pre-outcome.

THE FORMULA (constants are the ruling's, not this module's):
    slice = N_FLOOR / (visits_per_day x phase_days x screen_reach)
* **N_FLOOR = 384** — worst-case-variance attempts for a +-5-point read:
  1.96^2 x 0.25 / 0.05^2. Worst case deliberately: the table arm's true
  yield is unknown.
* **Inputs are measured, never assumed**: visits/day and screen reach
  from the daemon's own cell ledger; phase days from the boundary
  calendar. Yield NEVER enters — results cannot steer their own sample
  size (the attack that failed).
* **Frozen within a phase, re-derived at each boundary.**
* **Rank-order draw**: slice instruments are the table's TOP rows not in
  the incumbent universe — measuring what the table actually recommends,
  not a flattering subset.
* **Refuse below floor**: at the boundary, a table arm under N_FLOOR
  attempts is UNMEASURED and the comparison DEFERS (the R-CL-25
  posture) — a throughput stall becomes a wait, never a wrong verdict.

ATTRIBUTION IS STRUCTURAL: slice instruments are table-only by
construction, so every episode on them belongs to the table's arm with
no tagging to trust.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping, Sequence

N_FLOOR = 384          #: 1.96^2 x 0.25 / 0.05^2 — the ruling's number
DEFAULT_PHASE_DAYS = 21


class SliceMisuse(Exception):
    pass


#: F330 / CL-1435: what reads the slice, said on the file it writes. Measured
#: 2026-12-11 (research/R-CL1411-1435-shadow-slice.md, route step 4): no code
#: reads `slice_fraction` or `instruments`; the boundary step reads `n_floor`
#: and the P-R40 `arms` (CL-1412). The daemon draws no table sample, which is
#: a leftover for the sitting, never built here.
CONSUMER_NOTE = ("no reader of slice_fraction or instruments: the creation "
                 "daemon draws no table sample (a sitting's leftover, F330); "
                 "the boundary step reads n_floor and the P-R40 arms")


def slice_fraction(*, visits_per_day: float, phase_days: float,
                   screen_reach: float) -> float:
    """The ratified formula. Capped at 0.25 — a slice needing a quarter
    of the daemon is a throughput problem to report, not to absorb."""
    if min(visits_per_day, phase_days, screen_reach) <= 0:
        raise SliceMisuse("all three inputs must be positive and measured")
    return min(0.25, N_FLOOR / (visits_per_day * phase_days * screen_reach))


def measured_throughput(bg_progress_path) -> Mapping[str, float]:
    """visits/day and screen reach from the daemon's own 1d cell rows —
    the formula's only live inputs, both exogenous to yield.

    F330 / CL-1435: a visit's DAY is the row's own run stamp `t`. The day
    was read from the cell key's last token on cells of three pipes or more,
    but a 1d cell is `INSTRUMENT|family|<data date>` (two pipes, and that
    date is the data window's, 2022 onwards), and every three-pipe cell is
    intraday and skipped first: no day was ever counted, and the divisor was
    the fallback 8 (52,517 visits a day on 2026-12-11 against 3,914 by the
    stamp; research/R-CL1411-1435-shadow-slice.md section 1). A row with no
    `t` (written before the stamp existed) is counted and left out of the
    rate; with no stamped row at all this REFUSES rather than divide by a
    constant (R4 clause (c): a fallback is not a measurement)."""
    days = set()
    visits = screened = no_stamp = 0
    p = Path(bg_progress_path)
    from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-544
    with open(p, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh, str(p)):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError:      # a torn row is no visit (CL-544)
                continue
            cell = row.get("cell", "")
            if "|@" in cell or not cell:
                continue
            t = str(row.get("t") or "")
            if not t[:4].isdigit():
                no_stamp += 1
                continue
            days.add(t[:10])
            visits += 1
            if row.get("outcome", "").startswith(("screen:", "judged:",
                                                  "pilot:")):
                screened += 1
    if not days:
        raise SliceMisuse(
            f"{p}: no 1d visit carries a run stamp `t` ({no_stamp} without "
            "one): visits a day are UNMEASURED, and no constant stands in")
    return {"visits_per_day": visits / len(days),
            "screen_reach": screened / max(1, visits),
            "days": float(len(days)), "rows_without_stamp": float(no_stamp)}


def build_slice(*, table_path, universe_yaml_path, bg_progress_path,
                out_path, phase_days: float = DEFAULT_PHASE_DAYS,
                as_of: str) -> Mapping:
    """Write the slice file the daemon consumes: the table's top rows
    not already in the incumbent universe, rank order, with the formula's
    full working shown (R1)."""
    import yaml
    table = json.loads(Path(table_path).read_text(encoding="utf-8"))
    universe = yaml.safe_load(Path(universe_yaml_path
                                   ).read_text(encoding="utf-8"))
    incumbent = {str(s.get("symbol", "")).upper()
                 for specs in universe.values() for s in specs}
    tp = measured_throughput(bg_progress_path)
    frac = slice_fraction(visits_per_day=tp["visits_per_day"],
                          phase_days=phase_days,
                          screen_reach=tp["screen_reach"])
    ranked = []
    for row in table.get("rows", []):  # table rows are already rank-ordered
        research = row["instrument"]
        # BREAK-TEST FIX (found on first live build): table instruments
        # carry trading names (APT-USD) while the incumbent universe
        # carries vendor forms (APT-USD.CC) — comparing raw strings let
        # already-hunted cryptos leak in as "table-only", which would
        # have corrupted the arm attribution. Membership is checked over
        # every vendor form the name could take.
        forms = {research.upper(), research.upper() + ".CC",
                 research.upper() + ".US"}
        if not (forms & incumbent):
            ranked.append(research)
    n_instruments = max(1, round(frac * tp["visits_per_day"] * phase_days
                                 / max(1.0, phase_days)))  # per-pass count
    payload = {
        "as_of": as_of, "slice_fraction": round(frac, 4),
        "consumer": CONSUMER_NOTE,
        "n_floor": N_FLOOR, "phase_days": phase_days,
        "measured": {k: round(v, 3) for k, v in tp.items()},
        "instruments": ranked[:max(n_instruments, 3)],
        "attribution": ("table arm by construction — these instruments "
                        "are not in the incumbent universe"),
        "refusal": (f"boundary comparison DEFERS as UNMEASURED below "
                    f"{N_FLOOR} table-arm attempts"),
        "basis": ("ratified formula 2026-09-04; inputs measured from the "
                  "daemon's own ledger; yield never enters"),
    }
    # F330 / CL-1435: keys this formula does not write are KEPT as they are
    # (the P-R40 arms CL-1412 writes, `arms` and `arms_measured_on`, read
    # by the next boundary's step before it measures them again).
    from adaptive_apex.runtime import durable_replace as _dr
    out = Path(out_path)
    try:
        old = json.loads(out.read_text(encoding="utf-8")) if out.exists()             else {}
    except ValueError:
        old = {}
    merged = {k: v for k, v in old.items() if k not in payload}
    merged.update(payload)
    _dr.write_text(out, json.dumps(merged, indent=2, sort_keys=True),
                   encoding="utf-8")
    return merged
