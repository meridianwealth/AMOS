"""Backfill: measured baselines from the ledgers' OWN dated history.

H16 requires deadlines "from the first phase's MEASURED distribution".
The first phase already happened — the loops' ledgers carry weeks of
dated rows — so waiting twenty nights to re-measure what the record
already holds would be discarding evidence. This module derives:

* ALIVE cadence baselines: the gaps (in days) between consecutive dated
  rows of each wired artifact — the artifact's own measured update
  cadence. Grade D: derived from data, dataset = the artifact itself,
  named on every seeded stage.
* PRODUCTIVE chart baselines: per-day row counts from each dated jsonl —
  the store's own daily activity history.

HONESTY RULES:
* a store whose history yields fewer than the 20-observation floor seeds
  what it has and STAYS UNMEASURED — backfill never invents the balance;
* backfill runs ONCE per store (marker in the seeded payload); re-running
  is a no-op, so history is never double-counted;
* seeded samples are marked ``backfilled_from`` so a reader can tell a
  measured-live baseline from a measured-history one.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import re
from typing import Dict, List, Optional

from adaptive_apex.runtime import durable_replace as _dr

from .checkers.alive import AliveBaselines
from .monitors import WIRINGS, MonitorContext

_DATE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")

#: Fields tried, in order, for a row's date.
DATE_FIELDS = ("cycle_on", "occurred_at", "recorded_on", "screened_on",
               "period_end", "data_date", "verified_on", "captured_on",
               "date", "run_on", "admitted_on", "first_attempt_on")

BACKFILL_MARKER = "backfill_done.json"


def _row_date(row: dict) -> Optional[str]:
    for f in DATE_FIELDS:
        v = row.get(f)
        if isinstance(v, str):
            m = _DATE.search(v)
            if m:
                return m.group(1)
    return None


def _dates_of(ctx: MonitorContext, rel: str) -> List[str]:
    """Sorted ISO dates found in a store's rows (jsonl or json-with-rows)."""
    dates: List[str] = []
    if rel.endswith(".jsonl"):
        rows = ctx.jsonl(rel, limit=60000) or []
    else:
        d = ctx.json(rel)
        rows = []
        if isinstance(d, dict):
            for key in ("rows", "records", "entries", "verdicts", "nodes"):
                if isinstance(d.get(key), list):
                    rows = d[key]
                    break
    for r in rows:
        if isinstance(r, dict):
            dt = _row_date(r)
            if dt:
                dates.append(dt)
    return sorted(dates)


def backfill(ctx: MonitorContext) -> Dict[str, int]:
    """Seed baselines from history. Idempotent via marker. Returns
    stage/chart -> seeded sample count."""
    marker_path = os.path.join(ctx.health_root, BACKFILL_MARKER)
    done: Dict[str, str] = {}
    if os.path.exists(marker_path):
        with open(marker_path, encoding="utf-8") as fh:
            done = json.load(fh)

    seeded: Dict[str, int] = {}
    alive = AliveBaselines(root=ctx.health_root)

    for no, w in sorted(WIRINGS.items()):
        if not w.artifact or not w.artifact.endswith((".json", ".jsonl")):
            continue    # binary artifacts (the scorecard workbook) carry
            # no row dates to backfill from
        stage = f"c{no:02d}.{os.path.basename(w.artifact)}"
        if stage in done:
            continue
        dates = _dates_of(ctx, w.artifact)
        if len(dates) < 2:
            done[stage] = "insufficient history"
            continue
        # ALIVE: gaps between consecutive DISTINCT dates = measured
        # update cadence in days (0-gaps within a day are collapsed —
        # the cadence question is between-update spacing).
        distinct = sorted(set(dates))
        gaps = []
        for a, b in zip(distinct, distinct[1:]):
            da = _dt.date.fromisoformat(a)
            db = _dt.date.fromisoformat(b)
            gaps.append(float((db - da).days))
        for g in gaps:
            alive.record(stage, g)
        seeded[stage] = len(gaps)
        done[stage] = f"backfilled_from={w.artifact} n={len(gaps)}"

        # PRODUCTIVE: rows per day as chart history. Appended DIRECTLY —
        # chart_point's one-point-per-day gate is for live runs; a
        # backfill is many historical days inside one run.
        chart = f"c{no:02d}.rows_per_day"
        if chart not in done:
            counts: Dict[str, int] = {}
            for dt in dates:
                counts[dt] = counts.get(dt, 0) + 1
            base = ctx._charts.setdefault(chart, [])
            for day in sorted(counts):
                base.append(float(counts[day]))
            _dr.write_text(ctx._chart_path, json.dumps(ctx._charts), encoding="utf-8")   # F98 / CL-1418: whole or not at all
            seeded[chart] = len(counts)
            done[chart] = f"backfilled_from={w.artifact} n={len(counts)}"

    os.makedirs(ctx.health_root, exist_ok=True)
    _dr.write_text(marker_path, json.dumps(done, indent=1, sort_keys=True), encoding="utf-8")
    return seeded
