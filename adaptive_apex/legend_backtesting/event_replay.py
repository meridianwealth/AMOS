from __future__ import annotations

from typing import Iterable, Iterator


class HistoricalEventReplay:
    """
    Pure historical event feeder.

    Owns:
    - storing historical rows
    - chronological iteration

    Does not own:
    - strategy logic
    - execution logic
    - metrics
    """

    def __init__(self, rows: list[dict], sort_by_ts: bool = True):
        self.rows = list(rows)
        if sort_by_ts:
            self.rows.sort(key=lambda r: str(r.get("ts", "")))

    def stream(self) -> Iterator[dict]:
        for row in self.rows:
            yield row