r"""F91 / CL-388 — the row-move Monte Carlo (pre-registration addendum 13).

    py -3.14 scripts/mc_cl388_row_move.py             # worlds + verdict
    py -3.14 scripts/mc_cl388_row_move.py --out DIR   # also the record

Pre-registered in `artifacts/mc_f91_session_accountability/preregistration_addendum13.md`,
whose SHA-1 (`prereg_addendum13_sha1.txt`) was written before any code.

Three designs read the SAME seeded worlds:
  D0  HEAD's code - `assignments.py` loaded from the pre-fold commit, which
      ignores a `row_moved`; check R is board rows + all_rows, naming nothing
  D1  board-derived (the alternative): an assignment holds exactly what the
      board places in its cluster; no event, no naming
  D2  the build - `row_moved` in the real `fold`, the real `check_rows` and the
      real `moved_unheld`

Ground truth is each open row's ACCOUNTABLE cluster: a ruled move carries it
to the successor, a mistaken board edit does not. Metrics per design:
  U         a cluster whose own rows are all folded, which R fails naming no remedy
  L         a truly open row no OPEN assignment's reading holds and nothing names
            (as registered in addendum 13; reported, not decided on - it counts
            rows of never-handed clusters, which no design can hold)
  L_held    L restricted to rows some assignment held at any point (decides)
  M         a mistaken board edit after which the source no longer counts the
            row, and nothing names it; split into M_agree (the board and the
            ledger AGREE on an OPEN holder - a second error undid the first and
            no record carries the ruling: a stated LIMIT) and M_silent (decides)
Plus six SCRIPTED sequences (S1-S6) and four mutants, each disabling one part
of D2. Verdict (pre-registration addendum 14) GREEN iff D2 reads U = L_held =
M_silent = 0 and passes S1-S6, D0 reads U > 0, D1 reads L_held > 0 and
M_silent > 0, and every mutant is caught (a metric above D2's own, or a
failed scenario). Addendum 13's verdict, as registered, is printed beside it.

Every world is planted in a temporary directory; nothing is read from or
written to the live estate except the HEAD source read through `git show`.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import assignments as AS         # noqa: E402
from adaptive_apex.governance import handoff_check as HC       # noqa: E402
from adaptive_apex.governance.git_env import scrubbed          # noqa: E402
from adaptive_apex.health import assignment_health as AH       # noqa: E402

PREREG = (REPO / "artifacts" / "mc_f91_session_accountability"
          / "preregistration_addendum13.md")
PREREG14 = PREREG.with_name("preregistration_addendum14.md")
R24 = {
    "red": ["mutant no_move_event (HEAD's fold): must fail S1 and S3 and read U above D2",
            "mutant no_moved_in: must fail S3",
            "mutant no_receiving_note: must fail S6 and read U above D2",
            "mutant no_moved_unheld: must fail S4 and read L_held above D2"],
    "green": ["D2 on 2000 seeded worlds: U = L_held = M_silent = 0",
              "D2 passes S1-S6"],
    "same_path": "the same worlds and scenarios through the real writers, read by the real "
                 "fold, check_rows and moved_unheld, one part disabled per mutant",
    "seeds": {"fixed": [20261026], "fresh": "--seed <an unseen integer>"},
}
PRE_FOLD = "b1557241"            #: HEAD when the pre-registration was written
N_WORLDS, SEED = 2000, 20261026
P_HANDED, P_ADDED, P_RECORDED, P_SUCC_HANDED, P_MISTAKE, P_FOLDED = 0.8, 0.5, 0.5, 0.5, 0.15, 0.6


def head_assignments(sha: str = PRE_FOLD):
    """HEAD's `assignments.py` as a module, from git's own record of `sha`."""
    src = subprocess.run(["git", "-C", str(REPO), "show", f"{sha}:adaptive_apex/governance/assignments.py"],
                         capture_output=True, text=True, check=True, env=scrubbed()).stdout
    spec = importlib.util.spec_from_loader("_head_assignments", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__file__ = AS.__file__                   # its REPO constant; the fold reads no file
    sys.modules[spec.name] = mod                 # dataclasses resolve their module by name
    exec(compile(src, f"{sha}:assignments.py", "exec"), mod.__dict__)
    return mod


def world(rng: random.Random, root: Path) -> dict:
    """Plant one world through the REAL writers; return its board, truth and
    live open rows."""
    k = rng.randint(3, 6)
    keys = [f"F9{i}-PLANT" for i in range(k)]
    nxt = [900]

    def new():
        nxt[0] += 1
        return str(nxt[0])
    board = {c: [new() for _ in range(rng.randint(2, 5))] for c in keys}
    truth = {r: c for c, rs in board.items() for r in rs}
    assigned = [c for c in keys if rng.random() < P_HANDED]
    for c in assigned:
        AS.hand(c, f"s-{c}", by="plant", on="2026-11-01", rows=[f"CL-{r}" for r in board[c]], root=root)
        if rng.random() < P_ADDED:
            r = new()
            board[c].append(r)
            truth[r] = c
            AS.add_row(c, f"CL-{r}", by="door", on="2026-11-02", root=root)
    mistakes = []
    for _ in range(rng.randint(0, 2)):                       # RULED moves
        src = [c for c in assigned if board[c]]
        if not src:
            break
        a = rng.choice(src)
        r = rng.choice(board[a])
        b = rng.choice([c for c in keys if c != a])
        board[a].remove(r)
        board[b].append(r)
        truth[r] = b
        cur = AS.current(a, root)
        if rng.random() < P_RECORDED and r in {AS._norm(x) for x in cur.all_rows}:
            # a row A holds on the BOARD only needs no event: R reads the board
            AS.move_row(a, f"CL-{r}", moved_to=b, by="plant", on="2026-11-03",
                        why="planted ruling", root=root, board_rows=[f"CL-{x}" for x in board[b]])
        if b not in AS.load(root) and rng.random() < P_SUCC_HANDED:
            AS.hand(b, f"s-{b}", by="plant", on="2026-11-03",
                    rows=[f"CL-{x}" for x in board[b]], root=root)
    if rng.random() < P_MISTAKE:                              # an UNRULED board edit
        src = [c for c in assigned if board[c]]
        if src:
            a = rng.choice(src)
            r = rng.choice(board[a])
            b = rng.choice([c for c in keys if c != a])
            board[a].remove(r)
            board[b].append(r)
            mistakes.append((r, a))                           # truth stays a
    live = {r for r in truth if rng.random() >= P_FOLDED}
    return {"keys": keys, "board": board, "truth": truth, "live": live, "mistakes": mistakes,
            "events": AS._rows(AS.ledger_path(root))}


#: each disables ONE part of D2; each must make some metric non-zero
MUTANTS = ("no_move_event", "no_moved_in", "no_receiving_note", "no_moved_unheld")


def readings(w: dict, design: str, head_mod, mutant: str = "") -> dict:
    """{cluster: (held set, R ok, R named-every-failing-row)} plus named rows."""
    clusters = {c: SimpleNamespace(key=c, rows=tuple(rs), files=()) for c, rs in w["board"].items()}
    live = w["live"]
    if design == "D0":
        state = head_mod.fold(w["events"])
    elif design == "D1":
        state = AS.fold([e for e in w["events"] if e["event"] != "row_moved"])
    elif mutant == "no_move_event":
        state = head_mod.fold(w["events"])
    else:
        state = AS.fold(w["events"])
    if mutant == "no_moved_in":
        for hist in state.values():
            for x in hist:
                x.moved_in.clear()
    out, named, details = {}, set(), {}
    for c, hist in state.items():
        a = hist[-1]
        if a.state != "OPEN":
            continue
        board = set(w["board"][c])
        mine = {str(r).replace("CL-", "") for r in a.all_rows}
        if design == "D1":
            held = set(board)
            fail = sorted(held & live)
            ok, nm = not fail, False
        elif design == "D0":
            held = board | mine
            fail = sorted(held & live)
            ok, nm = not fail, False
        else:
            held = board | mine
            ok, detail = HC.check_rows(clusters[c], a, live, clusters,
                                       None if mutant == "no_receiving_note" else state)
            fail = sorted(held & live)
            nm = all(f"CL-{r} " in detail and ("move" in detail) for r in fail
                     if w["truth"].get(r) != c)
            for r in fail:
                if f"CL-{r} " in detail:
                    named.add(r)
            mu = [] if mutant in ("no_moved_unheld", "no_move_event") else                 AH.moved_unheld(c, a, state=state, clusters=clusters, open_rows=live)
            for f in mu:
                named.add(f["detail"].split()[0].replace("CL-", ""))
        out[c] = {"held": held, "ok": ok, "named": nm, "fail": fail}
        details[c] = detail if design == "D2" else ""
    return {"clusters": out, "named": named, "state": state, "details": details}


def _scenario(steps, live, board, mutant):
    """Run scripted `steps` through the REAL writers; return D2's readings."""
    hm = None if mutant != "no_move_event" else head_assignments()
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for fn, args, kw in steps:
            getattr(AS, fn)(*args, root=root, **kw)
        w = {"board": board, "live": set(live), "events": AS._rows(AS.ledger_path(root)),
             "truth": {}}
    return readings(w, "D2", hm, mutant)


def scripted(mutants=("",) + MUTANTS) -> dict:
    """The adversarial sequences the literature names (a correction appended,
    a move reversed, a second error after the first) - each a (steps, board,
    live, expectation over D2's readings). {mutant: {scenario: ok}}."""
    A, B, C = "F90-A", "F91-B", "F92-C"
    h = lambda c, rows, on="2026-11-01": ("hand", (c, f"s-{c}"), dict(by="p", on=on, rows=rows))
    add = lambda c, r: ("add_row", (c, r), dict(by="door", on="2026-11-02"))
    mv = lambda c, r, to, on="2026-11-03": ("move_row", (c, r), dict(moved_to=to, by="p", on=on,
                                                                     why="ruling"))
    S = {
        # S1 the CL-384 shape: added, moved by ruling, recorded, successor handed
        "S1_recorded_move_releases_source": (
            [h(A, ["CL-1"]), add(A, "CL-2"), h(B, ["CL-2"]), mv(A, "CL-2", B)],
            {A: ["1"], B: ["2"]}, {"2"},
            lambda rd: rd["clusters"][A]["ok"] and "2" in rd["clusters"][B]["held"]),
        # S2 ruled on the board, not recorded: the source names the move
        "S2_unrecorded_move_named": (
            [h(A, ["CL-1"]), add(A, "CL-2"), h(B, ["CL-3"])],
            {A: ["1"], B: ["3", "2"]}, {"2"},
            lambda rd: not rd["clusters"][A]["ok"] and "2" in rd["named"]),
        # S3 recorded into an OPEN successor, then a mistaken edit out of it
        "S3_second_error_after_move_named": (
            [h(A, ["CL-1", "CL-2"]), h(B, ["CL-3"]), mv(A, "CL-2", B)],
            {A: ["1"], B: ["3"], C: ["2"]}, {"2"},
            lambda rd: "2" in rd["clusters"][B]["held"] and "2" in rd["named"]),
        # S4 recorded to a successor nobody holds: MOVED_UNHELD
        "S4_move_to_unheld_named": (
            [h(A, ["CL-1", "CL-2"]), mv(A, "CL-2", B)],
            {A: ["1"], B: ["2"]}, {"2"},
            lambda rd: "2" in rd["named"]),
        # S5 a move reversed by a second ruling: the source holds it again
        "S5_move_back_restores": (
            [h(A, ["CL-1", "CL-2"]), h(B, ["CL-3"]), mv(A, "CL-2", B),
             mv(B, "CL-2", A, on="2026-11-04")],
            {A: ["1", "2"], B: ["3"]}, {"2"},
            lambda rd: "2" in rd["clusters"][A]["held"] and rd["clusters"][B]["ok"]),
        # S6 a mistaken board edit INTO a held cluster: the receiver names it
        "S6_receiving_end_named": (
            [h(A, ["CL-1", "CL-2"]), h(C, ["CL-4"])],
            {A: ["1"], C: ["4", "2"]}, {"2"},
            lambda rd: not rd["clusters"][C]["ok"] and "2" in rd["named"]
            and "holds it" in rd["details"][C]),
    }
    out = {}
    for m in mutants:
        out[m] = {}
        for name, (steps, board, live, expect) in S.items():
            try:
                out[m][name] = bool(expect(_scenario(steps, live, board, m)))
            except Exception as exc:                          # a refused step is a fail
                out[m][name] = False
                out.setdefault("errors", {})[f"{m}:{name}"] = repr(exc)
    return out


def ever_held(w: dict) -> set:
    """Rows some assignment held at any point: a hand-out's rows or a door add."""
    out = set()
    for e in w["events"]:
        out |= {AS._norm(r) for r in (e.get("rows") or []) if e["event"] == "handed"}
        if e["event"] == "row_added":
            out.add(AS._norm(e.get("row")))
    return out


def score(w: dict, rd: dict) -> dict:
    U = L = LH = M = MA = 0
    held_ever = ever_held(w)
    for c, v in rd["clusters"].items():
        own = [r for r, t in w["truth"].items() if t == c]
        done = all(r not in w["live"] for r in own)
        if done and not v["ok"] and not v["named"]:
            U += 1
    for r in w["live"]:
        if not any(r in v["held"] for v in rd["clusters"].values()) and r not in rd["named"]:
            L += 1
            LH += r in held_ever
    for r, a in w["mistakes"]:
        if r in w["live"] and a in rd["clusters"]:
            if r not in rd["clusters"][a]["held"] and r not in rd["named"]:
                M += 1
                # addendum 14: both records AGREE on an OPEN holder (the board
                # places the row where an assignment holds it) - a second error
                # undid the first and no record carries the ruling: a LIMIT
                home = [c for c, rs in w["board"].items() if r in rs]
                MA += bool(home and home[0] in rd["clusters"]
                           and r in rd["clusters"][home[0]]["held"])
    return {"U": U, "L": L, "L_held": LH, "M": M, "M_agree": MA, "M_silent": M - MA}


def run(n: int = N_WORLDS, seed: int = SEED) -> dict:
    head_mod = head_assignments()
    rng = random.Random(seed)
    zero = {"U": 0, "L": 0, "L_held": 0, "M": 0, "M_agree": 0, "M_silent": 0}
    tot = {d: dict(zero) for d in ("D0", "D1", "D2")}
    shapes = {"moves_recorded": 0, "mistakes": 0}
    mut = {m: dict(zero) for m in MUTANTS}
    for i in range(n):
        with tempfile.TemporaryDirectory() as td:
            w = world(rng, Path(td))
        shapes["moves_recorded"] += sum(1 for e in w["events"] if e["event"] == "row_moved")
        shapes["mistakes"] += len(w["mistakes"])
        for d in tot:
            s = score(w, readings(w, d, head_mod))
            for k in s:
                tot[d][k] += s[k]
        for m in MUTANTS:
            s = score(w, readings(w, "D2", head_mod, m))
            for k in s:
                mut[m][k] += s[k]
    # addendum 13's L, as registered: it also counts the open rows of clusters
    # never handed, which no design can hold (D0 and D2 read it identically),
    # so it is reported and not decided on. Addendum 14 decides on L_held.
    pred13 = {"D2_all_zero": all(tot["D2"][k] == 0 for k in ("U", "L", "M")),
              "D0_U_positive": tot["D0"]["U"] > 0,
              "D1_L_positive": tot["D1"]["L"] > 0,
              "D1_M_positive": tot["D1"]["M"] > 0}
    sc = scripted()
    pred = {"D2_U_Lheld_Msilent_zero": all(tot["D2"][k] == 0 for k in ("U", "L_held", "M_silent")),
            "D0_U_positive": tot["D0"]["U"] > 0,
            "D1_Lheld_positive": tot["D1"]["L_held"] > 0,
            "D1_Msilent_positive": tot["D1"]["M_silent"] > 0,
            "D2_every_scenario": all(sc[""].values())}
    # a mutant is caught by a metric ABOVE D2's own reading, or by a scenario
    caught = {m: sorted([k for k in ("U", "L_held", "M_silent") if v[k] > tot["D2"][k]]
                        + [s for s, ok in sc[m].items() if not ok]) for m, v in mut.items()}
    pred["every_mutant_caught"] = all(caught.values())
    return {"n": n, "seed": seed, "totals": tot, "shapes": shapes, "mutants": mut,
            "scenarios": sc,
            "mutants_caught_by": caught,
            "predictions_addendum13": pred13, "predictions": pred,
            "verdict_addendum13": "GREEN" if all(pred13.values()) else "RED",
            "verdict": "GREEN" if all(pred.values()) else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--n", type=int, default=N_WORLDS)
    ap.add_argument("--seed", type=int, default=SEED,
                    help="a fresh seed; the record keeps only the registered one")
    a = ap.parse_args(argv)
    sha = hashlib.sha1(PREREG.read_bytes()).hexdigest()
    res = run(a.n, a.seed)
    res["prereg_addendum13_sha1"] = sha
    res["prereg_addendum14_sha1"] = hashlib.sha1(PREREG14.read_bytes()).hexdigest()
    print(f"prereg addendum 13 sha1 {sha}; addendum 14 sha1 {res['prereg_addendum14_sha1']}")
    for d, v in res["totals"].items():
        print(f"  {d}: " + "  ".join(f"{k} {x}" for k, x in v.items()))
    for s, ok in res["scenarios"][""].items():
        print(f"  {'ok ' if ok else 'BAD'} scenario {s}")
    print(f"  shapes: {res['shapes']}")
    for m, v in res["mutants"].items():
        print(f"  mutant {m}: {v} -> caught by {res['mutants_caught_by'][m] or 'NOTHING'}")
    print(f"  addendum 13 as registered: {res['predictions_addendum13']} -> "
          f"{res['verdict_addendum13']}")
    print(f"  addendum 14 (decides): {res['predictions']}")
    print(f"VERDICT {res['verdict']}")
    if a.out and a.seed != SEED:
        print("(a fresh seed is printed, never recorded over the registered run)")
    elif a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(res, indent=1, default=str), os.path.join(a.out, "run_gate_cl388.json"))
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
