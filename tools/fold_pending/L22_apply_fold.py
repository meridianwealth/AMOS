"""F08 / L22 — apply the fold to vault `05-build/open-items.md`, row by row.

    py -3.14 tools/fold_pending/L22_apply_fold.py --addendum N [--write]

Without `--write` it prints what it WOULD change and changes nothing. It:
  * inserts row `L22 CR-HUNT-BY-SHAPE` after the last `L`-row of the Seq table;
  * appends a dated folded-as note to the Evidence cell of CL-21, CL-34 and
    CL-113, and names `L22` in their Register-row cell (prefixed, nothing
    removed). Status cells are NOT touched: the builder never closes a row
    (FIX_DRILL), and CL-34's needs/status cells are session -7d's.
  * does NOT touch CL-77: it is in `id_registry.MISSHAPED_ROWS`, and
    `CL_DISPOSITION` is the record of its fold, as for CL-76.
It PROVES every other pre-existing line byte-identical, refuses a fault row
that does not split into the table's 10 cells, and refuses if the file's
mtime moved between read and write.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

VAULT = Path.home() / "Documents" / "AMOS-vault" / "05-build" / "open-items.md"
TODAY = "2026-10-07"
SPLIT = re.compile(r"(?<!\\)\|")


def notes(n: int) -> dict:
    a = f"(addendum {n})"
    return {
        "21": (f" *Folded {TODAY} as `L22 CR-HUNT-BY-SHAPE` {a}. The finder is a module, "
               "`research/uu_finder.py`, proved identical to `scripts/mc_uu_finder.py` (statistics, "
               "null, battery, random-forest attribution) with three named departures: real calendar "
               "dates, an absent partner or volume DROPS its cluster, a short series is refused. "
               "7d's NONE lanes built (NONE-STRONG = both rules); a PARTNER-led lead is flagged "
               "microstructure-suspect; a Lead has no spawn path. NOT done: no loop runs it, and the "
               "deadlock stands — crediting UU by origin is CL-34's ruling.*"),
        "34": (f" *Folded {TODAY} as `L22 CR-HUNT-BY-SHAPE` {a}. The proposer LEDGER is built, "
               "`research/mechanism_proposer.py`: mechanism, counterparty and falsifiable "
               "side-predictions registered BEFORE the look, refused after a holdout read, scored "
               "after by the Brier score (strictly proper, Gneiting-Raftery 2007), tallied per "
               "proposer with n stated; a NEW-SHAPE proposal never reaches a screen. The budget "
               "share is UNRULED (session -7d's sitting): the UU-by-origin charge is a marker and a "
               "reading, PROVISIONAL, and `tier_budget.re_rule` is unchanged.*"),
        "113": (f" *Folded {TODAY} as `L22 CR-HUNT-BY-SHAPE` {a}. `edge_screen.screen_trial_id` "
                "is the ONE spelling of a screen id and carries the RULE; the loop's three records "
                "pass it and the probe calls it (15 lines). Measured on 85 real daily series "
                "(`scripts/mc_hunt_by_shape.py` I1): the old shape key served 850 inherited "
                "verdicts and 324 (38.1%) DISAGREE with the rule's own verdict — worse than this "
                "row stated. Each rule now spends its own trial, so the pool grows.*"),
    }


def l22_row(n: int) -> str:
    item = "Edge is found by a fixed sweep: no hunt, no phase-end control, one rule's screen verdict shared across its shape"
    assert len(item) <= 120, len(item)
    built = (f"BUILT {TODAY} (addendum {n}) — `research/edge_screen.py` `screen_trial_id` "
             "(CL-113, the id carries the rule); `research/look_ledger.py` (BHY over every look of "
             "a phase, unscored looks counted in m); `research/shape_prior.py` (495 (a)-(f), ported "
             "and proved identical to the harness); `research/shape_hunt.py` (full coverage, every "
             "refusal named, calibration draws SIZED to m); `research/uu_finder.py` (CL-21); "
             "`research/mechanism_proposer.py` (CL-34, budget provisional)")
    blocked = ("nothing blocks it. **Named and NOT done:** (a) the hunt is NOT WIRED into the live "
               "loop — it changes what spawns, so it is its own act with its own before-and-after; "
               "(b) no loop runs the finder, and CL-21's deadlock waits on CL-34's ruling (Hussain, "
               "in -7d's sitting); (c) registry vs fabric as the cost owner that gates a look, "
               "unruled; (d) SUPPORTS priors vague until the screen's power is measured; (e) the "
               "GPD tail fit, pre-registered as E for when m outgrows the compute")
    done = ("done when: every rule's screen spends its own trial; every look of a phase carries a "
            "calibrated p-value and is counted in m; BHY can discover a lone true edge at the "
            "phase's own m; every refused cell is named; a UU lead reaches a mechanism only "
            "through a registered, scored proposal")
    pinned = ("`tests/test_screen_trial_identity.py` (8), `tests/test_look_ledger.py` (10), "
              "`tests/test_shape_prior.py` (20, ten worlds of port fidelity), "
              "`tests/test_shape_hunt.py` (7), `tests/test_uu_finder.py` (9, port fidelity), "
              "`tests/test_mechanism_proposer.py` (8); `scripts/mc_hunt_by_shape.py` GREEN, 4 of 4 "
              "plants RED (`artifacts/mc_hunt_by_shape.json`); `research/R-F08-hunt-by-shape.md`")
    cells = ["L22", "DONE", "CR-HUNT-BY-SHAPE", item, "engineering", built, blocked,
             "1", "creation-loop", "M14", done, pinned, str(n)]
    return "| " + " | ".join(cells) + " |"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--addendum", type=int, required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    raw = VAULT.read_bytes()
    mtime = os.stat(VAULT).st_mtime_ns
    crlf = b"\r\n" in raw
    lines = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    if any(ln.startswith("| L22 |") for ln in lines):
        sys.exit("REFUSED: an L22 row is already on disk")
    out = list(lines)
    changed = {}
    for cl, note in notes(a.addendum).items():
        idx = [i for i, ln in enumerate(out) if ln.startswith(f"| **CL-{cl}** |")]
        if len(idx) != 1:
            sys.exit(f"REFUSED: CL-{cl} found {len(idx)} times")
        i = idx[0]
        parts = SPLIT.split(out[i])
        cells = parts[1:-1]
        if len(cells) != 10:
            sys.exit(f"REFUSED: CL-{cl} splits into {len(cells)} cells, not 10")
        if "L22" in cells[8]:
            sys.exit(f"REFUSED: CL-{cl} already names L22")
        cells[4] = cells[4].rstrip() + note + " "
        cells[8] = " L22 —" + cells[8] if cells[8].strip() != "—" else " L22 "
        out[i] = "|" + "|".join(cells) + "|"
        changed[i] = cl
    for i, cl in changed.items():
        added = len(out[i]) - len(lines[i])
        if added <= 0 or not out[i].startswith(lines[i].split("|")[0]):
            sys.exit(f"REFUSED: CL-{cl} would not GROW ({added} chars) — something was lost")
        print(f"CL-{cl}: +{added} chars (Evidence note, Register row L22)")
    last_l = max(i for i, ln in enumerate(out) if re.match(r"^\| L\d\d \|", ln))
    out.insert(last_l + 1, l22_row(a.addendum))
    # PROOF: every pre-existing line is byte-identical except the three rows named
    kept = [ln for i, ln in enumerate(out) if i != last_l + 1]
    for i, (old, new) in enumerate(zip(lines, kept)):
        if old != new and i not in changed:
            sys.exit(f"REFUSED: line {i + 1} would change and is not one of mine")
    if len(kept) != len(lines):
        sys.exit("REFUSED: line count drifted")
    print(f"insert after line {last_l + 1}: {l22_row(a.addendum)[:140]}...")
    if not a.write:
        print("DRY RUN — nothing written")
        return 0
    if os.stat(VAULT).st_mtime_ns != mtime:
        sys.exit("REFUSED: the register moved under this script; re-run")
    text = "\n".join(out)
    VAULT.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
    print("WRITTEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
