"""CL-1248 gate: a standing loop that records its own failure on its progress row is read from the TAIL, graded at
most AMBER by the loop-stage census while the run is open, and paged ONCE per loop episode (R-CL1248-1, PROVISIONAL).

    py -3.14 scripts/mc_cl1248_loop_error.py                 # fixed seeds
    py -3.14 scripts/mc_cl1248_loop_error.py --seed N        # plus a fresh one
    py -3.14 scripts/mc_cl1248_loop_error.py --record        # through gate_report.write_record

Pre-registered in research/R-CL1248-loop-recorded-error.md section 4 (commit 67cf5c77), before this script and
before any build code.
  M1  live, read-only: open_error_run on each of the three progress ledgers equals a forward streaming reference
      exactly on length, onset_offset and fields. The fabric's run is reported, not predicted.
  M2  300 planted ledgers per seed (depths 0-3, matching and non-matching names, every empty kind, NUL runs, torn
      tails), block sizes down to 64 bytes: the backward reader equals the forward reference on every world.
  M3  a ledger grown row by row and polled after each append: exactly one stable key per episode of length >= N,
      none below N, a new key for a new episode.
  M4  cap_for_recorded_failure: AMBER exactly when GREEN and a run >= N; otherwise unchanged; never RED.
  M5  bytes_read <= 64 KiB on the live creation ledger; <= 128 KiB on a planted 50 MB ledger with a 3-row tail run.
  M6  rules.STATION_FAILING_N == repeat_failure.RUN_FLOOR.
  M7  the declared residue: an alternating clean/failing tail pages nothing and caps nothing.
  M8  the gate's own plants: (a) a key per field and (b) a key on the run's length turn M3 RED; (c) a forward
      whole-file reader turns M5 RED; (d) a cap returning RED turns M4 RED; (e) a grammar matching rc turns M2 RED.

AMENDED 2026-12-18, after the first scored run (record artifacts/mc_cl1248_loop_error/run_2026-12-18.json, RED on
M8 (a) only, every other invariant GREEN): M3's planted rows carry one or two of three error fields instead of one,
so a key per field is no longer one key per episode. No invariant, threshold or build code changed. This file was
committed alone again after that (comment only), because the amendment's commit also carried the first record.
AMENDED AGAIN 2026-12-18 (amendment 2), after the focused suite: the build moved the reader into
adaptive_apex/health/loop_error.py (re-exported by repeat_failure). The gate now patches `open` and `ERROR_FIELD` on
the module that owns the reader (RFM). No invariant or threshold changed.

Reads the live tree read-only. Writes nothing but temporary planted ledgers and, under --record, its own record.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import re
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report                             # noqa: E402
from adaptive_apex.health import repeat_failure as RF                         # noqa: E402
from adaptive_apex.health import loop_stages as LS                            # noqa: E402
from adaptive_apex.alerts import rules as RULES                               # noqa: E402

# 2026-12-18 amendment 2: the reader moved to adaptive_apex/health/loop_error.py (repeat_failure re-exports its names)
# because importing repeat_failure from the alerts loop brought row_integrity's raw reader into the loop's reach
# (store_read_census). Patches go to the module that OWNS the reader, or a moved reader would read 0 bytes and pass.
RFM = sys.modules[RF.open_error_run.__module__] if hasattr(RF, "open_error_run") else RF

BUILT = all(hasattr(RF, n) for n in ("ERROR_FIELD", "error_fields", "open_error_run", "loop_error_runs")) \
    and hasattr(LS, "cap_for_recorded_failure") and hasattr(RULES, "loop_recorded_error")

FIXED_SEEDS = (20261218, 1248)
RECORD = REPO / "artifacts" / "mc_cl1248_loop_error" / "run_2026-12-18.json"
LIVE = pathlib.Path(os.environ.get("AMOS_LIVE_ROOT", r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"))
N = 3                                    # the borrowed run floor; M6 asserts the build agrees
GRAMMAR = re.compile(r"(^error$|^errors$|_error$|_errors$)")   # the pre-registered grammar, independent of the build
EMPTY = (None, "", [], {}, 0, False)
NUL_RUN = re.compile(rb"\x00+")

R24 = {
    "red": ["the backward reader disagrees with the forward reference on a live ledger (M1) or a planted one (M2)",
            "an episode pages twice, its key slides, a short run pages, or a new episode reuses a key (M3)",
            "the census cap returns RED, lowers anything but GREEN, or misses a run >= N (M4)",
            "an alert poll reads past the tail (M5), or the census and the page disagree on N (M6)",
            "any of the five gate plants passes the invariant it targets (M8)"],
    "green": ["reader == reference on the three live ledgers and 300 planted worlds per seed (M1, M2)",
              "one stable key per episode of length >= N (M3)",
              "GREEN -> AMBER only, never RED (M4)",
              "the tail alone is read (M5); N agrees (M6); the declared residue holds as stated (M7)"],
    "same_path": "plants and the built reader, cap and rule run on the same seeded ledgers and the same polls; only "
                 "the key, the read direction, the cap's colour or the grammar differs",
    "seeds": {"fixed": [20261218, 1248], "fresh": "--seed N, any integer"},
}


# ----------------------------------------------------------------------------------- the independent reference
def _ref_fields(o, p=""):
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            q = f"{p}.{k}" if p else str(k)
            if GRAMMAR.search(str(k)):
                if v not in EMPTY:
                    out.append(q)
            else:
                out.extend(_ref_fields(v, q))
    elif isinstance(o, list):
        for v in o:
            out.extend(_ref_fields(v, p + "[]"))
    return out


def reference(path):
    """Forward, streaming, whole file: (length, onset_offset, fields) of the error run at the tail, or None."""
    run = []                              # [(offset, fields)]
    off = 0
    with open(path, "rb") as fh:
        for line in fh:
            pos = 0
            for m in list(NUL_RUN.finditer(line)) + [None]:
                end = m.start() if m else len(line)
                piece = line[pos:end]
                body = piece.strip()
                if body:
                    try:
                        obj = json.loads(body)
                    except ValueError:
                        obj = None
                    if isinstance(obj, dict):
                        start = off + pos + (len(piece) - len(piece.lstrip()))
                        f = sorted(set(_ref_fields(obj)))
                        run = run + [(start, f)] if f else []
                if m:
                    pos = m.end()
            off += len(line)
    if not run:
        return None
    return (len(run), run[0][0], sorted({x for _, f in run for x in f}))


def _built(path, block=None):
    kw = {"block": block} if block else {}
    r = RF.open_error_run(str(path), loop="x", ledger="x", **kw)
    return None if r is None else (r.length, r.onset_offset, list(r.fields))


# ------------------------------------------------------------------------------------------------- M1 live
class _Counting:
    """Wraps the reader module's `open` so the gate counts the bytes it READS, independent of the build's own
    bytes_read field."""
    def __init__(self):
        self.n = 0

    def __call__(self, *a, **k):
        fh = open(*a, **k)
        outer, real_read = self, fh.read

        def read(*ra):
            got = real_read(*ra)
            outer.n += len(got)
            return got
        fh.read = read
        return fh


def counted(fn, *a, **k):
    c = _Counting()
    RFM.open = c
    try:
        got = fn(*a, **k)
    finally:
        del RFM.open
    return got, c.n


def m1_m5_live():
    fails, m5, seen = [], [], {}
    for loop, spec in LS.LOOPS.items():
        p = LIVE / spec["progress"]
        if not p.exists():
            fails.append(f"M1 {loop}: live ledger absent {p}")
            continue
        got, n_read = counted(RF.open_error_run, str(p), loop=loop, ledger=spec["progress"])
        ref = reference(p)
        b = None if got is None else (got.length, got.onset_offset, list(got.fields))
        seen[loop] = {"reader": b, "reference": ref, "bytes_read_counted": n_read,
                      "onset_day": None if got is None else got.onset_day,
                      "newest_error": None if got is None else got.newest_error}
        if b != ref:
            fails.append(f"M1 {loop}: reader {b} != reference {ref}")
        if loop == "creation" and n_read > 64 * 1024:
            m5.append(f"M5 live creation: {n_read} bytes read on a poll (> 64 KiB)")
    return dict(m1_live=seen, m1_fails=fails, m5_live_fails=m5)


# --------------------------------------------------------------------------------------------- planted ledgers
_NAMES_HIT = ["error", "errors", "presence_refresh_error", "stamp_error", "g3_error", "holder_errors"]
_NAMES_MISS = ["error_count", "errored", "t0_rc", "rc", "tail", "note"]


def _value(rng, hit):
    if hit:
        return rng.choice(["MemoryError: ", "SeedingMisuse: x", ["a"], {"k": 1}, 7])
    return rng.choice(EMPTY)


def _row(rng, err):
    row = {"cycle_on": f"2026-12-{rng.randint(1, 28):02d}"}
    for _ in range(rng.randint(0, 3)):
        row[rng.choice(_NAMES_MISS)] = rng.choice([0, 1, "x", None])
    if err:
        depth = rng.randint(0, 3)
        node = {rng.choice(_NAMES_HIT): _value(rng, True)}
        for d in range(depth):
            node = {f"leg{d}": node} if rng.random() < .7 else {f"legs{d}": [node]}
        row.update(node)
    elif rng.random() < .5:
        row[rng.choice(_NAMES_HIT)] = _value(rng, False)
    return row


def _ledger_bytes(rng, n_rows, p_err):
    out = b""
    for _ in range(n_rows):
        line = json.dumps(_row(rng, rng.random() < p_err)).encode()
        if rng.random() < .03:
            line = b"\x00" * rng.randint(1, 40) + line
        out += line + b"\n"
    tail = rng.random()
    if tail < .1:
        out += b"\x00" * rng.randint(5, 200)
    elif tail < .2:
        out += json.dumps(_row(rng, True)).encode()[: rng.randint(3, 20)]
    elif tail < .3:
        out += json.dumps(_row(rng, rng.random() < .5)).encode()        # a whole last row, no newline
    return out


def m2(seed, tmp):
    rng = random.Random(seed)
    fails, worlds = [], 300
    for w in range(worlds):
        p = pathlib.Path(tmp) / f"w{seed}_{w}.jsonl"
        p.write_bytes(_ledger_bytes(rng, rng.randint(1, 400), rng.choice([.05, .3, .7, .95])))
        ref = reference(p)
        for block in (64, rng.randint(65, 4096), None):
            b = _built(p, block)
            if b != ref:
                fails.append(f"M2 seed {seed} world {w} block {block}: reader {b} != reference {ref}")
                break
        p.unlink()
    return fails


# ----------------------------------------------------------------------------------------- M3: one page an episode
def _root(tmp, name):
    root = pathlib.Path(tmp) / name
    for spec in LS.LOOPS.values():
        (root / spec["progress"]).parent.mkdir(parents=True, exist_ok=True)
        (root / spec["progress"]).write_bytes(b"")
    return root


def _keys_built(root):
    cands, _ = RULES.loop_recorded_error(str(root))
    return [c.key for c in cands]


def _keys_per_field(root):                 # plant (a)
    out = []
    for r in RF.loop_error_runs(str(root), n=N):
        out += [f"loop_error:{r.loop}:{f}:{r.onset_offset}" for f in r.fields]
    return out


def _keys_on_length(root):                 # plant (b)
    return [f"loop_error:{r.loop}:{r.onset_day}:{r.length}" for r in RF.loop_error_runs(str(root), n=N)]


def m3(seed, tmp, keyfn):
    rng = random.Random(seed * 7 + 3)
    fails, root = [], _root(tmp, f"m3_{seed}_{keyfn.__name__}")
    p = root / LS.LOOPS["fabric"]["progress"]
    pattern = []
    for _ in range(12):                    # alternating episodes of random length, clean gaps of 1-3
        pattern += [True] * rng.randint(1, 8) + [False] * rng.randint(1, 3)
    keys_by_episode, ep, cur = {}, -1, False
    for err in pattern:
        with open(p, "ab") as fh:
            # 2026-12-18 amendment (after the first scored run, which read RED on M8 (a) only): an episode's rows
            # carry one or two of three error fields, as the tester's real episodes do; with one field a key per
            # field is one key per episode and M3 could not tell plant (a) from the build
            row = {"cycle_on": "2026-12-18"}
            if err:
                for f in rng.sample(("presence_refresh_error", "stamp_error", "g3_error"), rng.randint(1, 2)):
                    row[f] = "SeedingMisuse: x"
            else:
                row["presence_records"] = 1
            fh.write(json.dumps(row).encode() + b"\n")
        if err and not cur:
            ep += 1
            keys_by_episode[ep] = {"len": 0, "keys": set()}
        cur = err
        if err:
            keys_by_episode[ep]["len"] += 1
            ks = keyfn(root)
            keys_by_episode[ep]["keys"].update(ks)
            if keys_by_episode[ep]["len"] < N and ks:
                fails.append(f"M3 seed {seed} {keyfn.__name__}: a run of {keys_by_episode[ep]['len']} paged {ks}")
    allk = []
    for e, d in keys_by_episode.items():
        if d["len"] >= N and len(d["keys"]) != 1:
            fails.append(f"M3 seed {seed} {keyfn.__name__}: episode {e} (len {d['len']}) had keys {sorted(d['keys'])}")
        allk += sorted(d["keys"])
    if len(allk) != len(set(allk)):
        fails.append(f"M3 seed {seed} {keyfn.__name__}: a key was reused across episodes")
    return fails


# ------------------------------------------------------------------------------------------------ M4: the cap
def _run(length):
    return None if length is None else RF.LoopErrorRun(
        loop="fabric", ledger="data/prospecting/loop_progress.jsonl", length=length, onset_day="2026-12-08",
        onset_offset=10, fields=("presence_refresh_error",), newest_error="SeedingMisuse: x", bytes_read=100)


def m4(capfn):
    fails = []
    for outcome in ("GREEN", "AMBER", "RED", "SKIPPED"):
        for length in (None, 1, N - 1, N, N + 40):
            run = _run(length)
            arg = run if (run is not None and run.length >= N) else None
            o, d = capfn(outcome, "detail", arg)
            want = "AMBER" if (outcome == "GREEN" and arg is not None) else outcome
            if o != want:
                fails.append(f"M4 {capfn.__name__}: ({outcome}, run {length}) -> {o}, wanted {want}")
            if o == "RED" and outcome != "RED":
                fails.append(f"M4 {capfn.__name__}: produced RED")
            if want == "AMBER" and outcome == "GREEN" and "presence_refresh_error" not in d:
                fails.append(f"M4 {capfn.__name__}: the capped detail does not name the field")
    return fails


def _cap_red(outcome, detail, run):           # plant (d)
    return ("RED", detail) if (outcome == "GREEN" and run is not None) else (outcome, detail)


# ---------------------------------------------------------------------------------------- M5: the tail only
def m5_planted(tmp):
    fails = []
    p = pathlib.Path(tmp) / "big.jsonl"
    filler = (json.dumps({"cycle_on": "2026-12-01", "presence_records": 1, "pad": "x" * 400}) + "\n").encode()
    with open(p, "wb") as fh:
        for _ in range(50 * 1024 * 1024 // len(filler)):
            fh.write(filler)
        for _ in range(3):
            fh.write((json.dumps({"cycle_on": "2026-12-18", "presence_refresh_error": "E"}) + "\n").encode())
    got, n_read = counted(RF.open_error_run, str(p), loop="fabric", ledger="x")
    if got is None or got.length != 3:
        fails.append(f"M5 planted: run {got}")
    elif n_read > 128 * 1024:
        fails.append(f"M5 planted: {n_read} bytes read (> 128 KiB)")
    # plant (c): a forward whole-file read
    forward_bytes = p.stat().st_size
    plant_c = forward_bytes > 128 * 1024
    p.unlink()
    return fails, plant_c


# --------------------------------------------------------------------------------- M7: the declared residue
def m7(tmp):
    root = _root(tmp, "m7")
    p = root / LS.LOOPS["fabric"]["progress"]
    with open(p, "wb") as fh:
        for i in range(10):
            row = {"cycle_on": "2026-12-18", "presence_refresh_error": "E"} if i % 2 == 0 else {"presence_records": 1}
            fh.write(json.dumps(row).encode() + b"\n")
    fails = []
    if _keys_built(root):
        fails.append("M7: an alternating tail paged (the declared residue changed; restate it or correct it)")
    run = RF.open_error_run(str(p), loop="fabric", ledger="x")
    o, _ = LS.cap_for_recorded_failure("GREEN", "d", run if (run and run.length >= N) else None)
    if o != "GREEN":
        fails.append("M7: an alternating tail capped the census")
    return fails


# --------------------------------------------------------------------------------------------- the run
def planted(seed):
    with tempfile.TemporaryDirectory() as tmp:
        f2 = m2(seed, tmp)
        f3 = m3(seed, tmp, _keys_built)
        p_a = m3(seed, tmp, _keys_per_field)
        p_b = m3(seed, tmp, _keys_on_length)
        # plant (e): a grammar that also matches rc
        saved = RFM.ERROR_FIELD
        try:
            RFM.ERROR_FIELD = re.compile(saved.pattern.rstrip(")") + r"|_rc$|^rc$)")
            p_e = m2(seed + 1, tmp)
        finally:
            RFM.ERROR_FIELD = saved
    fails = f2 + f3
    for name, got in (("(a) key per field", p_a), ("(b) key on length", p_b), ("(e) grammar matching rc", p_e)):
        if not got:
            fails.append(f"M8 plant {name} passed the invariant it targets")
    return {"seed": seed, "m2_fails": len(f2), "m3_fails": len(f3), "plant_a_caught": bool(p_a),
            "plant_b_caught": bool(p_b), "plant_e_caught": bool(p_e), "fails": fails[:40]}


def run(seeds):
    out = {"r24": R24}
    if not BUILT:
        return {**out, "verdict": "RED (1 failure(s))",
                "failures": ["repeat_failure.open_error_run / loop_stages.cap_for_recorded_failure / "
                             "rules.loop_recorded_error do not exist (the build is not landed)"]}
    out.update(m1_m5_live())
    f4 = m4(LS.cap_for_recorded_failure)
    p_d = m4(_cap_red)
    with tempfile.TemporaryDirectory() as tmp:
        f5, p_c = m5_planted(tmp)
        f7 = m7(tmp)
    f6 = [] if RULES.STATION_FAILING_N == RF.RUN_FLOOR == N else \
        [f"M6: STATION_FAILING_N {RULES.STATION_FAILING_N} RUN_FLOOR {RF.RUN_FLOOR} gate N {N}"]
    out["m4_fails"], out["m5_planted_fails"], out["m6_fails"], out["m7_fails"] = f4, f5, f6, f7
    out["plant_c_caught"], out["plant_d_caught"] = p_c, bool(p_d)
    out["planted"] = [planted(s) for s in seeds]
    fails = (out["m1_fails"] + out["m5_live_fails"] + f4 + f5 + f6 + f7
             + ([] if p_c else ["M8 plant (c) forward reader passed M5"])
             + ([] if p_d else ["M8 plant (d) RED cap passed M4"])
             + [f for p in out["planted"] for f in p["fails"]])
    out["verdict"] = "GREEN" if not fails else f"RED ({len(fails)} failure(s))"
    out["failures"] = fails
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []))
    text = json.dumps(res, indent=1, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
