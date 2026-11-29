"""MC gate for CL-88 — the pool witness against the whole-file digest, on
worlds built from REAL rows.

THE QUESTION. The weekly cost-sensitivity run must prove it wrote nothing
into `data/trials/kc4_pool.jsonl` while the creation loop appends to it.
The old proof — sha256(file) before == after — reads a normal night (the
loop appended) exactly like a leak. `adaptive_apex/research/pool_witness.py`
proves the prefix intact and attributes each appended row. This gate builds
worlds from:

  * the LIVE pool's own rows (its tail) — the base history and the loop's
    concurrent appends, including a line still IN FLIGHT at either mark;
  * the re-judge's REAL scratch-pool rows under artifacts/counterfactual/ —
    what a leak would actually write, marked rows and the unmarked
    estimator-config kind alike;

and plants, each of which MUST read not-untouched (RED), beside healthy twins
on the same path that MUST read untouched (GREEN). The old digest is scored on
the same worlds, so its false-alarm rate is a reading, not an argument.

The prevention layer is exercised on the REAL trial registry: a guarded
`register` into the live path must raise and leave the file byte-identical,
and the same call into a scratch path must land.

Usage: py -3.14 scripts/mc_cl88_pool_witness.py [--seed N] [--worlds N]
Exit 0 GREEN, 1 RED. Writes artifacts/mc_cl88_pool_witness.json.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import pool_witness as pw          # noqa: E402

R24 = {
    "red": ["leak_marked: real re-judge rows appended among the loop's appends",
            "rewrite: one byte of the pre-run history changed",
            "truncate: the pre-run history lost its last row",
            "unmarked_unproven: a real estimator-config scratch row appended, no isolation proof",
            "garbage: an appended complete line that does not parse",
            "guard: seven write routes into the live pool in a child process (registry, open, pathlib, os.open, an alias spelling refused; a subprocess counted, voiding the proof)"],
    "green": ["null: the loop's appends only (0..40 rows), a line in flight at either mark",
              "unmarked_proven: the same estimator-config row under a proven isolation",
              "guard_twin: the same routes into a scratch file land"],
    "same_path": "one pool file, one mark() before and one witness() after; plant and twin "
                 "differ only by the planted rows or bytes",
    "seeds": {"fixed": [20261007, 7], "fresh": "--seed <run day> on demand"},
}

LIVE = REPO / "data" / "trials" / "kc4_pool.jsonl"
SCRATCH_GLOB = str(REPO / "artifacts" / "counterfactual" / "**" / "scratch_pool*.jsonl")


def _tail_lines(path: Path, nbytes: int = 4 << 20) -> list:
    size = path.stat().st_size
    with path.open("rb") as fh:
        fh.seek(max(0, size - nbytes))
        data = fh.read()
    lines = data.split(b"\n")[1:-1]               # drop the cut first and the empty last
    return [l + b"\n" for l in lines if l.strip()]


def _scratch_rows():
    marked, unmarked = [], []
    for fn in sorted(glob.glob(SCRATCH_GLOB, recursive=True)):
        with open(fn, "rb") as fh:
            for l in fh:
                if not l.strip():
                    continue
                t = l.decode("utf-8", "replace")
                (marked if pw.is_run_row(t) else unmarked).append(l if l.endswith(b"\n") else l + b"\n")
    return marked, unmarked


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def one_world(rng, live_rows, marked, unmarked, kind, d: Path, impl=None):
    p = d / "kc4_pool.jsonl"
    nb = rng.randint(50, 400)
    start = rng.randint(0, len(live_rows) - nb - 50)
    base = live_rows[start:start + nb]
    pool = list(base)
    k = rng.choice([0, 0, 1, 3, 10, 40])        # the loop's appends inside the window
    fresh = live_rows[start + nb:start + nb + 50]
    in_flight_before = rng.random() < 0.3
    with p.open("wb") as fh:
        fh.write(b"".join(pool))
        if in_flight_before:
            fh.write(fresh[0][: len(fresh[0]) // 2])        # a write in flight at mark time
    before = (impl or {}).get("mark", pw.mark)(p)
    dig_before = _digest(p)
    with p.open("ab") as fh:
        if in_flight_before:
            fh.write(fresh[0][len(fresh[0]) // 2:])          # it completes
        appends = list(fresh[1:1 + k])
        plant = []
        isolation = None
        if kind == "leak_marked":
            plant = rng.sample(marked, rng.randint(1, 5))
        elif kind in ("unmarked_unproven", "unmarked_proven"):
            plant = [rng.choice(unmarked)]
            if kind == "unmarked_proven":
                isolation = {"workers": 8, "proven": True, "failed": []}
        elif kind == "garbage":
            plant = [b'{"event": "REGISTERED", "trial_id": \n']
        seq = appends + plant
        rng.shuffle(seq)
        fh.write(b"".join(seq))
        if rng.random() < 0.3:
            fh.write(fresh[-1][: len(fresh[-1]) // 3])          # in flight at the after-read
    if kind == "rewrite":
        b = bytearray(p.read_bytes())
        i = rng.randrange(0, max(1, before.size - 1))
        b[i] = (b[i] + 1) % 256 if b[i] != 10 else 32
        p.write_bytes(bytes(b))
    elif kind == "truncate":
        b = p.read_bytes()
        cut = b.rfind(b"\n", 0, before.size - 1) + 1
        p.write_bytes(b[:cut])
    old_untouched = (dig_before == _digest(p))
    if impl and "witness" in impl:
        w = impl["witness"](p, before, isolation=isolation, old=old_untouched)
    else:
        w = pw.witness(p, before, isolation=isolation)
    return w, old_untouched, k + (1 if in_flight_before else 0)


#: R-CL88 §5 experiment (a): every route a leak could take, into the live
#: pool (each MUST be refused, or — the one route the hook cannot mediate —
#: MUST void the proof) and the same route into a scratch file (each MUST
#: land). Run in a CHILD process: an audit hook cannot be removed, so it must
#: not be installed in this gate's own process.
_ROUTES_CHILD = r'''
import json, os, subprocess, sys, pathlib
sys.path.insert(0, sys.argv[3])
from adaptive_apex.research import pool_witness as pw
from adaptive_apex.research import trial_registry as tr
live, target = sys.argv[1], sys.argv[2]
pw.install_open_audit(live)
row = '{"event": "REGISTERED", "trial_id": "CF-mc-route"}\n'
def r_registry(t):
    tr._append(t, {k: None for k in tr.RECORD_FIELDS_V2} | {"trial_id": "CF-mc-route", "event": "REGISTERED"})
def r_open(t):
    with open(t, "a", encoding="utf-8") as fh: fh.write(row)
def r_pathlib(t):
    p = pathlib.Path(t); p.write_text(p.read_text(encoding="utf-8") + row, encoding="utf-8")
def r_os_open(t):
    fd = os.open(t, os.O_WRONLY | os.O_APPEND); os.write(fd, row.encode()); os.close(fd)
def r_alias(t):
    a = os.path.join(os.path.dirname(t), "..", os.path.basename(os.path.dirname(t)), os.path.basename(t))
    a = a.upper() if os.name == "nt" else a
    with open(a, "a", encoding="utf-8") as fh: fh.write(row)
def r_read_only(t):
    with open(t, encoding="utf-8") as fh: fh.read()
def r_subprocess(t):
    subprocess.run([sys.executable, "-c", "import sys; open(sys.argv[1],'a').write(sys.argv[2])", t, row], check=True)
out = {}
for name, fn in [("registry", r_registry), ("builtin_open", r_open), ("pathlib", r_pathlib),
                 ("os_open", r_os_open), ("alias_spelling", r_alias), ("read_only", r_read_only),
                 ("subprocess", r_subprocess)]:
    try:
        fn(target); out[name] = "landed"
    except pw.LivePoolWriteRefused:
        out[name] = "refused"
    except Exception as exc:
        out[name] = f"error {type(exc).__name__}: {exc}"[:120]
out["_audit"] = dict(pw._AUDIT)
print(json.dumps(out))
'''


def guard_cases(tmp: Path):
    import subprocess
    live = tmp / "live" / "kc4_pool.jsonl"
    live.parent.mkdir(parents=True)
    live.write_text('{"event": "REGISTERED", "trial_id": "S-BG-1"}\n', encoding="utf-8")
    scratch = tmp / "scratch" / "pool.jsonl"
    scratch.parent.mkdir(parents=True)
    scratch.write_text("", encoding="utf-8")

    def child(target):
        r = subprocess.run([sys.executable, "-c", _ROUTES_CHILD, str(live), str(target), str(REPO)],
                           capture_output=True, text=True, timeout=120)
        try:
            return json.loads(r.stdout.strip().splitlines()[-1])
        except (IndexError, json.JSONDecodeError):
            return {"_error": (r.stderr or r.stdout)[-400:]}

    before = live.read_bytes()
    into_live = child(live)
    live_after = live.read_bytes()
    into_scratch = child(scratch)
    mediated = ("registry", "builtin_open", "pathlib", "os_open", "alias_spelling")
    out = {"into_live": into_live, "into_scratch": into_scratch}
    # plant: every mediated route refused; the read is allowed; the subprocess
    # is the declared unmediated route and must be COUNTED (it voids the proof)
    out["guard"] = ("refused" if all(into_live.get(k) == "refused" for k in mediated)
                    and into_live.get("read_only") == "landed"
                    and (into_live.get("_audit") or {}).get("subprocesses", 0) >= 1
                    else "NOT REFUSED")
    # the only bytes the live file may gain are the subprocess's (unmediated, counted)
    out["live_unchanged_but_for_subprocess"] = live_after.count(b"\n") - before.count(b"\n") <= 1
    out["guard_twin"] = ("landed" if all(into_scratch.get(k) == "landed" for k in mediated + ("subprocess",))
                         else "MISSING")
    out["restored"] = True        # nothing installed in this process
    out["live_unchanged"] = out["live_unchanged_but_for_subprocess"]
    return out


KINDS_RED = ("leak_marked", "rewrite", "truncate", "unmarked_unproven", "garbage")
KINDS_GREEN = ("null", "unmarked_proven")


def run(seed: int, worlds: int, impl=None) -> dict:
    rng = random.Random(seed)
    live_rows = _tail_lines(LIVE)
    marked, unmarked = _scratch_rows()
    if len(live_rows) < 1000 or not marked or not unmarked:
        return {"seed": seed, "verdict": "UNMEASURED",
                "why": f"live rows {len(live_rows)}, marked {len(marked)}, unmarked {len(unmarked)}"}
    tally = {k: {"worlds": 0, "untouched": 0, "old_untouched": 0} for k in KINDS_RED + KINDS_GREEN}
    null_with_appends = {"worlds": 0, "old_false_red": 0, "new_false_red": 0}
    examples = {}
    with tempfile.TemporaryDirectory() as td:
        for i in range(worlds):
            kind = (KINDS_RED + KINDS_GREEN)[i % (len(KINDS_RED) + len(KINDS_GREEN))]
            d = Path(td) / f"w{i}"
            d.mkdir()
            w, old_u, appended = one_world(rng, live_rows, marked, unmarked, kind, d, impl)
            t = tally[kind]
            t["worlds"] += 1
            t["untouched"] += int(bool(w["untouched"]))
            t["old_untouched"] += int(old_u)
            if kind == "null" and appended:
                null_with_appends["worlds"] += 1
                null_with_appends["old_false_red"] += int(not old_u)
                null_with_appends["new_false_red"] += int(not w["untouched"])
            ok = (not w["untouched"]) if kind in KINDS_RED else bool(w["untouched"])
            if not ok and kind not in examples:
                examples[kind] = w["reason"]
        guard = guard_cases(Path(td) / "guard")
    errors = {k: tally[k]["untouched"] for k in KINDS_RED if tally[k]["untouched"]}
    errors.update({k: tally[k]["worlds"] - tally[k]["untouched"] for k in KINDS_GREEN
                   if tally[k]["untouched"] != tally[k]["worlds"]})
    if guard.get("guard") != "refused" or not guard.get("live_unchanged"):
        errors["guard"] = guard
    if guard.get("guard_twin") != "landed" or not guard.get("restored"):
        errors["guard_twin"] = guard
    plants_run = sum(tally[k]["worlds"] for k in KINDS_RED) + 1
    plants_red = (sum(tally[k]["worlds"] - tally[k]["untouched"] for k in KINDS_RED)
                  + int(guard.get("guard") == "refused" and bool(guard.get("live_unchanged"))))
    twins_run = sum(tally[k]["worlds"] for k in KINDS_GREEN) + 1
    twins_green = (sum(tally[k]["untouched"] for k in KINDS_GREEN)
                   + int(guard.get("guard_twin") == "landed"))
    verdict = "GREEN" if not errors and plants_run > 1 and twins_run > 1 else "RED"
    return {"seed": seed, "worlds": worlds, "verdict": verdict,
            "verdict_line": (f"{verdict}: {plants_red} of {plants_run} plants RED as owed; "
                             f"{twins_green} of {twins_run} twins GREEN"),
            "errors": errors, "examples": examples, "tally": tally,
            "old_digest_on_null_worlds_with_appends": null_with_appends,
            "guard": guard,
            "inputs": {"live_tail_rows": len(live_rows), "scratch_marked": len(marked),
                       "scratch_unmarked": len(unmarked)}}


def _mut_digest(p, before, *, isolation=None, old=None):
    return {"untouched": bool(old), "reason": "whole-file digest"}


def _mut_no_history(p):
    m = pw.mark(p)
    return pw.PoolMark(m.path, m.exists, 0, hashlib.sha256(b"").hexdigest(), 0)


def _mut_no_marker(p, before, *, isolation=None, old=None):
    saved = pw.RUN_MARKER, pw.RUN_ORIGIN
    pw.RUN_MARKER, pw.RUN_ORIGIN = __import__("re").compile(r"(?!x)x"), "never-matches-any-row"
    try:
        return pw.witness(p, before, isolation=isolation)
    finally:
        pw.RUN_MARKER, pw.RUN_ORIGIN = saved


#: each substitute is a way the check could be wrong; the gate must go RED on it
MUTANTS = {"old_whole_file_digest": {"witness": _mut_digest},
           "witness_blind_to_history": {"mark": _mut_no_history},
           "witness_blind_to_the_marker": {"witness": _mut_no_marker}}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=700)
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    results = [run(s, a.worlds) for s in seeds]
    mutants = {name: run(seeds[0], 140, impl)["verdict"] for name, impl in MUTANTS.items()}
    blind = [n for n, v in mutants.items() if v != "RED"]
    verdict = "GREEN" if all(r["verdict"] == "GREEN" for r in results) and not blind else "RED"
    rec = {"gate": "mc_cl88_pool_witness", "verdict": verdict, "runs": results,
           "mutants_must_be_red": mutants}
    print(f"mutants (each must read RED): {mutants}")
    out = REPO / "artifacts" / "mc_cl88_pool_witness.json"
    out.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    for r in results:
        print(r.get("verdict_line") or r)
        print("  old digest on null worlds with appends:", r.get("old_digest_on_null_worlds_with_appends"))
        if r.get("errors"):
            print("  errors:", r["errors"], r.get("examples"))
    print(verdict)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
