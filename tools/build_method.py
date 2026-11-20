"""Print the BUILD METHOD from its one record, at the moment a build starts.

    py -3.14 tools/build_method.py            # addendum 411 + FIX_DRILL's order
    py -3.14 tools/build_method.py --check    # read both, print nothing, exit 0/2

F152 / CL-635. Hussain's build method lives in ONE place, ledger addendum 411
(verbatim), and the drill's order in ONE place, `FIX_DRILL.md` ("The one copy
... none restates it"). The `build-method` skill under `.claude/skills/` runs
this tool when it is invoked, so the text a session works from is READ from
those records at that moment and is never a copy that can drift. Nothing of
either record is written in this file or in the skill; the test
`tests/test_build_method_skill.py` holds that.

What it prints, in order:
  1. addendum 411's block from the live tree's `MILESTONE_LEDGER.md`, exactly
     as the ledger holds it (`ruling_record.addendum_block`);
  2. `FIX_DRILL.md`'s step table, exactly as the file holds it;
  3. the FIRST line of each dated note or addition in `FIX_DRILL.md`, with its
     line number — an index of the close-out rules (LEFTOVERS, HAND-OFF, the
     close route), to be read in the file, never restated here.

It FAILS LOUDLY: if the ledger cannot be read, addendum 411 is absent, its
heading no longer names the build method, or the drill's table cannot be
found, it prints a STOP line naming the cause and exits 2. A session that sees
that line stops and tells Hussain; it never rebuilds the method from memory,
which is the failure this tool exists to end.

Both files are read from `live_root` — from a worktree, that is the main
working tree, the same answer every control record uses (ARCH-06 §28.F).
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

METHOD_ADDENDUM = 411
# The heading words that identify the block as the method (not the method's text).
HEADING_MARK = "THE BUILD METHOD"
DRILL_NAME = "FIX_DRILL.md"
STOP = "BUILD METHOD UNREADABLE — STOP"

_TABLE_HEAD = re.compile(r"^\|\s*#\s*\|\s*Step\s*\|")
_DATED = re.compile(r"^\*Dated (note|addition|correction)")


class MethodUnreadable(Exception):
    """The record could not be read; the message names the cause."""


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as e:
        raise MethodUnreadable(f"{path}: {e}") from e


def method_block(ledger_text: str, n: int = METHOD_ADDENDUM) -> str:
    """Addendum `n`'s block as the ledger holds it; refuses if absent or not the method."""
    from adaptive_apex.governance.ruling_record import addendum_block

    block = addendum_block(ledger_text, n)
    if not block or not block.strip():
        raise MethodUnreadable(f"addendum {n} is not in the ledger")
    head = block.splitlines()[0]
    if HEADING_MARK not in head:
        raise MethodUnreadable(
            f"addendum {n}'s heading no longer names the build method: {head[:120]!r}")
    return block.rstrip() + "\n"


def drill_table(drill_text: str) -> str:
    """FIX_DRILL.md's step table, every line from its header to its last row."""
    lines = drill_text.splitlines()
    start = next((i for i, l in enumerate(lines) if _TABLE_HEAD.match(l)), None)
    if start is None:
        raise MethodUnreadable(f"{DRILL_NAME}: the step table's header was not found")
    end = start
    while end + 1 < len(lines) and lines[end + 1].startswith("|"):
        end += 1
    if end - start < 3:
        raise MethodUnreadable(f"{DRILL_NAME}: the step table has no rows")
    return "\n".join(lines[start:end + 1]) + "\n"


def drill_index(drill_text: str, width: int = 170) -> str:
    """One line per dated note or addition: its line number and opening words."""
    out = []
    for i, l in enumerate(drill_text.splitlines(), 1):
        if _DATED.match(l):
            out.append(f"  {DRILL_NAME}:{i}  {l[:width]}{'…' if len(l) > width else ''}")
    return "\n".join(out) + "\n"


def render(root=None) -> str:
    from adaptive_apex.governance.live_root import ledger_path, live_root

    lp = ledger_path(root)
    dp = live_root(root) / DRILL_NAME
    block = method_block(_read(lp))
    drill = _read(dp)
    return (
        f"=== THE BUILD METHOD — {lp}, addendum {METHOD_ADDENDUM}, read now ===\n\n"
        f"{block}\n"
        f"=== THE DRILL'S ORDER — {dp}, its step table, read now ===\n\n"
        f"{drill_table(drill)}\n"
        f"=== THE DRILL'S DATED RULES — read each in {DRILL_NAME} at its line ===\n\n"
        f"{drill_index(drill)}"
    )


def _session_name():
    """The session running this tool: AMOS_SESSION, else the declared name of
    the Claude Code session in this process's chain (the skill runs the tool
    from inside it); None when neither is known."""
    name = os.environ.get("AMOS_SESSION")
    if name:
        return name
    from adaptive_apex.governance import session_identity as SI
    r = SI.live_reading(None)
    o = r.observed
    return o.name if o is not None and o.declared else None


def dispatch_block(root=None, session=None) -> str:
    """F160 / CL-658 (R-CL658-2, RULED option (b), ledger note under 1151):
    the session's dispatched hand, beside the method. The SessionStart hook
    prints it after /clear (its matchers gained `clear`); this is the same
    line where every build begins, so a session that missed the start text
    still reads its next cluster. Empty when the session holds no dispatched hand; one
    line naming the failure when it cannot be read, never a stop."""
    try:
        from adaptive_apex.governance import assignments as AS
        from adaptive_apex.governance import dispatcher as DSP
        from adaptive_apex.governance.live_root import live_root
        session = session or _session_name()
        live = live_root(root)
        try:        # CL-897: the close queue, so the lines are read NOW; unreadable, they print as handed
            from adaptive_apex.governance import close_queue as CQ
            jobs = CQ.fold(CQ.read(CQ.record_path(live)))
        except Exception:  # noqa: BLE001 - start_lines then prints every hand with its stored words
            jobs = None
        lines = DSP.start_lines(AS._rows(AS.ledger_path()), session,
                                DSP.read_rows(DSP.batch_path(live)), jobs=jobs,
                                open_rows=DSP.open_rows_now())   # F160 / CL-952: joined rows read now
    except Exception as e:  # noqa: BLE001 - the method above stands; this is named, never silent
        return f"\n=== YOUR NEXT CLUSTER — could not read the dispatcher ({type(e).__name__}: {e}) ===\n"
    if not lines:
        return ""
    return ("\n=== YOUR NEXT CLUSTER — the dispatcher's hand (F160 / CL-658), read now ===\n\n"
            + "\n".join(lines) + "\n")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="read both records, print nothing")
    ap.add_argument("--root", default=None, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    try:
        text = render(a.root)
    except MethodUnreadable as e:
        print(f"{STOP}: {e}. Do not build from memory; tell Hussain.")
        return 2
    except Exception as e:  # any other failure is the same stop, named
        print(f"{STOP}: {type(e).__name__}: {e}. Do not build from memory; tell Hussain.")
        return 2
    if not a.check:
        print(text, end="")
        print(dispatch_block(a.root), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
