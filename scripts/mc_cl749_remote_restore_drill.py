"""CL-749 simulation: does the remote restore drill catch what `ls-remote` cannot,
without false alarms, on the SHIPPED path (`backup.remote_drill`)?

Each world is a synthetic bare remote and a local clone (a seeded number of
commits and files, some worlds repacked so the objects sit in a pack rather
than loose), pushed, then one FAULT applied to the remote:

    healthy        nothing
    moved_on       someone pushed further; the acknowledged head is an ancestor
    corrupt_loose  one loose object's bytes overwritten
    corrupt_pack   the remote repacked, then bytes inside the pack overwritten
    missing_obj    one loose object deleted (server-side loss / bad GC)
    rewound        the ref moved back past the acknowledged head
    deleted_ref    the branch deleted on the remote
    unreachable    the URL no longer answers (repository gone, access revoked)

Both proofs are scored on every world: the drill, and the proof the nightly
had before CL-749 (`ls-remote` names the acknowledged sha, or a descendant
the local repository knows).

R24 below names the plant, the healthy run and the seeds.

Run:  py -3.14 scripts/mc_cl749_remote_restore_drill.py            # fixed seeds
      py -3.14 scripts/mc_cl749_remote_restore_drill.py --seed 11  # a fresh seed
      py -3.14 scripts/mc_cl749_remote_restore_drill.py --plant-ls-remote
"""
from __future__ import annotations

import argparse
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from adaptive_apex.governance import backup as B  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402

R24 = {
    "red": [
        "--plant-ls-remote: the proof the nightly had before CL-749 (the remote's "
        "ref names the acknowledged sha). It passes corrupt_loose, corrupt_pack "
        "and missing_obj, so I2 goes RED.",
    ],
    "healthy": "healthy and moved_on worlds: the drill passes every one (I1).",
    "invariants": {
        "I1": "no false alarm: the drill passes every healthy and moved_on world",
        "I2": "every fault world (corrupt_loose, corrupt_pack, missing_obj, rewound, "
              "deleted_ref, unreachable) fails the drill",
        "I3": "the finding the build rests on: the ls-remote proof passes at least "
              "one object-level fault world, i.e. the drill catches what it cannot",
    },
    "seeds": {"fixed": [1, 2, 3]},
}
FAULTS = ("healthy", "moved_on", "corrupt_loose", "corrupt_pack", "missing_obj", "rewound",
          "deleted_ref", "unreachable")
GOOD = ("healthy", "moved_on")
RUN_ON = "2026-11-17"


def _g(repo, *a, check=True):
    env = git_env.scratch_env(repo, GIT_AUTHOR_NAME="s", GIT_AUTHOR_EMAIL="s@s",
                              GIT_COMMITTER_NAME="s", GIT_COMMITTER_EMAIL="s@s")
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env)
    if check and r.returncode != 0:
        raise RuntimeError(r.stderr)
    return r.stdout


def world(rng, d: Path, fault: str):
    remote, local = d / "remote.git", d / "local"
    env = git_env.scratch_env(d)
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], env=env, check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(local)], env=env, check=True)
    _g(local, "config", "core.autocrlf", "false")
    url = str(remote).replace("\\", "/")
    _g(local, "remote", "add", "origin", url)
    for c in range(rng.randint(2, 5)):
        for i in range(rng.randint(3, 15)):
            (local / f"f{c}_{i}.txt").write_text(f"{rng.random()}\n" * rng.randint(1, 50))
        _g(local, "add", "-A")
        _g(local, "commit", "-q", "-m", f"c{c}")
        _g(local, "push", "-q", "origin", "main:main")
    head = _g(local, "rev-parse", "main").strip()
    t = B.Target("w", str(local), "origin", url, "refs/heads/main")
    if fault == "moved_on" or fault == "rewound":
        (local / "later.txt").write_text("later\n")
        _g(local, "add", "-A")
        _g(local, "commit", "-q", "-m", "later")
        _g(local, "push", "-q", "origin", "main:main")
        if fault == "rewound":
            newer = _g(local, "rev-parse", "main").strip()
            _g(remote, "update-ref", "refs/heads/main", head)
            head = newer
    elif fault in ("corrupt_loose", "missing_obj"):
        loose = sorted(p for p in (remote / "objects").glob("??/*") if p.is_file())
        victim = rng.choice(loose)
        victim.chmod(0o644)
        if fault == "missing_obj":
            victim.unlink()
        else:
            victim.write_bytes(b"\x78\x01" + bytes(rng.randrange(256) for _ in range(24)))
    elif fault == "corrupt_pack":
        _g(remote, "repack", "-adq")
        pack = next((remote / "objects" / "pack").glob("*.pack"))
        pack.chmod(0o644)
        b = bytearray(pack.read_bytes())
        at = rng.randrange(32, len(b) - 32)
        for k in range(8):
            b[at + k] ^= 0xFF
        pack.write_bytes(bytes(b))
    elif fault == "deleted_ref":
        _g(remote, "update-ref", "-d", "refs/heads/main")
    elif fault == "unreachable":
        remote.rename(d / "gone.git")       # git's objects are read-only on Windows; rename, not delete
    return t, head, local


def ls_remote_proof(t, head, local) -> bool:
    """Before CL-749: the remote's ref names the acknowledged sha (or one the
    local repository knows descends from it)."""
    sha, err = B.remote_head(t.path, t.remote, t.ref)
    if err or not sha:
        return False
    if sha == head:
        return True
    r = subprocess.run(["git", "-C", str(local), "merge-base", "--is-ancestor", head, sha],
                       capture_output=True, env=git_env.scratch_env(local))
    return r.returncode == 0


def run(seed: int, plant: bool):
    rng = random.Random(seed)
    out = []
    for fault in FAULTS:
        d = Path(tempfile.mkdtemp(prefix="m749_"))
        try:
            t, head, local = world(rng, d, fault)
            ls = ls_remote_proof(t, head, local)
            drill = ls if plant else B.remote_drill(t, head, str(d / "scratch")).ok
            out.append((fault, drill, ls))
        finally:
            shutil.rmtree(d, ignore_errors=True)
    return out


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--seed", type=int, action="append")
    a.add_argument("--plant-ls-remote", action="store_true")
    a = a.parse_args(argv)
    fails, ls_missed = [], 0
    for seed in a.seed or R24["seeds"]["fixed"]:
        for fault, drill, ls in run(seed, a.plant_ls_remote):
            print(f"seed {seed} {fault:14s} drill {'PASS' if drill else 'FAIL'}  ls-remote {'PASS' if ls else 'FAIL'}")
            if fault in GOOD and not drill:
                fails.append(f"I1 seed {seed} {fault}: false alarm")
            if fault not in GOOD and drill:
                fails.append(f"I2 seed {seed} {fault}: passed")
            if fault in ("corrupt_loose", "corrupt_pack", "missing_obj") and ls:
                ls_missed += 1
    if not ls_missed:
        fails.append("I3: the ls-remote proof caught every object-level fault; the drill adds nothing measured")
    print(f"ls-remote passed {ls_missed} object-level fault world(s)")
    print("RED: " + "; ".join(fails) if fails else "GREEN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
