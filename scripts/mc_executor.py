"""MC V-gate for the ops executor (MX-04, charter build order C1).

    python scripts/mc_executor.py [--n 200] [--plant-trust] [--plant-witness]

A distribution exists here — not of market outcomes, of EVENT SEQUENCES:
the executor is a state machine fed by an adversarial ledger (expired,
duplicate-nonce, [SIM], unknown, malformed envelopes; torn tails) and
adversarial runners (nonzero exit, exit-0-without-artefact, timeout), on
a chain that may be tampered, after an executor that may have died
mid-run. Every seeded world runs the REAL executor with REAL child
processes against a temp root and temp charter, then asserts the seven
invariants pre-registered in charter research/R-C1-executor.md:

  1 every run's folded state is in the eight-word lifecycle
  2 VERIFIED  =>  rc 0  AND  the artefact exists, written at/after start
                 AND  a receipt id is on the run  AND  the chain verifies
  3 no nonce is EXECUTED twice
  4 an expired / [SIM] / unknown / malformed envelope never reaches EXECUTING
  5 a run left EXECUTING by a dead pid is FAILED after restart
  6 fold(rows) is a function of the rows alone (order-independent)
  7 poll_once never raises (error is None on every world)
  8 one run per command input, none for other objects, and a second poll
    appends nothing

Plants (the run MUST go RED, or the harness is theatre):
  --plant-trust    the executor forgets every nonce it has seen   -> 3 RED
  --plant-witness  the witness says yes without looking            -> 2 RED

PREDICTION (written before the first run, R-C1): GREEN on the shipped
executor; RED on each plant with the invariant named. Seed 20260919.
Writes data/runs/mc_executor.json. Never touches the live store or the
live charter.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.reporting import receipts                  # noqa: E402
from adaptive_apex.runtime import command_executor as cx      # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 20260919
PY = sys.executable

WRITE_ART = ("import os,json;os.makedirs('data/out',exist_ok=True);"
             "open('data/out/art.json','w').write(json.dumps({'ok':1}))")
RUNNERS = {
    "ok": cx.Runner("CMD-OK", "run.ok", "ok", ("-c", WRITE_ART),
                    "data/out/art.json", 20, "writes its artefact"),
    "noart": cx.Runner("CMD-NOART", "run.noart", "no artefact",
                       ("-c", "print('nothing written')"),
                       "data/out/noart.json", 20, "exit 0, no artefact"),
    "fail": cx.Runner("CMD-FAIL", "run.fail", "fails",
                      ("-c", "import sys;sys.stderr.write('boom key=SECRET\\n');sys.exit(2)"),
                      "data/out/art.json", 20, "nonzero exit"),
    "slow": cx.Runner("CMD-SLOW", "run.slow", "slow",
                      ("-c", "import time;time.sleep(4)"),
                      "data/out/art.json", 1, "times out"),
    "refused": cx.Runner("CMD-REF", "run.ref", "refused", None, None, 0,
                         "refused", reason="no runner exists for this"),
}
MAP = {r.cmd: r for r in RUNNERS.values()}
KINDS = ["ok", "ok", "ok", "noart", "fail", "refused",
         "expired", "dup", "sim", "unknown", "malformed", "slow"]
WEIGHTS = [22, 22, 22, 8, 8, 4, 5, 5, 3, 2, 2, 1]


def _input(iid, kind, nonce, ts="2026-09-19T10:00:00Z"):
    base = {"id": iid, "requester": "hussain", "purpose": "mc", "object": "command",
            "ts": ts, "rev": False, "sim": False}
    env = {"cmd": "CMD-OK", "nonce": nonce, "valid_until": "2100-01-01T00:00:00Z",
           "risk": "none", "rev": "full"}
    if kind in ("ok", "dup"):
        pass
    elif kind == "noart":
        env["cmd"] = "CMD-NOART"
    elif kind == "fail":
        env["cmd"] = "CMD-FAIL"
    elif kind == "slow":
        env["cmd"] = "CMD-SLOW"
    elif kind == "refused":
        env["cmd"] = "CMD-REF"
    elif kind == "expired":
        env["valid_until"] = "2020-01-01T00:00:00Z"
    elif kind == "sim":
        base["sim"] = True
    elif kind == "unknown":
        env["cmd"] = "CMD-ZZZ"
    elif kind == "malformed":
        base["payload"] = "{not json"
        return base
    base["payload"] = json.dumps(env)
    return base


def world(rng: random.Random, plant_trust: bool, plant_witness: bool) -> dict:
    tmp = tempfile.mkdtemp(prefix="mcx-")
    fails = []
    try:
        charter = os.path.join(tmp, "charter")
        os.makedirs(os.path.join(charter, "state"))
        n = rng.randint(1, 12)
        kinds, rows, nonces = [], [], []
        for i in range(n):
            k = rng.choices(KINDS, WEIGHTS)[0]
            if k == "dup" and nonces:
                nonce = rng.choice(nonces)
            else:
                nonce = f"n-{rng.getrandbits(32):08x}"
                if k == "dup":
                    k = "ok"
            nonces.append(nonce)
            kinds.append(k)
            rows.append(_input(f"inp-{i+1:04d}", k, nonce))
            if rng.random() < 0.15:          # a non-command input in between
                rows.append({"id": f"inp-p{i}", "requester": "h", "purpose": "p",
                             "object": "preference", "payload": "theme=dark",
                             "ts": "x", "rev": False, "sim": False})
        torn = rng.random() < 0.10
        with open(cx.inputs_ledger_path(charter), "w", encoding="utf-8",
                  newline="\n") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
            if torn:
                fh.write('{"id": "inp-torn", "object": "command", "payload": "')
        # chain tampered in some worlds
        tampered = rng.random() < 0.05
        chain = receipts.chain_path(tmp)
        if tampered:
            receipts.append(chain, t="2026-09-01", kind="fill", event={"a": 1})
            with open(chain, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"seq": 1, "prev_hash": "x", "hash": "x", "t": "t",
                                     "kind": "fill", "event": {}, "signed": False}) + "\n")
        # a dead executor's run in some worlds
        dead = rng.random() < 0.15
        if dead:
            cx.append_row(cx.runs_path(tmp), {
                "id": "run-inp-dead", "cmd": "CMD-OK", "input_id": "inp-dead",
                "nonce": "n-dead", "state": "executing", "t": "x", "pid": 999,
                "started_at": time.time() - 100, "artefact": "data/out/art.json"})
        me = os.getpid()
        closed = cx.reconcile_after_restart(tmp, pid=me, now=time.time(),
                                            clock=time.time, charter_root=charter)
        if dead and (len(closed) != 1 or
                     cx.fold(cx.read_rows(cx.runs_path(tmp))[0])["run-inp-dead"]["state"] != "failed"):
            fails.append("I5 dead executor's run not FAILED on restart")
        # plants
        saved = {}
        if plant_trust:
            saved["seen_nonces"] = cx.seen_nonces
            cx.seen_nonces = lambda rows: set()
        if plant_witness:
            saved["witness"] = cx.witness
            cx.witness = lambda *a, **k: (True, "planted: witnessed without looking")
        try:
            s1 = cx.poll_once(tmp, charter, now=time.time(), clock=time.time,
                              pid=me, runner_map=MAP)
            rows_after, _ = cx.read_rows(cx.runs_path(tmp))
            s2 = cx.poll_once(tmp, charter, now=time.time(), clock=time.time,
                              pid=me, runner_map=MAP)
        finally:
            for k, v in saved.items():
                setattr(cx, k, v)
        if s1["error"] is not None or s2["error"] is not None:
            fails.append(f"I7 poll raised: {s1['error'] or s2['error']}")
        if s1["torn_ledger"] != torn:
            fails.append("torn tail not reported as such")
        rows_final, _ = cx.read_rows(cx.runs_path(tmp))
        if len(rows_final) != len(rows_after):
            fails.append("I8 second poll appended rows")
        folded = cx.fold(rows_final)
        # I6 order independence
        shuf = list(rows_final)
        rng.shuffle(shuf)
        if cx.fold(shuf) != folded:
            fails.append("I6 fold depends on row order")
        # I8 one run per command input
        want = {"run-" + r["id"] for r in rows if r["object"] == "command"}
        if dead:
            want.add("run-inp-dead")
        if set(folded) != want:
            fails.append(f"I8 runs {sorted(folded)} != inputs {sorted(want)}")
        chain_ok = receipts.verify(chain)["posture"] in (receipts.VALID, receipts.EMPTY)
        executed_nonces = []
        for rid, r in folded.items():
            st = r.get("state")
            if st not in cx.LIFECYCLE:
                fails.append(f"I1 state {st!r} outside the lifecycle ({rid})")
            evs = [x for x in rows_final if x["id"] == rid]
            if any(x["state"] == "executing" for x in evs) and rid != "run-inp-dead":
                executed_nonces.append(r.get("nonce"))
            if st == "verified":
                art = os.path.join(tmp, str(r.get("artefact") or "").replace("<charter>", charter))
                ok = (r.get("rc") == 0 and r.get("receipt") and chain_ok
                      and os.path.exists(art)
                      and os.path.getmtime(art) + 1.0 >= float(r.get("started_at") or 0))
                if not ok:
                    fails.append(f"I2 VERIFIED without witness/receipt ({rid}: rc={r.get('rc')} "
                                 f"receipt={r.get('receipt')} art={os.path.exists(art)} chain={chain_ok})")
            if "SECRET" in json.dumps(r):
                fails.append("credential leaked into the store")
        if len(executed_nonces) != len(set(executed_nonces)):
            fails.append("I3 a nonce executed twice")
        for r, k in zip([x for x in rows if x["object"] == "command"], kinds):
            f = folded.get("run-" + r["id"], {})
            evs = [x["state"] for x in rows_final if x["id"] == "run-" + r["id"]]
            if k in ("expired", "sim", "unknown", "malformed"):
                if "executing" in evs or f.get("state") not in ("failed", "expired"):
                    fails.append(f"I4 {k} envelope reached {evs}")
                if k == "expired" and f.get("state") != "expired":
                    fails.append("I4 expired envelope not in state expired")
            if k == "ok" and not tampered and f.get("state") != "verified":
                fails.append(f"ok runner ended {f.get('state')}: {str(f.get('detail'))[:120]}")
            if k == "ok" and tampered and f.get("state") != "executed":
                fails.append(f"ok runner on a tampered chain ended {f.get('state')}")
            if k == "noart" and f.get("state") != "executed":
                fails.append(f"no-artefact runner ended {f.get('state')}")
            if k == "fail" and f.get("state") != "failed":
                fails.append(f"failing runner ended {f.get('state')}")
            if k == "slow" and (f.get("state") != "failed" or "timed out" not in str(f.get("detail"))):
                fails.append(f"slow runner ended {f.get('state')}")
            if k == "refused" and (f.get("state") != "failed" or "REFUSED" not in str(f.get("detail"))):
                fails.append(f"refused command ended {f.get('state')}")
        return {"n": n, "kinds": kinds, "torn": torn, "tampered": tampered,
                "dead": dead, "fails": fails}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--plant-trust", action="store_true")
    ap.add_argument("--plant-witness", action="store_true")
    args = ap.parse_args()
    rng = random.Random(SEED)
    t0 = time.time()
    worlds, fails, kinds_seen = [], [], {}
    for i in range(args.n):
        w = world(rng, args.plant_trust, args.plant_witness)
        worlds.append(w)
        for k in w["kinds"]:
            kinds_seen[k] = kinds_seen.get(k, 0) + 1
        for f in w["fails"]:
            fails.append(f"world {i}: {f}")
    verdict = "GREEN" if not fails else "RED"
    out = {"seed": SEED, "n": args.n, "plant_trust": args.plant_trust,
           "plant_witness": args.plant_witness, "verdict": verdict,
           "violations": len(fails), "sample": fails[:25], "kinds": kinds_seen,
           "torn_worlds": sum(w["torn"] for w in worlds),
           "tampered_worlds": sum(w["tampered"] for w in worlds),
           "dead_worlds": sum(w["dead"] for w in worlds),
           "elapsed_s": round(time.time() - t0, 1)}
    if not (args.plant_trust or args.plant_witness):
        os.makedirs(os.path.join(ROOT, "data", "runs"), exist_ok=True)
        with open(os.path.join(ROOT, "data", "runs", "mc_executor.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
    for f in fails[:12]:
        print(f)
    print(f"MC-EXECUTOR {verdict} — seed {SEED}, N={args.n} worlds, kinds {kinds_seen}, "
          f"torn {out['torn_worlds']} / tampered {out['tampered_worlds']} / dead "
          f"{out['dead_worlds']} worlds, {len(fails)} violation(s), {out['elapsed_s']}s"
          + (" [PLANT trust]" if args.plant_trust else "")
          + (" [PLANT witness]" if args.plant_witness else ""))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
