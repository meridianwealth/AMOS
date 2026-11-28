r"""MC gate for CL-349 / CL-119: the batch-station monitors read the station's own footprint.

Pre-registered in `artifacts/mc_cl349_station_footprint/preregistration.md` (sha1 beside it), written
and hashed before any code changed, with one dated amendment, also before any code.

    py -3.14 scripts/mc_cl349_station_footprint.py --seed 20261022
    py -3.14 scripts/mc_cl349_station_footprint.py --seed 7 --plant window_all_history
    py -3.14 scripts/mc_cl349_station_footprint.py --live

Every check runs the REAL `station_footprint.read_station` through the REAL `MonitorContext` on a
seeded world built in a temporary directory, deleted after; F9 loads the monitor as it was before the
build (`git show` of the pre-registration's HEAD) and runs its `_batch_station` on the same planted
worlds. `--live` reads the real stores READ-ONLY and records the four readings. Nothing live is
written; the record goes through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import json
import random
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.health import monitors as M  # noqa: E402
from adaptive_apex.health import station_footprint as SF  # noqa: E402

R24 = {
    "red": [
        "--plant window_all_history: the reader grades every run, not the newest - F4 RED",
        "--plant empty_is_green: an empty window reads GREEN - F3 RED",
        "--plant any_row_suffices: one RAN row makes the run GREEN - F1 RED for k < n",
        "--plant cause_ignored: every absence is UNLOCATED - F7 RED",
        "--plant value_check_off: a RAN row's values are not checked - F10 RED",
    ],
    "green": [
        "F1 a footprint dropped on k of n rows of the newest run reads RED naming k of n, every world",
        "F2 the twin (the same rows rewritten with another RAN value) reads GREEN, every world",
        "F3 an empty window reads SKIPPED with UNMEASURED, never GREEN",
        "F4 the window is the newest run: an old run's absence does not keep it RED, a new one's does",
        "F5 every row DECLINED reads AMBER",
        "F6 a station with no declared key reads RED NOT_WIRED",
        "F7 the cause: writer absent in the running code DEPLOY_LAG, present SKIPPED, other pid UNLOCATED",
        "F8 the same seed run twice gives identical results",
        "F9 the pre-build check on the F1 plants (measured, E): GREEN on every one, hit rate 0",
        "F10 a RAN row failing its value check reads RED",
    ],
    "same_path": "the plants monkeypatch the reader's own functions on the same seeded worlds",
    "seeds": {"fixed": [20261022, 7], "fresh": "1022, run once and recorded"},
}

OUT = REPO / "artifacts" / "mc_cl349_station_footprint"
PRE_BUILD = "3248613"           #: the HEAD the pre-registration was written at
N_WORLDS = 300
KEYED = ("Q24.C1", "Q25.C1", "Q28.C1")
WRITER = ('row = {"regime_weights_in_sample": x, "mechanism": ({"m": 1}),\n'
          '       "judged_object": y}\n')


# ---- the world -----------------------------------------------------------------

def _value(qid, rng, declined=False):
    if qid == "Q24.C1":
        if declined:
            return {"weights": {}, "cells": {}, "note": "no labelled returns"}
        labs = rng.sample(["CALM", "RANGE", "ADVANCE", "DRAWDOWN"], rng.randint(1, 3))
        return {"window_kind": "in_sample",
                "weights": {l: round(rng.random(), 6) for l in labs},
                "cells": {l: {"observations": rng.randint(30, 4000),
                              "edge_probability": 0.5, "reason": ""} for l in labs},
                "basis": "30 a priori"}
    if qid == "Q25.C1":
        if declined:
            return {"mechanism": None, "version": None, "note": "no mechanism ruled"}
        return {"mechanism": rng.choice(["time_series", "cross_sectional"]),
                "version": "mech-v4", "note": ""}
    return {"kind": "station", "members": [[rng.randint(1, 9)] for _ in range(rng.randint(1, 4))],
            "bets": [[0]]}


def _world(rng: random.Random, declined_share: float):
    """1-4 runs, 1-25 rows a run, each row on one of the two stores. Returns (rows, newest run)."""
    runs = sorted(rng.sample(range(1, 28), rng.randint(1, 4)))
    rows = []
    for k, day in enumerate(runs):
        rid = f"bg-2026{10:02d}{day:02d}T000000Z-111"
        for i in range(rng.randint(1, 25)):
            t = f"2026-10-{day:02d}T{i // 60:02d}:{i % 60:02d}:00Z"
            r = {"strategy_id": f"S-{k}-{i}", "run_on": t[:10],
                 "record": {"run_id": rid, "t_end": t},
                 "_store": rng.randint(0, 1)}
            for q, key in zip(KEYED, ("regime_weights_in_sample", "mechanism", "judged_object")):
                dec = q != "Q28.C1" and rng.random() < declined_share
                r[key] = _value(q, rng, dec)
            rows.append(r)
    newest = f"bg-2026{10:02d}{runs[-1]:02d}T000000Z-111"
    return rows, newest


def _write(root: Path, rows, writer=WRITER, pid=111, batches=False):
    for s in SF.STATIONS.values():
        p = root / s.module
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("# station\n", encoding="utf-8")
    ls = root / "data" / "loop_state"
    ls.mkdir(parents=True, exist_ok=True)
    for idx, name in enumerate(("bg_failures.jsonl", "bg_passes.jsonl")):
        mine = [{k: v for k, v in r.items() if k != "_store"} for r in rows if r["_store"] == idx]
        (ls / name).write_text("".join(json.dumps(r) + "\n" for r in mine), encoding="utf-8")
    rel = root / "release" / "scripts"
    rel.mkdir(parents=True, exist_ok=True)
    if writer is not None:
        (rel / "loop_background.py").write_text(writer, encoding="utf-8")
    d = root / "data" / "daemon"
    d.mkdir(parents=True, exist_ok=True)
    (d / "creation.pid.json").write_text(json.dumps(
        {"pid": pid, "root": str(root / "release"), "release": "r-gate", "git_commit": "0" * 40}),
        encoding="utf-8")
    if batches:
        (root / "data" / "batches").mkdir(parents=True, exist_ok=True)
        (root / "data" / "batches" / "batch_001.jsonl").write_text('{"b": 1}\n', encoding="utf-8")
    return M.MonitorContext("2026-10-22", 0.0, root=str(root), read_only=True)


def _read(ctx, qid):
    return SF.read_station(ctx, SF.STATIONS[qid])


def _old_monitor():
    src = subprocess.run(["git", "-C", str(REPO), "show",
                          f"{PRE_BUILD}:adaptive_apex/health/monitors.py"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    assert "def _batch_station" in src and "batch_001.jsonl" in src, "pre-build monitor not readable"
    mod = types.ModuleType("adaptive_apex.health.prebuild_monitors")
    mod.__file__ = f"<git show {PRE_BUILD}:adaptive_apex/health/monitors.py>"
    mod.__package__ = "adaptive_apex.health"
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


# ---- the plants against the gate ------------------------------------------------

@contextlib.contextmanager
def planted(plant):
    saved = (SF.newest_run, SF.read_station, SF.cause_of_absence, dict(SF.STATIONS))
    real_read = SF.read_station
    try:
        if plant == "window_all_history":
            SF.newest_run = lambda rows: ("all", list(rows))
        elif plant == "empty_is_green":
            def r(ctx, st, read_text=SF._read_text):
                x = real_read(ctx, st, read_text)
                return dataclasses.replace(x, outcome="GREEN") if x.outcome == "SKIPPED" else x
            SF.read_station = r
        elif plant == "any_row_suffices":
            def r(ctx, st, read_text=SF._read_text):
                x = real_read(ctx, st, read_text)
                return (dataclasses.replace(x, outcome="GREEN")
                        if x.outcome == "RED" and x.counts.get(SF.RAN) else x)
            SF.read_station = r
        elif plant == "cause_ignored":
            SF.cause_of_absence = lambda ctx, st, run, read_text=None: (SF.UNLOCATED, "")
        elif plant == "value_check_off":
            for q, s in list(SF.STATIONS.items()):
                SF.STATIONS[q] = dataclasses.replace(s, validate=None)
        elif plant:
            raise SystemExit(f"unknown plant {plant!r}")
        yield
    finally:
        SF.newest_run, SF.read_station, SF.cause_of_absence = saved[:3]
        SF.STATIONS.clear()
        SF.STATIONS.update(saved[3])


# ---- the checks -------------------------------------------------------------------

def checks(seed: int) -> dict:
    rng = random.Random(seed)
    old = _old_monitor()
    c = {k: [0, 0] for k in ("F1", "F2", "F3", "F4", "F5", "F6", "F7", "F9", "F10")}

    def tally(k, ok):
        c[k][0] += bool(ok)
        c[k][1] += 1

    with tempfile.TemporaryDirectory(prefix="mc_cl349_") as tmp:
        base = Path(tmp)
        for w in range(N_WORLDS):
            rows, newest = _world(rng, declined_share=rng.choice([0.0, 0.2, 0.5]))
            qid = rng.choice(KEYED)
            key = SF.STATIONS[qid].key
            win = [r for r in rows if r["record"]["run_id"] == newest]
            # ensure the twin has a RAN row to stand on
            win[0][key] = _value(qid, rng)
            n = len(win)
            k = rng.randint(1, n)
            drop = set(rng.sample(range(n), k))
            plant = [dict(r) for r in rows]
            twin = [dict(r) for r in rows]
            j = 0
            for i, r in enumerate(rows):
                if r["record"]["run_id"] != newest:
                    continue
                if j in drop:
                    del plant[i][key]
                    twin[i][key] = _value(qid, rng)
                j += 1
            red = _read(_write(base / f"p{w}", plant, batches=True), qid)
            tally("F1", red.outcome == "RED" and red.counts[SF.ABSENT] == k
                  and f"ABSENT on {k} " in red.detail and f"of {n} " in red.detail)
            tally("F2", _read(_write(base / f"t{w}", twin), qid).outcome == "GREEN")
            # F9: the pre-build check on the same planted world
            octx = M.MonitorContext("2026-10-22", 0.0, root=str(base / f"p{w}"), read_only=True)
            mod = SF.STATIONS[qid].module
            tally("F9", old._batch_station(octx, qid, mod, qid)[0] == "GREEN")
            # F4: an older run's absence vs the newest run's
            if len({r["record"]["run_id"] for r in rows}) > 1:
                old_bad = [dict(r) for r in rows]
                for r in old_bad:
                    if r["record"]["run_id"] != newest:
                        r.pop(key, None)
                ok_fixed = _read(_write(base / f"f{w}", old_bad), qid).outcome in ("GREEN", "AMBER")
                tally("F4", ok_fixed and red.outcome == "RED")
            # F5: every row of the newest run declined (not Q28: it has no declined state)
            if qid != "Q28.C1":
                dec = [dict(r) for r in rows]
                for r in dec:
                    if r["record"]["run_id"] == newest:
                        r[key] = _value(qid, rng, declined=True)
                tally("F5", _read(_write(base / f"d{w}", dec), qid).outcome == "AMBER")
            # F10: one RAN row with a bad value
            if qid != "Q25.C1":
                badv = [dict(r) for r in rows]
                for r in badv:
                    if r["record"]["run_id"] == newest:
                        r[key] = (dict(_value(qid, rng), weights={"CALM": 1.5},
                                       cells={"CALM": {"observations": 40}})
                                  if qid == "Q24.C1" else {"kind": "station", "members": [], "bets": []})
                        break
                tally("F10", _read(_write(base / f"v{w}", badv), qid).outcome == "RED")
        # F3, F6, F7 on fixed small worlds
        tally("F3", _read(_write(base / "e1", []), "Q24.C1").outcome == "SKIPPED")
        e2 = _read(_write(base / "e2", []), "Q25.C1")
        tally("F3", e2.outcome == "SKIPPED" and "UNMEASURED" in e2.detail)
        rows, newest = _world(random.Random(seed + 1), 0.0)
        tally("F6", _read(_write(base / "nw", rows), "Q29.C1").cause == "NOT_WIRED")
        absent = [dict(r) for r in rows]
        for r in absent:
            r.pop("judged_object", None)
        tally("F7", _read(_write(base / "c1", absent, writer="nothing\n"), "Q28.C1").cause == SF.DEPLOY_LAG)
        tally("F7", _read(_write(base / "c2", absent), "Q28.C1").cause == SF.SKIPPED_BY_CODE)
        tally("F7", _read(_write(base / "c3", absent, pid=999), "Q28.C1").cause == SF.UNLOCATED)
    return {k: {"held": v[0], "of": v[1]} for k, v in c.items()}


def verdicts(res: dict) -> dict:
    out = {}
    for k, v in res.items():
        if v["of"] == 0:
            out[k] = "UNMEASURED"
        else:
            out[k] = "GREEN" if v["held"] == v["of"] else "RED"
    return out


def live() -> dict:
    ctx = M.MonitorContext(time.strftime("%Y-%m-%d"), time.time(), read_only=True)
    return {q: dataclasses.asdict(r) for q, r in SF.read_all(ctx).items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261022)
    ap.add_argument("--plant", default="")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.live:
        body = {"live": live(), "read_only": True}
        name = f"live_{time.strftime('%Y-%m-%d')}.json"
    else:
        with planted(a.plant):
            res = checks(a.seed)
        again = None
        if not a.plant:
            with planted(""):
                again = checks(a.seed)
        g = verdicts(res)
        if again is not None:
            g["F8"] = "GREEN" if again == res else "RED"
        ran = sum(v["of"] for v in res.values())
        overall = ("GREEN" if all(v == "GREEN" for v in g.values()) else "RED")
        body = {"seed": a.seed, "plant": a.plant or None, "worlds": N_WORLDS,
                "checks_run": ran, "prereg_sha1": (OUT / "prereg_sha1.txt").read_text().strip(),
                "verdicts": g, "detail": res, "overall": overall}
        name = (f"plant_{a.plant}_seed{a.seed}.json" if a.plant else f"gate_seed{a.seed}.json")
    text = json.dumps(body, indent=1, sort_keys=True, default=str)
    held = gate_report.write_record(text, Path(a.out) if a.out else OUT / name)
    print(text if a.live else json.dumps({k: body[k] for k in ("verdicts", "overall", "checks_run")}))
    print(f"record: {held}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
