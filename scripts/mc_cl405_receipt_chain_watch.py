r"""F116 / CL-405 — who is told when the receipt chain would refuse its next
append. Gated on simulated worlds that drive the REAL
`adaptive_apex/reporting/receipts.py` and the REAL alert rule
`adaptive_apex/alerts/rules.py` `receipt_chain`. Research record and gate.

    py -3.14 scripts/mc_cl405_receipt_chain_watch.py                  # the gate, fixed seeds
    py -3.14 scripts/mc_cl405_receipt_chain_watch.py --seed 20261028  # plus one fresh seed
    py -3.14 scripts/mc_cl405_receipt_chain_watch.py --plant-verify-only
    py -3.14 scripts/mc_cl405_receipt_chain_watch.py --record         # the dated record

The arms, worlds, invariants I1-I6, decision rule and plants were fixed BEFORE
any code in `artifacts/mc_cl405_receipt_chain_watch/preregistration.md`; read
it, not this docstring.

  ORACLE  the real `receipts.append` on a BYTE COPY of the world: refused iff it raises
  D0      the row's remedy: `verify` posture not EMPTY or VALID
  D2      the existing readers composed: D0, or `anchor_posture` BEHIND or DIVERGED
  D1      the proposal: `append_readiness` not ready

Writes only inside its own tempfile.mkdtemp folders (removed after), and its
record only with --record, through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.reporting import receipts  # noqa: E402
from adaptive_apex.alerts import rules  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl405_receipt_chain_watch"
FIXED_SEEDS = (20261028, 405, 7)
N_WORLDS = 1000                  # pre-registered
MAX_ROWS = 30                    # pre-registered: a healthy chain of 0-30 rows
HAZARDS = ("none", "tamper-middle", "tamper-last", "torn-tail", "torn-tail-no-mirror",
           "torn-tail-mirror-behind", "rewind", "rewind-no-mirror-snapshot-short",
           "rewind-no-mirror-no-snapshot", "diverge", "mirror-corrupt-chain-behind",
           "mirror-ahead", "mirror-partial-tail", "chain-deleted", "invalid-utf8-byte",
           "crlf-chain")
PLANTS = ("verify-only", "no-heal-credit", "writes", "unstable-key", "swallow")

R24 = {
    "red": ["--plant-verify-only: readiness ignores the anchor, the row's own predicate (I1)",
            "--plant-no-heal-credit: readiness refuses any chain that does not verify (I1)",
            "--plant-writes: readiness runs the real _sync_anchor first (I2)",
            "--plant-unstable-key: the rule's key carries the poll count (I4)",
            "--plant-swallow: the rule returns nothing when the reader raises (I5)"],
    "green": ["I1-I5 as built: 3 fixed seeds x 1,000 worlds, every world"],
    "same_path": "the real receipts.append_readiness and rules.receipt_chain on the same drawn "
                 "worlds, the oracle the real receipts.append on a byte copy; each plant swaps "
                 "exactly one function",
    "seeds": {"fixed": [20261028, 405, 7], "fresh": "--seed, the run day"},
}

_ORIG_READY = receipts.append_readiness
_ORIG_RULE = rules.receipt_chain


# ------------------------------------------------------------ the plants
def _plant_verify_only(path, *, timeout=30.0):
    st = receipts.verify(path)
    ok = st["posture"] in (receipts.EMPTY, receipts.VALID)
    return {"ready": ok, "cause": None if ok else st["posture"], "reason": st["reason"],
            "rows": st["rows"], "bad_seq": st["bad_seq"], "anchor": "UNREAD",
            "heal_pending": False,
            "chain_sha256": hashlib.sha256(receipts._bytes(path) or b"").hexdigest()}


def _plant_no_heal_credit(path, *, timeout=30.0):
    r = _ORIG_READY(path, timeout=timeout)
    try:
        st = receipts.verify(path)["posture"]
    except UnicodeDecodeError:
        st = receipts.UNDECODABLE
    if r["ready"] and st not in (receipts.EMPTY, receipts.VALID):
        r = {**r, "ready": False, "cause": st}
    return r


def _plant_writes(path, *, timeout=30.0):
    try:
        with receipts.pair_lock(path):
            receipts._sync_anchor(path, t="plant")
    except (ValueError, OSError):
        pass
    return _ORIG_READY(path, timeout=timeout)


_POLLS = {"n": 0}


def _plant_unstable_key(root, *, reader=None):
    c, d = _ORIG_RULE(root, reader=reader)
    _POLLS["n"] += 1
    return [rules.Candidate(x.tier, f"{x.key}:{_POLLS['n']}", x.source_id, x.title, x.lines,
                            x.source, x.component_no) for x in c], d


def _plant_swallow(root, *, reader=None):
    c, d = _ORIG_RULE(root, reader=reader)
    return ([], []) if d else (c, d)


@contextmanager
def _arm(anchor, snapshot, plant=None):
    saved = (receipts.HEAL_POLICY, receipts.anchor_dir, receipts._snapshot_rows,
             receipts.append_readiness, rules.receipt_chain)
    receipts.HEAL_POLICY = "heal"
    receipts.anchor_dir = lambda p: anchor
    receipts._snapshot_rows = lambda p: snapshot
    receipts.append_readiness = {"verify-only": _plant_verify_only,
                                 "no-heal-credit": _plant_no_heal_credit,
                                 "writes": _plant_writes}.get(plant, _ORIG_READY)
    rules.receipt_chain = {"unstable-key": _plant_unstable_key,
                           "swallow": _plant_swallow}.get(plant, _ORIG_RULE)
    try:
        yield
    finally:
        (receipts.HEAL_POLICY, receipts.anchor_dir, receipts._snapshot_rows,
         receipts.append_readiness, rules.receipt_chain) = saved


# ------------------------------------------------------------ one world
def _rows_of(b):
    return [ln for ln in b.split(b"\n") if ln]


def _join(rows):
    return b"".join(r + b"\n" for r in rows)


def _tamper(row: bytes) -> bytes:
    r = json.loads(row)
    r["event"] = {**(r.get("event") or {}), "tampered": True}
    return json.dumps(r, sort_keys=True).encode("utf-8")


def _build(rng, root, anchor):
    """A healthy chain of 0-30 rows written by the REAL append (policy heal):
    the mirror is the module's own."""
    chain = receipts.chain_path(root)
    with _arm(anchor, None):
        for i in range(rng.randint(0, MAX_ROWS)):
            receipts.append(chain, t=f"d{i}", kind=rng.choice(("fill", "lesson", "drill", "run")),
                            event={"id": f"E{i}", "x": rng.random()})
    return chain


def _apply(hz, rng, root, anchor):
    """Apply one hazard to the bytes; returns the world's evidence-snapshot row count."""
    chain = receipts.chain_path(root)
    mpath = os.path.join(anchor, receipts.MIRROR)
    disk = receipts._bytes(chain) or b""
    rows = _rows_of(disk)
    n = len(rows)
    snapshot = None

    # the world's stores are written through the module's own whole-file
    # writer, inside the world's mkdtemp root (no census write site here)
    def put(b):
        receipts._write_whole(chain, b)

    def put_mirror(b):
        if b is None:
            if os.path.exists(mpath):
                os.remove(mpath)
        else:
            receipts._write_whole(mpath, b)

    def torn(rs):
        if not rs:
            return b"{\"seq\": 0"
        last = rs[-1] + b"\n"
        cut = rng.randint(1, len(last) - 1)
        return _join(rs[:-1]) + last[:cut]

    k = rng.randint(0, max(0, n - 1))
    if hz == "tamper-middle" and n:
        i = rng.randint(0, max(0, n - 2))
        put(_join(rows[:i] + [_tamper(rows[i])] + rows[i + 1:]))
    elif hz == "tamper-last" and n:
        put(_join(rows[:-1] + [_tamper(rows[-1])]))
    elif hz == "torn-tail":
        put(torn(rows))
    elif hz == "torn-tail-no-mirror":
        put(torn(rows)); put_mirror(None)
    elif hz == "torn-tail-mirror-behind":
        put(torn(rows)); put_mirror(_join(rows[:-1]) if n else None)
    elif hz == "rewind":
        put(_join(rows[:k]))
    elif hz == "rewind-no-mirror-snapshot-short":
        put(_join(rows[:k])); put_mirror(None); snapshot = n
    elif hz == "rewind-no-mirror-no-snapshot":
        put(_join(rows[:k])); put_mirror(None)
    elif hz == "diverge":
        put(_join(rows[:k]))
        saved = receipts.HEAL_POLICY
        receipts.HEAL_POLICY = "off"
        try:
            receipts._append_locked(chain, t="dX", kind="run", event={"run_id": "FOREIGN"})
        finally:
            receipts.HEAL_POLICY = saved
    elif hz == "mirror-corrupt-chain-behind" and n:
        put(_join(rows[:k]))
        put_mirror(_join(rows[:k] + [_tamper(rows[k])] + rows[k + 1:]))
    elif hz == "mirror-ahead" and n:
        put(_join(rows[:-1]))                        # the chain's write died after the mirror's
    elif hz == "mirror-partial-tail":
        put_mirror(disk + b"{\"seq\": " + str(n).encode())
    elif hz == "chain-deleted":
        if os.path.exists(chain):
            os.remove(chain)
    elif hz == "invalid-utf8-byte" and n:
        i = rng.randint(0, n - 1)
        r = rows[i]
        j = r.index(b'"t": "') + 6
        put(_join(rows[:i] + [r[:j] + b"\xff" + r[j:]] + rows[i + 1:]))
        if rng.random() < 0.5:
            put_mirror(None)
    elif hz == "crlf-chain" and n:
        put(disk.replace(b"\n", b"\r\n"))
        if rng.random() < 0.5:
            put_mirror(None)
    return snapshot


def _state(root, anchor):
    """Every byte the readers could touch, for I2."""
    out = {}
    for base in (root, anchor):
        for dp, _dn, fns in os.walk(base):
            for fn in fns:
                p = os.path.join(dp, fn)
                with open(p, "rb") as fh:
                    out[os.path.relpath(p, base) + ("@a" if base == anchor else "")] = fh.read()
    return out


def _oracle(root, anchor, snapshot):
    """The real append on a byte copy: refused iff it raises."""
    croot = tempfile.mkdtemp(prefix="cl405o_")
    canchor = os.path.join(croot, "_anchor")
    try:
        # the two files the append reads, byte for byte (no census write site)
        for src, dst in ((receipts.chain_path(root), receipts.chain_path(croot)),
                         (os.path.join(anchor, receipts.MIRROR), os.path.join(canchor, receipts.MIRROR))):
            data = receipts._bytes(src)
            if data is not None:
                receipts._write_whole(dst, data)
        with _arm(canchor, snapshot):
            try:
                receipts.append(receipts.chain_path(croot), t="probe", kind="probe",
                                event={"probe": 1})
                return False, None
            except Exception as exc:                 # noqa: BLE001 — any raise is a refusal
                return True, type(exc).__name__
    finally:
        shutil.rmtree(croot, ignore_errors=True)


def run_world(seed, w, plant=None):
    rng = random.Random(f"{seed}:{w}")
    hz = HAZARDS[rng.randrange(len(HAZARDS))]
    root = tempfile.mkdtemp(prefix="cl405_")
    anchor = os.path.join(root, "_anchor")
    try:
        _build(rng, root, anchor)
        snapshot = _apply(hz, rng, root, anchor)
        chain = receipts.chain_path(root)
        if rng.random() < 0.05 and hz in ("none",):       # a world with no chain folder at all
            shutil.rmtree(os.path.join(root, "data"), ignore_errors=True)
            shutil.rmtree(anchor, ignore_errors=True)
        before = _state(root, anchor)
        had_dir = os.path.isdir(os.path.dirname(chain))
        with _arm(anchor, snapshot, plant):
            # amendment 1: the I2 window spans the proposal's readers ONLY — the
            # first form spanned the D2 arm too, and `anchor_posture` (an
            # existing reader, not the build) creates the chain's lock file
            try:
                rd = receipts.append_readiness(chain)
            except UnicodeDecodeError:                   # only a planted reader raises here
                rd = {"ready": True, "cause": None, "chain_sha256": None}
            d1 = not rd["ready"]
            c1, _ = rules.receipt_chain(root)
            c2, _ = rules.receipt_chain(root)
            _cr, diag = rules.receipt_chain(root, reader=_raising)
            after = _state(root, anchor)
            created = (not had_dir) and os.path.isdir(os.path.dirname(chain))
            try:
                d0 = receipts.verify(chain)["posture"] not in (receipts.EMPTY, receipts.VALID)
            except UnicodeDecodeError:
                d0 = False                               # the row's rule would raise: a diagnostic, no page
            try:
                d2 = d0 or receipts.anchor_posture(chain)["posture"] in (receipts.BEHIND, receipts.DIVERGED)
            except UnicodeDecodeError:
                d2 = d0
        refused, why = _oracle(root, anchor, snapshot)
        return {"hz": hz, "oracle": refused, "why": why, "d0": d0, "d2": d2, "d1": d1,
                "cause": rd.get("cause"), "fp": (rd.get("chain_sha256") or "")[:12],
                "i2": before == after and not created,
                "i3": (bool(c1) == d1) and all(c.tier == rules.P1 for c in c1),
                "key1": c1[0].key if c1 else None, "key2": c2[0].key if c2 else None,
                "i5": bool(diag)}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _raising(path, **_kw):
    raise OSError("simulated: the chain cannot be read")


# ------------------------------------------------------------ the verdict
def run(seeds, plant=None, n_worlds=N_WORLDS):
    res = {"seeds": list(seeds), "n_worlds": n_worlds, "plant": plant, "per_seed": {}}
    ok = {k: True for k in ("I1", "I2", "I3", "I4", "I5")}
    for seed in seeds:
        rows = [run_world(seed, w, plant) for w in range(n_worlds)]
        per = {"by_hazard": {}}
        for h in HAZARDS:
            rs = [r for r in rows if r["hz"] == h]
            per["by_hazard"][h] = {
                "worlds": len(rs), "oracle_refused": sum(r["oracle"] for r in rs),
                "D0_missed": sum(r["oracle"] and not r["d0"] for r in rs),
                "D0_false": sum(r["d0"] and not r["oracle"] for r in rs),
                "D2_missed": sum(r["oracle"] and not r["d2"] for r in rs),
                "D2_false": sum(r["d2"] and not r["oracle"] for r in rs),
                "D1_missed": sum(r["oracle"] and not r["d1"] for r in rs),
                "D1_false": sum(r["d1"] and not r["oracle"] for r in rs)}
        dis = {a: sum(r[a] != r["oracle"] for r in rows) for a in ("d0", "d1", "d2")}
        per["disagreements"] = dis
        per["oracle_refused"] = sum(r["oracle"] for r in rows)
        i1 = dis["d1"] == 0
        i2 = all(r["i2"] for r in rows)
        i3 = all(r["i3"] for r in rows)
        refusing = [r for r in rows if r["key1"]]
        stable = all(r["key1"] == r["key2"] for r in refusing)
        by_cond, by_key = {}, {}
        for r in refusing:
            by_cond.setdefault((r["cause"], r["fp"]), set()).add(r["key1"])
            by_key.setdefault(r["key1"], set()).add((r["cause"], r["fp"]))
        distinct = all(len(v) == 1 for v in by_cond.values()) and all(len(v) == 1 for v in by_key.values())
        i4 = stable and distinct
        i5 = all(r["i5"] for r in rows)
        per.update(I1=i1, I2=i2, I3=i3, I4=i4, I5=i5, refusing_worlds=len(refusing),
                   distinct_conditions=len(by_cond))
        for k, v in (("I1", i1), ("I2", i2), ("I3", i3), ("I4", i4), ("I5", i5)):
            ok[k] = ok[k] and v
        res["per_seed"][str(seed)] = per
    res["invariants"] = ok
    # the decision rule, fixed in the pre-registration
    simpler = {a: all(res["per_seed"][str(s)]["disagreements"][a] == 0 for s in seeds)
               for a in ("d0", "d2")}
    res["decision"] = {"simpler_arm_exact": simpler,
                       "adopt_D1": all(ok.values()) and not any(simpler.values())}
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=N_WORLDS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant, args.worlds)
    print(json.dumps(res, indent=1, default=str))
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values()) and res["decision"]["adopt_D1"]
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; adopt D1 {res['decision']['adopt_D1']}; {len(seeds)} seeds x {args.worlds} worlds)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    target = {"verify-only": "I1", "no-heal-credit": "I1", "writes": "I2",
              "unstable-key": "I4", "swallow": "I5"}[plant]
    fired = not inv[target]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {target} "
          f"({len(seeds)} seeds x {args.worlds} worlds ran)")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
