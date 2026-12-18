"""CL-1223 D3 step 4 (session A9, F257, 2026-12-18): a FIXED sample of the settling transitions, printed whole for hand labels.

Read-only. Takes the transitions listed in `research/cl946/cl1223_settlings.txt` (written by
`research/measure_cl1223_settlings.py` at ddd0f110, 811 rows), draws a sample of --n with `random.Random(--seed)`
(seed 1223 and n 80 are fixed in the note's section 46 BEFORE the labels are written), and for each prints the row's
FULL Status cell at the settling commit, struck text removed, read from the vault's committed objects with `git show`.
The labels (R residual asserted live, N none, A ambiguous) are written by hand into
`research/cl946/cl1223_settling_labels.tsv` and committed before any gate code exists.

Usage: py -3.14 research/sample_cl1223_settlings.py [--seed 1223] [--n 80] > research/cl946/cl1223_settling_sample.txt
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))

from measure_cl1223_settlings import REG, _rows, _show  # noqa: E402
from adaptive_apex.governance.console import utf8_stdio  # noqa: E402
from adaptive_apex.governance.red_routing import _STRUCK_SPAN  # noqa: E402
from adaptive_apex.governance.vault_path import vault_root  # noqa: E402

SOURCE = ROOT / "research" / "cl946" / "cl1223_settlings.txt"


def transitions() -> list:
    out = []
    for ln in SOURCE.read_text(encoding="utf-8").splitlines():
        parts = ln.split("\t")
        if len(parts) >= 4 and parts[2].startswith("CL-"):
            out.append((parts[0], parts[1], parts[2]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=1223)
    ap.add_argument("--n", type=int, default=80)
    a = ap.parse_args()
    utf8_stdio()
    allt = transitions()
    pick = sorted(random.Random(a.seed).sample(range(len(allt)), a.n))
    vault = Path(vault_root())
    print(f"source {SOURCE.name}: {len(allt)} transitions; sample seed {a.seed}, n {a.n}; register {REG}")
    for k in pick:
        when, sha, q = allt[k]
        text = _show(vault, sha)
        row = _rows(text).get(q) if text else None
        status = " ".join(_STRUCK_SPAN.sub("", row.cell("Status") or "").split()) if row else "<row not found>"
        print(f"\n#{k}\t{when}\t{sha}\t{q}\n{status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
