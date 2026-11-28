r"""Is a ruling ask's research READY for Hussain — did it run the four steps, in order? (F197 / CL-769)

    py -3.14 tools/ask_readiness.py research/R-CL769-ask-readiness.md [MORE NOTES ...] [--rev SHA] [--json]

Reads each note's own git history (`adaptive_apex/governance/ask_readiness.py`, whose docstring
names every obligation) and prints READY or NOT READY with the commits that fail. Exit 0 when every
note is READY, 1 otherwise. A builder runs it before sending an ask; amos-assistant runs it before
presenting one, and `tools/assignments.py report` runs it on every note a hand-off's rulings or
provisionals cite. It refuses nothing: holding an unready ask is the assistant's act.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.governance import ask_readiness as AR  # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("notes", nargs="+")
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    out, ok = [], True
    for n in a.notes:
        try:
            v = AR.check(ROOT, n, a.rev)
        except (RuntimeError, ValueError) as e:
            v = AR.Verdict(note=n, ready=False, findings=[f"UNREADABLE: {e}"])
        ok = ok and v.ready
        out.append(v)
    if a.json:
        print(json.dumps([{"note": v.note, "ready": v.ready, "findings": v.findings, "facts": v.facts}
                          for v in out], indent=1))
    else:
        for v in out:
            print("\n".join(v.lines()))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
