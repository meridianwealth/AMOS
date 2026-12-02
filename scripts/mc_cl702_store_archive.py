"""GATE mc_cl702_store_archive — F177 / CL-702, R-CL702-1 step 4 (session A10, 2026-12-02).

Pre-registered at 9032827f, `research/R-CL702-paper-test-residue-four-steps.md` section 4, BEFORE this
file existed. It tests mechanism M, the lossless store archive both refined options (R-A, R-K) rely on:
one zstd frame per file (stdlib `compression.zstd`, level 19, 1 MiB chunks) and a manifest of bytes,
lines and sha256 of source and frame; `archive` REFUSES a source that changes while read and a
destination that already holds an archive; `verify(..., source=...)` restores each frame and compares it
with the manifest AND the source read fresh.

R24: plants P1 (CRLF normalised), P2 (unterminated last line dropped), P3 (blank lines dropped),
P4 (frame truncated), P5 (frame byte flipped), P6 (source appended mid-read), P7 (file omitted),
P8 (archive over an existing one) must each be CAUGHT in every trial; the twin is the 200 healthy
worlds per seed (GREEN); the live replay reads the live `artifacts/paper_test/` read-only, frames in
memory, against step 1's digests. Decision rule (section 4.5): ADOPT M iff 200/200 GREEN on both seeds,
every plant caught in every trial, live GREEN on all four files.

Writes: synthetic sources only, inside a `tempfile.TemporaryDirectory` removed at exit. Never the live
tree. The verdict goes to stdout as JSON.

    py -3.14 scripts/mc_cl702_store_archive.py --seed 20261202 [--live ROOT] [--worlds 200]
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import random
import re
import shutil
import sys
import tempfile
from typing import Callable, Dict, Optional

from compression import zstd

FIXED_SEED = 702
R24 = {"plants": ["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8"], "twin": "T-HEALTHY",
       "red": ["P1 CRLF normalised, P2 unterminated last line dropped, P3 blank lines dropped: verify against the source must FAIL",
               "P4 frame truncated, P5 frame byte flipped, P7 file omitted: verify must FAIL",
               "P6 source appended mid-read, P8 archive over an existing one: archive must REFUSE",
               "each caught in every trial, at least 50 trials each per seed"],
       "green": ["T-HEALTHY: 200 synthetic worlds per seed archive and verify against the source, sha256 identical",
                 "live replay: the four live artifacts/paper_test/ files, read-only, frames in memory, digests equal to step 1's"],
       "same_path": "plants, healthy worlds and the live replay all go through the same `archive` and `verify`",
       "seeds": {"fixed": [702], "fresh": "20261202, passed as --seed (pre-registered at 9032827f)"},
       "live": "artifacts/paper_test/ read-only, frames in memory"}
PREREG = "9032827f"
LEVEL = 19
CHUNK = 1 << 20
TRIALS_MIN = 50
LIVE_DIGESTS = {
    "decisions.jsonl": "eca41a8e4b1b8435cf5f2ff1edb92b1a10377efe6c4e2f56ae39e682333dbf80",
    "entries.jsonl": "f0842851fd220f3f89daf4ef5958a4938150a47af865ad747e12c9d3d24b38b1",
    "exits.jsonl": "2c36f5552dbc482a8ca22a7d64529854d554ddc07e332400b3774d22de1542e0",
    "realized_trades.jsonl": "c6f8e963bceb79faa238d45b196460d585415b9d56a33dad2d1a25135c288f96",
}


class Refused(Exception):
    pass


# ---------------------------------------------------------------- mechanism M (the candidate)

def _stat(p):
    st = os.stat(p)
    return (st.st_size, st.st_mtime_ns)


def archive(src_dir: str, dest: Dict[str, bytes], names=None,
            transform: Optional[Callable[[bytes], bytes]] = None,
            mid_read: Optional[Callable[[str], None]] = None) -> dict:
    """Frames into `dest` (name -> bytes) and the manifest. `transform` and `mid_read` exist only for
    the plants; M itself passes neither."""
    if dest:
        raise Refused("destination already holds an archive")
    names = sorted(os.listdir(src_dir)) if names is None else names
    manifest = {"level": LEVEL, "files": {}}
    for n in names:
        p = os.path.join(src_dir, n)
        before = _stat(p)
        h, lines, size = hashlib.sha256(), 0, 0
        c = zstd.ZstdCompressor(level=LEVEL)
        parts = []
        first = True
        with open(p, "rb") as f:
            nxt = f.read(CHUNK)
            while nxt:
                b, nxt = nxt, f.read(CHUNK)
                if transform is not None:
                    b = transform(b, first, not nxt)
                h.update(b); lines += b.count(b"\n"); size += len(b)
                parts.append(c.compress(b))
                if first and mid_read is not None:
                    mid_read(p)
                first = False
        if first and mid_read is not None:
            mid_read(p)
        parts.append(c.flush())
        if _stat(p) != before:
            raise Refused(f"{n} changed while it was read")
        frame = b"".join(parts)
        dest[n] = frame
        manifest["files"][n] = {"bytes": size, "lines": lines, "sha256_src": h.hexdigest(),
                                "sha256_frame": hashlib.sha256(frame).hexdigest()}
    return manifest


def _sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def verify(manifest: dict, frames: Dict[str, bytes], source: Optional[str] = None) -> list:
    """The reasons the archive does not hold; [] when it holds."""
    bad = []
    if set(manifest["files"]) != set(frames):
        bad.append("manifest and frames name different files")
    if source is not None and set(os.listdir(source)) != set(manifest["files"]):
        bad.append("source and manifest name different files")
    for n, m in manifest["files"].items():
        fr = frames.get(n)
        if fr is None:
            continue
        if hashlib.sha256(fr).hexdigest() != m["sha256_frame"]:
            bad.append(f"{n}: frame digest differs")
        h, size = hashlib.sha256(), 0
        try:
            with zstd.ZstdFile(io.BytesIO(fr), "rb") as f:
                for b in iter(lambda: f.read(CHUNK), b""):
                    h.update(b); size += len(b)
        except Exception as e:
            bad.append(f"{n}: frame does not decompress ({type(e).__name__})")
            continue
        if size != m["bytes"] or h.hexdigest() != m["sha256_src"]:
            bad.append(f"{n}: restored bytes differ from the manifest")
        if source is not None and os.path.exists(os.path.join(source, n)) \
                and _sha_file(os.path.join(source, n)) != h.hexdigest():
            bad.append(f"{n}: restored bytes differ from the source")
    return bad


# ---------------------------------------------------------------- worlds

def _vocab(rng):
    out = []
    for _ in range(rng.randint(1, 200)):
        L = rng.randint(1, 5000)
        if rng.random() < 0.10:
            out.append(bytes(rng.getrandbits(8) for _ in range(min(L, 400))).replace(b"\n", b"\0").replace(b"\r", b"\0"))
        else:
            out.append(("".join(rng.choice('abcdefghij{}":, 0123456789') for _ in range(min(L, 400)))
                        * max(1, L // 400)).encode())
    return out


def make_file(rng, path):
    with open(path, "wb") as f:
        if rng.random() < 0.05:
            return
        voc = _vocab(rng)
        total = rng.randint(1, 50_000)
        torn = rng.uniform(0, 0.01)
        n = 0
        last = None
        while n < total:
            line = rng.choice(voc)
            run = min(rng.randint(1, 5000), total - n)
            term = b"\r\n" if rng.random() < 0.5 else b"\n"
            for _ in range(run):
                if rng.random() < torn:
                    f.write(line[: max(1, len(line) // 2)])
                    f.write(rng.choice(voc) + term)
                else:
                    f.write(line + term)
            n += run
            last = line
        if last is not None and rng.random() < 0.30:
            f.write(last[:10] or b"x")


def make_world(rng, d):
    for i in range(rng.randint(1, 6)):
        make_file(rng, os.path.join(d, f"f{i}.jsonl"))


# ---------------------------------------------------------------- plants

def _p1(b, first, last):
    """Normalises CRLF to LF."""
    return b.replace(b"\r\n", b"\n")


def _p2(b, first, last):
    """Drops the unterminated final line (the last chunk only)."""
    if last and not b.endswith(b"\n"):
        i = b.rfind(b"\n")
        return b[: i + 1] if i >= 0 else b""
    return b


def _p3(b, first, last):
    """Drops blank lines (a line holding only its terminator)."""
    b = re.sub(rb"(?<=\n)\r?\n", b"", b)
    if first:
        b = re.sub(rb"\A(?:\r?\n)+", b"", b)
    return b


def run_seed(seed: int, worlds: int, tmp: str) -> dict:
    rng = random.Random(seed)
    healthy_green = 0
    healthy_fail = []
    caught = {p: 0 for p in R24["plants"]}
    trials = {p: 0 for p in R24["plants"]}
    for w in range(worlds):
        d = os.path.join(tmp, f"s{seed}w{w}")
        os.makedirs(d)
        make_world(rng, d)
        frames: Dict[str, bytes] = {}
        try:
            man = archive(d, frames)
            why = verify(man, frames, source=d)
        except Refused as e:
            why = [f"refused: {e}"]
        if why:
            healthy_fail.append({"world": w, "why": why[:3]})
        else:
            healthy_green += 1
        names = sorted(os.listdir(d))
        datas = {n: open(os.path.join(d, n), "rb").read() for n in names}

        def trial(p, fn):
            trials[p] += 1
            try:
                ok = fn()
            except Refused:
                ok = False
            if not ok:
                caught[p] += 1

        crlf = [n for n in names if b"\r\n" in datas[n]]
        if crlf:
            trial("P1", lambda: not verify(*_arch(d, transform=_p1), source=d))
        unterm = [n for n in names if datas[n] and not datas[n].endswith(b"\n")]
        if unterm:
            trial("P2", lambda: not verify(*_arch(d, transform=_p2), source=d))
        # P3: plant a blank line where absent, in a copy of the world
        d3 = d + "_p3"
        os.makedirs(d3)
        for n in names:
            with open(os.path.join(d3, n), "wb") as f:
                f.write(datas[n] if b"\n\n" in datas[n] else b"\n" + datas[n])
        trial("P3", lambda: not verify(*_arch(d3, transform=_p3), source=d3))
        nonempty = [n for n in names if frames.get(n)]
        if nonempty and not why:
            n = rng.choice(nonempty)
            k = rng.randint(1, len(frames[n]) - 1)
            fr4 = dict(frames); fr4[n] = frames[n][:-k]
            trial("P4", lambda: not verify(man, fr4, source=d))
            fr5 = dict(frames); b = bytearray(frames[n]); i = rng.randrange(len(b)); b[i] ^= 1 << rng.randrange(8)
            fr5[n] = bytes(b)
            trial("P5", lambda: not verify(man, fr5, source=d))
        d6 = d + "_p6"
        os.makedirs(d6)
        for n in names:
            with open(os.path.join(d6, n), "wb") as f:
                f.write(datas[n])

        def _append(p):
            with open(p, "ab") as f:
                f.write(b'{"late": 1}\n')
        trial("P6", lambda: not verify(*_arch(d6, mid_read=_append), source=d6))
        if not why:
            gone = rng.choice(names)
            man7 = {"level": man["level"], "files": {k: v for k, v in man["files"].items() if k != gone}}
            fr7 = {k: v for k, v in frames.items() if k != gone}
            trial("P7", lambda: not verify(man7, fr7, source=d))
            if frames:
                trial("P8", lambda: (archive(d, dict(frames)), True)[1])
        for x in (d, d3, d6):
            shutil.rmtree(x, ignore_errors=True)
    return {"seed": seed, "worlds": worlds, "healthy_green": healthy_green,
            "healthy_fail": healthy_fail[:10], "caught": caught, "trials": trials}


def _arch(d, **kw):
    fr: Dict[str, bytes] = {}
    man = archive(d, fr, **kw)
    return man, fr


def run_live(root: str) -> dict:
    d = os.path.join(root, "artifacts", "paper_test")
    fr: Dict[str, bytes] = {}
    man = archive(d, fr)
    why = verify(man, fr, source=d)
    digests = {n: m["sha256_src"] for n, m in man["files"].items()}
    match = digests == LIVE_DIGESTS
    return {"green": (not why) and match, "why": why, "digests_match_step1": match,
            "frame_bytes": {n: len(v) for n, v in fr.items()},
            "sha256_frame": {n: m["sha256_frame"] for n, m in man["files"].items()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--worlds", type=int, default=200)
    a = ap.parse_args(argv)
    if a.seed == FIXED_SEED:
        print(json.dumps({"refused": f"the fresh seed equals the fixed seed {FIXED_SEED}"}))
        return 2
    with tempfile.TemporaryDirectory(prefix="mc_cl702_") as tmp:
        seeds = [run_seed(s, a.worlds, tmp) for s in [FIXED_SEED, a.seed]]
    live = run_live(a.live)
    plants_ok = all(s["trials"][p] >= TRIALS_MIN and s["caught"][p] == s["trials"][p]
                    for s in seeds for p in R24["plants"])
    pooled_short = {p: sum(s["trials"][p] for s in seeds) for p in R24["plants"]}
    healthy_ok = all(s["healthy_green"] == s["worlds"] == a.worlds for s in seeds)
    adopt = healthy_ok and plants_ok and live["green"]
    print(json.dumps({"gate": "mc_cl702_store_archive", "prereg": PREREG, "R24": R24,
                      "seeds": seeds, "trials_pooled": pooled_short, "live": live,
                      "healthy_ok": healthy_ok, "plants_ok": plants_ok,
                      "verdict": "ADOPT" if adopt else "NOT ADOPTED"}, indent=1))
    return 0 if adopt else 1


if __name__ == "__main__":
    sys.exit(main())
