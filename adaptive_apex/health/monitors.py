"""The monitor registry — every bank question wired. 2026-09-05, on
operator instruction ("wire all of them").

WHAT "WIRED" MEANS HERE, precisely, because the word can lie:
every one of the 200 question ids maps to a callable that, each run,
either
  * EVALUATES — reads its component's REAL store and returns
    GREEN/AMBER/RED from a check written against that store's actual
    schema (sampled 2026-09-05, formats in the loaders below); or
  * NAMES ITS MISSING INPUT — returns SKIPPED with the exact record it is
    waiting on ("waiting on: netting result records"). The moment that
    record exists, the monitor evaluates without a code change to the
    registry.
A monitor that always skipped without naming anything would be wiring in
name only — the registry's own test refuses that shape.

Outcome vocabulary is the ledger's: UNMEASURED is expressed as SKIPPED
with an "UNMEASURED/waiting on" detail, so scoring stays honest (a skip is
never a pass).

Provenance of the checks: each C-lens invariant restates a clause of the
component's question in the spec (amos_health_checker_v9.yaml
question_bank — cite updated from v7, 2026-09-10, addendum 244; the bank
is byte-carried through v8/v9); G-lens checks are field-presence over the store's own
rows; A-lens is artifact freshness against measured baselines (H16);
P-lens is a real metric fed to a control chart (H8) — measuring until the
baseline floor, like everything else.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .checkers.alive import (
    AliveBaselines, BASELINE_FLOOR as _ALIVE_FIRM_FLOOR)
from .checkers.productive import (
    CHANGED, HELD, OUTSIDE, PROVISIONAL_FLOOR, STARVATION_RUN,
    UNMEASURED as P_UNMEASURED, judge, trailing_zero_run)
from .question_bank import COMPONENTS
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

GREEN, AMBER, RED, SKIPPED = "GREEN", "AMBER", "RED", "SKIPPED"


@dataclass(frozen=True)
class MonitorResult:
    qid: str
    outcome: str
    detail: str
    inputs_note: str


class MonitorContext:
    """Loaded once per run; monitors share the cache. ``now`` is the epoch
    the runner read ONCE at its edge; ``run_on`` the ISO date.

    I02 HC-BOUNDARY (2026-10-02), two things:

    * ``health_root`` left at its default now sits UNDER ``root``. It used
      to be the working-directory-relative ``data/health`` whatever ``root``
      was, so a context pointed at a copy of the estate still read and wrote
      the LIVE baselines and charts. For the nightly (``root="."``) the
      string is unchanged.
    * ``read_only``: baselines and charts are judged in memory and nothing
      is written — for a caller that evaluates a monitor against the live
      estate without becoming one of its samples."""

    def __init__(self, run_on: str, now: float, root: str = ".",
                 health_root: Optional[str] = None, *,
                 read_only: bool = False) -> None:
        self.run_on = run_on
        self.now = now
        self.root = root
        if health_root is None:
            health_root = ("data/health" if root == "." else
                           os.path.abspath(os.path.join(root, "data",
                                                        "health")))
        self.health_root = health_root
        self.read_only = read_only
        self._cache: Dict[str, object] = {}
        #: stores whose `jsonl` read hit its limit this run — see
        #: `truncated`, and `count_rows` for the counting route that
        #: cannot truncate.
        self._truncated: set = set()
        #: I09 HC-READ-ATTEST (2026-10-03): every capped read on record —
        #: rel -> {"read", "limit", "mode"}; `attest` prints it against the
        #: store's streamed count, and `run_all` stamps it on the receipt
        #: of every monitor that touched the store.
        self._reads: Dict[str, dict] = {}
        self._touched: Optional[set] = None
        self.alive = AliveBaselines(root=health_root, read_only=read_only)
        self._chart_path = os.path.join(health_root,
                                        "productive_baselines.json")
        self._charts: Dict[str, List[float]] = {}
        if os.path.exists(self._chart_path):
            with open(self._chart_path, encoding="utf-8") as fh:
                self._charts = json.load(fh)

    # ---- loaders ----------------------------------------------------------

    def path(self, rel: str) -> str:
        """A ``*`` in the file name names a DATED FAMILY and resolves to its
        newest member (I03 HC-STALE-INPUT, 2026-10-02). Three monitors read
        the literal ``universe_u-2026-09-04.json`` for a month while the
        fabric wrote a new file every day; the newest is now DERIVED. An
        empty family resolves to the pattern itself, which does not exist,
        so every loader reports the absence exactly as before."""
        if "*" in rel:
            return os.path.join(self.root, self.newest(rel) or rel)
        return os.path.join(self.root, rel)

    def newest(self, pattern: str) -> Optional[str]:
        """Newest member of ``<folder>/<pre>*<post>`` by the ISO date in its
        NAME (never by file time — a re-saved old snapshot is still old), or
        None when the family has no dated member."""
        key = "family::" + pattern
        if key in self._cache:
            return self._cache[key]  # type: ignore[return-value]
        folder, name = os.path.split(pattern)
        pre, post = name.split("*", 1)
        base = os.path.join(self.root, folder)
        dated = []
        if os.path.isdir(base):
            for n in os.listdir(base):
                mid = n[len(pre):len(n) - len(post)] if post else n[len(pre):]
                if (n.startswith(pre) and n.endswith(post)
                        and re.fullmatch(r"\d{4}-\d{2}-\d{2}", mid)):
                    dated.append((mid, n))
        out = (folder + "/" + max(dated)[1]) if dated else None
        self._cache[key] = out
        return out

    def exists(self, rel: str) -> bool:
        return os.path.exists(self.path(rel))

    def age_days(self, rel: str) -> Optional[float]:
        p = self.path(rel)
        if not os.path.exists(p):
            return None
        return (self.now - os.path.getmtime(p)) / 86400.0

    def json(self, rel: str) -> Optional[dict]:
        if rel in self._cache:
            return self._cache[rel]  # type: ignore[return-value]
        p = self.path(rel)
        out = None
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as fh:
                    out = json.load(fh)
            except (OSError, json.JSONDecodeError, UnicodeDecodeError):
                out = None    # a binary or malformed file is "no store",
                # never a crash — the monitor reports the absence
        self._cache[rel] = out
        return out

    def count_rows(self, rel: str,
                   where: Optional[Callable[[dict], bool]] = None,
                   where_key: str = "") -> Optional[int]:
        """How many rows a jsonl store HAS — streamed, with NO read limit.

        A count must not be taken off ``jsonl``, which truncates: measured
        2026-10-01, that made ``kc4_rows`` report its own 60000-row limit
        and froze ``fabric_looks`` at the LOOK count of the first 20,000
        rows of a 49,589-row ledger. Counting needs no rows in memory, so
        there is no reason for a limit here.

        ``where`` filters; ``where_key`` names the filter for the cache, so
        two different predicates over one store cannot collide. With no
        predicate the lines are counted without being parsed.
        """
        key = f"N:{rel}:{where_key}"
        if key in self._cache:
            return self._cache[key]  # type: ignore[return-value]
        p = self.path(rel)
        out: Optional[int] = None
        if os.path.exists(p):
            n = 0
            try:
                with open(p, encoding="utf-8") as fh:
                    for line in _jsonl_rows.lines(fh):
                        if not line.strip():
                            continue
                        if where is None:
                            n += 1
                            continue
                        try:
                            row = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        if isinstance(row, dict) and where(row):
                            n += 1
                out = n
            except OSError:
                out = None
        self._cache[key] = out
        return out

    def truncated(self, rel: str) -> bool:
        """Did a ``jsonl`` read of this store stop at its limit? A count
        taken over a truncated read is the LIMIT, not the store."""
        return rel in self._truncated

    def rows_where(self, rel: str, where: Callable[[dict], bool],
                   where_key: str) -> Optional[List[dict]]:
        """The rows of a jsonl store that satisfy ``where`` — streamed,
        with NO read limit. I09 HC-READ-ATTEST (2026-10-03): a whole-
        population invariant ("every LOOK carries a finding", "no entry is
        back-dated") judged over `jsonl`'s capped list is judged over the
        OLDEST rows — the fabric ledger's 52,663 rows read as its first
        20,000 and every recent entry was invisible. The filtered subset is
        what the check needs and it fits; the cap was never about it."""
        key = f"W:{rel}:{where_key}"
        if key in self._cache:
            return self._cache[key]  # type: ignore[return-value]
        p = self.path(rel)
        out: Optional[List[dict]] = None
        if os.path.exists(p):
            out = []
            try:
                with open(p, encoding="utf-8") as fh:
                    for line in _jsonl_rows.lines(fh):
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            row = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        if isinstance(row, dict) and where(row):
                            out.append(row)
            except OSError:
                out = None
        self._cache[key] = out
        return out

    def _touch(self, rel: str) -> None:
        if self._touched is not None:
            self._touched.add(rel)

    def attest(self, rel: str) -> Optional[str]:
        """What a capped read of this store actually covered, against the
        store's streamed count: 'fabric_ledger.jsonl 20,000 of 52,663 rows
        (head, TRUNCATED)'. None when no capped read of it was taken."""
        rec = self._reads.get(rel)
        if rec is None:
            return None
        n = self.count_rows(rel)
        total = f"{n:,}" if n is not None else "?"
        trunc = ", TRUNCATED" if rel in self._truncated else ""
        return (f"{os.path.basename(rel)} {rec['read']:,} of {total} rows "
                f"({rec['mode']}{trunc})")

    def jsonl(self, rel: str, limit: int = 20000,
              tail: bool = False) -> Optional[List[dict]]:
        """Up to ``limit`` rows. ``tail=True`` keeps the LAST ``limit`` rows
        (I09: a reader that wants the newest state must not be handed the
        oldest rows when the store outgrows the cap). The read is recorded
        for `attest`."""
        # The limit is part of the cache key: it was not, so a second
        # caller asking for more rows silently got the first caller's
        # truncated list (found 2026-10-01 alongside the saturation).
        key = f"L:{rel}:{limit}:{'tail' if tail else 'head'}"
        self._touch(rel)
        if key in self._cache:
            return self._cache[key]  # type: ignore[return-value]
        p = self.path(rel)
        out: Optional[List[dict]] = None
        if os.path.exists(p):
            out = []
            try:
                if tail:
                    from collections import deque
                    buf: deque = deque(maxlen=limit)
                    seen = 0
                    with open(p, encoding="utf-8") as fh:
                        for line in fh:
                            line = line.strip()
                            if line:
                                seen += 1
                                buf.append(line)
                    if seen > limit:
                        self._truncated.add(rel)
                    for line in _jsonl_rows.lines(buf):
                        try:
                            out.append(json.loads(line))
                        except json.JSONDecodeError:
                            continue
                else:
                    with open(p, encoding="utf-8") as fh:
                        for i, line in enumerate(_jsonl_rows.lines(fh)):
                            if i >= limit:
                                self._truncated.add(rel)
                                break
                            line = line.strip()
                            if line:
                                try:
                                    out.append(json.loads(line))
                                except json.JSONDecodeError:
                                    continue
            except OSError:
                out = None
        if out is not None:
            self._reads[rel] = {"read": len(out), "limit": limit,
                                "mode": "tail" if tail else "head"}
        self._cache[key] = out
        return out

    # ---- productive charts -------------------------------------------------

    def _already_today(self, station: str) -> bool:
        """One chart point per station per day: several same-day runs must
        judge against the limits, not stack the baseline (same hygiene
        rule as the alive baselines, 2026-09-07)."""
        seen = self._charts.get(f"__last_on__{station}")
        return isinstance(seen, list) and seen == [self.run_on]

    def _flush_charts(self) -> None:
        if self.read_only:
            return
        os.makedirs(self.health_root, exist_ok=True)
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(self._chart_path, json.dumps(self._charts), encoding="utf-8")

    @staticmethod
    def _phrase(station: str, v, suffix: str = "") -> Tuple[str, str]:
        """One verdict -> one (outcome, detail). The INSIDE and OUTSIDE
        wordings are unchanged from the 2026-09-05 build; HELD and CHANGED
        are new and exist to stop the degenerate interval ``[c, c]`` being
        printed as a 3-sigma band (F34, 2026-10-01 — nine stations were
        reading "inside [133, 133]")."""
        if v.state == P_UNMEASURED:
            return SKIPPED, (f"{station}: recorded {v.value:.4g}; limits "
                             f"UNMEASURED ({v.n}/{PROVISIONAL_FLOOR})"
                             f"{suffix}")
        if v.state == HELD:
            return GREEN, (f"{station}: {v.value:.4g} holds a CONSTANT "
                           f"{v.centre:.4g} over {v.n} points; mR-bar is 0, "
                           f"so no dispersion estimate and no 3-sigma band "
                           f"exists{suffix}")
        if v.state == CHANGED:
            return AMBER, (f"{station}: {v.value:.4g} differs from a CONSTANT "
                           f"{v.centre:.4g} held over {v.n} points — a "
                           f"constant-series CHANGE, not a 3-sigma excursion "
                           f"(mR-bar is 0, no band exists){suffix}")
        if v.state == OUTSIDE:
            return AMBER, (f"{station}: {v.value:.4g} outside 3-sigma "
                           f"[{v.lo:.4g}, {v.hi:.4g}]{suffix}")
        return GREEN, (f"{station}: {v.value:.4g} inside "
                       f"[{v.lo:.4g}, {v.hi:.4g}]{suffix}")

    def chart_point(self, station: str, value: float) -> Tuple[str, str]:
        """Chart a LEVEL. Correct for a RATE or a bounded dial; WRONG for a
        running total — see ``chart_increment`` and ``METRIC_KIND``."""
        base = self._charts.setdefault(station, [])
        already_today = self._already_today(station)
        outcome, detail = self._phrase(station, judge(base, value))
        if not already_today:
            base.append(value)
            self._charts[f"__last_on__{station}"] = [self.run_on]
        self._flush_charts()
        return outcome, detail

    def chart_increment(self, station: str, level: float, *,
                        expects_fill: bool) -> Tuple[str, str]:
        """Chart the DAILY INCREMENT of a running level.

        F34, 2026-10-01. An individuals chart on the LEVEL of a cumulative
        total alarms forever by construction: the level only rises, so the
        trailing run on one side of the centre line grows without bound
        (measured: 19 of 58 stations alarming, runs of 8 to 23, every
        alarming series monotone). The increment can fall as well as rise,
        so control limits mean something on it.

        The increment series is its OWN station, ``<station>_per_day``, and
        the level baseline is left exactly where it is: an increment is a
        different measurement, so it starts its own baseline and reads
        UNMEASURED until the floor holds. The level series is NOT
        differenced to seed it — measured 2026-10-01 and refused: the level
        baselines carry no dates, and the stations hold 25 points against
        25-26 distinct run days on the harness ledger with one missing
        calendar day (2026-09-06), so no point can be aligned to a day and
        no difference can be honestly normalised.

        ``expects_fill`` says whether a zero increment is a DEFECT. True
        for the row count of an append-only store (nothing added is
        starvation); False for the size of a state table or a queue, where
        a steady size is the normal condition.
        """
        incr_station = f"{station}_per_day"
        level_key = f"__last_level__{incr_station}"
        prev = self._charts.get(level_key)
        base = self._charts.setdefault(incr_station, [])
        if not (isinstance(prev, list) and len(prev) == 2):
            # One observation is not an increment. Record the level, claim
            # nothing, and name what is missing.
            self._charts[level_key] = [level, self.run_on]
            self._flush_charts()
            return SKIPPED, (
                f"{incr_station}: UNMEASURED — waiting on: a second level "
                f"observation (first is {level:.4g} on {self.run_on}); the "
                f"level baseline is deliberately not differenced to seed "
                f"this, it measures a different quantity")
        prev_level, prev_on = float(prev[0]), str(prev[1])
        days = _days_between(prev_on, self.run_on)
        if self._already_today(incr_station) or days <= 0:
            # Today's increment is already on the baseline. Re-judge it
            # against the points that predate it; never stack a second.
            if not base:
                return SKIPPED, (f"{incr_station}: UNMEASURED — no increment "
                                 f"recorded for {self.run_on} yet")
            incr = float(base[-1])
            return self._increment_verdict(
                incr_station, base[:-1], incr, level=level, days=0,
                expects_fill=expects_fill)
        incr = (level - prev_level) / float(days)
        out = self._increment_verdict(
            incr_station, base, incr, level=level, days=days,
            expects_fill=expects_fill)
        base.append(incr)
        self._charts[level_key] = [level, self.run_on]
        self._charts[f"__last_on__{incr_station}"] = [self.run_on]
        self._flush_charts()
        return out

    def _increment_verdict(self, incr_station: str, base: List[float],
                           incr: float, *, level: float, days: int,
                           expects_fill: bool) -> Tuple[str, str]:
        """The increment's verdict, with the ONE rule the chart cannot
        give: a store that has STOPPED FILLING must alarm.

        Two ways a stop shows, and both are handled absolutely rather than
        left to the band — which is the whole point of F34's build step 2,
        because the band in that state is the degenerate ``[0, 0]``:
          * the baseline still has dispersion, and the trailing run of
            zero increments has reached STARVATION_RUN (Nelson rule 2, so
            a confirmed sustained shift and not one quiet night);
          * the baseline has collapsed to a constant zero, where no
            dispersion estimate exists at all.
        """
        suffix = (f"; level {level:.6g}" if days == 0 else
                  f"; level {level:.6g}, +{incr * days:.6g} over {days}d")
        if days == 0:
            suffix += " (restated — today's increment is already recorded)"
        if expects_fill:
            run = trailing_zero_run(list(base) + [incr])
            if incr == 0.0 and (run >= STARVATION_RUN
                                or (len(base) >= PROVISIONAL_FLOOR
                                    and run >= len(base) + 1)):
                return AMBER, (
                    f"{incr_station}: STARVING — 0 added per day for {run} "
                    f"consecutive observations (level steady at {level:.6g}). "
                    f"A store that stops filling is a FACT, not a zero-width "
                    f"band: mR-bar is 0 or heading there and no 3-sigma band "
                    f"is claimed")
        return self._phrase(incr_station, judge(base, incr), suffix)


def _days_between(a: str, b: str) -> int:
    """Whole days from ISO date ``a`` to ``b``; 0 if either is unreadable,
    which the caller treats as "same day" and so records nothing."""
    try:
        return (_dt.date.fromisoformat(b) - _dt.date.fromisoformat(a)).days
    except (TypeError, ValueError):
        return 0


Monitor = Callable[[MonitorContext], MonitorResult]


# --------------------------------------------------------------------------
# Generic builders.
# --------------------------------------------------------------------------

def _waiting(qid: str, named_input: str) -> MonitorResult:
    return MonitorResult(qid, SKIPPED,
                         f"UNMEASURED — waiting on: {named_input}",
                         f"missing_input={named_input}")


# --------------------------------------------------------------------------
# Stage preconditions: ABSENCE CAN BE JUDGED (third sweep, 2026-09-07).
# A store that SHOULD NOT exist yet is not a gap — but only when the
# precondition is VERIFIED from a real record, never assumed. reached=None
# means the precondition record itself was unreadable: stay SKIPPED-named.
# --------------------------------------------------------------------------

def t2_live_reached(ctx) -> Tuple[Optional[bool], str]:
    """Has any strategy passed the T1->T2 line (promotion or live fill
    attributed to a strategy)? Verified from t2_status and the forward
    fills ledger."""
    rows = _t2(ctx)
    if rows is None:
        return None, "t2_status unreadable"
    past = [r for r in rows if r.get("state") in
            ("PROMOTED", "LIVE", "RAMPING")]
    if past:
        return True, (f"{len(past)} strategies past T1 in t2_status "
                      f"(e.g. {past[0].get('strategy_id')})")
    fills = ctx.jsonl("data/forward/fills_unattributed.jsonl") or []
    attributed = [f for f in fills
                  if not str(f.get("status", "")).startswith("HELD")]
    if attributed:
        return True, f"{len(attributed)} strategy-attributed fills exist"
    return False, (f"t2_status: {len(rows)} strategies, all holding or "
                   "refused; every recorded fill is HELD (probe-class)")


def stage_monitor(qid: str, store_name: str, module_path: Optional[str],
                  precondition, ctx) -> MonitorResult:
    """Evaluate a component whose record store does not exist yet:
    GREEN when the absence is CONSISTENT with the verified stage (and the
    station's module exists where one is named); RED when the stage was
    reached and the store is owed, or the named module is missing."""
    if module_path and not ctx.exists(module_path):
        return MonitorResult(qid, RED,
                             f"station module {module_path} ABSENT — the "
                             "spec names a station that is not built",
                             f"module={module_path}")
    reached, basis = precondition(ctx)
    if reached is None:
        return _waiting(qid, f"{store_name} (precondition unreadable: "
                             f"{basis})")
    if reached:
        return MonitorResult(qid, RED,
                             f"{store_name} is OWED and absent — "
                             f"precondition reached: {basis}",
                             f"store={store_name}")
    return MonitorResult(qid, GREEN,
                         f"{store_name} correctly absent — precondition "
                         f"not reached ({basis}); evaluates the day the "
                         "store appears"
                         + (f"; station module present ({module_path})"
                            if module_path else ""),
                         f"store={store_name}")


def alive_monitor(no: int, rel: str, waiting_name: str) -> Monitor:
    def m(ctx: MonitorContext) -> MonitorResult:
        qid = f"Q{no}.A1"
        age = ctx.age_days(rel)
        if age is None:
            return _waiting(qid, waiting_name)
        row_store = rel.endswith(".jsonl")
        stage = f"c{no:02d}.{os.path.basename(rel)}"
        # I08 (2026-10-02): the baseline holds the SPACING between writes.
        # A write seen since the last look closes one; tonight's age — the
        # open gap — is judged against their limit and never recorded.
        ctx.alive.observe(stage, age, ctx.now, on=ctx.run_on)
        deadline = ctx.alive.deadline(stage)
        if deadline is None:
            n = len(ctx.alive.samples.get(stage, []))
            quiet = ctx.alive.quiet_looks(stage)
            if not row_store:
                # SNAPSHOT store (versioned config / workbook). A signed
                # record is meant to sit still, so stillness is not judged;
                # once it has been REWRITTEN six times it has shown itself to
                # be a refreshed store and is judged like any other (I33).
                return MonitorResult(
                    qid, GREEN,
                    f"snapshot store present (age {age:.1f}d); {n}/6 "
                    "rewrites seen, so no refresh spacing to judge it by",
                    f"artifact={rel}")
            if quiet >= _ALIVE_FIRM_FLOOR:
                return MonitorResult(
                    qid, AMBER,
                    f"no write seen in {quiet} looks (age {age:.2f}d); too "
                    "few spacings to set a deadline — the absence of a "
                    "write is the measurement", f"artifact={rel}")
            return MonitorResult(qid, SKIPPED,
                                 f"age {age:.2f}d; deadline UNMEASURED "
                                 f"({n}/6 spacings between writes seen)",
                                 f"artifact={rel}")
        tier = ctx.alive.tier(stage)
        tag = "" if tier == "FIRM" else f" [{tier} deadline]"
        out = GREEN if age <= deadline else AMBER
        return MonitorResult(qid, out,
                             f"age {age:.2f}d vs measured deadline "
                             f"{deadline:.2f}d{tag}", f"artifact={rel}")
    return m


def grounded_monitor(no: int, rows_fn: Callable[[MonitorContext],
                                                Optional[List[dict]]],
                     required: Sequence[str], store_name: str) -> Monitor:
    def m(ctx: MonitorContext) -> MonitorResult:
        qid = f"Q{no}.G1"
        rows = rows_fn(ctx)
        if rows is None:
            return _waiting(qid, store_name)
        if not rows:
            return MonitorResult(qid, SKIPPED,
                                 f"UNMEASURED — {store_name} holds no rows "
                                 "yet", f"store={store_name}")
        bad = 0
        example = ""
        for r in rows:
            missing = [f for f in required
                       if f not in r or r[f] in (None, "", [])]
            if missing:
                bad += 1
                if not example:
                    example = f"missing {missing}"
        if bad:
            return MonitorResult(qid, RED,
                                 f"{bad}/{len(rows)} rows lack provenance "
                                 f"fields ({example})",
                                 f"store={store_name} n={len(rows)}")
        return MonitorResult(qid, GREEN,
                             f"all {len(rows)} rows carry "
                             f"{list(required)}",
                             f"store={store_name}")
    return m


#: WHAT QUANTITY each P-lens metric is, which decides WHICH CHART it goes
#: on. F34, 2026-10-01: the registry charted every metric as a LEVEL, and
#: for a running total that alarms forever by construction (19 of 58
#: stations, every alarming series monotone non-decreasing). The kind is
#: declared per METRIC NAME, not per component, because one metric
#: function serves several components (``telemetry_rows`` sits under four)
#: and the quantity is the metric's property, not the component's.
#:
#: RATE        a ratio or a bounded dial — the LEVEL is the measurement.
#: CUMULATIVE  the row count of an APPEND-ONLY store — chart the daily
#:             increment, and a sustained zero is STARVATION.
#: STATE_SIZE  the size of a state table, snapshot or queue, which can
#:             fall as well as rise — chart the increment, and a steady
#:             size is the normal condition, never an alarm.
#:
#: Each CUMULATIVE entry names the append-only store it counts; the
#: classification was read off the extractors above, not assumed.
RATE = "RATE"
CUMULATIVE = "CUMULATIVE"
STATE_SIZE = "STATE_SIZE"

METRIC_KIND: Dict[str, str] = {
    # rates and dials — bounded, a level is the measurement
    "screen_pass_rate": RATE,
    "presence_hit_rate": RATE,
    "t1_held_share": RATE,
    "regime_lag_bars": RATE,
    "creation_pass_rate_14d": RATE,
    # append-only stores — a zero increment is starvation
    "fabric_looks": CUMULATIVE,      # fabric_ledger.jsonl, LOOK events
    "kc4_rows": CUMULATIVE,          # data/trials/kc4_pool.jsonl
    "telemetry_rows": CUMULATIVE,    # data/tester/telemetry.jsonl
    "review_rows": CUMULATIVE,       # data/compliance/review_queue.jsonl
    "real_lessons": CUMULATIVE,      # data/forward/lessons.jsonl
    "registry_rows": CUMULATIVE,     # data/tester/registry.jsonl
    "parity_rows": CUMULATIVE,       # data/tester/t0_parity.jsonl
    "judge_rows": CUMULATIVE,        # data/calibration/judge_calibration.jsonl
    # state sizes — a steady size is the normal condition
    "node_count": STATE_SIZE,        # universe snapshot
    "frontier_entries": STATE_SIZE,  # frontier.json entries
    "targeting_rows": STATE_SIZE,    # targeting_table.json rows, ruled K
    "crowding_seeds": STATE_SIZE,    # crowding_gate.json n_seeds
    "blocked_items": STATE_SIZE,     # blocked_snapshot.json blocked list
    "t2_holding": STATE_SIZE,        # t2_status.json HOLDING_AT_T1 count
    "kk_effects": STATE_SIZE,        # loop_kk_queue.json, a queue
    "pilot_cases": STATE_SIZE,       # loop_extended_pilots.json cases
}


def productive_monitor(no: int,
                       metric_fn: Callable[[MonitorContext],
                                           Optional[Tuple[str, float]]],
                       waiting_name: str) -> Monitor:
    def m(ctx: MonitorContext) -> MonitorResult:
        qid = f"Q{no}.P1"
        got = metric_fn(ctx)
        if got is None:
            return _waiting(qid, waiting_name)
        name, value = got
        station = f"c{no:02d}.{name}"
        kind = METRIC_KIND.get(name)
        if kind is None:
            # An undeclared quantity must not silently pick a chart. The
            # registry's own test asserts totality, so this is reachable
            # only between adding a metric and declaring it.
            return _waiting(qid, f"a declared METRIC_KIND for {name!r} "
                            "(RATE, CUMULATIVE or STATE_SIZE — the chart "
                            "depends on which)")
        if kind == RATE:
            outcome, detail = ctx.chart_point(station, value)
        else:
            outcome, detail = ctx.chart_increment(
                station, value, expects_fill=(kind == CUMULATIVE))
        return MonitorResult(qid, outcome, detail,
                             f"metric={name} kind={kind}")
    return m


def correct_monitor(no: int,
                    fn: Callable[[MonitorContext],
                                 Tuple[str, str, str]]) -> Monitor:
    def m(ctx: MonitorContext) -> MonitorResult:
        qid = f"Q{no}.C1"
        outcome, detail, inputs = fn(ctx)
        return MonitorResult(qid, outcome, detail, inputs)
    return m


# --------------------------------------------------------------------------
# Store row extractors (schemas sampled 2026-09-05).
# --------------------------------------------------------------------------

def _universe_nodes(ctx):
    d = ctx.json(_UNI)
    return None if d is None else d.get("nodes", [])

def _screen_verdicts(ctx):
    d = ctx.json("data/prospecting/screen_buckets.json")
    return None if d is None else d.get("verdicts", [])

def _presence(ctx):
    d = ctx.json("data/prospecting/presence_records.json")
    return None if d is None else d.get("records", [])

def _frontier(ctx):
    d = ctx.json("data/prospecting/frontier.json")
    return None if d is None else d.get("entries", [])

def _targeting(ctx):
    d = ctx.json("data/prospecting/targeting_table.json")
    return None if d is None else d.get("rows", [])

_FL_REL = "data/prospecting/fabric_ledger.jsonl"
_KC_REL = "data/trials/kc4_pool.jsonl"


def _fabric_all(ctx):
    """Every row, streamed (the G-lens field check is whole-population)."""
    return ctx.rows_where(_FL_REL, lambda r: True, "all")

def _fabric_events(ctx, event):
    return ctx.rows_where(_FL_REL, lambda r, e=event: r.get("event") == e, event)

def _kc4(ctx):
    return ctx.jsonl(_KC_REL, limit=60000)


def _kc4_registrations(ctx):
    """kc4_pool is an EVENT ledger: REGISTERED/REGISTERED_RETROSPECTIVELY
    rows open a trial, RESOLVED rows close it — the same trial_id on both
    is the CONTRACT, not double-counting (mis-modeled on first wiring
    2026-09-05, corrected same day; inspection: 22,622 unique ids across
    22,622 registrations, every 'duplicate' a REGISTERED/RESOLVED pair)."""
    return ctx.rows_where(
        _KC_REL, lambda r: str(r.get("event", "")).startswith("REGISTERED"),
        "REGISTERED*")


def _kc4_resolved(ctx):
    return ctx.rows_where(_KC_REL, lambda r: r.get("event") == "RESOLVED",
                          "RESOLVED")


def _fabric_looks_rows(ctx):
    """cost_vector and patch_id are LOOK-row fields; INDEX_VALUE and
    decision events legitimately carry neither (inspected 2026-09-05)."""
    return _fabric_events(ctx, "LOOK")


def _telemetry_periods(ctx):
    """telemetry rows come in shapes (period / bucket_fields / trade);
    the cusum/dial/stage contract binds PERIOD rows only (inspected
    2026-09-05)."""
    # CL-170 (2026-10-09): STREAMED, I09's pattern for a whole-population
    # check. It read `_telemetry`'s first 20,000 rows; the store crossed that
    # on 2026-10-09 (20,504) and 288 period rows, every one after 2026-10-07,
    # fell outside components 37, 38, 40 and 42 while they read GREEN.
    return ctx.rows_where("data/tester/telemetry.jsonl",
                          lambda r: r.get("shape") == "period", "period")

def _telemetry(ctx):
    return ctx.jsonl("data/tester/telemetry.jsonl")

def _t1(ctx):
    return ctx.jsonl("data/tester/t1_state.jsonl")

def _t2(ctx):
    d = ctx.json("data/tester/t2_status.json")
    if d is None:
        return None
    return [dict(strategy_id=k, **v) for k, v in d.get("status", {}).items()]

def _review_queue(ctx):
    return ctx.jsonl("data/compliance/review_queue.jsonl")


# Second-sweep extractors (stores found 2026-09-05, second wiring pass —
# the first pass's "waiting" names were absence CLAIMS, and the sweep of
# data/ falsified fourteen of them; schemas sampled the same day):

def _tester_registry(ctx):
    return ctx.jsonl("data/tester/registry.jsonl")

def _t0_parity(ctx):
    return ctx.jsonl("data/tester/t0_parity.jsonl")

def _judge_calibration(ctx):
    return ctx.jsonl("data/calibration/judge_calibration.jsonl")

def _extended_pilots(ctx):
    d = ctx.json("data/forward/loop_extended_pilots.json")
    if d is None:
        return None
    return [dict(strategy_id=k, **v) for k, v in (d.get("cases") or {}).items()]

def _kk_effects(ctx):
    d = ctx.json("data/forward/loop_kk_queue.json")
    if d is None:
        return None
    out = []
    for effect, pairs in (d.get("effects") or {}).items():
        if not isinstance(pairs, dict):
            continue    # a note string under an effect is not a pair record
        for pair, rec in pairs.items():
            if isinstance(rec, dict):
                out.append({"effect": effect, "pair": pair, **rec})
            else:
                out.append({"effect": effect, "pair": pair, "note": str(rec)})
    return out

def _lessons(ctx):
    return ctx.jsonl("data/forward/lessons.jsonl")


# --------------------------------------------------------------------------
# C-lens invariants — one per component, against the real store.
# --------------------------------------------------------------------------

def _c(outcome, detail, inputs=""):
    return outcome, detail, inputs


def c1(ctx):   # universe: versioned snapshot, complete nodes, status kept
    d = ctx.json(_UNI)
    if d is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: universe snapshot", "")
    nodes = d.get("nodes", [])
    problems = []
    if d.get("node_count") != len(nodes):
        problems.append(f"node_count {d.get('node_count')} != {len(nodes)}")
    if not d.get("version") or not d.get("taken_on"):
        problems.append("snapshot lacks version/taken_on")
    incomplete = sum(1 for n in nodes if not all(
        n.get(k) for k in ("instrument", "venue", "asset_class", "status")))
    if incomplete:
        problems.append(f"{incomplete} nodes incomplete")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or f"versioned snapshot, {len(nodes)} "
              "complete nodes, status carried",
              f"version={d.get('version')}")


def c2(ctx):   # screen gate: cached verdicts with date+basis; approved
    vs = _screen_verdicts(ctx)   # carry validity windows, permanent fails none
    if vs is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: screen_buckets", "")
    known = {"approved", "rejected_permanent", "pending_screen"}
    problems = []
    for v in vs:
        if v.get("bucket") not in known:
            problems.append(f"{v.get('instrument')}: unknown bucket")
        elif v["bucket"] == "approved" and not v.get("valid_until"):
            problems.append(f"{v['instrument']}: approved without validity "
                            "window")
        elif v["bucket"] == "rejected_permanent" and v.get("valid_until"):
            problems.append(f"{v['instrument']}: permanent fail with a "
                            "validity window")
    # Review debt (operator ruling 2026-09-08, addendum 215): approved-
    # pending-review admissions are a STANDING AMBER until each is
    # re-categorised by actual function research — the register is
    # honest about what was not screened, and this keeps the debt lit.
    unreviewed = [v["instrument"] for v in vs
                  if v.get("bucket") == "approved"
                  and ("NO FUNCTION SCREEN" in str(v.get("basis", ""))
                       or "LOOKTHROUGH REVIEW OWED"
                       in str(v.get("basis", "")))]
    if not problems and unreviewed:
        return _c(AMBER,
                  f"REVIEW DEBT: {len(unreviewed)} instruments admitted "
                  "pending review (function screen or lookthrough owed) "
                  f"— e.g. {unreviewed[:4]}; amber stands until "
                  "re-categorised",
                  f"n={len(vs)} unreviewed={len(unreviewed)}")
    return _c(GREEN if not problems else RED,
              "; ".join(problems[:3]) or
              f"{len(vs)} verdicts: buckets known, windows consistent",
              f"n={len(vs)}")


def c3(ctx):   # pre-screener/governor: the envelope exists and no budget
    d = ctx.json("data/prospecting/envelope_phase1.json")  # line is BLANK
    if d is None:                       # without a ruled basis (blank
        return _c(SKIPPED,              # bracket = HALT)
                  "UNMEASURED — waiting on: envelope_phase1.json", "")
    budgets = d.get("budgets") or {}
    if not budgets:
        return _c(RED, "envelope carries no budget lines — a blank "
                  "envelope is a HALT, not a default", "")
    blank = [k for k, v in budgets.items()
             if v.get("ceiling") is None and not v.get("basis")]
    return _c(GREEN if not blank else RED,
              f"budget lines with a BLANK ceiling and no ruled basis: "
              f"{blank}" if blank else
              f"{len(budgets)} budget lines: every ceiling either set or "
              "carrying its ruled no-ceiling basis",
              f"envelope={d.get('envelope_version')}")


def c4(ctx):   # sentinel: LOOK events carry quality findings; zero KC4
    looks = _fabric_looks_rows(ctx)
    if looks is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: fabric_ledger", "")
    bad = [r for r in looks if "quality" not in str(r.get("findings", ""))]
    sentinel_trials = ctx.rows_where(
        _KC_REL, lambda r: "sentinel" in str(r.get("trial_id", "")).lower(),
        "sentinel") or []
    problems = []
    if bad:
        problems.append(f"{len(bad)}/{len(looks)} LOOKs without a quality "
                        "probe finding")
    if sentinel_trials:
        problems.append(f"sentinel consumed {len(sentinel_trials)} KC4 "
                        "trials — must be zero")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or
              f"{len(looks)} LOOKs probed, zero KC4 consumed",
              f"looks={len(looks)}")


def c5(ctx):   # L1: no performance metric in fabric findings for looks
    rows = _fabric_looks_rows(ctx)
    if rows is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: fabric_ledger", "")
    perf_words = ("sharpe", "pnl", "profit", "return=")
    leaks = [r for r in rows if any(
        w in str(r.get("findings", "")).lower() for w in perf_words)]
    return _c(GREEN if not leaks else RED,
              f"{len(leaks)} LOOK findings carry performance language"
              if leaks else "no performance metric in scan outputs",
              f"looks={len(rows)}")


def c6(ctx):   # availability probe: listed nodes carry catalogue bar sizes
    nodes = _universe_nodes(ctx)
    if nodes is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: universe snapshot", "")
    listed = [n for n in nodes if n.get("status") == "listed"]
    bare = [n for n in listed
            if not (n.get("catalogue") or {}).get("bar_sizes")]
    return _c(GREEN if not bare else AMBER,
              f"{len(bare)}/{len(listed)} listed nodes lack catalogue bar "
              "sizes" if bare else
              f"all {len(listed)} listed nodes carry bar sizes",
              f"listed={len(listed)}")


def c7(ctx):   # ladder: FOCUS_DECISION events ARE the move trace (third
    moves = _fabric_events(ctx, "FOCUS_DECISION")   # sweep: entry_id +
    if moves is None:     # ev_basis + occurred_at give patch, decomposition, tick
        return _c(SKIPPED, "UNMEASURED — waiting on: fabric_ledger", "")
    if not moves:
        return _c(SKIPPED, "UNMEASURED — no focus decisions recorded yet", "")
    unbased = [r for r in moves if not r.get("ev_basis")]
    # TICK granularity: the ledger stamps within-day ticks as entry_id
    # date suffixes ('2026-09-02' vs '2026-09-02d' — its own convention,
    # verified 2026-09-07 after this check's first version used per-DAY
    # grain and false-alarmed on 20 legitimate multi-tick days). The tick
    # identity is the entry_id prefix before '-focus-'.
    per_tick: Dict[Tuple[str, str], int] = {}
    for r in moves:
        eid = str(r.get("entry_id", ""))
        tick = eid.split("-focus-")[0]
        patch = eid.split("-focus-")[-1]
        per_tick[(patch, tick)] = per_tick.get((patch, tick), 0) + 1
    doubled = [k for k, n in per_tick.items() if n > 1]
    problems = []
    if unbased:
        problems.append(f"{len(unbased)}/{len(moves)} focus decisions "
                        "without an ev_basis decomposition")
    if doubled:
        problems.append(f"{len(doubled)} patch-ticks with more than one "
                        f"focus decision (e.g. {doubled[0]}) — one level "
                        "per tick per patch")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or
              f"{len(moves)} focus decisions, all decomposed, max one per "
              "patch per tick", f"moves={len(moves)}")


def c8(ctx):   # attention index: values finite, non-negative, decomposable
    entries = _frontier(ctx)
    if entries is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: frontier", "")
    bad = [e for e in entries
           if not isinstance(e.get("last_index"), (int, float))
           or e["last_index"] < 0]
    noted = [e for e in entries if not e.get("ev_note")]
    problems = []
    if bad:
        problems.append(f"{len(bad)} entries with invalid index")
    if noted:
        problems.append(f"{len(noted)} entries without a decomposition note")
    return _c(GREEN if not problems else AMBER,
              "; ".join(problems) or
              f"{len(entries)} index values valid and annotated",
              f"entries={len(entries)}")


def c9(ctx):   # extractability: the computing module exists and every
    # targeting row carries its rank decomposition (the terms' output
    # surface); per-term records remain named in the detail.
    if not ctx.exists("adaptive_apex/prospecting/attention_index.py"):
        return _c(RED, "attention_index.py ABSENT — no home for the "
                  "extractability terms", "")
    rows = _targeting(ctx)
    if rows is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: targeting_table", "")
    bare = [r.get("instrument") for r in rows if not r.get("rank_basis")]
    return _c(GREEN if not bare else RED,
              f"rows without a rank decomposition: {bare[:4]}" if bare
              else f"module present; all {len(rows)} targeting rows carry "
              "rank_basis (per-term ledger rows still named: "
              "extractability term records)",
              f"rows={len(rows)}")


def c10(ctx):  # crowding meter: the worlds run record, fresh-seeded
    d = ctx.json("data/prospecting/crowding_gate.json")
    if d is None:
        if not ctx.exists("adaptive_apex/prospecting/crowding_harness.py"):
            return _c(RED, "crowding_harness.py absent — the meter's "
                      "standing worlds have no home", "")
        return _c(SKIPPED, "UNMEASURED — waiting on: crowding_gate.json "
                  "(worlds run record)", "module present")
    problems = []
    if not d.get("passed"):
        problems.append("last worlds run did NOT pass")
    if not d.get("worlds"):
        problems.append("no per-world results recorded")
    if not d.get("seed_base"):
        problems.append("no seed recorded — H9 demands fresh logged seeds")
    if not d.get("residual_method"):
        problems.append("residual method unstated (raw returns = runbook "
                        "18's cause)")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or
              f"worlds passed on {d.get('run_on')} with seed base "
              f"{d.get('seed_base')} and residualisation stated",
              f"n_seeds={d.get('n_seeds')}")


def c11(ctx):  # presence: hits<=attempts, hashes, no performance fields
    recs = _presence(ctx)
    if recs is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: presence_records", "")
    problems = []
    over = [r for r in recs if r.get("n_hits", 0) > r.get("n_attempts", 0)]
    nohash = [r for r in recs
              if not str(r.get("data_snapshot_hash", "")).startswith(
                  ("sha256", "published:"))]
    # "published:" is a legitimate provenance class: a presence record
    # seeded from the known-knowns inventory cites its publication, not a
    # data snapshot (inspected 2026-09-05: 12 such rows, all
    # published:known_knowns_inventory).
    perf = [r for r in recs if any(k in r for k in
                                   ("sharpe", "pnl", "score", "return"))]
    if over:
        problems.append(f"{len(over)} records with hits > attempts")
    if nohash:
        problems.append(f"{len(nohash)} records without a snapshot hash")
    if perf:
        problems.append(f"{len(perf)} records carry PERFORMANCE fields — "
                        "the constructor must refuse these")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or
              f"{len(recs)} presence records: binary, hashed, "
              "performance-free", f"n={len(recs)}")


def c12(ctx):  # timeframe labels: bar sizes from the known set
    nodes = _universe_nodes(ctx)
    if nodes is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: universe snapshot", "")
    known = {"1d", "1h", "4h", "15m", "5m", "1m", "1w"}
    stray = set()
    for n in nodes:
        for b in (n.get("catalogue") or {}).get("bar_sizes", []):
            if b not in known:
                stray.add(b)
    return _c(GREEN if not stray else AMBER,
              f"unknown bar sizes {sorted(stray)}" if stray else
              "all bar sizes from the known set",
              f"nodes={len(nodes)}")


def c13(ctx):  # coverage quota: families in presence vs targeting overlap
    recs = _presence(ctx)
    if not recs:
        return _c(SKIPPED, "UNMEASURED — waiting on: presence_records", "")
    fams = {r.get("family") for r in recs if r.get("family")}
    untried = [f for f in fams if not any(
        r.get("family") == f and r.get("n_attempts", 0) > 0 for r in recs)]
    return _c(GREEN if not untried else AMBER,
              f"families with zero attempts: {untried[:5]}" if untried else
              f"{len(fams)} families all attempted",
              f"families={len(fams)}")


def c14(ctx):  # condition stamps: every targeting row carries stamps
    rows = _targeting(ctx)
    if rows is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: targeting_table", "")
    missing = [r.get("instrument") for r in rows if not r.get("stamps")]
    return _c(GREEN if not missing else RED,
              f"rows without stamps: {missing[:5]}" if missing else
              f"all {len(rows)} rows carry condition stamps",
              f"rows={len(rows)}")


def c15(ctx):  # governor: cost vectors present and non-negative
    n = ctx.count_rows(_FL_REL)
    if n is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: fabric_ledger", "")

    def _negative(r):
        cv = r.get("cost_vector") or {}
        return any(isinstance(v, (int, float)) and v < 0 for v in cv.values())

    bad = ctx.count_rows(_FL_REL, _negative, "negative_spend") or 0
    return _c(GREEN if not bad else RED,
              f"{bad} entries with negative spend" if bad else
              f"cost vectors present and non-negative across "
              f"{n} entries", f"rows={n}")


def c16(ctx):  # ledger written at decision time: recorded_on >= occurred_at
    n = ctx.count_rows(_FL_REL)
    if n is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: fabric_ledger", "")
    back = ctx.rows_where(
        _FL_REL, lambda r: bool(r.get("occurred_at") and r.get("recorded_on")
                                and str(r["recorded_on"]) < str(r["occurred_at"])),
        "back_dated") or []
    return _c(GREEN if not back else RED,
              f"{len(back)} BACK-DATED entries (recorded before they "
              "occurred)" if back else
              f"no back-dated entries in {n}",
              f"rows={n}")


def _last_drill_outcome(ctx, component_no):
    # I09 (2026-10-03): the LAST drill. The harness ledger stood at 18,643
    # rows with ~940 added a night; two nights on, a head read would have
    # returned September's drill for ever. The tail is the newest rows.
    rows = ctx.jsonl(os.path.join(ctx.health_root,
                                  "harness_ledger.jsonl").replace("\\", "/"),
                     tail=True)
    if rows is None:
        return None
    drills = [r for r in rows if r.get("component_no") == component_no
              and "drill" in str(r.get("question_id", ""))]
    return drills[-1] if drills else None


def c1_bridge(ctx):
    """Q1.C2 — the Look->Make universe bridge holds: every APPROVED
    instrument in the screening register is huntable by the creation
    loop (hand file OR synced file). The defect class this kills was
    found live 2026-09-08: four board-admits prospectable but invisible
    to creation for four days because 'universe' meant two files
    (addendum 210)."""
    d = ctx.json("data/prospecting/screen_buckets.json")
    if d is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: screen_buckets", "")
    hunt_syms = set()
    for rel in ("config/instrument_universe.yaml",
                "data/prospecting/instrument_universe_synced.yaml"):   # R-CL244-5: under data/ since 2026-10-17
        p = ctx.path(rel)
        if os.path.exists(p):
            try:
                import yaml
                u = yaml.safe_load(open(p, encoding="utf-8")) or {}
                for entries in u.values():
                    for s in entries or []:
                        if isinstance(s, dict) and s.get("symbol"):
                            hunt_syms.add(s["symbol"])
            except Exception:
                return _c(RED, f"{rel} unreadable — the bridge cannot be "
                          "verified", "")
    missing = []
    for v in d.get("verdicts", []):
        if v.get("bucket") != "approved":
            continue
        sym = (f"{v['instrument']}.CC" if v.get("venue") == "kraken"
               else v["instrument"])
        if sym not in hunt_syms:
            missing.append(sym)
    return _c(GREEN if not missing else RED,
              f"APPROVED but not huntable by creation: {missing[:6]}"
              + (f" (+{len(missing) - 6} more)" if len(missing) > 6 else "")
              if missing else
              f"bridge holds: every approved instrument is a hunt cell "
              f"({len(hunt_syms)} huntable symbols)",
              "stores=screen_buckets+both universe files")


def c17(ctx):  # data gate: the standing mutation drill's last verdict
    last = _last_drill_outcome(ctx, 17)
    if last is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: tonight's mutation "
                  "drill receipt", "")
    return _c(last["outcome"], f"last drill: {last['detail']}",
              f"drill_run={last['run_on']}")


def c18(ctx):  # not-ready remedy: blocked items carry their station
    d = ctx.json("data/tester/blocked_snapshot.json")
    if d is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: blocked_snapshot "
                  "(parked/blocked items)", "")
    if not d.get("station"):
        return _c(RED, "blocked snapshot names no station — a block "
                  "without an owner station cannot be remedied in order",
                  "")
    return _c(GREEN, f"blocked snapshot as of {d.get('as_of')} at station "
              f"{d.get('station')}; items carried, not dropped",
              f"blocked={len(d.get('blocked') or [])}")


_LAG_DIAL = "data/forward/regime_lag_dial.json"


def _retired_input(ctx, rel):
    """F130 / CL-1385: an input a ruling RETIRED, read from the one
    retirement record (`store_liveness.RETIRED`, CL-723) on its own clock
    (`in_force_from`: the first adopted release carrying the retiring
    commit). Returns None while the input is live or its retirement is not
    yet in force (or cannot be read), so it is judged as before. Otherwise
    ``(retirement, in_force_day, written_on_after)``: the last is the day the
    file was written if that is AFTER the retirement took force, a
    contradiction (R4 clause (a)), else None."""
    from adaptive_apex.health import store_liveness as sl
    r = sl.RETIRED.get(rel)
    if r is None:
        return None
    since = sl.in_force_from(r.by, live=ctx.root)
    if since is None:
        return None
    p = ctx.path(rel)
    after = None
    if os.path.exists(p):
        import datetime as _dt
        on = _dt.datetime.fromtimestamp(os.path.getmtime(p),
                                        tz=_dt.timezone.utc).date().isoformat()
        after = on if on > since else None
    return r, since, after


def c19(ctx):  # regime detection: lag MEASURED and accuracy scored
    lag = ctx.json(_LAG_DIAL)
    acc = ctx.json("data/loop_state/regime_estimator_accuracy.json")
    # F130 / CL-1385: the lag dial was F28's, and CL-719 (A) retired the door
    # it fed and its one code reader. Once that retirement is in force the
    # dial is COUNTED in the reading and not judged as a live input (it could
    # only ever read AMBER: nothing may re-measure it, research/
    # R-CL1385-c19-retired-lag-dial.md); a write to it after that day is
    # named AMBER, the record and the disk disagreeing.
    retired = _retired_input(ctx, _LAG_DIAL) if lag is not None else None
    retired_note, rewritten = "", None
    if retired is not None:
        r, since, rewritten = retired
        retired_note = (f"lag dial retired ({r.basis.split(':')[0]}, in force "
                        f"{since}): counted, not judged")
        if rewritten is None:
            lag = None
    if lag is None and acc is None:
        if retired_note:
            return _c(SKIPPED, "UNMEASURED — waiting on: estimator accuracy "
                      f"record; {retired_note}", "module present")
        if not ctx.exists("adaptive_apex/runtime/regime_filter.py"):
            return _c(RED, "regime_filter.py absent", "")
        return _c(SKIPPED, "UNMEASURED — waiting on: regime_lag_dial / "
                  "estimator accuracy records", "module present")
    problems = []
    if lag is not None:
        if not isinstance(lag.get("regime_lag_dial_bars"), (int, float)):
            problems.append("lag dial carries no measured bars figure")
        if not lag.get("trial_id"):
            problems.append("lag measurement cites no KC4 trial id — a "
                            "rule ran on data without a registry row")
    if acc is not None and not acc.get("per_instrument"):
        problems.append("accuracy record has no per-instrument scores")
    # F130 / CL-1194: WHICH LABELLER MADE EACH RECORD. Both live records were
    # made before FILTERED-2 shipped (2026-10-09) and carry no version, and
    # this read GREEN on them: a score of a labeller the estimator no longer
    # runs, reported as the shipped one's (FILTERED-2 agrees up to 13 points
    # less, research/R-CL1194-c19-labeller-version.md section 9). A record
    # made by another or by no named labeller is a STALE measurement, AMBER
    # (it alerts, as a stale artifact does, and blocks nothing); a labeller
    # the estimator cannot reproduce is RED, as `labeller_depth` refuses it.
    from adaptive_apex.runtime.regime_estimator import (
        LABELLER_DEPTHS, LABELLER_VERSION)
    stale, unknown = [], []
    for name, rec in (("lag dial", lag), ("accuracy record", acc)):
        if rec is None:
            continue
        v = rec.get("labeller_version")
        if not v:
            stale.append(f"{name} names no labeller version (made before "
                         f"{LABELLER_VERSION} or by an unstamped writer; "
                         f"measured_on {rec.get('measured_on') or 'unstated'})")
        elif v not in LABELLER_DEPTHS:
            unknown.append(f"{name} names labeller {v!r}, which "
                           "regime_estimator cannot reproduce")
        elif v != LABELLER_VERSION:
            stale.append(f"{name} was made by {v}; the shipped labeller is "
                         f"{LABELLER_VERSION}: re-measure it")
    problems += unknown
    if rewritten is not None:
        stale.append(f"lag dial is retired ({retired[0].basis.split(':')[0]}, "
                     f"in force {retired[1]}) but was written on {rewritten}: "
                     "its retirement and the disk disagree")
    if problems:
        return _c(RED, "; ".join(problems),
                  f"lag_trial={lag.get('trial_id') if lag else None}")
    if stale:
        return _c(AMBER, "; ".join(stale),
                  f"lag_trial={lag.get('trial_id') if lag else None}")
    if retired_note:
        return _c(GREEN,
                  "causal-vs-hindsight accuracy scored per instrument by "
                  f"{LABELLER_VERSION}; {retired_note}", "lag_trial=retired")
    return _c(GREEN,
              f"lag dial {lag.get('regime_lag_dial_bars') if lag else '?'} "
              "bars (worst-median, KC4-cited); causal-vs-hindsight "
              f"accuracy scored per instrument; both by {LABELLER_VERSION}",
              f"lag_trial={lag.get('trial_id') if lag else None}")


def c20(ctx):  # edge screen: RESOLVED episodes carry results (a REGISTERED
    rows = _kc4_resolved(ctx)  # row's result arrives at resolution — the
    if rows is None:           # event contract, not a gap)
        return _c(SKIPPED, "UNMEASURED — waiting on: kc4_pool", "")
    eps = [r for r in rows if r.get("trial_type") == "episode"]
    bare = [r for r in eps if not r.get("result_summary")]
    return _c(GREEN if not bare else RED,
              f"{len(bare)} RESOLVED episodes without results" if bare else
              f"{len(eps)} resolved episodes carry result summaries",
              f"resolved_episodes={len(eps)}")


def c21(ctx):  # known-knowns: every queued effect cites its screen trial
    rows = _kk_effects(ctx)
    if rows is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: loop_kk_queue.json", "")
    if not rows:
        return _c(SKIPPED, "UNMEASURED — KK queue holds no effects yet", "")
    # The invariant is on effects whose screen RAN: those cite a trial id.
    # An effect never screened must carry its skip reason instead — the
    # short_term_reversal/BTC-USD row does exactly that ("pilot window
    # infeasible ... derivable ex ante"), and demanding a trial id from it
    # was this monitor's own first false alarm (2026-09-07, corrected).
    screened = [r for r in rows if r.get("screen")]
    uncited = [r for r in screened
               if not (r["screen"] or {}).get("trial_id")]
    unexplained = [r for r in rows
                   if not r.get("screen") and not r.get("skipped")
                   and not r.get("note")]
    problems = []
    if uncited:
        problems.append(f"{len(uncited)}/{len(screened)} RUN screens "
                        "without a trial id")
    if unexplained:
        problems.append(f"{len(unexplained)} effects neither screened nor "
                        "carrying a skip reason")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or
              f"{len(screened)} run screens all cite trials; unscreened "
              "effects carry their skip reasons",
              f"effects={len(rows)} screened={len(screened)}")


def c22(ctx):  # tier budget: module built; re-ruling records are owed
    res = stage_monitor("Q22.C1", "tier-budget re-ruling records",
                        "adaptive_apex/research/tier_budget.py",
                        t2_live_reached, ctx)
    return res.outcome, res.detail, res.inputs_note


def c23(ctx):  # trial registry: N registrations = N unique ids; every
    regs = _kc4_registrations(ctx)   # resolution closes a registered trial
    if regs is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: kc4_pool", "")
    ids = [r.get("trial_id") for r in regs if r.get("trial_id")]
    dupes = len(ids) - len(set(ids))
    unnamed = len(regs) - len(ids)
    id_set = set(ids)
    orphan_res = [r for r in (_kc4_resolved(ctx) or [])
                  if r.get("trial_id") not in id_set]
    problems = []
    if dupes:
        problems.append(f"{dupes} duplicate REGISTRATIONS (double-counting)")
    if unnamed:
        problems.append(f"{unnamed} registrations without a trial id")
    if orphan_res:
        problems.append(f"{len(orphan_res)} resolutions of never-registered "
                        "trials (answer before registry)")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or
              f"{len(regs)} registrations, {len(set(ids))} unique ids; "
              "every resolution closes a registered trial",
              f"registrations={len(regs)}")


def _batch_station(ctx, qid, module, station):
    """Creation-loop batch stations, graded by the FOOTPRINT the station's
    own output leaves on the newest run's judged rows
    (`station_footprint.read_station`).

    CHANGED 2026-10-22 (CL-349 / CL-119, F20). This read GREEN on two file
    existences - the module, and `data/batches/batch_001.jsonl` (last
    written 2026-08-28) - under the claim that the station's outputs *"live
    inside batch/post_test rows"*. Neither input depended on the station
    being called: Q28 read GREEN the whole time the ensemble station had no
    caller (CL-51), and Q29 read GREEN on a station with no caller at all
    (CL-52). The claim is now READ rather than asserted: the station's key
    on the judged rows is the evidence, its absence is RED with the cause
    named, and an empty window is UNMEASURED, never GREEN. `module` and
    `station` are kept for the signature; the declaration in `STATIONS` is
    the one that is read, and a test holds the two equal."""
    from .station_footprint import STATIONS, read_station
    r = read_station(ctx, STATIONS[qid])
    return _c(r.outcome, r.detail, r.inputs_note)


def c24(ctx):
    return _batch_station(ctx, "Q24.C1",
                          "adaptive_apex/research/edge_map.py", "edge map")


def c25(ctx):
    return _batch_station(ctx, "Q25.C1",
                          "adaptive_apex/research/family_mechanism.py",
                          "family conventions")


def c26(ctx):  # spawn: the real spawn record froze membership
    s = ctx.json("data/trials/cs_momentum_first_spawn.json")
    if s is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: a spawn record", "")
    problems = []
    if "members_frozen" not in s:
        problems.append("spawn record lacks members_frozen")
    if not s.get("basis"):
        problems.append("spawn record lacks basis")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or
              "spawn record carries frozen membership and basis",
              "store=cs_momentum_first_spawn.json")


def c27(ctx):  # pilot test: continue-or-kill ONLY — an 'adjusted' outcome
    rows = _extended_pilots(ctx)       # is the refused mutation
    if rows is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: pilot records "
                  "(loop_extended_pilots.json)", "")
    if not rows:
        return _c(SKIPPED, "UNMEASURED — no pilot cases yet", "")
    allowed = {"continue", "kill", "killed"}
    bad = []
    for r in rows:
        first = (r.get("first") or {})
        if first.get("outcome") and first["outcome"] not in allowed:
            bad.append(f"{r['strategy_id']}:{first['outcome']}")
        if first.get("outcome") and not first.get("window"):
            bad.append(f"{r['strategy_id']}: no window recorded")
    return _c(GREEN if not bad else RED,
              f"outcomes outside continue-or-kill: {bad[:4]}" if bad else
              f"{len(rows)} pilot cases, all continue-or-kill with "
              "windows recorded", f"cases={len(rows)}")


def c28(ctx):
    return _batch_station(ctx, "Q28.C1",
                          "adaptive_apex/research/spec_ensemble.py",
                          "spec ensemble")


def c29(ctx):
    return _batch_station(ctx, "Q29.C1",
                          "adaptive_apex/research/regime_weight_test.py",
                          "nested regime test")


def c30(ctx):  # judge: BOTH strata. Screen-stage resolutions cite their
    # SPA control (kc4's own mechanism); judge-stage verdicts carry doors
    # and CLUSTERED effective trials — the judge verdict store turned out
    # to exist (data/calibration/judge_calibration.jsonl, found on the
    # second wiring sweep 2026-09-05; the first pass's "named missing
    # input" was an absence claim the sweep falsified).
    cal = _judge_calibration(ctx)
    problems = []
    if cal:
        undoored = [r for r in cal if not r.get("g1_doors")
                    or not r.get("g1_state")]
        unclustered = [r for r in cal
                       if not r.get("effective_trials")
                       or not r.get("clustering_method")]
        if undoored:
            problems.append(f"{len(undoored)}/{len(cal)} judge records "
                            "without gate doors")
        if unclustered:
            problems.append(f"{len(unclustered)}/{len(cal)} without "
                            "clustered effective-N (DSR would deflate "
                            "against raw N)")
    rows = _kc4_resolved(ctx)
    eps = [r for r in (rows or []) if r.get("trial_type") == "episode"
           and r.get("result_summary")]
    if eps:
        controlled = [r for r in eps if any(
            w in str(r["result_summary"]).lower()
            for w in ("spa", "deflat", "dsr"))]
        if not controlled:
            problems.append("zero resolved episodes cite a multiple-"
                            "testing control")
    if cal is None and not eps:
        return _c(SKIPPED, "UNMEASURED — waiting on: judge_calibration "
                  "and kc4 resolutions", "")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or
              f"judge records ({len(cal or [])}) carry doors + clustered "
              f"effective-N; screen resolutions cite their SPA control",
              f"judge_rows={len(cal or [])} resolved={len(eps)}")


def c31(ctx):  # simplicity gate: the spawn record shows the decomposition
    s = ctx.json("data/trials/cs_momentum_first_spawn.json")
    if s is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: a multi spawn record", "")
    problems = []
    for k in ("decomposition", "vs_BH", "vs_S"):
        if k not in s:
            problems.append(f"record lacks {k}")
    if "retired_reason" in s and s["retired_reason"] and \
            "R-CL-28" not in str(s["retired_reason"]):
        problems.append("retirement does not cite the gate's ruling")
    return _c(GREEN if not problems else AMBER,
              "; ".join(problems) or
              "three-way decomposition present; retirement cites R-CL-28",
              "store=cs_momentum_first_spawn.json")


def c32(ctx):  # scorecard & forward lanes: the records carry what the book held
    """~~opens the scorecard workbook and checks its header~~ — REPOINTED
    2026-10-19 (F97 / CL-334, ledger addendum 810: the workbook is retired
    from the tester; its readers move to the JSON records). What it guarded —
    that the forward lane's grey columns (F25 running score, F26 status
    reason) were written — now lives on each admitted strategy's newest T1
    period row in the telemetry store: its `running_score` (with its basis)
    and its `exposure` status. The old check read RED every night from
    2026-10-15 on the torn book and was downgraded by authority; it guarded a
    file, not the lane."""
    from adaptive_apex.health.forward_lane import lanes
    rows = lanes(ctx.root)
    if not rows:
        return _c(SKIPPED, "UNMEASURED — waiting on: the tester registry", "")
    newest = {}
    for r in _telemetry_periods(ctx) or []:
        if r.get("stage") == "T1":
            sid = str(r.get("strategy_id"))
            if str(r.get("period_end") or "") >= str((newest.get(sid) or {}).get("period_end") or ""):
                newest[sid] = r
    missing = []
    for x in rows:
        r = newest.get(x["strategy_id"])
        if r is None:
            missing.append(f"{x['strategy_id']}: no T1 period row")
        elif "running_score" not in r or not isinstance(r.get("exposure"), dict):
            missing.append(f"{x['strategy_id']}: period row lacks running_score or exposure")
    return _c(GREEN if not missing else AMBER,
              ("; ".join(missing[:6]) + (f" (+{len(missing) - 6} more)" if len(missing) > 6 else ""))
              or f"all {len(rows)} admitted strategies' newest T1 period rows carry "
                 "running_score and exposure (the lane the retired book held)",
              f"store=data/tester/telemetry.jsonl; strategies={len(rows)}")


def _loop_progress(ctx):
    # I09: its readers take the newest station tails — the tail of the store.
    return ctx.jsonl("data/tester/loop_progress.jsonl", tail=True)


def c33(ctx):  # feed verification: registry rows verified against the
    reg = _tester_registry(ctx)   # scorecard (id + status + spec hash) —
    rows = _loop_progress(ctx)    # plus intake halts carrying reasons
    problems = []
    if reg:
        unverified = [r for r in reg if not r.get("spec_hash")
                      or not r.get("verified_on")]
        # F153 / CL-520 (ruled under addendum 1155): a T1 re-entrant's
        # authority is its OWN admission record, not the passes ledger; it is
        # verified only where that record names it, and its status says FAILED
        # of record. Any other status that is not "passed" still disagrees.
        from adaptive_apex.testing.reentry import REENTRY_STATUS, STORE as _RE_STORE
        _adm = {str(a.get("strategy_id")) for a in (ctx.jsonl("/".join(_RE_STORE)) or [])}
        unpassed = [r for r in reg
                    if r.get("scorecard_status") != "passed"
                    and not (r.get("scorecard_status") == REENTRY_STATUS
                             and str(r.get("strategy_id")) in _adm)]
        if unverified:
            problems.append(f"{len(unverified)}/{len(reg)} registry rows "
                            "without spec hash + verification date")
        if unpassed:
            problems.append(f"{len(unpassed)} registry rows whose "
                            "scorecard status is not 'passed' — the "
                            "authority disagrees and must win")
    intakes = [r.get("intake") for r in (rows or [])
               if isinstance(r.get("intake"), dict)]
    unreasoned = sum(1 for i in intakes for h in i.get("halted", [])
                     if ":" not in str(h))
    if unreasoned:
        problems.append(f"{unreasoned} intake halts without a reason")
    if reg is None and not intakes:
        return _c(SKIPPED, "UNMEASURED — waiting on: tester registry and "
                  "loop_progress", "")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or
              f"{len(reg or [])} registry rows hash-verified against "
              f"passed scorecards; {len(intakes)} intakes reasoned",
              f"registry={len(reg or [])}")


def c34(ctx):  # t0 parity: the parity ledger itself (second sweep found
    rows = _t0_parity(ctx)   # data/tester/t0_parity.jsonl; the tail-text
    if rows is None:         # parse was the first pass's proxy)
        # fall back to the loop_progress tail proxy, honestly labelled
        lp = _loop_progress(ctx)
        if lp is None:
            return _c(SKIPPED, "UNMEASURED — waiting on: t0_parity.jsonl", "")
        tails = [((r.get("station_tails") or {}).get("t0_parity_run.py")
                  or {}).get("tail", "") for r in lp]
        tails = [t for t in tails if t]
        if not tails:
            return _c(SKIPPED, "UNMEASURED — no T0 records yet", "")
        return _c(GREEN if "PARITY_OK" in tails[-1] else RED,
                  "tail proxy: " + ("PARITY_OK present" if "PARITY_OK" in
                                    tails[-1] else "no PARITY_OK"), "proxy")
    if not rows:
        return _c(SKIPPED, "UNMEASURED — parity ledger empty", "")
    # §46.3 REPAIR, 2026-10-01 — the question raised in addendum 323 and by
    # `scripts/t0_rebase.py`'s own KNOWN LIMIT, now taken as its own act.
    #
    # This clause used to grade EVERY row in the ledger's history, and the
    # ledger is append-only. So one data revision, ever, made c34 RED
    # FOREVER: a re-base appends a corrected row but cannot remove the DEFECT
    # rows, so the verdict could never return to GREEN however the estate
    # recovered. A check whose verdict cannot move carries no information —
    # the same defect class as the walker's site key (ledger addendum 456).
    #
    # It now grades the CURRENT STATE — the latest row per strategy — and
    # REPORTS the history instead of grading it. Measured on the day of the
    # repair: as shipped, RED on 15 of 192 historical rows; after, RED on 1 of
    # 15 strategies. **The repair does not hide the defect** — S-BG-7685 is
    # genuinely in a revision state today and c34 is still RED for it. What
    # changes is that the verdict can now RECOVER, once the re-base is run
    # (fix class D, Hussain's act) or the revision ages out of the window.
    latest: Dict[str, dict] = {}
    for r in rows:
        sid = str(r.get("strategy_id") or "")
        d = str(r.get("data_date") or "")
        # last wins on a tie, matching `run_parity`'s own `prior` convention
        if sid not in latest or d >= str(latest[sid].get("data_date") or ""):
            latest[sid] = r
    current = list(latest.values())
    bad = [r for r in current if r.get("verdict") != "PARITY_OK"]
    unflipped = [r for r in current if "flips" not in r]
    # history is REPORTED, never graded
    hist_bad = sum(1 for r in rows if r.get("verdict") != "PARITY_OK")
    hist_unflipped = sum(1 for r in rows if "flips" not in r)
    problems = []
    if bad:
        problems.append(f"{len(bad)}/{len(current)} strategies' LATEST parity "
                        f"row not PARITY_OK (e.g. {bad[0].get('strategy_id')} "
                        f"on {bad[0].get('data_date')})")
    if unflipped:
        problems.append(f"{len(unflipped)} latest rows without a flips record")
    note = (f"history (reported, not graded): {hist_bad} of {len(rows)} rows "
            f"not PARITY_OK, {hist_unflipped} without a flips record")
    return _c(GREEN if not problems else RED,
              ("; ".join(problems) + " — " + note) if problems else
              (f"every one of {len(current)} strategies' latest parity row is "
               f"PARITY_OK with flips recorded — " + note),
              f"rows={len(rows)} strategies={len(current)}")


def c35(ctx):  # paper engine: t1 rows sane (equity>0, counts>=0)
    rows = _t1(ctx)
    if rows is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: t1_state", "")
    bad = [r for r in rows
           if not isinstance(r.get("equity"), (int, float))
           or r["equity"] <= 0 or r.get("trades_this_step", 0) < 0]
    return _c(GREEN if not bad else RED,
              f"{len(bad)} strategies with impossible paper state" if bad
              else f"{len(rows)} paper states sane",
              f"rows={len(rows)}")


def c36(ctx):
    res = stage_monitor("Q36.C1", "permanent-twin records", None,
                        t2_live_reached, ctx)
    return res.outcome, res.detail, res.inputs_note


def c37(ctx):  # shortfall: PERIOD rows carry the cusum channel keys
    rows = _telemetry_periods(ctx)
    if rows is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: telemetry", "")
    missing = [r for r in rows
               if "cusum_state" not in r or "dials_vs_f28" not in r]
    return _c(GREEN if not missing else RED,
              f"{len(missing)}/{len(rows)} telemetry rows lack "
              "cusum/dial fields" if missing else
              f"{len(rows)} rows carry shortfall channels and dials",
              f"rows={len(rows)}")


def c38(ctx):  # telemetry store: required fields at decision time (period
    rows = _telemetry_periods(ctx)   # rows; other shapes have their own)
    if rows is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: telemetry", "")
    req = ("shape", "strategy_id", "period_end", "stage")
    bad = [r for r in rows if any(not r.get(k) for k in req)]
    return _c(GREEN if not bad else RED,
              f"{len(bad)} rows missing {req}" if bad else
              f"all {len(rows)} rows complete at decision time",
              f"rows={len(rows)}")


def c39(ctx):  # precision gate: the 30 floor visibly binding
    rows = _t2(ctx)
    if rows is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: t2_status", "")
    holding = [r for r in rows if r.get("state") == "HOLDING_AT_T1"]
    if not holding:
        return _c(SKIPPED, "UNMEASURED — no strategies at the gate yet", "")
    cited = [r for r in holding if "T-R3" in str(r.get("why", ""))
             or "30 floor" in str(r.get("why", ""))]
    return _c(GREEN if cited else AMBER,
              f"{len(cited)}/{len(holding)} holds cite the n>=30 floor "
              "(T-R3)" if cited else
              "holds do not cite the ruled floor",
              f"holding={len(holding)}")


def c40(ctx):  # dial-CUSUM: the telemetry itself declares the channels
    # activate at T2 ("not_applicable: T1" on period rows) — the ARL
    # record is owed only once a strategy crosses that line.
    res = stage_monitor("Q40.C1", "realised CUSUM run-length record",
                        None, t2_live_reached, ctx)
    detail = res.detail
    rows = _telemetry_periods(ctx)
    if rows and all("not_applicable" in str(r.get("cusum_state") or {})
                    for r in rows):
        detail += " (telemetry itself declares dial channels T2-only)"
    return res.outcome, detail, res.inputs_note


def c41(ctx):  # promotion judge: its OWN record, not the T2 gate's (CL-163)
    # Until 2026-10-09 this read t2_status.json — the T1 -> T2 GATE's
    # outcomes — and called them "verdicts": GREEN on 47 of 47 nights, by
    # construction. The four lenses now read the judge's verdict ledger,
    # stage record and T2 status together; see promotion_judge_check.py.
    from .promotion_judge_check import correct, load
    return correct(load(ctx.root))


def _q41(lens: str) -> Monitor:
    """Component 41's A, G and P lenses (CL-163) — the judge's own record."""
    def m(ctx: MonitorContext) -> MonitorResult:
        from . import promotion_judge_check as pjc
        rec = pjc.load(ctx.root)
        out = {"A1": lambda: pjc.alive(rec, str(ctx.run_on)),
               "G1": lambda: pjc.grounded(rec),
               "P1": lambda: pjc.productive(rec, root=ctx.root)}[lens]()
        return MonitorResult(f"Q41.{lens}", *out)
    return m


def c42(ctx):  # per-instrument decay: dials per PERIOD row (aggregate
    rows = _telemetry_periods(ctx)   # can't mask)
    if rows is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: telemetry", "")
    have = [r for r in rows if r.get("dials_vs_f28")]
    return _c(GREEN if len(have) == len(rows) else AMBER,
              f"{len(have)}/{len(rows)} rows carry per-strategy dials",
              f"rows={len(rows)}")


def c43(ctx):
    res = stage_monitor("Q43.C1", "scheduler candidate tables (incl. "
                        "losers)", "adaptive_apex/testing/scheduler.py",
                        t2_live_reached, ctx)
    return res.outcome, res.detail, res.inputs_note


def c44(ctx):  # pilot sizing: the ruled envelope, verbatim figures
    d = ctx.json("data/tester/t2_envelope_v1.json")
    if d is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: t2_envelope_v1.json", "")
    problems = []
    if d.get("pilot_notional_gbp") != 25:
        problems.append(f"pilot notional {d.get('pilot_notional_gbp')} != "
                        "the ruled GBP 25")
    if d.get("max_concurrent_pilots") != 40:
        problems.append(f"concurrent pilots {d.get('max_concurrent_pilots')}"
                        " != the ruled 40")
    if d.get("pilot_capital_ceiling_gbp") != 1000:
        problems.append(f"ceiling {d.get('pilot_capital_ceiling_gbp')} != "
                        "the ruled GBP 1000")
    if "addendum" not in str(d.get("basis", "")):
        problems.append("envelope does not cite its ledger addendum")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or
              "envelope holds the ruled 25/40/1000 with its addendum "
              "cited; ramp reviews still wait on: ramp review records",
              f"version={d.get('envelope_version')}")


def c45(ctx):
    res = stage_monitor("Q45.C1", "netting result records", None,
                        t2_live_reached, ctx)
    return res.outcome, res.detail, res.inputs_note


def c46(ctx):  # kill switches: the switch is armed AND a drill fired it
    # Read through the BOT's reader (F73 / CL-251): re-parsing here read a
    # non-boolean `enabled` GREEN while the bot stops on it, and raised on a
    # JSON scalar. Every grade the old parse gave is kept or raised, never
    # lowered.
    from adaptive_apex.runtime.kill_switch import KillSwitch
    ks = KillSwitch(path=ctx.path("data/kill_switch.json")).observe()
    drill = ctx.json("data/loop_state/sim_kill_switch.json")
    if ks["state"] == "MISSING":
        return _c(RED, "kill_switch.json ABSENT — no switch state to "
                  "check", "")
    if ks["status"] == "CORRUPTED_FILE":
        return _c(RED, "kill_switch.json is not a switch ("
                  f"{str(ks.get('reason') or '')[:120]}) — the bot reads it "
                  "as STOPPED", "")
    sw = ks["record"]
    problems = []
    if "enabled" not in sw:
        problems.append("switch state carries no enabled flag")
    if drill is None:
        problems.append("no drill record this phase (sandbox drill owed)")
    elif not drill.get("tripped_by"):
        problems.append("drill record does not say what tripped it")
    return _c(GREEN if not problems else AMBER,
              "; ".join(problems) or
              f"switch enabled={sw.get('enabled')}; sandbox drill on "
              f"record (tripped by: {str(drill.get('tripped_by'))[:40]})",
              "stores=kill_switch.json,sim_kill_switch.json")


def c47(ctx):  # real-money gate: the sign-off record itself
    s = ctx.json("data/compliance/authority_signoff.json")
    if s is None:
        return _c(RED, "authority_signoff.json ABSENT — the gate has no "
                  "signed go to check orders against", "")
    problems = []
    for k in ("authority", "signed_on", "classes_covered"):
        if not s.get(k):
            problems.append(f"sign-off lacks {k}")
    return _c(GREEN if not problems else RED,
              "; ".join(problems) or
              f"signed by {str(s.get('authority'))[:40]}..., classes "
              f"covered: {len(s.get('classes_covered', []))}",
              "store=authority_signoff.json")


def c48(ctx):  # truth layer: single writer over the measured lineage
    from .graphs import LineageRecorder, MeasuredDependencyGraph
    rec = LineageRecorder(root=ctx.health_root)
    events = rec.events()
    if not events:
        return _c48_empty(ctx)
    g = MeasuredDependencyGraph(events)
    breaches = g.single_writer_breaches()
    return _c(GREEN if not breaches else RED,
              f"single-writer breaches: {sorted(breaches)}" if breaches
              else f"one producer per fact type over {len(g.writers)} "
              "fact types", f"events={len(events)}")


# (third sweep) c48's empty-lineage branch is a real harness-side gap,
# not a neutral wait: S-R5's measured graph starves until the loops call
# the recorder. AMBER, owned by the harness — see the function body above
# where the empty case now routes through _c48_empty.
def _c48_empty(ctx):
    call_store_present = ctx.exists("adaptive_apex/runtime/call_store.py")
    return _c(AMBER,
              "lineage recorder unpopulated — the loops are not yet "
              "instrumented with LineageRecorder, so S-R5's measured "
              "graph is starving (fix class C, harness-side)"
              + ("; call_store present for regime-call as-of evidence"
                 if call_store_present else ""),
              "store=data/health/lineage.jsonl")


def c49(ctx):  # two-lane: decisions carry lane-shaped dates and actions
    rows = _review_queue(ctx)
    if rows is None:
        return _c(SKIPPED, "UNMEASURED — waiting on: review_queue", "")
    bad = [r for r in rows if not r.get("admitted_on") or not r.get("action")]
    return _c(GREEN if not bad else AMBER,
              f"{len(bad)} queue rows without date/action" if bad else
              f"{len(rows)} decisions dated with their lane action",
              f"rows={len(rows)}")


def c50(ctx):  # harness itself: last self-test recalls from the ladder
    p = ctx.path(os.path.join(ctx.health_root, "authority_ladder.json"))
    if not os.path.exists(p):
        return _c(SKIPPED, "UNMEASURED — waiting on: tonight's self-test", "")
    with open(p, encoding="utf-8") as fh:
        suites = json.load(fh)
    recs = {k: v.get("mutation_recall") for k, v in suites.items()}
    short = [k for k, r in recs.items() if r is not None and r < 1.0]
    unmeasured = [k for k, r in recs.items() if r is None]
    if short:
        return _c(RED, f"suites below 100% planted recall: {short}", "")
    if unmeasured:
        return _c(AMBER, f"suites with unmeasured recall: {unmeasured}", "")
    return _c(GREEN, f"all {len(recs)} suites at 100% planted recall",
              f"suites={len(recs)}")


_CORRECT = {1: c1, 2: c2, 3: c3, 4: c4, 5: c5, 6: c6, 7: c7, 8: c8, 9: c9,
            10: c10, 11: c11, 12: c12, 13: c13, 14: c14, 15: c15, 16: c16,
            17: c17, 18: c18, 19: c19, 20: c20, 21: c21, 22: c22, 23: c23,
            24: c24, 25: c25, 26: c26, 27: c27, 28: c28, 29: c29, 30: c30,
            31: c31, 32: c32, 33: c33, 34: c34, 35: c35, 36: c36, 37: c37,
            38: c38, 39: c39, 40: c40, 41: c41, 42: c42, 43: c43, 44: c44,
            45: c45, 46: c46, 47: c47, 48: c48, 49: c49, 50: c50}


# --------------------------------------------------------------------------
# Per-component wiring table: artifact, rows, provenance fields, metric.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Wiring:
    artifact: Optional[str]                  #: A-lens freshness target.
    rows: Optional[Callable]                 #: G-lens rows extractor.
    grounded_fields: Tuple[str, ...]         #: G-lens required fields.
    grounded_store: str
    metric: Optional[Callable]               #: P-lens (name, value).
    waiting_name: str                        #: Named input when absent.


def _m_screen_pass_rate(ctx):
    vs = _screen_verdicts(ctx)
    if not vs:
        return None
    return ("screen_pass_rate",
            sum(1 for v in vs if v.get("bucket") == "approved") / len(vs))

def _m_universe_count(ctx):
    d = ctx.json(_UNI)
    return None if d is None else ("node_count", float(d.get("node_count", 0)))

def _m_presence_hit_rate(ctx):
    recs = _presence(ctx)
    if not recs:
        return None
    att = sum(r.get("n_attempts", 0) for r in recs)
    hit = sum(r.get("n_hits", 0) for r in recs)
    return ("presence_hit_rate", hit / att) if att else None

def _m_frontier_entries(ctx):
    e = _frontier(ctx)
    return None if e is None else ("frontier_entries", float(len(e)))

def _m_targeting_rows(ctx):
    r = _targeting(ctx)
    return None if r is None else ("targeting_rows", float(len(r)))

def _m_kc4_rows(ctx):
    n = ctx.count_rows(_KC)
    return None if n is None else ("kc4_rows", float(n))

def _m_fabric_looks(ctx):
    n = ctx.count_rows(_FL, lambda r: r.get("event") == "LOOK", "LOOK")
    return None if n is None else ("fabric_looks", float(n))

def _m_telemetry_rows(ctx):
    n = ctx.count_rows(_TE)
    return None if n is None else ("telemetry_rows", float(n))

def _m_t1_holding(ctx):
    r = _t1(ctx)
    if r is None:
        return None
    return ("t1_held_share",
            sum(1 for x in r if x.get("held")) / len(r) if r else 0.0)

def _m_t2_holding(ctx):
    r = _t2(ctx)
    if r is None:
        return None
    return ("t2_holding", float(sum(1 for x in r
                                    if x.get("state") == "HOLDING_AT_T1")))

def _m_review_rows(ctx):
    n = ctx.count_rows(_RQ)
    return None if n is None else ("review_rows", float(n))

def _m_crowding_seeds(ctx):
    d = ctx.json("data/prospecting/crowding_gate.json")
    return None if d is None else ("crowding_seeds", float(d.get("n_seeds", 0)))

def _m_blocked(ctx):
    d = ctx.json("data/tester/blocked_snapshot.json")
    return None if d is None else ("blocked_items",
                                   float(len(d.get("blocked") or [])))

def _q19_alive(ctx):
    """Q19.A1, "labels produced every bar". F130 / CL-1385: the retired lag
    dial read GREEN "snapshot store present" whatever the regime loop did.
    The loop's call log is NOT wired here: its freshness is store_liveness's
    question by Hussain's CL-131 ruling (ledger addendum 633), pinned by
    tests/test_cl123_regime_loop_lifecycle.py, and wiring it would take it
    out of that census. Once the dial's retirement is in force this lens
    names where the question is answered; until then it reads as before."""
    retired = _retired_input(ctx, _LAG_DIAL)
    if retired is not None and retired[2] is None:
        return MonitorResult(
            "Q19.A1", SKIPPED,
            "the lag dial is retired (CL-719, in force "
            f"{retired[1]}); whether labels are produced is HC.store_liveness's "
            "reading of data/loop_state/regime_loop_calls.jsonl (CL-131, "
            "ledger addendum 633)", "artifact=retired")
    return alive_monitor(19, _LAG_DIAL, "regime_lag_dial.json")(ctx)


def _q19_productive(ctx):
    """Q19.P1, "live lag vs assumed F28 lag". F130 / CL-1385: once CL-719's
    retirement of the F28 dial is in force there is no assumed lag to compare
    against, and CL-719 (A) says to record the door vacuous with its reason.
    Until then, and when the retired dial was written after it, the dial is
    read as before (a write is c19's AMBER)."""
    retired = _retired_input(ctx, _LAG_DIAL)
    if retired is not None and retired[2] is None:
        return MonitorResult(
            "Q19.P1", SKIPPED,
            "VACUOUS: the assumed F28 lag dial is retired (CL-719, ruled "
            f"option (A), ledger 37c72257; in force {retired[1]}) and no "
            "decision consumes a filtered regime label; a future regime "
            "consumer carries its own lateness check against its own forward "
            "paper P&L", "metric=retired")
    return productive_monitor(19, _m_regime_lag,
                              "regime_lag_dial.json")(ctx)


def _m_regime_lag(ctx):
    d = ctx.json("data/forward/regime_lag_dial.json")
    if d is None or not isinstance(d.get("regime_lag_dial_bars"),
                                   (int, float)):
        return None
    return ("regime_lag_bars", float(d["regime_lag_dial_bars"]))

def _m_kk_effects(ctx):
    rows = _kk_effects(ctx)
    return None if rows is None else ("kk_effects", float(len(rows)))

def _m_pilot_cases(ctx):
    rows = _extended_pilots(ctx)
    return None if rows is None else ("pilot_cases", float(len(rows)))

def _m_judge_rows(ctx):
    n = ctx.count_rows("data/calibration/judge_calibration.jsonl")
    return None if n is None else ("judge_rows", float(n))

def _m_registry_rows(ctx):
    n = ctx.count_rows("data/tester/registry.jsonl")
    return None if n is None else ("registry_rows", float(n))

def _m_parity_rows(ctx):
    n = ctx.count_rows("data/tester/t0_parity.jsonl")
    return None if n is None else ("parity_rows", float(n))

def _m_lessons(ctx):
    n = ctx.count_rows(_LS, lambda r: r.get("kind") != "PLACEHOLDER",
                       "not_placeholder")
    return None if n is None else ("real_lessons", float(n))


#: A dated FAMILY, resolved to its newest member by `MonitorContext.path`.
_UNI = "data/prospecting/universe_u-*.json"
_SB = "data/prospecting/screen_buckets.json"
_PR = "data/prospecting/presence_records.json"
_FR = "data/prospecting/frontier.json"
_TT = "data/prospecting/targeting_table.json"
_FL = "data/prospecting/fabric_ledger.jsonl"
_KC = "data/trials/kc4_pool.jsonl"
_TE = "data/tester/telemetry.jsonl"
_T1 = "data/tester/t1_state.jsonl"
_T2 = "data/tester/t2_status.json"
_RQ = "data/compliance/review_queue.jsonl"
_LP = "data/tester/loop_progress.jsonl"
_SO = "data/compliance/authority_signoff.json"
_LS = "data/forward/lessons.jsonl"
#: ~~_SC = "Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx"~~ — retired with the
#: workbook (F97 / CL-334, addendum 810); nothing reads it.
_SP = "data/trials/cs_momentum_first_spawn.json"

WIRINGS: Dict[int, Wiring] = {
    1: Wiring(_UNI, _universe_nodes, ("instrument", "venue", "asset_class"),
              "universe", _m_universe_count, "universe snapshot"),
    2: Wiring(_SB, _screen_verdicts, ("basis", "screened_on", "bucket"),
              "screen_buckets", _m_screen_pass_rate, "screen_buckets"),
    3: Wiring(_SB, _screen_verdicts, ("basis",), "screen_buckets",
              _m_screen_pass_rate, "governor spend ledger"),
    4: Wiring(_FL, _fabric_all, ("entry_id", "occurred_at", "recorded_on"),
              "fabric_ledger", _m_fabric_looks, "fabric_ledger"),
    5: Wiring(_FL, _fabric_looks_rows, ("entry_id", "patch_id"),
              "fabric_ledger LOOKs", _m_fabric_looks, "fabric_ledger"),
    6: Wiring(_UNI, _universe_nodes, ("catalogue",), "universe",
              _m_universe_count, "universe snapshot"),
    7: Wiring(_FR, _frontier, ("patch_id", "last_look_on"), "frontier",
              _m_frontier_entries, "frontier"),
    8: Wiring(_FR, _frontier, ("patch_id", "last_index", "ev_note"),
              "frontier", _m_frontier_entries, "frontier"),
    9: Wiring(_TT, _targeting, ("rank_basis",), "targeting_table",
              _m_targeting_rows, "extractability term records"),
    10: Wiring("data/prospecting/crowding_gate.json", None, (),
               "crowding_gate", _m_crowding_seeds, "crowding_gate.json"),
    11: Wiring(_PR, _presence, ("family", "instrument",
                                "data_snapshot_hash"), "presence_records",
               _m_presence_hit_rate, "presence_records"),
    12: Wiring(_UNI, _universe_nodes, ("catalogue",), "universe",
               _m_universe_count, "timeframe label store"),
    13: Wiring(_PR, _presence, ("family",), "presence_records",
               _m_presence_hit_rate, "coverage matrix"),
    14: Wiring(_TT, _targeting, ("stamps", "recorded_on"),
               "targeting_table", _m_targeting_rows, "targeting_table"),
    15: Wiring(_FL, _fabric_looks_rows, ("cost_vector",),
               "fabric_ledger LOOKs", _m_fabric_looks, "governor ledger"),
    # 2026-10-04: was `_fabric`, the capped list — the one G-lens reader
    # I09's sweep missed, so component 16 was judged over the OLDEST 20,000
    # of 54,140 rows and HC.read_attest said so on the first nightly after
    # I09. Streams now, as wiring 4 over the same store already did.
    16: Wiring(_FL, _fabric_all, ("entry_id", "occurred_at", "recorded_on"),
               "fabric_ledger", _m_fabric_looks, "fabric_ledger"),
    17: Wiring(_TT, _targeting, ("screen_ref", "screen_status"),
               "targeting_table", _m_targeting_rows, "targeting_table"),
    18: Wiring("data/tester/blocked_snapshot.json", None, (),
               "blocked_snapshot", _m_blocked, "blocked_snapshot.json"),
    # F130 / CL-1385: A1 and P1 are `_q19_alive` and `_q19_productive`,
    # which read this row only while the dial's retirement is not in force.
    19: Wiring("data/forward/regime_lag_dial.json", None, (),
               "regime_lag_dial", _m_regime_lag, "regime_lag_dial.json"),
    20: Wiring(_KC, _kc4_registrations, ("trial_id", "basis"),
               "kc4 registrations", _m_kc4_rows, "kc4_pool"),
    21: Wiring("data/forward/loop_kk_queue.json", _kk_effects,
               ("effect", "pair"), "kk_queue effects", _m_kk_effects,
               "loop_kk_queue.json"),
    22: Wiring(None, None, (), "tier budget", None,
               "tier budget records"),
    # strategy_id deliberately NOT required: instrument- and screen-level
    # trials legitimately register without one (12,548 of 22,622 — the
    # store's own shape, inspected 2026-09-05). Identity is trial_id.
    23: Wiring(_KC, _kc4_registrations, ("trial_id", "basis"),
               "kc4 registrations", _m_kc4_rows, "kc4_pool"),
    24: Wiring(None, None, (), "edge map", None, "edge-map records"),
    25: Wiring(None, None, (), "family conventions", None,
               "family convention records"),
    26: Wiring(_SP, None, (), "spawn record", None, "spawn records"),
    27: Wiring("data/forward/loop_extended_pilots.json", _extended_pilots,
               ("strategy_id", "family"), "pilot cases", _m_pilot_cases,
               "loop_extended_pilots.json"),
    28: Wiring(None, None, (), "spec ensembles", None,
               "ensemble variant records"),
    29: Wiring(None, None, (), "nested regime tests", None,
               "nested-test null records"),
    30: Wiring("data/calibration/judge_calibration.jsonl",
               _judge_calibration, ("batch_id", "strategy_id", "g1_state"),
               "judge_calibration", _m_judge_rows, "judge_calibration"),
    31: Wiring(_SP, None, (), "simplicity gate record", None,
               "multi spawn records"),
    # ~~32: Wiring(_SC, None, (), "scorecard", None, "scorecard workbook")~~ —
    # the workbook is retired from the tester (F97 / CL-334, addendum 810);
    # component 32 reads the forward lanes on the records (c32, _scorecard_g,
    # _forward_lane_a).
    32: Wiring(None, None, (), "forward lanes", None, "forward lane records"),
    33: Wiring("data/tester/registry.jsonl", _tester_registry,
               ("strategy_id", "spec_hash", "scorecard_status",
                "verified_on"), "tester registry", _m_registry_rows,
               "tester registry"),
    34: Wiring("data/tester/t0_parity.jsonl", _t0_parity,
               ("strategy_id", "data_date", "verdict", "spec_hash"),
               "t0_parity", _m_parity_rows, "t0_parity.jsonl"),
    35: Wiring(_T1, _t1, ("strategy_id", "equity"), "t1_state",
               _m_t1_holding, "t1_state"),
    36: Wiring(None, None, (), "twin records", None,
               "permanent-twin records"),
    37: Wiring(_TE, _telemetry_periods, ("strategy_id", "cusum_state"),
               "telemetry periods", _m_telemetry_rows, "telemetry"),
    38: Wiring(_TE, _telemetry_periods, ("shape", "strategy_id",
                                         "period_end", "stage"),
               "telemetry periods", _m_telemetry_rows, "telemetry"),
    39: Wiring(_T2, _t2, ("state", "why"), "t2_status", _m_t2_holding,
               "t2_status"),
    40: Wiring(_TE, _telemetry_periods, ("cusum_state",),
               "telemetry periods", _m_telemetry_rows,
               "CUSUM run-length record"),
    # CL-163 (2026-10-09): this row was component 39's, the T2 gate's
    # t2_status, under the judge's name. The record is now the judge's own
    # verdict ledger; its four lenses are `_q41` / `c41` (build_registry).
    41: Wiring(_TE, None, (), "verdict ledger", None,
               "verdict ledger (telemetry shape=verdict)"),
    42: Wiring(_TE, _telemetry_periods, ("dials_vs_f28",),
               "telemetry periods", _m_telemetry_rows, "telemetry"),
    43: Wiring(None, None, (), "candidate tables", None,
               "scheduler candidate tables"),
    44: Wiring("data/tester/t2_envelope_v1.json", None, (),
               "t2 envelope", None, "ramp review records"),
    45: Wiring(None, None, (), "netting results", None,
               "netting result records"),
    46: Wiring("data/kill_switch.json", None, (), "kill switch", None,
               "kill-switch drill record"),
    47: Wiring(_SO, None, (), "authority sign-off", None,
               "authority_signoff.json"),
    48: Wiring("data/health/lineage.jsonl", None, (), "lineage", None,
               "lineage records"),
    49: Wiring(_RQ, _review_queue, ("admitted_on", "action"),
               "review_queue", _m_review_rows, "review_queue"),
    50: Wiring("data/health/harness_ledger.jsonl", None, (),
               "harness ledger", _m_lessons, "harness ledger"),
}


# ---- third-sweep routing tables (2026-09-07) -------------------------------

#: Components whose record stores are owed only past the T1->T2 line;
#: their absence is judged against the verified stage.
STAGE_T2 = {22: "tier-budget re-ruling records",
            36: "permanent-twin records",
            40: "CUSUM run-length record",
            43: "scheduler candidate tables",
            45: "netting result records"}


def _batch_records_precondition(ctx) -> Tuple[Optional[bool], str]:
    """Creation-loop stations whose outputs live INSIDE batch/post_test
    rows: a dedicated store is not owed because none is defined — verified
    by the batches existing. Defining one is an ARCHITECTURE reflexion
    question, not an absence."""
    batches = ctx.jsonl("data/batches/batch_001.jsonl")
    if batches is None:
        return None, "batch records unreadable"
    return False, ("outputs live inside batch/post_test rows "
                   f"({len(batches)} rows in batch_001 alone); no "
                   "dedicated store is defined — reflexion question, "
                   "not a gap")


STAGE_BATCH = {24: "edge-map weight store", 25: "family-convention store",
               28: "ensemble-variant store", 29: "nested-test null store"}

#: Snapshot stores: G-lens = the snapshot's own provenance keys, present
#: and non-empty.
SNAPSHOT_G = {
    10: ("data/prospecting/crowding_gate.json", ("run_on", "seed_base")),
    18: ("data/tester/blocked_snapshot.json", ("as_of", "station")),
    # F130 / CL-1385: the label's provenance is the labeller that made the
    # accuracy record (governing: "each label cites the window and estimator
    # version"), not the retired lag dial's trial id.
    19: ("data/loop_state/regime_estimator_accuracy.json",
         ("labeller_version", "measured_on")),
    26: ("data/trials/cs_momentum_first_spawn.json",
         ("strategy_id", "basis")),
    31: ("data/trials/cs_momentum_first_spawn.json",
         ("decomposition", "basis")),
    44: ("data/tester/t2_envelope_v1.json", ("envelope_version", "basis",
                                             "ruled_on")),
    46: ("data/kill_switch.json", ("enabled",)),
    47: ("data/compliance/authority_signoff.json",
         ("authority", "signed_on")),
}


def snapshot_grounded(no: int, rel: str, keys: Tuple[str, ...]) -> Monitor:
    def m(ctx: MonitorContext) -> MonitorResult:
        qid = f"Q{no}.G1"
        d = ctx.json(rel)
        if d is None:
            return _waiting(qid, rel)
        missing = [k for k in keys if k not in d or d[k] in (None, "", [])]
        return MonitorResult(
            qid, GREEN if not missing else RED,
            (f"snapshot lacks provenance keys {missing}" if missing else
             f"snapshot carries its provenance ({', '.join(keys)})"),
            f"store={rel}")
    return m


def stage_lens_monitor(qid: str, store: str, precondition) -> Monitor:
    def m(ctx: MonitorContext) -> MonitorResult:
        return stage_monitor(qid, store, None, precondition, ctx)
    return m


def _scorecard_g(ctx: MonitorContext) -> MonitorResult:
    """~~workbook present and readable~~ — REPOINTED 2026-10-19 (F97 /
    CL-334, addendum 810). The old reading checked only that the FILE EXISTED
    and said "present and readable": a false GREEN on every night the book was
    torn (2026-10-15..19). Component 32's grounded question is *"Every field
    has provenance and version?"*; on the records that is each T1 period row
    carrying the basis of its running score."""
    # Each strategy's NEWEST row: the basis field arrived 2026-10-07 (L12), so
    # 9,367 older rows lack it by date, not by defect — measured 2026-10-19.
    newest = {}
    for r in (_telemetry_periods(ctx) or []):
        if r.get("stage") == "T1":
            sid = str(r.get("strategy_id"))
            if str(r.get("period_end") or "") >= str((newest.get(sid) or {}).get("period_end") or ""):
                newest[sid] = r
    rows = list(newest.values())
    if not rows:
        return _waiting("Q32.G1", "T1 period rows")
    need = ("strategy_id", "period_end", "running_score", "running_score_basis")
    bad = [r for r in rows if any(k not in r for k in need)]
    return MonitorResult(
        "Q32.G1", GREEN if not bad else AMBER,
        (f"every strategy's newest T1 period row ({len(rows)}) carries {list(need)}"
         if not bad else
         f"{len(bad)} of {len(rows)} strategies' newest T1 period rows lack one of "
         f"{list(need)}, e.g. {bad[0].get('strategy_id')} {bad[0].get('period_end')}"),
        "store=data/tester/telemetry.jsonl")


def _forward_lane_a(ctx: MonitorContext) -> MonitorResult:
    """Q32.A1 — *"Rows updated within one tick of telemetry?"*, on the records
    (F97 / CL-334, 2026-10-19; it replaces the workbook's age check). Each
    admitted strategy's last paper bar against its own series' newest bars:
    BEHIND (more than one bar behind) is AMBER and named. On 2026-10-19 it
    read 12 of 13 BEHIND — the stall the torn workbook caused, which no
    question asked about."""
    from adaptive_apex.health.forward_lane import lanes
    rows = lanes(ctx.root)
    if not rows:
        return _waiting("Q32.A1", "the tester registry")
    behind = [x for x in rows if x["verdict"] == "BEHIND"]
    unmeasured = [x for x in rows if x["verdict"] == "UNMEASURED"]
    note = (f"; UNMEASURED (no cached series): "
            + ", ".join(str(x["strategy_id"]) for x in unmeasured)) if unmeasured else ""
    if behind:
        shown = "; ".join(f"{x['strategy_id']} paper {x['paper_last']} vs series "
                          f"{x['series_newest']}" for x in behind[:6])
        return MonitorResult(
            "Q32.A1", AMBER,
            f"{len(behind)} of {len(rows)} admitted strategies' forward lanes are more "
            f"than one bar behind their own series: {shown}"
            + (f" (+{len(behind) - 6} more)" if len(behind) > 6 else "") + note,
            "stores=data/tester/registry.jsonl,data/tester/telemetry.jsonl,data/cache")
    return MonitorResult(
        "Q32.A1", GREEN,
        f"all {len(rows) - len(unmeasured)} measured lanes within one bar of their series" + note,
        "stores=data/tester/registry.jsonl,data/tester/telemetry.jsonl,data/cache")


def _harness_g(ctx: MonitorContext) -> MonitorResult:
    """The harness grounds ITSELF: every receipt cites its inputs (the
    schema refuses empty inputs_note, and this verifies the ledger on
    disk agrees with the schema's promise)."""
    # CL-170 (2026-10-09): COUNTED, streamed and uncapped. It judged the
    # ledger's first 20,000 receipts, so every newer one (2,242 on
    # 2026-10-09) was never checked; HC.read_attest had named this store
    # AMBER since 2026-10-07 and nothing repaired the read.
    rel = ctx.health_root.replace("\\", "/") + "/harness_ledger.jsonl"
    n = ctx.count_rows(rel)
    if n is None:
        return _waiting("Q50.G1", "tonight's harness ledger")
    bare = ctx.count_rows(rel, lambda r: not r.get("inputs_note")
                          or not r.get("run_on"), "bare_receipt")
    return MonitorResult(
        "Q50.G1", GREEN if not bare else RED,
        (f"{bare}/{n} receipts without cited inputs — the "
         "harness hallucinating its own evidence" if bare else
         f"all {n} receipts cite their inputs and run date"),
        "store=harness_ledger.jsonl (streamed, uncapped)")


def _lineage_alive(ctx: MonitorContext) -> MonitorResult:
    """A48: the truth-layer's liveness surface is the lineage log's own
    growth; while the loops are uninstrumented it is STARVING — the
    harness's gap, amber, never a neutral wait."""
    rel = ctx.health_root.replace("\\", "/") + "/lineage.jsonl"
    age = ctx.age_days(rel)
    if age is None:
        out, detail, note = _c48_empty(ctx)
        return MonitorResult("Q48.A1", out, detail, note or "lineage")
    return alive_monitor(48, rel, "lineage records")(ctx)


def _lineage_g(ctx: MonitorContext) -> MonitorResult:
    from .graphs import LineageRecorder
    events = LineageRecorder(root=ctx.health_root).events()
    if not events:
        out, detail, note = _c48_empty(ctx)
        return MonitorResult("Q48.G1", out, detail, note or "lineage")
    return MonitorResult("Q48.G1", GREEN,
                         f"{len(events)} lineage events, all attributed "
                         "(task + fact type on every event by schema)",
                         "store=lineage.jsonl")


def build_registry() -> Dict[str, Monitor]:
    """All 200 monitors. The registry's own test asserts completeness and
    that every skip names its input."""
    reg: Dict[str, Monitor] = {}
    # The bridge check rides component 1 as a second correct-lens
    # question (Q1.C2) — the universe graph's own integrity now includes
    # "approved means huntable" (addendum 210).
    def _bridge_monitor(ctx):
        out, detail, inputs = c1_bridge(ctx)
        return MonitorResult("Q1.C2", out, detail, inputs)
    reg["Q1.C2"] = _bridge_monitor
    for no in sorted(COMPONENTS):
        w = WIRINGS[no]
        reg[f"Q{no}.C1"] = correct_monitor(no, _CORRECT[no])
        if no == 41:
            # CL-163: the judge's own record, all three remaining lenses.
            for lens in ("A1", "G1", "P1"):
                reg[f"Q{no}.{lens}"] = _q41(lens)
            continue
        # ---- A ----
        if no == 48:
            reg[f"Q{no}.A1"] = _lineage_alive
        elif no == 32:                       # F97 / CL-334: the lanes, not the book
            reg[f"Q{no}.A1"] = _forward_lane_a
        elif w.artifact:
            reg[f"Q{no}.A1"] = alive_monitor(no, w.artifact, w.waiting_name)
        elif no in STAGE_T2:
            reg[f"Q{no}.A1"] = stage_lens_monitor(
                f"Q{no}.A1", STAGE_T2[no], t2_live_reached)
        elif no in STAGE_BATCH:
            reg[f"Q{no}.A1"] = stage_lens_monitor(
                f"Q{no}.A1", STAGE_BATCH[no], _batch_records_precondition)
        else:
            reg[f"Q{no}.A1"] = (
                lambda ctx, no=no, name=w.waiting_name:
                _waiting(f"Q{no}.A1", name))
        # ---- G ----
        if w.rows is not None and w.grounded_fields:
            reg[f"Q{no}.G1"] = grounded_monitor(
                no, w.rows, w.grounded_fields, w.grounded_store)
        elif no in SNAPSHOT_G:
            reg[f"Q{no}.G1"] = snapshot_grounded(no, *SNAPSHOT_G[no])
        elif no == 32:
            reg[f"Q{no}.G1"] = _scorecard_g
        elif no == 48:
            reg[f"Q{no}.G1"] = _lineage_g
        elif no == 50:
            reg[f"Q{no}.G1"] = _harness_g
        elif no in STAGE_T2:
            reg[f"Q{no}.G1"] = stage_lens_monitor(
                f"Q{no}.G1", STAGE_T2[no], t2_live_reached)
        elif no in STAGE_BATCH:
            reg[f"Q{no}.G1"] = stage_lens_monitor(
                f"Q{no}.G1", STAGE_BATCH[no], _batch_records_precondition)
        else:
            reg[f"Q{no}.G1"] = (
                lambda ctx, no=no, name=w.waiting_name:
                _waiting(f"Q{no}.G1", name))
        # ---- P ----
        if w.metric is not None:
            reg[f"Q{no}.P1"] = productive_monitor(no, w.metric,
                                                  w.waiting_name)
        elif no in STAGE_T2:
            reg[f"Q{no}.P1"] = stage_lens_monitor(
                f"Q{no}.P1", STAGE_T2[no] + " (yield chart)",
                t2_live_reached)
        elif no in STAGE_BATCH:
            reg[f"Q{no}.P1"] = stage_lens_monitor(
                f"Q{no}.P1", STAGE_BATCH[no] + " (yield chart)",
                _batch_records_precondition)
        elif no in (26, 31, 32, 44, 46, 47, 48):
            # Yield questions whose stage evidence is the same T2 line
            # (spawn counts, gate refusals, ramp yields, stop-outs) — or,
            # for 47, a question the spec itself leaves as a dash.
            reg[f"Q{no}.P1"] = stage_lens_monitor(
                f"Q{no}.P1", f"{w.grounded_store or w.waiting_name} "
                "yield series", t2_live_reached)
        else:
            reg[f"Q{no}.P1"] = (
                lambda ctx, no=no, name=w.waiting_name:
                _waiting(f"Q{no}.P1", name))
    # R-HC-VIS fix 3 (2026-09-17): component 26's yield question was a
    # stage-lens wait on T2 live. The creation funnel's own ledgers exist
    # NOW and nothing read them — see creation_funnel.py for the gap.
    reg["Q26.P1"] = _creation_funnel_monitor
    reg["Q19.P1"] = _q19_productive
    reg["Q19.A1"] = _q19_alive
    return reg


def _creation_funnel_monitor(ctx: MonitorContext) -> MonitorResult:
    """Q26.P1 — creation-funnel throughput, from the loop's own ledgers.

    Two rules, in order: (1) an ABSOLUTE one — STARVING (zero passes in
    the window against >= the judged floor) is AMBER tonight, whatever
    the chart says, because a rate of exactly zero with a large
    denominator is a fact, not an excursion; (2) otherwise the 14-day
    pass rate goes on the XmR chart like every other yield series. IDLE
    (below the judged floor) is WAITING with the input named — that is
    ALIVE's question, not this one's. The detail names the gate that ate
    the candidates: the surplus over any check that only asks 'starving
    or not'."""
    from .creation_funnel import (STARVING, IDLE, PASSES_REL,
                                  measure_creation_funnel)
    m = measure_creation_funnel(ctx.root, ctx.run_on)
    if m is None:
        return _waiting("Q26.P1", "spawn records (bg_passes/bg_failures)")
    inputs = (f"window={m['window_days']}d passes={m['passes_in_window']} "
              f"judged={m['judged_in_window']} last_pass={m['last_pass_on']}")
    if m["state"] == STARVING:
        return MonitorResult("Q26.P1", AMBER, str(m["statement"]), inputs)
    if m["state"] == IDLE or m["pass_rate"] is None:
        return MonitorResult(
            "Q26.P1", SKIPPED,
            f"UNMEASURED — waiting on: judged candidates in {PASSES_REL} "
            f"({m['statement']})", inputs)
    outcome, detail = ctx.chart_point("c26.creation_pass_rate_14d",
                                      float(m["pass_rate"]))
    return MonitorResult("Q26.P1", outcome, f"{detail}; {m['statement']}",
                         inputs)


def run_all(ctx: MonitorContext) -> List[MonitorResult]:
    """Every monitor, in id order. I09 HC-READ-ATTEST (2026-10-03): a
    monitor that read a store through the capped `jsonl` has the read
    stamped on its inputs_note — rows read against rows available, head
    or tail, TRUNCATED when the cap bit — so a receipt over a capped read
    says so in the same breath as its verdict."""
    reg = build_registry()
    out: List[MonitorResult] = []
    for qid in sorted(reg):
        ctx._touched = set()
        res = reg[qid](ctx)
        notes = [ctx.attest(rel) for rel in sorted(ctx._touched)]
        notes = [n for n in notes if n]
        ctx._touched = None
        if notes:
            res = MonitorResult(res.qid, res.outcome, res.detail,
                                (res.inputs_note + " || read: " if res.inputs_note
                                 else "read: ") + "; ".join(notes))
        out.append(res)
    return out


def read_attestation(ctx: MonitorContext) -> Dict[str, dict]:
    """rel -> {read, available, mode, truncated} for every capped read
    this run took — the nightly's HC.read_attest receipt reads it."""
    out: Dict[str, dict] = {}
    for rel, rec in ctx._reads.items():
        out[rel] = {"read": rec["read"], "limit": rec["limit"], "mode": rec["mode"],
                    "available": ctx.count_rows(rel),
                    "truncated": rel in ctx._truncated}
    return out


def coverage_of(results: Sequence[MonitorResult]) -> Dict[str, object]:
    evaluated = [r for r in results if r.outcome in (GREEN, AMBER, RED)]
    waiting = [r for r in results if r.outcome == SKIPPED]
    named = [r for r in waiting
             if "waiting on" in r.detail or "UNMEASURED" in r.detail]
    return {
        "wired": len(results),
        "evaluated": len(evaluated),
        "measuring_or_waiting": len(waiting),
        "waiting_named": len(named),
        "unnamed_skips": len(waiting) - len(named),   # must be 0
        "green": sum(1 for r in evaluated if r.outcome == GREEN),
        "amber": sum(1 for r in evaluated if r.outcome == AMBER),
        "red": sum(1 for r in evaluated if r.outcome == RED),
    }
