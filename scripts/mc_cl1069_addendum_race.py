"""MC gate for F21 / CL-1069 (session A5): the addendum number issuer and the in-turn ledger rebase, simulated
THROUGH THE SHIPPED PATH (`addendum_number.take`, `landing_reasons`, `rebase`; `ledger_stage.prove_stageable`) on
scratch stores and byte ledgers.

Pre-registered in research/R-CL1069-addendum-number-race.md, section "Pre-registration", committed with this
script and before any scored run.

THE WORLD (E, chosen a priori, none fitted; the lags are A13's measured ranges, CL-1061): 6 to 15 sessions, a
2-hour window, ledger landings arriving at 8 to 30 an hour (Poisson). Each lander CHOOSES its number and cites it in
one other record at arrival, then writes for 30-300 s, dry-runs for 14-21 s, and asks for the landing turn. The
turn is one server: the plan, every check and the CAS run inside it (24-82 s). 70 per cent carry a new addendum,
30 per cent a dated note inside an addendum on the line at arrival. 0-5 per cent of landers abandon before
landing (an issued number is then released).

ARMS, replaying the same drawn arrivals:
  S   today: the newest number + 1 at arrival. A line that moved since the base refuses the landing (lost), and the
      lander syncs, renumbers (a renumber after citing is a stale citation), dry-runs again and asks again.
  R   the issuer only: `take` at arrival; a moved line still refuses (lost), and the lander syncs and retries,
      keeping its number.
  B   the rebase only: hand-picked number; inside the turn `rebase`, then the stager's proof; a duplicate number
      is refused (lost), renumbered (stale) and retried.
  RB  the build: `take` at arrival; inside the turn `landing_reasons`, `rebase`, the stager's proof.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import heapq
import json
import os
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import addendum_number as AN  # noqa: E402
from adaptive_apex.governance import ledger_stage as LSTG  # noqa: E402

R24 = {
    "red": [
        "S (hand-picked numbers, a moved line refuses) loses landings (> 0) AND leaves citations stale (> 0); "
        "R (issuer only) still loses landings to a moved line (> 0); B (rebase only) loses landings to "
        "duplicate numbers or leaves citations stale (> 0).",
    ],
    "green": [
        "RB (issuer plus in-turn rebase) loses 0 landings, leaves 0 citations stale, lands 0 duplicate numbers, "
        "and every landing is the line's ledger plus exactly the lander's change (0 byte failures).",
    ],
    "same_path": (
        "One drawn arrival script per world, replayed per arm through the shipped take, landing_reasons, rebase "
        "and prove_stageable on a scratch store and byte ledger; the arms differ only in how the number is "
        "chosen and whether the turn rebases."),
    "seeds": {
        "fixed": [1069, 20261204],
        "fresh": "one per run, drawn from the OS and printed; or --seed",
    },
}

ARMS = ("S", "R", "B", "RB")
#: Chosen a priori: a lander refused this many times gives up (counted), so every world is bounded.
MAX_TRIES = 20
START = ("# Ledger\n\n" + "".join(f"## Addendum {n} — seed\nbody {n}\r\nRULINGS: none\nFILES. seed\n\n"
                                  for n in (1600, 1601, 1602))).encode("utf-8")


def draw(rng: random.Random) -> dict:
    rate = rng.uniform(8, 30) / 3600.0
    sessions = rng.randint(6, 15)
    abandon = rng.uniform(0.0, 0.05)
    t, jobs = 0.0, []
    while True:
        t += rng.expovariate(rate)
        if t > 7200:
            break
        jobs.append({"id": len(jobs), "t0": t, "session": f"S{rng.randrange(sessions)}",
                     "note": rng.random() < 0.30, "write": rng.uniform(30, 300),
                     "dry": [rng.uniform(14, 21) for _ in range(12)],
                     "commit": [rng.uniform(24, 82) for _ in range(12)],
                     "abandon": rng.random() < abandon, "pick": rng.random()})
    return {"jobs": jobs}


def _block(n: int, j: dict) -> bytes:
    return f"\n## Addendum {n} — job {j['id']}\nbody {j['id']}\nRULINGS: none\nFILES. job{j['id']}\n".encode()


def _note(line: bytes, j: dict) -> tuple:
    """Insert a dated note after the 'body' line of an addendum on the line, chosen by the job's draw."""
    nums = AN.ledger_numbers(line.decode("utf-8"))
    n = nums[int(j["pick"] * len(nums))]
    head = f"## Addendum {n} — ".encode()
    i = line.index(head)
    k = line.index(b"\n", line.index(b"body", i)) + 1
    # distinct text per note: two notes side by side must not read as one correction carried twice (CL-144)
    words = hashlib.sha256(f"{j['id']}-{j['t0']}".encode()).hexdigest()
    return line[:k] + f"{words} noted {j['id']}\n".encode() + line[k:], n


def simulate(world: dict, arm: str, store: str) -> collections.Counter:
    c = collections.Counter()
    line = START
    state = {}
    q = []                                            # (time, seq, kind, job id)
    for j in world["jobs"]:
        heapq.heappush(q, (j["t0"], j["id"], "arrive", j["id"]))
    jobs = {j["id"]: j for j in world["jobs"]}
    turn_free, seq = 0.0, 10 ** 6
    while q:
        t, _, kind, jid = heapq.heappop(q)
        j = jobs[jid]
        s = state.setdefault(jid, {"tries": 0})
        if kind == "arrive":
            s["base"] = line
            if j["note"]:
                s["mine"], s["under"] = _note(line, j)
                s["n"] = None
            else:
                if arm in ("R", "RB"):
                    s["n"] = AN.take(store, line.decode("utf-8"), j["session"], at=f"{t:.0f}")
                else:
                    s["n"] = max(AN.ledger_numbers(line.decode("utf-8"))) + 1
                s["cited"] = s["n"]
                s["mine"] = line + _block(s["n"], j)
            if j["abandon"]:
                if s["n"] is not None and arm in ("R", "RB"):
                    AN.release(store, s["n"], j["session"], at=f"{t:.0f}", why="abandoned")
                    c["gaps"] += 1
                continue
            seq += 1
            heapq.heappush(q, (t + j["write"] + j["dry"][0], seq, "ask", jid))
            continue
        # kind == "ask": the turn is one server; the landing runs inside it
        start = max(t, turn_free)
        k = s["tries"]
        took = j["commit"][min(k, 11)]
        turn_free = start + took
        head_text = line.decode("utf-8")
        new = s["mine"] if line == s["base"] else None
        why = ""
        if new is None and arm in ("B", "RB"):
            r = AN.rebase(s["base"], s["mine"], line)
            new, why = r.data, r.why
        elif new is None:
            why = "moved"
        if new is not None:
            reasons = []
            if arm in ("R", "RB"):
                reasons += AN.landing_reasons(head_text, new.decode("utf-8"), j["session"],
                                              AN.read_rows(store))
            v = LSTG.prove_stageable(head_text, new.decode("utf-8"),
                                     mine=[s["n"]] if s["n"] is not None else [],
                                     notes_under=[s["under"]] if s.get("under") is not None else [])
            reasons += list(v.reasons)
            if reasons:
                why, new = "; ".join(reasons), None
        if new is None:
            c["lost"] += 1
            s["tries"] += 1
            if s["tries"] > MAX_TRIES:          # a bounded world: a lander gives up, counted
                c["gave_up"] += 1
                continue
            # sync and rebuild on the line as it stands; a hand-picked number is re-chosen
            s["base"] = line
            if s["n"] is None:
                s["mine"], s["under"] = _note(line, j)
            else:
                if arm in ("S", "B"):
                    n2 = max(AN.ledger_numbers(head_text)) + 1
                    if n2 != s["n"]:
                        s["n"] = n2
                        if not s.get("stale"):
                            s["stale"] = True
                            c["stale_citations"] += 1
                s["mine"] = line + _block(s["n"], j)
            seq += 1
            heapq.heappush(q, (turn_free + j["dry"][min(s["tries"], 11)], seq, "ask", jid))
            continue
        # the byte check: the line's ledger plus exactly the lander's change
        if AN._proved(s["base"], s["mine"], line, new) is not None:
            c["byte_failures"] += 1
        line = new
        c["landed"] += 1
        if s.get("n") is not None and s["n"] != s["cited"] and not s.get("stale"):
            c["stale_citations"] += 1
    nums = AN.ledger_numbers(line.decode("utf-8"))
    c["duplicates"] = sum(v - 1 for v in collections.Counter(nums).values() if v > 1)
    return c


def run(seeds, worlds: int) -> dict:
    out = {}
    for seed in seeds:
        rng = random.Random(seed)
        tot = {a: collections.Counter() for a in ARMS}
        for _ in range(worlds):
            w = draw(rng)
            for a in ARMS:
                with tempfile.TemporaryDirectory(prefix="mc1069-") as d:
                    tot[a] += simulate(w, a, os.path.join(d, "numbers.jsonl"))
        out[seed] = {a: dict(tot[a]) for a in ARMS}
    return out


def verdict(res: dict) -> dict:
    checks = {}
    for seed, r in res.items():
        g = lambda a, k: r[a].get(k, 0)    # noqa: E731
        checks[seed] = {
            "RED S lost>0 and stale>0": g("S", "lost") > 0 and g("S", "stale_citations") > 0,
            "RED R lost>0": g("R", "lost") > 0,
            "RED B lost>0 or stale>0": g("B", "lost") > 0 or g("B", "stale_citations") > 0,
            "GREEN RB lost=0": g("RB", "lost") == 0,
            "GREEN RB stale=0": g("RB", "stale_citations") == 0,
            "GREEN RB duplicates=0": g("RB", "duplicates") == 0,
            "GREEN RB byte_failures=0": g("RB", "byte_failures") == 0,
        }
    ok = all(all(v.values()) for v in checks.values())
    return {"checks": {str(k): v for k, v in checks.items()}, "gate": "GREEN" if ok else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--fresh", action="store_true", help="one OS-drawn seed, printed")
    ap.add_argument("--artifact")
    a = ap.parse_args(argv)
    if a.fresh:
        seeds = [int.from_bytes(os.urandom(4), "big")]
        print(f"fresh seed: {seeds[0]}")
    else:
        seeds = a.seed or list(R24["seeds"]["fixed"])
    res = run(seeds, a.worlds)
    v = verdict(res)
    print(json.dumps({"results": {str(k): r for k, r in res.items()}, **v}, indent=1))
    if a.artifact:
        from adaptive_apex.governance import gate_report
        text = json.dumps({"seeds": seeds, "worlds": a.worlds,
                           "results": {str(k): r for k, r in res.items()}, **v}, indent=1)
        gate_report.write_record(text + "\n", a.artifact)     # never over a record that says something else
    return 0 if v["gate"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
