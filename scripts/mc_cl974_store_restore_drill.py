"""CL-974 simulation: does the store-restore drill catch a copy that cannot give
the live stores back, without false alarms when the live tree has merely moved
on, on the SHIPPED path (`backup.store_restore_drill`)?

Each world is a synthetic live tree (a seeded number of `.jsonl` and `.json`
stores with seeded rows), copied the way `copy_estate` copies stores (the same
`_store_files` / `_read_store` / `_put`, a manifest of sha256), then ONE event:

  healthy             nothing
  appended            live rows appended after the copy began
  rewritten_after     a whole-file store rewritten after the copy began
  born_after          a new live store written after the copy began
  gone_after          a copied store deleted from live after the copy
  copy_row_lost       the copy lost a row; its manifest re-sealed to agree
  middle_row_changed  a middle row of the copy changed, count and last row equal, re-sealed
  flipped_restore     a copied byte flipped, manifest not re-sealed
  missing_from_copy   a copied store's file gone from the copy
  live_not_copied     a live store written BEFORE the copy began, absent from it
  stale_whole_file    the copy holds an older whole-file store, re-sealed
  live_shrunk         the live `.jsonl` holds fewer rows than its copy

Three proofs are scored on every world: the shipped drill; the proof the
nightly had before CL-974 (every copied file re-hashed against its OWN
manifest, `restore_drill`'s store leg); and the RULED words alone (restore +
row count + last-row hash, no prefix).

Run:  py -3.14 scripts/mc_cl974_store_restore_drill.py               # fixed seeds
      py -3.14 scripts/mc_cl974_store_restore_drill.py --seed 974    # a fresh seed
      py -3.14 scripts/mc_cl974_store_restore_drill.py --plant-manifest-only
      py -3.14 scripts/mc_cl974_store_restore_drill.py --plant-ruled-only
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from adaptive_apex.governance import backup as B  # noqa: E402

R24 = {
    "red": [
        "--plant-manifest-only: the proof before CL-974 (the copy re-hashed against its own "
        "manifest). It passes every re-sealed fault and every live-side fault, so I2 goes RED.",
        "--plant-ruled-only: the ruled words alone (row count + last-row hash, no prefix). It "
        "passes middle_row_changed, so I2 goes RED.",
    ],
    "green": ["I1 healthy, appended, rewritten_after, born_after and gone_after: the drill passes every one"],
    "same_path": "one world builder, one copy (copy_estate's own _store_files/_read_store/_put) and the "
                 "shipped backup.store_restore_drill; a plant and its twin differ only by the event applied",
    "invariants": {
        "I1": "no false alarm: the drill passes every world where live only moved on after the copy",
        "I2": "every fault world fails the scored proof",
        "I3": "the finding the build rests on: the manifest-only proof passes at least one fault world",
        "I4": "what the prefix adds: the ruled-only proof passes middle_row_changed",
    },
    "seeds": {"fixed": [1, 2, 3], "fresh": [974, 20261201]},
}
GOOD = ("healthy", "appended", "rewritten_after", "born_after", "gone_after")
BAD = ("copy_row_lost", "middle_row_changed", "flipped_restore", "missing_from_copy",
       "live_not_copied", "stale_whole_file", "live_shrunk")
SINCE = 2_000_000_000.0
AFTER = SINCE + 60


def _row(rng, i):
    return (json.dumps({"i": i, "v": rng.randint(0, 10 ** 6)}) + "\n").encode()


def _make_live(root: Path, rng: random.Random):
    jl, js = [], []
    for k in range(rng.randint(3, 8)):
        rel = f"data/g{k % 3}/s{k}.jsonl"
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"".join(_row(rng, i) for i in range(rng.randint(3, 40))))
        jl.append(rel)
    for k in range(rng.randint(2, 6)):
        rel = f"data/g{k % 2}/w{k}.json"
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"k": k, "v": rng.random()}))
        js.append(rel)
    for p in root.rglob("*"):
        if p.is_file():
            os.utime(p, (SINCE - 3600, SINCE - 3600))
    return jl, js


def _copy(live: Path, copy: Path):
    """The stores leg of `copy_estate`, on its own functions."""
    files = {}
    for rel in B._store_files(str(live)):
        data, _ = B._read_store(str(live / rel))
        files["stores/" + rel] = {"sha256": B._put(str(copy / "stores" / rel), data), "bytes": len(data)}
    (copy / B.MANIFEST).write_text(json.dumps({"files": files}), encoding="utf-8")


def _reseal(copy: Path, rel: str, data: bytes):
    (copy / "stores" / rel).write_bytes(data)
    man = json.loads((copy / B.MANIFEST).read_text(encoding="utf-8"))
    man["files"]["stores/" + rel] = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    (copy / B.MANIFEST).write_text(json.dumps(man), encoding="utf-8")


def _apply(event, live: Path, copy: Path, jl, js, rng):
    jrel, w = rng.choice(jl), rng.choice(js)
    if event == "appended":
        with open(live / jrel, "ab") as fh:
            fh.write(_row(rng, 999))
        os.utime(live / jrel, (AFTER, AFTER))
    elif event == "rewritten_after":
        (live / w).write_text('{"new": 1}')
        os.utime(live / w, (AFTER, AFTER))
    elif event == "born_after":
        (live / "data/g0/born.jsonl").write_bytes(_row(rng, 0))
        os.utime(live / "data/g0/born.jsonl", (AFTER, AFTER))
    elif event == "gone_after":
        (live / w).unlink()
    elif event == "copy_row_lost":
        rows = (copy / "stores" / jrel).read_bytes().splitlines(keepends=True)
        del rows[rng.randrange(len(rows) - 1)]
        _reseal(copy, jrel, b"".join(rows))
    elif event == "middle_row_changed":
        rows = (copy / "stores" / jrel).read_bytes().splitlines(keepends=True)
        m = rng.randrange(len(rows) - 1)
        rows[m] = (json.dumps({"i": m, "v": -1}) + "\n").encode()
        _reseal(copy, jrel, b"".join(rows))
    elif event == "flipped_restore":
        p = copy / "stores" / w
        b = bytearray(p.read_bytes())
        b[len(b) // 2] ^= 0x01
        p.write_bytes(bytes(b))
    elif event == "missing_from_copy":
        (copy / "stores" / jrel).unlink()
    elif event == "live_not_copied":
        (live / "data/g1/old.jsonl").write_bytes(_row(rng, 0))
        os.utime(live / "data/g1/old.jsonl", (SINCE - 60, SINCE - 60))
    elif event == "stale_whole_file":
        _reseal(copy, w, b'{"stale": true}')
    elif event == "live_shrunk":
        rows = (live / jrel).read_bytes().splitlines(keepends=True)
        (live / jrel).write_bytes(b"".join(rows[:-2]))
        os.utime(live / jrel, (AFTER, AFTER))


def _manifest_only(copy: Path) -> bool:
    man = json.loads((copy / B.MANIFEST).read_text(encoding="utf-8"))
    for k, v in man["files"].items():
        p = copy / k
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != v["sha256"]:
            return False
    return True


def _ruled_only(copy: Path, live: Path) -> bool:
    """Restore + row count + last-row hash per `.jsonl`, sha or later write otherwise; no prefix."""
    if not _manifest_only(copy):
        return False
    man = json.loads((copy / B.MANIFEST).read_text(encoding="utf-8"))
    copied = {k[len("stores/"):] for k in man["files"]}
    for rel in copied:
        c = (copy / "stores" / rel).read_bytes()
        lp = live / rel
        if not lp.is_file():
            continue
        lv = lp.read_bytes()
        if rel.endswith(".jsonl"):
            cr, lr = c.splitlines(keepends=True), lv.splitlines(keepends=True)
            if len(lr) < len(cr) or (cr and lr[len(cr) - 1] != cr[-1]):
                return False
        elif lv != c and os.path.getmtime(lp) <= SINCE:
            return False
    for rel in set(B._store_files(str(live))) - copied:
        if os.path.getmtime(live / rel) <= SINCE:
            return False
    return True


def run(seed: int):
    rng = random.Random(seed)
    out = []
    for event in GOOD + BAD:
        tmp = Path(tempfile.mkdtemp(prefix="mc974_"))
        try:
            live, copy, scratch = tmp / "live", tmp / "copy", tmp / "scratch"
            jl, js = _make_live(live, rng)
            _copy(live, copy)
            _apply(event, live, copy, jl, js, rng)
            d = B.store_restore_drill(str(copy), str(live), str(scratch), copy_started_epoch=SINCE)
            out.append((event, d.ok, _manifest_only(copy), _ruled_only(copy, live)))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return out


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--seed", type=int, action="append")
    g = a.add_mutually_exclusive_group()
    g.add_argument("--plant-manifest-only", action="store_true")
    g.add_argument("--plant-ruled-only", action="store_true")
    a = a.parse_args(argv)
    fails, man_missed, ruled_missed_mid = [], 0, 0
    for seed in a.seed or R24["seeds"]["fixed"]:
        for event, drill, man, ruled in run(seed):
            scored = man if a.plant_manifest_only else ruled if a.plant_ruled_only else drill
            print(f"seed {seed} {event:19s} drill {'PASS' if drill else 'FAIL'}  "
                  f"manifest-only {'PASS' if man else 'FAIL'}  ruled-only {'PASS' if ruled else 'FAIL'}")
            if event in GOOD and not scored:
                fails.append(f"I1 seed {seed} {event}: false alarm")
            if event in BAD and scored:
                fails.append(f"I2 seed {seed} {event}: passed")
            if event in BAD and man:
                man_missed += 1
            if event == "middle_row_changed" and ruled:
                ruled_missed_mid += 1
    if not man_missed:
        fails.append("I3: the manifest-only proof caught every fault; the drill adds nothing measured")
    if not ruled_missed_mid:
        fails.append("I4: the ruled-only proof caught every middle_row_changed; the prefix adds nothing measured")
    print(f"manifest-only passed {man_missed} fault world(s); ruled-only passed {ruled_missed_mid} middle_row_changed")
    print("RED: " + "; ".join(fails) if fails else "GREEN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
