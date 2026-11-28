r"""F26 (2026-11-03, session adaptive-apex-oneclick-prod-8a): CL-465's `Needs a ruling` cell becomes **YES** —
R-CL465-1 — with the old "no" kept struck, because the prepared change moves the order-race gate's verdict RED to
GREEN and fails R-F118-1's clause 1 (addendum 939), so under ARCH-06 §46.3 it is not a repair and the gate stands
as it is until ruled. The row stays OPEN.

    py -3.14 tools/fold_pending/F26_cl465_apply.py <addendum N> [--in FILE] [--stdout] [--write]

`--in` reads another version of the register (the vault HEAD's, for a HEAD-plus-mine blob); `--stdout` prints the
built text. Proves every other line byte-identical and every other cell of the row unchanged, and that the
sitting's own reader (`alerts.rulings.ruling_cell`) classes the new cell OWED; builds the whole text before
writing and replaces durably (F52).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts.rulings import OWED, ruling_cell        # noqa: E402
from adaptive_apex.governance import register_shape as RS            # noqa: E402
from adaptive_apex.governance import ruling_record as RR             # noqa: E402
from adaptive_apex.governance.vault_path import vault_root           # noqa: E402

ROW = "CL-465"
NEEDS_COL = 7
OLD_LEAD = "no - a check repair under section 46.3's route"


def new_cell(old: str, n: int) -> str:
    body = old.strip()
    if body.endswith("|"):
        body = body[:-1].rstrip()
    if not body.startswith(OLD_LEAD) or "~~" in body or "`" in body:
        raise SystemExit(f"{ROW}: Needs-a-ruling cell is not the expected plain 'no' cell — refusing: {body[:80]!r}")
    return (f"~~{body}~~ **YES** — R-CL465-1, raised 2026-11-03 (addendum {n}): the prepared change moves the "
            "gate's verdict RED to GREEN and meets neither clause 1 of R-F118-1 (the gate has never read GREEN) "
            "nor clause 2 as written (F23 changed the bot, not the builder's world), so it is not a section 46.3 "
            "repair and the gate stands as it is; the change, its prediction and its break test are "
            "research/R-CL465-order-race-venue-fidelity.md, research/R-CL465-proposed-patch.diff and the "
            "prediction record cl465_order_race_repair_prediction_2026-11-03.md")


def apply(text: str, n: int) -> str:
    lines = text.split("\n")
    i, line = RR.find_row(text, ROW)
    c = RR.row_cells(line)
    if len(c) != 10:
        raise SystemExit(f"{ROW}: {len(c)} cells — refusing")
    if not c[9].strip().startswith("OPEN"):
        raise SystemExit(f"{ROW}: Status is {c[9].strip()!r}, not OPEN — refusing")
    old = c[NEEDS_COL]
    c[NEEDS_COL] = new_cell(old, n)
    out = list(lines)
    out[i] = " | ".join(c)
    built = "\n".join(out)
    assert len(out) == len(lines)
    for k, (a, b) in enumerate(zip(lines, out)):
        if k == i:
            ca, cb = RR.row_cells(a), RR.row_cells(b)
            assert len(ca) == len(cb)
            assert all(ca[m] == cb[m] for m in range(len(ca)) if m != NEEDS_COL), "another cell changed"
        else:
            assert a == b, f"line {k + 1} changed"
    cls, why = ruling_cell(RR.row_cells(built.split("\n")[i])[NEEDS_COL])
    if cls != OWED:
        raise SystemExit(f"the sitting would read the new cell {cls} ({why!r}), not OWED — refusing")
    rep = RS.diagnose(built)
    if rep.verdict != RS.SOUND:
        raise SystemExit(f"after the edit the register would be {rep.verdict}: {rep.cause}")
    return built


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("addendum", type=int)
    ap.add_argument("--in", dest="src")
    ap.add_argument("--stdout", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    path = vault_root() / RR.OPEN_ITEMS_REL
    text = Path(a.src or path).read_bytes().decode("utf-8")
    built = apply(text, a.addendum)
    if a.stdout:
        sys.stdout.buffer.write(built.encode("utf-8"))
        return 0
    print(ROW, "->", RR.row_cells(RR.find_row(built, ROW)[1])[NEEDS_COL][:160])
    if not a.write:
        print("DRY RUN: nothing written")
        return 0
    from adaptive_apex.runtime import durable_replace as DR
    DR.write_bytes(str(path), built.encode("utf-8"))          # temp, flush, replace (F52)
    print("WRITTEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
