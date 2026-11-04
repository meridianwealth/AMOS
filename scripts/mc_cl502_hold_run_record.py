"""CL-502 gate: is every hold judgement the premium stage makes placed in a
run and in time, and is every one the record holds explained, however the
run ends?

PRE-REGISTRATION (written 2026-11-03 before the first run; any change after it
is recorded in research/R-CL502-hold-run-record.md section 6 with its reason).

Each world is one creation-loop sweep over 1 to 5 daily instruments through
the REAL `PremiumStage` (adaptive_apex/research/premium_stage.py), with an
armed `loop_record.RunRecord`, a temporary pool, stores and journal, and one
pre-CL-502 hold row (no `batch_id`, no `record`, the 2026-10-29 shape) seeded
with its resolved trial. The hold NOMINATOR and JUDGE are stubbed (the
nominator always nominates; the judge returns the world's drawn PASS or FAIL):
this gate measures the RECORD, and neither function's verdict enters any
invariant. One event per world, on one drawn instrument:

  NONE            40%
  KILL at one of  after_intent, after_register, in_judge, after_resolve,
                  before_append (10% each): the process dies there — the
                  record is DISARMED first, so nothing after the point reaches
                  the journal, exactly as a killed process — and a SECOND run
                  arms (recovering the dead run) and observes the instruments
                  the first never reached
  RAISE           10%: the judge raises; the loop's guard catches it and the
                  sweep continues, as `loop_background` does

Invariants on the SHIPPED code:
  V1  every hold judgement the pool holds has a status other than
      OPEN_UNEXPLAINED and OPEN_INTENT after the second run's recovery
      (`judgement_record.reconcile`): explained, whatever the event.
      AMENDMENT 2 (after the first full run; note section 6): plant P5 read
      GREEN, because recovery files an unjournaled raise as ABANDONED — an
      explanation, but the wrong one. V1 now also requires the drawn
      instrument's judgement to read EXACTLY the status its event implies
      (ROW; OPEN_RAISED with cause HoldRouteMisuse; OPEN_ABANDONED after a
      kill at or after registration and before the resolve; SUMMARY_ONLY
      after the resolve; absent after a kill before registration).
  V2  every hold row the shipped stage writes carries `batch_id` and
      `record`; the record's `run_id` is the writing run's, its
      `judge_start_seq` joins a `judge_start` event of the same batch and run,
      `t_start` <= `t_end`, `duration_s` equals their difference, and
      `data_as_of` is the newest bar the judge read (the last holdout date).
  V3  the reader never raises, reads the seeded pre-CL-502 row as ROW, and
      its hold count equals the pool's resolved hold judgements.
  V4  the timing judge's journal is UNCHANGED: on six scenarios (pass, fail,
      raise, row None, row not a dict, empty series) the shipped decorator
      writes the same journal rows and the same row `record` as the pre-fold
      `loop_record` (pinned at commit 2eac2987, read through git show) under
      one pinned clock, and a raise propagates from both.
  V5  unarmed: the same worlds with the record unarmed write no journal and
      no `record` key.

Comparison (reported, not an invariant): the PRE-FOLD stage on the same
worlds, read by the shipped reader — how many hold judgements it leaves
OPEN_UNEXPLAINED, how many rows carry no record — and how many worlds the
pre-fold reader raises on.

Plants (each a deliberately broken copy; each must read RED on at least one
invariant, which proves the check can fire):
  P1  the intent written AFTER registration (at the end or the raise)  (V1)
  P2  the row's `record` dropped                                       (V2)
  P3  the reader keyed on `batch_id` alone (pre-fold `_rows`)          (V3)
  P4  `data_as_of` not carried into the record                         (V2)
  P5  a raise not journaled                                            (V1)

N_WORLDS 600, seed 502, chosen a priori: every (event, point) cell is drawn
about 60 times, enough that a cell which fails at all fails visibly.

Prints only; writes no record (a gate, not a measurement store).
"""
from __future__ import annotations

import contextlib
import datetime as dt
import importlib.util
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import types
from pathlib import Path

REPO = str(Path(__file__).resolve().parents[1])
sys.path.insert(0, REPO)

from adaptive_apex.data_vendors import market_data as md  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.research import hold_route as hr  # noqa: E402
from adaptive_apex.research import judgement_record as jr  # noqa: E402
from adaptive_apex.research import loop_record as lr  # noqa: E402
from adaptive_apex.research import premium_stage as ps  # noqa: E402
from adaptive_apex.research import trial_registry as tr  # noqa: E402

PRE_FOLD_COMMIT = "2eac29876a58d5b22ee29202467265b5104b2983"
N_WORLDS = 600
SEED = 502
POINTS = ("after_intent", "after_register", "in_judge", "after_resolve",
          "before_append")


class Killed(BaseException):
    """A planted process death."""


# ------------------------------------------------------------- copies

def _git_show(path: str) -> str:
    return subprocess.run(["git", "-C", REPO, "show", f"{PRE_FOLD_COMMIT}:{path}"],
                          capture_output=True, text=True, encoding="utf-8",
                          check=True, env=git_env.scrubbed()).stdout


def _load_copy(name: str, source: str) -> types.ModuleType:
    spec = importlib.util.spec_from_loader(f"adaptive_apex.research.{name}", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "adaptive_apex.research"
    exec(compile(source, f"<{name}>", "exec"), mod.__dict__)
    return mod


@contextlib.contextmanager
def patched(*triples):
    saved = [(o, a, getattr(o, a)) for o, a, _ in triples]
    try:
        for o, a, v in triples:
            setattr(o, a, v)
        yield
    finally:
        for o, a, v in reversed(saved):
            setattr(o, a, v)


# ------------------------------------------------------------- worlds

def _series(n, drift, y0=2010):
    out, v = [], 100.0
    for k in range(n):
        v *= math.exp(drift + (0.01 if k % 2 else -0.01))
        out.append((f"{y0 + k // 200}-{1 + (k % 200) // 28:02d}-{1 + (k % 200) % 28:02d}",
                    float(f"{v:.6f}")))
    return out


def draw_world(rng: random.Random, w: int) -> dict:
    n = rng.randint(1, 5)
    insts = [{"sym": f"W{w}I{k}.US", "pass": rng.random() < 0.3,
              "n": rng.choice((240, 320, 400)), "drift": rng.choice((0.002, 0.004))}
             for k in range(n)]
    u = rng.random()
    if u < 0.4:
        event = ("none", None)
    elif u < 0.9:
        event = ("kill", POINTS[int((u - 0.4) / 0.1)])
    else:
        event = ("raise", None)
    return {"insts": insts, "event": event, "at": rng.randrange(n)}


class FakeClock:
    def __init__(self):
        self.t = dt.datetime(2026, 11, 3, 0, 0, tzinfo=dt.timezone.utc)

    def __call__(self):
        self.t += dt.timedelta(milliseconds=7)
        return self.t


def seed_legacy(d: Path) -> None:
    pool = d / "pool.jsonl"
    tid = "HOLD-LEGACY.US-1d"
    tr.register(pool, tr.Trial(trial_id=tid, date="2026-10-29",
                               trial_type=tr.TrialType.EPISODE,
                               instrument_bar_size="LEGACY.US 1d",
                               basis="the 2026-10-29 hold row shape, seeded"))
    tr.resolve(pool, tid, date="2026-10-29",
               result_summary="hold judge PASS; g2=1.0000; final PASS")
    with (d / "passes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"strategy_id": tid, "judgement": "PASS",
                             "final_pass": True, "route": "hold-premium"}) + "\n")


def run_world(world, d: Path, *, stage_mod, armed=True, plant=None) -> dict:
    """Run one world into directory `d`; return what the invariants read."""
    d.mkdir(parents=True, exist_ok=True)
    seed_legacy(d)
    events_path = d / lr.EVENTS_BASENAME
    state = {"cur": None, "rec": None}
    kind, point = world["event"]
    at_sym = world["insts"][world["at"]]["sym"]

    def armed_kill(here):
        if kind == "kill" and point == here and state["cur"] == at_sym:
            if state["rec"] is not None:
                state["rec"].armed = False
            raise Killed(here)

    real_register, real_resolve = hr.register_nomination, tr.resolve
    real_append = stage_mod.PremiumStage._append

    def register(pool_path, **kw):
        armed_kill("after_intent")
        out = real_register(pool_path, **kw)
        armed_kill("after_register")
        return out

    def judge(dev, held, **kw):
        armed_kill("in_judge")
        if kind == "raise" and state["cur"] == at_sym:
            raise hr.HoldRouteMisuse("planted raise")
        p = next(i["pass"] for i in world["insts"] if i["sym"] == state["cur"])
        return {"judgement": "PASS" if p else "FAIL", "g2_creation_score": 1.0,
                "final_pass": p, "judgement_reason": "gate stub"}

    def resolve(pool_path, tid, **kw):
        out = real_resolve(pool_path, tid, **kw)
        if tid.startswith("HOLD-") and not tid.startswith("HOLD-SCREEN-"):
            armed_kill("after_resolve")
        return out

    def append(self, path, row):
        if str(row.get("strategy_id", "")).startswith("HOLD-"):
            armed_kill("before_append")
        return real_append(self, path, row)

    runs, written = [], []
    remaining = list(world["insts"])
    run_no = 0
    with patched((hr, "register_nomination", register), (hr, "judge_hold", judge),
                 (hr, "nominate_hold", lambda r: (True, 0.9, "gate nomination")),
                 (tr, "resolve", resolve), (stage_mod.PremiumStage, "_append", append)):
        while remaining:
            run_no += 1
            rid = f"bg-gate-{run_no}"
            rec = lr.RunRecord(lambda: events_path, run_id=rid)
            if armed:
                rec.arm(alive=lambda start: False, pid=1000 + run_no,
                        create_time=0.0)
            state["rec"] = rec
            kw = dict(pool_path=d / "pool.jsonl", passes_path=d / "passes.jsonl",
                      failures_path=d / "failures.jsonl",
                      bucket_record=d / "bucket.jsonl", run_on="2026-11-03",
                      seed=1, bucket_of={}, log=lambda *_: None,
                      asset_class_of=lambda s: hr.EQUITY)
            if stage_mod is ps:
                kw["record_fn"] = lambda rec=rec: rec
            st = stage_mod.PremiumStage(**kw)
            runs.append(rid)
            died = False
            while remaining:
                inst = remaining.pop(0)
                state["cur"] = inst["sym"]
                s = _series(inst["n"], inst["drift"])
                try:
                    row = st.observe(sym=inst["sym"], interval="1d", series=s,
                                     labels={x for x, _ in s}, cost=0.002)
                    if isinstance(row, dict) and row.get("strategy_id"):
                        written.append((rid, row, s[-1][0]))
                except Killed:
                    died = True
                    break
                except hr.HoldRouteMisuse:
                    continue                    # the loop's guard
            if not died:
                break
            kind = "done"                       # the event happens once
        if armed:                               # a final arm: recovery reads all
            last = lr.RunRecord(lambda: events_path, run_id=f"bg-gate-{run_no + 1}")
            last.arm(alive=lambda start: False, pid=9999, create_time=0.0)
    return {"runs": runs, "written": written, "dir": d}


# ------------------------------------------------------------- invariants

def read_state(d: Path, reader=jr):
    return reader.reconcile(pool=d / "pool.jsonl", passes=d / "passes.jsonl",
                            failures=d / "failures.jsonl",
                            events=d / lr.EVENTS_BASENAME,
                            **({"bucket_record": d / "bucket.jsonl"}
                               if reader is jr else {}))


#: amendment 2: the status the drawn instrument's hold judgement must read,
#: by its event (absent: the pool never registered it).
EXPECTED = {("none", None): jr.ROW, ("raise", None): jr.OPEN_RAISED,
            ("kill", "after_intent"): None,
            ("kill", "after_register"): jr.OPEN_ABANDONED,
            ("kill", "in_judge"): jr.OPEN_ABANDONED,
            ("kill", "after_resolve"): jr.SUMMARY_ONLY,
            ("kill", "before_append"): jr.SUMMARY_ONLY}


def check_world(res, world=None) -> dict:
    d = res["dir"]
    bad = {"V1": 0, "V2": 0, "V3": 0}
    try:
        rec = read_state(d)
    except Exception:                                      # noqa: BLE001
        bad["V3"] += 1
        return bad
    holds = {b: r for b, r in rec.items() if r.get("judge") == jr.HOLD}
    for b, r in holds.items():
        if r["status"] in (jr.OPEN_UNEXPLAINED, jr.OPEN_INTENT):
            bad["V1"] += 1
    if world is not None:                       # amendment 2: V1, exactly
        tid = hr.trial_id(world["insts"][world["at"]]["sym"], "1d")
        want = EXPECTED[world["event"]]
        got = rec.get(tid, {}).get("status")
        if got != want:
            bad["V1"] += 1
        elif want == jr.OPEN_RAISED and rec[tid].get("cause") != "HoldRouteMisuse":
            bad["V1"] += 1
    if rec.get("HOLD-LEGACY.US-1d", {}).get("status") != jr.ROW:
        bad["V3"] += 1
    pool = [t for t in tr.read(d / "pool.jsonl")
            if jr.judge_of(t.trial_id, t.trial_type) == jr.HOLD and t.is_resolved]
    if jr.counts(rec)["by_judge"].get("hold", {}).get("answered") != len(pool):
        bad["V3"] += 1
    ev = lr.read_events(d / lr.EVENTS_BASENAME)
    starts = {(e.get("run_id"), e.get("seq")): e for e in ev
              if e.get("event") == "judge_start"}
    for rid, row, last in res["written"]:
        r = row.get("record")
        ok = isinstance(r, dict) and row.get("batch_id") == row["strategy_id"]
        if ok:
            s = starts.get((r.get("run_id"), r.get("judge_start_seq")))
            ok = (r["run_id"] == rid and s is not None
                  and s.get("batch_id") == row["batch_id"]
                  and r["t_start"] and r["t_end"] and r["t_start"] <= r["t_end"]
                  and r["duration_s"] == (lr.parse_t(r["t_end"])
                                          - lr.parse_t(r["t_start"])).total_seconds()
                  and r["data_as_of"] == last)
        bad["V2"] += 0 if ok else 1
    return bad


def timing_equivalence(pre_lr) -> int:
    """V4: the decorator's journal and row record, shipped against pre-fold."""
    def make(mod, behaviour):
        @mod.journaled_judge(lambda: REC[mod.__name__])
        def judge(sid, family, inst_key, series, **kw):
            if behaviour == "raise":
                raise ValueError("planted judge error key=SECRET")
            if behaviour == "none":
                return False, None
            if behaviour == "list":
                return True, ["not", "a", "dict"]
            return behaviour == "pass", {"judgement": behaviour.upper()}
        return judge

    mismatches = 0
    for behaviour, series in (("pass", [("2026-01-02", 1.0)]),
                              ("fail", [("2026-01-02", 1.0), ("2026-01-05", 2.0)]),
                              ("raise", [("2026-01-02", 1.0)]),
                              ("none", [("2026-01-02", 1.0)]),
                              ("list", [("2026-01-02", 1.0)]),
                              ("pass", [])):
        outs = []
        for mod in (lr, pre_lr):
            with tempfile.TemporaryDirectory() as t:
                p = Path(t) / "ev.jsonl"
                clock = FakeClock()
                with patched((mod, "clock", clock)):
                    rec = mod.RunRecord(lambda p=p: p, run_id="bg-eq")
                    rec.armed = True
                    REC[mod.__name__] = rec
                    j = make(mod, behaviour)
                    try:
                        _, row = j("S-BG-1", "fam", "X 1d", series, interval="1d")
                        raised = None
                    except Exception as exc:              # noqa: BLE001
                        # amendment 1: a non-dict row raises in BOTH copies;
                        # equivalence includes the raise and its message
                        row, raised = None, f"{type(exc).__name__}: {exc}"
                rows = mod.read_events(p)
                for r in rows:
                    r.pop("exception.stacktrace", None)   # file names differ
                outs.append((rows, row, raised))
        if outs[0] != outs[1]:
            mismatches += 1
    return mismatches


REC: dict = {}


def unarmed_clean(world, d: Path) -> int:
    res = run_world(world, d, stage_mod=ps, armed=False)
    bad = int((d / lr.EVENTS_BASENAME).exists())
    bad += sum(1 for _, row, _ in res["written"] if "record" in row)
    return bad


# ------------------------------------------------------------- plants

class _LateIntent(lr.Judgement):
    """P1: the intent is written only when the judgement ends or raises."""

    def __init__(self, rec, ids):
        self._late = rec if rec is not None and rec.armed else None
        self.rec, self.ids, self.start, self.end = None, dict(ids), {}, {}

    def _open(self):
        if self._late is not None and not self.start:
            self.rec = self._late
            self.start = self.rec.event("judge_start", durable=True, **self.ids) or {}

    def raised(self, exc):
        self._open()
        super().raised(exc)

    def ended(self, **kw):
        self._open()
        super().ended(**kw)


class _NoAsOf(lr.Judgement):
    def __init__(self, rec, ids):
        ids = dict(ids)
        ids.pop("data_as_of", None)
        super().__init__(rec, ids)


def _old_rows(paths, *, kinds=None):
    out = {}
    for p in paths:
        p = Path(p)
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if kinds is not None and r.get("kind") not in kinds:
                    continue
                out[r["batch_id"]] = r
    return out


PLANTS = {
    "P1 intent after registration": [(lr, "Judgement", _LateIntent)],
    "P2 record dropped": [(lr.Judgement, "record", lambda self: None)],
    "P3 reader keyed on batch_id": [(jr, "_rows", _old_rows)],
    "P4 data_as_of not carried": [(lr, "Judgement", _NoAsOf)],
    "P5 raise not journaled": [(lr.Judgement, "raised", lambda self, exc: None)],
}


# ------------------------------------------------------------- main

def sweep(worlds, root: Path, tag: str, stage_mod=ps) -> dict:
    tot = {"V1": 0, "V2": 0, "V3": 0}
    for i, w in enumerate(worlds):
        res = run_world(w, root / f"{tag}{i}", stage_mod=stage_mod)
        for k, v in check_world(res, w).items():
            tot[k] += v
    return tot


def main() -> int:
    rng = random.Random(SEED)
    worlds = [draw_world(rng, w) for w in range(N_WORLDS)]
    pre_lr = _load_copy("_lr_prefold", _git_show("adaptive_apex/research/loop_record.py"))
    pre_ps = _load_copy("_ps_prefold", _git_show("adaptive_apex/research/premium_stage.py"))
    pre_jr = _load_copy("_jr_prefold", _git_show("adaptive_apex/research/judgement_record.py"))
    cells = {}
    for w in worlds:
        cells[w["event"]] = cells.get(w["event"], 0) + 1
    print(f"CL-502 gate: {N_WORLDS} worlds, seed {SEED}; cells "
          + ", ".join(f"{k[0]}{'/' + k[1] if k[1] else ''} {v}"
                      for k, v in sorted(cells.items(), key=str)))
    green = True
    with tempfile.TemporaryDirectory(prefix="mc502-") as t:
        root = Path(t)
        with patched((md, "CACHE", root / "cache"), (lr, "clock", FakeClock())):
            shipped = sweep(worlds, root, "s")
            print(f"  shipped: V1 unexplained hold judgements {shipped['V1']}, "
                  f"V2 bad hold rows {shipped['V2']}, V3 reader faults {shipped['V3']}")
            green &= shipped == {"V1": 0, "V2": 0, "V3": 0}
            v4 = timing_equivalence(pre_lr)
            print(f"  V4 timing-judge journal vs pre-fold {PRE_FOLD_COMMIT[:8]}: "
                  f"{v4} of 6 scenarios differ")
            green &= v4 == 0
            v5 = sum(unarmed_clean(w, root / f"u{i}") for i, w in enumerate(worlds[:60]))
            print(f"  V5 unarmed (60 worlds): {v5} journal file(s) or record key(s)")
            green &= v5 == 0
            # comparison: the pre-fold stage, read by both readers
            unexplained = norec = crashed = 0
            for i, w in enumerate(worlds):
                res = run_world(w, root / f"p{i}", stage_mod=pre_ps)
                rec = read_state(res["dir"])
                unexplained += sum(1 for r in rec.values() if r.get("judge") == jr.HOLD
                                   and r["status"] in (jr.OPEN_UNEXPLAINED, jr.OPEN_INTENT))
                norec += sum(1 for _, row, _ in res["written"] if "record" not in row)
                try:
                    read_state(res["dir"], reader=pre_jr)
                except Exception:                          # noqa: BLE001
                    crashed += 1
            print(f"  pre-fold stage: {unexplained} hold judgement(s) OPEN_UNEXPLAINED, "
                  f"{norec} hold row(s) with no record; pre-fold reader raised on "
                  f"{crashed} of {N_WORLDS} worlds")
            for name, triples in PLANTS.items():
                with patched(*triples):
                    got = sweep(worlds, root, f"x{name[:2]}")
                red = any(got.values())
                print(f"  plant {name}: {'RED' if red else 'GREEN (DID NOT FIRE)'} {got}")
                green &= red
    print("CL-502 gate:", "GREEN" if green else "RED")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
