r"""Which register issued this id — the CLI over `governance/id_registry.py`.

    py -3.14 tools/id_namespace.py --check 33
    py -3.14 tools/id_namespace.py --check REG-35c
    py -3.14 tools/id_namespace.py --report
    py -3.14 tools/id_namespace.py --spaces

**Run `--check` before writing a bare id into any register, and before acting
on one you read.** The two defects this exists for were both a reader
resolving a bare id in whichever file they happened to be in:

  * open-items' namespaced row `38` collided with legacy #38 and was struck
    the same day — *"hit inside the hour by the row that named it"*.
  * `REG-35c` named its blocker as *"items 33 and 34"*. Resolved locally
    those are retired scorecard rows, so the row read as having no blocker
    (ledger addendum 412 §2(iii)). `--check 33` now returns both the retired
    row and the live currency-spreads item, and refuses to pick.

It REPORTS; the register is governance and no tool edits it. Same posture,
and the same sentence, as `scripts/check_claim.py`: *"This tool reports; it
does not conclude."*

Scanning `adaptive_apex/`, `scripts/` and `tools/`, `capability_inventory.py`
is how you find whether a CAPABILITY exists. This answers the narrower
question of what an ID means, which no inventory can: an id is not a name in
the code.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

#: **The registers carry emoji, and Windows stdout does not.** `--check 33`
#: resolved `CPB-33` correctly and then died printing it:
#: `UnicodeEncodeError: 'charmap' codec can't encode character '💱'`
#: (the 💱 of the currency-spreads heading) under the cp1252 console codepage.
#: Every heading in `cost-and-paper-build-order.md` carries one, so the tool
#: CLAUDE.md names for *"what an id MEANS"* crashed on the majority of the
#: very ids it exists to resolve. Reconfigured rather than stripped: the text
#: printed is the register's own, and a replacement character is an honest
#: rendering where dropping the line would be a silent omission.
for _stream in (sys.stdout, sys.stderr):                       # pragma: no cover
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError, ValueError):
        pass

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:                             # pragma: no cover
    sys.path.insert(0, str(REPO_ROOT))

from adaptive_apex.governance.id_registry import (              # noqa: E402
    CL_DISPOSITION, CPB_DISPOSITION, DEFAULT_VAULT, FOLDED_DONE, FOLDED_HERE,
    FOLDED_STRUCK,
    NAMESPACES, SpaceStatus, build_index,
)


def _rule(title: str) -> None:
    print(f"\n{title}\n" + "-" * max(12, len(title)))


def _ruling(token: str):
    """The machine ruling register's entry for `token`, or None.

    **F21 / CL-12 (2026-10-06).** This tool is where CLAUDE.md sends a reader
    for *"what an id MEANS"*, and it answered NOTHING ISSUES IT for every
    ruling id in the estate — not only the three CL-12 named (R-CL-27/29/30)
    but R-PS-1 and R-CL-26, which have been registered for weeks. The vault
    registers are the only spaces it parsed; `ruling_register.py` is the
    other place ids are issued. Read, never written.
    """
    from adaptive_apex.governance.ruling_register import by_id
    return by_id(token.strip().upper())


def _print_ruling(r) -> None:
    _rule("RULING — adaptive_apex/governance/ruling_register.py")
    print(f"  {r.ruling_id}   {r.status.value}   ratified {r.ratified_on} "
          f"by {r.ratified_by}   ({r.text_provenance})")
    for line in _wrap(r.text, 70):
        print(f"      {line}")
    if getattr(r, "superseded_by", None):
        print(f"  SUPERSEDED BY {r.superseded_by} — read that entry")
    if getattr(r, "basis", None):
        print("  basis:")
        for line in _wrap(r.basis, 70):
            print(f"      {line}")
    print("  Ratification is the dated ledger entry, never this listing "
          "(CLAUDE.md, Sharia rule (b)).")


def _print_design(design) -> None:
    """CL-795 / R-CL795-1 (ledger addendum 1542 item 4): the design-code
    spaces declared in id_registry.DESIGN_SPACES, read from the documents
    that write them. Printed as SPACE CODE so a reader can cite one."""
    _rule(f"{len(design)} design-code meaning(s) — id_registry.DESIGN_SPACES")
    for m in design:
        print(f"\n  {m.space} {m.code}")
        print(f"      {m.source}:{m.line}   space {m.space}")
        print(f"      {m.text}")


def cmd_check(index, token: str, vault=None) -> int:
    hits = index.resolve(token)
    ruling = _ruling(token)
    # CL-795: with a vault, a bare design code (G4, D5, E1) also resolves in
    # every design space that writes it. Without one (the old call shape),
    # only the register index is read, as before.
    design = []
    if vault is not None:
        from adaptive_apex.governance.id_registry import design_meanings
        design = design_meanings(token, vault)
    print(f"ID: {token!r}\n" + "=" * 72)
    if ruling is not None:
        _print_ruling(ruling)
        if not hits and not design:
            return 0
    if design:
        _print_design(design)
    if not hits and design:
        if len(design) > 1:
            _rule("AMBIGUOUS — and this tool will not pick")
            print("  More than one design space writes this code. Cite it as")
            print("  SPACE CODE, or write a scenario family with its member")
            print("  suffix (G4-3) or the word 'family' (R-CL795-1).")
        return 0
    if not hits:
        print("\nNOTHING ISSUES IT.")
        print("  A citation of an id no register issues is the failure mode")
        print("  that made 'items 33/34' read as no blocker at all. Either")
        print("  the id is mistyped, or it lives in a register this tool")
        print("  does not declare — the charter build order is outside this")
        print("  repo and is NOT parsed here.")
        return 1
    _rule(f"{len(hits)} issuance(s)")
    for i in hits:
        mark = "" if i.is_active else "  [STRUCK — issued, never reusable]"
        print(f"\n  {i.qualified}{mark}")
        print(f"      {i.register}:{i.line}   space {i.prefix}"
              f"   written as {i.local!r}"
              f"{'' if i.qualified_at_source else '  (BARE at source)'}")
        print(f"      {i.text}")
        # L08 `CR-ROW-SHAPE` (fault CL-107): a row whose width differs from its
        # header's cannot have any cell located, and this is the surface where a
        # human would otherwise be misled. CL-76 and CL-77 each read `**YES**`
        # in Needs-a-ruling and the fold's own clustering listing showed them as
        # needing none.
        if not getattr(i, "shape_ok", True):
            print("      !! MIS-SHAPED ROW: a bare `|` inside a cell (write it "
                  "`\\|`). No column after the break can be located, so every "
                  "field below the id is UNREADABLE by any tool — read the row "
                  "in the file by hand. Declared in id_registry.MISSHAPED_ROWS.")
        if i.prefix == "CL":
            d = CL_DISPOSITION.get(i.local)
            if d is None:
                print("      REGISTER ROW: none yet — logged, not yet folded"
                      " (the method is vault 05-build/fault-build-order.md;"
                      " tests/test_one_register.py lets the unfolded set only shrink)")
            elif d in (FOLDED_HERE, FOLDED_STRUCK, FOLDED_DONE):
                print(f"      REGISTER ROW: {d} — no row is owed")
            else:
                print(f"      REGISTER ROW: {d}"
                      "   <- act on this, not on the fault row")
        if i.prefix == "CPB":
            # **WHERE THE WORK ACTUALLY LIVES NOW.** The build order is a
            # VIEW, so resolving one of its ids and stopping there sends a
            # reader to a file that owns nothing. Printed from the declared
            # map rather than restated here: one fact, one place.
            d = CPB_DISPOSITION.get(i.local)
            if d is None:
                print("      REGISTER ROW: none declared — this item is not"
                      " folded, which tests/test_one_register.py refuses")
            elif d in (FOLDED_HERE, FOLDED_STRUCK, FOLDED_DONE):
                print(f"      REGISTER ROW: {d} — no row is owed")
            else:
                print(f"      REGISTER ROW: {d}"
                      "   <- act on this, not on the build order")
    if len({i.qualified for i in hits}) + len(design) > 1:
        _rule("AMBIGUOUS — and this tool will not pick")
        print("  More than one space issues this token. Read the rows above")
        print("  and cite the QUALIFIED form from here on. An earlier draft")
        print("  of this tool did collapse to a single candidate, and its")
        print("  first run resolved the cost-and-paper routing item to")
        print("  legacy #35 — a different item.")
    return 0


def cmd_spaces(index) -> int:
    _rule("DECLARED SPACES")
    for n in NAMESPACES:
        count = len({i.qualified for i in index.issuances
                     if i.prefix == n.prefix})
        print(f"\n  {n.prefix:5s} {n.status.value:7s} {count:4d} ids"
              f"   {n.title}")
        print(f"        issued by: {n.authority}")
        for line in _wrap(n.note, 66):
            print(f"        {line}")
    # CL-795 / R-CL795-1: the four design-code spaces. They issue no register
    # row; each is read from the document that writes its codes.
    from adaptive_apex.governance.id_registry import DESIGN_SPACES
    _rule("DESIGN-CODE SPACES (read, never issued here; R-CL795-1)")
    for n in DESIGN_SPACES:
        print(f"\n  {n.prefix:5s} {n.status.value:7s}   {n.title}")
        print(f"        written by: {n.authority}")
        for line in _wrap(n.note, 66):
            print(f"        {line}")
    return 0


def _wrap(text: str, width: int) -> list:
    words, out, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        out.append(cur)
    return out


def cmd_report(index) -> int:
    _rule("ISSUANCES")
    print(f"  {len(index.issuances)} issuances across "
          f"{len({i.register for i in index.issuances})} registers")

    _rule("THE PIN, FORWARD HALF — bare ids at a site still open")
    bare = index.bare_issuances_at_open_sites()
    if bare:
        print(f"  {len(bare)} — EVERY ONE IS A FUTURE COLLISION:")
        for i in bare:
            print(f"      {i.register}:{i.line}  {i.local!r}")
    else:
        print("  none. Every site that issues bare tokens is declared")
        print("  CLOSED, so no new un-namespaced id can be created.")

    _rule("THE PIN, HISTORICAL HALF — one token, more than one space")
    coll = index.cross_space_collisions()
    print(f"  {len(coll)} tokens resolve into more than one space.")
    print("  Some are one item restated across spaces and some are genuinely")
    print("  different items. THIS TOOL DOES NOT TELL THEM APART, because")
    print("  the text cannot; it returns the rows so a reader can. What it")
    print("  guarantees is that the set does not GROW.")
    for loc in sorted(coll, key=lambda s: (len(s), s)):
        print(f"      {loc:5s} -> {', '.join(coll[loc])}")

    _rule("BARE CENSUS — the closed spaces, pinned as a ratchet")
    census = index.bare_census()
    union = set()
    for key, locals_ in sorted(census.items()):
        union |= locals_
        print(f"  {len(locals_):3d}  {key}")
    print(f"\n  union: {len(union)} bare locals. A retirement MOVES a token")
    print("  between two closed sites and leaves this unchanged; a new bare")
    print("  id grows it, which is what the suite refuses.")

    _rule("RESTATED — one id, one item, more than one site")
    for q, rows in sorted(index.restated_ids().items()):
        where = ", ".join(f"{r.register}:{r.line}" for r in rows)
        print(f"  {q}  ({where})")
    print("\n" + "=" * 72)
    print("This tool reports; it does not conclude. The register is")
    print("governance and nothing here edits it.")
    return 0


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", metavar="ID",
                    help="resolve one id, bare or qualified")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--spaces", action="store_true")
    ap.add_argument("--vault", type=Path, default=DEFAULT_VAULT)
    args = ap.parse_args(argv)

    index = build_index(args.vault)
    if args.check:
        return cmd_check(index, args.check, vault=args.vault)
    if args.spaces:
        return cmd_spaces(index)
    return cmd_report(index)


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
