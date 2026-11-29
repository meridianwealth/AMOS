"""MC V-gate for the plan reader (charter B-036, CR-033).

    python scripts/mc_plan_ledger.py [--n 300] [--plant-unbounded]

Adversarial ledgers: seeded sequences of plan / supersede / revoke /
expired / malformed / out-of-bounds / unbounded / non-plan records, folded
by the REAL reader. Invariants (pre-registered in R-B036):
  1 the effective plan is the newest VALID, unrevoked, unexpired plan
  2 a revoke citing a plan always defeats it
  3 an out-of-bounds or UNBOUNDED (no expiry) plan is never effective and
    is reported under `refused`
  4 expiry uses the threaded now
  5 fold is deterministic
Plant --plant-unbounded: the reader stops requiring valid_until -> 3 RED.
PREDICTION: GREEN; RED on the plant naming invariant 3. Seed 20260919.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.reporting import plan_projection as pp   # noqa: E402

SEED = 20260919
NOW = pp._parse_iso("2026-09-19T12:00:00Z")


def gen(rng: random.Random, i: int):
    kind = rng.choices(["ok", "ok", "ok", "revoke", "expired", "malformed",
                        "oob", "unbounded", "other"],
                       [30, 30, 30, 12, 8, 6, 8, 6, 8])[0]
    base = {"id": f"inp-{i:04d}", "requester": "h", "purpose": "p",
            "object": "appetite/envelope", "ts": "2026-09-19T10:00:00Z",
            "rev": False, "sim": False}
    p = {"kind": "plan", "v": 1, "deposit_gbp_month": rng.choice([0, 800, 1200, 9999]),
         "appetite": rng.choice(["careful", "standard", "assertive"]),
         "use_frac": rng.choice([0.5, 0.75, 1.0]), "stop_dd": rng.choice([0.05, 0.08, 0.1]),
         "slots": rng.choice([2, 3, 4]), "valid_until": "2100-01-01T00:00:00Z",
         "basis": "mc"}
    if kind == "revoke":
        base["rev"] = True
        base["payload"] = json.dumps({"kind": "plan_revoke", "v": 1,
                                      "revokes": f"inp-{rng.randint(1, max(1, i)):04d}"})
    elif kind == "expired":
        p["valid_until"] = "2026-09-19T11:00:00Z"
        base["payload"] = json.dumps(p)
    elif kind == "malformed":
        base["payload"] = "Adjusted plan: £1200/mo"
    elif kind == "oob":
        # HARNESS DEFECT, first run (2026-09-19): one value drawn for any field
        # let deposit=0 or 1.5 through — both INSIDE the deposit's bounds — so
        # the label said refused while the reader (and the oracle) rightly
        # accepted. Out of bounds is per field.
        fld = rng.choice(["deposit_gbp_month", "use_frac", "stop_dd", "slots"])
        p[fld] = rng.choice({"deposit_gbp_month": [-1, 99_999],
                             "use_frac": [0, 1.5], "stop_dd": [0, 0.9],
                             "slots": [0, 99]}[fld])
        base["payload"] = json.dumps(p)
    elif kind == "unbounded":
        del p["valid_until"]
        base["payload"] = json.dumps(p)
    elif kind == "other":
        base["object"] = "preference"
        base["payload"] = "theme=dark"
    else:
        base["payload"] = json.dumps(p)
    return kind, base


def oracle(rows):
    """An independent, naive reading: walk oldest→newest with a dict."""
    plans, revoked = {}, set()
    for r in rows:
        if r.get("object") != "appetite/envelope":
            continue
        try:
            p = json.loads(r["payload"])
        except (json.JSONDecodeError, TypeError):
            continue
        if not isinstance(p, dict):
            continue
        if p.get("kind") == "plan_revoke":
            revoked.add(p.get("revokes"))
            continue
        if p.get("kind") != "plan":
            continue
        ok = (0 <= p.get("deposit_gbp_month", -1) <= 10_000
              and 0 < p.get("use_frac", 0) <= 1 and 0 < p.get("stop_dd", 0) <= 0.5
              and isinstance(p.get("slots"), int) and 1 <= p["slots"] <= 8
              and pp._parse_iso(p.get("valid_until")) is not None)
        if ok:
            plans[r["id"]] = pp._parse_iso(p["valid_until"])
    for rid in reversed(list(plans)):
        if rid in revoked or plans[rid] < NOW:
            continue
        return rid
    return None


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--plant-unbounded", action="store_true")
    a = ap.parse_args()
    if a.plant_unbounded:
        real = pp.validate

        def planted(record):
            r, w = real(record)
            if r is None and w and "valid_until" in w:
                # accept it anyway with a far expiry — the plant
                p = json.loads(record["payload"])
                p["valid_until"] = "2100-01-01T00:00:00Z"
                rec = dict(record, payload=json.dumps(p))
                return real(rec)
            return r, w
        pp.validate = planted
    rng = random.Random(SEED)
    fails = []
    kinds = {}
    for t in range(a.n):
        rows, ks = [], []
        for i in range(1, rng.randint(1, 14)):
            k, r = gen(rng, i)
            kinds[k] = kinds.get(k, 0) + 1
            ks.append((k, r["id"]))
            rows.append(r)
        f = pp.fold(rows, NOW)
        want = oracle(rows)
        got = f["plan"]["id"] if f["state"] == "signed" else None
        if got != want:
            fails.append(f"world {t}: I1 effective {got} != oracle {want}")
        if f["state"] == "signed" and f["plan"]["id"] in f["revoked_ids"]:
            fails.append(f"world {t}: I2 a revoked plan is effective")
        if f["state"] == "signed" and f["plan"]["expires"] < NOW:
            fails.append(f"world {t}: I4 an expired plan is effective")
        bad_ids = {rid for k, rid in ks if k in ("oob", "unbounded", "malformed")}
        if got in bad_ids:
            fails.append(f"world {t}: I3 a refused-class record ({got}) is effective")
        refused_ids = {r["id"] for r in f["refused"]}
        unb = [rid for k, rid in ks if k == "unbounded"][-5:]
        if any(rid not in refused_ids and rid in [x["id"] for x in rows[-5:]]
               for rid in unb):
            fails.append(f"world {t}: I3 an unbounded plan is not reported as refused")
        if pp.fold(list(rows), NOW) != f:
            fails.append(f"world {t}: I5 fold not deterministic")
    verdict = "GREEN" if not fails else "RED"
    for x in fails[:10]:
        print(x)
    print(f"MC-PLAN {verdict} — seed {SEED}, N={a.n} ledgers, kinds {kinds}, "
          f"{len(fails)} violation(s)" + (" [PLANT unbounded]" if a.plant_unbounded else ""))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
