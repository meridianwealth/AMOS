"""A STORE, ARCHIVED LOSSLESSLY AND PROVEN — F177 / CL-702 (session A10, 2026-12-02). PROVISIONAL.

Research note `research/R-CL702-paper-test-residue-four-steps.md` (four steps READY at 2584d3e1;
ruling R-CL702-1 asked, not given). Gate `scripts/mc_cl702_store_archive.py`, ADOPT on two runs
(c4b2137c, f0a9411c): 400 of 400 healthy worlds, plants P1-P8 caught in every trial, the live
replay byte-exact.

THE GAP, NAMED BEFORE THE BUILD (R3). The estate has no way to take a store whose bytes must not be
lost and carry them, provably whole, into a form that can travel: the nightly backup copies `data/`
and non-ignored working files only, so a gitignored store has no copy off the disk, and no module
archives a store (`capability_inventory --check` compress, zstd, run-length, migrate: none). The
store that found the gap is the live `artifacts/paper_test/` (4,409,192,313 bytes, 123 distinct
planted lines, read by nothing, backed up by nothing). What the system does today in the gap's
absence: keeps the bytes on one disk, or loses them.

WHAT THIS DOES. `archive` reads each file of a store once, streaming, into one STANDARD zstd frame
(stdlib `compression.zstd`, level 19, the format any zstd tool restores: a restore never depends
on this estate's code), and a manifest naming each file's bytes, lines and sha256 of source and
frame. It REFUSES a source whose (size, mtime_ns) changes while it is read. `publish` writes the
frames and manifest into a NEW folder, built in an exclusive sibling and renamed into place, and
REFUSES a destination that exists (append-only, S6: an archive is never written over). `verify`
restores every frame by streaming and holds it to the manifest; given `source`, it also holds it to
the source re-read, which is the only form that catches an archiver that altered bytes before
hashing them (plants P1-P3), and the form any removal of a source must stand on.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The gate held the frames in memory and asked only
whether the bytes came back; this publishes them as a record that cannot be torn (whole or absent)
or overwritten, names the store's provenance and the date it was taken in the manifest (the date is
a parameter, never the wall clock, S8), and serves any store, not only the one that found the gap.

WHAT IT NEVER DOES. It never writes, moves or removes a source byte. Removing a source after its
archive is proven is a governance act on an append-only store and is NOT in this module: for
`artifacts/paper_test/` it waits for Hussain's ruling R-CL702-1.

LIMITS, STATED. Frames are held in memory while one store is archived: right for stores whose
frames are small (this one's are 640,203 bytes), wrong for a store of incompressible gigabytes.
A source that changes and changes back inside one read is not seen (size and mtime_ns only).
"""
from __future__ import annotations

import hashlib
import io
import json
import os
from typing import Dict, List, Optional, Sequence, Tuple

from compression import zstd

LEVEL = 19          #: the gate's level (pre-registered at 9032827f); chosen a priori: smallest standard frame, 19 s for 4.4 GB
CHUNK = 1 << 20     #: 1 MiB reads; chosen a priori
MANIFEST = "manifest.json"
FRAME_SUFFIX = ".zst"


class Refused(Exception):
    """An archive this module will not take or will not write."""


def _stat(p: str) -> Tuple[int, int]:
    st = os.stat(p)
    return (st.st_size, st.st_mtime_ns)


def frame_file(path: str) -> Tuple[bytes, dict]:
    """One file as one zstd frame and its manifest entry. REFUSES a file that changed while read."""
    before = _stat(path)
    h, lines, size = hashlib.sha256(), 0, 0
    c = zstd.ZstdCompressor(level=LEVEL)
    parts: List[bytes] = []
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
            lines += b.count(b"\n")
            size += len(b)
            parts.append(c.compress(b))
    parts.append(c.flush())
    if _stat(path) != before:
        raise Refused(f"{path} changed while it was read")
    frame = b"".join(parts)
    return frame, {"bytes": size, "lines": lines, "sha256_src": h.hexdigest(),
                   "sha256_frame": hashlib.sha256(frame).hexdigest()}


def archive(src_dir: str, *, taken_on: str, source_rel: str, why: str,
            names: Optional[Sequence[str]] = None) -> Tuple[Dict[str, bytes], dict]:
    """Every file of `src_dir` (or `names`) framed. `taken_on` is the caller's date (S8);
    `source_rel` the store's path as the estate names it; `why` its provenance, said in words."""
    names = sorted(n for n in os.listdir(src_dir) if os.path.isfile(os.path.join(src_dir, n))) \
        if names is None else list(names)
    frames: Dict[str, bytes] = {}
    manifest = {"source": source_rel, "taken_on": taken_on, "why": why, "level": LEVEL,
                "format": "zstd frame per file (RFC 8878), restore with any zstd tool", "files": {}}
    for n in names:
        frames[n], manifest["files"][n] = frame_file(os.path.join(src_dir, n))
    return frames, manifest


def publish(dest_dir: str, frames: Dict[str, bytes], manifest: dict) -> str:
    """Write the archive into the NEW folder `dest_dir`, whole or not at all. REFUSES an existing one."""
    if os.path.exists(dest_dir):
        raise Refused(f"{dest_dir} exists: an archive is never written over (S6)")
    if set(frames) != set(manifest.get("files", {})):
        raise Refused("frames and manifest name different files")
    parent = os.path.dirname(os.path.abspath(dest_dir))
    os.makedirs(parent, exist_ok=True)
    tmp = os.path.join(parent, "." + os.path.basename(dest_dir) + ".partial")
    os.mkdir(tmp)                                   # exclusive: a racing writer is refused here
    for n, fr in frames.items():
        with open(os.path.join(tmp, n + FRAME_SUFFIX), "xb") as f:
            f.write(fr)
    with open(os.path.join(tmp, MANIFEST), "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    os.rename(tmp, dest_dir)                        # refused if dest_dir appeared meanwhile
    return dest_dir


def load(dest_dir: str) -> Tuple[dict, Dict[str, bytes]]:
    """A published archive's manifest and frames."""
    with open(os.path.join(dest_dir, MANIFEST), encoding="utf-8") as f:
        manifest = json.load(f)
    frames = {}
    for fn in os.listdir(dest_dir):
        if fn.endswith(FRAME_SUFFIX):
            with open(os.path.join(dest_dir, fn), "rb") as f:
                frames[fn[: -len(FRAME_SUFFIX)]] = f.read()
    return manifest, frames


def from_blobs(blobs: Dict[str, bytes]) -> Tuple[dict, Dict[str, bytes]]:
    """An archive's manifest and frames from raw bytes keyed by file name, as a restore reads them
    out of a clone (`git cat-file blob`, no checkout and no line-ending filter between the remote's
    bytes and the check). R-CL702-1, ruled option (1), addendum 1539: the restore is proven from
    the remote, not from this disk."""
    if MANIFEST not in blobs:
        raise Refused(f"no {MANIFEST} among the restored files")
    manifest = json.loads(blobs[MANIFEST].decode("utf-8"))
    frames = {n[: -len(FRAME_SUFFIX)]: b for n, b in blobs.items() if n.endswith(FRAME_SUFFIX)}
    return manifest, frames


def _sha_file(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def verify(manifest: dict, frames: Dict[str, bytes], source: Optional[str] = None) -> List[str]:
    """The reasons the archive does not hold; [] when it holds. With `source`, every restored file is
    also held to the source re-read, and the source's file set to the manifest's."""
    bad: List[str] = []
    files = manifest.get("files", {})
    if set(files) != set(frames):
        bad.append("manifest and frames name different files")
    if source is not None:
        present = {n for n in os.listdir(source) if os.path.isfile(os.path.join(source, n))}
        if present != set(files):
            bad.append("source and manifest name different files")
    for n, m in sorted(files.items()):
        fr = frames.get(n)
        if fr is None:
            continue
        if hashlib.sha256(fr).hexdigest() != m["sha256_frame"]:
            bad.append(f"{n}: frame digest differs")
        h, size = hashlib.sha256(), 0
        try:
            with zstd.ZstdFile(io.BytesIO(fr), "rb") as f:
                for b in iter(lambda: f.read(CHUNK), b""):
                    h.update(b)
                    size += len(b)
        except Exception as e:  # a torn or corrupt frame
            bad.append(f"{n}: frame does not decompress ({type(e).__name__})")
            continue
        if size != m["bytes"] or h.hexdigest() != m["sha256_src"]:
            bad.append(f"{n}: restored bytes differ from the manifest")
        sp = os.path.join(source, n) if source is not None else None
        if sp is not None and os.path.isfile(sp) and _sha_file(sp) != h.hexdigest():
            bad.append(f"{n}: restored bytes differ from the source")
    return bad
