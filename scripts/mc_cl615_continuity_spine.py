r"""MC gate for F148 / CL-615, the continuity spine: does the dead-holder reading ever call a running session
dead, and does the progress block survive every start-hook output it can meet?

    py -3.14 scripts/mc_cl615_continuity_spine.py [--worlds 4000] [--seed 615] [--out PATH]

R24 legs: S = the Claude Code hooks reference and statusline docs (read 2026-11-10, research note's Sources A1-A4);
M = this tree's stores (the registry's 8 entries and prod-2f's held claim, the start hook's 9,486-byte output;
research/R-CL615-continuity-spine.md, Measured); X = this simulation.

PRE-REGISTERED (fixed before the first run; research/R-CL615-continuity-spine.md, Simulation):
  D1  on worlds of sessions that restart under one name (a dead old registry entry beside a live new one), crash
      (an entry left behind, its pid gone), exit cleanly (no entry) or are unreadable (the OS read fails), the
      shipped reading `build_progress.dead_holders` over `registry_names` NEVER reads a running session DEAD
      (wrong-dead 0 of every running holder), and reads DEAD on every holder whose every entry is readable and gone.
  D2  it reads an unreadable holder UNREAD, never DEAD, on every world.
  D3  each alternative arm shows the failure the shipped rule exists to avoid: `newest_entry` (read only the
      newest registry entry per name) and `name_only` (dead = no registry file names it, pid never read) each read a
      running or a crashed session wrong on more than 1% of their worlds.
  B1  on worlds of 1 to 4 open hands with progress text of random length (up to 5,000 characters a field) put through
      the shipped `progress_block` and the start hook's `fit` together with a rules text of the measured length, every
      hand's NEXT line that `progress_block` emitted is present in the start output, and the output is within the
      start hook's BUDGET (plus its own cut marker), on 100% of worlds.
  PLANTS  read through the shipped functions: prod-2f's shape (one claim, no registry entry) reads DEAD; a restart
      (dead entry plus live entry) reads nothing; an unreadable entry reads UNREAD.

ARMS (D): shipped, newest_entry, name_only.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import build_progress as BP  # noqa: E402
from adaptive_apex.health import fix_loop as fl  # noqa: E402
from tools.hooks import session_start as SS  # noqa: E402

KINDS = ("running", "restarted", "crashed", "exited", "unreadable")
RULES_CHARS = 6_000        # measured: the start output less its progress block, 2026-11-10 (9,486 bytes in all)


def world(rng):
    """(registry entries, alive map, claims, truth) for a handful of sessions."""
    entries, alive, claims, truth = [], {}, [], {}
    pid = 100
    for i in range(rng.randint(1, 6)):
        name, kind = f"s{i}", rng.choice(KINDS)
        truth[name] = kind
        claims.append({"session": name, "cluster": f"F{i}", "units": [f"f{i}.py"]})
        if kind == "running":
            pid += 1; entries.append({"pid": pid, "name": name, "t": 2}); alive[pid] = True
        elif kind == "restarted":
            pid += 1; entries.append({"pid": pid, "name": name, "t": 1}); alive[pid] = False
            pid += 1; entries.append({"pid": pid, "name": name, "t": rng.choice((0, 2))}); alive[pid] = True
        elif kind == "crashed":
            pid += 1; entries.append({"pid": pid, "name": name, "t": 1}); alive[pid] = False
        elif kind == "unreadable":
            pid += 1; entries.append({"pid": pid, "name": name, "t": 1}); alive[pid] = None
        # exited: no entry at all
    rng.shuffle(entries)
    return entries, alive, claims, truth


def reading(arm, entries, alive, claims):
    if arm == "shipped":                   # the shipped reader over a real registry folder, never a copy of its rule
        import shutil
        import tempfile
        d = tempfile.mkdtemp(prefix="mc615_")
        try:
            for i, e in enumerate(entries):
                Path(d, f"{i}.json").write_text(json.dumps(e), encoding="utf-8")
            reg = BP.registry_names(d, lambda e: alive[e["pid"]])
        finally:
            shutil.rmtree(d, ignore_errors=True)
        return {x["session"]: x["state"] for x in BP.dead_holders(claims, reg)}
    if arm == "newest_entry":
        newest = {}
        for e in entries:
            if e["name"] not in newest or e["t"] > newest[e["name"]]["t"]:
                newest[e["name"]] = e
        out = {}
        for c in claims:
            e = newest.get(c["session"])
            if e is None or alive[e["pid"]] is False:
                out[c["session"]] = "DEAD"
            elif alive[e["pid"]] is None:
                out[c["session"]] = "UNREAD"
        return out
    named = {e["name"] for e in entries}
    return {c["session"]: "DEAD" for c in claims if c["session"] not in named}


def run_dead(n, seed):
    rng = random.Random(seed)
    res = {a: {"worlds": 0, "wrong_world": 0, "wrong_dead": 0, "running": 0, "missed_dead": 0,
               "gone": 0, "unread_as_dead": 0} for a in ("shipped", "newest_entry", "name_only")}
    for _ in range(n):
        entries, alive, claims, truth = world(rng)
        for arm, r in res.items():
            got = reading(arm, entries, alive, claims)
            r["worlds"] += 1
            bad = False
            for s, kind in truth.items():
                st = got.get(s)
                if kind in ("running", "restarted"):
                    r["running"] += 1
                    if st == "DEAD":
                        r["wrong_dead"] += 1; bad = True
                elif kind in ("crashed", "exited"):
                    r["gone"] += 1
                    if st != "DEAD":
                        r["missed_dead"] += 1; bad = True
                elif st == "DEAD":
                    r["unread_as_dead"] += 1; bad = True
            r["wrong_world"] += bad
    return res


def run_budget(n, seed):
    rng = random.Random(seed + 1)
    ok = 0
    worst = 0
    for _ in range(n):
        views = []
        for h in range(rng.randint(1, 4)):
            nxt = f"NEXT-{h}-" + "n" * rng.randint(0, 5000)
            views.append({"key": f"F{h}#1", "session": "s", "count": 1, "previous": None,
                          "latest": {"step": rng.randint(1, fl.DRILL_STEPS), "next": nxt, "on": "d",
                                     "files": ["f" * rng.randint(1, 300)] * rng.randint(0, 20),
                                     "evidence": "e" * rng.randint(0, 5000)}})
        block = fl.progress_block(views)
        emitted = [ln for ln in block.splitlines() if "NEXT: " in ln]
        rules = "STANDING RULES\n" + "r" * RULES_CHARS
        clauses = "".join(f"\n\n28.{c} " + "c" * 400 for c in "ABCDEFG")
        out = SS.fit("\n".join(["HEAD", "SESSION s", "", block, "", rules]) + clauses)
        worst = max(worst, len(out))
        if all(ln in out for ln in emitted) and len(out) <= SS.BUDGET + 120:
            ok += 1
    return {"worlds": n, "ok": ok, "worst_len": worst, "budget": SS.BUDGET}


def plants(tmp: Path):
    d = tmp / "sessions"
    d.mkdir(parents=True, exist_ok=True)
    for i, e in enumerate([{"pid": 1, "name": "restart"}, {"pid": 2, "name": "restart"},
                           {"pid": 3, "name": "blind"}]):
        (d / f"{i}.json").write_text(json.dumps(e), encoding="utf-8")
    reg = BP.registry_names(str(d), lambda e: {1: False, 2: True, 3: None}[e["pid"]])
    got = BP.dead_holders([{"session": "adaptive-apex-oneclick-prod-2f", "cluster": "F131", "units": ["a", "b", "c"]},
                           {"session": "restart", "cluster": "F1", "units": []},
                           {"session": "blind", "cluster": "F2", "units": []}], reg)
    return {x["session"]: x["state"] for x in got}


def judge(dead, budget, pl):
    fails = []
    s = dead["shipped"]
    if s["wrong_dead"]:
        fails.append(f"D1: shipped read {s['wrong_dead']} running holder(s) DEAD")
    if s["missed_dead"]:
        fails.append(f"D1: shipped missed {s['missed_dead']} gone holder(s)")
    if s["unread_as_dead"]:
        fails.append(f"D2: shipped read {s['unread_as_dead']} unreadable holder(s) DEAD")
    for arm in ("newest_entry", "name_only"):
        r = dead[arm]
        if r["wrong_world"] / r["worlds"] <= 0.01:
            fails.append(f"D3: {arm} wrong on only {r['wrong_world']}/{r['worlds']} worlds")
    if budget["ok"] != budget["worlds"]:
        fails.append(f"B1: {budget['worlds'] - budget['ok']} worlds lost a NEXT line or overran")
    if pl != {"adaptive-apex-oneclick-prod-2f": "DEAD", "blind": "UNREAD"}:
        fails.append(f"PLANTS: {pl}")
    return fails


def main(argv=None) -> int:
    import tempfile
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--worlds", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=615)
    ap.add_argument("--out", help="write the JSON result here")
    a = ap.parse_args(argv)
    dead = run_dead(a.worlds, a.seed)
    budget = run_budget(min(a.worlds, 1000), a.seed)
    with tempfile.TemporaryDirectory() as td:
        pl = plants(Path(td))
    fails = judge(dead, budget, pl)
    out = {"R24": "S hooks/statusline docs; M registry and start-hook measurements; X this simulation",
           "seed": a.seed, "worlds": a.worlds, "dead": dead, "budget": budget, "plants": pl,
           "fails": fails, "verdict": "GREEN" if not fails else "RED"}
    for arm, r in dead.items():
        print(f"{arm:13s} worlds {r['worlds']:5d} wrong {r['wrong_world']:5d} wrong_dead {r['wrong_dead']:5d} "
              f"missed_dead {r['missed_dead']:5d} unread_as_dead {r['unread_as_dead']:4d}")
    print(f"budget        worlds {budget['worlds']} ok {budget['ok']} worst {budget['worst_len']} "
          f"(budget {budget['budget']})")
    print("PLANTS", pl)
    print("VERDICT", out["verdict"], *fails, sep="\n  ")
    if a.out:
        from adaptive_apex.governance import gate_report
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(json.dumps(out, indent=1), a.out)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
