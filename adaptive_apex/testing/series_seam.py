"""The scoring-series seam of a T1 leg: one leg, one series, at a time.

F57 / CL-813, R-F57-1 option (H) "split by purpose", built PROVISIONAL
2026-12-03 (session A1; research/R-CL813-isus-proxy-experiments.md, READY,
step 4 MET at 2b8a7885; awaiting Hussain's confirm or overturn).

THE GAP (R3). T1's state and telemetry are keyed by leg, not by series. A
leg whose scoring series changes (BH-ISUS-001: SPY.US in USD to ISUS.LSE in
GBX) would, without a seam, resume the old position (`hold_px` a USD price)
against the new series' prices, and every reader would mix the two series'
bars and trades under one key. Nothing could say "this leg's history from
here stands on another series".

WHAT THIS DOES.
* A row the engine steps on a declared scoring series carries `TAG` (the
  series' symbol). An untagged row is on the research series, as every row
  written before this build is.
* `t1_paper` re-bases a leg whose prior snapshot carries another tag: it
  replays from ADMISSION on the new series into the same store and writes
  one `REBASE` marker row to the telemetry.
* `on_current(rows)` is what a reader calls on rows it loaded: per leg, the
  NEWEST seam-bearing row (a state snapshot, a T1 trade or a marker) names the
  current series, and that leg's seam-bearing rows on any other series are
  dropped. Other shapes (period, exposure, bucket fields) pass through, and a
  leg that never re-based is returned exactly as loaded.

WHAT IT DOES NOT DO. It never deletes or rewrites a row: the old series'
path stays in the store as history and is only not READ as the current one.
It decides nothing about WHICH series a leg scores on; that is
`t0_parity.scoring_spec`, under R-F57-1.

DETERMINISM: no clock; file order is time order for an append-only store.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Mapping, Optional

#: The field a stepped row carries when it stands on a declared scoring
#: series. Absent = the research series (every row before 2026-12-03).
TAG = "scored_series"

#: The telemetry marker written once when a leg re-bases.
REBASE = "series_rebase"

#: The shapes a seam governs. A state snapshot has no `shape`.
_SEAMED = (None, "trade", REBASE)


def tag_of(row: Mapping) -> Optional[str]:
    v = row.get(TAG)
    return str(v) if v else None


def _seamed(row: Mapping) -> bool:
    return row.get("shape") in _SEAMED and bool(row.get("strategy_id"))


def current_tags(rows: Iterable[Mapping]) -> Dict[str, Optional[str]]:
    """{leg key: the series its newest seam-bearing row stands on}."""
    out: Dict[str, Optional[str]] = {}
    for r in rows:
        if isinstance(r, Mapping) and _seamed(r):
            out[str(r["strategy_id"])] = tag_of(r)
    return out


def on_current(rows: Iterable[Mapping]) -> List[Mapping]:
    """The rows a reader should read: a re-based leg's superseded-series rows
    dropped, everything else as loaded and in order."""
    rows = list(rows)
    cur = current_tags(rows)
    if all(v is None for v in cur.values()):
        return rows                      # nothing ever re-based: untouched
    return [r for r in rows
            if not (isinstance(r, Mapping) and _seamed(r))
            or tag_of(r) == cur.get(str(r["strategy_id"]))]


def rebase_marker(strategy_id: str, *, to_series: Optional[str],
                  from_series: Optional[str], prior_last_date: Optional[str]
                  ) -> dict:
    """The one telemetry row a re-base writes, so a trade reader retires the
    old series' trades even before the new series has traded."""
    return {"shape": REBASE, "strategy_id": strategy_id, TAG: to_series,
            "from_series": from_series, "prior_last_date": prior_last_date,
            "basis": ("F57 / CL-813, R-F57-1 option (H), PROVISIONAL: the leg "
                      "is replayed from admission on its scoring series")}
