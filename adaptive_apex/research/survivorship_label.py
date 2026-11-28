"""WHERE DID THIS INSTRUMENT COME FROM, AND HOW MUCH CAN THAT INFLATE ITS REPLAY? The selection label
every point-in-time replay carries.

F199 / CL-58, survivorship, RULED option (b) by Hussain (*"recommendation taken for
f87-1,58,722,737-h1"*, ledger note abc46336, bound in addendum 1316): every replay row carries its
selection label and its family's measured bound. Beside it, for the four trend families on US
equities, a point-in-time companion replay (built separately). Record-only (CL-721 "a"). The
judge-holdout discount was NOT ruled and is not opened here.

THE LABEL (design: research/R-F199-pit-replay-proofs.md Part 3, step 3c):
  * `selection` is read from the instrument's asset class (`data_vendors.routing.asset_class_of`),
    never declared by the caller:
      - INDEX_TODAY: an equity, admitted through `catalogue_discovery` from today's certified-index
        snapshot;
      - LISTED_TODAY: crypto, from the venue's listing feed;
      - HAND: an fx cross, from the hand file.
  * `selection_reading` is `hold_selection.read(instrument, window_start)`, reused.
  * `survivorship_bound` is the family's measured inflation, NOW - PIT, at the pre-registered
    delisting haircut delta = -0.30 (`artifacts/f199_cl58_survivorship/run1.json`, commit bc727ede).
    It applies to INDEX_TODAY equities in the six measured families. Everywhere else it is None,
    with the reason. **R4 clause (c): an unmeasured bound is never a zero.**

BOUNDS is a pinned table, never read from the artifact at run time. A release carries no
artifacts, and a figure read at run time can change under a reader.
`tests/test_f199_survivorship_label.py` re-derives the table from the committed artifact, so the two
cannot drift. It describes the candidate it was MEASURED on, `rs.GRIDS[fam][1]` at bc727ede. A
replay of another candidate reads the bound with that stated.
"""
from __future__ import annotations

from typing import Mapping, Optional

INDEX_TODAY, LISTED_TODAY, HAND = "INDEX_TODAY", "LISTED_TODAY", "HAND"
ARTIFACT = "artifacts/f199_cl58_survivorship/run1.json"
ARTIFACT_COMMIT = "bc727ede"
DELTA = -0.30          # the pre-registered decision delta of step 3a (a9173084)
UNMEASURED = "unmeasured: no point-in-time roster"

#: family -> (NOW - PIT Sharpe, CI low, CI high), at DELTA, derived from data (ARTIFACT, its
#: 'S1|-0.3' results). Re-derived from the artifact by the test, never edited by hand.
BOUNDS: Mapping[str, tuple] = {
    "breakout": (0.1275, 0.1002, 0.1557),
    "ma_cross": (0.1439, 0.1157, 0.1715),
    "ma_crossover": (0.139, 0.1119, 0.1664),
    "rsi_reversion": (0.0775, 0.0544, 0.1001),
    "stretch_reversion": (0.0607, 0.0384, 0.0822),
    "ts_momentum": (0.1499, 0.1218, 0.1781),
}


def selection_of(instrument: str) -> str:
    from adaptive_apex.data_vendors.routing import CRYPTO, FX, asset_class_of
    cls = asset_class_of(instrument)
    return LISTED_TODAY if cls == CRYPTO else HAND if cls == FX else INDEX_TODAY


def bound(family: str, selection: str) -> dict:
    """The measured bound, or None with its reason. Never a zero standing in for no measurement."""
    if selection != INDEX_TODAY:
        return {"value": None, "reason": f"{UNMEASURED} for {selection} (the measurement covered "
                                         "US equities on the S&P roster only)"}
    b = BOUNDS.get(family)
    if b is None:
        return {"value": None, "reason": f"{UNMEASURED}: the measurement did not run {family}"}
    return {"value": b[0], "ci": [b[1], b[2]], "arm": "NOW - PIT", "delta": DELTA,
            "artifact": ARTIFACT, "commit": ARTIFACT_COMMIT,
            "measured_on": "rs.GRIDS[family][1] at bc727ede, S&P 500 point-in-time roster"}


def label(family: str, instrument: str, window_start: Optional[str], *,
          root: Optional[str] = None) -> dict:
    """The block's selection label. Never raises: a failed read is the label's own state."""
    out = {"selection": None, "selection_reading": None, "survivorship_bound": None}
    try:
        sel = selection_of(instrument)
        out["selection"] = sel
        out["survivorship_bound"] = bound(family, sel)
        from adaptive_apex.research import hold_selection as hs
        r = hs.read(instrument, window_start, root=root)
        out["selection_reading"] = {"basis": r.basis, "admitted_on": r.admitted_on,
                                    "reason": r.reason}
    except Exception as exc:                                    # noqa: BLE001
        out["error"] = f"{type(exc).__name__}: {exc}"[:300]
    return out
