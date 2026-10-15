"""R-F08-2 ratified (addendum 715) and its two limits built: re-word row L64's R-F08-2 leftover.

ONE substring in ONE row changes; every other line is proved byte-identical, and the script REFUSES rather than
writes on any mismatch. Works on vault HEAD's text (the commit's blob) and on the shared disk copy.

    py -3.14 tools/fold_pending/F08_ratified_limits_L64.py <addendum N> --source head --out FILE
    py -3.14 tools/fold_pending/F08_ratified_limits_L64.py <addendum N> --source disk [--write]
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

VAULT_DIR = Path.home() / "Documents" / "AMOS-vault"
VAULT = VAULT_DIR / "05-build" / "open-items.md"
N = int(sys.argv[1])
SOURCE = sys.argv[sys.argv.index("--source") + 1]
WRITE = "--write" in sys.argv
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None

OLD = "R-F08-2 GATE - `LIMIT - self-resolved, provisional until Hussain confirms`"
NEW = ("~~R-F08-2 GATE - `LIMIT - self-resolved, provisional until Hussain confirms`~~ R-F08-2 GATE - "
       f"`RATIFIED 2026-10-15 (addendum 715) as a stated cost choice; its two limits BUILT (addendum {N}): earlier "
       "looks by effective breadth at the level, refusals buy-and-hold explains recorded DRIFT-REFUSED; re-opens "
       "above an own-grid KC4 pass rate of 0.22 (0.182 measured)`")


def apply(text: str) -> str:
    lines = text.split("\n")
    hits = [i for i, ln in enumerate(lines) if ln.startswith("| L64 |")]
    if len(hits) != 1:
        sys.exit(f"REFUSED: {len(hits)} L64 rows")
    i = hits[0]
    if lines[i].count(OLD) != 1:
        sys.exit("REFUSED: L64 does not carry the provisional R-F08-2 leftover exactly once")
    out = list(lines)
    out[i] = lines[i].replace(OLD, NEW)
    diff = [j for j, (a, b) in enumerate(zip(lines, out)) if a != b]
    assert len(lines) == len(out) and diff == [i], diff
    print(f"PROVED: {len(lines)} lines, one cell changed (line {i + 1})")
    return "\n".join(out)


if SOURCE == "head":
    raw = subprocess.run(["git", "-C", str(VAULT_DIR), "show", "HEAD:05-build/open-items.md"],
                         capture_output=True, check=True).stdout
    assert b"\r" not in raw, "vault HEAD carries CR bytes; refusing"
    result = apply(raw.decode("utf-8"))
    if OUT:
        Path(OUT).write_bytes(result.encode("utf-8"))
        print("WROTE", OUT)
elif SOURCE == "disk":
    raw = VAULT.read_bytes()
    assert b"\r" not in raw, "disk register carries CR bytes; refusing"
    result = apply(raw.decode("utf-8"))
    if WRITE:
        # bytes, never write_text; built whole before the file is opened (F13 / 2026-10-14 corrections)
        tmp = VAULT.with_suffix(".md.f08tmp")
        tmp.write_bytes(result.encode("utf-8"))
        tmp.replace(VAULT)
        print("WRITTEN")
else:
    sys.exit("--source head|disk")
