"""The venue fill capture as a RUN with a record — and coverage as the
capture's own watermark, never as something inferred from the fills.

THE GAP THIS CLOSES (F72, CL-227; 2026-10-15)
---------------------------------------------
`scripts/capture_venue_telemetry.py` ran in no standing loop, so the HELD
store (`data/forward/fills_unattributed.jsonl`) stopped at 2026-08-28 while
the venue held four later fills, and the book ladder (`testing/venue_book.py`)
read UNMEASURED on every venue. Scheduling alone would not have fixed the
reader: it derived COVERAGE from the fill rows' own `captured_on`, so a cycle
that ran and found no new fill could never cover its day. A watermark read off
the data stalls whenever the data are quiet; Begoli et al. (PVLDB 14, 2021)
describe exactly this contrast — a Flink source *"without input data"* has to
*"declare [itself] as idle"*, while a Dataflow *"source node that currently
has no data to deliver will publish a watermark which continues to track
current system time"*. The RUN RECORD below is that published watermark.

WHAT A RUN RECORD IS
--------------------
One row per venue per cycle in `data/forward/fill_capture_runs.jsonl`:

    venue, captured_on (the day), captured_at (the UTC instant the venue was
    asked), status OK | UNREACHABLE | NO_CREDENTIALS, n_read, n_held_new,
    n_attributed, lookback_days (None = the venue's whole history),
    window_start (what the venue was asked from), error (the TYPE only).

Credentials never appear in a row. An error's message is dropped: a venue's
error text can echo a request.

COVERAGE (R-F72-2, provisional)
-------------------------------
* The venue's watermark is the newest **OK** run's instant. A failed run or a
  run without credentials advances nothing — it says only that the venue was
  asked and did not answer.
* The fill rows' own `captured_on` remains a FLOOR, so a store written before
  run records existed still covers the days it was written on.
* A venue whose venue-side lookback is BOUNDED (IBKR: *"up to a maximum of 7
  days"*; omitted, *"only the current day is returned"* — ibind's
  transcription of the Web API reference, grade B) can lose fills between two
  OK runs further apart than the lookback. That gap is a HOLE, named with its
  bounds (R-F72-3): fills executed inside it may exist that no store holds,
  and no later capture can recover them. Kraken's `TradesHistory` is paged
  over the account's whole history, so its lookback is unbounded and it has
  no holes.

VOIDED RUNS (F72 / CL-530, R-CL530-1, provisional)
--------------------------------------------------
Until 2026-11-11 the IBKR fetcher could not fail: its provider answered a
401 or a 500 with an empty list, so a run against a logged-out gateway was
recorded OK. Those rows are never rewritten (the run record is append-only).
A VOID is appended instead, one row per run, to the void record beside the
runs (`fill_capture_voids.jsonl`), naming the run by (venue, captured_at) and
carrying the venue's OWN answer to the call that run made (the gateway log's
status for it). `read_runs` reads the runs with the voids applied: a voided OK
run reads `VOIDED` and so covers nothing, which opens R-F72-3's hole over the
hours the venue never served. A run with no matching evidence is never voided
by inference (R4 clause b): `tools/capture_voids.py` lists it UNMATCHED.

BACKFILLS (F80 / CL-280)
------------------------
A hole was permanent until 2026-11-13. A record the VENUE states over a window
it names (an IBKR Flex Activity statement with its Trades section) now closes
the part of a hole that window covers: `connectors/fill_backfill.py` parses
the statement, holds its fills through the capture's own writer and appends
one row to `fill_capture_backfills.jsonl` beside the runs; `coverage_for`
takes those windows off the holes. A backfill never moves the watermark.

DETERMINISM: `captured_on` and `captured_at` are threaded in by the caller;
nothing here reads a clock. The capture's fetchers are injected so every
rule is testable without a venue.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Mapping, Optional, Sequence
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

OK, UNREACHABLE, NO_CREDENTIALS = "OK", "UNREACHABLE", "NO_CREDENTIALS"
#: A run whose OK the venue's own evidence refutes (CL-530); read-side only.
VOIDED = "VOIDED"
#: The void record's name, beside the runs file.
VOIDS_NAME = "fill_capture_voids.jsonl"

#: The venue-side lookback each fetcher can reach, in days. None = unbounded.
#: IBKR: `/iserver/account/trades` with `days=7`, its documented maximum.
LOOKBACK_DAYS = {"kraken": None, "ibkr": 7}

#: The open start of a bounded venue's first hole: before its first OK run
#: less its lookback, nothing was ever asked for.
HOLE_OPEN_START = "1970-01-01T00:00:00Z"

#: One day of overlap when asking Kraken from the newest held instant:
#: `start` is exclusive on the timestamp, and de-duplication is by fill id,
#: so the overlap costs a page at most and can lose nothing.
KRAKEN_START_OVERLAP_S = 86_400


@dataclass(frozen=True)
class CaptureRun:
    venue: str
    captured_on: str
    captured_at: str
    status: str
    n_read: int = 0
    n_held_new: int = 0
    n_attributed: int = 0
    lookback_days: Optional[int] = None
    window_start: Optional[float] = None
    error: Optional[str] = None          # the exception TYPE only

    def as_record(self) -> dict:
        from adaptive_apex.governance.live_root import stamp_row
        return stamp_row(asdict(self))  # CL-244, addendum 717 ruling 1: every record row carries the release id


@dataclass(frozen=True)
class Coverage:
    venue: str
    covered_on: Optional[str]            # the day the watermark falls on
    covered_at: Optional[str]            # the instant (None for a floor-only cover)
    source: str                          # "run" | "fills" | "none"
    holes: tuple                         # ((from_at, to_at), ...) in ISO UTC

    def covers(self, as_of: str) -> bool:
        return self.covered_on is not None and self.covered_on >= as_of

    def hole_since(self, day: str) -> Optional[tuple]:
        """The first hole that ends on or after `day` — fills from that day
        on may be missing. A bounded venue's first hole starts at
        `HOLE_OPEN_START`, so a grant earlier than (first OK run - lookback)
        always finds it."""
        for h in self.holes:
            if h[1][:10] >= day:
                return h
        return None


# ------------------------------------------------------------------ records

def read_rows(path) -> list:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def voids_path(runs_path) -> Path:
    return Path(runs_path).with_name(VOIDS_NAME)


def apply_voids(runs: Sequence[Mapping], voids: Sequence[Mapping]) -> list:
    """`runs` with every OK row a void names read as VOIDED. Pure; the input
    rows are not mutated. A void names (venue, captured_at) exactly."""
    keys = {(str(v.get("venue", "")).lower(), str(v.get("captured_at", "")))
            for v in voids if v.get("captured_at")}
    out = []
    for r in runs:
        k = (str(r.get("venue", "")).lower(), str(r.get("captured_at", "")))
        if r.get("status") == OK and k in keys:
            r = {**r, "status": VOIDED, "voided_status": OK}
        out.append(r)
    return out


def read_runs(runs_path) -> list:
    """The run records with the void record applied — what every coverage
    reader should read (`testing/venue_book.py` does)."""
    return apply_voids(read_rows(runs_path), read_rows(voids_path(runs_path)))


def append_run(path, run: CaptureRun) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(run.as_record(), ensure_ascii=False) + "\n")


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(iso: str) -> datetime:
    return datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


# ----------------------------------------------------------------- coverage

def read_backfills(runs_path) -> list:
    """The backfill record beside the runs (F80 / CL-280)."""
    from adaptive_apex.connectors.fill_backfill import backfills_path
    return read_rows(backfills_path(runs_path))


def coverage_for(venue: str, runs: Sequence[Mapping], fills: Sequence[Mapping],
                 *, lookback_days: Optional[int] = "default",
                 backfills: Sequence[Mapping] = ()) -> Coverage:
    """The venue's watermark and its holes, from its OWN run records, less
    every window a backfill of the venue covers (F80 / CL-280).

    `lookback_days="default"` reads `LOOKBACK_DAYS[venue]`; pass None for an
    unbounded venue or an int to override (tests)."""
    if lookback_days == "default":
        lookback_days = LOOKBACK_DAYS.get(venue)
    oks = sorted((r for r in runs
                  if str(r.get("venue", "")).lower() == venue and r.get("status") == OK
                  and r.get("captured_at")),
                 key=lambda r: str(r["captured_at"]))
    holes = []
    if lookback_days is not None and oks:
        bound = timedelta(days=lookback_days)
        # the FIRST OK run reaches back `lookback_days` and no further: what
        # the venue did before that is a hole with an open start (R-F72-3)
        first = _parse(str(oks[0]["captured_at"]))
        holes.append((HOLE_OPEN_START, _iso(first - bound)))
        prev = first
        for r in oks[1:]:
            cur = _parse(str(r["captured_at"]))
            # the run at `cur` reaches back `lookback_days`; what lies between
            # the previous run and that reach was never asked for
            if cur - prev > bound:
                holes.append((_iso(prev), _iso(cur - bound)))
            prev = cur
    if backfills and holes:
        from adaptive_apex.connectors.fill_backfill import subtract
        holes = list(subtract(venue, holes, backfills))
    floor = max((str(r.get("captured_on", "")) for r in fills
                 if str(r.get("venue", "")).lower() == venue), default="") or None
    if oks:
        newest = oks[-1]
        day = str(newest["captured_at"])[:10]
        if floor is not None and floor > day:
            return Coverage(venue, floor, None, "fills", tuple(holes))
        return Coverage(venue, day, str(newest["captured_at"]), "run", tuple(holes))
    if floor is not None:
        return Coverage(venue, floor, None, "fills", tuple(holes))
    return Coverage(venue, None, None, "none", tuple(holes))


# ------------------------------------------------------------------ a cycle

def kraken_start(held: Sequence[Mapping], *, overlap_s: int = KRAKEN_START_OVERLAP_S
                 ) -> Optional[float]:
    """Where to ask Kraken from: the newest held Kraken fill's instant less
    the overlap, or None (the whole history) when nothing is held."""
    newest = None
    for r in held:
        if str(r.get("venue", "")).lower() != "kraken":
            continue
        try:
            t = float(r.get("executed_at"))
        except (TypeError, ValueError):
            continue
        newest = t if newest is None else max(newest, t)
    return None if newest is None else max(0.0, newest - overlap_s)


def _write_telemetry(telemetry_path, rows: Sequence[Mapping], have: set) -> int:
    """Append each row whose `telemetry_id` is not already in `have` (and
    add it there): one telemetry row per fill, however many cycles see it
    (F79 / CL-1145). Kraken re-returns an attributed fill every cycle, since
    only HELD fills move its window (`kraken_start`)."""
    fresh = [r for r in rows if r["telemetry_id"] not in have]
    if not fresh:
        return 0
    Path(telemetry_path).parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open_append(Path(telemetry_path), "a", encoding="utf-8") as fh:
        for r in fresh:
            if r["telemetry_id"] in have:
                continue
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            fh.flush()  # F98 / CL-336: one write call per record
            have.add(r["telemetry_id"])
            n += 1
    return n


def reattribute_held(*, holding_path, telemetry_path, attribute: Callable,
                     to_telemetry_row: Callable, have: Optional[set] = None) -> int:
    """Held fills the journal NOW attributes, into telemetry (F79 / CL-1145).

    THE GAP: a fill the journal could not attribute at its own cycle (the
    journal not yet written, unreadable, a CONFLICT) was held, and the held
    row dropped the venue's ref, so nothing could attribute it later; and once
    the venue's window moved past it, it was never fetched again. The held
    row now keeps `client_order_ref`, and every cycle each held row carrying
    one is offered to `attribute` again. One that attributes becomes ONE
    telemetry row (`REAL-<venue>-<fill_id>`, the id the capture writes), its
    `source` saying it came from the holding file. The held row stays: the
    holding file is append-only evidence. Rows without a ref are never
    offered: there is nothing to look up, and a guess is manufactured
    evidence. Returns the number of telemetry rows written."""
    from adaptive_apex.connectors.venue_telemetry import held_row_fill

    if have is None:
        have = {str(r.get("telemetry_id")) for r in read_rows(telemetry_path)}
    rows = []
    for row in read_rows(holding_path):
        if not row.get("client_order_ref"):
            continue
        tid = f"REAL-{row.get('venue')}-{row.get('fill_id')}"
        if tid in have:
            continue
        fill = attribute(held_row_fill(row))
        if not fill.strategy_id:
            continue
        tel = dict(to_telemetry_row(fill, telemetry_id=tid))
        tel["source"] = (f"{tel.get('source', '')} (re-attributed from the holding "
                         f"file, held {row.get('captured_on')}; F79 / CL-1145)")
        rows.append(tel)
    return _write_telemetry(telemetry_path, rows, have)


def capture_once(*, captured_on: str, captured_at: str,
                 fetchers: Mapping[str, Callable[[Optional[float]], Sequence]],
                 credentials_present: Mapping[str, bool],
                 holding_path, telemetry_path, runs_path,
                 attribute: Callable, to_telemetry_row: Callable,
                 hold: Callable) -> list:
    """One capture cycle over every venue in `fetchers`. Returns the run
    records written, one per venue, in venue order.

    `fetchers[venue](window_start)` returns the venue's fills (VenueFill);
    a venue whose credentials are absent is recorded NO_CREDENTIALS and not
    asked; one that raises is recorded UNREACHABLE with the exception's TYPE.
    Attributed fills become `kind: REAL` telemetry rows; the rest are HELD,
    idempotently by (venue, fill_id)."""
    held_before = read_rows(holding_path)
    have = {str(r.get("telemetry_id")) for r in read_rows(telemetry_path)}
    runs = []
    for venue in sorted(fetchers):
        lookback = LOOKBACK_DAYS.get(venue)
        if not credentials_present.get(venue, True):
            run = CaptureRun(venue, captured_on, captured_at, NO_CREDENTIALS,
                             lookback_days=lookback)
            append_run(runs_path, run)
            runs.append(run)
            continue
        start = kraken_start(held_before) if venue == "kraken" else None
        try:
            fills = list(fetchers[venue](start))
        except Exception as exc:                        # the TYPE only
            run = CaptureRun(venue, captured_on, captured_at, UNREACHABLE,
                             lookback_days=lookback, window_start=start,
                             error=type(exc).__name__)
            append_run(runs_path, run)
            runs.append(run)
            continue
        fills = [attribute(f) for f in fills]
        attributed = [f for f in fills if f.strategy_id]
        # F79 / CL-1145: one telemetry row per fill, not one per cycle
        n_tel = _write_telemetry(telemetry_path, [
            to_telemetry_row(f, telemetry_id=f"REAL-{f.venue}-{f.fill_id}")
            for f in attributed], have)
        n_new = hold(holding_path, fills, captured_on=captured_on)
        run = CaptureRun(venue, captured_on, captured_at, OK, n_read=len(fills),
                         n_held_new=n_new, n_attributed=n_tel,
                         lookback_days=lookback, window_start=start)
        append_run(runs_path, run)
        runs.append(run)
    # F79 / CL-1145: what the journal could not attribute before, it may now
    reattribute_held(holding_path=holding_path, telemetry_path=telemetry_path,
                     attribute=attribute, to_telemetry_row=to_telemetry_row,
                     have=have)
    return runs
