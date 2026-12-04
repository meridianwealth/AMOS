"""Export the evidence branch per data area for upload (F58 / CL-1072).

    py -3.14 tools/evidence_export.py              export if the tip moved since the newest export
    py -3.14 tools/evidence_export.py --force      export even if it has not
    py -3.14 tools/evidence_export.py --list       the exports this tool keeps, newest last
    options: --on DATE (default: today, read HERE at the edge), --root DIR

Writes under `<parent of the live tree>/exports` by default; never into the
repository or the vault. Upload every area whose LAST CHANGED date in the
export's CHANGED.txt is on or after your last upload. The nightly runs the
same function. Library: `adaptive_apex/governance/evidence_export.py`
(R-CL1072-1 PROVISIONAL: the trigger, and the newest 7 kept).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.governance import evidence_export as EX  # noqa: E402


def main(argv=None, repo: str = None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    repo = repo or REPO
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--on")
    ap.add_argument("--root")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    root = a.root or EX.default_root(repo)
    if a.list:
        for r in EX.marked(root):
            print(f"{r['name']}  tip {r['tip'][:12]}  areas {len(r['areas'])}  "
                  f"not exported {sorted(r.get('not_exported') or {}) or 'none'}")
        return 0
    try:
        res = EX.export(repo, a.on or _dt.date.today().isoformat(), root=root, force=a.force)
    except EX.ExportError as exc:
        print(f"REFUSED: {exc}")
        return 1
    if res.folder is None:
        print(f"UNCHANGED: the tip {(res.tip or 'none')[:12]} is already exported"
              + (f" ({res.previous})" if res.previous else ""))
        return 0
    print(f"EXPORTED {res.folder} from tip {res.tip[:12]}")
    print(f"  changed since the previous export: {', '.join(res.changed) or 'none'}")
    for ar, why in sorted(res.not_exported.items()):
        print(f"  NOT EXPORTED {ar}: {why}")
    for p in res.pruned:
        print(f"  pruned {p}")
    print("  upload: see CHANGED.txt in the folder")
    return 0


if __name__ == "__main__":
    sys.exit(main())
