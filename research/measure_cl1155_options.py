"""CL-1155 step 1: each option for the unnamed creation outcome kinds, broken
ALONE on the live store. Reads outcome LABELS only (P-R35), no measurement.

    py -3.14 research/measure_cl1155_options.py <bg_progress.jsonl> <presence_records.json>

Options, per unnamed kind: A attempt+hit, B attempt+miss, C excluded, D refuse
(today's code: the recut raises and the map stays frozen). Prints, per option,
the (family, instrument) records whose attempts or hits differ from option C,
and the frozen map's comparison."""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.prospecting import presence_seeding as ps  # noqa: E402
from adaptive_apex.research.cost_relook import is_relook_row  # noqa: E402

KNOWN = ps._EXCLUDED_PREFIXES


def named(o):
    return (o in ps._MISS or o.startswith(ps._HIT_PREFIXES)
            or o.startswith(KNOWN))


def tally(path, option):
    c = collections.defaultdict(lambda: [0, 0])
    unnamed = collections.Counter()
    cells = collections.defaultdict(set)
    for line in open(path, encoding="utf-8", errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        cell, o = r.get("cell", ""), r.get("outcome", "")
        parts = cell.split("|")
        if len(parts) < 2 or is_relook_row(r):
            continue
        key = (parts[1], parts[0])
        if named(o):
            if o in ps._MISS:
                c[key][0] += 1
            elif o.startswith(ps._HIT_PREFIXES):
                c[key][0] += 1
                c[key][1] += 1
            continue
        kind = o.split(":")[0][:48]
        unnamed[kind] += 1
        cells[kind].add(key)
        if option == "A":
            c[key][0] += 1
            c[key][1] += 1
        elif option == "B":
            c[key][0] += 1
        elif option == "D":
            return None, unnamed, cells
    return dict(c), unnamed, cells


def main(bg, frozen):
    base, unnamed, cells = tally(bg, "C")
    print("unnamed kinds (rows, distinct family|instrument):")
    for k, v in unnamed.most_common():
        print(f"  {v:5d} rows {len(cells[k]):4d} records  {k!r}")
    old = {(r["family"], r["instrument"]): (r["n_attempts"], r["n_hits"])
           for r in json.load(open(frozen, encoding="utf-8"))["records"]
           if r.get("tier") == "recut"}
    newc = {k: tuple(v) for k, v in base.items() if v[0]}
    down = [k for k in old if k in newc and (newc[k][0] < old[k][0]
                                            or newc[k][1] < old[k][1])]
    print(f"C: {len(newc)} records vs frozen {len(old)}; lost "
          f"{len(set(old) - set(newc))}; any count DOWN {len(down)}")
    for opt in ("A", "B"):
        t, _, _ = tally(bg, opt)
        moved = [k for k in t if tuple(t[k]) != tuple(base.get(k, (0, 0)))]
        flip = [k for k in moved if t[k][1] > 0 and base.get(k, (0, 0))[1] == 0]
        newrec = [k for k in moved if base.get(k, (0, 0))[0] == 0]
        print(f"{opt}: {len(moved)} records move; {len(newrec)} records "
              f"exist ONLY because of an unnamed row; {len(flip)} flip "
              "absent->present")
    t, _, _ = tally(bg, "D")
    print("D: recut raises; map frozen" if t is None else "D: no unnamed row")


if __name__ == "__main__":
    main(*sys.argv[1:3])
