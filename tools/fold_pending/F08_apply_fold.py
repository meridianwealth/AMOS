"""F08 HUNT-BY-SHAPE (CL-219, CL-249): write row L64 and the two CL Status cells.

Proves every pre-existing line byte-identical and REFUSES rather than writes
on any mismatch (the fold protocol, rule 2). Row by row, never a blanket
replace. Adapted from F13's apply script. Works on ANY copy of the register,
so the same edit is applied to vault HEAD's text (the commit's blob, so no
other session's uncommitted row travels) and to the shared disk copy (whose
other sessions' rows are left exactly as they are).

    py -3.14 tools/fold_pending/F08_apply_fold.py <addendum N> --source head --out FILE
    py -3.14 tools/fold_pending/F08_apply_fold.py <addendum N> --source disk [--write]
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

ITEM = ("KC4 counted no rule beyond the family's own grid; UU filed published effects as new shapes "
        "(CL-219, CL-249)")
assert len(ITEM) <= 120, len(ITEM)

ROW = (f"| L64 | DONE | CR-CROSS-RULE-AND-PUBLISHED | {ITEM} | engineering | BUILT 2026-10-14 (addendum {N}), "
       "from a crashed session's residue VERIFIED IN PLACE (Hussain, in session). CL-219: "
       "`adaptive_apex/research/cross_rule_door.py` - KC4's bar counted across every rule the plan admits on the "
       "instrument: the candidate's own studentised mean against the bootstrapped maximum over its grid and every "
       "other admitted rule (`hansen_spa.spa_candidate_test`, Romano-Wolf / Step-SPA step 1, Hansen's recentring, "
       "pinned to `spa_test`'s draws), at R-KILL-4's level, block, resamples and seed; unseen looks and CL-11 (4)'s "
       "earlier looks by a weighted-Bonferroni split; NOT CONSULTED where nothing crosses rules; a pool the loop "
       "could not build REFUSES; wired into `judge_survivor` after the ruled guard and before CL-140's clamp, "
       "recorded as `kc4_cross_rule`. Design pre-registered, three seeds, D2 the only arm holding in all nine "
       "worlds; replay over the 23 recorded passes: 2 of 7 reproduced cells refused (AMD.US breakout, ma_cross). "
       "CL-249: `adaptive_apex/research/uu_finder.py` `PUBLISHED_EFFECTS` (PARTNER, VOLUME; VOL excluded by name), "
       "the PUBLISHED lane with citations and cover-month dates, `Lead.route`. Gates "
       "`scripts/mc_cl219_cross_rule_kc4.py`, `scripts/mc_cl249_published_check.py` | nothing blocks it. "
       "**LEFTOVERS:** whether the theme cap should widen now a gate counts - `RULING CL-254`; the hunt's BHY phase "
       "and a loop that runs the UU finder - `ROW L22`; R-F08-2 GATE - `LIMIT - self-resolved, provisional until "
       "Hussain confirms`; the door's price, the edge rule's pass rate about 0.20 to 0.08 in simulation - `LIMIT - "
       "measured, the ruled door's cost`; whether KC4's level should weigh a miss (Harvey & Liu 2020) - `LIMIT - a "
       "section 51 question about R-KILL-4, recorded, not raised`; the two refused AMD cells cannot yet be judged "
       "forward - `LIMIT - 24 of the ruled 30 observations`; six replayed passes have no cost schedule on any venue "
       "- `LIMIT - the registry applies no default` | 1 | creation | M14 | "
       "`tests/test_cl219_cross_rule_kc4.py` (17), `tests/test_cl249_published_check.py` (10) | "
       "`scripts/mc_cl219_cross_rule_kc4.py` GREEN (seeds 20261014, 7; three plants RED); "
       "`scripts/mc_cl249_published_check.py` GREEN (20261014, 7; three plants RED); "
       f"`scripts/mc_cl219_design.py` seed 2718 | addendum {N} |")

STATUS = {
    "CL-219": ("the cross-rule door counts every rule the plan admits on the instrument in KC4's bar and gates "
               "`final` in one direction (`adaptive_apex/research/cross_rule_door.py`); the BHY phase stays the "
               "hunt's (L22)"),
    "CL-249": ("the ruled check is built in `adaptive_apex/research/uu_finder.py`: PARTNER and VOLUME stripped "
               "before the residual test, a confirmed lead filed PUBLISHED with citation and cover-month date and "
               "routed to the known tiers, VOL off by name, papers counted from publication"),
}


def apply(text: str) -> str:
    lines = text.split("\n")
    out, seen, anchor = [], set(), None
    for ln in lines:
        for cl, note in STATUS.items():
            if ln.startswith(f"| **{cl}** |"):
                if not ln.rstrip().endswith("| OPEN |"):
                    sys.exit(f"REFUSED: {cl}'s Status cell is not OPEN: {ln[-80:]!r}")
                ln = (ln.rstrip()[: -len("OPEN |")]
                      + f"~~OPEN~~ FOLDED 2026-10-14 as `CR-CROSS-RULE-AND-PUBLISHED` (addendum {N}) - {note} |")
                seen.add(cl)
        out.append(ln)
        if ln.startswith("| L64 |"):
            sys.exit("REFUSED: an L64 row already exists")
        if ln.startswith(("| L62 |", "| L63 |")):
            anchor = len(out)
    if anchor is None:
        sys.exit("REFUSED: no L62/L63 row to anchor after")
    if seen != set(STATUS):
        sys.exit(f"REFUSED: rows not found {sorted(set(STATUS) - seen)}")
    out.insert(anchor, ROW)
    new = out[:anchor] + out[anchor + 1:]
    assert len(lines) == len(new), (len(lines), len(new))
    diff = [i for i, (a, b) in enumerate(zip(lines, new)) if a != b]
    assert len(diff) == len(STATUS) and all(
        any(lines[i].startswith(f"| **{c}** |") for c in STATUS) for i in diff), diff
    print(f"PROVED: {len(lines)} pre-existing lines, {len(STATUS)} Status cells changed, "
          f"1 row inserted (line {anchor + 1})")
    return "\n".join(out)


def carry_logged_row(head_text: str) -> str:
    """CL-254 was logged by this fold through the fault door, which writes the
    DISK register only. The HEAD-plus-mine blob carries that one line, byte for
    byte from disk, directly after CL-253 (the door's own placement); any other
    disk-only row is left behind."""
    disk = VAULT.read_bytes().decode("utf-8").split("\n")
    mine = [ln for ln in disk if ln.startswith("| **CL-254** |")]
    if len(mine) != 1:
        sys.exit(f"REFUSED: {len(mine)} CL-254 rows on disk")
    lines = head_text.split("\n")
    if any(ln.startswith("| **CL-254** |") for ln in lines):
        return head_text                        # already on HEAD
    at = [i for i, ln in enumerate(lines) if ln.startswith("| **CL-253** |")]
    if len(at) != 1:
        sys.exit("REFUSED: no single CL-253 row on HEAD to anchor CL-254 after")
    out = lines[:at[0] + 1] + mine + lines[at[0] + 1:]
    assert out[:at[0] + 1] + out[at[0] + 2:] == lines
    print(f"CARRIED: the CL-254 row after CL-253 (line {at[0] + 2}); every HEAD line byte-identical")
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
        # bytes, never write_text: on Windows it rewrites every LF to CRLF (F13's correction)
        VAULT.write_bytes(result.encode("utf-8"))
        print("WRITTEN")
else:
    sys.exit("--source head|disk")
