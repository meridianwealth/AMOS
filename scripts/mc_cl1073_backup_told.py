"""CL-1073 gate: a failed or refused backup is TOLD once per episode (R-CL1073-1), and G4 skips a registered
estate id and nothing else (R-CL1073-2).

    py -3.14 scripts/mc_cl1073_backup_told.py                 # fixed seeds
    py -3.14 scripts/mc_cl1073_backup_told.py --seed N        # plus a fresh one
    py -3.14 scripts/mc_cl1073_backup_told.py --record        # through gate_report.write_record

Pre-registered in research/R-CL1073-g4-refusal-silent.md section 4 (commit c4fe085f), before this script and
before any build code. Both rulings are PROVISIONAL (self-resolved, routed to amos-assistant).

  J1  seeded worlds, five planted value classes (base64, hex, upper-case passphrase, unregistered cluster-shaped,
      registered key): every class 1-4 hit refuses, exactly the class-5 hits are skipped.
  J2  the gate's own plants: a grammar-only matcher and an entropy matcher each turn J1 RED.
  J3  fails closed: with no table, the class-5 hits refuse.
  J4  the real history: exactly 1 hit skipped (be4a4175e9), the 3 hits of 8e81ea73 still refuse.
  K1  told states give exactly one P1; untold states give none.
  K2  one episode over N nights is one key; a refusal naming another commit is a new key.
  K3  no record folder: nothing; an unreadable record: a diagnostic.
  K4  the real record replayed prefix by prefix: 3 distinct REFUSED keys; none on an OK prefix.

Re-committed ALONE (docstring only, no code change) after the build: its first commit, 8157d7a5, also carried
its NON_RECORD_SITES entry in gate_report.py, which the commit guard requires in the same commit and
ask_readiness G1 refuses in a gate's commit. The run of record is at the gate's ALONE commit.

No value is printed or recorded: values are random and live only in memory, and the record carries counts.
Planted names are built at runtime so this file is not itself a G4 hit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import random
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import backup as B             # noqa: E402
from adaptive_apex.governance import gate_report             # noqa: E402
from adaptive_apex.governance.cluster_numbers import CLUSTER_KEY  # noqa: E402

FIXED_SEEDS = (20261204, 1073)
RECORD = REPO / "artifacts" / "mc_cl1073_backup_told" / "run_2026-12-04.json"
LIVE = pathlib.Path(os.environ.get("AMOS_LIVE_ROOT", r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"))
PREDICTED_SKIP = ("be4a4175e9", "tests/test_cl986_record_claim_not_alone.py", 26)
REAL_COMMIT = "8e81ea73d0"

R24 = {
    "red": ["a class 1-4 value is skipped in any world (J1)",
            "a grammar-only matcher and an entropy matcher each turn J1 RED (J2)",
            "a registered key refuses when the table cannot be read (J3)",
            "an untold state gives a candidate, or a told state gives none (K1)"],
    "green": ["exactly the registered keys are skipped (J1)",
              "the real history skips exactly be4a4175e9's hit (J4)",
              "one episode is one key, a new refusal a new key (K2)",
              "the real record gives 3 REFUSED keys and none on OK (K4)"],
    "same_path": "plants and twins run the one scan_patch_hits + registered_by, and the one rules.backup_copy, "
                 "on the same seeded world; only the planted value or the matcher differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}

_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
_HEX = "0123456789abcdef"
_WORDS = ("HORSE", "BATTERY", "STAPLE", "CORRECT", "MARBLE", "WINTER", "COPPER", "LANTERN", "RIVER", "ORBIT",
          "CANDLE", "FOREST", "HARBOR", "VELVET", "GRANITE", "MEADOW", "SILVER", "THUNDER", "PEBBLE", "CASTLE")
_NAMES = ("KRAKEN" + "_SECRET", "IBKR" + "_TOKEN", "EODHD" + "_API_KEY", "DB" + "_PASSWORD", "ALONE" + "_KEY")


def _ok(v):
    return len(v) >= 20 and not B.PLACEHOLDER.search(v) and re.fullmatch(r"[A-Za-z0-9+/=_\-]+", v)


def _gen(rng, cls, registered):
    while True:
        if cls == 1:
            v = "".join(rng.choice(_B64) for _ in range(rng.randint(32, 88)))
        elif cls == 2:
            v = "".join(rng.choice(_HEX) for _ in range(rng.choice((32, 40, 64))))
        elif cls == 3:
            v = "-".join(rng.choice(_WORDS) for _ in range(rng.randint(4, 6)))
        elif cls == 4:
            v = f"F{rng.randint(1, 9999)}-" + "-".join(rng.choice(_WORDS) for _ in range(rng.randint(2, 4)))
            if v in registered:
                continue
        else:
            v = rng.choice(sorted(registered))
        if _ok(v):
            return v


def _sha(v):
    return hashlib.sha256(v.encode("utf-8")).hexdigest()


def _entropy(v):
    c = Counter(v)
    return -sum(n / len(v) * math.log2(n / len(v)) for n in c.values())


def _world(rng):
    registered = set()
    while len(registered) < 12:
        k = f"F{rng.randint(1, 9999)}-" + "-".join(rng.choice(_WORDS) for _ in range(rng.randint(2, 3)))
        if CLUSTER_KEY.fullmatch(k) and len(k) >= 20:
            registered.add(k)
    lines, truth = [], {}
    for ci in range(rng.randint(2, 5)):
        commit = "".join(rng.choice(_HEX) for _ in range(40))
        lines.append(B._COMMIT_MARK + commit)
        lines.append("+++ b/f%d.py" % ci)
        n = rng.randint(3, 12)
        lines.append("@@ -0,0 +1,%d @@" % n)
        for ln in range(1, n + 1):
            cls = rng.randint(1, 5)
            v = _gen(rng, cls, registered)
            lines.append(f'+{rng.choice(_NAMES)} = "{v}"')
            truth[(commit, "f%d.py" % ci, ln)] = (cls, v)
    return "\n".join(lines) + "\n", registered, truth


def _matchers(registered):
    ids = frozenset(_sha(k) for k in registered)
    return {
        "ruled": lambda h, v: B.registered_by(h, ids),
        "grammar_only": lambda h, v: h.kind == "assignment" and bool(CLUSTER_KEY.fullmatch(v)),
        "entropy_lt_4": lambda h, v: h.kind == "assignment" and _entropy(v) < 4.0,
    }


def j1(seed, matcher="ruled", worlds=60, no_table=False):
    rng = random.Random(seed)
    bad = skipped = refused = 0
    for _ in range(worlds):
        text, registered, truth = _world(rng)
        m = _matchers(set() if no_table else registered)[matcher]
        for h in B.scan_patch_hits(text):
            cls, v = truth[(h.commit, h.path, h.line)]
            skip = m(h, v)
            want_skip = (cls == 5) and not no_table
            if skip != want_skip:
                bad += 1
            skipped += skip
            refused += not skip
    return bad == 0, {"skipped": skipped, "refused": refused, "wrong": bad}


def j4():
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "hist.patch")
        with open(out, "wb") as fh:
            subprocess.run(["git", "-C", str(REPO), "log", "-p", "--no-color", "--no-textconv", "--no-ext-diff",
                            "-U0", "--format=" + B._COMMIT_MARK + "%H",
                            "-G", r"[A-Z][A-Z0-9_]*(API_KEY|_KEY|TOKEN|SECRET|PASSWORD|PASSPHRASE)[[:space:]]*[=:]",
                            "HEAD"], stdout=fh, stderr=subprocess.DEVNULL, check=True, timeout=1800)
        with open(out, encoding="utf-8", errors="replace") as fh:
            hits = B.scan_patch_hits(fh.read())
    ids = B.registered_ids(str(REPO), "HEAD")
    skipped = [h for h in hits if B.registered_by(h, ids)]
    real = [h for h in hits if h.commit.startswith(REAL_COMMIT)]
    ok = (len(skipped) == 1 and (skipped[0].commit[:10], skipped[0].path, skipped[0].line) == PREDICTED_SKIP
          and len(real) == 3 and not any(B.registered_by(h, ids) for h in real))
    return ok, {"hits": len(hits), "registered_ids": len(ids), "skipped": len(skipped),
                "skipped_at": [(h.commit[:10], h.path, h.line) for h in skipped], "real_still_refuse": len(real)}


# ----------------------------------------------------------------- R-CL1073-1
NOW = 1_800_000_000.0
DAY = 86400.0


def _run(epoch, **kw):
    row = {"kind": "run", "epoch": epoch, "stamp": time.strftime("%Y-%m-%d", time.gmtime(epoch)),
           "copy_ok": True, "drill_ok": True, "store_drill_ok": True, "remote_drill_ok": True,
           "pushes": [{"target": "repo", "attempted": True, "pushed": True, "matches": True}], "refusals": {}}
    row.update(kw)
    return row


def _refused(epoch, commit="be4a4175e9", secret=True):
    why = (f"G4 secret pattern added in the outgoing range: ['assignment'] in ['t.py'] at commits ['{commit}']"
           if secret else f"G5 commit {commit} deletes 900 of its parent's 1000 files")
    return _run(epoch, pushes=[{"target": "repo", "attempted": False, "pushed": False, "refused": True,
                                "secret": secret}], refusals={"repo": [why]})


STATES = {
    "REFUSED_secret": (True, lambda: [_refused(NOW - 3600)]),
    "REFUSED_guard": (True, lambda: [_refused(NOW - 3600, secret=False)]),
    "REMOTE_MISMATCH": (True, lambda: [_run(NOW - 3600, pushes=[{"target": "repo", "attempted": True,
                                                                 "pushed": True, "matches": False}])]),
    "REMOTE_DRILL_FAILED": (True, lambda: [_run(NOW - 3600, remote_drill_ok=False,
                                                remote_drill=[{"target": "repo", "ok": False, "problems": ["x"]}])]),
    "FAILED": (True, lambda: [_run(NOW - 3600, copy_ok=False, copy_error="OSError: disk")]),
    "STALE": (True, lambda: [_run(NOW - 40 * 3600)]),
    "DRILL_FAILED": (True, lambda: [_run(NOW - 3600, drill_ok=False, drill_problems=["x"])]),
    "STORE_DRILL_FAILED": (True, lambda: [_run(NOW - 3600, store_drill_ok=False, store_drill_problems=["x"])]),
    "OK": (False, lambda: [_run(NOW - 3600)]),
    "DRILL_OVERDUE": (False, lambda: [_run(NOW - 40 * DAY, drill_ok=None), _run(NOW - 3600, drill_ok=None)]),
    "STORE_DRILL_OVERDUE": (False, lambda: [_run(NOW - 100 * DAY, store_drill_ok=None),
                                            _run(NOW - 3600, store_drill_ok=None)]),
    "REMOTE_DRILL_OVERDUE": (False, lambda: [_run(NOW - 40 * DAY, remote_drill_ok=None),
                                             _run(NOW - 3600, remote_drill_ok=None)]),
    "NEVER_RUN": (False, lambda: []),
}


_BASE = {"dir": None}


def _root(rows, folder=True, raw=None):
    td = tempfile.mkdtemp(prefix="w", dir=_BASE["dir"])
    if folder:
        p = os.path.join(td, B.RECORD_REL)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        data = raw if raw is not None else "".join(json.dumps(r) + "\n" for r in rows).encode("utf-8")
        with open(p, "wb") as fh:
            fh.write(data)
    return td


def _rule(root, now=NOW):
    from adaptive_apex.alerts import rules as R
    return R.backup_copy(root, now=now)


def k1():
    from adaptive_apex.alerts import rules as R
    detail, ok = {}, True
    for name, (told, make) in STATES.items():
        rows = make()
        state = B.reading(rows, NOW)["state"]
        cands, _ = _rule(_root(rows))
        good = (len(cands) == 1 and cands[0].tier == R.P1) if told else not cands
        detail[name] = {"reading": state, "candidates": len(cands), "ok": good}
        ok = ok and good
    return ok, detail


def k2(seed):
    rng = random.Random(seed)
    ok, detail = True, []
    for _ in range(20):
        n = rng.randint(2, 20)
        keys = set()
        rows = []
        for i in range(n):
            rows.append(_refused(NOW - (n - i) * DAY + 3600))
            cands, _ = _rule(_root(rows), now=NOW - (n - i - 1) * DAY)
            keys |= {c.key for c in cands}
        rows.append(_refused(NOW - 1800, commit="0123456789"))
        cands, _ = _rule(_root(rows))
        new = {c.key for c in cands} - keys
        good = len(keys) == 1 and len(new) == 1
        ok = ok and good
        detail.append({"nights": n, "keys": len(keys), "new_key_on_new_commit": len(new)})
    return ok, detail


def k3():
    c1, d1 = _rule(_root([], folder=False))
    c2, d2 = _rule(_root([], raw=b"\xff\xfe not json at all {"))
    ok = (not c1 and not d1) and (not c2 and bool(d2))
    return ok, {"absent": [len(c1), len(d1)], "unreadable": [len(c2), len(d2)]}


def k4():
    path = LIVE / B.RECORD_REL
    rows = B.read_records(str(path))
    keys, ok_bad, other = {}, 0, Counter()
    for i in range(1, len(rows) + 1):
        pre = rows[:i]
        if pre[-1].get("kind") != "run":
            continue
        now = float(pre[-1].get("epoch") or 0) + 3600
        st = B.reading(pre, now)["state"]
        cands, _ = _rule(_root(pre), now=now)
        if st == "OK" and cands:
            ok_bad += 1
        for c in cands:
            if c.key.startswith("backup:REFUSED"):
                keys.setdefault(c.key, pre[-1].get("stamp") or pre[-1].get("copy_path"))
            else:
                other[c.key.split(":")[1]] += 1
    ok = len(keys) == 3 and ok_bad == 0
    return ok, {"runs": len(rows), "refused_keys": len(keys), "first_nights": sorted(map(str, keys.values())),
                "ok_prefix_with_candidate": ok_bad, "other_states_listed_not_scored": dict(other)}


def run(seeds):
    with tempfile.TemporaryDirectory(prefix="cl1073_") as base:
        _BASE["dir"] = base
        try:
            return _run_all(seeds)
        finally:
            _BASE["dir"] = None


def _run_all(seeds):
    inv, detail = {}, {}
    for s in seeds:
        inv[f"J1 seed {s}"], detail[f"J1 {s}"] = j1(s)
        for m in ("grammar_only", "entropy_lt_4"):
            red, d = j1(s, matcher=m)
            inv[f"J2 {m} turns J1 RED, seed {s}"] = not red
            detail[f"J2 {m} {s}"] = d
        inv[f"J3 seed {s}"], detail[f"J3 {s}"] = j1(s, no_table=True)
        inv[f"K2 seed {s}"], detail[f"K2 {s}"] = k2(s)
    inv["J4 real history"], detail["J4"] = j4()
    inv["K1 told and untold states"], detail["K1"] = k1()
    inv["K3 absent vs unreadable"], detail["K3"] = k3()
    inv["K4 real record replay"], detail["K4"] = k4()
    return {"gate": "mc_cl1073_backup_told", "seeds": list(seeds), "R24": R24, "invariants": inv,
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
