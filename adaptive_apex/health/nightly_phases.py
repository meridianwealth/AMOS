"""Where the nightly's hours went: one stamp per step, read back (F120 / CL-1029).

THE GAP, NAMED BEFORE THE BUILD (R3). The 02:30 health nightly
(`scripts/run_health_checker.py` main) runs about sixty steps in one process
under its scheduled task's PT3H limit, and CL-726's bound ends it at that
limit. Until this module it recorded no step's time: the bound could say only
which receipt it had reached, and a completed run's length was known only to
the watcher's five-minute sighting. On 2026-12-01 the run was cut "after
receipt HC.cost.fixed_fee_parity (280 so far)", and which step had grown
could not be read from any store (measured, `research/R-CL1029-nightly-step-times.md`).

WHAT IT DOES.
  * `Steps` prints a stamp when each step starts and when it finishes, in the
    close's own stamp format (`governance/close_phases.stamp_line`, F237 /
    CL-891), so the reader already tested on the close reads the nightly too.
    The nightly's stdout is `runner.log` (the task's `>>` redirect), so the
    stamps land in the log that already carries each night's summary line.
    Every step is one `mark(label)` placed on the line before its numbered
    comment ("# 6za."); `unmarked_steps` reads the source and names any
    numbered step without one, so a step added later is timed or a test fails.
  * At the cut, `at_cut` prints a `NIGHTLY CUT AT <stamp>` line and returns
    what the bound says: the step in progress and how long it had run, the
    longest finished steps, and the receipts so far. A cut night names its
    own grower.
  * `nights` reads `runner.log` back, one entry per night, and `report_line`
    says, for the newest night that ENDED (finished, or cut), its length, its
    longest steps, the step open at a cut (a FLOOR, never a duration), and
    the step that grew most against the previous stamped night.

THREE READINGS ARE KEPT APART, as in `close_phases`: a finished step has
seconds; a step open at the cut has a floor (`at_least`); a night with no
stamp (every night before this build) reads UNMEASURED, never 0.

WHAT IT DOES NOT DO. It sets no budget for any step and alarms on nothing: a
per-step budget is a new number in a decision path, which is R-CL1029-1's and
not this build's. A stamp is wall-clock time with one-second resolution, so a
step's seconds include whatever else the machine ran at the time (the close
queue, a promotion attempt, the ruled-behaviour renewal): elapsed, not CPU.
The clock is the caller's (S8): `Steps` reads only the clock it is handed.

*(F275 / CL-1633, 2026-12-23, R-CL1633-1 RULED by Hussain, ledger addendum 1991, "option f
approved"; research/R-CL1633-nightly-step-budget.md:)* ONE colour is now read from the stamps, and it
is the whole night's, never a step's: `margin_reading` says whether the last ENDED night used more
than `MARGIN_SHARE` of the task's own limit, which the caller reads from the task. Still no step has
a budget: the four steps found per-step spread alarms fire on 4 of 17 healthy nights, while the
night's share of its limit is the symptom that a cut costs (the 16 steps after 6za, the page among
them).
"""
from __future__ import annotations

import datetime as _dt
import re
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from adaptive_apex.governance import close_phases as CP

#: The whole run's phase name, and the prefix of every step's.
RUN = "nightly"
STEP = "nightly step "
#: The line `at_cut` prints, read back as the end of a cut night.
CUT = "NIGHTLY CUT AT "
CUT_LINE = re.compile(r"^" + re.escape(CUT) + r"(?P<t>\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)\s*$", re.M)
#: A numbered step comment at main's own indent: "    # 6za. F91 / ...".
NUMBERED = re.compile(r"^    # (?P<label>\d+[a-z0-9-]*)\. ", re.M)
MARK = re.compile(r"^    _steps\.mark\(\"(?P<label>[^\"]+)\"\)\s*$", re.M)
#: How many finished steps the bound and the report name.
TOP_N = 3

#: R-CL1633-1 (RULED, addendum 1991): the share of the task's OWN limit past which the last ended
#: night reads AMBER. Derived from data: the worst night-to-night rise on the record, 2244 s
#: (2026-12-11 to 12-12), fits inside the quarter the line leaves (4500 s under PT5H, 2700 s under
#: PT3H), so a night just under the line plus the worst rise seen still finishes. A share, never
#: seconds, so the line moves with the limit.
MARGIN_SHARE = 0.75


def _utc(t: float) -> _dt.datetime:
    return _dt.datetime.fromtimestamp(t, _dt.timezone.utc).replace(tzinfo=None)


def _say(line: str) -> None:
    print(line, flush=True)


class Steps:
    """The nightly's step stopwatch. `clock` returns epoch seconds (the
    nightly hands it `time.time`); `out` prints a line. It never raises: a
    stamp that cannot be printed costs the stamp, never the run."""

    def __init__(self, clock: Callable[[], float], out: Optional[Callable[[str], None]] = None):
        self._clock = clock
        self._out = out or _say
        self.started: Optional[float] = None
        self.current: Optional[Tuple[str, float]] = None
        self.done: List[Tuple[str, float]] = []

    def _stamp(self, name: str, edge: str, t: float) -> None:
        try:
            self._out(CP.stamp_line(name, edge, _utc(t)))
        except Exception:                                   # a stamp never ends the run
            pass

    def begin(self) -> None:
        t = self._clock()
        self.started = t
        self._stamp(RUN, "started", t)

    def _close_current(self, t: float) -> None:
        if self.current is not None:
            name, t0 = self.current
            self._stamp(STEP + name, "finished", t)
            self.done.append((name, t - t0))
            self.current = None

    def mark(self, label: str) -> None:
        """The previous step finished and `label` starts."""
        try:
            t = self._clock()
            self._close_current(t)
            self.current = (label, t)
            self._stamp(STEP + label, "started", t)
        except Exception:
            pass

    def end(self) -> None:
        try:
            t = self._clock()
            self._close_current(t)
            self._stamp(RUN, "finished", t)
        except Exception:
            pass

    def longest(self, n: int = TOP_N) -> List[Tuple[str, float]]:
        return sorted(self.done, key=lambda d: -d[1])[:n]

    def at_cut(self, receipts: Sequence = ()) -> str:
        """The bound's words at the cut: prints the CUT line (the reader's end
        of a cut night), then returns where the run was and where its time went."""
        t = self._clock()
        try:
            self._out(CUT + _utc(t).strftime(CP.STAMP_FORMAT))
        except Exception:
            pass
        parts = []
        if self.current is not None:
            name, t0 = self.current
            parts.append(f"in step {name} (running {t - t0:.0f} s, since "
                         f"{_utc(t0).strftime(CP.STAMP_FORMAT)})")
        else:
            parts.append("between steps")
        if receipts:
            parts.append(f"after receipt {getattr(receipts[-1], 'question_id', '?')} "
                         f"({len(receipts)} so far)")
        else:
            parts.append("before the first receipt")
        top = self.longest()
        if top:
            parts.append("longest finished: " + ", ".join(f"{k} {s:.0f} s" for k, s in top))
        return "; ".join(parts)


def unmarked_steps(source: str) -> List[str]:
    """Every numbered step comment in `source` (the nightly's main) that is not
    immediately preceded by its own `_steps.mark("<label>")` line."""
    lines = source.splitlines()
    out = []
    for i, line in enumerate(lines):
        m = NUMBERED.match(line)
        if not m:
            continue
        label = m.group("label")
        prev = lines[i - 1] if i else ""
        pm = MARK.match(prev)
        if not pm or pm.group("label") != label:
            out.append(label)
    return out


# --------------------------------------------------------------------------
# The reader: runner.log back to nights and steps.
# --------------------------------------------------------------------------

_RUN_START = re.compile(r"^\s*phase: " + re.escape(RUN) + r" started (?P<t>\S+)\s*$", re.M)


def nights(text: str) -> List[dict]:
    """One entry per stamped night, oldest first: {started, ended, how, steps,
    at_least, open, seconds}. `how` is "finished", "cut" (the bound's CUT
    line), "unended" (a later night started and this one has neither: a crash
    or an external kill) or "running" (the newest, with neither yet)."""
    text = text or ""
    starts = list(_RUN_START.finditer(text))
    out: List[dict] = []
    for i, m in enumerate(starts):
        block = text[m.start(): starts[i + 1].start() if i + 1 < len(starts) else len(text)]
        cut = CUT_LINE.search(block)
        sp = CP.split(block, ended=cut.group("t") if cut else None)
        whole = sp["seconds"].get(RUN)
        if whole is not None:
            how, ended = "finished", None
        elif cut:
            how, ended = "cut", cut.group("t")
        else:
            how, ended = ("unended" if i + 1 < len(starts) else "running"), None
        if how == "finished":
            ended = (CP._ts(m.group("t")) + _dt.timedelta(seconds=whole)).strftime(CP.STAMP_FORMAT)
        seconds = (whole if whole is not None
                   else (CP._ts(ended) - CP._ts(m.group("t"))).total_seconds() if ended else None)
        strip = lambda d: {k[len(STEP):]: v for k, v in d.items() if k.startswith(STEP)}
        out.append({"started": m.group("t"), "ended": ended, "how": how, "seconds": seconds,
                    "steps": strip(sp["seconds"]), "at_least": strip(sp["at_least"]),
                    "open": strip(sp["open"])})
    return out


def grew(prev: Optional[dict], night: dict) -> Optional[Tuple[str, float, float]]:
    """(step, before, now) for the step whose time rose most against `prev`,
    counting a cut step's floor as its time; None when no step can be compared."""
    if not prev:
        return None
    best = None
    now = dict(night["steps"], **night["at_least"])
    for k, v in now.items():
        if k in prev["steps"]:
            d = v - prev["steps"][k]
            if best is None or d > best[2] - best[1]:
                best = (k, prev["steps"][k], v)
    return best


def margin_reading(text: str, limit_s: Optional[float], limit_label: str = "",
                   share: float = MARGIN_SHARE) -> Tuple[str, str]:
    """(state, line) for the newest ENDED night against `share` of the task's limit (R-CL1633-1).
    state is "OVER" (the one AMBER), "UNDER", "UNMEASURED" (no ended night with a length: never 0)
    or "NO-LIMIT" (the task sets none, so no share exists). A cut night's length runs to its cut, so
    a night cut at its limit reads OVER. The line names the night's length and the limit."""
    ns = [n for n in nights(text) if n["how"] in ("finished", "cut") and n["seconds"] is not None]
    if not ns:
        return "UNMEASURED", "margin UNMEASURED: no ended night in runner.log carries a length (CL-1633)"
    n = ns[-1]
    if not limit_s:
        return "NO-LIMIT", (f"margin: last night {n['started']} took {n['seconds']:.0f} s; "
                            "the task sets no limit, so no share is read (CL-1633)")
    lab = f"{limit_label} = " if limit_label else ""
    line_s = share * limit_s
    used = n["seconds"] / limit_s
    words = (f"last night {n['started']} took {n['seconds']:.0f} s, {used:.0%} of the task's limit "
             f"{lab}{limit_s:.0f} s")
    if n["seconds"] > line_s:
        return "OVER", (f"margin OVER: {words}, past the {share:.0%} line at {line_s:.0f} s "
                        "(R-CL1633-1): the night is using the room a cut would take")
    return "UNDER", f"margin: {words}, under the {share:.0%} line ({n['seconds']:.0f} of the {line_s:.0f} s line)"


def report_line(text: str) -> str:
    """The newest ENDED night's steps, in one line, for the nightly's own
    receipt and the operator. Says UNMEASURED when no night is stamped."""
    ns = [n for n in nights(text) if n["how"] != "running"]
    if not ns:
        return "steps UNMEASURED: no night in runner.log carries step stamps (CL-1029)"
    n = ns[-1]
    prev = next((p for p in reversed(ns[:-1]) if p["steps"]), None)
    head = f"last stamped night {n['started']} {n['how'].upper()}"
    if n["seconds"] is not None:
        head += f" after {n['seconds'] / 60:.0f} min"
    parts = [head]
    top = sorted(n["steps"].items(), key=lambda kv: -kv[1])[:TOP_N]
    if top:
        parts.append("longest steps: " + ", ".join(f"{k} {v:.0f} s" for k, v in top))
    if n["at_least"]:
        parts.append("open at the cut: " + ", ".join(f"{k} at least {v:.0f} s"
                                                     for k, v in n["at_least"].items()))
    elif n["open"]:
        parts.append("open when it ended: " + ", ".join(sorted(n["open"])))
    g = grew(prev, n)
    if g:
        parts.append(f"grew most since {prev['started'][:10]}: {g[0]} {g[1]:.0f} -> {g[2]:.0f} s")
    return "; ".join(parts)
