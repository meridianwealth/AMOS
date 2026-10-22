"""MC gate for CL-132 — does the rulings sitting route each fault row by what its ruling cell SAYS?

THE GAP (R3). `adaptive_apex/alerts/rulings.py` `_fault_log_items` queued a fault row for Hussain on
`"YES" in needs.upper()`, a substring, and retired one on a regex that read lower-case prose and ran across
two columns. Measured 2026-10-08 on the live log: the sitting asked SIX rulings the record says are not owed
(CL-43, a conditional; CL-18, 32, 35, 42, 44, ruled by Hussain on 2026-10-03, ledger addendum 533 — an R2
re-ask), HID one that is (CL-59, whose own text says ruling 2 "remains Hussain's"), and could not see a
conditional phrased without the word (CL-128). research/R-CL132-sitting-ruling-route.md is the reasoning.

TWO LEGS, both on the SHIPPED reader and, on the same path, on each plant:

  L1 GENERATED   a seeded grammar of ruling cells — every lead (no / **YES** / a condition / neither) crossed
                 with a scoped YES clause with and without a condition word, struck spans that carry the
                 word, and up to three dated dispositions (RULED citing a held addendum, RULED citing one the
                 ledger lacks, RULED with rulings still open, SELF-RESOLVED, a neutral note) in random order,
                 plus an evidence column that may carry a dated R2 retirement or lower-case "ruled" prose.
                 Truth follows the convention stated in the module (the lead governs; the newest speaking
                 disposition governs; the ledger corroborates). This leg is CIRCULAR on its own — the grammar
                 and the reader share an author — and proves only that the reader implements its convention
                 under order and noise. L2 is the independent leg.
  L2 REAL        the live rows' own cells, against a truth table labelled BY HAND from each row's full text
                 and the ledger (the note's section 4 gives the reason per row). Rows whose status has moved
                 since the labelling are reported as DRIFTED, never scored.

THE PLANTS, each MUST read RED: the old substring route (L1, L2); struck text read as live (L1); the FIRST
disposition governing instead of the newest (L1); RULED retiring without ledger corroboration (L1); an
unreadable cell dropped from the queue (L1); a leading condition read as `no` (L1, L2 — the watch loses
CL-128). The old route plant carries the old evidence regex too, which on L2 hides CL-59.

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on, never the wall clock.

    py -3.14 scripts/mc_cl132_sitting_route.py --run-on 2026-10-08 [--n 4000]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import random
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402

R24 = {
    "red": ["the old route, verbatim from 6aed8dc: YES anywhere queues, and the evidence regex runs across "
            "columns and hides CL-59 (L1, L2)",
            "struck text read as live: ~~**YES** (two)~~ queues a ruled row (L1)",
            "the first disposition governs, not the newest: a later SELF-RESOLVED or RULED is ignored (L1)",
            "RULED retires without the ledger: a disposition citing an absent addendum hides a ruling (L1)",
            "an unreadable cell is dropped: a blank bracket leaves his queue silently (L1)",
            "a leading condition read as no: CL-128 leaves the watch (L1, L2)",
            "rulings still open ignored: RULED (a); rulings (b)-(e) open retires the row (L1)"],
    "green": ["ruling_cell, _retired_in_evidence and _fault_log_items as shipped in adaptive_apex/alerts/rulings.py"],
    "same_path": ("every leg runs one scorer over _fault_log_items and conditional_watch on a vault file; a plant "
                  "replaces exactly one of the shipped functions and nothing else"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT = REPO / "artifacts" / "mc_cl132_sitting_route.json"
HELD = {533, 581, 620}
HEADER = ("| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | "
          "Needs a ruling | Register row | Status |\n|---|---|---|---|---|---|---|---|---|---|\n")

# L2's truth, labelled by hand on 2026-10-08 from each row's full text and MILESTONE_LEDGER.md. Every OPEN
# row not named here is NOT queued and NOT watched (its cell leads with `no` and carries no live YES).
REAL_QUEUED = {"CL-11", "CL-14", "CL-22", "CL-23", "CL-30", "CL-34", "CL-39", "CL-40", "CL-41", "CL-45", "CL-48",
               "CL-50", "CL-51", "CL-52", "CL-59", "CL-62", "CL-72", "CL-74", "CL-75", "CL-76", "CL-94", "CL-97",
               "CL-105", "CL-106"}
REAL_WATCHED = {"CL-43", "CL-128"}
REAL_OPEN_AT_LABEL = 2026_10_08
LABELLED_THROUGH = 135      # the highest CL id issued when the table was labelled; later rows are UNLABELLED


# ------------------------------------------------------------------ L1 world --

SCOPES = ["for the budget", "the statistic and its bar", "the merge line", "which clock closes a bar"]
CONDITIONS = ["if budget is allocated by route", "when the check surfaces a candidate", "later, once forward data exists",
              "unless the door is retired"]


def gen_row(rng: random.Random, i: int) -> tuple:
    """(row line, truth: 'queued' | 'watched' | 'none')."""
    lead = rng.choice(["no", "yes", "cond", "neither"])
    struck = " ~~**YES** (two)~~" if rng.random() < 0.3 else ""
    evidence, truth = f"measured {i}", None
    if lead == "no":
        tail = rng.choice(["", "yes", "yescond"])
        if tail == "":
            needs, truth = "no — " + rng.choice(SCOPES) + struck, "none"
        elif tail == "yes":
            needs, truth = f"no for the build;{struck} **YES** {rng.choice(SCOPES)}", "queued"
        else:
            needs, truth = f"no for the record;{struck} **YES** later, {rng.choice(CONDITIONS)}", "watched"
    elif lead == "cond":
        opener = rng.choice(["only if", "only when", "if", "when", "once", "unless", "after"])
        needs, truth = f"{opener} the repair moves a verdict (then HALT class 7){struck}", "watched"
    elif lead == "neither":
        needs, truth = rng.choice(["engineering decides, maybe", "see the register", "—"]), "queued"
    else:
        needs, truth = f"**YES** — {rng.choice(SCOPES + ['if it is to gate'])}{struck}", "queued"
        segs = []
        for _ in range(rng.randint(0, 3)):
            kind = rng.choice(["ruled_held", "ruled_absent", "ruled_open", "self", "neutral"])
            segs.append(kind)
            text = {"ruled_held": f"RULED — the value. Hussain: \"yes\" (addendum {rng.choice(sorted(HELD))})",
                    "ruled_absent": "RULED — the value (addendum 9999)",
                    "ruled_open": rng.choice(["RULED (a) (addendum 533); rulings (b)–(e) open",
                                              "RULED (a) (addendum 533); (b)–(e) still open",
                                              "RULED (a) (addendum 533); Rulings (b)–(e) open; proposed values stand"]),
                    "self": "all three SELF-RESOLVED under delegation; they read as self-resolved until his confirm",
                    "neutral": "the measurement was repeated on the newer store"}[kind]
            needs += f" *Dated disposition 2026-10-0{rng.randint(1, 7)}:* {text}"
        for kind in reversed(segs):                       # the newest speaking disposition governs
            if kind == "neutral":
                continue
            truth = "none" if kind == "ruled_held" else "queued"
            break
    # the evidence column: an R2 retirement, or lower-case prose that must NOT retire
    ev = rng.choice(["", "", "retire", "prose", "his"])
    if ev == "retire" and truth == "queued" and lead == "yes":
        evidence += " *Dated disposition 2026-10-03: RATIFIED R1-R5 all taken*"
        truth = "none"
    elif ev == "prose":
        evidence += " 2026-10-07: nothing new is ruled."
    elif ev == "his":
        evidence += " *Dated note 2026-10-06: ruling 1 RESOLVED-PROVISIONAL; ruling 2 remains Hussain's*"
    why = "(a) the window's date, (b) the convention's date — all of them" if rng.random() < 0.5 else "why"
    line = f"| **CL-{i}** | fault {i} | `x.py` | today | {evidence} | {why} | eng | {needs} | — | OPEN |\n"
    return line, truth


def write_vault(tmp: Path, lines) -> str:
    d = tmp / "05-build"
    d.mkdir(parents=True, exist_ok=True)
    (d / "open-items.md").write_text(HEADER + "".join(lines), encoding="utf-8")
    return str(tmp)


def write_ledger(tmp: Path, held) -> str:
    repo = tmp / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    (repo / "MILESTONE_LEDGER.md").write_text("".join(f"## Addendum {n} — x\n\nbody\n\n" for n in sorted(held)),
                                              encoding="utf-8")
    return str(repo)


def score(vault: str, repo: str, truth: dict) -> dict:
    queued = {it.id for it in RL._fault_log_items(vault, {}, repo)}
    watched = {r["id"] for r in RL.conditional_watch(vault)}
    fp = sorted(k for k, t in truth.items() if k in queued and t != "queued")
    fn = sorted(k for k, t in truth.items() if k not in queued and t == "queued")
    wmiss = sorted(k for k, t in truth.items() if t == "watched" and k not in watched)
    return {"n": len(truth), "wrongly_asked": len(fp), "wrongly_hidden": len(fn), "watch_missed": len(wmiss),
            "examples": (fp + fn + wmiss)[:6]}


def l1(seed: int, n: int, tmp: Path) -> dict:
    rng = random.Random(seed)
    lines, truth = [], {}
    for i in range(1000, 1000 + n):
        line, t = gen_row(rng, i)
        lines.append(line); truth[f"CL-{i}"] = t
    sub = tmp / f"l1_{seed}"
    return score(write_vault(sub, lines), write_ledger(sub, HELD), truth)


# ------------------------------------------------------------------ L2 real --

def l2(vault: str, repo: str) -> dict:
    """Scores ONLY the population the truth table was labelled over (CL-01..CL-135). A row logged later is
    UNLABELLED — listed with the shipped reader's class, never scored. Until 2026-10-08's dated note under
    addendum 635 every unknown OPEN row was scored as 'none', so the first owed ruling logged after the
    labelling (CL-140, CL-143) read as a misroute of a reader that had routed it correctly."""
    rows = RL.routing(vault)
    truth, unlabelled = {}, {}
    for r in rows:
        if not r["open"]:
            continue
        if int(r["id"].split("-")[1]) > LABELLED_THROUGH:
            unlabelled[r["id"]] = r["class"]
            continue
        truth[r["id"]] = ("queued" if r["id"] in REAL_QUEUED else "watched" if r["id"] in REAL_WATCHED else "none")
    drifted = sorted((REAL_QUEUED | REAL_WATCHED) - set(truth))
    out = score(vault, repo, truth)
    out["drifted"] = drifted
    out["unlabelled"] = dict(sorted(unlabelled.items(), key=lambda kv: int(kv[0].split("-")[1])))
    return out


# ------------------------------------------------------------------- plants --

def _old_items(vault, unblocks, repo=None):
    """The reader as it stood before 2026-10-08, reconstructed verbatim from git (6aed8dc)."""
    out = []
    for c in RL._fault_rows(vault):
        cid = c[0].strip("| *")
        needs, status = c[7], c[9].strip(" |")
        if "YES" not in needs.upper() or not status.upper().startswith("OPEN"):
            continue
        notes = c[4] + " " + c[5]
        if re.search(r"\b20\d\d-\d\d-\d\d\b", notes) and re.search(
                r"(RESOLVED|RATIFIED|RULED|DISPOSITION)[^|]{0,120}\b(all|every|taken|–|R1-R5|R1–R5|\(a\)[–-]\(\w\))", notes, re.I):
            continue
        out.append(RL.Item(id=cid, source="fault_log", title="", waits_on=""))
    return out


def _with(**patch):
    saved = {k: getattr(RL, k) for k in patch}
    class _Ctx:
        def __enter__(self):
            for k, v in patch.items():
                setattr(RL, k, v)
        def __exit__(self, *a):
            for k, v in saved.items():
                setattr(RL, k, v)
    return _Ctx()


def _cell_struck_live(cell):
    return _SHIPPED_CELL(cell.replace("~~", ""))


def _cell_first_governs(cell):
    """The shipped reader handed the dispositions in REVERSED order, so the oldest one speaks last and wins."""
    parts = RL._DISPOSITION.split(cell or "")
    return _SHIPPED_CELL(parts[0] + "".join("Dated disposition" + p for p in reversed(parts[1:])))


def _cell_unreadable_dropped(cell):
    cls, why = _SHIPPED_CELL(cell)
    return (RL.NOT_OWED, why) if cls == RL.UNREADABLE else (cls, why)


def _cell_condition_as_no(cell):
    cls, why = _SHIPPED_CELL(cell)
    live = re.sub(r"^\W+", "", re.sub(r"[*`_]+", "", RL._STRUCK.sub(" ", cell or "")))
    return (RL.NOT_OWED, why) if RL._LEAD_CONDITION.match(live) else (cls, why)


_SHIPPED_CELL = RL.ruling_cell
PLANTS = {
    "old_substring_route":  {"_fault_log_items": _old_items},
    "struck_read_as_live":  {"ruling_cell": _cell_struck_live},
    "first_disposition":    {"ruling_cell": _cell_first_governs},
    "ruled_without_ledger": {"_ledger_addenda": lambda repo: None},
    "unreadable_dropped":   {"ruling_cell": _cell_unreadable_dropped},
    "condition_read_as_no": {"ruling_cell": _cell_condition_as_no},
    "still_open_ignored":   {"_STILL_OPEN": re.compile(r"(?!x)x")},
}


def _bad(r: dict) -> bool:
    return bool(r["wrongly_asked"] or r["wrongly_hidden"] or r["watch_missed"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--n", type=int, default=4000)
    ap.add_argument("--vault", default=RL.DEFAULT_VAULT)   # F100: the one resolver, via RL
    ap.add_argument("--artifact", default=str(OUT))
    a = ap.parse_args(argv)
    fresh = _dt.date.fromisoformat(a.run_on).toordinal()
    seeds = R24["seeds"]["fixed"] + [fresh]
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="mc_cl132_"))
    out = {"run_on": a.run_on, "seeds": seeds, "n_per_seed": a.n, "green": {}, "plants": {}}

    out["green"]["L1"] = {str(s): l1(s, a.n, tmp) for s in seeds}
    out["green"]["L2"] = l2(a.vault, str(REPO))
    green_ok = not any(_bad(r) for r in out["green"]["L1"].values()) and not _bad(out["green"]["L2"])

    ran = 0
    for name, patch in PLANTS.items():
        with _with(**patch):
            r1 = {str(s): l1(s, a.n, tmp / name) for s in seeds}
            r2 = l2(a.vault, str(REPO))
        red = any(_bad(r) for r in r1.values()) or _bad(r2)
        out["plants"][name] = {"result": "RED" if red else "GREEN", "L1": r1, "L2": r2}
        ran += 1
    reds = sum(1 for p in out["plants"].values() if p["result"] == "RED")
    verdict = ("GREEN" if green_ok and reds == ran else "RED") + f" — {reds} of {ran} plants RED; shipped reader " + \
              ("clean on both legs" if green_ok else "MISROUTES")
    out["verdict"] = verdict
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(out, indent=1, sort_keys=True), Path(a.artifact).resolve())
    g2 = out["green"]["L2"]
    print(f"L2 real, shipped: n={g2['n']} asked-wrongly={g2['wrongly_asked']} hidden={g2['wrongly_hidden']} "
          f"watch-missed={g2['watch_missed']} drifted={g2['drifted']}")
    print(f"L2 unlabelled (logged after CL-{LABELLED_THROUGH}, listed, not scored): {g2['unlabelled']}")
    for s, r in out["green"]["L1"].items():
        print(f"L1 seed {s}, shipped: n={r['n']} asked-wrongly={r['wrongly_asked']} hidden={r['wrongly_hidden']} "
              f"watch-missed={r['watch_missed']}")
    for name, p in out["plants"].items():
        l1s = p["L1"][str(seeds[0])]
        print(f"PLANT {name:22s} -> {p['result']:5s} L1[{seeds[0]}] asked={l1s['wrongly_asked']} hidden={l1s['wrongly_hidden']} "
              f"watch={l1s['watch_missed']} | L2 asked={p['L2']['wrongly_asked']} hidden={p['L2']['wrongly_hidden']} "
              f"watch={p['L2']['watch_missed']} {p['L2']['examples']}")
    print(verdict)
    return 0 if verdict.startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
