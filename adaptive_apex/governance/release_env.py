r"""The RELEASE'S OWN ENVIRONMENT — the locked closure, cloned offline into a
virtual environment keyed by the lock, verified file by file, and the
interpreter the standing loops are launched on. F112 / CL-385, R-CL385-1
part B, RULED by Hussain ("yes", ledger note under addendum 1252, f86869d0).

THE GAP, NAMED BEFORE THE BUILD (R3). A release (`release.py`) is one
commit, proven byte for byte, but it ran on the one shared system
interpreter that every session's pip writes. F108 (`environment.py`) records
and compares that interpreter, so an install is SEEN at the next adopt or
night; nothing made the release's packages its own. What the system did in
the gap's absence: the loops imported whatever the shared site folder held
at the moment they started.

WHAT THIS DOES.
* `build(source_python, lock_path, env_root)` reads the lock's pins, finds
  each pinned distribution in the SOURCE interpreter, and copies every file
  its RECORD lists, byte for byte, into a fresh `venv --without-pip` (no
  system site, so no user site either). No network and no pip: the bytes
  are the ones the gate measures. It is built into a `.building` sibling and
  renamed into place only once it verifies, so a half-built environment is
  never at the name a stamp can point to.
* Every copied file's sha256 is recorded in the environment's own
  `ENVIRONMENT.json` (with the lock's digest, the source interpreter, counts
  and bytes). `verify(env_root)` re-hashes every file and names each one
  MOVED or MISSING; F108's version-level reading cannot see an edit inside an
  installed file at an unchanged version, and this can.
* The environment is KEYED BY THE LOCK (`lock_digest`): releases on the same
  lock share one folder under `<releases>/_env/`, and a release on a new lock
  gets a new one; the old stays for rollback.
* `stamp_entry` / `launch_python(release_root)` are what the stamp records
  and what the manager launches loops with: the stamp names the
  environment's interpreter relative to the releases folder. A stamp that
  names one which is absent is REFUSED by the manager (no silent default:
  the cost registry's own rule), never replaced by the shared interpreter.
  A stamp that names none (every release built before this) keeps the
  shared interpreter, and the stamp says so.

WHAT IT DOES NOT DO. The base interpreter (stdlib, DLLs, the MSVC runtime
beside it) stays shared: a venv is built on it, and F108's interpreter
digest is what detects an in-place update of it. A distribution the source
interpreter lacks is refused, never fetched. The `.pyc` files RECORD lists
without a hash are copied and counted, not verified (pip writes them
unhashed). The clone is offline by construction; it never downloads.
Determinism: no clock is read; the caller dates nothing here.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

ENV_DIRNAME = "_env"
MANIFEST = "ENVIRONMENT.json"
STAMP_KEY = "release_env"
SCHEMA = "release-env-1"
OK, MOVED, ABSENT, UNREADABLE = "OK", "MOVED", "ABSENT", "UNREADABLE"


class EnvironmentRefused(RuntimeError):
    """The environment cannot be built honestly: a pinned distribution is
    not installed in the source, the source is not this interpreter, or the
    built clone does not read HELD."""


def lock_digest(lock_path) -> str:
    """sha256 of the lock's pin lines and its interpreter line, CR-blind:
    the environment's identity is what it pins, not the lock's comments."""
    text = Path(lock_path).read_text(encoding="utf-8").replace("\r\n", "\n")
    keep = [l.strip() for l in text.splitlines()
            if l.strip() and (not l.startswith("#") or l.startswith("# interpreter"))]
    return hashlib.sha256("\n".join(keep).encode("utf-8")).hexdigest()


def env_root_for(releases_dir, digest: str) -> Path:
    return Path(releases_dir) / ENV_DIRNAME / digest[:16]


def env_python(env_root) -> Path:
    return Path(env_root) / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _b64sha(data: bytes) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()


def _inside(p: Path, root: Path) -> bool:
    try:
        p.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _record_files(dist):
    text = dist.read_text("RECORD")
    if text is None:
        raise EnvironmentRefused(f"{dist.metadata['Name']}: no RECORD; its files cannot be named")
    base = Path(dist.locate_file("")).resolve()
    for row in csv.reader(text.splitlines()):
        if row:
            yield row[0], (base / row[0]).resolve()


def _site_of(python: Path) -> Path:
    r = subprocess.run([str(python), "-I", "-c",
                        "import json,sysconfig;print(json.dumps(sysconfig.get_path('purelib')))"],
                       capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise EnvironmentRefused(f"the new environment cannot be asked for its site: {r.stderr[-300:]}")
    return Path(json.loads(r.stdout))


def build(source_python: str, lock_path, env_root) -> dict:
    """Clone the lock's closure from `source_python` into `env_root` (reused
    when it is already there and verifies). Returns its manifest."""
    from importlib import metadata
    from adaptive_apex.governance import environment as E
    env_root = Path(env_root)
    if env_root.exists():
        v = verify(env_root)
        if v.status == OK:
            return v.manifest
        raise EnvironmentRefused(f"{env_root} exists and reads {v.status} ({v.summary()}); "
                                 "it is never rebuilt over: remove it by hand after reading why")
    if not os.path.samefile(source_python, sys.executable):
        raise EnvironmentRefused(f"the clone reads distributions from THIS interpreter ({sys.executable}); "
                                 f"run it under {source_python}")
    lock = E.read_lock(lock_path)
    if lock is None or not lock.pins:
        raise EnvironmentRefused(f"no pins in {lock_path}")
    tmp = env_root.with_name(env_root.name + ".building")
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(tmp)], check=True,
                   capture_output=True, timeout=600)
    site = _site_of(env_python(tmp))
    if not _inside(site, tmp):
        raise EnvironmentRefused(f"the new environment's site {site} is outside {tmp}")
    files: Dict[str, Optional[str]] = {}
    total = 0
    for name, version in sorted(lock.pins.items()):
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            raise EnvironmentRefused(f"{name}=={version} is pinned and not installed in the source")
        if dist.version != version:
            raise EnvironmentRefused(f"{name}: the lock pins {version}, the source has {dist.version}")
        for rel, src in _record_files(dist):
            dst = (site / rel).resolve()
            if not _inside(dst, tmp):
                raise EnvironmentRefused(f"{name}: {rel} would land outside the environment")
            if not src.is_file():
                continue
            data = src.read_bytes()
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
            total += len(data)
            key = dst.relative_to(tmp.resolve()).as_posix()
            files[key] = None if rel.endswith(".pyc") or rel.endswith("/RECORD") else _b64sha(data)
    manifest = {"schema": SCHEMA, "lock_digest": lock_digest(lock_path),
                "source_python": str(Path(sys.executable).resolve()),
                "pins": dict(sorted(lock.pins.items())), "files": files,
                "file_count": len(files), "bytes": total,
                "hashed": sum(1 for h in files.values() if h)}
    reading = E.lock_reading(lock, E.snapshot(str(env_python(tmp))))
    if reading.status != E.HELD:
        raise EnvironmentRefused(f"the clone reads {reading.status}: {reading.summary()}")
    (tmp / MANIFEST).write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, env_root)
    return manifest


@dataclass
class EnvReading:
    status: str
    moved: List[str] = field(default_factory=list)
    missing: List[str] = field(default_factory=list)
    manifest: dict = field(default_factory=dict)
    reason: str = ""

    def summary(self, limit: int = 5) -> str:
        if self.status == OK:
            return f"{self.manifest.get('hashed')} hashed files as built"
        if self.reason:
            return self.reason
        parts = []
        if self.moved:
            parts.append(f"{len(self.moved)} MOVED, e.g. {self.moved[:limit]}")
        if self.missing:
            parts.append(f"{len(self.missing)} MISSING, e.g. {self.missing[:limit]}")
        return "; ".join(parts)


def verify(env_root) -> EnvReading:
    """Every file the manifest hashed, re-hashed; every file it lists,
    present. OK, MOVED (with each file named), ABSENT or UNREADABLE."""
    env_root = Path(env_root)
    if not env_root.is_dir():
        return EnvReading(ABSENT, reason=f"{env_root} does not exist")
    try:
        manifest = json.loads((env_root / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return EnvReading(UNREADABLE, reason=f"{MANIFEST}: {exc}")
    moved, missing = [], []
    for rel, h in sorted((manifest.get("files") or {}).items()):
        p = env_root / rel
        if not p.is_file():
            missing.append(rel)
        elif h and _b64sha(p.read_bytes()) != h:
            moved.append(rel)
    if not env_python(env_root).is_file():
        missing.append(env_python(env_root).relative_to(env_root).as_posix())
    return EnvReading(MOVED if moved or missing else OK, moved, missing, manifest)


def stamp_entry(releases_dir, env_root, manifest: dict) -> dict:
    """What a release stamp records: the environment by its lock digest and
    its interpreter RELATIVE to the releases folder (the folder can be read
    from a junctioned path or the real one)."""
    rd = Path(releases_dir).resolve()
    return {"lock_digest": manifest["lock_digest"],
            "root": Path(env_root).resolve().relative_to(rd).as_posix(),
            "python": env_python(env_root).resolve().relative_to(rd).as_posix(),
            "file_count": manifest["file_count"], "hashed": manifest["hashed"],
            "bytes": manifest["bytes"]}


@dataclass
class Launch:
    python: Optional[str]
    source: str           # "release_env" | "shared" | "refused"
    reason: str = ""


def launch_python(release_root, shared: str) -> Launch:
    """The interpreter a release's loops are launched on. A stamp naming an
    environment gives that environment's interpreter, or a REFUSAL when it
    is absent; a stamp naming none (built before part B, or with
    `--shared-interpreter`) gives `shared`, said so."""
    from adaptive_apex.governance import live_root as LR
    st = LR.stamp(Path(release_root)) or {}
    entry = st.get(STAMP_KEY)
    if not entry:
        return Launch(shared, "shared", "the stamp names no release environment")
    py = Path(release_root).resolve().parent / entry["python"]
    if not py.is_file():
        return Launch(None, "refused", f"the stamp's release environment interpreter {py} is absent; "
                                       "a release never falls back to the shared interpreter")
    return Launch(str(py), "release_env")
