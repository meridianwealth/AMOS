"""CL-861 (F140-CLOSE-COST) gate: where a close's run starts, and what a machine stop costs it.

    py -3.14 scripts/mc_cl861_close_pin_and_machine_stop.py --run-on YYYY-MM-DD [--n 200] [--out PATH]

WHAT IS SIMULATED (research/R-CL861-first-run-pin-and-machine-stop.md section 9). Two families of seeded worlds.

PIN worlds: a linear working line c0..c39. A close is a first run, a retry or a re-run, pinned at a commit on the
line or OFF it (a commit the tip does not carry), with or without an owner's `--at`. The tip is a later commit, the
pin itself, the pin spelled short, or unknown (a failed lookup). Truth, from the generator's own labels: the run
starts at the tip exactly when the tip is known, differs from the pin, carries it, and no `--at` was given; then
one `repinned` row is written, else none.

DEATH worlds: a close's runs end, in a seeded order, in a machine stop (its process created before the boot the
runner reads), a death of its own (created after the boot, no create time on its row, or no boot time read), or a
verdict. Truth: a verdict ends it DONE with no `env`; a machine stop always queues it again, with `env:
MACHINE_STOP` on its row; its own deaths hand it back DONE/DIED at the `MAX_ATTEMPTS`-th, and never sooner.

CHECKS, per world: (a) the pin the run starts at; (b) the repinned rows written; (c) the state and attempts after
each run; (d) `env` only on a machine-stop DIED row, never on a verdict.

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on, never the wall clock.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import importlib.util
import io
import json
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import close_queue as CQ  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["a first run keeps its submit pin, as before CL-861 (a, b)",
            "a run moves to a tip that does not carry its pin (a, b)",
            "an owner's explicit --at is moved (a, b)",
            "a machine stop is read as the close dying, so it spends the cap and is handed back (c, d)",
            "every death is read as a machine stop, so a close that dies by itself is never handed back (c, d)",
            "a verdict row is labelled MACHINE_STOP (d)"],
    "green": ["repin_at_start in tools/close_queue.py; MACHINE_STOP, _machine_stop, tick and fold in "
              "adaptive_apex/governance/close_queue.py, as shipped"],
    "same_path": ("one scorer over the shipped functions; a plant replaces exactly one function for the duration "
                  "of its run and nothing else"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT_DIR = REPO / "artifacts" / "cl861_close_pin"
LINE = [f"{i:02d}" + "c" * 38 for i in range(40)]
AWAY = "ff" + "e" * 38
BOOT = 2_000_000.0


def _tool():
    spec = importlib.util.spec_from_file_location("close_queue_tool_mc_cl861", REPO / "tools" / "close_queue.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOOL = _tool()


def carries(pin, tip):
    """The generator's line: a pin on the line is carried by any tip at or after it."""
    return pin in LINE and tip in LINE and LINE.index(pin) <= LINE.index(tip)


def pin_world(rng):
    i = rng.randrange(0, 30)
    pin = AWAY if rng.random() < 0.15 else LINE[i]
    kind = rng.choice(["first", "retry", "rerun"])
    explicit = rng.random() < 0.15
    t = rng.choice(["later", "later", "later", "same", "short", "unknown"])
    tip = {"later": LINE[rng.randrange(i + 1, 40)], "same": pin, "short": pin[:10], "unknown": None}[t]
    moves = (tip is not None and t == "later" and pin != AWAY and not explicit)
    return {"family": "pin", "pin": pin, "kind": kind, "explicit": explicit, "tip": tip, "t": t,
            "want_pin": tip if moves else pin, "want_rows": int(moves)}


def death_world(rng):
    runs = []
    for _ in range(rng.randint(1, 7)):
        runs.append(rng.choice(["stop", "stop", "own_after", "own_nocreate", "own_noboot", "verdict"]))
    return {"family": "death", "runs": runs}


def score_pin(w, path):
    rows = [{"event": "submitted", "id": "J", "cluster": "F1-X", "session": "A1", "at_head": w["pin"],
             "t": "2026-11-17T00:00:00Z"}]
    if w["explicit"]:
        rows[0]["explicit_at"] = True
    if w["kind"] == "rerun":
        rows[0]["rerun_of"] = "J0"
    for r in rows:
        CQ.write(path, r)
    job = CQ.fold(CQ.read(path))["J"]
    if w["kind"] == "retry":
        job.attempts = 1
    got = TOOL.repin_at_start(path, job, w["tip"], lambda: "t", carries)
    reps = [r for r in CQ.read(path) if r["event"] == "repinned"]
    return {"a": got != w["want_pin"], "b": len(reps) != w["want_rows"]}


def score_death(w, path):
    CQ.write(path, {"event": "submitted", "id": "J", "cluster": "F1-X", "session": "A1", "at_head": LINE[0],
                    "t": "2026-11-17T00:00:00Z"})
    fails = {"c": False, "d": False}
    own = 0
    for n, kind in enumerate(w["runs"]):
        j = CQ.fold(CQ.read(path))["J"]
        if j.state != CQ.QUEUED:
            break
        created = {"stop": BOOT - 100, "own_after": BOOT + 100, "own_nocreate": None,
                   "own_noboot": BOOT - 100, "verdict": BOOT - 100}[kind]
        boot = None if kind == "own_noboot" else BOOT
        out = "NOT CLOSED: F1-X stays OPEN\n" if kind == "verdict" else "red cause: locating x\n"
        CQ.tick(path, alive=lambda j: False, read_output=lambda j: out, now=lambda: f"t{n}", boot_time=boot,
                start=lambda j: {"pid": 10 + n, "create_time": created, "output": "o"})
        CQ.tick(path, alive=lambda j: False, read_output=lambda j: out, now=lambda: f"u{n}", boot_time=boot,
                start=lambda j: {}, cap=0)
        j = CQ.fold(CQ.read(path))["J"]
        fin = [r for r in CQ.read(path) if r["event"] == "finished"][-1]
        if kind == "verdict":
            want_state, want_env = CQ.DONE, None
        elif kind == "stop":
            want_state, want_env = CQ.QUEUED, CQ.MACHINE_STOP
        else:
            own += 1
            want_state, want_env = (CQ.DONE if own >= CQ.MAX_ATTEMPTS else CQ.QUEUED), None
        fails["c"] |= j.state != want_state or j.attempts != n + 1
        fails["d"] |= fin.get("env") != want_env
    return fails


def score(worlds, tmp: Path):
    fails = {k: 0 for k in "abcd"}
    for i, w in enumerate(worlds):
        path = tmp / f"w{i}.jsonl"
        with contextlib.redirect_stdout(io.StringIO()):         # the runner's repin line, once per world
            r = score_pin(w, path) if w["family"] == "pin" else score_death(w, path)
        for k, v in r.items():
            fails[k] += int(v)
    return fails


@contextlib.contextmanager
def _swap(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


_REPIN, _MS = TOOL.repin_at_start, CQ._machine_stop


def _old_first_run(path, job, tip, now, carries_fn):
    return job.at_head if not job.rerun_of else _REPIN(path, job, tip, now, carries_fn)


def _verdict_labelled_write(path, row):
    """The plant: `tick`'s own append, with every finished row labelled, a verdict included."""
    if row.get("event") == "finished":
        row = {**row, "env": CQ.MACHINE_STOP}
    return _WRITE(path, row)


_WRITE = CQ.write

PLANTS = {
    "first_run_keeps_pin": lambda: _swap(TOOL, "repin_at_start", _old_first_run),
    "no_ancestry_check": lambda: _swap(TOOL, "repin_at_start",
                                       lambda p, j, tip, now, c: _REPIN(p, j, tip, now, lambda a, b: True)),
    "explicit_at_moved": lambda: _swap(TOOL, "repin_at_start",
                                       lambda p, j, tip, now, c: _REPIN(p, _unexplicit(j), tip, now, c)),
    "machine_stop_unread": lambda: _swap(CQ, "_machine_stop", lambda job, boot: None),
    "every_death_a_stop": lambda: _swap(CQ, "_machine_stop",
                                        lambda job, boot: CQ.MACHINE_STOP if boot is not None else None),
    "verdict_labelled": lambda: _swap(CQ, "write", _verdict_labelled_write),
}


def _unexplicit(job):
    job.explicit_at = False
    return job


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--out", default=None, help="write here instead of the dated record (a trial run)")
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [_dt.date.fromisoformat(a.run_on).toordinal()]
    worlds = []
    for s in seeds:
        rng = random.Random(s)
        worlds += [pin_world(rng) if k % 2 == 0 else death_world(rng) for k in range(a.n)]
    out = {"run_on": a.run_on, "seeds": seeds, "n_per_seed": a.n, "worlds": len(worlds), "r24": R24}
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "green").mkdir()
        green = score(worlds, Path(tmp) / "green")
        out["green"] = green
        out["plants"] = {}
        for name, plant in PLANTS.items():
            (Path(tmp) / name).mkdir()
            with plant():
                r = score(worlds, Path(tmp) / name)
            out["plants"][name] = {"result": "RED" if any(r.values()) else "GREEN", "fails": r}
    reds = sum(1 for p in out["plants"].values() if p["result"] == "RED")
    ran = len(out["plants"])
    out["verdict"] = ("GREEN" if not any(green.values()) and reds == ran else "RED") + \
        f" — {reds} of {ran} plants RED; shipped fails {green} over {len(worlds)} worlds"
    write_record(json.dumps(out, indent=1, sort_keys=True), a.out or OUT_DIR / f"mc_cl861_{a.run_on}.json")
    print(out["verdict"])
    for name, p in out["plants"].items():
        print(f"  plant {name}: {p['result']}  {p['fails']}")
    return 0 if out["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    raise SystemExit(main())
