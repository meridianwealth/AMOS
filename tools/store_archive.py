"""STORE ARCHIVE — the command line over `adaptive_apex/governance/store_archive.py` (F177 / CL-702,
PROVISIONAL; ruling R-CL702-1 asked).

    py -3.14 tools/store_archive.py write  SRC_DIR DEST_DIR --source-rel REL --on YYYY-MM-DD --why TEXT
    py -3.14 tools/store_archive.py verify DEST_DIR [--source SRC_DIR]

`write` reads the store (never writes, moves or removes a source byte), publishes a NEW archive
folder whole, then verifies it against the source and exits 1 if it does not hold. `verify` restores
every frame; with `--source` it also holds them to the source re-read (the proof a removal needs).
Removing a source is NOT a verb here: it is a governance act (R-CL702-1).

    py -3.14 tools/store_archive.py remote-verify URL REF COMMIT REL --source SRC_DIR [--scratch DIR]

`remote-verify` (R-CL702-1 ruled option (1), addendum 1539: "its restore proven from a fresh clone
of the remote") clones REF from URL with the nightly's own drill (`backup.remote_drill`, CL-749:
COMMIT must be in the clone and reachable from its head, and `git fsck` re-hashes every object),
reads the archive at REL out of COMMIT as raw blobs (no checkout, no line-ending filter), and holds
every restored file to the manifest AND to SRC_DIR re-read. Exit 0 only when all of it holds.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.governance import store_archive as SA  # noqa: E402


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="verb", required=True)
    w = sub.add_parser("write")
    w.add_argument("src")
    w.add_argument("dest")
    w.add_argument("--source-rel", required=True)
    w.add_argument("--on", required=True)
    w.add_argument("--why", required=True)
    v = sub.add_parser("verify")
    v.add_argument("dest")
    v.add_argument("--source")
    r = sub.add_parser("remote-verify")
    r.add_argument("url")
    r.add_argument("ref")
    r.add_argument("commit")
    r.add_argument("rel")
    r.add_argument("--source", required=True)
    r.add_argument("--scratch")
    a = ap.parse_args(argv)
    try:
        if a.verb == "remote-verify":
            return _remote_verify(a)
        if a.verb == "write":
            frames, man = SA.archive(a.src, taken_on=a.on, source_rel=a.source_rel, why=a.why)
            SA.publish(a.dest, frames, man)
            man2, fr2 = SA.load(a.dest)
            why = SA.verify(man2, fr2, source=a.src)
        else:
            man2, fr2 = SA.load(a.dest)
            why = SA.verify(man2, fr2, source=a.source)
    except SA.Refused as e:
        print(f"REFUSED: {e}")
        return 2
    total = sum(m["bytes"] for m in man2["files"].values())
    frames_b = sum(len(x) for x in fr2.values())
    print(json.dumps({"verb": a.verb, "archive": a.dest, "holds": not why, "why": why,
                      "files": len(man2["files"]), "source_bytes": total, "frame_bytes": frames_b,
                      "against_source": a.verb == "write" or bool(getattr(a, "source", None))}, indent=1))
    return 0 if not why else 1


def _remote_verify(a) -> int:
    import subprocess
    import tempfile
    from adaptive_apex.governance import backup, git_env
    scratch = a.scratch or tempfile.mkdtemp(prefix="cl702_restore_")
    t = backup.Target(name="restore", path="", remote="", url=a.url, ref=a.ref)
    drill = backup.remote_drill(t, a.commit, scratch)
    out = {"verb": "remote-verify", "url": a.url, "ref": a.ref, "commit": a.commit, "rel": a.rel,
           "clone_ok": drill.ok, "clone_head": drill.head, "clone_problems": drill.problems,
           "clone_seconds": drill.seconds}
    why = list(drill.problems)
    if drill.ok:
        dst = os.path.join(scratch, t.name + ".git")
        env = git_env.scratch_env(dst)
        rel = a.rel.strip("/")

        def git(*args):
            return subprocess.run(["git", "-C", dst, *args], capture_output=True, env=env, timeout=600)

        ls = git("ls-tree", "--name-only", f"{a.commit}:{rel}")
        names = ls.stdout.decode("utf-8").split() if ls.returncode == 0 else []
        if not names:
            why.append(f"{rel} absent at {a.commit[:10]} in the restored clone")
        blobs = {}
        for n in names:
            b = git("cat-file", "blob", f"{a.commit}:{rel}/{n}")
            if b.returncode != 0:
                why.append(f"{rel}/{n}: blob unreadable in the restored clone")
            else:
                blobs[n] = b.stdout
        if names and not why:
            try:
                man, frames = SA.from_blobs(blobs)
                why += SA.verify(man, frames, source=a.source)
                out.update(files=len(man["files"]), source_bytes=sum(m["bytes"] for m in man["files"].values()),
                           frame_bytes=sum(len(x) for x in frames.values()),
                           sha256_src={k: v["sha256_src"] for k, v in sorted(man["files"].items())})
            except SA.Refused as e:
                why.append(str(e))
    out.update(holds=not why, why=why, against_source=a.source)
    print(json.dumps(out, indent=1))
    return 0 if not why else 1


if __name__ == "__main__":
    sys.exit(main())
