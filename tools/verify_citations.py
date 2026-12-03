r"""Does the addendum you are about to commit cite anything real?

    py -3.14 tools/verify_citations.py              # the newest addendum
    py -3.14 tools/verify_citations.py --audit      # every addendum, reported
    py -3.14 tools/verify_citations.py --number 413

REG-35e's gate, at the command line. The suite is the real guardrail — it is
tracked, and it runs under the standing rule *"run the full suite after each
file changed"*. This exists so the answer is available BEFORE the run, which
matters because `MILESTONE_LEDGER.md` is append-only: a bad claim committed
is a bad claim forever, correctable but never removable.

**It never reads the language of a claim.** 35e's first design was a keyword
gate and its break-test found it silent on all six of the real false alarms
it was built for, because real defect claims are phrased as findings. This
asks only whether a quoted span literally appears in a file the addendum
names.

`--audit` REPORTS over every addendum and asserts nothing. An old addendum
reading UNVERIFIED is usually code that moved under a quote which was true
when written — the ledger is a record, and a record does not become false
because the thing it recorded changed afterwards.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

#: **The ledger carries mathematics and Windows stdout does not.** Verifying
#: addendum 599 resolved 36 of 52 quoted spans and then died printing one of
#: them: `UnicodeEncodeError: 'charmap' codec can't encode character
#: '−'` — the MINUS SIGN in a register row's `window mean - p0`, under
#: the cp1252 console codepage. So the gate CLAUDE.md names for *"checks an
#: addendum's citations before it is committed"* refused to finish on an
#: addendum whose citations were sound, and the verdict was unobtainable at
#: the command line. Fixed exactly as `tools/id_namespace.py` already fixes
#: the same defect, with its reasoning: the text printed is the ledger's own,
#: and a replacement character is an honest rendering where dropping the line
#: would be a silent omission. Found 2026-10-06 by the L08 fold.
for _stream in (sys.stdout, sys.stderr):                       # pragma: no cover
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError, ValueError):
        pass

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:                             # pragma: no cover
    sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.governance.citation_check import (           # noqa: E402
    audit_all, ledger_text, newest, path_states, split_addenda,
    unresolvable_paths, verify,
)


def _show_states(addendum) -> None:
    """F45 / CL-145: say WHY each non-code span resolves or does not."""
    for ps in path_states(addendum.text):
        if ps.state == "CODE" and not ps.struck:
            continue
        why = {
            "EVIDENCE": "tracked, outside the code roots",
            "UNTRACKED": "on disk, NOT YET IN GIT - commit it with the addendum",
            "IGNORED": "git-ignored - it can never enter the tree",
            "AMBIGUOUS": "names " + ", ".join(ps.candidates),
            "MISSING": "no such file in this repo",
            "UNJUDGED": "on disk, but git could not judge it",
            # F38 / CL-1053: resolves; every clone carries it in history
            "RETIRED": "deleted on purpose at " + (ps.candidates[0][:8] if ps.candidates else "?")
                       + ", carried in git history",
        }.get(ps.state, ps.state)
        if ps.struck:                  # F45 / CL-581: retracted, named, never refused
            why = f"STRUCK - retracted, not judged; it names: {why}"
        print(f"      {ps.state:9s} {ps.token}  ({why})")


def _show(addendum, verdict) -> None:
    print(f"\nAddendum {verdict.number} — {verdict.state}")
    print(f"  {addendum.title[:100]}")
    if verdict.state == "EXEMPT":
        print("  names no code file, so it asserts nothing about the code.")
        print("  Exemption is by content, never by a list.")
        _show_states(addendum)
        return
    print(f"  code files named ({len(verdict.paths_named)}):")
    for rel in verdict.paths_named:
        print(f"      {rel}")
    bad = unresolvable_paths(addendum.text)
    if bad:
        print(f"  CITES FILES A CLONE CANNOT CARRY: {', '.join(bad)}")
    _show_states(addendum)
    print(f"  quoted spans considered: {verdict.quotes_considered}")
    if verdict.verified:
        print(f"  VERIFIED ({len(verdict.verified)}):")
        for quote, rel in verdict.verified[:8]:
            print(f"      {rel}")
            print(f"        {quote[:88]}")
    else:
        print("  NOT ONE quoted span appears in any file it names.")
        print("  Either the basis is missing or it is fabricated, and this")
        print("  check cannot tell those apart — which is why it says")
        print("  UNVERIFIED and not 'false'.")


def _refused_citations(addendum) -> tuple:
    """F45 / CL-1013: the citations a clone cannot carry, which FAIL the gate.

    Before 2026-12-01 they were printed by `_show` and never entered the exit code, so this
    gate passed addendum 1465 (a bare `safe_commit.py`, AMBIGUOUS) while the suite's
    `test_every_code_path_the_newest_addendum_names_resolves` failed it, and the red landed in
    every other session's close (R4 clause (a): two owners of one check contradicted). The
    suite node asserts `not unresolvable_paths(head.text)`; this reads the same function, so
    the two cannot drift apart. Each refused token is named with the cure for its state.
    """
    bad = unresolvable_paths(addendum.text)
    if bad:
        cure = {"AMBIGUOUS": "write the full path", "MISSING": "fix or strike the citation",
                "IGNORED": "cite a tracked file; an ignored one is in no clone"}
        states = {ps.token: ps.state for ps in path_states(addendum.text)}
        print(f"  REFUSED, a clone cannot carry {len(bad)} cited file(s) (CL-1013):")
        for tok in bad:
            st = states.get(tok, "?")
            print(f"      {tok}  {st}: {cure.get(st, 'cite a file this tree carries')}")
    return bad


def _show_r24_legs(addendum) -> None:
    """F74 / CL-322 step 3: name every research note this addendum cites that
    lacks an R-24 (c) leg. A report: it never changes the exit code."""
    sys.path.insert(0, str(REPO_ROOT / "tools"))
    import r24_conformance as r24
    found = r24.cited_note_findings(addendum.text, str(REPO_ROOT))
    if found:
        print("  R-24 (c) LEGS (reported, not gating — CL-322):")
        for name, why in found.items():
            print(f"    research/{name}: {'; '.join(why)}")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--audit", action="store_true",
                    help="report over every addendum; asserts nothing")
    ap.add_argument("--number", type=int, help="one addendum by number")
    args = ap.parse_args(argv)

    text = ledger_text()

    if args.audit:
        verdicts = audit_all(text)
        tally = {}
        for v in verdicts:
            tally[v.state] = tally.get(v.state, 0) + 1
        print("AUDIT — reports, asserts nothing\n" + "=" * 72)
        for state in ("VERIFIED", "EXEMPT", "UNVERIFIED"):
            print(f"  {state:11s} {tally.get(state, 0)}")
        print("\nUNVERIFIED, newest first:")
        for v in sorted((v for v in verdicts if v.state == "UNVERIFIED"),
                        key=lambda v: -v.number)[:40]:
            print(f"  {v.number:4d}  names {len(v.paths_named)} file(s), "
                  f"{v.quotes_considered} quoted span(s)")
        print("\nAn old UNVERIFIED is usually code that moved under a quote")
        print("true when written. The ledger is a record, not a claim about")
        print("the code as it stands today.")
        return 0

    if args.number is not None:
        matches = [a for a in split_addenda(text) if a.number == args.number]
        if not matches:
            print(f"no addendum numbered {args.number}")
            return 1
        if len(matches) > 1:
            print(f"WARNING: {len(matches)} addenda share the number "
                  f"{args.number}. The ledger's own id space collides — "
                  f"see tests/test_addendum_citations_are_quote_verified.py")
        rc = 0
        for a in matches:
            v = verify(a)
            _show(a, v)
            _show_r24_legs(a)
            rc = rc or (0 if v.ok else 1)
            rc = rc or (1 if _refused_citations(a) else 0)       # CL-1013
        return rc

    head = newest(text)
    if head is None:
        print("no addendum found — the ledger's shape changed")
        return 1
    verdict = verify(head)
    _show(head, verdict)
    _show_r24_legs(head)
    refused = _refused_citations(head)                            # CL-1013
    print("\n" + "=" * 72)
    if verdict.ok and not refused:
        print("PASS. One verified quote does not make an addendum true —")
        print("this lowers the floor, it does not raise the ceiling.")
        return 0
    print("FAIL. Fix it before the commit, not after.")
    return 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
