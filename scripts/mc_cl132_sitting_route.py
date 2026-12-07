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
  L2 REAL        ~~the live rows' own cells, against a truth table labelled BY HAND from each row's full text
                 and the ledger (the note's section 4 gives the reason per row). Rows whose status has moved
                 since the labelling are reported as DRIFTED, never scored.~~
                 *Repaired 2026-11-03 (CL-460, research/R-CL460-gate-label-drift.md):* each hand-labelled
                 truth table is a LABEL SET PINNED to the inputs it judged: the fault log at a named vault
                 commit, read through the vault's own git, and the ledger's addenda up to the newest one it
                 held. L2 scores the shipped reader on every set's own inputs, so a label and the text it
                 judged never separate. Scoring the LIVE log against a frozen label read CL-105 as a misroute
                 once Hussain's ruling was recorded in its cell (vault e305d36), and the gate stayed RED in every
                 release build after that. It had also lost 56 of its 92 rows to closures by then. Sets are
                 APPEND-ONLY (Barr et al. 2015 s5.3, D(i+1) = D(i) + delta-D): a new set is a recorded act, and
                 no label is edited. The live log is LISTED, never scored: a row is DRIFTED when a cell the
                 reader routes on differs from the newest set that labelled it, and UNLABELLED when no set
                 holds it. A set whose commit the vault cannot show reads UNMEASURED, never GREEN.

THE PLANTS, each MUST read RED: (CL-995, R-CL995-1 A'') a reader naming every row misshaped (L1) and one dropping its
misshaped rows silently (L2: LS1's CL-76); the old substring route (L1, L2); struck text read as live (L1); the FIRST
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
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402

R24 = {
    "red": ["the old route, verbatim from 6aed8dc: YES anywhere queues, and the evidence regex runs across "
            "columns and hides CL-59 (L1, L2)",
            "struck text read as live: ~~**YES** (two)~~ queues a ruled row (L1)",
            "the first disposition governs, not the newest: a later SELF-RESOLVED or RULED is ignored (L1)",
            "RULED retires without the ledger: a disposition citing an absent addendum hides a ruling (L1)",
            "an unreadable cell is dropped: a blank bracket leaves his queue silently (L1)",
            "a leading condition read as no: CL-128 leaves the watch (L1, L2)",
            "rulings still open ignored: RULED (a); rulings (b)-(e) open retires the row (L1)",
            "a quotation of Hussain read as the cell's claim: CL-105's RULED cell reads PROVISIONAL (L2, LS2)"],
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

#: The label sets, APPEND-ONLY (CL-460). Each set's truth is a judgement of ONE text: the fault log at
#: `vault_commit` (the vault's own git) and the ledger's addenda up to `ledger_max`. Its rows are every row
#: OPEN at that commit with an id up to `through`. A row not named `queued` or `watched` is labelled none.
LABEL_SETS = (
    {"id": "LS1", "labelled_on": "2026-10-08", "by": "session -eb (the CL-132 fold, addendum 635)",
     # the vault commit current when the GREEN record was written (5b3ff1e0, 12:49:42; vault 599d6ce,
     # 12:48:51); every commit from 5d14146 to 3249595 gives the same 92 rows. ledger_max 642 is the newest
     # heading at 5b3ff1e0, and its held set equals today's ledger cut at 642 (measured 2026-11-03: 562
     # headings, identical)
     "vault_commit": "599d6cea65464dd75ebfaeaefa2fc15382de0371", "ledger_max": 642, "through": LABELLED_THROUGH,
     "queued": frozenset(REAL_QUEUED), "watched": frozenset(REAL_WATCHED),
     "basis": "research/R-CL132-sitting-ruling-route.md section 4"},
    {"id": "LS2", "labelled_on": "2026-11-03", "by": "a blind labeller (a subagent that read the row text and "
     "the ledger only, never the reader or this gate), under the convention stated in the module",
     # the vault HEAD at labelling; ledger_max 1031 was the newest heading. 102 rows OPEN
     "vault_commit": "a4c59794d183389cdc2088d899b330e9d2731369", "ledger_max": 1031, "through": 497,
     "queued": frozenset({"CL-22", "CL-50", "CL-52", "CL-59", "CL-62", "CL-76", "CL-97", "CL-106", "CL-221",
                          "CL-286", "CL-341", "CL-361", "CL-362", "CL-385", "CL-401", "CL-489"}),
     "watched": frozenset(),
     "basis": "research/R-CL460-gate-label-drift.md section 4 (and the six rows where meaning differs from "
              "the convention, recorded there and never scored)"},
)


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


#: CL-995 (F35, session A2; R-CL995-1 A'', PROVISIONAL on Hussain's "ys" 2026-12-05;
#: `research/R-CL995-1-misshaped-at-pin.md`, gate `scripts/mc_r_cl995_1_run2.py` GREEN). Since CL-788 the shipped
#: reader asks a row it cannot split as ONE `UNREADABLE-fault-log` repair item naming it, never under the row's own
#: id, and LS1's pinned bytes hold three such rows (CL-15, CL-76, CL-77: a bare pipe). A labelled row is excused
#: from scoring, and LISTED as MISSHAPED-AT-PIN, only when BOTH this gate's own GFM table-grammar oracle finds it at a
#: width other than the header's AND the reader's repair item names it; anything else is scored as before.
_UNREADABLE = "UNREADABLE-fault-log"
_GFM_PIPE = re.compile("(?<!" + re.escape(chr(92)) + ")" + re.escape("|"))   # a pipe not escaped by a backslash
_WIDTH = 10


def _gfm_misshaped(vault: str) -> set:
    path = Path(vault) / "05-build" / "open-items.md"
    if not path.exists():
        return set()
    return {ln.split("|")[1].strip(" *") for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.startswith("| **CL-") and len(_GFM_PIPE.split(ln.strip().strip("|"))) != _WIDTH}


def score(vault: str, repo: str, truth: dict) -> dict:
    items = RL._fault_log_items(vault, {}, repo)
    queued = {it.id for it in items}
    named = {m for it in items if it.id == _UNREADABLE for m in re.findall(r"\bCL-\d+\b", it.waits_on)}
    listed = sorted(k for k in truth if k in named and k in _gfm_misshaped(vault))       # CL-995: A''
    truth = {k: t for k, t in truth.items() if k not in listed}
    watched = {r["id"] for r in RL.conditional_watch(vault)}
    fp = sorted(k for k, t in truth.items() if k in queued and t != "queued")
    fn = sorted(k for k, t in truth.items() if k not in queued and t == "queued")
    wmiss = sorted(k for k, t in truth.items() if t == "watched" and k not in watched)
    return {"n": len(truth), "wrongly_asked": len(fp), "wrongly_hidden": len(fn), "watch_missed": len(wmiss),
            "examples": (fp + fn + wmiss)[:6], "misshaped_at_pin": listed}


def l1(seed: int, n: int, tmp: Path) -> dict:
    rng = random.Random(seed)
    lines, truth = [], {}
    for i in range(1000, 1000 + n):
        line, t = gen_row(rng, i)
        lines.append(line); truth[f"CL-{i}"] = t
    sub = tmp / f"l1_{seed}"
    return score(write_vault(sub, lines), write_ledger(sub, HELD), truth)


# ------------------------------------------------------------------ L2 real --

def _routed(c: list) -> tuple:
    """The cells the reader ROUTES a row on (evidence, why, Needs a ruling, open or not), as `RL._fault_rows`
    splits them. A row whose tuple moved is a different text from the one its label judged."""
    return (c[4], c[5], c[7], c[9].strip(" |").upper().startswith("OPEN"))


def _cid(c: list) -> str:
    return c[0].strip("| *")


def pinned_sets(label_vault: str, repo: str, tmp: Path) -> list:
    """Each label set's OWN inputs, written once under `tmp`: (id, vault dir, ledger dir, truth, routed
    cells per labelled row). The fault log is read from the vault's git at the set's commit, and the ledger
    is the addenda the record holds up to the set's `ledger_max` (append-only, so cutting today's at the
    set's max IS the set's ledger: measured identical for LS1). A commit the vault cannot show reads
    UNMEASURED with its reason. It is never skipped and never scored on the live log instead."""
    held_now = RL._ledger_addenda(repo) or set()
    out = []
    for ls in LABEL_SETS:
        r = subprocess.run(["git", "-C", label_vault, "show", f"{ls['vault_commit']}:05-build/open-items.md"],
                           capture_output=True, env=git_env.scrubbed())       # CL-358: never an inherited GIT_DIR
        if r.returncode != 0:
            out.append({"id": ls["id"], "unmeasured": "the vault cannot show " + ls["vault_commit"][:12] + ": "
                        + r.stderr.decode("utf-8", "replace").strip()[:160]})
            continue
        lines, truth, routed = [], {}, {}
        for ln in r.stdout.decode("utf-8").splitlines(keepends=True):
            if not ln.startswith("| **CL-"):
                continue
            c = [x.strip() for x in ln.split(" | ")]
            if len(c) < 10:
                continue
            lines.append(ln)
            cid = _cid(c)
            if _routed(c)[3] and int(cid.split("-")[1]) <= ls["through"]:
                truth[cid] = "queued" if cid in ls["queued"] else "watched" if cid in ls["watched"] else "none"
                routed[cid] = _routed(c)
        sub = tmp / f"pinned_{ls['id']}"
        out.append({"id": ls["id"], "vault": write_vault(sub, lines),
                    "repo": write_ledger(sub, {n for n in held_now if n <= ls["ledger_max"]}),
                    "truth": truth, "routed": routed})
    return out


def l2(vault: str, repo: str, label_vault: str = None, tmp: Path = None, pins: list = None) -> dict:
    """The REAL leg (CL-460): the shipped reader scored on every label set's PINNED inputs, never on the
    live log. `vault` is the LIVE log, which is only LISTED: DRIFTED (a routed cell differs from the newest
    set that labelled the row) and UNLABELLED (no set holds it), each with the shipped reader's class."""
    if pins is None:
        import tempfile
        pins = pinned_sets(label_vault or RL.DEFAULT_VAULT, repo, tmp or Path(tempfile.mkdtemp(prefix="mc_cl132_")))
    out = {"n": 0, "wrongly_asked": 0, "wrongly_hidden": 0, "watch_missed": 0, "examples": [], "sets": {},
           "unmeasured": {}}
    for p in pins:
        if "unmeasured" in p:
            out["unmeasured"][p["id"]] = p["unmeasured"]
            continue
        s = score(p["vault"], p["repo"], p["truth"])
        out["sets"][p["id"]] = s
        for k in ("n", "wrongly_asked", "wrongly_hidden", "watch_missed"):
            out[k] += s[k]
        out["examples"] += [f"{p['id']}:{e}" for e in s["examples"]]
    out["examples"] = out["examples"][:6]
    newest = {}                                           # row id -> its routed cells in the NEWEST set
    for p in pins:
        newest.update(p.get("routed", {}))
    drifted, unlabelled = {}, {}
    for c in RL._fault_rows(vault):
        cid = _cid(c)
        if not _routed(c)[3]:
            continue
        cls = RL.ruling_cell(c[7])[0]
        if cid not in newest:
            unlabelled[cid] = cls
        elif _routed(c) != newest[cid]:
            drifted[cid] = cls
    key = lambda kv: int(kv[0].split("-")[1])  # noqa: E731
    out["drifted"] = dict(sorted(drifted.items(), key=key))
    out["unlabelled"] = dict(sorted(unlabelled.items(), key=key))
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


_SHIPPED_ITEMS = RL._fault_log_items


def _name_everything(vault, unblocks, repo=None):
    """CL-995 plant: the reader names EVERY row misshaped and asks only the one repair item."""
    path = Path(vault) / "05-build" / "open-items.md"
    ids = [ln.split("|")[1].strip(" *") for ln in path.read_text(encoding="utf-8").splitlines()
           if ln.startswith("| **CL-")] if path.exists() else []
    return [RL.Item(id=_UNREADABLE, source="fault_log", title="all", waits_on="repair the rows: " + ", ".join(ids))]


def _misshape_silently(vault, unblocks, repo=None):
    """CL-995 plant: the reader drops its misshaped rows and asks nothing about them."""
    return [i for i in _SHIPPED_ITEMS(vault, unblocks, repo) if i.id != _UNREADABLE]


_SHIPPED_CELL = RL.ruling_cell
PLANTS = {
    "name_everything":      {"_fault_log_items": _name_everything},
    "misshape_silently":    {"_fault_log_items": _misshape_silently},
    "old_substring_route":  {"_fault_log_items": _old_items},
    "struck_read_as_live":  {"ruling_cell": _cell_struck_live},
    "first_disposition":    {"ruling_cell": _cell_first_governs},
    "ruled_without_ledger": {"_ledger_addenda": lambda repo: None},
    "unreadable_dropped":   {"ruling_cell": _cell_unreadable_dropped},
    "condition_read_as_no": {"ruling_cell": _cell_condition_as_no},
    "still_open_ignored":   {"_STILL_OPEN": re.compile(r"(?!x)x")},
    # CL-460: CL-313's rule removed, so Hussain's quoted words are read as the cell's own claim. Only a
    # label set holding a RULED cell whose quote carries "provisional" can see it: LS2's CL-105 (addendum
    # 718). L1's grammar quotes nothing of the kind, which is why the sets are append-only
    "quote_read_as_claim":  {"_QUOTED": re.compile(r"(?!x)x")},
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
    pins = pinned_sets(a.vault, str(REPO), tmp)
    out["green"]["L2"] = l2(a.vault, str(REPO), pins=pins)
    out["label_sets"] = [{k: (sorted(v) if isinstance(v, frozenset) else v) for k, v in ls.items()}
                         for ls in LABEL_SETS]
    green_ok = not any(_bad(r) for r in out["green"]["L1"].values()) and not _bad(out["green"]["L2"])
    unmeasured = out["green"]["L2"]["unmeasured"]

    ran = 0
    for name, patch in PLANTS.items():
        with _with(**patch):
            r1 = {str(s): l1(s, a.n, tmp / name) for s in seeds}
            r2 = l2(a.vault, str(REPO), pins=pins)
        red = any(_bad(r) for r in r1.values()) or _bad(r2)
        out["plants"][name] = {"result": "RED" if red else "GREEN", "L1": r1, "L2": r2}
        ran += 1
    reds = sum(1 for p in out["plants"].values() if p["result"] == "RED")
    verdict = ("GREEN" if green_ok and reds == ran else "RED") + f" — {reds} of {ran} plants RED; shipped reader " + \
              ("clean on both legs" if green_ok else "MISROUTES")
    if unmeasured and green_ok and reds == ran:          # CL-460: a set nobody could score is never GREEN
        verdict = f"UNMEASURED — {reds} of {ran} plants RED; label set(s) {sorted(unmeasured)} could not be read"
    out["verdict"] = verdict
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(out, indent=1, sort_keys=True), Path(a.artifact).resolve())
    g2 = out["green"]["L2"]
    for sid, s in g2["sets"].items():
        print(f"L2 real {sid} (pinned), shipped: n={s['n']} asked-wrongly={s['wrongly_asked']} "
              f"hidden={s['wrongly_hidden']} watch-missed={s['watch_missed']} {s['examples']}"
              + (f" MISSHAPED-AT-PIN (asked as a repair, never scored)={s['misshaped_at_pin']}" if s.get('misshaped_at_pin') else ""))
    for sid, why in g2["unmeasured"].items():
        print(f"L2 real {sid}: UNMEASURED - {why}")
    print(f"L2 live, listed and never scored: drifted={g2['drifted']} unlabelled={g2['unlabelled']}")
    for s, r in out["green"]["L1"].items():
        print(f"L1 seed {s}, shipped: n={r['n']} asked-wrongly={r['wrongly_asked']} hidden={r['wrongly_hidden']} "
              f"watch-missed={r['watch_missed']}")
    for name, p in out["plants"].items():
        l1s = p["L1"][str(seeds[0])]
        print(f"PLANT {name:22s} -> {p['result']:5s} L1[{seeds[0]}] asked={l1s['wrongly_asked']} hidden={l1s['wrongly_hidden']} "
              f"watch={l1s['watch_missed']} | L2 asked={p['L2']['wrongly_asked']} hidden={p['L2']['wrongly_hidden']} "
              f"watch={p['L2']['watch_missed']} {p['L2']['examples']}")
    print(verdict)
    return 0 if verdict.startswith("GREEN") else 2 if verdict.startswith("UNMEASURED") else 1


if __name__ == "__main__":
    sys.exit(main())
