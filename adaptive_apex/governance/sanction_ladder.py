"""THE SANCTION LADDER — what follows a session's refused acts (R-LAW-4, RULED by
Hussain, ledger addendum 943; F121 / CL-448).

    "four rungs on refusal rows only — rung 0 the refusal row itself (act
    stopped and named, no cost); rung 1, a second refusal within 14 days, open
    claims released and new claims refused until the session's addendum
    explains the act; rung 2, a third, no new hand while the row stands and the
    record put to Hussain; rung 3, by his ruling only ... every rung reversible
    by ruling; nothing acts on a trailer or an attribution alone"
                                                       (addendum 943, option 1)

The evidence is ONE record: the shell law's refusal rows
(`adaptive_apex/governance/shell_law.py`), and of those only the rows whose act
was STOPPED (mode REFUSE). A report-only row stopped nothing, so it is no
refusal (*"the ladder has nothing to act on until the hook leaves
report-only"*, addendum 943 LEFTOVERS). A `Commit-Session` trailer, a nightly
attribution and the board's own events are never read here.

Readings of the ruled words this module had to make, each self-resolved and
PROVISIONAL (sent to amos-assistant, IN FORCE, AWAITING PRESENTATION):

    R-F121-1  "a second refusal within 14 days" and "a third" count REFUSE rows
              of one declared session in the 14 days ending on the reading
              day, that day included; rung 2 is three or more in that window.
    R-F121-2  "until the session's addendum explains the act": a refusal is
              explained by a line `REFUSAL EXPLAINED: <row id>` inside a
              ledger addendum whose heading names that session; rung 1's
              claim refusal lifts once every refusal in the window is
              explained. The rung itself stays on the record.
    R-F121-3  "reversible by ruling": a line `SANCTION REVERSED: <row id>`
              inside an addendum the committed ledger records RULED or
              RATIFIED by Hussain (`adopt_authority.ruled_index`, the reader
              the adopt route trusts) removes that row from every count.

Rung 3 is a ruling (addendum 943: "rung 3 is a ruling recorded in the ledger
and on the board") and is not computed here.
"""
from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set

CLAUSE = "R-LAW-4 (ledger addendum 943)"
WINDOW_DAYS = 14                     # addendum 943, "within 14 days" (a priori, Hussain's to move)
NONE = -1                            # no refusal in the window

_EXPLAINED = re.compile(r"^REFUSAL EXPLAINED:\s*(\S+)", re.M)
_REVERSED = re.compile(r"^SANCTION REVERSED:\s*(\S+)", re.M)


@dataclass
class Standing:
    session: str
    rung: int = NONE
    refusals: int = 0                          # REFUSE rows in the window, reversals removed
    unexplained: List[str] = field(default_factory=list)
    ids: List[str] = field(default_factory=list)

    @property
    def claims_refused(self) -> bool:
        return self.rung >= 1 and bool(self.unexplained)

    @property
    def hands_refused(self) -> bool:
        return self.rung >= 2


def _in_window(day: str, on: str) -> bool:
    try:
        d, o = _dt.date.fromisoformat(day[:10]), _dt.date.fromisoformat(on)
    except (TypeError, ValueError):
        return False
    return o - _dt.timedelta(days=WINDOW_DAYS - 1) <= d <= o


def _marks(ledger_text: str):
    """({session: explained ids}, reversed ids) from the committed ledger's
    addenda: an explanation counts only in an addendum whose heading names the
    session; a reversal only in one Hussain ruled (R-F121-2, R-F121-3)."""
    from adaptive_apex.governance import adopt_authority as AA
    blocks, _by_id, by_add = AA.ruled_index(ledger_text or "")
    explained: Dict[str, Set[str]] = {}
    reversed_: Set[str] = set()
    for n, text in blocks.items():
        head = text.split("\n", 1)[0]
        for rid in _EXPLAINED.findall(text):
            for s in re.findall(r"session ([A-Za-z0-9_.-]+)", head):
                explained.setdefault(s, set()).add(rid)
        if n in by_add:
            reversed_.update(_REVERSED.findall(text))
    return explained, reversed_


def standing(session: str, rows: Iterable[dict], *, on: str, ledger_text: str = "",
             marks=None) -> Standing:
    """`session`'s rung on `on`, from the refusal record's rows."""
    explained, reversed_ = marks if marks is not None else _marks(ledger_text)
    st = Standing(session)
    mine = explained.get(session, set())
    for r in rows:
        if r.get("kind") != "shell_refusal" or r.get("mode") != "REFUSE":
            continue
        if r.get("session") != session or not _in_window(str(r.get("on") or ""), on):
            continue
        rid = str(r.get("id") or "")
        if rid in reversed_:
            continue
        st.refusals += 1
        st.ids.append(rid)
        if rid not in mine:
            st.unexplained.append(rid)
    st.rung = NONE if st.refusals == 0 else min(st.refusals - 1, 2)
    return st


def standings(rows: List[dict], *, on: str, ledger_text: str = "") -> Dict[str, Standing]:
    marks = _marks(ledger_text)
    names = sorted({r.get("session") for r in rows if r.get("session")})
    return {s: standing(s, rows, on=on, marks=marks) for s in names}


def live_standings(*, on: str, live=None, ledger_text: Optional[str] = None) -> Dict[str, Standing]:
    """Every session's standing on `on`, from the live refusal record; the
    committed ledger is read only when some refused act sits in the window."""
    from adaptive_apex.governance import live_root, shell_law
    root = live_root.live_root(live)
    rows = [r for r in shell_law.read_rows(root)
            if r.get("mode") == "REFUSE" and _in_window(str(r.get("on") or ""), on)]
    if not rows:
        return {}
    return standings(rows, on=on, ledger_text=_committed_ledger(root) if ledger_text is None
                     else ledger_text)


def refusal_words(st: Standing, act: str) -> str:
    """The refusal a route prints, naming the rung and the clause."""
    if act == "claim":
        return (f"REFUSED by {CLAUSE}: {st.session} is on rung {st.rung} "
                f"({st.refusals} refused act(s) in {WINDOW_DAYS} days); a new claim waits until "
                f"its addendum explains each one with a line `REFUSAL EXPLAINED: <id>` "
                f"(unexplained: {', '.join(st.unexplained)})")
    return (f"REFUSED by {CLAUSE}: {st.session} is on rung {st.rung} "
            f"({st.refusals} refused act(s) in {WINDOW_DAYS} days); no new hand while the "
            f"rows stand, and the record goes to Hussain (ids: {', '.join(st.ids)})")


def live_standing(session: Optional[str], *, on: str, live=None, ledger_text: Optional[str] = None
                  ) -> Optional[Standing]:
    """The standing read from the live refusal record and the COMMITTED
    ledger. None when no session is named."""
    if not session:
        return None
    from adaptive_apex.governance import live_root, shell_law
    root = live_root.live_root(live)
    rows = [r for r in shell_law.read_rows(root)
            if r.get("session") == session and r.get("mode") == "REFUSE"
            and _in_window(str(r.get("on") or ""), on)]
    if not rows:
        return Standing(session)             # nothing refused: the ledger is never read
    if ledger_text is None:
        ledger_text = _committed_ledger(root)
    return standing(session, rows, on=on, ledger_text=ledger_text)


def _committed_ledger(root) -> str:
    import subprocess
    from adaptive_apex.governance import git_env
    r = subprocess.run(["git", "-C", str(root), "show", "HEAD:MILESTONE_LEDGER.md"],
                       capture_output=True, env=git_env.scrubbed())
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""
