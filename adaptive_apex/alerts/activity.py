"""The ACTIVITY ACCOUNT on Telegram: what the live release is doing (F129 / CL-514,
RULED option 1 as R-CL514-1, ledger addendum 1043).

Hussain, verbatim: *"i need telegram to tell me more about what live copy is doing,
where its looking, forward testing results, how many strategies get created etc"*.

What this is: one line per existing record, each a count or the estate's OWN word,
read through the record's existing reader where one exists. It measures nothing new,
composes no overall number and decides nothing; no decision path reads it.

What it may never carry: a strategy figure. Content rule 3 (`content.py`) holds by
CONSTRUCTION and unchanged: nothing here reads `data/tester/strategy_metrics.json`,
and a store that carries metrics beside its counts (the judged rows, T1's equity,
the telemetry's running score) is read for its counts and words only. The canary in
`scripts/mc_f129_activity_feed.py` plants a recognisable value in every such field
and goes RED if one reaches a line. Figures on this channel are a separate later
build that amends rule 3 (R-CL514-1 (ii)).

How a line is dated: by its OWN record's newest day, never the clock (CL-72). The
caller's `day` is used for one thing only, saying how far a record is BEHIND it, so
that a stopped loop reads as stopped rather than as a quiet day. A rate window (the
funnel's seven days) ends at the newest judged day for the same reason.

How a line fails: `ABSENT` when its record is not there, `UNREAD` with the error's
type when it is there and cannot be read. Never a zero and never silence: one
unreadable record costs its own line and no other (`section` never raises).

`SOURCES` names what each line stands on, and is what the gate removes, record by
record, to prove the line reads it (R-CL514-1 (iii)).
"""
from __future__ import annotations

import json
import os
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Callable, Dict, List, Optional, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

READ, ABSENT, UNREAD = "READ", "ABSENT", "UNREAD"

PASSES_REL = "data/loop_state/bg_passes.jsonl"
FAILURES_REL = "data/loop_state/bg_failures.jsonl"
PROGRESS_REL = "data/loop_state/bg_progress.jsonl"
ALLOCATION_REL = "data/loop_state/bg_hunt_allocation.jsonl"
GAPS_REL = "data/loop_state/bg_data_gap_state.json"
POOL_REL = "data/trials/kc4_pool.jsonl"
RELEASES_REL = "data/governance/releases.json"
LIVE_STATE_REL = "data/live_state.json"
ORDER_JOURNAL_REL = "data/live/order_events.jsonl"
FABRIC_REL = "data/prospecting/fabric_ledger.jsonl"
TARGETING_REL = "data/prospecting/targeting_table.json"
REGISTRY_REL = "data/tester/registry.jsonl"
T0_REL = "data/tester/t0_parity.jsonl"
T1_REL = "data/tester/t1_state.jsonl"
T2_REL = "data/tester/t2_status.json"
TELEMETRY_REL = "data/tester/telemetry.jsonl"

#: The window the funnel reads. It is the funnel's own default, restated by name
#: so the line can say what it covers; `measure_creation_funnel` receives it.
FUNNEL_WINDOW_DAYS = 7
#: How many newest cells the "looking at" line reads, the funnel's own `tail_cells`
#: default. Chosen by that module; a day's cells can exceed its byte window, so the
#: line states a span of cells and never claims a whole day.
CELLS_TAIL = 3000
#: How many door names and target names a line prints. CHOSEN A PRIORI: enough to
#: say where the weight is, and short enough that the section stays well inside
#: Telegram's 4,096 characters beside its other lines.
NAMED_MAX = 3
TARGETS_NAMED_MAX = 5
#: The order a period's words are read in (`_exposure`): seeing a bar outranks a
#: later cycle's "no bar yet"; a fault outranks WAITING. The words are the reader's.
EXPOSURE_ORDER = ("ACTIVE", "QUIET", "STUCK", "BLOCKED", "STALE", "WAITING")


@dataclass(frozen=True)
class Line:
    name: str               # the key in SOURCES
    label: str
    state: str              # READ, ABSENT or UNREAD
    text: str               # the whole line as rendered
    day: Optional[str]      # the record's own newest day; None when not READ


def _read_json(root: str, rel: str) -> Optional[dict]:
    p = os.path.join(root, rel)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def _jsonl(root: str, rel: str) -> Optional[List[dict]]:
    """Every row of a store small enough to read whole; None when absent. A torn
    line from a concurrent append is skipped, as `rules._read_jsonl` skips it."""
    p = os.path.join(root, rel)
    if not os.path.exists(p):
        return None
    out: List[dict] = []
    with open(p, encoding="utf-8") as fh:
        for raw in _jsonl_rows.lines(fh):
            raw = raw.strip()
            if not raw:
                continue
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            if isinstance(row, dict):
                out.append(row)
    return out


def _tail(root: str, rel: str) -> Optional[List[dict]]:
    from adaptive_apex.health.creation_funnel import _tail_rows
    return _tail_rows(os.path.join(root, rel))


def _counts(c: Counter) -> str:
    return ", ".join(f"{k} {v}" for k, v in sorted(c.items(), key=lambda kv: (-kv[1], str(kv[0]))))


def _newest(days) -> Optional[str]:
    ds = [str(d)[:10] for d in days if d]
    return max(ds) if ds else None


def _within(d: str, day: str, days: int) -> bool:
    from adaptive_apex.health.creation_funnel import _in_window
    return _in_window(d, day, days)


def _behind(data_day: Optional[str], day: str) -> str:
    """How far the record is behind the digest day, in words; empty when it is not."""
    try:
        n = (date.fromisoformat(str(day)[:10]) - date.fromisoformat(str(data_day)[:10])).days
    except (TypeError, ValueError):
        return ""
    return f" [{n} days behind {str(day)[:10]}]" if n >= 2 else ""


class _Absent(Exception):
    """The record is not there. Carries the path the line names."""


# ---- one builder per line: (text, the record's own day). Each raises _Absent. ----

def _release(root: str) -> Tuple[str, Optional[str]]:
    from adaptive_apex.governance.live_root import release_state
    st = release_state(root)
    if not st.get("current"):
        raise _Absent(RELEASES_REL)
    acts = [h for h in st.get("history") or [] if h.get("release_id") == st["current"]]
    act = acts[-1] if acts else {}
    day = act.get("on")
    return f"release {st['current']}, {act.get('act', 'act not on record')} {day or ''}".rstrip(), day


def _live_bot(root: str) -> Tuple[str, Optional[str]]:
    d = _read_json(root, LIVE_STATE_REL)
    if d is None:
        raise _Absent(LIVE_STATE_REL)
    st = d.get("state") or {}
    lc = st.get("lifecycle") or {}
    ts = d.get("saved_ts")
    day = datetime.fromtimestamp(float(ts), tz=timezone.utc).date().isoformat() if ts else None
    return f"{lc.get('state')} on {lc.get('symbol')}, {len(st.get('orders') or {})} orders in its saved state", day


def _event_day(row: dict) -> Optional[str]:
    """An order event's day: the venue's own time where it gave one, else ours."""
    for key in ("ts_origin", "ts_observed"):
        v = row.get(key)
        if isinstance(v, str) and v:
            return v[:10]
        if isinstance(v, (int, float)):
            return datetime.fromtimestamp(float(v), tz=timezone.utc).date().isoformat()
    return None


def _orders(root: str) -> Tuple[str, Optional[str]]:
    from adaptive_apex.runtime.order_event_log import read
    p = os.path.join(root, ORDER_JOURNAL_REL)
    if not os.path.exists(p):
        raise _Absent(ORDER_JOURNAL_REL)
    res = read(p)
    day = _newest(_event_day(r) for r in res.rows)
    kinds = Counter(str(r.get("kind")) for r in res.rows)
    # CL-672: NUL residue is named apart from corruption, and still counted
    bad = (len(res.corrupt_lines) + len(getattr(res, "residue_lines", ()))
           + (1 if res.torn_tail else 0))
    return (f"{len(res.rows)} events on the journal" + (f" ({_counts(kinds)})" if kinds else "")
            + (f", {bad} lines unreadable" if bad else "")), day


def _judged_rows(root: str) -> Tuple[List[dict], List[dict]]:
    # F179 / CL-709: the judgement ledgers are read WHOLE. Their callers ask
    # for the newest judged DAY and a dated window; a byte tail answers
    # neither once a ledger grows, and `run_on` is not in file order.
    from adaptive_apex.health.creation_funnel import _ledger_rows
    passes = _ledger_rows(os.path.join(root, PASSES_REL))
    failures = _ledger_rows(os.path.join(root, FAILURES_REL))
    if passes is None:
        raise _Absent(PASSES_REL)
    if failures is None:
        raise _Absent(FAILURES_REL)
    return passes, failures


def _created(root: str) -> Tuple[str, Optional[str]]:
    passes, failures = _judged_rows(root)
    day = _newest(r.get("run_on") for r in passes + failures)
    if day is None:
        return "no judged row on record", None
    p = sum(1 for r in passes if str(r.get("run_on"))[:10] == day)
    f = sum(1 for r in failures if str(r.get("run_on"))[:10] == day)
    return f"{p} new strategies passed, {f} failed, on {day}, the newest judged day", day


def _funnel(root: str) -> Tuple[str, Optional[str]]:
    from adaptive_apex.health.creation_funnel import _in_window, measure_creation_funnel
    passes, failures = _judged_rows(root)
    day = _newest(r.get("run_on") for r in passes + failures)
    if day is None:
        return "no judged row on record", None
    m = measure_creation_funnel(root, day, window_days=FUNNEL_WINDOW_DAYS)
    if m is None:
        raise _Absent(PASSES_REL)
    from adaptive_apex.research.creation_route import NOMINATION, pass_kind
    # The funnel's figures are the HUNT's (F127, addendum 1198); a nomination is
    # counted apart, by the funnel's own owner of the split, so the line never
    # prints a hunt count beside a breakdown of passes it did not count.
    routes = Counter(str(r.get("route")) for r in passes if pass_kind(r) == NOMINATION
                     and _in_window(str(r.get("run_on"))[:10], day, FUNNEL_WINDOW_DAYS))
    n_nom = m.get("nomination_passes_in_window") or 0
    doors = ", ".join(f"{d} {n}" for d, n in (m.get("failing_doors") or [])[:NAMED_MAX])
    return (f"{m['state']}: {m['passes_in_window']} hunt passes"
            + f", {m['failures_in_window']} hunt failures in the {FUNNEL_WINDOW_DAYS} days to {day}; "
            + f"last hunt pass {m.get('last_pass_on') or 'not on record'}"
            + (f"; nominated: {n_nom} passes" + (f" ({_counts(routes)})" if routes else "") if n_nom else "")
            + (f"; doors failed most: {doors}" if doors else "")), day


def _record(root: str) -> Tuple[str, Optional[str]]:
    """The whole judgement record: CLAUDE.md's F09 pointer says any lifetime "N
    failed in M" comes from this reader, never the judged-row files alone."""
    from pathlib import Path
    from adaptive_apex.research import judgement_record as JR
    from adaptive_apex.research import loop_record as LR
    pool = Path(root) / POOL_REL
    for rel in (POOL_REL, PASSES_REL, FAILURES_REL):   # the reader skips a missing one and reads short
        if not (Path(root) / rel).exists():
            raise _Absent(rel)
    state = Path(root) / "data" / "loop_state"
    rec = JR.reconcile(pool=pool, passes=state / "bg_passes.jsonl", failures=state / "bg_failures.jsonl",
                       events=state / LR.EVENTS_BASENAME)
    c = JR.counts(rec)
    day = _newest(r.get("registered") for r in rec.values())
    return (f"{c['registered']} judgements registered, {c['passed']} passed, {c['failed']} failed, "
            f"{sum((c.get('open') or {}).values())} still open"), day


def _hunt(root: str) -> Tuple[str, Optional[str]]:
    rows = _tail(root, ALLOCATION_REL)
    if rows is None:
        raise _Absent(ALLOCATION_REL)
    plans = [r for r in rows if r.get("kind") == "plan"]
    if not plans:
        return "no plan row in the newest part of the record", None
    p = plans[-1]
    shadow = p.get("shadow") or {}
    return (f"plan of {p.get('run_on')}, phase {p.get('phase')}: focus "
            f"{', '.join(map(str, p.get('focus') or [])) or 'none'}; "
            f"{len(p.get('arms') or {})} arms, {len(shadow.get('arms') or [])} in the shadow slice"), p.get("run_on")


def _cells(root: str) -> Tuple[str, Optional[str]]:
    rows = _tail(root, PROGRESS_REL)
    if rows is None:
        raise _Absent(PROGRESS_REL)
    cells = [r for r in rows if r.get("cell")][-CELLS_TAIL:]
    if not cells:
        return "no cell in the newest part of the record", None
    parts = [str(r["cell"]).split("@") for r in cells]
    bars = Counter(p[1] if len(p) >= 3 else "no bar size" for p in parts)
    stamps = [str(r.get("t") or "")[:10] for r in cells if r.get("t")]
    day = _newest(stamps)
    span = f"from {min(stamps)} to {day}" if stamps else "undated"
    return f"newest {len(cells)} cells, {span}: {len({p[0] for p in parts})} instruments; by bar {_counts(bars)}", day


def _prospecting(root: str) -> Tuple[str, Optional[str]]:
    from adaptive_apex.reporting.crew_activity import project
    table = _read_json(root, TARGETING_REL)
    if table is None:
        raise _Absent(TARGETING_REL)
    if not os.path.exists(os.path.join(root, FABRIC_REL)):
        raise _Absent(FABRIC_REL)
    lo = (project(root).get("crews") or {}).get("LO") or {}
    looks = next((f"{s[0]} {s[1]}" for s in lo.get("stats") or [] if "looks" in str(s[1])), None)
    rows = table.get("rows") or []
    classes = Counter(str(r.get("asset_class")) for r in rows)
    first = ", ".join(str(r.get("instrument")) for r in rows[:TARGETS_NAMED_MAX])
    return ((f"{looks}; " if looks else "")
            + f"targeting table {len(rows)} rows, mode {table.get('mode')}, {_counts(classes)}"
            + (f"; first {first}" if first else "")), table.get("generated_on")


def _gaps(root: str) -> Tuple[str, Optional[str]]:
    d = _read_json(root, GAPS_REL)
    if d is None:
        raise _Absent(GAPS_REL)
    kinds = d.get("kinds") or {}
    body = "; ".join(f"{k} {v.get('cells_parked')} cells on {v.get('instruments_parked')} instruments"
                     for k, v in sorted(kinds.items()))
    return body or "nothing parked", d.get("as_of")


def _admitted(root: str) -> Tuple[str, Optional[str]]:
    """Through the one registry reader, so a strategy voided by ruling never reads as
    live (CL-395). That reader reads a missing file as empty, so absence is checked first."""
    from adaptive_apex.testing import forward_registry as FR
    if not os.path.exists(os.path.join(root, REGISTRY_REL)):
        raise _Absent(REGISTRY_REL)
    view = FR.read(root)
    day = _newest(r.get("verified_on") for r in list(view.live) + list(view.void))
    return (f"{len(view.live)} strategies live on the paper registry"
            + (f", {len(view.void)} more void by ruling" if view.void else "")), day


def _last_per_strategy(rows: List[dict]) -> Dict[str, dict]:
    return {str(r.get("strategy_id")): r for r in rows if r.get("strategy_id")}


def _t0(root: str) -> Tuple[str, Optional[str]]:
    rows = _jsonl(root, T0_REL)
    if rows is None:
        raise _Absent(T0_REL)
    last = _last_per_strategy(rows)
    return (_counts(Counter(str(r.get("verdict")) for r in last.values())) or "no verdict on record",
            _newest(r.get("checked_on") for r in last.values()))


def _t1(root: str) -> Tuple[str, Optional[str]]:
    rows = _jsonl(root, T1_REL)
    if rows is None:
        raise _Absent(T1_REL)
    last = _last_per_strategy(rows)
    held = sum(1 for r in last.values() if r.get("held"))
    day = _newest(r.get("last_date") for r in last.values())
    trades = sum(int(r.get("trades_this_step") or 0) for r in rows
                 if day and _within(str(r.get("last_date"))[:10], day, FUNNEL_WINDOW_DAYS))
    return (f"{len(last)} strategies stepping, {held} in a position, "
            f"{trades} paper trades in the {FUNNEL_WINDOW_DAYS} days to {day}"), day


CONSUMED_REL = "data/tester/consumed_bars.jsonl"


def _restated(root: str) -> Tuple[str, Optional[str]]:
    """F43 / CL-1266, PROVISIONAL Q-CL1266 (a), amos-assistant 2026-12-10: the
    consumed T1 returns the vendor has since restated, counted by
    `holder_restatement.restated_returns` against each series' daily cache
    file. Booked returns are UNCHANGED (re-marking waits on judge question
    Q1). A series whose cache file cannot be read is counted UNREAD, never
    clean."""
    rows = _jsonl(root, CONSUMED_REL)
    if rows is None:
        raise _Absent(CONSUMED_REL)
    from adaptive_apex.runtime.durable_replace import read_shared_text
    from adaptive_apex.testing import holder_restatement as hr
    series = {}
    for key in {str(r.get("series")) for r in rows}:
        sym, _, iv = key.partition("|")
        if iv != "1d":
            continue
        path = os.path.join(root, "data", "cache", sym.replace(".", "_") + "_daily.csv")
        try:
            text = read_shared_text(path)
        except OSError:
            continue
        pts = []
        for line in text.splitlines()[1:]:
            d, _, v = line.partition(",")
            try:
                pts.append((d, float(v.split(",")[0])))
            except ValueError:
                continue
        series[key] = pts
    got = hr.restated_returns(rows, series)
    unread = sum(1 for g in got if g.get("cause") == "UNREAD")
    hits = len(got) - unread
    day = _newest(r.get("consumed_on") for r in rows)
    # F43 / CL-1500 (R-CL1500-1, PROVISIONAL): which LEG drifted, and how far.
    # A count of restated returns cannot tell 1 bp from 12%; the leg's drift
    # (booked over the vendor's closes today, log) can. Decides nothing.
    legs = hr.legs_drift(rows, _jsonl(root, T1_REL) or [],
                         _jsonl(root, REGISTRY_REL) or [], series)
    moved = [g for g in legs if g.get("drift")]
    worst = (f"; {len(moved)} leg(s) booked off the vendor's closes, largest "
             f"{moved[0]['strategy_id']} {moved[0]['drift'] * 100:+.1f}% (log)"
             if moved else "; no leg booked off the vendor's closes")
    return (f"{hits} of {len(rows)} consumed returns restated by the vendor since T1 "
            f"booked them, {unread} series unread{worst}; booked returns unchanged "
            "(re-marking waits on Q1)"), day


def _t2(root: str) -> Tuple[str, Optional[str]]:
    d = _read_json(root, T2_REL)
    if d is None:
        raise _Absent(T2_REL)
    states = Counter(str(v.get("state")) for v in (d.get("status") or {}).values())
    return _counts(states) or "no state on record", d.get("as_of")


def _exposure(root: str) -> Tuple[str, Optional[str]]:
    """Strategy-days in the newest week of periods, by the exposure word each read.

    T1 writes a period row every cycle, about 46 a data day, and most cycles see no
    new bar, so the LAST row of a period reads WAITING even when an earlier cycle of
    that period saw the bar. A period therefore takes its most informative word:
    ACTIVE, else QUIET (it saw a bar), else its worst fault, else WAITING. The row's
    score fields are never touched: `exposure_of` reads the `exposure` key only."""
    from adaptive_apex.testing.forward_exposure import exposure_of
    p = os.path.join(root, TELEMETRY_REL)
    if not os.path.exists(p):
        raise _Absent(TELEMETRY_REL)
    seen: Dict[Tuple[str, str], set] = {}
    with open(p, encoding="utf-8") as fh:
        for raw in _jsonl_rows.lines(fh):
            if '"shape"' not in raw:
                continue
            try:
                r = json.loads(raw)
            except ValueError:
                continue
            if r.get("shape") != "period" or not r.get("strategy_id"):
                continue
            word = exposure_of(r)
            if word is not None:
                seen.setdefault((str(r["strategy_id"]), str(r.get("period_end"))[:10]), set()).add(word)
    if not seen:
        return "no exposure recorded", None
    day = max(k[1] for k in seen)
    words = Counter(next(w for w in EXPOSURE_ORDER if w in ws)
                    for (_sid, d), ws in seen.items() if _within(d, day, FUNNEL_WINDOW_DAYS))
    return f"strategy-days in the {FUNNEL_WINDOW_DAYS} days to {day}: {_counts(words)}", day


def _learning(root: str) -> Tuple[str, Optional[str]]:
    """The mechanism's key and status only: this reader's prose carries search
    statistics (finds per look, an arm's index) that have no place here."""
    from adaptive_apex.reporting.failure_learning import project
    d = project(root)
    lines = d.get("lines") or []
    if not lines:
        raise _Absent("data/loop_state/bg_hunt_allocation.jsonl and the other mechanism records")
    by: Dict[str, List[str]] = {}
    for ln in lines:
        by.setdefault(str(ln.get("status")), []).append(str(ln.get("key")))
    absent = d.get("absent") or []
    return ("; ".join(f"{s}: {', '.join(sorted(ks))}" for s, ks in sorted(by.items()))
            + (f"; no record for {', '.join(map(str, absent))}" if absent else "")), d.get("on")


#: The records that are one-off ACTS, not streams: an old date on them is when the
#: act happened, so it never reads as "behind".
ACTS = ("release", "admitted")

#: name -> (label, builder, the records it stands on). The research note's table
#: and the gate's removal plants are both read from this one list.
SOURCES: Tuple[Tuple[str, str, Callable[[str], Tuple[str, Optional[str]]], Tuple[str, ...]], ...] = (
    ("release", "live copy", _release, (RELEASES_REL,)),
    ("live_bot", "live bot", _live_bot, (LIVE_STATE_REL,)),
    ("orders", "live orders", _orders, (ORDER_JOURNAL_REL,)),
    ("created", "strategies created", _created, (PASSES_REL, FAILURES_REL)),
    ("funnel", "creation funnel", _funnel, (PASSES_REL, FAILURES_REL)),
    ("record", "all judgements", _record, (POOL_REL, PASSES_REL, FAILURES_REL)),
    ("hunt", "looking: hunt", _hunt, (ALLOCATION_REL,)),
    ("cells", "looking: cells", _cells, (PROGRESS_REL,)),
    ("prospecting", "looking: prospecting", _prospecting, (TARGETING_REL, FABRIC_REL)),
    ("gaps", "parked for data", _gaps, (GAPS_REL,)),
    ("admitted", "paper book", _admitted, (REGISTRY_REL,)),
    ("t0", "forward T0", _t0, (T0_REL,)),
    ("t1", "forward T1", _t1, (T1_REL,)),
    ("restated", "T1 returns restated", _restated, (CONSUMED_REL,)),
    ("t2", "forward T2", _t2, (T2_REL,)),
    ("exposure", "forward periods", _exposure, (TELEMETRY_REL,)),
    ("learning", "learning from failures", _learning, (ALLOCATION_REL,)),
)


def section(root: str = ".", *, day: str) -> Tuple[List[Line], Optional[str]]:
    """Every line, and the newest day any record carries. Never raises."""
    out: List[Line] = []
    for name, label, build, _rels in SOURCES:
        try:
            text, data_day = build(root)
            text = f"{label}: {text}" + (f" (as of {str(data_day)[:10]})" if data_day else " (undated)")
            if name not in ACTS:
                text += _behind(data_day, day)
            out.append(Line(name, label, READ, text, str(data_day)[:10] if data_day else None))
        except _Absent as e:
            out.append(Line(name, label, ABSENT, f"{label}: ABSENT, no record at {e}", None))
        except Exception as e:                              # noqa: BLE001
            # the type and the message's head: a message can quote a path, never a value we hold
            out.append(Line(name, label, UNREAD, f"{label}: UNREAD ({type(e).__name__}: {str(e)[:80]})", None))
    return out, _newest(ln.day for ln in out)
