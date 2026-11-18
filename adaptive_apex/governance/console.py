"""A command-line tool's standard streams, set to UTF-8 before it prints (F21 / CL-853).

WHY. On Windows, Python writes a standard stream that is a pipe or a file in
the ANSI code page (cp1252 here), not UTF-8: *"Non-character devices such as
disk files and pipes use the system locale encoding (i.e. the ANSI
codepage)"* (Python docs, `sys.stdout`). Every session and the assistant run
the estate's tools through a pipe, so any arrow, em dash or section sign in a
tool's output raised UnicodeEncodeError and the tool died mid-listing
(`tools/order_keys.py --unkeyed-only`, `tools/log_fault.py --help`). 36 of 59
tools set nothing; of the 23 that did, `log_fault.py` set it AFTER argparse
had printed its help, and 21 set stdout only, so an argparse error on stderr
could still die. UTF-8 mode becomes Python's default only from 3.15 (PEP 686);
this estate runs 3.14.

WHAT. `utf8_stdio()` re-encodes stdout and stderr as UTF-8 with the
`backslashreplace` error handler: a character UTF-8 cannot carry (a lone
surrogate) is printed as its escape, never dropped and never fatal. It is
called as the FIRST statement of each tool's `main()`, so it runs before
argparse can print, and never at import, so a test importing a tool keeps
pytest's capture streams as they are. A stream without `reconfigure` (a test's
StringIO, a closed stream) is left alone.

`tests/test_cl853_tool_console_utf8.py` holds every `tools/*.py` to that rule.
"""
from __future__ import annotations

import sys

#: chosen a priori: UTF-8 encodes every str but a lone surrogate; for that one
#: case an escape keeps the information that `replace` ('?') would lose, and a
#: tool that dies on its own output is the defect this module exists to end.
ERRORS = "backslashreplace"


def utf8_stdio() -> None:
    """Set sys.stdout and sys.stderr to UTF-8 (`ERRORS`), where they can be."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors=ERRORS)
        except (ValueError, OSError):        # a closed or detached stream
            pass
