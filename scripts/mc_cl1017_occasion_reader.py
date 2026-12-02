"""CL-1017 gate: does the occasion reader say ARRIVED exactly when the execution record holds the event?

    py -3.14 scripts/mc_cl1017_occasion_reader.py [--seed N ...] [--worlds N] [--live ROOT] [--out DIR]

F72 / CL-1017, R-CL1017-1, session A13. Pre-registered in `research/R-CL1017-waiting-carrier.md`
section 4 (commit 36f801cc), committed ALONE after it and before any scored run.

Each world is a synthetic execution-record store written to a scratch directory, drawn from a seeded RNG.
TRUTH is computed from the drawn rows, never from the reader: ARRIVED iff some row is quoted, sourced live
or probe, and not a duplicate of section 32's HISTORICAL legs; UNREADABLE iff the store is malformed or
unreadable; NOT_YET otherwise. Arms: SHIPPED (`occasion_readers` as built) and three plants, each one swap:
P1 counts any non-historical row, quoted or not; P2 folds an unreadable store into NOT_YET; P3 admits
history-sourced rows. C1 SHIPPED exact on every seed; C2 each plant wrong at least once per seed; C3 the
fixed seed reproduces; C4 the live tree reads NOT_YET with 0 qualifying rows. Exit 0 iff C1-C4 hold.
No wall clock in any verdict; the artifact is named by the seeds.
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["P1: an unquoted live or probe row counts as the event (pre-mortem (i))",
            "P2: an unreadable store reads NOT_YET and hides a fill (pre-mortem (ii))",
            "P3: a history-sourced row counts as the event (step 2's reader-confuses-who-acted misfire)"],
    "green": ["occasion_readers.read_execution_record as shipped"],
    "same_path": ("every arm reads the same scratch store through read_execution_record; a plant replaces "
                  "exactly one shipped name and nothing else"),
    "seeds": {"fixed": [1017], "fresh": [2026120219]},
}
OUT = REPO / "artifacts" / "mc_cl1017_occasion_reader"
LIVE_DEFAULT = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
KINDS = ("live_q", "probe_q", "history_q", "unquoted", "hist_dup")
FAULTS = ("none", "none", "none", "none", "none", "none", "absent", "malformed", "directory")


def _row(kind: str, i: int, ER) -> dict:
    quote = {"bid": 100.0, "ask": 100.2, "ts": "2026-12-01T10:00:00Z"}
    src = {"live_q": "live", "probe_q": "probe", "history_q": "history"}.get(kind)
    if kind == "unquoted":
        src, quote = ("live", "probe")[i % 2], None
    oid, sym, venue, side, price = f"W{i}", "XYZ", "ibkr", ("BUY", "SELL")[i % 2], 100.1
    if kind == "hist_dup":
        h = ER.HISTORICAL[i % len(ER.HISTORICAL)]
        oid, sym, venue, side, price, src = h.order_id, h.symbol, h.venue, h.side, h.price, "probe"
        quote = {"bid": h.quote.bid, "ask": h.quote.ask, "ts": h.quote.ts}
    return {"order_id": oid, "symbol": sym, "venue": venue, "side": side, "price": price, "quantity": 1.0,
            "ts": "2026-12-01T10:00:01Z", "quote": quote, "contemporaneous": True, "source": src,
            "recorded_on": "2026-12-01"}


def _world(rng: random.Random, i: int, base: Path, ER):
    kinds = [rng.choice(KINDS) for _ in range(rng.randint(0, 6))]
    fault = rng.choice(FAULTS)
    p = base / f"w{i}" / "execution_quotes.jsonl"
    p.parent.mkdir(parents=True)
    if fault == "directory":
        p.mkdir()
    elif fault != "absent":
        lines = [json.dumps(_row(k, j, ER)) for j, k in enumerate(kinds)]
        if fault == "malformed":
            lines.insert(rng.randint(0, len(lines)), "{not json")
        write_record("".join(l + "\n" for l in lines), p)
    if fault in ("malformed", "directory"):
        truth = "UNREADABLE"
    elif fault != "absent" and any(k in ("live_q", "probe_q") for k in kinds):
        truth = "ARRIVED"
    else:
        truth = "NOT_YET"
    return p, truth


@contextmanager
def _swap(mod, name, value):
    old = getattr(mod, name)
    setattr(mod, name, value)
    try:
        yield
    finally:
        setattr(mod, name, old)


def _arms(OR):
    shipped_read = OR.read_execution_record

    def p2_read(path=None):
        r = shipped_read(path)
        return r._replace(state=OR.NOT_YET) if r.state == OR.UNREADABLE else r
    return {
        "SHIPPED": lambda: _swap(OR, "QUALIFYING_SOURCES", OR.QUALIFYING_SOURCES),
        "P1": lambda: _swap(OR, "qualifies", lambda ex, src: src in OR.QUALIFYING_SOURCES),
        "P2": lambda: _swap(OR, "read_execution_record", p2_read),
        "P3": lambda: _swap(OR, "QUALIFYING_SOURCES", tuple(OR.QUALIFYING_SOURCES) + ("history",)),
    }


def run_seed(seed: int, n: int) -> dict:
    from adaptive_apex.governance import occasion_readers as OR
    from adaptive_apex.runtime import execution_record as ER
    rng = random.Random(seed)
    base = Path(tempfile.mkdtemp(prefix=f"mc1017_{seed}_"))
    try:
        worlds = [_world(rng, i, base, ER) for i in range(n)]
        out = {}
        for arm, ctx in _arms(OR).items():
            c = {"false_arrived": 0, "false_not_yet": 0, "unreadable_missed": 0, "right": 0}
            with ctx():
                for p, truth in worlds:
                    got = OR.read_execution_record(p).state
                    if got == truth:
                        c["right"] += 1
                    elif got == OR.ARRIVED:
                        c["false_arrived"] += 1
                    elif truth == "UNREADABLE":
                        c["unreadable_missed"] += 1
                    else:
                        c["false_not_yet"] += 1
            out[arm] = c
        out["truth"] = {t: sum(1 for _, x in worlds if x == t) for t in ("ARRIVED", "NOT_YET", "UNREADABLE")}
        return out
    finally:
        shutil.rmtree(base, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=2000)
    ap.add_argument("--live", default=LIVE_DEFAULT)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    from adaptive_apex.governance import occasion_readers as OR
    from adaptive_apex.runtime import execution_record as ER
    seeds = R24["seeds"]["fixed"] + R24["seeds"]["fresh"]
    res = {s: run_seed(s, a.worlds) for s in seeds}
    again = run_seed(R24["seeds"]["fixed"][0], a.worlds)
    wrong = lambda c: c["false_arrived"] + c["false_not_yet"] + c["unreadable_missed"]
    c1 = all(wrong(res[s]["SHIPPED"]) == 0 for s in seeds)
    c2 = all(wrong(res[s][p]) > 0 for s in seeds for p in ("P1", "P2", "P3"))
    c3 = again == res[R24["seeds"]["fixed"][0]]
    live = OR.read_execution_record(ER.default_path(a.live))
    c4 = live.state == OR.NOT_YET and live.count == 0
    verdict = "ADOPT" if (c1 and c2 and c3 and c4) else "NOT ADOPTED"
    report = {"gate": "mc_cl1017_occasion_reader", "prereg": "36f801cc", "worlds": a.worlds,
              "seeds": {str(s): res[s] for s in seeds}, "C1": c1, "C2": c2, "C3": c3,
              "C4": {"held": c4, "state": live.state, "count": live.count, "evidence": live.evidence},
              "verdict": verdict, "R24": R24}
    out_file = Path(a.out) / f"mc_cl1017_{'_'.join(str(s) for s in seeds)}.json"
    out_file = write_record(json.dumps(report, indent=1, sort_keys=True) + "\n", out_file)
    print(json.dumps({k: report[k] for k in ("seeds", "C1", "C2", "C3", "C4", "verdict")}, indent=1))
    print("written", out_file)
    return 0 if verdict == "ADOPT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
