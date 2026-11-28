r"""The CL-686 residue list (R-CL686-1, RULED by Hussain 2026-11-13, "1"):
classify once, list, and correct by appending. Never edits a ledger.

    py -3.14 tools/vintage_residue.py classify --on 2026-11-13            # print what WOULD be listed
    py -3.14 tools/vintage_residue.py classify --on 2026-11-13 --write    # append those entries to the list
    py -3.14 tools/vintage_residue.py restore --on DATE --ledger NAME.jsonl --row N --why TEXT

The list is `config/vintage_residue.jsonl` (`market_data.RESIDUE_MANIFEST`),
read by the one door, `market_data.read_vintages`. One entry names a row by
its LEDGER file name, its position in the ledger AS RECORDED, its digest and
its observation stamp, so it can never strike another row.

WHAT IS LISTED, by the residue's own signature (the break test refuted
classifying from the file's current sidecar or from live sibling state:
research/R-CL686-vintage-ledger-residue.md section 4):
  store_vendor  a root series ledger row whose vendor is a store's
                (`eodhd-intraday-1m`, the fx-candle store)
  presample     a root series ledger row whose first bar is the presample
                sibling's first bar and not the series'
WHAT IS NEVER LISTED, by the ruling:
  the 16 orphan ledgers (no cache file in the root): undated, and real
  subfolder-store history cannot be told from a plant, so they are held;
  the derived rows (true rows whose stored change was computed against
  residue): they are true vintages.

A `classify --write` appends only rows not already listed, so a re-run lists
nothing twice; the presample signature is read from the sibling AS IT IS when
classified, and the entry records that first bar as its basis.
The date is a parameter; no clock is read.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from adaptive_apex.data_vendors import market_data as md              # noqa: E402
from adaptive_apex.governance.live_root import live_root              # noqa: E402

STORE_VENDORS = frozenset({"eodhd-intraday-1m"})
RULING = "R-CL686-1 (Hussain 2026-11-13, \"1\"; ledger 0266d802)"


def _first_bar(path) -> str | None:
    try:
        with open(path, encoding="utf-8") as fh:
            fh.readline()
            return fh.readline().split(",")[0] or None
    except OSError:
        return None


def classify(cache: pathlib.Path) -> list:
    """The entries the signature rule names, in ledger then row order."""
    out = []
    for led in sorted((cache / "vintages").glob("*.jsonl")):
        series = cache / (led.stem + ".csv")
        if not series.exists():
            continue                                  # orphan ledger: held, never listed
        fb = _first_bar(series)
        pre = _first_bar(cache / "presample" / series.name)
        rows = md.read_vintages(series, as_recorded=True)
        for i, r in enumerate(rows):
            if r.get("vendor") in STORE_VENDORS:
                cls, basis = "store_vendor", f"vendor {r.get('vendor')}"
            elif pre and pre != fb and r.get("first") == pre:
                cls, basis = "presample", f"first bar {pre} is presample/{series.name}'s, the series' is {fb}"
            else:
                continue
            out.append({"ledger": led.name, "row": i, "digest": r.get("digest"),
                        "observed_at": r.get("observed_at"), "class": cls, "basis": basis})
    return out


def _listed(manifest: pathlib.Path) -> set:
    seen = set()
    if manifest.exists():
        for line in manifest.read_text(encoding="utf-8").splitlines():
            if line.strip():
                e = json.loads(line)
                k = (e["ledger"], int(e["row"]), e.get("digest"), e.get("observed_at"))
                (seen.discard if e.get("restore") else seen.add)(k)
    return seen


def _append(manifest: pathlib.Path, entries: list) -> int:
    if not entries:
        return 0
    manifest.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(manifest, "a", encoding="utf-8", newline="\n") as fh:
        for e in entries:
            fh.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
    return len(entries)


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="verb", required=True)
    c = sub.add_parser("classify")
    c.add_argument("--on", required=True)
    c.add_argument("--write", action="store_true")
    c.add_argument("--cache")
    c.add_argument("--manifest")
    r = sub.add_parser("restore")
    r.add_argument("--on", required=True)
    r.add_argument("--ledger", required=True)
    r.add_argument("--row", type=int, required=True)
    r.add_argument("--why", required=True)
    r.add_argument("--cache")
    r.add_argument("--manifest")
    a = ap.parse_args(argv)
    cache = pathlib.Path(a.cache) if a.cache else pathlib.Path(live_root()) / "data" / "cache"
    manifest = pathlib.Path(a.manifest) if a.manifest else md.RESIDUE_MANIFEST
    have = _listed(manifest)
    if a.verb == "classify":
        found = classify(cache)
        new = [dict(e, listed_on=a.on, ruling=RULING) for e in found
               if (e["ledger"], e["row"], e["digest"], e["observed_at"]) not in have]
        by = {}
        for e in found:
            by[e["class"]] = by.get(e["class"], 0) + 1
        print(f"classified {len(found)} rows in {len({e['ledger'] for e in found})} ledgers {by}; "
              f"new {len(new)}")
        if a.write:
            print(f"appended {_append(manifest, new)} entries to {manifest}")
        return 0
    rows = md.read_vintages(cache / (pathlib.Path(a.ledger).stem + ".csv"), as_recorded=True)
    if not 0 <= a.row < len(rows):
        print(f"REFUSED: {a.ledger} has no row {a.row}")
        return 2
    row = rows[a.row]
    key = (a.ledger, a.row, row.get("digest"), row.get("observed_at"))
    if key not in have:
        print(f"REFUSED: {a.ledger} row {a.row} is not listed")
        return 2
    _append(manifest, [{"ledger": a.ledger, "row": a.row, "digest": row.get("digest"),
                        "observed_at": row.get("observed_at"), "restore": True,
                        "listed_on": a.on, "why": a.why, "ruling": RULING}])
    print(f"restored {a.ledger} row {a.row}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
