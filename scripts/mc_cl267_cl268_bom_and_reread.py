r"""F73 / CL-267 and CL-268 — the kill-switch reader's BOM tolerance and the
live loop's one re-read, as Hussain ruled them on 2026-10-15 (ledger addendum
724, verbatim "accept"). Research record and gate; wires nothing.

    py -3.14 scripts/mc_cl267_cl268_bom_and_reread.py              # the gate, fixed seeds
    py -3.14 scripts/mc_cl267_cl268_bom_and_reread.py --seed 99    # plus one fresh seed
    py -3.14 scripts/mc_cl267_cl268_bom_and_reread.py --plant-no-bom
    py -3.14 scripts/mc_cl267_cl268_bom_and_reread.py --record     # artifact

Writes only with --record, through `gate_report.write_record`, under
artifacts/cl267_cl268_2026-10-15/.

INVARIANTS (written before the first run):
  B1 BOM, NARROWLY — over the CL-230 gate's seeded file states, each also
     written with a UTF-8 BOM in front: a state WITHOUT a BOM reads exactly
     as before (status, enabled, fail_closed); a state WITH one reads as the
     same bytes without it. So the only STOP->GO transitions are a BOM in
     front of a file that already read GO — never a written `false`, never a
     non-boolean `enabled`, never a non-object.
  B2 THE RE-READ TABLE — `check_settled` with an injected sleep over scripted
     first/second contents: a written false halts with NO sleep; a CORRUPTED
     or MISSING first read sleeps ~0.3 s exactly once and the second read
     decides; a healthy switch and a missing SCOPED file are read once.
  B3 THE RACE THE RULING NAMES — a person's single rewrite of the switch
     (`write_text`, as an editor or a script does) landing while the loop
     reads, real threads and the real sleep: over N trials, a bare `check()`
     poll sequence latches (some bad read) in some trials and
     `check_settled()` latches in NONE. The CONTINUOUS-writer case (the
     break test's 1,800 writes/s) is a stated price, not gated: there the
     second read is bad about as often as the first.

DETERMINISM: seeds are arguments; B3's real threads are the measurement and
its counts are reported, while the gate asserts only check_settled's zero.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tempfile
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.runtime import kill_switch as ks_mod  # noqa: E402
from adaptive_apex.runtime.kill_switch import KillSwitch  # noqa: E402
from mc_cl230_kill_switch_missing_file import file_states  # noqa: E402

OUT = REPO / "artifacts" / "cl267_cl268_2026-10-15"
FIXED_SEEDS = (20261015, 7)
N_FUZZ = 400
RACE_TRIALS = 60
BOM = b"\xef\xbb\xbf"
PLANTS = ("no-bom", "no-reread", "reread-on-false")

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["--plant-no-bom: the reader before CL-267 (a BOM reads CORRUPTED) - B1 must go RED",
            "--plant-no-reread: check_settled is check (CL-268 not built) - B2 and B3 must go RED",
            "--plant-reread-on-false: a written false is re-read too - B2 must go RED"],
    "green": ["the reader and check_settled as built, on the same states, scripts and trials"],
    "same_path": "plant and twin read the identical seeded bytes, scripts and race trials; "
                 "only the reader differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


def _reading(r):
    return (r["status"], r["enabled"], r["fail_closed"])


def _halts(r):
    return (not r["enabled"]) or r["fail_closed"]


class _Reader:
    """The reader under test: as built, or a plant."""

    def __init__(self, plant):
        self.plant = plant

    def check(self, path):
        if self.plant == "no-bom":
            raw = path.read_bytes() if path.exists() else None
            if raw is not None and raw.startswith(BOM):
                return {"status": "CORRUPTED_FILE", "enabled": False, "fail_closed": True}
        return KillSwitch(str(path)).check()

    def settled(self, path, sleep):
        ks = KillSwitch(str(path))
        if self.plant == "no-reread":
            return ks.check()
        if self.plant == "reread-on-false":
            first = ks.check()
            sleep(ks_mod.REREAD_AFTER_S)
            return {**ks.check(), "reread": True, "first_status": first["status"]}
        return ks.check_settled(sleep=sleep)


def b1(seed, n_fuzz, reader):
    bad, n = [], 0
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "kill_switch.json"
        for label, body in file_states(seed, n_fuzz):
            if body is None:
                continue
            n += 1
            p.write_bytes(body)
            plain = _reading(KillSwitch(str(p)).check())
            if body.startswith(BOM):
                continue                     # its own BOM variant is below
            p.write_bytes(BOM + body)
            with_bom = _reading(reader.check(p))
            if with_bom != plain:
                bad.append(f"{label}: plain {plain}, with BOM {with_bom}")
    return {"states": n, "ok": not bad, "n_wrong": len(bad), "examples": bad[:4]}


SCRIPTS = (  # (label, first, then, want_halt, want_sleeps)
    ("written false", b'{"enabled": false}', b'{"enabled": true}', True, 0),
    ("empty then armed", b"", b'{"enabled": true}', False, 1),
    ("torn then armed", b'{"enab', b'{"enabled": true}', False, 1),
    ("missing then armed", None, b'{"enabled": true}', False, 1),
    ("missing twice", None, None, True, 1),
    ("corrupted twice", b"[]", b"[]", True, 1),
    ("empty then written false", b"", b'{"enabled": false}', True, 1),
    ("healthy", b'{"enabled": true}', None, False, 0),
)


def b2(reader):
    bad = []
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "kill_switch.json"
        for label, first, then, want_halt, want_sleeps in SCRIPTS:
            slept = []

            def put(body):
                if body is None:
                    p.unlink(missing_ok=True)
                else:
                    p.write_bytes(body)

            put(first)

            def sleep(s, then=then):
                slept.append(s)
                put(then)

            r = reader.settled(p, sleep)
            if _halts(r) != want_halt or len(slept) != want_sleeps:
                bad.append(f"{label}: halt {_halts(r)} (want {want_halt}), "
                           f"sleeps {len(slept)} (want {want_sleeps})")
    return {"rows": len(SCRIPTS), "ok": not bad, "wrong": bad}


def b3(seed, trials, reader):
    """One rewrite per trial, landing while the loop polls."""
    rng = random.Random(seed)
    latched = {"check": 0, "settled": 0}
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "kill_switch.json"
        for t in range(trials):
            for mode in ("check", "settled"):
                p.write_text('{"enabled": true}', encoding="utf-8")
                delay = rng.uniform(0.001, 0.02)
                go = threading.Event()

                def writer():
                    go.wait()
                    time.sleep(delay)
                    for _ in range(40):          # one person's save, retried by the editor
                        p.write_text(json.dumps({"enabled": True}), encoding="utf-8")

                th = threading.Thread(target=writer)
                th.start()
                go.set()
                end = time.perf_counter() + delay + 0.03
                hit = False
                while time.perf_counter() < end and not hit:
                    r = reader.check(p) if mode == "check" else reader.settled(p, time.sleep)
                    hit = _halts(r)
                th.join()
                latched[mode] += hit
    return {"trials": trials, "latched": latched, "ok": latched["settled"] == 0}


def run(seeds, plant=None, n_fuzz=N_FUZZ, race_trials=RACE_TRIALS):
    reader = _Reader(plant)
    per = {s: b1(s, n_fuzz, reader) for s in seeds}
    return {"plant": plant, "seeds": list(seeds),
            "B1": {"per_seed": per, "ok": all(v["ok"] for v in per.values())},
            "B2": b2(reader),
            "B3": b3(seeds[0], race_trials, reader)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--n-fuzz", type=int, default=N_FUZZ)
    ap.add_argument("--race-trials", type=int, default=RACE_TRIALS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant, args.n_fuzz, args.race_trials)
    keys = ("B1", "B2", "B3")
    green = all(res[k]["ok"] for k in keys)
    text = json.dumps(res, indent=1, default=str)
    print(text[:5000])
    ran = ", ".join(f"{k} {'ok' if res[k]['ok'] else 'FAIL'}" for k in keys)
    print(f"VERDICT {'GREEN' if green else 'RED'} ({'plant ' + plant if plant else 'as built'}; "
          f"{ran}; race latched {res['B3']['latched']} of {res['B3']['trials']})")
    if args.record and plant is None:
        from adaptive_apex.governance.gate_report import write_record
        tag = "_".join(str(s) for s in seeds)
        write_record(text, OUT / f"gate_seeds_{tag}.json")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
