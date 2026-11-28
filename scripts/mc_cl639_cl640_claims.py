r"""MC gate for F91 / CL-639 and CL-640: the claim route's readiness and name forms.

    py -3.14 scripts/mc_cl639_cl640_claims.py [--worlds 3000] [--seed 639]

PRE-REGISTERED (fixed before the first run; research/R-CL639-CL640-claim-route.md section 5):
  CL-640, on seeded worlds (a module of defs and constants; sessions claim bindings in either spelling through
  the shipped `fold_claims.claim`; one session edits one binding; `touched_symbols` + `check_commit` judge it):
    N1  no edit of a binding another session holds, in either spelling, is ever let through (0 of all worlds);
    N2  no holder is ever refused its own edit of a binding it holds, in either spelling (0 of all worlds);
    N3  no two sessions are ever both granted one binding under its two spellings (0 of all worlds).
  CL-639, on seeded cells built from the record's own grammar (a RULED disposition with one to three open
  clauses, each a deferral to a measurement, a deferral to something else, or a separate decision; quotations,
  uncited and provisional variants mixed in):
    D1  the shipped reader releases (DEFERRED_TO_BUILD) NO cell whose truth is BLOCKS (0 false releases);
    D2  it releases at least 95% of cells whose truth is DEFERRED (the stated grammar's recall);
    D3  on the RECORD (every partly ruled cell the vault ever carried, verbatim): CL-616's cell of vault 1686501
        releases, and CL-140, CL-48, CL-45, CL-51 and CL-521 block;
    D4  materiality of the clause-level conjunction: the arm that releases on ANY deferral word in the
        disposition false-releases more than D1's shipped zero by more than its own 2 standard errors.
  PLANTS (same path, the shipped functions with one guard removed): `name_key` made the identity reads RED on
  N1-N3; `_MEASUREMENT` made to match everything reads RED on D1. The unpatched run is the GREEN twin.

A world is seeded and fully determined by (seed, index); no clock and no live store is read; the ledger is a
temporary file per world. Exit 0 when every clause holds, 1 when one fails (named), 2 on misuse.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import claim_readiness as CR       # noqa: E402
from adaptive_apex.governance import fold_claims as FCL          # noqa: E402

R24 = {
    "red": ["plant name_key identity (N1-N3 RED)", "plant _MEASUREMENT matches all (D1 RED)"],
    "green": ["shipped functions, unpatched"],
    "same_path": "fold_claims.claim / touched_symbols / check_commit and claim_readiness.read_block",
    "seeds": {"fixed": [639, 640], "fresh": "--seed"},
}

# ------------------------------------------------------------------ CL-640 --


def _module(rng: random.Random):
    n_c, n_f = rng.randint(1, 4), rng.randint(1, 3)
    consts = [f"C{i}" for i in range(n_c)]
    funcs = [f"f{i}" for i in range(n_f)]
    lines = ['"""doc."""', "import os", ""]
    for c in consts:
        lines += [f"{c} = {rng.randint(0, 9)}"]
    for f in funcs:
        lines += ["", "", f"def {f}():", f"    return {rng.randint(0, 9)}"]
    return "\n".join(lines) + "\n", consts, funcs


def _edit(src: str, name: str, is_const: bool) -> str:
    if is_const:
        out = []
        for ln in src.splitlines():
            out.append(f"{name} = 99" if ln.startswith(f"{name} = ") else ln)
        return "\n".join(out) + "\n"
    return src.replace(f"def {name}():\n    return", f"def {name}():\n    return 1 +")


def cl640_world(rng: random.Random):
    src, consts, funcs = _module(rng)
    names = [(c, True) for c in consts] + [(f, False) for f in funcs]
    sessions = ["s0", "s1", "s2"]
    with tempfile.TemporaryDirectory() as td:
        led = str(Path(td) / "claims.jsonl")
        held = {}                                   # binding -> session, from GRANTED claims only
        n3 = False
        for s in sessions:
            if rng.random() < 0.7:
                nm, is_c = rng.choice(names)
                spelled = f"module::{nm}" if (is_c and rng.random() < 0.5) else nm
                d = FCL.claim(led, s, "K" + s, [f"m.py::{spelled}"], on="d")
                if d.verb == "claim":
                    if nm in held and held[nm] != s:
                        n3 = True                   # two sessions granted one binding
                    held.setdefault(nm, s)
        st = FCL.fold(FCL.load(led))
        editor = rng.choice(sessions)
        nm, is_c = rng.choice(names)
        touched, new = FCL.touched_symbols(src, _edit(src, nm, is_c))
        reasons = FCL.check_commit(st, editor, "m.py", touched, new)
        holder = held.get(nm)
        n1 = holder is not None and holder != editor and not any(holder in r for r in reasons)
        n2 = holder == editor and bool(reasons)
        return n1, n2, n3


# ------------------------------------------------------------------ CL-639 --

THINGS = ("qualification bar", "fake and catch bars", "merge line", "venue choice", "budget cap", "threshold")
MEAS = ("the 30-case requalification", "reading the measurement", "the pilot's results", "the replay",
        "the sweep's figures", "the Monte Carlo run", "the measured counts")
NONMEAS = ("the next sitting", "Monday", "he returns", "amos-assistant presents it", "the weekly review")


def _open_clause(rng, kind):
    t = rng.choice(THINGS)
    if kind == "defer_meas":
        m = rng.choice(MEAS)
        return rng.choice([f"the {t} still open, set by him after {m}",
                           f"the {t} still open (Hussain sets it on {m})",
                           f"the {t} remains open, decided by him once {m} is in"]), True
    if kind == "defer_other":
        return rng.choice([f"the {t} still open, set by him after {rng.choice(NONMEAS)}",
                           f"the {t} still open (Hussain sets it on {rng.choice(NONMEAS)})"]), False
    return rng.choice([f"the {t} still open and his", f"question (ii) is still OWED: the {t}",
                       f"links 2 and 4 still open", f"the {t} remains open"]), False


def cl639_cell(rng: random.Random):
    k = rng.randint(1, 3)
    kinds = [rng.choice(("defer_meas", "defer_meas", "defer_other", "separate")) for _ in range(k)]
    clauses = [_open_clause(rng, x) for x in kinds]
    cited = rng.random() < 0.85
    provisional = rng.random() < 0.08
    quote = rng.choice(['"yes"', '"recommendation taken"', '"yes, set by him after the run is fine"'])
    word = "SELF-RESOLVED provisional" if provisional else "RULED"
    cite = f"(ledger addendum {1000 + rng.randint(0, 99)})" if cited else "(in session)"
    cell = (f"**YES** — the decision *Dated note 2026-11-0{rng.randint(1, 9)} (Hussain, via amos-assistant):* "
            f"{word} {cite}: {quote}; " + "; ".join(c for c, _ in clauses) + ".")
    truth = cited and not provisional and all(d for _, d in clauses)
    held = set(range(1000, 1100))
    return cell, truth, held


def any_deferral_arm(cell: str, held) -> bool:
    """The rejected reading: release when ANY deferral word appears in the disposition."""
    import re
    from adaptive_apex.governance import ruling_record as RR
    own = CR._newest_ruled(cell)
    if own is None:
        return False
    cited = {int(n) for n in re.findall(r"addendum\s+(\d+)", own)}
    return bool(cited & set(held)) and bool(RR._DEFERRED.search(own) or CR._SETS_LATER.search(own))


RECORD = {
    # vault 1686501, 2026-11-10: F149's claim refused, Hussain's override typed (the circular case)
    "CL-616": (True, ' **YES** — the roles, each role\'s authority and model tier are Hussain\'s (governance); the '
               'settings write waits for his word at the terminal *Dated note 2026-11-10 (Hussain, via amos-assistant):* '
               'RULED (ledger addendum 1122): "recommendation taken"; the qualification bar for judgement roles still '
               'open (Hussain sets it on the 30-case requalification, amendment under addendum 1122). '),
    "CL-140": (False, '**YES** *Dated note 2026-10-08 (addendum 642):* (a) RULED — the first read is the verdict of '
               'record, a retake cannot turn a fail into a pass, re-reads not added to effective_trials, the holdout '
               'note shows the real count. (b), the embargo between successive reads, still owed.'),
    "CL-48": (False, '**YES** — each record-to-action link is a ruling to close *Dated note 2026-10-16 (Hussain, via '
              'amos-assistant):* link 1 R-CL48-1 RULED (ledger addendum 764, commit 34d9020) as the design, B refused; '
              'links 2 and 4 still open; link 3 pends addenda 763 / 769.'),
    "CL-45": (False, '**YES** *Dated note 2026-10-16 (Hussain, via adaptive-apex-oneclick-prod-07):* RULED (ledger '
              'addendum 767): "yes"; option (D) is the step; the object choice (A against B) and the merge line are '
              'still open and his.'),
    "CL-51": (False, '**YES** — the merge line *Dated note 2026-10-16 (Hussain, via adaptive-apex-oneclick-prod-07):* '
              'RULED (ledger addendum 767): "yes"; option (D) is the step; the object choice (A against B) and the '
              'merge line are still open and his.'),
    "CL-521": (False, '**YES** — the two questions *Dated note 2026-11-04 (Hussain, via amos-assistant):* RULED '
               '(ledger addendum 1063): "yes"; question (ii) is still OWED: how a decision whose delay bound exceeds '
               'its bar is priced (the NOFINE clause of 1057).'),
}
RECORD_HELD = {642, 764, 767, 1063, 1122}


def run(worlds: int, seed: int) -> dict:
    rng = random.Random(seed)
    n = {"n1": 0, "n2": 0, "n3": 0}
    for _ in range(worlds):
        a, b, c = cl640_world(rng)
        n["n1"] += a
        n["n2"] += b
        n["n3"] += c
    fr = rec_hit = rec_n = any_fr = neg_n = 0
    for _ in range(worlds):
        cell, truth, held = cl639_cell(rng)
        rel = CR.read_block("CL-x", cell, held).verdict == CR.DEFERRED_TO_BUILD
        if truth:
            rec_n += 1
            rec_hit += rel
        else:
            neg_n += 1
            fr += rel
            any_fr += any_deferral_arm(cell, held)
    record = {k: CR.read_block(k, cell, RECORD_HELD).verdict == CR.DEFERRED_TO_BUILD
              for k, (_t, cell) in RECORD.items()}
    p_any = any_fr / max(neg_n, 1)
    se = math.sqrt(p_any * (1 - p_any) / max(neg_n, 1))
    out = {
        "seed": seed, "worlds": worlds, **n,
        "d1_false_releases": fr, "d1_negatives": neg_n,
        "d2_recall": rec_hit / max(rec_n, 1), "d2_positives": rec_n,
        "d3_record": record,
        "d4_any_deferral_false_rate": p_any, "d4_se": se,
    }
    fails = []
    if n["n1"]:
        fails.append(f"N1: {n['n1']} peer edits of a held binding let through")
    if n["n2"]:
        fails.append(f"N2: {n['n2']} holders refused their own edit")
    if n["n3"]:
        fails.append(f"N3: {n['n3']} bindings granted to two sessions")
    if fr:
        fails.append(f"D1: {fr} false releases of {neg_n}")
    if out["d2_recall"] < 0.95:
        fails.append(f"D2: recall {out['d2_recall']:.3f} < 0.95")
    want = {k: t for k, (t, _c) in RECORD.items()}
    if record != want:
        fails.append(f"D3: record read {record}, want {want}")
    if not (p_any - 0.0 > 2 * se and any_fr > 0):
        fails.append(f"D4: the any-deferral arm's false rate {p_any:.4f} is not above 0 by 2 se ({se:.4f})")
    out["fails"] = fails
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=3000)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--plant", choices=("name_key", "measurement"))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.worlds < 100:
        print("misuse: --worlds must be at least 100")
        return 2
    import re
    if a.plant == "name_key":
        FCL.name_key = lambda n: n                                    # the pre-CL-640 matching
    elif a.plant == "measurement":
        CR._MEASUREMENT = re.compile(r"")                             # any deferral releases
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    results = [run(a.worlds, s) for s in seeds]
    print(json.dumps(results, indent=1, default=str))
    if a.out:
        from adaptive_apex.governance import gate_report     # never over a record that says otherwise
        gate_report.write_record(json.dumps(results, indent=1, default=str), a.out)
    fails = [f"seed {r['seed']}: {f}" for r in results for f in r["fails"]]
    print("RED: " + "; ".join(fails) if fails else "GREEN: every pre-registered clause holds")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
