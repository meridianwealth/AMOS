r"""MC gate for `G11 CP-ENV-DOTENV`: the credential is found, and never leaked.

    python scripts/mc_secret_env.py [--worlds 3000] [--seed 20260926]
    python scripts/mc_secret_env.py --plant-prefix-match
    python scripts/mc_secret_env.py --plant-file-wins
    python scripts/mc_secret_env.py --plant-leak-in-error

WHY AN MC GATE FOR A FILE READER
==================================
Because the defect this row closes was invisible for weeks, and the reader that
already existed has a second one of the same kind.
`data_vendors/market_data.py::_api_key` matches with
`startswith("EODHD_API_KEY")`, so a file containing `EODHD_API_KEY_BACKUP=...`
above the real key returns the BACKUP value. **A prefix match is not a key
match, and no hand-written test enumerates the shapes a `.env` file takes in
practice** — comments, blank lines, an `export ` prefix, single or double quotes,
`=` inside a base64 value, the same key twice, and a key that is a prefix of
another.

This generates those files, plants a sentinel value in each, and asserts the
value is resolved correctly AND never appears anywhere it could be logged.

INVARIANTS
============
  I1  the PROCESS ENVIRONMENT wins: a value already exported is returned and the
      file is not consulted for that key
  I2  EXACT key match only — `K_OLD`, `K_BACKUP` and `XK` never satisfy `K`
  I3  the value round-trips: quotes stripped, `=` inside a value preserved, and
      where a key appears twice the LATER line wins, as a shell would resolve it
  I4  **NO SENTINEL VALUE APPEARS IN ANY OUTPUT** — not in the `SecretAbsent`
      message, not in `present()`, not in `absent()`, not in a repr of either
  I5  an absent file is an empty mapping, not an exception

PLANTS — each must go RED
==========================
  --plant-prefix-match   resolve by `startswith`, which is the live defect in
                         `market_data._api_key`. Must break I2.
  --plant-file-wins      the file overrides an exported value, so a scheduled
                         run would silently disagree with a manual one.
  --plant-leak-in-error  the raise includes what it found in the file. This is
                         the one that matters: CLAUDE.md's standing rule is
                         *"Never log credentials."*
"""
from __future__ import annotations

import argparse
import os
import random
import string
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex import secret_env as se                      # noqa: E402

ALPHABET = string.ascii_letters + string.digits + "+/="


def sentinel(rng: random.Random) -> str:
    """A value distinctive enough that finding it in any output is a leak."""
    return "SENT" + "".join(rng.choice(ALPHABET) for _ in range(rng.randrange(20, 90)))


def world(rng: random.Random, tmp) -> dict:
    """A `.env` file of a realistic shape, and what it should resolve to."""
    key = "MC_" + "".join(rng.choice(string.ascii_uppercase) for _ in range(6))
    value = sentinel(rng)
    lines = []
    want = value

    # decoys that a prefix match would wrongly return
    decoys = []
    if rng.random() < 0.6:
        for suffix in rng.sample(["_OLD", "_BACKUP", "_2", "_TEST"],
                                 rng.randrange(1, 3)):
            d = sentinel(rng)
            decoys.append(d)
            lines.append(f"{key}{suffix}={d}")
    if rng.random() < 0.3:
        d = sentinel(rng)
        decoys.append(d)
        lines.append(f"X{key}={d}")          # key is a SUFFIX of this one

    if rng.random() < 0.4:
        lines.append(f"# {key} is set below, and this comment is not a row")
    if rng.random() < 0.3:
        lines.append("")

    quote = rng.choice(["", "", "'", '"'])
    prefix = rng.choice(["", "", "export "])
    lines.append(f"{prefix}{key}={quote}{value}{quote}")

    # the same key again: the later line must win
    later = None
    if rng.random() < 0.25:
        later = sentinel(rng)
        lines.append(f"{key}={later}")
        want = later

    rng.shuffle(decoys)
    path = tmp / f"env_{rng.randrange(10**9)}"
    text = "\n".join(lines) + ("\n" if rng.random() < 0.8 else "")
    path.write_text(text, encoding="utf-8")
    return {"path": path, "key": key, "want": want, "decoys": decoys,
            "all_values": decoys + [value] + ([later] if later else [])}


def run(worlds: int, seed: int, tmp) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    counted = {"decoyed": 0, "duplicated": 0, "quoted": 0, "env_win": 0}

    for n in range(worlds):
        w = world(rng, tmp)
        key, want, path = w["key"], w["want"], w["path"]
        counted["decoyed"] += bool(w["decoys"])

        # ---- I1: the process environment wins
        if n % 7 == 0:
            exported = sentinel(rng)
            os.environ[key] = exported
            try:
                got = se.get(key, path=path)
                if got != exported:
                    fails["I1"].append((key, "file beat the environment"))
                else:
                    counted["env_win"] += 1
            finally:
                os.environ.pop(key, None)
            continue

        # ---- I2 / I3
        got = se.get(key, path=path)
        if got != want:
            which = "a DECOY" if got in w["decoys"] else "wrong"
            fails["I2" if got in w["decoys"] else "I3"].append(
                (key, which, len(got or ""), len(want)))

        # ---- I4: nothing leaks
        probes = []
        try:
            se.require(key + "_DEFINITELY_ABSENT", path=path)
        except se.SecretAbsent as exc:
            probes.append(str(exc))
            probes.append(repr(exc))
        probes.append(repr(se.present([key], path=path)))
        probes.append(repr(se.absent([key + "_DEFINITELY_ABSENT"], path=path)))
        blob = " || ".join(probes)
        leaked = [v for v in w["all_values"] if v and v in blob]
        if leaked:
            fails["I4"].append((key, f"{len(leaked)} value(s) in output",
                                blob[:80]))

        # present() reports a LENGTH and it must be the right one
        rep = se.present([key], path=path)
        if rep.get(key) != len(want):
            fails["I3"].append((key, "present() length", rep.get(key), len(want)))

    # ---- I5: an absent file, once
    missing = tmp / "definitely_absent_env_file"
    if se.from_env_file(missing) != {}:
        fails["I5"].append(("absent file did not read as empty",))
    if se.get("ANYTHING", path=missing) is not None:
        fails["I5"].append(("absent file resolved something",))

    return {"fails": fails, "counted": counted, "worlds": worlds}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=20260926)
    ap.add_argument("--plant-prefix-match", action="store_true")
    ap.add_argument("--plant-file-wins", action="store_true")
    ap.add_argument("--plant-leak-in-error", action="store_true")
    a = ap.parse_args(argv)

    planted = []
    if a.plant_prefix_match:
        planted.append("prefix-match")

        def prefix_get(key, *, path=None):
            v = os.environ.get(key)
            if v:
                return v
            for k, val in se.from_env_file(path).items():
                if k.startswith(key):        # the live defect in market_data
                    return val or None
            return None
        se.get = prefix_get
    if a.plant_file_wins:
        planted.append("file-wins")

        def file_first(key, *, path=None):
            v = se.from_env_file(path).get(key)
            return v or os.environ.get(key) or None
        se.get = file_first
    if a.plant_leak_in_error:
        planted.append("leak-in-error")

        def leaky(key, *, path=None):
            v = se.get(key, path=path)
            if not v:
                raise se.SecretAbsent(
                    f"{key} absent; the file held {se.from_env_file(path)}")
            return v
        se.require = leaky

    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as td:
        r = run(a.worlds, a.seed, Path(td))

    fails = r["fails"]
    total = sum(len(v) for v in fails.values())
    c = r["counted"]
    print(f"MC secret env — {r['worlds']} worlds, seed {a.seed}")
    if planted:
        print(f"PLANTED: {', '.join(planted)}")
    print(f"  worlds with prefix decoys: {c['decoyed']}, "
          f"environment-wins checks: {c['env_win']}")
    for k in sorted(fails):
        n = len(fails[k])
        print(f"  {k}: {'PASS' if n == 0 else f'FAIL ({n})'}")
        for row in fails[k][:3]:
            print(f"        {row}")

    if planted and not total:
        print("\nRED (A PLANT DID NOT FIRE — this gate proves nothing)")
        return 1
    print(f"\n{'RED' if total else 'GREEN'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
