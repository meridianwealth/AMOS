"""CL-1267 own-measurement leg: how many cache series on the live store are
unordered or carry a duplicate stamp, and how many of those would
`bar_completeness.completeness` have declared wholly trusted.

Read-only. Usage: py -3.14 research/R-CL1267-gate/measure_chronology.py <cache_dir>
"""
import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors.bar_completeness import _stamp_to_utc  # noqa: E402


def main(cache):
    files = sorted(pathlib.Path(cache).glob("*.csv"))
    n = unparsed = unordered = dup = last_not_max = 0
    examples = []
    for p in files:
        try:
            with open(p, encoding="utf-8", newline="") as fh:
                rows = list(csv.reader(fh))
        except OSError:
            continue
        if not rows:
            continue
        stamps = [_stamp_to_utc(r[0]) for r in rows[1:] if r]
        stamps = [s for s in stamps if s is not None]
        if len(stamps) < 2:
            unparsed += 1
            continue
        n += 1
        back = sum(1 for a, b in zip(stamps, stamps[1:]) if b < a)
        same = sum(1 for a, b in zip(stamps, stamps[1:]) if b == a)
        if back:
            unordered += 1
        if same:
            dup += 1
        if max(stamps) > stamps[-1]:
            last_not_max += 1
        if (back or same) and len(examples) < 10:
            examples.append((p.name, back, same))
    print(f"cache {cache}")
    print(f"series read (>=2 parsed stamps): {n}; too short or unparsed: {unparsed}")
    print(f"with a backward step: {unordered}")
    print(f"with a duplicate stamp: {dup}")
    print(f"last row not the newest stamp: {last_not_max}")
    for e in examples:
        print("  example", e)


if __name__ == "__main__":
    main(sys.argv[1])
