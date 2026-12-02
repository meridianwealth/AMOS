"""The WEEKLY TRADING HEADLINE: five counts, one per stage of the trading pipeline,
for the ISO week just ended (F168 / CL-685, RULED as R-CL685-1, ledger note under
addendum 1250, e44a4864).

THE GAP, NAMED (R3). The estate reported activity, closes and alerts daily, and no
number said whether TRADING was moving. Process speed could rise while the trading
outcome did not, unseen. Hussain asked for "strategies with measured edge, and trades
in paper" (ledger note 308d38dd). Read as ARCH-06 §43 G6-2 defines edge, the first of
those cannot move before a leg reaches 1,260 forward bars (about five years; F178 /
CL-704). So the ruled headline is a LADDER: leading counts beside that lagging one
(research/R-F168-trading-first.md section 5; Kaplan & Norton, B; Bailey & López de
Prado's MinTRL, A).

    1  timing strategies CREATED that week (creation passes; holds apart)
    2  timing legs IN PAPER, and how many TRADED that week
    3  paper TRADES that week, timing and hold apart
    4  legs PAST the ruled 30-bar forward floor, and of those how many carry a rolling
       lower-95 edge above zero: an EARLY READ, NOT G6-2, within luck at ~30 bars
    5  G6-2 MET: n of N, window 1,260 bars

WORDING, binding (Hussain, R-CL683-1, ledger note under addendum 1251, b8fb8f98):
"by design we refuse the opinion that the market doesnt have edge. There is edge and
we need to figure out where it is at the right time and we need to capture it." A
zero here never reads as "no edge": a zero at creation reads as edge NOT YET FOUND
where or when the search looked.

HOW IT COUNTS, and the traps it is built against:
  * TRADES are the MAXIMUM `trades_this_step` per (strategy, last_date) step. A step
    is re-written by every replay, and a replay of a step whose entry already
    happened writes 0: measured 2026-11-16, 806 of 954 steps carry more than one
    row, and "the last row per step" read 5 trades against 66.
  * FORWARD BARS come from `forward_exposure.bar_path`, the estate's one reader of a
    paper path (bar_equity where present, else last_date and equity). The
    `bar_equity` field alone under-reads the older legs (2 past the floor against 11).
  * Everything is AS OF THE WEEK'S LAST DAY: rows and path points after it are not
    read, so a headline for a past week is reproducible. The caller passes the day;
    nothing here reads the clock (S8, CL-72).
  * A leg is IN A WEEK'S SET from the day it ENTERED paper: the earlier of its paper
    registry admission (`verified_on`, through `forward_registry.read`, the one
    registry reader) and its first DATED t1 row (F168 / CL-817). Each leg's first t1
    row is UNDATED (49 of 49 on the live store, 2026-11-19), and the earlier filter
    passed an undated row for ANY week, so stage 2 read every leg in every past week
    (14 timing legs from 2026-W16, months before any was in paper). The undated row
    still feeds the path reader; it never decides membership. Measured on the live
    stores 2026-11-19: every leg's first dated row falls 1 to 3 days AFTER its
    `verified_on` (40, 4 and 5 legs), so the registry arm covers a leg admitted late
    in a week whose first bar lands the next. A missing registry leaves the dated-bar
    arm alone, which lags by those days and never counts a leg before its first bar;
    it is not read as a zero. A leg with neither date is in no week's set.
  * A VOIDED leg leaves the set from the day its ruling voided it (F168 / CL-892;
    ledger addendum 665: *"VOID as not evidence and out of the forward book"*),
    read through `forward_holds.voided_on`, the void list's one parse. Its steps
    dated on or after that day are not counted as trades either. Before the
    ruling it counts as it then stood, so a past week still re-measures as it was.
  * A missing store RAISES `HeadlineAbsent` naming it, never a zero.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE: it measures each stage separately, so
the earliest stage at zero is readable (R-CL683-1 names the constraint from these
weekly figures), and it carries the G6-2 count every week, so the lagging figure is
never silently dropped because it does not move.

Content rule 3 (`alerts/content.py`) is AMENDED for these figures only by the same
ruling (R-CL514-1 (ii)). The headline prints COUNTS. It never prints a strategy's
figure, so no Sharpe, edge or equity value reaches a body.
"""
from __future__ import annotations

import datetime as dt
import os
from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

PASSES_REL = "data/loop_state/bg_passes.jsonl"
T1_REL = "data/tester/t1_state.jsonl"
#: The paper twin's trade rows (F95 / CL-801): what each fill was charged.
TELEMETRY_REL = "data/tester/telemetry.jsonl"
REGISTRY_REL = "data/tester/registry.jsonl"

#: The weekday the headline is carried on (Monday), for the ISO week just ended.
#: Chosen a priori with R-CL685-1, to align with `datetime.isocalendar`.
HEADLINE_WEEKDAY = 0

#: Paper-leg id prefixes that are buy-and-hold legs: the judgement record's HOLD-
#: prefix, and BH- for the hand-registered ISUS hold (BH-ISUS-001).
HOLD_LEG_PREFIXES = ("HOLD-", "BH-")


class HeadlineAbsent(RuntimeError):
    """A store the headline stands on is not there. Carries its path."""


@dataclass(frozen=True)
class Headline:
    week: str                    # ISO week, e.g. "2026-W46"
    start: str                   # its Monday
    end: str                     # its Sunday: every count is as of this day
    created_timing: int
    created_hold: int
    timing_legs: int
    timing_legs_traded: int
    trades_timing: int
    trades_hold: int
    legs: int
    past_floor: int
    early_lower95_positive: int
    early_lower95_positive_hold: int
    g62_met: int
    floor_bars: int
    g62_window_bars: int
    #: F95 / CL-801 (R-CL801-1 option T-prime, ledger addendum 1538): legs
    #: past the floor whose paper path could not be restated at the week's
    #: end (a fill with no registry rate on its bar date or the judge day).
    #: They are counted here and in no edge figure: UNMEASURED, never zero.
    unmeasured_legs: int = 0


def week_ended_before(day: str) -> Tuple[str, str, str]:
    """(ISO week label, Monday, Sunday) of the ISO week that ended before `day`'s week."""
    d = dt.date.fromisoformat(str(day)[:10])
    sunday = d - dt.timedelta(days=d.weekday() + 1)
    monday = sunday - dt.timedelta(days=6)
    y, w, _ = monday.isocalendar()
    return f"{y}-W{w:02d}", monday.isoformat(), sunday.isoformat()


def is_headline_day(day: str) -> bool:
    return dt.date.fromisoformat(str(day)[:10]).weekday() == HEADLINE_WEEKDAY


def is_hold_leg(strategy_id: str) -> bool:
    return str(strategy_id).startswith(HOLD_LEG_PREFIXES)


def _is_hold_pass(row: Mapping) -> bool:
    from adaptive_apex.research.judgement_record import HOLD_PREFIX
    return (str(row.get("family")) == "buy_and_hold"
            or str(row.get("strategy_id", "")).startswith(HOLD_PREFIX))


def _in(d: Optional[str], start: str, end: str) -> bool:
    return bool(d) and start <= str(d)[:10] <= end


def _t1_rows(root: str) -> List[dict]:
    from adaptive_apex.alerts.activity import _jsonl
    rows = _jsonl(root, T1_REL)
    if rows is None:
        raise HeadlineAbsent(T1_REL)
    return rows


def _passes(root: str) -> List[dict]:
    from adaptive_apex.health.creation_funnel import _ledger_rows
    rows = _ledger_rows(os.path.join(root, PASSES_REL))
    if rows is None:
        raise HeadlineAbsent(PASSES_REL)
    return rows


def admitted_on(root: str) -> Dict[str, str]:
    """{strategy_id: the day it was admitted to paper}, the EARLIEST `verified_on`
    across live and void rows, through the one registry reader. A missing registry
    is an empty map (module docstring: the dated-bar arm then stands alone)."""
    if not os.path.exists(os.path.join(root, REGISTRY_REL)):
        return {}
    from adaptive_apex.testing import forward_registry as FR
    view = FR.read(root)
    out: Dict[str, str] = {}
    for r in list(view.live) + list(view.void):
        sid, d = r.get("strategy_id"), str(r.get("verified_on") or "")[:10]
        if sid and d and (str(sid) not in out or d < out[str(sid)]):
            out[str(sid)] = d
    return out


def entered_paper(rows: Sequence[Mapping], admitted: Mapping[str, str]) -> Dict[str, str]:
    """{strategy_id: the day it entered paper} for every leg with a t1 row: the
    earlier of its admission and its first DATED t1 row. A leg with neither is left
    out: an undated row never places a leg in a week (CL-817)."""
    first: Dict[str, str] = {}
    ids = set()
    for r in rows:
        sid = r.get("strategy_id")
        if not sid:
            continue
        ids.add(str(sid))
        d = str(r.get("last_date") or "")[:10]
        if d and (str(sid) not in first or d < first[str(sid)]):
            first[str(sid)] = d
    out = {}
    for s in ids:
        days = [d for d in (first.get(s), admitted.get(s)) if d]
        if days:
            out[s] = min(days)
    return out


def step_trades(rows: Sequence[Mapping], end: str) -> Dict[Tuple[str, str], int]:
    """{(strategy, last_date): trades} as the MAXIMUM written for that step, steps
    after `end` left out. Never the last row: a replay writes 0 (module docstring)."""
    out: Dict[Tuple[str, str], int] = {}
    for r in rows:
        sid, d = r.get("strategy_id"), r.get("last_date")
        if not sid or not d or str(d)[:10] > end:
            continue
        k = (str(sid), str(d)[:10])
        try:
            n = int(r.get("trades_this_step") or 0)
        except (TypeError, ValueError):
            n = 0
        out[k] = max(out.get(k, 0), n)
    return out


def _returns(path: Sequence[Tuple[str, float]]) -> List[float]:
    eq = [v for _d, v in path]
    return [eq[i] / eq[i - 1] - 1.0 for i in range(1, len(eq)) if eq[i - 1] > 0]


def measure(root: str, *, day: str) -> Headline:
    """The headline for the ISO week that ended before `day`'s week. Raises
    `HeadlineAbsent` when a store is missing; never reads the clock."""
    from adaptive_apex.testing import evidence_sizing as ES
    from adaptive_apex.testing.dynamic_envelope import MIN_FORWARD_OBS
    from adaptive_apex.testing.forward_exposure import bar_path

    week, start, end = week_ended_before(day)
    passes = [p for p in _passes(root) if _in(p.get("run_on"), start, end)]
    rows = _t1_rows(root)
    # F95 / CL-801 (ledger addendum 1538): the paper path is read RESTATED at
    # the week's end (`paper_rate.restated_bar_path`), each fill at its own bar
    # date's registry rate, an UNPRICED fill at the judge day's, else the leg is
    # UNMEASURED. The trade rows are read once; an absent store restates none.
    from adaptive_apex.alerts.activity import _jsonl as _jl
    from adaptive_apex.testing.paper_rate import restated_bar_path
    trades = [r for r in (_jl(root, TELEMETRY_REL) or [])
              if r.get("shape") in ("trade", "bucket_fields")]
    rows_asof = [r for r in rows if not r.get("last_date") or str(r["last_date"])[:10] <= end]
    from adaptive_apex.testing.forward_holds import voided_on
    void_on = voided_on(root)
    entered = entered_paper(rows, admitted_on(root))
    legs = sorted(s for s, d in entered.items()
                  if d <= end and not (s in void_on and void_on[s] <= end))
    timing = [s for s in legs if not is_hold_leg(s)]

    steps = {k: n for k, n in step_trades(rows, end).items()
             if not (k[0] in void_on and k[1] >= void_on[k[0]])}
    week_steps = {k: n for k, n in steps.items() if k[1] >= start and n}
    trades_timing = sum(n for (s, _d), n in week_steps.items() if not is_hold_leg(s))
    trades_hold = sum(n for (s, _d), n in week_steps.items() if is_hold_leg(s))
    traded = {s for (s, _d) in week_steps if not is_hold_leg(s)} & set(timing)

    past = early = early_hold = g62 = unmeasured = 0
    for s in legs:
        full = restated_bar_path(rows_asof, [t for t in trades
                                             if str(t.get("decided_on") or "")[:10] <= end],
                                 s, judge_day=end)
        if not isinstance(full, list):
            if len(_returns([(d, v) for d, v in bar_path(rows_asof, s)
                             if d[:10] <= end])) >= MIN_FORWARD_OBS:
                unmeasured += 1
            continue
        path = [(d, v) for d, v in full if d[:10] <= end]
        rets = _returns(path)
        if len(rets) < MIN_FORWARD_OBS:
            continue
        past += 1
        rec = ES.evidence_sizing(rets)
        if rec.edge_lower_95 is not None and rec.edge_lower_95 > 0:
            early += 1
            early_hold += is_hold_leg(s)
        if rec.g62_lower_95 is not None and rec.g62_lower_95 > 0:
            g62 += 1
    return Headline(week=week, start=start, end=end,
                    created_timing=sum(1 for p in passes if not _is_hold_pass(p)),
                    created_hold=sum(1 for p in passes if _is_hold_pass(p)),
                    timing_legs=len(timing), timing_legs_traded=len(traded),
                    trades_timing=trades_timing, trades_hold=trades_hold,
                    legs=len(legs), past_floor=past,
                    early_lower95_positive=early, early_lower95_positive_hold=early_hold,
                    g62_met=g62, floor_bars=MIN_FORWARD_OBS,
                    g62_window_bars=ES.G62_WINDOW_BARS,
                    unmeasured_legs=unmeasured)


def render(h: Headline) -> str:
    """The headline as one message block. Counts only, and the ruled wording: a zero
    at creation is edge not yet found where or when the search looked."""
    created = (f"{h.created_timing} timing ({h.created_hold} hold)"
               + ("; edge not yet found where or when the search looked this week"
                  if h.created_timing == 0 else ""))
    return "\n".join([
        f"week {h.week} ({h.start} to {h.end})",
        f"1 created: {created}",
        f"2 in paper: {h.timing_legs} timing legs, {h.timing_legs_traded} traded",
        f"3 paper trades: {h.trades_timing} timing, {h.trades_hold} hold",
        f"4 past the {h.floor_bars}-bar floor: {h.past_floor} of {h.legs} legs; early lower-95 "
        f"above zero: {h.early_lower95_positive} ({h.early_lower95_positive_hold} hold), "
        "an early read, NOT G6-2, within luck at this length",
        f"5 G6-2 met: {h.g62_met} of {h.legs} (window {h.g62_window_bars:,} bars)",
    ])


def head_lines(root: str, *, day: str) -> List[str]:
    """What the activity message OPENS with on `day`: the headline on the headline
    weekday, nothing on any other day. Never raises: a missing store is one ABSENT
    line naming it, any other failure one UNREAD line, never a zero (as
    `activity.section` fails). Kept OUT of `activity.section` deliberately: that
    section's lines are the same set on every day (its gate's I3), and the
    headline's cadence is the caller's day, so it is placed at the message's head
    by `scripts/loop_alerts.py`, the sender R-CL685-1 names."""
    if not is_headline_day(day):
        return []
    label = "WEEKLY TRADING HEADLINE"
    try:
        return [f"{label}, {render(measure(root, day=day))}"]
    except HeadlineAbsent as e:
        return [f"{label}: ABSENT, no record at {e}"]
    except Exception as e:                                  # noqa: BLE001
        return [f"{label}: UNREAD ({type(e).__name__}: {str(e)[:80]})"]
