"""CL-727 gate: G4's acknowledged-findings list skips EXACTLY the listed findings and nothing else.

    py -3.14 scripts/mc_cl727_g4_acknowledged.py                 # fixed seeds
    py -3.14 scripts/mc_cl727_g4_acknowledged.py --seed 739936   # plus a fresh one
    py -3.14 scripts/mc_cl727_g4_acknowledged.py --record        # through gate_report.write_record

RULED by Hussain, "1", ledger note e0247061 (F104 / CL-727). The policy moved: before this, every G4 hit
refused. Now a hit whose exact (commit, path, line, kind, value sha256) is listed with a dated ruling is
skipped. What must NOT move is recall on everything else.

  I1  seeded synthetic patches (hunks, removed lines and several commits interleaved): each planted hit is
      located at its exact commit, path and line.
  I2  the same worlds, with a random subset acknowledged: every unlisted hit still refuses (recall 1.0),
      exactly the listed ones are skipped, and the listed TEXT re-planted in another commit or on another
      line still refuses.
  I3  the real branch history, whole: hits with the list equal hits without it, minus exactly the two
      ruled entries.
  I4  the gate's own plants. Two weaker matchers (by path and kind only; by value hash only) are run
      through I2, and each must turn I2 RED. A gate they pass could not tell the ruled matcher from a
      loose one.

No value is printed or recorded: the worlds' values are random and live only in memory, and the record
carries counts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import backup as B             # noqa: E402
from adaptive_apex.governance import gate_report             # noqa: E402

FIXED_SEEDS = (20261116, 727)
RECORD = REPO / "artifacts" / "mc_cl727_g4_acknowledged" / "run_2026-11-16.json"
BRANCH = "refs/heads/m14/kc4-spa-and-library-backtesting"

R24 = {
    "red": ["an unlisted hit refuses in every world (I2)",
            "the listed text in another commit or on another line refuses (I2)",
            "a matcher by path and kind only, and one by value hash only, each turn I2 RED (I4)"],
    "green": ["each planted hit is located at its exact commit, path and line (I1)",
              "exactly the listed hits are skipped (I2)",
              "the real history loses exactly the two ruled entries and nothing else (I3)"],
    "same_path": "plants and twins run the one scan_patch_hits and acknowledged_by on the same seeded world; "
                 "only the planted line or the matcher differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}

_ALNUM = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789"
_NAMES = ("KRAKEN_SECRET", "IBKR_TOKEN", "EODHD_API_KEY", "DB_PASSWORD", "SIGNING_KEY")


def _value(rng):
    while True:
        v = "".join(rng.choice(_ALNUM) for _ in range(rng.randint(22, 40)))
        if not B.PLACEHOLDER.search(v):
            return v


def _world(rng, commits=12):
    """Synthetic `git log -p -U0` text and the truth: [(commit, path, line, kind, sha)]."""
    out, truth, values = [], [], []
    for _ in range(commits):
        c = "%040x" % rng.getrandbits(160)
        out.append(B._COMMIT_MARK + c)
        for _f in range(rng.randint(1, 3)):
            path = f"pkg/m{rng.randint(0, 999)}.py"
            out.append(f"diff --git a/{path} b/{path}")
            out.append(f"--- a/{path}")
            out.append(f"+++ b/{path}")
            start = rng.randint(1, 400)
            for _h in range(rng.randint(1, 3)):
                n_add = rng.randint(1, 6)
                out.append(f"@@ -{start},{rng.randint(0, 3)} +{start},{n_add} @@")
                for _r in range(rng.randint(0, 2)):
                    out.append("-removed line")
                for k in range(n_add):
                    if rng.random() < 0.3:
                        v = _value(rng)
                        out.append(f"+{rng.choice(_NAMES)} = \"{v}\"")
                        truth.append((c, path, start + k, "assignment", hashlib.sha256(v.encode()).hexdigest()))
                        values.append((c, path, start + k, v))
                    else:
                        out.append(f"+x_{k} = {rng.randint(0, 9)}")
                start += n_add + rng.randint(5, 40)
    return "\n".join(out) + "\n", truth, values


def _ack(h):
    return B.Acknowledged(h[0], h[1], h[2], h[3], h[4], "2026-11-16", "CL-727 gate", "synthetic")


def _loose_path_kind(hit, entries):
    return next((a for a in entries if (a.path, a.kind) == (hit.path, hit.kind)), None)


def _loose_value(hit, entries):
    return next((a for a in entries if a.value_sha256 == hit.value_sha256), None)


def i2(seed, matcher=B.acknowledged_by, worlds=60):
    rng = random.Random(seed)
    ok = True
    counts = {"hits": 0, "listed": 0, "unlisted_refused": 0, "replants_refused": 0, "replants": 0}
    for _ in range(worlds):
        text, truth, values = _world(rng)
        if not truth:
            continue
        listed = rng.sample(truth, max(1, len(truth) // 3))
        entries = tuple(_ack(h) for h in listed)
        hits = B.scan_patch_hits(text)
        counts["hits"] += len(hits)
        skipped = {tuple(h) for h in hits if matcher(h, entries)}
        ok &= skipped == {tuple(h) for h in listed}
        counts["listed"] += len(skipped)
        counts["unlisted_refused"] += sum(1 for h in hits if not matcher(h, entries))
        # re-plant each listed value in a fresh commit, same path, another line
        for (c, path, line, v) in values:
            if (c, path, line) not in {(h[0], h[1], h[2]) for h in listed}:
                continue
            c2 = "%040x" % rng.getrandbits(160)
            patch = (f"{B._COMMIT_MARK}{c2}\n+++ b/{path}\n@@ -1,0 +{line + 7},1 @@\n"
                     f"+{_NAMES[0]} = \"{v}\"\n")
            counts["replants"] += 1
            (h2,) = B.scan_patch_hits(patch)
            refused = matcher(h2, entries) is None
            counts["replants_refused"] += refused
            ok &= refused
    return ok, counts


def i1(seed, worlds=60):
    rng = random.Random(seed)
    ok, n = True, 0
    for _ in range(worlds):
        text, truth, _v = _world(rng)
        got = [tuple(h) for h in B.scan_patch_hits(text)]
        n += len(truth)
        ok &= got == truth
    return ok, n


def i3():
    all_hits = B.scan_range(str(REPO), [BRANCH])
    kept = [h for h in all_hits if B.acknowledged_by(h, B.ACKNOWLEDGED) is None]
    dropped = sorted((h.commit[:10], h.path, h.line) for h in all_hits if h not in kept)
    want = sorted((a.commit[:10], a.path, a.line) for a in B.ACKNOWLEDGED)
    return dropped == want, {"history_hits": len(all_hits), "after_list": len(kept), "dropped": dropped}


def run(seeds):
    inv, detail = {}, {}
    for s in seeds:
        inv[f"I1 seed {s}"], detail[f"I1 {s}"] = i1(s)
        inv[f"I2 seed {s}"], detail[f"I2 {s}"] = i2(s)
        for name, m in (("path_kind", _loose_path_kind), ("value_only", _loose_value)):
            red, c = i2(s, m)
            inv[f"I4 {name} turns I2 RED, seed {s}"] = not red
            detail[f"I4 {name} {s}"] = c
    inv["I3 real history"], detail["I3"] = i3()
    return {"gate": "mc_cl727_g4_acknowledged", "seeds": list(seeds), "R24": R24, "invariants": inv,
            "detail": detail,
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []))
    text = json.dumps(res, indent=1, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
