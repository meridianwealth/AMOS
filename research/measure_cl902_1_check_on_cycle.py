r"""R-CL902-1, step 1: should `tools/register_order.py --check` read RED on a declared cycle?
Each option broken alone on our stores.

    py -3.14 research/measure_cl902_1_check_on_cycle.py [--record PATH] [--since DATE] [--history N]

READ-ONLY. Writes nothing but its own record when `--record` is given (through
`gate_report.write_record`, which never overwrites one). The vault is read from its working
copy and through `git show`, never checked out. The tool on disk is not touched: the two
order rules are applied through `research/measure_f242_order_rule.py`'s `rule()` (T = the rule
before R-CL902-2 option D, frozen there; D = the rule shipped at a366f96e).

THE OPTIONS (what `--check` and `--write` do on a declared cycle):

  i    RED on a cycle, column current or not; `--write` not refused (AS BUILT, 89ef7ccc).
  ii   GREEN on a cycle when the column is current; the cycle is PRINTED as a warning.
  iii  as i, AND `--write` REFUSED on a cycle (the column is left as it was).
  iv   RED on a cycle only when a cycle row is ordered BEFORE its live blocker (the order
       test's own failure), else as ii.
  v    (added in step 3, broken here first) a DISTINCT exit on a cycle with a current column:
       0 current, 1 stale, 2 cycle only (the diff / Terraform convention).
  vi   (added in step 3, broken here first) as ii by default; RED on a cycle only under an
       opt-in `--strict` (the POSIX tsort `-w` convention). No consumer passes it today, so
       every consumer reads the default.

WHAT IS MEASURED:

  * per commit of `05-build/open-items.md` since `--since` (newest `--history`), under the
    rule of its day (T before the vault regeneration under D at 27ed3e9, D from it): a
    declared cycle?  the order test red?  the stored column stale?  -> each option's
    `--check` exit, and where it DISAGREES with the order test;
  * each cycle EPISODE (a run of consecutive commits that declare the same cycle): first and
    last commit, wall-clock length, and how many of its commits had the column stale (the
    commits on which option iii's refused `--write` would have left a stale column);
  * the live register now, under D, and two plants on its bytes in a scratch copy: a two-row
    cycle by the token, and its twin (one name). Per option: the exit of `--check`, and
    WHICH TESTS go red (the order test, the live no-cycle test, the anti-drift pin
    `test_the_written_column_matches_what_the_register_implies`, which asserts `--check`
    reads 0).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))

from tools import register_order as RO  # noqa: E402
import measure_f242_order_rule as M  # noqa: E402

REL = "05-build/open-items.md"
OPTIONS = ("i", "ii", "iii", "iv", "v", "vi")
#: the vault commit at which amos-assistant regenerated the Order column under D (2026-11-20
#: 14:36:08Z). Before it the stored column was written by T; from it, by D. Derived from the
#: vault's own log, not chosen.
D_REGEN = "27ed3e9"


def _git(repo, *args) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True).stdout


def state(text, rule):
    """(cycle paths, order-test violations, stale rows) of one register text under one rule."""
    rows = M.rows_of(text)
    with M.rule(rule):
        got = M.reading(rows, rule)
        want = RO._orders(rows)
    stale = sorted(r.seq for r in rows
                   if RO.ORDER_COL in r and r.get(RO.ORDER_COL, "").strip() != want[r.seq])
    return got["cycles"], got["violations"], stale


def exits(cycles, violations, stale):
    """`--check`'s exit under each option, and whether `--write` writes."""
    cyc, viol, st = bool(cycles), bool(violations), bool(stale)
    return {
        "i": {"check": int(st or cyc), "write_refused": False},
        "ii": {"check": int(st), "write_refused": False},
        "iii": {"check": int(st or cyc), "write_refused": cyc},
        "iv": {"check": int(st or (cyc and viol)), "write_refused": False},
        "v": {"check": 1 if st else (2 if cyc else 0), "write_refused": False},
        "vi": {"check": int(st), "write_refused": False, "strict_check": int(st or cyc)},
    }


def history(vault, since, limit):
    log = _git(vault, "log", f"--since={since}", "--format=%h %cI", "--", REL).decode().split("\n")
    log = [l.split() for l in log if l.strip()][:limit]
    regen_t = _git(vault, "log", "-1", "--format=%cI", D_REGEN).decode().strip()
    per = []
    for sha, when in reversed(log):          # oldest first
        try:
            text = _git(vault, "show", f"{sha}:{REL}").decode("utf-8")
        except subprocess.CalledProcessError:
            continue
        rule = "D" if when >= regen_t else "T"
        try:
            cycles, viol, stale = state(text, rule)
        except SystemExit:
            continue
        per.append({"sha": sha, "when": when, "rule": rule, "cycles": cycles,
                    "violations": viol, "stale": len(stale),
                    "exits": exits(cycles, viol, stale)})
    tally = {o: {"check_red": 0, "red_order_test_green": 0, "green_order_test_red": 0,
                 "write_refused": 0, "write_refused_while_stale": 0} for o in OPTIONS}
    base = {"commits": len(per), "cycle": 0, "order_test_red": 0, "stale": 0,
            "order_test_red_no_cycle": 0, "cycle_order_test_green": 0}
    for p in per:
        cyc, ot, st = bool(p["cycles"]), bool(p["violations"]), bool(p["stale"])
        base["cycle"] += cyc
        base["order_test_red"] += ot
        base["stale"] += st
        base["order_test_red_no_cycle"] += ot and not cyc
        base["cycle_order_test_green"] += cyc and not ot
        for o in OPTIONS:
            e, t = p["exits"][o], tally[o]
            t["check_red"] += e["check"]
            t["red_order_test_green"] += e["check"] and not ot
            t["green_order_test_red"] += (not e["check"]) and ot
            t["write_refused"] += e["write_refused"]
            t["write_refused_while_stale"] += e["write_refused"] and st
    episodes, cur = [], None
    for p in per:
        key = json.dumps(p["cycles"])
        if p["cycles"] and cur and cur["key"] == key:
            cur["last"], cur["last_when"] = p["sha"], p["when"]
            cur["commits"] += 1
            cur["stale_commits"] += bool(p["stale"])
            cur["order_test_red"] += bool(p["violations"])
            continue
        if cur:
            cur["ended_by"] = p["sha"]
            episodes.append(cur)
            cur = None
        if p["cycles"]:
            cur = {"key": key, "cycles": p["cycles"], "first": p["sha"], "first_when": p["when"],
                   "last": p["sha"], "last_when": p["when"], "commits": 1,
                   "stale_commits": bool(p["stale"]), "order_test_red": bool(p["violations"]),
                   "rule": p["rule"]}
    if cur:
        cur["ended_by"] = None
        episodes.append(cur)
    for ep in episodes:
        a = dt.datetime.fromisoformat(ep["first_when"])
        b = dt.datetime.fromisoformat(ep["last_when"])
        ep["hours_first_to_last"] = round((b - a).total_seconds() / 3600, 2)
        del ep["key"]
    return {"since": since, "oldest": per[0]["sha"] if per else None,
            "newest": per[-1]["sha"] if per else None, "regen_under_D": D_REGEN,
            "base": base, "per_option": tally, "episodes": episodes,
            "rule_counts": {r: sum(1 for p in per if p["rule"] == r) for r in ("T", "D")}}


def _append(text, seq, extra):
    pairs = RO.split_lines(text)
    lines = [b for b, _e in pairs]
    _s, header, rows, idx = RO._parse_lines(lines)
    at = header.index("Blocked on")
    (i, row), = [(i, r) for i, r in zip(idx, rows) if r.seq == seq]
    lines[i] = RO._replace_cell(lines[i], at, row["Blocked on"] + extra)
    return "".join(b + e for b, (_o, e) in zip(lines, pairs))


def plants(text):
    """The live register under D, a planted cycle and its twin, each with the column REGENERATED
    (so only the cycle can make `--check` red), and which tests each option reds."""
    rows = M.rows_of(text)
    _by, _b, lb, _u = RO.analyse(rows)
    free = sorted(r.seq for r in rows if not r.settled and not lb[r.seq]
                  and RO._SEQ_RE.fullmatch(r.seq))
    a, b = free[0], free[1]
    worlds = {
        "live": text,
        "plant_cycle": _append(_append(text, a, f" BLOCKED-BY: {b}."), b, f" BLOCKED-BY: {a}."),
        "twin_one_name": _append(text, a, f" BLOCKED-BY: {b}."),
    }
    out = {"plant_rows": [a, b]}
    for name, t in worlds.items():
        regen, _changed = RO.plan_write(t)
        cycles, viol, stale = state(regen, "D")
        ex = exits(cycles, viol, stale)
        tests = {}
        for o in OPTIONS:
            red = []
            if viol:
                red.append("order_test")
            if cycles:
                red.append("live_no_cycle_test")
            if ex[o]["check"]:          # the pin asserts == 0
                red.append("anti_drift_pin")
            if ex[o]["check"] != 0:      # F46_fix_order_cell.py refuses on != 0
                red.append("F46_refuses_a_correct_fix")
            tests[o] = {"check": ex[o]["check"], "write_refused": ex[o]["write_refused"],
                        "tests_red": red}
        out[name] = {"cycles": cycles, "violations": viol, "stale_after_write": len(stale),
                     "per_option": tests}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--record")
    ap.add_argument("--since", default="2026-10-20")
    ap.add_argument("--history", type=int, default=2000)
    args = ap.parse_args(argv)
    vault = RO.DEFAULT_REGISTER.parents[1]
    text = RO.DEFAULT_REGISTER.read_bytes().decode("utf-8")
    out = {
        "tree_head": _git(ROOT, "rev-parse", "--short", "HEAD").decode().strip(),
        "vault_head": _git(vault, "rev-parse", "--short", "HEAD").decode().strip(),
        "live_check_exit_today": None,
        "plants": plants(text),
        "history": history(vault, args.since, args.history),
    }
    cycles, viol, stale = state(text, "D")
    out["live_check_exit_today"] = {"cycles": cycles, "violations": viol, "stale": len(stale)}
    print(json.dumps(out, indent=1, sort_keys=True))
    if args.record:
        from adaptive_apex.governance import gate_report
        kept = gate_report.write_record(json.dumps(out, indent=1, sort_keys=True) + "\n", args.record)
        print(f"\nrecord: {kept}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
