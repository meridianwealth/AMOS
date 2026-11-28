"""Gate for F140 / CL-572, CL-573: a close queued and cheaper must read exactly as a close did.

    py -3.14 scripts/mc_cl572_close_queue.py                     # the gate
    py -3.14 scripts/mc_cl572_close_queue.py --seed N            # a fresh seed instead
    py -3.14 scripts/mc_cl572_close_queue.py --plant NAME        # one plant; RED is success
    py -3.14 scripts/mc_cl572_close_queue.py --size              # prints the sizing table and the rule's choice

THE GAP (R3). A close held its session for hours, reran every selected gate on both sides though its
reading uses a base verdict only for a gate failing at the head, reran other clusters' gates, and
kept nothing if it was killed.

PRE-REGISTERED before the first run (research/R-F140-close-cost.md section 4).
  I1 BASE_READING  over random verdicts, rulings and attributions, the REAL `read_fold_gates` reads the same
                   with every base verdict as with the base of only the gates `_base_selection` keeps
  I2 NONE_UNREAD   in random worlds of commits and clusters, REAL `own_commits`: every commit is read by
                   some close, counting a closed cluster only if it closed on or after that commit
  I3 NEVER_LOST    in a seeded arena of kills, torn rows and dead runners over the REAL `tick`: every job ends
                   once, at most `cap` run at once, no job runs past `MAX_ATTEMPTS`, and a verdict the
                   close printed is read as that verdict even if the runner was dead when it ended
  I4 RESUME        kill the REAL `run_gates` part way: the REAL `gate_verdicts.split` re-runs only what has no
                   GREEN on record, so a RED is never read back as passed
  I5 QUIET         the REAL `gate_slot` over a long wait prints when the holder changes and otherwise at
                   most once per `WAIT_QUIET_S`, at least ten times fewer than a line a minute
PLANTS, each of which must turn its invariant RED: base-of-greens (I1), closed-counts-as-cover (I2),
cap-ignored, exit-code-only and retry-forever (I3), record-at-side-end (I4), line-every-minute (I5).

SIZING. A discrete simulation of one week's closes on the measured figures in `CLOSES`, `PLAIN_S` and the
budgets (section 5). RULE, fixed before running it: the smallest `CLOSE_SLOTS` such that no larger
value improves the p95 time from submit to verdict by more than twice the seed-to-seed sd.
*(Dated note, 2026-11-06: at four gate slots this rule reads 1, and `CLOSE_SLOTS` stays 2 as a stated override.
Two closes beat one on 20 of 20 seeds by 5.1 h on average, so the rule's noise test is too blunt. Section 5.)*
"""
from __future__ import annotations

import argparse
import contextlib
import heapq
import json
import random
import statistics
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import close_queue as CQ          # noqa: E402
from adaptive_apex.governance import gate_slots as GS           # noqa: E402
from adaptive_apex.governance import gate_verdicts as GV        # noqa: E402
from adaptive_apex.governance import handoff_check as HC        # noqa: E402
from adaptive_apex.governance import release_gates as RG        # noqa: E402

SEEDS = (11, 23, 47)
PLANTS = ("base-of-greens", "closed-counts-as-cover", "cap-ignored", "exit-code-only", "retry-forever",
          "record-at-side-end", "line-every-minute")
VERDICTS = (RG.GREEN, RG.RED, RG.TIMEOUT, RG.ERROR)

#: Measured 2026-11-06, read-only: (gates selected by the cluster's own commits, gates selected by the
#: session's whole range, test files selected) for ten clusters on the board.
CLOSES = ((159, 164, 764), (47, 164, 100), (50, 162, 100), (160, 162, 764), (48, 141, 764),
          (100, 100, 54), (105, 105, 331), (2, 285, 12), (282, 282, 764), (50, 50, 197))
#: Twenty quantiles of a plain gate's seconds over 216 gates in the saved F103, F47 and F16 closes.
PLAIN_S = (0, 0, 0, 1, 2, 4, 4, 8, 13, 18, 26, 44, 69, 91, 130, 193, 228, 291, 429, 891)
#: Of 227 gates seen in those closes 34 were ever not GREEN, some from the machine stop; read as 10% a close.
FAILING_SHARE = 0.10
#: About 40 minutes for the whole suite at 8 workers (F103, 2026-11-06), scaled by files selected.
SUITE_HOURS = 0.7
#: The hand-off closes run a week, W43 to W45 of the transcripts: 40 to 57.
CLOSES_PER_WEEK = 50


# ---------------------------------------------------------------- I1
def i1_base_reading(rng: random.Random, plant: str = "") -> list:
    bad = []
    for _ in range(400):
        gates = [f"scripts/mc_{i}.py" for i in range(rng.randint(1, 8))]
        head = {g: {"verdict": rng.choice(VERDICTS)} for g in gates}
        base = {g: {"verdict": rng.choice(VERDICTS)} for g in gates}
        accepted = {g: ("R-X", 1) for g in gates if rng.random() < 0.2}
        attribution = {g: {"verdict": rng.choice((HC.NOT_FOLD, HC.FOLD, HC.UNATTRIBUTED)), "pairs": []}
                       for g in gates if rng.random() < 0.3}
        sel = {"gates": {g: ["m"] for g in gates}}
        with contextlib.redirect_stdout(None):
            kept = HC._base_selection(sel, head)["gates"]
        if plant == "base-of-greens":
            kept = {g: 1 for g in gates if head[g]["verdict"] == RG.GREEN}
        lean = {g: base[g] for g in gates if g in kept}
        try:
            full = HC.read_fold_gates(gates, head, base, {}, accepted, attribution)
            cut = HC.read_fold_gates(gates, head, lean, {}, accepted, attribution)
        except Exception as e:                                  # noqa: BLE001
            bad.append(f"read raised {e!r}")
            continue
        keys = ("blocks", "named", "green", "accepted", "peer", "stale_accepted")
        if full[0] != cut[0] or any(full[2][k] != cut[2][k] for k in keys):
            bad.append(f"reading differs: {[(k, full[2][k], cut[2][k]) for k in keys if full[2][k] != cut[2][k]][:1]}")
    return bad[:3]


# ---------------------------------------------------------------- I2
def i2_none_unread(rng: random.Random, plant: str = "") -> list:
    bad = []
    for _ in range(300):
        n = rng.randint(2, 5)
        clusters = [{"cluster": f"F{i}-X", "rows": [f"CL-{100 + i}"], "files": [f"f{i}.py"],
                     "closed_on": rng.choice((None, None, f"2026-11-{rng.randint(1, 9):02d}"))} for i in range(n)]
        commits = []
        for k in range(rng.randint(1, 8)):
            words = rng.sample([f"F{i}" for i in range(n)] + ["F999", "CL-100", "CL-101"], rng.randint(0, 2))
            commits.append({"sha": f"c{k}", "message": " ".join(words) + " /", "day": f"2026-11-{rng.randint(1, 9):02d}",
                            "paths": rng.sample([f"f{i}.py" for i in range(n)] + ["z.py"], rng.randint(0, 2))})
        read_by = {c["sha"]: [] for c in commits}
        for me in clusters:
            others = [{**o} for o in clusters if o is not me]
            if plant == "closed-counts-as-cover":
                others = [{**o, "closed_on": None} for o in others]
            keep, _aside = HC.own_commits(me["cluster"], me["rows"], me["files"], commits, others)
            for c in commits:
                # a CLOSED cluster's close already happened, and read only what had landed by then
                landed = me["closed_on"] is None or c["day"] <= me["closed_on"]
                if c["sha"] in keep and landed:
                    read_by[c["sha"]].append(me["cluster"])
        for c in commits:
            if not read_by[c["sha"]] and any(o["closed_on"] is None for o in clusters):
                bad.append(f"commit {c} is read by no close of {clusters}")
    return bad[:3]


# ---------------------------------------------------------------- I3
class Arena:
    """Fake processes the REAL `tick` drives. Everything it may know lives in the record."""

    def __init__(self, rng, plant=""):
        self.rng, self.plant = rng, plant
        self.procs = {}
        self.next_pid = 100
        self.clock = 0
        self.max_running = 0

    def now(self):
        self.clock += 1
        return f"2026-11-06T{self.clock:08d}Z"

    def start(self, job):
        self.next_pid += 1
        verdict = self.rng.choice(("CLOSED F1 (s, d); the nightly\n", "NOT CLOSED: F1 stays OPEN\n", "", "REFUSED: x\n"))
        self.procs[self.next_pid] = {"left": self.rng.randint(1, 6), "text": f"HANDOFF CHECK {job.cluster}: x\n{verdict}"}
        return {"pid": self.next_pid, "create_time": 1.0, "output": str(self.next_pid)}

    def step(self):
        for p in self.procs.values():
            p["left"] -= 1
            if self.rng.random() < 0.05:                # the process is killed: its output stops where it was
                p["left"] = -1
                p["text"] = p["text"].splitlines()[0] + "\n"

    def alive(self, job):
        return self.procs.get(job.pid, {"left": -1})["left"] > 0

    def output(self, job):
        return self.procs.get(job.pid, {"text": ""})["text"]


def i3_never_lost(rng: random.Random, plant: str = "") -> list:
    bad = []
    keep = CQ.MAX_ATTEMPTS, CQ.read_outcome
    if plant == "retry-forever":
        CQ.MAX_ATTEMPTS = 10 ** 6
    if plant == "exit-code-only":
        CQ.read_outcome = lambda text: (CQ.DIED, [])
    try:
        for _world in range(40):
            with tempfile.TemporaryDirectory() as td:
                path = Path(td) / "q.jsonl"
                ar = Arena(rng, plant)
                cap = rng.randint(1, 3)
                n = rng.randint(1, 7)
                for i in range(n):
                    CQ.submit(path, cluster=f"F{i}-X", session="s", owner="s", state="OPEN", at_head="h",
                              t=ar.now(), preflight=())
                for _tick in range(400):
                    if rng.random() < 0.1:              # a dead runner: nothing ticks, the closes go on
                        ar.step()
                        continue
                    if rng.random() < 0.05:             # a hard stop leaves a NUL tail on the record
                        with open(path, "ab") as fh:
                            fh.write(b"\x00" * 8)
                    use = 10 ** 6 if plant == "cap-ignored" else cap
                    left = CQ.tick(path, alive=ar.alive, start=ar.start, read_output=ar.output, now=ar.now, cap=use)
                    jobs = CQ.fold(CQ.read(path))
                    run = sum(j.state == CQ.RUNNING for j in jobs.values())
                    if run > cap:
                        bad.append(f"I3 {run} running over cap {cap}")
                    if not left:
                        break
                    ar.step()
                jobs = CQ.fold(CQ.read(path))
                if len(jobs) != n:
                    bad.append(f"I3 {len(jobs)} of {n} jobs on the record: a torn row lost a job")
                for j in jobs.values():
                    if j.state != CQ.DONE:
                        bad.append(f"I3 {j.id} never ended: {j.state} after {j.attempts} runs")
                    if j.attempts > keep[0]:
                        bad.append(f"I3 {j.id} ran {j.attempts} times")
                    verdict = ar.output(j)
                    if j.state == CQ.DONE and "CLOSED F1" in verdict and j.outcome != CQ.CLOSED:
                        bad.append(f"I3 {j.id} printed CLOSED and reads {j.outcome}")
    finally:
        CQ.MAX_ATTEMPTS, CQ.read_outcome = keep
    return bad[:3]


# ---------------------------------------------------------------- I4
class _Killed(BaseException):
    pass


def i4_resume(rng: random.Random, plant: str = "") -> list:
    bad = []
    for _ in range(25):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            names = [f"scripts/mc_g{i}.py" for i in range(rng.randint(3, 12))]
            (root / "scripts").mkdir()
            for g in names:
                (root / g).write_text("import sys\ndef main():\n    return 1\nsys.exit(main())\n", encoding="utf-8")
            record = root / "rec.jsonl"
            kill_at = rng.randint(1, len(names))
            verdicts = {g: rng.choice((0, 0, 1)) for g in names}
            done = []

            def runner(argv, cwd, budget):
                if len(done) >= kill_at:
                    raise _Killed()
                done.append(argv[1])
                return {"rc": verdicts[argv[1]], "seconds": 1.0, "out": ""}

            def read_blob(_c, g):
                return (root / g).read_bytes()

            finished = []

            def on_result(g, res):
                finished.append((g, res))
                if plant != "record-at-side-end":
                    GV.write(GV.rows_for({g: res}, commit="c1", on="2026-11-06", side="head", read_blob=read_blob,
                                         signal=RG.signal_of), path=record)

            sel = {"gates": {g: ["m"] for g in names}}
            with contextlib.redirect_stdout(None):
                try:
                    RG.run_gates(root, sel, python="py", on="2026-11-06", runner=runner, workers=1, on_result=on_result)
                except _Killed:
                    pass
            rows = GV.read(record) if record.exists() else []
            todo, reused = GV.split(sel, commit="c1", on="2026-11-06", side="head", read_blob=read_blob,
                                    signal=RG.signal_of, declared=(), rows=rows)
            for g, _res in finished:
                if verdicts[g] == 0 and g not in reused:
                    bad.append(f"I4 {g} finished GREEN before the kill and is run again")
            for g in reused:
                if verdicts[g] != 0:
                    bad.append(f"I4 {g} RED is read back as passed")
    return bad[:3]


# ---------------------------------------------------------------- I5
def i5_quiet(_rng: random.Random, plant: str = "") -> list:
    from adaptive_apex.governance.locked_append import _lock, _unlock
    bad = []
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        d.mkdir(exist_ok=True)
        fh = open(d / "slot-0.lock", "a+b")
        _lock(fh)
        GS._write_holder(d, 0, "gate-a")
        lines = []
        t = {"now": 0.0}
        hours = 3 * 3600.0

        def clock():
            return t["now"]

        def say(line):
            lines.append(line)

        real_sleep = GS.time.sleep

        def fake_sleep(_s):
            t["now"] += 60.0
            if t["now"] == 3600.0:                      # the holder changes once, an hour in
                GS._write_holder(d, 0, "gate-b")
            if t["now"] >= hours:
                _unlock(fh)
                fh.close()

        GS.time.sleep = fake_sleep
        try:
            quiet = 0.0 if plant == "line-every-minute" else GS.WAIT_QUIET_S
            with GS.gate_slot(d, cap=1, label="w", poll=60.0, say=say, line_every=60.0, clock=clock, quiet_every=quiet):
                pass
        finally:
            GS.time.sleep = real_sleep
        every_minute = int(hours / 60)
        if not lines:
            bad.append("I5 a three-hour wait printed nothing")
        if len(lines) * 10 > every_minute:
            bad.append(f"I5 {len(lines)} lines over {every_minute} minutes")
        if not any("gate-b" in ln for ln in lines):
            bad.append("I5 the holder change was never said")
    return bad


# ---------------------------------------------------------------- sizing
def _one_close(rng: random.Random, world: str) -> dict:
    own, whole, tests = rng.choice(CLOSES)
    n = own if world == "new" else whole
    budgets = sorted(RG.GATE_BUDGETS_S.values())
    share = 11 / 124                                    # budgeted gates among those a data-module change selects
    head_b = [rng.choice(budgets) / RG.BUDGET_MULTIPLE for _ in range(sum(rng.random() < share for _ in range(n)))]
    plain = sum(rng.choice(PLAIN_S) for _ in range(n - len(head_b)))
    if world == "new":
        side_b = [b for b in head_b if rng.random() < FAILING_SHARE]
        plain += plain * FAILING_SHARE
    else:
        side_b = list(head_b)
        plain *= 2
    return {"t": 3600 * (0.05 + SUITE_HOURS * tests / 764), "plain": plain / 3.0, "budgeted": head_b + side_b}


def _week(cap: int, seed: int, world: str, weeks: int = 6) -> float:
    """p95 hours from submit to verdict. Budgeted gates share the slots across all closes; each close's
    other work runs beside them at its own workers, and a close ends when both are done."""
    rng = random.Random(seed)
    span = 7 * 24 * 3600.0
    arrivals = sorted(rng.uniform(0, span * weeks) for _ in range(CLOSES_PER_WEEK * weeks))
    running = 0
    events, slots, seq = [], [0.0] * RG.BUDGETED_CONCURRENCY, 0
    times = []
    heapq.heapify(events)
    for a in arrivals:
        heapq.heappush(events, (a, seq, "arrive", a))
        seq += 1
    backlog = []
    while events:
        now, _s, kind, x = heapq.heappop(events)
        if kind == "arrive":
            backlog.append(x)
        elif kind == "done":
            running -= 1
            times.append(now - x)
        while backlog and running < cap:
            t0 = backlog.pop(0)
            running += 1
            c = _one_close(rng, world)
            start = now + c["t"]
            end = start + c["plain"]
            for b in c["budgeted"]:
                i = min(range(len(slots)), key=slots.__getitem__)
                begin = max(slots[i], start)
                slots[i] = begin + b
                end = max(end, slots[i])
            heapq.heappush(events, (end, seq, "done", t0))
            seq += 1
    times.sort()
    return times[int(0.95 * (len(times) - 1))] / 3600.0


def sizing(seeds=range(20)) -> dict:
    table = {}
    for world in ("old", "new"):
        for cap in (1, 2, 3, 4, 6):
            xs = [_week(cap, s, world) for s in seeds]
            table[(world, cap)] = (statistics.mean(xs), statistics.pstdev(xs))
    choice = None
    for cap in (1, 2, 3, 4, 6):
        mean, sd = table[("new", cap)]
        if all(mean - table[("new", c)][0] <= 2 * max(sd, table[("new", c)][1]) for c in (1, 2, 3, 4, 6) if c > cap):
            choice = cap
            break
    return {"table": table, "choice": choice}


# ---------------------------------------------------------------- the gate
CHECKS = (("I1", i1_base_reading, ("base-of-greens",)), ("I2", i2_none_unread, ("closed-counts-as-cover",)),
          ("I3", i3_never_lost, ("cap-ignored", "exit-code-only", "retry-forever")),
          ("I4", i4_resume, ("record-at-side-end",)), ("I5", i5_quiet, ("line-every-minute",)))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--size", action="store_true")
    a = ap.parse_args(argv)
    if a.size:
        s = sizing()
        for (world, cap), (m, sd) in sorted(s["table"].items()):
            print(f"{world} closes at once {cap}: p95 submit to verdict {m:7.1f} h (sd {sd:.1f})")
        print(f"RULE chooses CLOSE_SLOTS = {s['choice']}; the module has {CQ.CLOSE_SLOTS}")
        return 0
    red = 0
    for seed in ([a.seed] if a.seed is not None else SEEDS):
        for name, fn, plants in CHECKS:
            if a.plant and a.plant not in plants:
                continue
            bad = fn(random.Random(seed), a.plant or "")
            print(f"seed {seed} {name}: {'RED ' + json.dumps(bad[:2], default=str)[:400] if bad else 'GREEN'}")
            red += bool(bad)
    print("RED" if red else "GREEN")
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
