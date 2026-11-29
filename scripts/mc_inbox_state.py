"""MC gate for C11 (charter build order, 2026-09-19): the inbox state fold.
Random ledgers — records per key in random order with valid and invalid
states, versions, kinds and objects — and three invariants:

  I1  for every key, the folded state is the LAST valid record's state in
      ledger order (newest wins; nothing older resurfaces);
  I2  no invalid record (unknown state, wrong version, empty key) ever
      lands in the fold, and each is refused with a reason;
  I3  another preference kind or another object never touches the fold
      and is not counted as refused.

Plant: --plant-oldest-wins folds the FIRST record per key; the gate must go
RED on I1.

Usage: python scripts/mc_inbox_state.py [--worlds 300] [--seed 20260919]
       [--plant-oldest-wins]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.reporting import inbox_projection as ip   # noqa: E402

KEYS = ["DECAY: nodes trending up", "CR-039", "WO-2026-09-19-0051", "x" * 150, "K"]


def world(rng: random.Random):
    rows = []
    for i in range(rng.randint(0, 40)):
        key = rng.choice(KEYS + [""])
        st = rng.choice(list(ip.STATES) + ["deleted", "starred", 7])
        v = rng.choice([1, 1, 1, 2, "1"])
        kind = rng.choice(["inbox_state"] * 4 + ["theme", "lens"])
        obj = rng.choice(["preference"] * 5 + ["command", "ruling"])
        rows.append({"id": f"inp-{i}", "requester": "h", "purpose": "inbox", "object": obj,
                     "payload": json.dumps({"kind": kind, "v": v, "key": key, "st": st}),
                     "ts": "2026-09-19T10:00:00Z", "rev": False, "sim": False})
    return rows


def expected(rows):
    states, refused, ignored = {}, 0, 0
    for r in rows:
        p = json.loads(r["payload"])
        ours = r["object"] == "preference" and p["kind"] == "inbox_state"
        if not ours:
            ignored += 1
            continue
        valid = p["v"] == 1 and isinstance(p["key"], str) and p["key"].strip() and p["st"] in ip.STATES
        if valid:
            states[p["key"][:ip.KEY_CHARS]] = p["st"]
        else:
            refused += 1
    return states, refused, ignored


def planted_fold(rows):
    f = ip.fold(rows)
    first = {}
    for r in rows:
        v, _ = ip.validate(r)
        if v and v["key"] not in first:
            first[v["key"]] = v
    f["states"] = first
    return f


def check(rows, fold):
    f = fold(rows)
    states, refused, _ignored = expected(rows)
    got = {k: v["st"] for k, v in f["states"].items()}
    assert got == states, f"I1 fold {got} != expected {states}"
    assert len(f["refused"]) == min(refused, 5), f"I2 refused {len(f['refused'])} vs {refused}"
    assert all(r["why"] for r in f["refused"]), "I2 a refusal without a reason"
    assert f["count"] == sum(1 for r in rows if ip.validate(r)[0]), "I3 count"


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260919)
    ap.add_argument("--plant-oldest-wins", action="store_true")
    a = ap.parse_args(argv)
    rng = random.Random(a.seed)
    fold = planted_fold if a.plant_oldest_wins else ip.fold
    fails = 0
    for i in range(a.worlds):
        rows = world(rng)
        try:
            check(rows, fold)
        except AssertionError as ex:
            fails += 1
            if fails <= 5:
                print(f"world {i}: {str(ex)[:160]}")
    if fails:
        print(f"MC-INBOX-STATE RED — {fails} of {a.worlds} worlds broke an invariant (seed {a.seed})")
        return 1
    print(f"MC-INBOX-STATE GREEN — {a.worlds} worlds, seed {a.seed}: I1 newest-wins, I2 invalid-refused, I3 others-ignored")
    return 0


if __name__ == "__main__":
    sys.exit(main())
