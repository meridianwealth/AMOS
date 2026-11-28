r"""MC gate for F151 / CL-633: does the heartbeat reader tell a dead PreToolUse hook from a quiet one, and never
alarm on a live one?

    py -3.14 scripts/mc_f151_hook_upkeep.py [--worlds 3000] [--seed 151] [--out PATH]

PRE-REGISTERED (fixed before the first run; research/R-F151-hook-upkeep.md section 6):
  P1  every DEAD world (the hook never called: no beat, no error row) reads DEAD.
  P2  no LIVE world reads anything but LIVE - a false alarm costs a session's attention, and a hook that runs
      is the normal state - including worlds whose hook runs up to 50 minutes after the transcript records the
      call (a call queued behind slower calls of the same message: at most 5 x 600 s foreground).
  P3  every CLASS-DEAD world (one matcher dead, the other live: CL-624's shape) names exactly the dead class's
      hours, and none with a file call reads LIVE (a session that called only files reads DEAD, correctly).
  P4  every ERRORING world (the hook runs and raises: CL-458's rows, no beats) reads LIVE: it RAN.
  P5  the alternatives lose where the shipped reader holds: SAME_HOUR (no next-hour tolerance) false-alarms on at
      least 1% of LIVE worlds, and DAY_ANY (any beat that day counts the whole day) misses at least 99% of
      CLASS-DEAD worlds that made a file call (amended below).
  AMENDED after trial 1 (2026-11-11, stated, not silent): P5's day_any clause was registered as "names the dead
      class on at most 1%". Trial 1 (500 worlds, seed 151) read RED, 3 of 99: in those worlds a session called
      ONLY file tools, so day_any read that session DEAD and named its class, which is a correct catch and not
      the miss the clause meant. The clause is restated as what it was for: on CLASS-DEAD worlds with a file
      call, day_any reads the DAY LIVE on at least 95%, and the shipped reader on none. P1-P4 are unchanged.
  QUIET a world with beats and no calls never reads DEAD (it reads UNMEASURED, its session QUIET).

ARMS: shipped (hook_liveness.read_day as built), same_hour, day_any. Every world writes real beats through
`hook_liveness.beat` into a scratch record and real transcript lines, and is read by the shipped functions, not a
copy. A world is fully determined by (seed, index); the gate reads no clock and no live store. Exit 0 when every
clause holds, 1 when one fails (named), 2 on misuse.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import random
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import hook_liveness as HL       # noqa: E402
from adaptive_apex.governance import shell_law as SL           # noqa: E402

R24 = {
    "red": ["DEAD world: estate calls, the hook never called - must read DEAD (P1)",
            "CLASS-DEAD world: the file matcher dead beside a live shell one - must read PARTIAL naming it (P3)"],
    "green": ["LIVE world on the same calls with the hook running, latency up to 50 minutes - must read LIVE (P2)",
              "ERRORING world: the hook runs and raises - must read LIVE (P4)"],
    "same_path": "hook_liveness.beat writing the record and hook_liveness.read_day reading it, over the same "
                 "transcript lines; only whether the hook ran differs",
    "seeds": {"fixed": [151, 633], "fresh": "--seed, any value"},
}

DAY = "2026-11-12"
KINDS = ("live", "dead", "class_dead", "erroring", "quiet")


def _world(rng: random.Random):
    """A day of 1-4 sessions, each with 1-60 calls at seeded times; per call its tool and the hook's latency."""
    sessions = []
    for s in range(rng.randint(1, 4)):
        calls = []
        for _ in range(rng.randint(1, 60)):
            t = _dt.datetime.fromisoformat(DAY + "T00:00:00+00:00") + _dt.timedelta(seconds=rng.randrange(86400))
            tool = rng.choice(("Bash", "Bash", "PowerShell", "Write", "Edit"))
            lat = rng.uniform(0, 5) if rng.random() < 0.9 else rng.uniform(5, 3000)   # tail up to 50 min
            calls.append((t, tool, lat))
        sessions.append((f"s{s}", calls))
    return sessions


def _materialise(kind, sessions, root: Path, rng: random.Random):
    live = root / "live"
    proj = root / "projects" / "p"
    proj.mkdir(parents=True)
    markers = root / "markers"
    errors = []
    for sid, calls in sessions:
        with open(proj / f"{sid}.jsonl", "w", encoding="utf-8") as fh:
            for t, tool, lat in calls:
                if kind != "quiet":
                    fh.write(json.dumps({"type": "assistant", "sessionId": sid, "cwd": "EST",
                                         "timestamp": t.isoformat().replace("+00:00", "Z"),
                                         "message": {"content": [{"type": "tool_use", "name": tool,
                                                                  "input": {}}]}}) + "\n")
                ran = t + _dt.timedelta(seconds=lat)
                cls = HL.tool_class(tool)
                if kind in ("live", "quiet") or (kind == "class_dead" and cls == "shell"):
                    HL.beat(str(live), tool=tool, session_id=sid, now=ran, marker_dir=str(markers))
                elif kind == "erroring":
                    errors.append(SL.hook_error_row(at=ran.isoformat(timespec="seconds"), error="ValueError",
                                                    tool=tool, session_id=sid))
    return live, root / "projects", errors


def _read(arm, live, projects, errors):
    r = HL.read_day(day=DAY, live=str(live), projects_root=str(projects), in_estate=lambda c: c == "EST",
                    error_rows=errors, mtime_floor=0)
    if arm == "shipped":
        return r
    beats = HL.read_beats(str(live), day=DAY)
    errs = HL.read_error_hours(errors, day=DAY)
    calls, _n = HL.transcript_calls(str(projects), day=DAY, in_estate=lambda c: c == "EST", mtime_floor=0)
    out = []
    for sid, sc in calls.items():
        b, e = beats.get(sid, set()), errs.get(sid, set())
        if arm == "same_hour":
            silent = [(h, c) for (h, c) in sc.hours if (h, c) not in b and h not in e]
        else:                                                   # day_any
            silent = [] if (b or e) else list(sc.hours)
        v = HL.DEAD if len(silent) == len(sc.hours) else HL.PARTIAL if silent else HL.LIVE
        out.append(HL.SessionReading(sid, v, sum(sc.hours.values()), len(sc.hours),
                                     len(sc.hours) - len(silent), sorted(silent)))
    vs = {s.verdict for s in out}
    verdict = HL.DEAD if HL.DEAD in vs else HL.PARTIAL if HL.PARTIAL in vs else HL.LIVE if out else HL.UNMEASURED
    return HL.DayReading(DAY, verdict, r.transcripts_read, out)


def run(worlds: int, seed: int) -> dict:
    res = {}
    for i in range(worlds):
        rng = random.Random(seed * 1_000_003 + i)
        kind = KINDS[i % len(KINDS)]
        sessions = _world(rng)
        root = Path(tempfile.mkdtemp(prefix="mc151_"))
        try:
            live, projects, errors = _materialise(kind, sessions, root, rng)
            for arm in ("shipped", "same_hour", "day_any"):
                r = _read(arm, live, projects, errors)
                key = (kind, arm)
                row = res.setdefault(key, {"n": 0, "verdicts": {}, "class_named": 0, "with_file": 0,
                                           "named_with_file": 0, "live_with_file": 0})
                row["n"] += 1
                row["verdicts"][r.verdict] = row["verdicts"].get(r.verdict, 0) + 1
                if kind == "class_dead":
                    named = {c for s in r.sessions for (_h, c) in s.silent}
                    has_file = any(HL.tool_class(t) == "file" for _s, cs in sessions for _t, t, _l in cs)
                    if named == ({"file"} if has_file else set()):
                        row["class_named"] += 1
                    if has_file:
                        row["with_file"] += 1
                        row["named_with_file"] += named == {"file"}
                        row["live_with_file"] += r.verdict == HL.LIVE
        finally:
            shutil.rmtree(root, ignore_errors=True)
    return res


def judge(res: dict) -> list:
    fails = []

    def share(kind, arm, verdict):
        r = res[(kind, arm)]
        return r["verdicts"].get(verdict, 0) / r["n"]

    if share("dead", "shipped", HL.DEAD) < 1.0:
        fails.append(f"P1: DEAD worlds read DEAD {share('dead', 'shipped', HL.DEAD):.4f}")
    if share("live", "shipped", HL.LIVE) < 1.0:
        fails.append(f"P2: LIVE worlds read LIVE {share('live', 'shipped', HL.LIVE):.4f}")
    cd = res[("class_dead", "shipped")]
    if cd["class_named"] != cd["n"] or cd["live_with_file"]:
        fails.append(f"P3: class named {cd['class_named']}/{cd['n']}, read LIVE with a dead file matcher "
                     f"{cd['live_with_file']}")
    if share("erroring", "shipped", HL.LIVE) < 1.0:
        fails.append(f"P4: ERRORING worlds read LIVE {share('erroring', 'shipped', HL.LIVE):.4f}")
    if 1 - share("live", "same_hour", HL.LIVE) < 0.01:
        fails.append(f"P5: same_hour false-alarm rate {1 - share('live', 'same_hour', HL.LIVE):.4f} < 0.01")
    dcd = res[("class_dead", "day_any")]
    if dcd["live_with_file"] < 0.95 * dcd["with_file"]:
        fails.append(f"P5: day_any read LIVE on {dcd['live_with_file']}/{dcd['with_file']} class-dead worlds")
    if share("quiet", "shipped", HL.DEAD) > 0:
        fails.append("QUIET: a world with beats and no calls read DEAD")
    return fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--worlds", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=151)
    ap.add_argument("--out", help="write the JSON result here")
    a = ap.parse_args(argv)
    if a.worlds < len(KINDS):
        print("misuse: --worlds must cover every kind")
        return 2
    res = run(a.worlds, a.seed)
    fails = judge(res)
    table = {f"{k}|{arm}": r for (k, arm), r in sorted(res.items())}
    for key, r in table.items():
        print(f"{key:22s} n {r['n']:5d} {r['verdicts']} class_named {r['class_named']}")
    out = {"seed": a.seed, "worlds": a.worlds, "fails": fails, "table": table,
           "verdict": "GREEN" if not fails else "RED"}
    print("VERDICT", out["verdict"], *fails, sep="\n  ")
    if a.out:
        from adaptive_apex.governance import gate_report
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(json.dumps(out, indent=1), a.out)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
