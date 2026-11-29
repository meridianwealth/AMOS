"""Before asserting that something is absent, ask what already exists.

    python scripts/check_claim.py session_calendar
    python scripts/check_claim.py "intraday spread"
    python scripts/check_claim.py 56

Answers one question — **"what does the record already say about this?"** — by
looking in the four places a claim can be superseded, in one command:

    CODE    modules matching it, and when each first landed
    DATA    files under data/ matching it
    LEDGER  the newest dated entries mentioning it
    VAULT   register rows and decision records mentioning it

WHY THIS EXISTS
---------------
Six times on 2026-08-07 a claim was acted on that a later record had already
answered: "Apex has measured no intraday spreads" (51,044 quotes sat in
`data/`), "no session-state concept anywhere in Apex"
(`runtime/session_calendar.py` was built), "Domain D stays unscoreable until
real paper fills exist" (`runtime/paper_simulator.py` existed), M14's "blocked
by the Sharia authority" (open item #1 had already qualified it), and two more.

Every one was answerable in seconds. **The cost was not the lookup, it was
deciding the lookup was not needed.** This makes checking cheaper than
skipping, which is the only version of the habit that survives contact with a
deadline.

It is a REPORTER. It draws no conclusion, because the conclusion is the part
that needs judgement — see `scenarios/decline_staleness.py`, which takes the
same view for the same reason.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from adaptive_apex.governance.vault_path import vault_root  # noqa: E402

DEFAULT_VAULT = vault_root()            # F100: the one resolver


def _git(*args) -> str:
    try:
        return subprocess.run(["git", *args], cwd=REPO_ROOT, text=True,
                              capture_output=True, timeout=30).stdout.strip()
    except Exception:
        return ""


def _first_landed(rel: str) -> str:
    out = _git("log", "--diff-filter=A", "--format=%ad", "--date=short",
               "--", rel)
    return out.split("\n")[-1] if out else "?"


def _search_files(root: Path, patterns, needle: str, limit: int = 12):
    hits = []
    low = needle.lower()
    for pat in patterns:
        for p in sorted(root.glob(pat)):
            if low in p.name.lower():
                hits.append(p)
    return hits[:limit]


def _grep(path: Path, needle: str, limit: int = 4):
    """Newest-last dated mentions, returned newest-first."""
    if not path.is_file():
        return []
    out = []
    heading = re.compile(r"^#{2,3}\s+(.*)$")
    current = ""
    low = needle.lower()
    for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
        h = heading.match(line)
        if h:
            current = h.group(1).strip()
        if low in line.lower():
            out.append((current or "(no heading)", line.strip()[:150]))
    return out[-limit:][::-1]


def _register_rows(vault: Path, needle: str) -> list:
    """Resolve an id through the namespace registry; fall back to substring.

    **DEFECT REPAIRED 2026-09-25, and the block this replaces was giving
    wrong answers.** It read `cells[1]` as the id and `cells[5]` as the
    status, which are the positions in open-items' LEGACY five-column table
    (`| # | Item | Owner | Blocks / target | Status |`). The live register's
    header is `| Seq | id | Item | Owner | Status | ... |`
    (`open-items.md:67`), where `cells[1]` is the **Seq** and `cells[2]` is
    the id — so every live row printed as `open item #A09` with the position
    in the build order where the id belongs. Measured: `check_claim.py 33`
    returned `#A09`, `#C01`, `#F03`. It also read ONE file, while ids are
    issued by four.

    Resolution goes through `governance/id_registry.py` rather than a second
    parser. That is the point of building it: an unwired mechanism is this
    estate's three-times-recorded failure — `CP-RECON` (26 tests green, zero
    production call sites), `CP-SESSION` (resolved per venue, used only for
    reporting) and the kill switch.
    """
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    try:
        from adaptive_apex.governance.id_registry import (
            build_index, vault_present)
    except ImportError as exc:                                 # pragma: no cover
        return [f"id registry unimportable: {exc} — NOT a clean register"]
    if not vault_present(vault):
        return []
    try:
        index = build_index(vault)
    except Exception as exc:                                   # pragma: no cover
        return [f"register unreadable: {exc}"]

    hits = index.resolve(needle)
    if hits:
        out = [f"{i.qualified}  ({i.register}:{i.line}"
               f"{'' if i.is_active else ', STRUCK'})  {i.text[:88]}"
               for i in hits]
        if len({i.qualified for i in hits}) > 1:
            out.append("AMBIGUOUS — more than one space issues that token; "
                       "cite the qualified form. See tools/id_namespace.py")
        return out

    low = needle.lower()
    return [f"{i.qualified}  ({i.register}:{i.line})  {i.text[:88]}"
            for i in index.issuances if low in i.text.lower()]


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("claim", help="a module name, data path, open-item number "
                                  "or any phrase")
    ap.add_argument("--vault", type=Path, default=DEFAULT_VAULT)
    args = ap.parse_args()
    needle = args.claim.lstrip("#")

    print(f"CLAIM: {args.claim!r}\n" + "=" * 72)

    print("\nCODE — does the capability already exist?")
    found = False
    for sub in ("runtime", "execution", "scenarios", "compliance",
                "governance", "strategy_testing"):
        for p in _search_files(REPO_ROOT / "adaptive_apex" / sub, ("*.py",),
                               needle):
            rel = p.relative_to(REPO_ROOT).as_posix()
            print(f"   {rel}   (first landed {_first_landed(rel)})")
            found = True
    if not found:
        print("   no module name matches — try a phrase, or check DATA below")

    print("\nDATA — is it already measured?")
    data = REPO_ROOT / "data"
    hits = _search_files(data, ("*", "*/*"), needle) if data.is_dir() else []
    for p in hits:
        try:
            size = p.stat().st_size
            print(f"   {p.relative_to(REPO_ROOT).as_posix()}   ({size:,} bytes)")
        except OSError:
            pass
    if not hits:
        print("   no filename matches under data/")

    print("\nLEDGER — what is the newest dated record about it?")
    led = _grep(REPO_ROOT / "MILESTONE_LEDGER.md", needle)
    for heading, line in led:
        print(f"   [{heading[:66]}]")
        print(f"      {line}")
    if not led:
        print("   no mention in MILESTONE_LEDGER.md")

    print("\nSTRATEGY_HISTORY — measured, or ruled?")
    sh = _grep(REPO_ROOT / "STRATEGY_HISTORY.md", needle, limit=3)
    for heading, line in sh:
        print(f"   [{heading[:66]}]")
        print(f"      {line}")
    if not sh:
        print("   no mention in STRATEGY_HISTORY.md")

    print("\nVAULT — is there a disposition already?")
    if not args.vault.is_dir():
        print(f"   vault not found at {args.vault} — pass --vault")
    else:
        rows = _register_rows(args.vault, needle)
        for row in rows[:4]:
            print(f"   {row}")
        if not rows:
            print("   no matching row in 05-build/")
        for d in sorted((args.vault / "03-decisions").glob("*.md")):
            if needle.lower() in d.name.lower():
                mark = "DRAFT " if d.name.startswith("DRAFT-") else ""
                print(f"   decision record: {mark}{d.name}")

    print("\n" + "=" * 72)
    print("This tool reports; it does not conclude. If any line above post-dates")
    print("the claim you were about to make, read it before making it.")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
