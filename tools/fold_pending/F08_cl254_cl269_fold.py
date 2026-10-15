"""CL-254 ruled (addendum 723) and built, CL-269 logged and FIXED: the vault rows of addendum N.

Four cells change, each proved; every other line is byte-identical, and the script REFUSES rather than writes on any
mismatch. On `--source head`, CL-269's row (written by the fault door to the DISK register only) is carried byte for
byte after CL-268; any other disk-only row is left behind.

    py -3.14 tools/fold_pending/F08_cl254_cl269_fold.py <addendum N> --source head --out FILE
    py -3.14 tools/fold_pending/F08_cl254_cl269_fold.py <addendum N> --source disk [--write]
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

EDITS = {
    "| **CL-269** |": (
        "| OPEN |",
        f"| ~~OPEN~~ FIXED 2026-10-15 as `CR-CROSS-RULE-AND-PUBLISHED` (row L64; built under addendum 720, logged and "
        f"folded under addendum {N}) |", True),
    "| **CL-254** |": (
        "| OPEN |",
        "| ~~OPEN~~ RULED 2026-10-15 (addendum 723, Hussain: \"cl 254 8\"): the cap is 8, on the bar that the family "
        "false pass stays under 0.05, against the recommendation of 3; FOLDED as `CR-SHAPE-MAP` (row L57), the dated "
        f"admission in `config/theme_variants.yaml` and `theme_variants.RULED_CAP` made under addendum {N} |", True),
    "| L64 |": (
        "whether the theme cap should widen now a gate counts - `RULING CL-254`",
        "~~whether the theme cap should widen now a gate counts - `RULING CL-254`~~ the theme cap - `RULED 2026-10-15 "
        f"(addendum 723): 8 per theme, built under addendum {N}`", False),
    "| L57 |": (
        "| addendum 694 |",
        f"| addendum 694; the cap 2 -> 8 under addendum {N} (CL-254, ruled in addendum 723) |", True),
}


def apply(text: str) -> str:
    lines = text.split("\n")
    out = list(lines)
    changed = []
    for key, (old, new, at_end) in EDITS.items():
        hits = [i for i, ln in enumerate(lines) if ln.startswith(key)]
        if len(hits) != 1:
            sys.exit(f"REFUSED: {len(hits)} rows start {key!r}")
        i = hits[0]
        ln = lines[i]
        if at_end:
            if not ln.rstrip().endswith(old):
                sys.exit(f"REFUSED: {key} does not end {old!r}: {ln[-80:]!r}")
            out[i] = ln.rstrip()[: -len(old)] + new
        else:
            if ln.count(old) != 1:
                sys.exit(f"REFUSED: {key} does not carry {old!r} exactly once")
            out[i] = ln.replace(old, new)
        changed.append(i)
    diff = [j for j, (a, b) in enumerate(zip(lines, out)) if a != b]
    assert len(lines) == len(out) and sorted(diff) == sorted(changed), diff
    print(f"PROVED: {len(lines)} lines, {len(diff)} cells changed (lines {[d + 1 for d in sorted(diff)]})")
    return "\n".join(out)


def carry_logged_row(head_text: str) -> str:
    disk = VAULT.read_bytes().decode("utf-8").split("\n")
    mine = [ln for ln in disk if ln.startswith("| **CL-269** |")]
    if len(mine) != 1:
        sys.exit(f"REFUSED: {len(mine)} CL-269 rows on disk")
    lines = head_text.split("\n")
    if any(ln.startswith("| **CL-269** |") for ln in lines):
        return head_text
    at = [i for i, ln in enumerate(lines) if ln.startswith("| **CL-268** |")]
    if len(at) != 1:
        sys.exit("REFUSED: no single CL-268 row on HEAD to anchor CL-269 after")
    out = lines[:at[0] + 1] + mine + lines[at[0] + 1:]
    assert out[:at[0] + 1] + out[at[0] + 2:] == lines
    print(f"CARRIED: the CL-269 row after CL-268 (line {at[0] + 2}); every HEAD line byte-identical")
    return "\n".join(out)


if SOURCE == "head":
    raw = subprocess.run(["git", "-C", str(VAULT_DIR), "show", "HEAD:05-build/open-items.md"],
                         capture_output=True, check=True).stdout
    assert b"\r" not in raw, "vault HEAD carries CR bytes; refusing"
    result = apply(carry_logged_row(raw.decode("utf-8")))
    if OUT:
        Path(OUT).write_bytes(result.encode("utf-8"))
        print("WROTE", OUT)
elif SOURCE == "disk":
    raw = VAULT.read_bytes()
    assert b"\r" not in raw, "disk register carries CR bytes; refusing"
    result = apply(raw.decode("utf-8"))
    if WRITE:
        tmp = VAULT.with_suffix(".md.f08tmp")
        tmp.write_bytes(result.encode("utf-8"))
        tmp.replace(VAULT)
        print("WRITTEN")
else:
    sys.exit("--source head|disk")
