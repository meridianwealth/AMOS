"""Resolvers: GROUNDED's window onto the estate's REAL record stores.

Each resolver answers "does this record exist, what does it hold, when" for
one store. Read-only by construction — they open files and never write.

Stores wired at build (2026-09-04), chosen because they are the money/ruling
paths GROUNDED must cover in full (H17):
* screening verdicts — data/prospecting/screen_buckets.json (a Sharia
  eligibility claim that cites a verdict which does not exist is a
  compliance hallucination, the worst kind);
* the KC4 trial pool — data/trials/kc4_pool.jsonl (a deflated score citing
  an unregistered trial is the uncounted-trial defect).
Other stores join by writing a resolver here; the seam is the Resolver
callable, not this list.
"""

from __future__ import annotations

import json
import os
from typing import Dict, Optional

from .checkers.grounded import RecordView


def screen_verdict_resolver(path: str = "data/prospecting/screen_buckets.json"):
    """Record id = instrument (e.g. 'BTC-USD'). Timestamps are dates mapped
    to ordinals by the caller's convention (ISO date string order is the
    record's own ordering; we expose the raw date and no clock is read)."""
    verdicts: Dict[str, dict] = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        for v in data.get("verdicts", []):
            verdicts[v["instrument"]] = v

    def resolve(record_id: str) -> RecordView:
        v = verdicts.get(record_id)
        if v is None:
            return RecordView(exists=False)
        return RecordView(exists=True, fields=dict(v), record_ts=None)
    return resolve


def kc4_pool_resolver(path: str = "data/trials/kc4_pool.jsonl"):
    """Record id = the trial's id field. One row per registered trial."""
    rows: Dict[str, dict] = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                rid = str(row.get("trial_id") or row.get("id")
                          or row.get("strategy_id") or "")
                if rid:
                    rows[rid] = row

    def resolve(record_id: str) -> RecordView:
        row = rows.get(record_id)
        if row is None:
            return RecordView(exists=False)
        return RecordView(exists=True, fields=dict(row), record_ts=None)
    return resolve
