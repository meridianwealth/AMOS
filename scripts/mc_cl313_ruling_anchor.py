r"""MC gate for CL-313 (and CL-307's close): a ruling recorded as a dated NOTE is read in
one structured shape; a ruling that names no owner is LISTED until a dated note anchors
it; the door's draft for it is refused until filled; and the writer commits a cell that
HEAD lacks even when the working copy carries it.

Pre-registered in `artifacts/mc_cl313_ruling_anchor/preregistration.md` (sha1 beside it),
with the hand labels of the live notes in `note_labels.json` (sha1 beside it), both
hashed before this gate's first run.

    py -3.14 scripts/mc_cl313_ruling_anchor.py --seed 20261019
    py -3.14 scripts/mc_cl313_ruling_anchor.py --seed 7 --plant note_without_quote

Every world runs on a CLONE of the vault at HEAD and on a fixture copy of the ledger;
the real vault, ledger and assignments ledger are never written. Each plant removes one
clause of the same reader the clean run uses (monkeypatched in process), so plant and
clean run take the same path. The record goes through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
#: the commit that landed the hand labels (F35, addendum 795), the text they judged
LABELS_LEDGER_AT = "d86eb2c680d56926038c964f5c22eaa24887ba29"

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.alerts import rulings as RL  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.governance import ruling_record as RR  # noqa: E402

R24 = {
    "red": [
        "--plant silent_unanchored: segments naming nothing are dropped - A1 RED",
        "--plant any_note_retires: a disposition naming another addendum retires - A2 RED",
        "--plant note_without_quote: an unquoted note read as a ruling - N1 RED",
        "--plant partial_note_rules_whole: a sub-ruling note retires the row - N1 RED",
        "--plant unattributed_confirmed: a session's CONFIRMED read as his - N1 RED",
        "--plant substring_id: the 1-2 digit prefix read - N2 RED",
        "--plant wc_only_changed: `changed` from the working copy only - W6 RED",
        "--plant draft_fills_where: the draft carries a resolving placeholder - D1 RED",
    ],
    "green": [
        "A1 anchors() classes every ruled segment of a drawn synthetic ledger exactly; unanchored() lists the ownerless",
        "A2 an anchor disposition retires its own id and no other",
        "N1 whole/attributed/quoted notes rule; partial, unattributed, unquoted and item-subject notes rule nothing",
        "N2 ids match exactly in a note head",
        "N3 on the LIVE ledger every hand-labelled WHOLE note is read and no PARTIAL/ITEM/NOT note is (precision 1.0)",
        "W6 a cell the working copy carries and HEAD lacks is committed, through the commit route",
        "W7 the writer accepts a structured note ruling by its addendum and dates the cell by the NOTE",
        "D1 the draft is refused by the door until filled, and conforms once filled",
        "L1 the board and the tickets tool print the UNANCHORED items of a fixture ledger",
    ],
    "same_path": "every plant monkeypatches one clause of ruling_record in process; the world is otherwise identical",
    "seeds": {"fixed": [20261019, 7], "fresh": "1019, run once and recorded"},
}

OUT = REPO / "artifacts" / "mc_cl313_ruling_anchor"
from adaptive_apex.governance import vault_path as _VP  # noqa: E402
from adaptive_apex.governance.vault_path import vault_root  # noqa: E402
VAULT = vault_root()                    # F100: the one resolver
SYNTH = 99101
CN = {16: "F16-PAPER-AND-FORWARD-EVIDENCE", 66: "F66-X", 22: "F22-HARNESS-HYGIENE"}


# ----------------------------------------------------------------------------- plants
@contextlib.contextmanager
def planted(plant: str):
    saved = {}

    def patch(name, value):
        saved[name] = getattr(RR, name)
        setattr(RR, name, value)
    try:
        if plant == "note_without_quote":
            orig = RR.note_clause_failed
            patch("note_clause_failed", lambda seg, head: "" if orig(seg, head) == "no verbatim quote" else orig(seg, head))
            patch("_PLAIN_QUOTE", re.compile(r'(.{2,})'))
        elif plant == "partial_note_rules_whole":
            patch("_NOTE_PARTIAL", re.compile(r"(?!x)x"))
            patch("_BODY_PARTIAL", re.compile(r"(?!x)x"))
        elif plant == "unattributed_confirmed":
            patch("_NOTE_ATTRIB", re.compile(r"Hussain"))
            patch("_NOTE_STILL_HIS", re.compile(r"(?!x)x"))
        elif plant == "substring_id":
            patch("_CL_ID", re.compile(r"\bCL-(\d{1,2})"))
        elif plant == "silent_unanchored":
            orig_un = RR.unanchored
            patch("unanchored", lambda text, **kw: [a for a in orig_un(text, **kw) if a.klass != RR.ANCHOR_UNANCHORED])
        elif plant == "any_note_retires":
            orig_disp = RR.anchor_dispositions

            def by_number_only(text):
                d = orig_disp(text)
                # a note anchoring ANY id is read as anchoring every id of the same hundred
                out = dict(d)
                for k, v in d.items():
                    n = int(re.match(r"ADD-(\d+)", k).group(1))
                    for m in range(n - n % 100, n - n % 100 + 100):
                        out.setdefault(f"ADD-{m}", v)
                return out
            patch("anchor_dispositions", by_number_only)
        elif plant == "draft_fills_where":
            orig_draft = RR.draft_row

            def filled(*a, **kw):
                d = orig_draft(*a, **kw)
                d["where"] = "`MILESTONE_LEDGER.md`"
                d["owner_module"] = "MILESTONE_LEDGER.md"
                d["cluster"] = "F22-HARNESS-HYGIENE"
                return d
            patch("draft_row", filled)
        yield
    finally:
        for k, v in saved.items():
            setattr(RR, k, v)


# ----------------------------------------------------------------------------- fixtures
def _add(n, seg, quote='*"yes"*', notes=""):
    return (f"## Addendum {n} — x\n\n**Ruled (Hussain, verbatim):** {quote}\n\n"
            f"RULINGS: {seg}; none asked; none self-resolved.\nFILES: none.\n\n{notes}")


WHOLE_NOTE = ('*Dated note {d} (rulings sitting): {row} RULED.* **Hussain, verbatim:** *"yes"*, in answer '
              'to: "Agree?"\n')
PARTIAL_NOTE = '*Dated note, {d}, same sitting: {row}, sub-ruling 1 of 7 (RULED).* His answer, verbatim: *"accept"*.\n'
#: 719's shape; the quote is two words so that the ATTRIBUTION clause, not the quote clause, is what
#: refuses it (the first fixture's one-letter quote failed the quote clause and hid the plant, 2026-10-19)
UNATTRIB_NOTE = ('*Dated note {d} (session prod-x) — {row} candidate CONFIRMED and break-tested (asked for '
                 "Hussain).* The candidate holds: \"F holds\". Both rulings remain Hussain's.\n")
UNQUOTED_NOTE = '*Dated note {d} (rulings sitting): {row} RULED.* By Hussain, in session; no words kept.\n'
ITEM_NOTE = ('*Dated note {d} (CL-196) — ADD-572 RULED: {row} at line 76287 ("one ruled by Hussain in session — '
             '{row}").* The reader now sees it.\n')

SEG_KINDS = [
    (RR.ANCHOR_ROW, "one ruled by Hussain 2026-10-16, verbatim above ({row})"),
    (RR.ANCHOR_RULING_ROW, "one ruled by Hussain (R-{rowid}-1 as the design)"),
    (RR.ANCHOR_RULING_CLUSTER, "R-F16-1 and R-F16-2 RATIFIED by Hussain 2026-10-07"),
    (RR.ANCHOR_REGISTER, "`G09`'s route RULED BY HUSSAIN"),
    (RR.ANCHOR_ITEM, "one ruled by Hussain (ADD-672.L26.a)"),
    (RR.ANCHOR_UNRESOLVED, "one ruled by Hussain in session — R-ECON-2's text"),
    (RR.ANCHOR_UNANCHORED, "four ruled by Hussain 2026-10-15, verbatim above (release model)"),
]


def clone(dst: Path) -> Path:
    subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(VAULT), str(dst)], check=True, env=git_env.scrubbed())
    for k, v in (("user.name", "mc_cl313"), ("user.email", "mc@local"), ("core.autocrlf", "false")):
        subprocess.run(["git", "-C", str(dst), "config", k, v], check=True, env=git_env.scrubbed())
    top_up_owed(dst)                     # CL-1147: never fewer owed rows than the worlds draw
    return dst


def fixture_write(path: Path, text: str) -> None:
    gate_report.write_record(text.replace("\r\n", "\n"), path)


def register(vault: Path) -> str:
    return (vault / RR.OPEN_ITEMS_REL).read_bytes().decode("utf-8")

#: CL-1147 (F35, session A2, 2026-12-11; `research/R-CL1147-owed-pool.md`): the worlds draw up to six OWED rows from the
#: cloned register, and the live register's count of owed rows is how many rulings Hussain still owes (3 to 50,
#: measured). A clone holding fewer is TOPPED UP with synthetic owed rows shaped like a real open row, committed in
#: the clone only, so the gate reads the writer and reader it gates and never the queue's length. Live vault untouched.
MIN_OWED = 6


def _owed_count(text: str) -> int:
    n = 0
    for line in text.split("\n"):
        if not line.startswith("| **CL-"):
            continue
        c = line.split(" | ")
        if len(c) == 10 and c[9].strip(" |").upper().startswith("OPEN"):
            if RL.ruling_cell(c[RR.NEEDS_COL])[0] == RL.OWED and RR._lead_ok(c[RR.NEEDS_COL]):
                n += 1
    return n


def top_up_owed(vault: Path, need: int = MIN_OWED) -> int:
    """Synthetic owed rows added to the CLONE's register so it holds `need` owed rows; returns how many were added."""
    text = register(vault)
    have = _owed_count(text)
    if have >= need:
        return 0
    lines = text.split("\n")
    tmpl = next((ln for ln in lines if ln.startswith("| **CL-") and len(ln.split(" | ")) == 10
                 and ln.split(" | ")[9].strip(" |").upper().startswith("OPEN")), None)
    cells = (tmpl.split(" | ") if tmpl else
             ["| **CL-0**", "**[GATES]** x", "`x`", "x", "x", "x", "eng", "x", "-", "OPEN |"])
    add = []
    for i in range(need - have):
        c = list(cells)
        c[0] = f"| **CL-{99901 + i}**"
        c[RR.NEEDS_COL] = ("**YES** - a synthetic owed ruling, a gate fixture (CL-1147): the live register held "
                           f"{have} owed rows, fewer than the {need} these worlds draw")
        c[9] = "OPEN |"
        add.append(" | ".join(c))
    last = max(i for i, ln in enumerate(lines) if ln.startswith("| **CL-"))
    lines[last + 1:last + 1] = add
    fixture_write(vault / RR.OPEN_ITEMS_REL, "\n".join(lines))
    for cmd in (["add", RR.OPEN_ITEMS_GIT], ["commit", "-q", "-m", "gate fixture: synthetic owed rows (CL-1147)"]):
        subprocess.run(["git", "-C", str(vault)] + cmd, check=True, env=git_env.scrubbed())
    print(f"owed pool {have} < {need}: topped up with {need - have} synthetic owed rows (CL-1147, clone only)")
    return need - have


def head_blob(vault: Path) -> str:
    return subprocess.run(["git", "-C", str(vault), "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"],
                          capture_output=True, check=True, env=git_env.scrubbed()).stdout.decode("utf-8")


def owed_rows(text: str, rng: random.Random, k: int):
    pool = []
    for line in text.split("\n"):
        if not line.startswith("| **CL-"):
            continue
        c = line.split(" | ")
        if len(c) == 10 and c[9].strip(" |").upper().startswith("OPEN"):
            if RL.ruling_cell(c[RR.NEEDS_COL])[0] == RL.OWED and RR._lead_ok(c[RR.NEEDS_COL]):
                pool.append(c[0].strip("| *"))
    return rng.sample(sorted(pool), k)


def board(repo_dir: Path, vault: Path) -> str:
    spec = importlib.util.spec_from_file_location("_fc_gate313", REPO / "tools" / "fold_clusters.py")
    fc = importlib.util.module_from_spec(spec)
    sys.modules["_fc_gate313"] = fc
    spec.loader.exec_module(fc)
    old_env, old_repo = os.environ.get(_VP.ENV), fc.REPO
    os.environ[_VP.ENV] = str(vault)
    fc.REPO = repo_dir
    raw = io.BytesIO()
    buf = io.TextIOWrapper(raw, encoding="utf-8", write_through=True)
    try:
        with contextlib.redirect_stdout(buf):
            try:
                fc.main(["--status"])
            except SystemExit:
                pass
        buf.flush()
    finally:
        fc.REPO = old_repo
        if old_env is None:
            os.environ.pop(_VP.ENV, None)
        else:
            os.environ[_VP.ENV] = old_env
    return raw.getvalue().decode("utf-8", "replace")


def unanchored_section(board_out: str) -> str:
    """The board's RULED, OWNED BY NO ROW section, WHOLE: from its header to the blank line that
    ends it (`tools/fold_clusters.py` prints one after each section).

    F74 / CL-832 (session A6, 2026-11-18): this read the first 3,000 characters. The fixture ledger is
    the LIVE ledger plus the planted text, and the live ledger's own unanchored rulings grew the
    section to 4,922 characters, so the planted items fell past the cut and L1 read RED while the
    board listed both."""
    head = "RULED, OWNED BY NO ROW"
    if head not in board_out:
        return ""
    body = board_out.split(head, 1)[1].replace("\r\n", "\n")
    return head + body.split("\n\n", 1)[0]


def tickets_text(repo_dir: Path) -> str:
    spec = importlib.util.spec_from_file_location("_rt_gate313", REPO / "tools" / "rulings_tickets.py")
    rt = importlib.util.module_from_spec(spec)
    sys.modules["_rt_gate313"] = rt
    spec.loader.exec_module(rt)
    old = rt.ROOT
    rt.ROOT = str(repo_dir)
    raw = io.BytesIO()
    buf = io.TextIOWrapper(raw, encoding="utf-8", write_through=True)
    try:
        with contextlib.redirect_stdout(buf):
            rt._print_ruled_builds()
        buf.flush()
    finally:
        rt.ROOT = old
    return raw.getvalue().decode("utf-8", "replace")


# ----------------------------------------------------------------------------- the world
def world(seed: int, plant: str, tmp: Path) -> dict:
    rng = random.Random(seed)
    res = {"seed": seed, "plant": plant}
    v = clone(tmp / "v")
    rows = owed_rows(register(v), rng, 6)
    res["rows"] = rows
    d = f"2026-10-{rng.randint(10, 18):02d}"

    # A1 + A2: a synthetic ledger of every segment kind, in a seeded order
    kinds = list(SEG_KINDS)
    rng.shuffle(kinds)
    text, expect = "", {}
    for i, (klass, seg) in enumerate(kinds):
        n = SYNTH + i
        text += _add(n, seg.format(row=rows[0], rowid=rows[0].replace("-", "")))
        expect[f"ADD-{n}"] = klass
    got = {a.id: a.klass for a in RR.anchors(text, cluster_numbers=CN, since=SYNTH)}
    un = [a.id for a in RR.unanchored(text, cluster_numbers=CN, since=SYNTH)]
    want_un = sorted(k for k, v in expect.items() if v in (RR.ANCHOR_UNRESOLVED, RR.ANCHOR_UNANCHORED))
    res["A1_detail"] = {"got": got, "expect": expect, "unanchored": un}
    res["A1"] = got == expect and sorted(un) == want_un
    own = want_un[0]
    other = want_un[1]
    text2 = text + f"\n*Dated note {d} (gate) — {own} ANCHORED TO {rows[1]} (ROW L73).*\n"
    un2 = [a.id for a in RR.unanchored(text2, cluster_numbers=CN, since=SYNTH)]
    text3 = text + f"\n*Dated note {d} (gate) — ADD-{SYNTH + 50} ANCHORED TO {rows[1]}.*\n"
    un3 = [a.id for a in RR.unanchored(text3, cluster_numbers=CN, since=SYNTH)]
    res["A2_detail"] = {"after_own": un2, "after_other": un3}
    res["A2"] = sorted(un2) == [other] and sorted(un3) == want_un

    # N1 + N2: notes under one block
    notes = (WHOLE_NOTE.format(d=d, row=rows[2]) + PARTIAL_NOTE.format(d=d, row=rows[3])
             + UNATTRIB_NOTE.format(d=d, row=rows[4]) + UNQUOTED_NOTE.format(d=d, row=rows[5])
             + ITEM_NOTE.format(d=d, row=rows[1]))
    block = _add(SYNTH + 20, "none asked", notes=notes)
    rr = RR.ruled_rows(block)
    res["N1_detail"] = sorted(rr)
    res["N1"] = set(rr) == {rows[2]} and rr[rows[2]].date == d and rr[rows[2]].source == "NOTE1"
    # synthetic ids (a drawn two-digit row made the first form vacuous, 2026-10-19): CL-279 never reads as CL-27
    rr2 = RR.ruled_rows(_add(SYNTH + 21, "none asked", notes=WHOLE_NOTE.format(d=d, row="CL-279")))
    res["N2"] = "CL-27" not in rr2 and "CL-279" in rr2

    # N3: the live ledger against the hand labels
    labels = {k: v for k, v in json.load(open(OUT / "note_labels.json", encoding="utf-8")).items() if not k.startswith("_")}
    live = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")

    def notes_read(text: str) -> dict:
        got = {}
        for m in RR._ADDENDUM.finditer(text):
            n, blk = int(m.group(1)), m.group(0)
            if n < 500:
                continue
            for rec in RR.note_rulings(blk, n):
                if rec.ids and not rec.partial:
                    got[f"{n}.n{rec.source[4:]}"] = sorted(rec.ids)
        return got
    # F118 / CL-477, a section 46.3 repair, the CL-460 shape: a hand label judges ONE text, so N3 scores the
    # ledger the labels were written against. Notes written since are LISTED below and never scored; a new
    # label set is an append. Predicted before this repair, commit recorded in the F118 addendum.
    read = notes_read(subprocess.run(["git", "-C", str(REPO), "show", f"{LABELS_LEDGER_AT}:MILESTONE_LEDGER.md"],
                                     capture_output=True, check=True,
                                     env=git_env.scrubbed()).stdout.decode("utf-8", "replace"))
    want = {k: sorted(v.split(" ")[0].split(":")[1].split(",")) for k, v in labels.items() if v.startswith("WHOLE")}
    fp = sorted(k for k in read if not labels.get(k, "").startswith("WHOLE") and k in labels)
    unlabelled = sorted(k for k in read if k not in labels)
    fn = sorted(k for k in want if k not in read)
    wrong = sorted(k for k in want if k in read and read[k] != want[k])
    prec = (len(read) - len(fp) - len(wrong) - len(unlabelled)) / max(1, len(read))
    rec_ = (len(want) - len(fn) - len(wrong)) / max(1, len(want))
    res["N3_detail"] = {"live_unlabelled": sorted(k for k in notes_read(live) if k not in labels),
                        "read": len(read), "labelled_whole": len(want), "false_positive": fp,
                        "unlabelled_read": unlabelled, "missed": fn, "wrong_rows": wrong,
                        "precision": round(prec, 3), "recall": round(rec_, 3)}
    res["N3"] = prec == 1.0 and not unlabelled

    # W6: the working copy carries the note, HEAD does not
    repo6 = tmp / "repo6"; repo6.mkdir()
    fixture_write(repo6 / "MILESTONE_LEDGER.md", live + "\n\n" + _add(
        SYNTH + 30, f"one ruled by Hussain {d}, verbatim above ({rows[0]})"))
    wc = register(v)
    i, line = RR.find_row(wc, rows[0])
    c = line.split(" | ")
    c[RR.NEEDS_COL] = c[RR.NEEDS_COL].rstrip() + f' *Dated note {d} (Hussain, via gate):* RULED (ledger addendum {SYNTH + 30}): "yes".'
    lines = wc.split("\n"); lines[i] = " | ".join(c)
    fixture_write(v / RR.OPEN_ITEMS_REL, "\n".join(lines))
    try:
        p = RR.plan(str(repo6), str(v), SYNTH + 30, [rows[0]], on=d, by="gate",
                    _skip={"wc_only_changed"} if plant == "wc_only_changed" else frozenset())
        res["W6_detail"] = {"changed": p.changed, "wc_unchanged": p.cells[rows[0]][0] == p.cells[rows[0]][1]}
        if p.changed:
            sha = RR.commit(str(v), p, message="gate W6\n", session="gate")
            hb = subprocess.run(["git", "-C", str(v), "show", f"{sha}:{RR.OPEN_ITEMS_GIT}"], capture_output=True,
                                check=True, env=git_env.scrubbed()).stdout.decode("utf-8")
            body = subprocess.run(["git", "-C", str(v), "log", "-1", "--format=%B"], capture_output=True,
                                  text=True, env=git_env.scrubbed()).stdout
            res["W6_detail"].update({"head_has_note": f"addendum {SYNTH + 30}" in RR.find_row(hb, rows[0])[1],
                                     "trailer": "Commit-Route: safe_commit" in body})
            res["W6"] = res["W6_detail"]["head_has_note"] and res["W6_detail"]["trailer"]
        else:
            res["W6"] = False
    except RR.RulingRefused as e:
        res["W6"], res["W6_detail"] = False, {"refused": str(e)[:200]}

    # W7: a structured note ruling, by the note's addendum, dated by the note
    v7 = clone(tmp / "v7")
    repo7 = tmp / "repo7"; repo7.mkdir()
    fixture_write(repo7 / "MILESTONE_LEDGER.md", live + "\n\n" + _add(
        SYNTH + 40, "none asked", notes=WHOLE_NOTE.format(d=d, row=rows[1])))
    try:
        p7 = RR.plan(str(repo7), str(v7), SYNTH + 40, [rows[1]], on="2026-01-01", by="gate")
        RR.commit(str(v7), p7, message="gate W7\n", session="gate")
        q7 = RR.queued_ids(str(repo7), register(v7))
        res["W7_detail"] = {"dated": p7.on, "left_queue": rows[1] not in q7, "changed": p7.changed}
        res["W7"] = p7.on == d and rows[1] not in q7 and p7.changed == [rows[1]]
    except RR.RulingRefused as e:
        res["W7"], res["W7_detail"] = False, {"refused": str(e)[:200]}

    # D1: the draft, refused until filled — by the DOOR ITSELF, dry-run as a subprocess (HC-39d:
    # nothing under scripts/ imports the door; its own gate runs it on tmp copies)
    text_d = _add(SYNTH + 60, "four ruled by Hussain 2026-10-15, verbatim above (release model)")
    try:
        dr = RR.draft_row(text_d, SYNTH + 60, on=d, by="gate")
    except RR.RulingRefused as e:
        # under `silent_unanchored` the ruling is not listed, so no draft can be composed: D1 RED, graded
        # (the first form raised out of the world here and left no record, 2026-10-19)
        dr = None
        res["D1_detail"] = {"refused_as_composed": None, "draft": f"REFUSED: {e}"[:200]}
    door = REPO / "tools" / "log_fault.py"

    def dry_run(draft: dict) -> tuple:
        p = tmp / f"draft_{len(list(tmp.iterdir()))}.json"
        fixture_write(p, json.dumps(draft, indent=1, ensure_ascii=False))
        r = subprocess.run([sys.executable, str(door), "--draft", str(p)], cwd=str(REPO),
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = (r.stdout or "") + (r.stderr or "")
        codes = sorted(set(re.findall(r"\b(WHERE_NO_PATH|OWNER_MODULE\w*|CLUSTER_\w+|OWNER_UNNAMED|OWNER_CONFLICT|RULING_\w+|"
                                      r"EVIDENCE_UNDATED|CELL_EMPTY|SHAPE|ROUND_TRIP|CLASS_\w+)\b", out)))
        return r.returncode, codes, out[-400:]
    if dr is None:
        res["D1"] = False
    else:
        dr2 = dict(dr, where="`adaptive_apex/governance/release.py`", owner_module="adaptive_apex/governance/release.py",
                   cluster="F22-HARNESS-HYGIENE", assign_to={"session": "gate", "handed_by": "gate"})
        rc1, codes1, out1 = dry_run(dr)
        rc2, codes2, out2 = dry_run(dr2)
        if rc2 and "OWNER_CONFLICT" in codes2:
            # F118 / CL-477: the cluster is OPEN on the live board, so by the door's own rule the row inherits
            rc2, codes2, out2 = dry_run({k: v for k, v in dr2.items() if k != "assign_to"})
        res["D1_detail"] = {"refused_as_composed": rc1 == 1, "codes": codes1,
                            "conforms_filled": rc2 == 0, "filled_codes": codes2, "tail": out2 if rc2 else ""}
        res["D1"] = rc1 == 1 and "WHERE_NO_PATH" in codes1 and rc2 == 0

    # L1: the board and the tickets tool print the fixture ledger's unanchored items
    repo_l = tmp / "repol"; repo_l.mkdir()
    fixture_write(repo_l / "MILESTONE_LEDGER.md", live + "\n\n" + text)
    (repo_l / "data" / "alerts").mkdir(parents=True)
    (repo_l / "config").mkdir()
    fixture_write(repo_l / "config" / "delegation_interval.yaml",
                  (REPO / "config" / "delegation_interval.yaml").read_text(encoding="utf-8"))
    out_b = board(repo_l, tmp / "v7")
    out_t = tickets_text(repo_l)
    sec = unanchored_section(out_b)
    res["L1_detail"] = {"board_has_section": bool(sec), "board_lists": [u for u in want_un if u in sec],
                        "tickets_lists": [u for u in want_un if u in out_t]}
    res["L1"] = bool(sec) and sorted(res["L1_detail"]["board_lists"]) == want_un \
        and sorted(res["L1_detail"]["tickets_lists"]) == want_un
    return res


def grade(res: dict) -> dict:
    keys = ("A1", "A2", "N1", "N2", "N3", "W6", "W7", "D1", "L1")
    return {k: ("GREEN" if res.get(k) else "RED") for k in keys}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261019)
    ap.add_argument("--plant", default="", choices=[""] + sorted(
        {"silent_unanchored", "any_note_retires", "note_without_quote", "partial_note_rules_whole",
         "unattributed_confirmed", "substring_id", "wc_only_changed", "draft_fills_where"}))
    a = ap.parse_args(argv)
    tmp = Path(tempfile.mkdtemp(prefix="mc_cl313_"))
    try:
        with planted(a.plant):
            res = world(a.seed, a.plant, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    g = grade(res)
    body = {"gate": "mc_cl313_ruling_anchor", "seed": a.seed, "plant": a.plant or None,
            "vault_head": subprocess.run(["git", "-C", str(VAULT), "rev-parse", "HEAD"],
                                         capture_output=True, text=True, env=git_env.scrubbed()).stdout.strip(),
            "prereg_sha1": (OUT / "prereg_sha1.txt").read_text().strip(),
            "labels_sha1": (OUT / "note_labels_sha1.txt").read_text().strip(),
            "verdicts": g, "detail": res}
    # v2: D1 runs the door as a subprocess and grades a refused draft; N2 uses synthetic ids; the
    # unattributed fixture fails the attribution clause and no other. The v1 clean record
    # gate_seed20261019.json (D1 by the door's validate in process) is kept as it was.
    name = f"v2_{'plant_' + a.plant if a.plant else 'gate'}_seed{a.seed}.json"
    held = gate_report.write_record(json.dumps(body, indent=1, sort_keys=True, default=str), OUT / name)
    for k, v in g.items():
        print(f"{k}: {v}")
    print(f"plants run: {1 if a.plant else 0}; record: {held}")
    return 0 if all(v == "GREEN" for v in g.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
