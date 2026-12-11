r"""R-CL1114-1 gate 5, a WRAPPER: runs gate 4 (scripts/mc_r_cl1114_1d_located_witness.py, the gate
under test, loaded by its git blob 0615572c2f01edc46019112a965cca2684ff559f) against
pre-registration 5 in research/R-CL1114-1-located-witness.md section 26, with two constants
re-pointed and nothing else: PREREG4 -> PREREG5 (the commit the candidate, split_adjust and
mc_f70_data_acts are loaded from) and C6_SEEDS -> the pre-registration's C6 seeds.

    py -3.14 scripts/mc_r_cl1114_1e_located_witness.py --seed 20261225 --out artifacts/mc_r_cl1114_1/run9.json
    py -3.14 scripts/mc_r_cl1114_1e_located_witness.py --seed 20261226 --out artifacts/mc_r_cl1114_1/run10.json

The record gate 4 writes carries `prereg` = PREREG5; this wrapper adds nothing to it.
"""
from __future__ import annotations

import subprocess
import sys
import types
from pathlib import Path

R24 = "R-CL1114-1 four-step gate 5: gate 4 (round 5d, C1-C4, C5' served bytes, C6) on fresh seeds"

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
PREREG5 = "a4d3480a61ff78e050aa0233e8c6de570847f6b9"
GATE4_BLOB = "0615572c2f01edc46019112a965cca2684ff559f"
C6_SEEDS = (20261227, 20261228)


def load_gate4():
    src = subprocess.run(["git", "-C", str(HERE), "cat-file", "blob", GATE4_BLOB], capture_output=True,
                         text=True, check=True, encoding="utf-8").stdout
    mod = types.ModuleType("mc_r_cl1114_1d_at_blob")
    mod.__file__ = str(HERE / "scripts" / "mc_r_cl1114_1d_located_witness.py")
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    mod.PREREG4 = PREREG5
    mod.C6_SEEDS = C6_SEEDS
    return mod


def main(argv=None) -> int:
    return load_gate4().main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
