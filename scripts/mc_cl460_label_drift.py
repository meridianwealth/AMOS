"""MC gate for CL-460: which REAL leg keeps a hand-labelled truth table honest as the fault log moves?

THE GAP (R3). `scripts/mc_cl132_sitting_route.py`'s real leg (L2) scores the LIVE fault log against a
truth table labelled by hand on 2026-10-08. It guards drift only by STATUS, so a labelled row whose ruling
cell has since been RULED (CL-105, ledger addendum 718) reads as a misroute of a reader that routed it
correctly. The gate has read RED in every release build since 2026-10-19. research/R-CL460-gate-label-drift.md
is the reasoning.

THREE DESIGNS, each run through the SHIPPED reader (`adaptive_apex/alerts/rulings.py`) on vaults evolved
from the label commit itself:
  D0 LIVE       the gate as it stood: live rows, drift guarded by status only
  D1 FINGERPRINT live rows, a labelled row excluded once ANY cell the reader routes on (evidence, why,
                Needs a ruling, open-or-not) differs from its label-time text (CL-460's "drift rule")
  D3 PINNED     the label set's OWN inputs: the vault at the label commit and the ledger as it stood,
                so a label and the text it judged never separate (Barr et al. 2015 s5.3)

THE WORLD. It starts from vault 599d6ce (the commit current when the 2026-10-08 record was written) and
evolves day by day for HORIZON days. Every hazard is DERIVED FROM DATA: the 26 days from 2026-10-08 to
vault a4c5979 (2026-11-02), over the 92 rows labelled OPEN. Of those rows, 56 closed, 1 had its ruling
cell RULED (CL-105, 1 of the 24 labelled queued), and 3 had a dated note added to evidence or why (CL-15,
76, 77). So the daily hazards are close 1-(36/92)^(1/26), rule 1-(23/24)^(1/26) per queued YES row, and
note 1-(89/92)^(1/26). A RULED cell is written by the REAL writer (`ruling_record.build_cell`) citing a
new addendum the world's ledger then holds, as `tools/record_ruling.py` writes it. No reader regression is
injected into the green worlds, so ANY bad read there is a false RED.

WHAT IS MEASURED, at each evaluation day:
  false_red    share of worlds whose leg reads a misroute with no regression present (lower is better)
  n            rows the leg scores
  power[p]     share of worlds in which the leg reads RED under plant p (`mc_cl132_sitting_route.PLANTS`
               on L2: the old substring route and a leading condition read as no, the two plants L2 sees)

PRE-REGISTERED (written before the first run): D3 adopted iff (i) its false_red is 0 at every day, AND
(ii) its power for both plants is at least D1's at every day, AND (iii) ~~D0's false_red exceeds 0 by the
horizon~~ D0's false_red exceeds 0 on at least one evaluation day (else the gap is not reproduced and the
repair is not owed). D1 is preferred over D3 only if it meets (i) and (ii) and keeps n at least 50 at the
horizon (half the label population: a leg that scores fewer rows than that is losing the population it was
labelled to cover).
AMENDED 2026-11-03, after a 3-world smoke run and before the recorded run: (iii) read "by the horizon".
A false RED clears once its ruled row CLOSES, so at day 90 it read 0 while days 40-60 read 0.33. The
release gate reads RED on any day that carries one, so "any day" is the gap's own measure. Nothing else
changed.

    py -3.14 scripts/mc_cl460_label_drift.py --run-on 2026-11-03 [--worlds 200]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for p in (str(REPO), str(REPO / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

import mc_cl132_sitting_route as G  # noqa: E402
from adaptive_apex.alerts import rulings as RL  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import ruling_record as RR  # noqa: E402

R24 = {
    "red": ["D0 LIVE reads a false RED once a labelled queued row is RULED by the real writer",
            "both L2-visible plants (old_substring_route, condition_read_as_no) must read RED on D3 PINNED"],
    "green": ["D3 PINNED on the shipped reader, no plant: zero false RED on every world and day"],
    "same_path": "every design scores through G.score over RL._fault_log_items and RL.conditional_watch",
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT = REPO / "artifacts" / "mc_cl460_label_drift.json"
LABEL_VAULT = "599d6cea65464dd75ebfaeaefa2fc15382de0371"
LABEL_LEDGER_MAX = 642
DAYS_MEASURED = 26
H_CLOSE = 1 - (36 / 92) ** (1 / DAYS_MEASURED)
H_RULE = 1 - (23 / 24) ** (1 / DAYS_MEASURED)
H_NOTE = 1 - (89 / 92) ** (1 / DAYS_MEASURED)
HORIZON = 90
EVAL_EVERY = 10
L2_PLANTS = ("old_substring_route", "condition_read_as_no")


def label_rows(vault_root: str) -> list:
    """The row LINES of the label commit's fault log, read through the vault's own git."""
    txt = subprocess.run(["git", "-C", vault_root, "show", f"{LABEL_VAULT}:05-build/open-items.md"],
                         capture_output=True, check=True, env=git_env.scrubbed()).stdout.decode("utf-8")
    return [ln for ln in txt.splitlines(keepends=True) if ln.startswith("| **CL-")]


def held_at_label(repo: str) -> set:
    now = RL._ledger_addenda(repo) or set()
    return {n for n in now if n <= LABEL_LEDGER_MAX}


def truth_of(cid: str) -> str:
    return "queued" if cid in G.REAL_QUEUED else "watched" if cid in G.REAL_WATCHED else "none"


def _cells(line: str) -> list:
    return line.rstrip("\n").split(" | ")


def _routes_on(c: list) -> tuple:
    """The cells the reader ROUTES on, cleaned exactly as `RL._fault_rows` cleans them."""
    s = [x.strip() for x in c]
    return (s[4], s[5], s[7], s[9].strip(" |").upper().startswith("OPEN"))


def fingerprint(c: list) -> str:
    return hashlib.sha256(json.dumps(_routes_on(c)).encode("utf-8")).hexdigest()[:16]


def labelled_open(lines: list) -> dict:
    out = {}
    for ln in lines:
        c = _cells(ln)
        cid = c[0].strip("| *")
        if int(cid.split("-")[1]) <= G.LABELLED_THROUGH and _routes_on(c)[3]:
            out[cid] = fingerprint(c)
    return out


def evolve_day(rng: random.Random, lines: list, held: set, day: int, next_add: list) -> list:
    out = []
    for ln in lines:
        c = _cells(ln)
        cid = c[0].strip("| *")
        if not _routes_on(c)[3]:
            out.append(ln)
            continue
        if rng.random() < H_CLOSE:
            c[9] = f"FIXED 2026-11-{(day % 28) + 1:02d} |"
        elif truth_of(cid) == "queued" and c[7].strip().startswith("**YES**") and rng.random() < H_RULE:
            n = next_add[0]
            next_add[0] += 1
            held.add(n)
            c[7] = RR.build_cell(c[7].strip(), addendum=n, quote="yes", on=f"2026-11-{(day % 28) + 1:02d}",
                                 by="amos-assistant")
        elif rng.random() < H_NOTE:
            c[4] = c[4] + f" *Dated note 2026-11-{(day % 28) + 1:02d}:* the measurement was repeated on the newer store."
        out.append(" | ".join(c) + "\n")
    return out


def leg(design: str, lines: list, held: set, fp0: dict, tmp: Path, pinned: tuple) -> dict:
    if design == "D3":
        vault, repo, truth = pinned
        return G.score(vault, repo, truth)
    vault = G.write_vault(tmp, lines)
    repo = G.write_ledger(tmp, held)
    truth = {}
    for ln in lines:
        c = _cells(ln)
        cid = c[0].strip("| *")
        if cid not in fp0 or not _routes_on(c)[3]:
            continue
        if design == "D1" and fingerprint(c) != fp0[cid]:
            continue
        truth[cid] = truth_of(cid)
    return G.score(vault, repo, truth)


def _bad(r: dict) -> bool:
    return bool(r["wrongly_asked"] or r["wrongly_hidden"] or r["watch_missed"])


def run(seed: int, worlds: int, vault_root: str, tmp: Path) -> dict:
    lines0 = label_rows(vault_root)
    held0 = held_at_label(str(REPO))
    fp0 = labelled_open(lines0)
    pv = tmp / "pinned"
    pinned = (G.write_vault(pv, lines0), G.write_ledger(pv, held0), {k: truth_of(k) for k in fp0})
    days = list(range(0, HORIZON + 1, EVAL_EVERY))
    acc = {d: {k: {"false_red": 0, "n": 0, **{p: 0 for p in L2_PLANTS}} for k in ("D0", "D1", "D3")} for d in days}
    rng = random.Random(seed)
    for w in range(worlds):
        lines, held, nxt = list(lines0), set(held0), [5000]
        for day in range(HORIZON + 1):
            if day:
                lines = evolve_day(rng, lines, held, day, nxt)
            if day not in acc:
                continue
            for k in ("D0", "D1", "D3"):
                sub = tmp / f"w{seed}_{w}_{day}_{k}"
                r = leg(k, lines, held, fp0, sub, pinned)
                acc[day][k]["false_red"] += _bad(r)
                acc[day][k]["n"] += r["n"]
                for p in L2_PLANTS:
                    with G._with(**G.PLANTS[p]):
                        acc[day][k][p] += _bad(leg(k, lines, held, fp0, sub / p, pinned))
    return {str(d): {k: {m: v / worlds for m, v in acc[d][k].items()} for k in acc[d]} for d in days}


def decide(res: dict) -> dict:
    days = sorted(res, key=int)
    d3_clean = all(res[d]["D3"]["false_red"] == 0 for d in days)
    d3_power = all(res[d]["D3"][p] >= res[d]["D1"][p] for d in days for p in L2_PLANTS)
    gap = any(res[d]["D0"]["false_red"] > 0 for d in days)
    d1_ok = (all(res[d]["D1"]["false_red"] == 0 for d in days)
             and all(res[d]["D1"][p] >= res[d]["D3"][p] for d in days for p in L2_PLANTS)
             and res[days[-1]]["D1"]["n"] >= 50)
    adopt = "D1" if d1_ok else ("D3" if d3_clean and d3_power and gap else "none")
    return {"D3_zero_false_red": d3_clean, "D3_power_ge_D1": d3_power, "D0_gap_reproduced": gap,
            "D1_meets_its_bar": d1_ok, "adopt": adopt}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--vault", default=RL.DEFAULT_VAULT)
    ap.add_argument("--artifact", default=str(OUT))
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [_dt.date.fromisoformat(a.run_on).toordinal()]
    tmp = Path(tempfile.mkdtemp(prefix="mc_cl460_"))
    out = {"run_on": a.run_on, "seeds": seeds, "worlds_per_seed": a.worlds, "label_vault": LABEL_VAULT,
           "hazards_per_day": {"close": H_CLOSE, "rule": H_RULE, "note": H_NOTE}, "horizon_days": HORIZON,
           "by_seed": {}, "decision": {}}
    for s in seeds:
        res = run(s, a.worlds, a.vault, tmp)
        out["by_seed"][str(s)] = res
        out["decision"][str(s)] = decide(res)
    adopts = {d["adopt"] for d in out["decision"].values()}
    out["verdict"] = ("GREEN - adopt " + adopts.pop()) if len(adopts) == 1 and "none" not in adopts else \
        "RED - seeds disagree or no design meets its bar: " + json.dumps(out["decision"])
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(out, indent=1, sort_keys=True), Path(a.artifact).resolve())
    for s, res in out["by_seed"].items():
        for d in sorted(res, key=int):
            print(f"seed {s} day {int(d):3d} " + "  ".join(
                f"{k}: fr={v['false_red']:.2f} n={v['n']:5.1f} " + " ".join(f"{p[:9]}={v[p]:.2f}" for p in L2_PLANTS)
                for k, v in res[d].items()))
        print(f"seed {s} decision {out['decision'][s]}")
    print(out["verdict"])
    return 0 if out["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
