"""R-CL902-1 step 4 gate: what should `tools/register_order.py --check` exit on a declared cycle?

    py -3.14 scripts/mc_cl902_1_check_on_cycle.py [--seed N | --fresh] [--plant ii_reads_cycle|ii_refuses_write|ii_silent] [--write]

Seeded worlds of registers whose truth is known by construction (is a cycle declared, is the stored column current).
Every check runs on the SHIPPED path: the register is written to a scratch file, its column by `RO.plan_write`, and
`RO.check_column` is run on it with its printed lines captured. Every option, i included, is derived from that run's
printed `STALE:` and `CYCLE:` lines. (As committed at 4acb0d5f, i was the shipped exit, which was i's until ii was
built as a PROVISIONAL on 2026-11-20; i is now FROZEN here as "1 if STALE or CYCLE", so a rerun after the build still
scores i. The records of 2026-11-20 stand on the first form, and the frozen form reproduces their digests.) Pre-registration: `research/R-CL902-1-check-on-cycle-ask.md`,
"5. Step 4: pre-registration" (95fbd116). Reads no store and writes nothing but its own record under `--write`.

DETERMINISM: every draw is seeded by argument (`--fresh` draws the seed from the operating system once, prints it and
records it); no clock is read.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import random
import re
import sys
import tempfile
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from tools import register_order as RO  # noqa: E402

R24 = {
    "red": ["--plant ii_reads_cycle: ii given i's exit breaks G2, G3 and G6",
            "--plant ii_refuses_write: ii refuses --write on a cycle breaks G4",
            "--plant ii_silent: the CYCLE lines dropped from the output breaks G7"],
    "green": ["G1-G8 on the same seeded worlds, every check through the shipped check_column"],
    "same_path": "each plant changes exactly one thing about how option ii is read; worlds, seeds and checks are shared",
    "seeds": {"fixed": [9021, 20261121], "fresh": "drawn from the operating system at the run, printed and recorded"},
}
PLANTS = ("ii_reads_cycle", "ii_refuses_write", "ii_silent")
OPTIONS = ("i", "ii", "iii", "iv", "v", "vi")
KINDS = ("H", "S", "C", "CS")
N_REGISTERS = 300
#: Live rows per register, uniform (chosen a priori around the live register's 46 to 48, step 1).
LIVE_MIN, LIVE_MAX = 20, 60
#: A live cell says "nothing." with this probability, else declares one or two earlier live rows (chosen a priori).
P_NOTHING = 0.7

HEAD = "| Seq | Order | id | Item | Status | Blocked on | Owner | Tier | Workstream |"
RULE = "|---|---|---|---|---|---|---|---|---|"
TOKEN = RO.TOKEN


def _row(seq, status, blocked, tier, ws):
    return f"| {seq} | x | ID-{seq} | item {seq} | {status} | {blocked} | engineering | {tier} | {ws} |"


def draw_register(rng):
    """(lines, live seqs). The declared graph is acyclic: a live row names only EARLIER live rows."""
    n_live = rng.randint(LIVE_MIN, LIVE_MAX)
    n_done = rng.randint(0, 2 * n_live)
    live = [f"A{i}" for i in range(1, n_live + 1)]
    cells = {}
    for k, s in enumerate(live):
        if k == 0 or rng.random() < P_NOTHING:
            cells[s] = "nothing."
        else:
            named = rng.sample(live[:k], min(k, rng.choice((1, 2))))
            cells[s] = f"{TOKEN} {', '.join(named)}."
    rows = [_row(s, "OPEN", cells[s], rng.choice("123"), f"w{rng.randint(1, 4)}") for s in live]
    rows += [_row(f"B{i}", "BUILT", "nothing.", rng.choice("123"), f"w{rng.randint(1, 4)}")
             for i in range(1, n_done + 1)]
    rng.shuffle(rows)
    return ["# Register", "", HEAD, RULE] + rows + ["", "tail"], live


def _text(lines):
    return "\n".join(lines) + "\n"


def _set_cell(text, seq, col, fn):
    """`text` with row `seq`'s `col` cell replaced by fn(old)."""
    pairs = RO.split_lines(text)
    lines = [b for b, _e in pairs]
    _s, header, rows, idx = RO._parse_lines(lines)
    at = header.index(col)
    (i, row), = [(i, r) for i, r in zip(idx, rows) if r.seq == seq]
    lines[i] = RO._replace_cell(lines[i], at, fn(row.get(col, "")))
    return "".join(b + e for b, (_o, e) in zip(lines, pairs))


def regen(text):
    return RO.plan_write(text)[0]


def plant_cycle(text, rng, live):
    """A two- or three-row cycle among live rows, declared by the token. Returns (text, members)."""
    k = rng.choice((2, 3))
    members = rng.sample(live, k)
    for a, b in zip(members, members[1:] + members[:1]):
        text = _set_cell(text, a, "Blocked on", lambda old, b=b: f"{old} {TOKEN} {b}.")
    return text, members


def make_stale(text, rng, live):
    seq = rng.choice(live)
    return _set_cell(text, seq, RO.ORDER_COL, lambda old: "999")


def check(text, tmp):
    """The SHIPPED check on `text`: (exit, printed output)."""
    from adaptive_apex.governance import gate_report
    # a scratch copy outside artifacts/: write_record writes it as given (its own docstring)
    p = gate_report.write_record(text, Path(tmp) / "open-items.md")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = RO.check_column(p)
    return code, buf.getvalue()


def order_test_red(text):
    rows = RO._parse_lines([b for b, _e in RO.split_lines(text)])[2]
    order, _u, live_blockers = RO.plan(rows)
    pos = {r.seq: i for i, r in enumerate(order)}
    return any(b in pos and not pos[b] < pos[r.seq] for r in order for b in live_blockers[r.seq])


def no_cycle_test_red(text):
    rows = RO._parse_lines([b for b, _e in RO.split_lines(text)])[2]
    return bool(RO.declared_cycles(rows))


def read_options(code, out, order_red, plant):
    """Each option's exit, and whether its `--write` is refused, from ONE shipped run."""
    stale, cyc = "STALE:" in out, "CYCLE:" in out
    if not (stale or cyc or "OK:" in out):
        raise SystemExit(f"REFUSED: the shipped check printed none of STALE:, CYCLE:, OK: -- {out[:200]!r}")
    ex = {
        "i": 1 if (stale or cyc) else 0,      # FROZEN: as built at 89ef7ccc, before ii
        "ii": 1 if stale else 0,
        "iii": 1 if (stale or cyc) else 0,
        "iv": 1 if (stale or (cyc and order_red)) else 0,
        "v": 1 if stale else (2 if cyc else 0),
        "vi": 1 if stale else 0,
    }
    refused = {o: False for o in OPTIONS}
    refused["iii"] = cyc
    if plant == "ii_reads_cycle":
        ex["ii"] = ex["i"]
    if plant == "ii_refuses_write":
        refused["ii"] = cyc
    return ex, refused


def score_world(text, rng, live, members, plant, tmp):
    """One world: every consumer under every option."""
    code, out = check(text, tmp)
    if plant == "ii_silent":
        out_ii = "\n".join(l for l in out.splitlines() if not l.startswith("CYCLE:") and " -> " not in l
                           and "same knot" not in l)
    else:
        out_ii = out
    order_red = order_test_red(text)
    ex, refused = read_options(code, out, order_red, plant)
    stale = "STALE:" in out
    # FIXER: blank one live row's Order cell, write the computed value back, refuse if the check is not 0.
    seq = rng.choice(live)
    rows = RO._parse_lines([b for b, _e in RO.split_lines(text)])[2]
    want = RO._orders(rows)[seq]
    blanked = _set_cell(text, seq, RO.ORDER_COL, lambda old: "")
    fixed = _set_cell(blanked, seq, RO.ORDER_COL, lambda old: want)
    fcode, fout = check(fixed, tmp)
    fex, _r = read_options(fcode, fout, order_test_red(fixed), plant)
    # WRITER: a new live row, then --write (refused where the option refuses on a cycle).
    new_seq = f"A{len(live) + 1}"
    lines = text.split("\n")
    at = max(i for i, l in enumerate(lines) if l.startswith("| "))
    lines.insert(at + 1, _row(new_seq, "OPEN", "nothing.", "2", "w1").replace("| x |", "|  |", 1))
    grown = "\n".join(lines)
    regrown = regen(grown)
    per = {}
    for o in OPTIONS:
        after = grown if refused[o] else regrown
        wcode, wout = check(after, tmp)
        per[o] = {
            "pin_red": ex[o] != 0,
            "pin_misleading": ex[o] != 0 and not stale,
            "fixer_refuses": fex[o] != 0,
            "stale_after_write": "STALE:" in wout,
            "exit_only_told": ex[o] != 0,
            "exit": ex[o],
        }
    # every planted member named as a whole Seq in what option ii prints (A1 must not match inside A12)
    said = all(re.search(rf"(?<![A-Za-z0-9]){m}(?![0-9A-Za-z])", out_ii) for m in members)
    return {"suite_red": order_red or no_cycle_test_red(text), "stale": stale, "cycle_printed": "CYCLE:" in out,
            "members_said_ii": said, "per": per}


def run(seed, plant):
    rng = random.Random(seed)
    tally = {k: {"n": 0, "suite_red": 0, "members_said_ii": 0,
                 "per": {o: {"pin_red": 0, "pin_misleading": 0, "fixer_refuses": 0, "stale_after_write": 0,
                             "exit_only_told": 0} for o in OPTIONS},
                 "iv_eq_i": 0, "vi_eq_ii": 0} for k in KINDS}
    with tempfile.TemporaryDirectory() as tmp:
        for _ in range(N_REGISTERS):
            lines, live = draw_register(rng)
            base = regen(_text(lines))
            cyc_text, members = plant_cycle(base, rng, live)
            cyc_text = regen(cyc_text)
            worlds = {
                "H": (base, []),
                "S": (make_stale(base, rng, live), []),
                "C": (cyc_text, members),
                "CS": (make_stale(cyc_text, rng, live), members),
            }
            for k, (text, mem) in worlds.items():
                w = score_world(text, rng, live, mem, plant, tmp)
                t = tally[k]
                t["n"] += 1
                t["suite_red"] += w["suite_red"]
                t["members_said_ii"] += w["members_said_ii"]
                t["iv_eq_i"] += w["per"]["iv"]["exit"] == w["per"]["i"]["exit"]
                t["vi_eq_ii"] += w["per"]["vi"]["exit"] == w["per"]["ii"]["exit"]
                for o in OPTIONS:
                    for m in ("pin_red", "pin_misleading", "fixer_refuses", "stale_after_write", "exit_only_told"):
                        t["per"][o][m] += w["per"][o][m]
    H, S, C, CS = (tally[k] for k in KINDS)
    n = N_REGISTERS
    ok = {
        "G1": C["suite_red"] == n and CS["suite_red"] == n,
        "G2": (C["per"]["ii"]["pin_red"] == 0 and H["per"]["ii"]["pin_red"] == 0
               and S["per"]["ii"]["pin_red"] == n and CS["per"]["ii"]["pin_red"] == n),
        "G3": C["per"]["ii"]["fixer_refuses"] == 0 and H["per"]["ii"]["fixer_refuses"] == 0,
        "G4": C["per"]["ii"]["stale_after_write"] == 0,
        "G5": (C["per"]["i"]["pin_red"] == n and C["per"]["i"]["fixer_refuses"] == n
               and C["per"]["iii"]["stale_after_write"] > 0),
        "G6": C["per"]["i"]["exit_only_told"] == n and C["per"]["ii"]["exit_only_told"] == 0,
        "G7": C["members_said_ii"] == n,
        "G8": (all(tally[k]["iv_eq_i"] == n and tally[k]["vi_eq_ii"] == n for k in KINDS)
               and C["per"]["v"]["pin_red"] == n),
    }
    return ok, tally


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    seed = random.SystemRandom().randrange(1, 10 ** 6) if a.fresh else a.seed
    ok, tally = run(seed, a.plant)
    verdict = "GREEN" if all(ok.values()) else "RED"
    body = json.dumps({"ok": ok, "tally": tally}, sort_keys=True)
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]
    for k in KINDS:
        t = tally[k]
        print(f"  {k:2s} n={t['n']} suite red {t['suite_red']}, members said under ii {t['members_said_ii']}")
        for o in OPTIONS:
            p = t["per"][o]
            print(f"     {o:3s} pin red {p['pin_red']:3d} (misleading {p['pin_misleading']:3d}), fixer refuses "
                  f"{p['fixer_refuses']:3d}, stale after write {p['stale_after_write']:3d}, exit-only told "
                  f"{p['exit_only_told']:3d}")
    print(f"  {ok}")
    print(f"VERDICT {verdict} ({sum(ok.values())} of {len(ok)}; plant={a.plant}; seed={seed}; "
          f"fresh={a.fresh}; digest {digest})")
    if a.write:
        from adaptive_apex.governance import gate_report
        name = f"gate_seed{seed}" + (f"_plant_{a.plant}" if a.plant else "") + ".json"
        kept = gate_report.write_record(
            json.dumps({"verdict": verdict, "ok": ok, "digest": digest, "seed": seed, "fresh": a.fresh,
                        "plant": a.plant, "tally": tally, "r24": R24}, indent=1, sort_keys=True) + "\n",
            os.path.join("artifacts", "cl902_1_check_on_cycle", name))
        print(f"  record: {kept}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
