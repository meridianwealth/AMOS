"""Monte Carlo / break-test gate for F36-STAGE-REPORT-NOTES, CL-133
(research/R-F36-stage-report-notes.md).

`ledger_stage.prove_stageable` reported travelling work by NEW HEADING only,
so text another session wrote INSIDE an existing addendum travelled
unreported. This gate runs the F36 reader (`notes_in_existing_blocks`, via
`prove_stageable`) over generated ledgers whose in-block additions are known
by construction, then over the real history.

Each world is a HEAD ledger and a working tree carrying any of: peers' notes
inside existing blocks (blank lines and lines that duplicate the block's own
lines included), a struck correction of a HEAD line, a preamble addition, a
duplicate heading number already in HEAD (535's shape) with text added to
either copy, blocks MOVED (the `05a29b9` recovery's shape), a heading
corrected in place (`## Addendum ~~N~~ M`, line 34139's shape), the caller's
own note under a named block, a false `--note-under` claim, peers' new
addenda, and CRLF. Truth per block: (notes, corrections); and whether the
proof must refuse (only the false claim).

Exit 0 iff the F36 reader matches truth on every world AND reads
`1bf1784` — the logged instance — exactly AND every plant reads RED.

The honest limit: the worlds are the shapes this ledger has PRODUCED. The
real leg replays every consecutive pair of ledger commits against an
independent reader (git's histogram diff) and records each disagreement with
its cause; it does not gate, because the independent reader is the one the
research says misreads moves.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import citation_check as cc          # noqa: E402
from adaptive_apex.governance import ledger_stage as ls            # noqa: E402
from adaptive_apex.governance.citation_check import split_addenda  # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-headings-only: the pre-F36 report (new headings only, nothing in-block) -> RED (every in-block note travels unnamed)",
            "--plant-by-number: blocks keyed by number alone, the later copy overwriting -> RED (text under a duplicated number miscounted)",
            "--plant-alignment: git's histogram alignment mapped to blocks -> RED (moved blocks read as added text)",
            "--plant-no-struck-split: no split at a heading corrected in place -> RED (a renumbered block's text read under its neighbour)"],
    "green": ["the unplanted run: the F36 reader matches truth on every planted world, refuses only the false claim, and reads 1bf1784 exactly; exit 0"],
    "same_path": "every reader sees the identical generated HEAD and working tree",
    "seeds": {"fixed": [20261008], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_f36_stage_report_notes.json")
FILLER = ["---", "RULINGS: none", "Body text {n}.", "| a | b |", "* item {n}", "", ""]


def _block(n, rng):
    body = [f"Opening line of {n}."] + [rng.choice(FILLER).format(n=n)
                                        for _ in range(rng.randint(2, 8))]
    return ([f"## Addendum {n} — title {n} (2026-10-0{rng.randint(1, 7)})", ""]
            + body + ["", "RULINGS: none", f"FILES: `x{n}.py`", ""])


def world(rng):
    """(head, wt, truth {number: (notes, corrections)}, notes_under, must_refuse)"""
    n0 = rng.randint(505, 530)
    order = list(range(500, n0 + 1))
    blocks = {k: _block(k, rng) for k in order}
    label = {k: k for k in order}
    if rng.random() < 0.25:                         # HEAD carries a duplicate
        d = rng.randint(500, n0)
        order.append(("dup", d)); blocks[("dup", d)] = _block(d, rng); label[("dup", d)] = d
    pre = ["# LEDGER", "", "Preamble line.", ""]
    head = "\n".join(pre + [ln for k in order for ln in blocks[k]]) + "\n"
    truth = Counter()
    events = []
    plain = [k for k in order if not isinstance(k, tuple)]
    if rng.random() < 0.2:                          # a heading corrected in place
        k = rng.choice(plain)
        fresh = n0 + 50
        blocks[k][0] = blocks[k][0].replace(f"## Addendum {k} ", f"## Addendum ~~{k}~~ {fresh} ", 1)
        label[k] = fresh
        truth[(fresh, "c")] += 1
        events.append("STRUCK_HEADING")
    if rng.random() < 0.4:                          # a struck correction of a HEAD line
        k = rng.choice(order)
        old = blocks[k][2]
        blocks[k][2] = f"~~{old}~~ *(struck 2026-10-07: wrong)* the right words"
        truth[(label[k], "c")] += 1
        events.append("CORRECTION")
    for _ in range(rng.randint(0, 4)):              # notes inside existing blocks
        k = rng.choice(order)
        pos = rng.randint(2, len(blocks[k]))
        note = [f"*Dated note 2026-10-07 under {label[k]}:* peer text {rng.random():.6f}"]
        note += [rng.choice(["---", "more words here", "", "RULINGS: none"])
                 for _ in range(rng.randint(0, 4))]
        blocks[k][pos:pos] = note
        truth[(label[k], "n")] += sum(1 for ln in note if ln.strip())
        events.append("NOTE")
    if rng.random() < 0.3:                          # a preamble addition
        pre = pre[:3] + ["A new preamble line."] + pre[3:]
        truth[(ls.PREAMBLE, "n")] += 1
        events.append("PREAMBLE")
    if rng.random() < 0.2:                          # blocks MOVED, nothing added
        i, j = sorted(rng.sample(range(len(order)), 2))
        order[i], order[j] = order[j], order[i]
        events.append("MOVE")
    wt_lines = pre + [ln for k in order for ln in blocks[k]]
    for p in range(n0 + 1, n0 + 1 + rng.randint(0, 3)):
        wt_lines += _block(p, rng)
    wt = "\n".join(wt_lines) + "\n"
    if rng.random() < 0.3:
        wt = wt.replace("\n", "\r\n")
    got = {}
    for (num, kind), c in truth.items():
        a, b = got.get(num, (0, 0))
        got[num] = (a + c, b) if kind == "n" else (a, b + c)
    got = {k: v for k, v in got.items() if sum(v)}
    under, refuse = (), False
    if got and rng.random() < 0.4:                  # the caller wrote one of them
        under = (rng.choice(sorted(got)),)
    elif rng.random() < 0.1:                        # a false claim
        free = [n for n in range(500, n0 + 1) if n not in got]
        if free:
            under, refuse = (rng.choice(free),), True
            events.append("FALSE_CLAIM")
    return head, wt, got, under, refuse, events


def _by_number(notes):
    out = {}
    for b in notes:
        a, c = out.get(b.number, (0, 0))
        out[b.number] = (a + b.notes, c + b.corrections)
    return out


def read_f36(head, wt, under):
    v = ls.prove_stageable(head, wt, notes_under=under)
    return _by_number(v.mine_notes + v.travelling_notes), v


def read_by_number(head, wt, under):
    """PLANT: keyed by number, a later block overwriting an earlier one."""
    out = {}
    for b in ls.notes_in_existing_blocks(head, wt):
        out[b.number] = (b.notes, b.corrections)
    return out


def read_alignment(head, wt, under=()):
    """PLANT, and the real leg's independent reader: git's histogram diff,
    each added non-blank line mapped to the working-tree block holding it.
    It cannot split corrections, so it is compared on totals."""
    head, wt = ls._norm(head), ls._norm(wt)
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a"), os.path.join(d, "b")
        for p, t in ((a, head), (b, wt)):
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(t)
        diff = subprocess.run(["git", "diff", "--no-index", "--histogram", "-U0", a, b],
                              capture_output=True).stdout.decode("utf-8", "replace")
    head_keys = Counter((x.number, x.title) for x in split_addenda(head))
    seen, starts = Counter(), []
    for x in split_addenda(wt):
        k = (x.number, x.title)
        starts.append((x.start_line - 1, x.number if seen[k] < head_keys[k] else None))
        seen[k] += 1
    lines, out = wt.split("\n"), Counter()
    for m in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", diff, re.M):
        s, n = int(m.group(1)), int(m.group(2) or 1)
        for i in range(s - 1, s - 1 + n):
            if i >= len(lines) or not lines[i].strip():
                continue
            blk = ls.PREAMBLE
            for st, key in starts:
                if st > i:
                    break
                blk = key
            if blk is not None:
                out[blk] += 1
    return dict(out)


def read_no_struck_split(head, wt, under):
    """PLANT: the struck-heading split removed — since F41 (CL-138) that split
    is the SHARED grammar's, so the plant restores the pre-F41 pattern there."""
    saved = cc.ADDENDUM_HEAD
    cc.ADDENDUM_HEAD = re.compile(r"^## Addendum (\d+)\b")
    try:
        return _by_number(ls.notes_in_existing_blocks(head, wt))
    finally:
        cc.ADDENDUM_HEAD = saved


PLANTS = {"headings_only": lambda h, w, u: {},
          "by_number": read_by_number,
          "alignment": read_alignment,
          "no_struck_split": read_no_struck_split}
TOTALS_ONLY = {"alignment"}


def planted_leg(seed, worlds, plant):
    rng = random.Random(seed)
    errors, by_event = 0, Counter()
    refused_right = refused_wrong = 0
    for _ in range(worlds):
        head, wt, truth, under, refuse, events = world(rng)
        for e in events or ["NONE"]:
            by_event[e] += 1
        if plant:
            got = PLANTS[plant](head, wt, under)
            want = ({k: sum(v) for k, v in truth.items()} if plant in TOTALS_ONLY
                    else truth)
            errors += got != want
            continue
        got, v = read_f36(head, wt, under)
        bad = got != truth
        mine = {b.number for b in v.mine_notes}
        if not refuse and mine != (set(under) & set(truth)):
            bad = True                                   # the caller's split wrong
        if v.ok == refuse:
            bad = True                                   # refused wrongly, or not
            refused_wrong += 1
        else:
            refused_right += refuse
        errors += bad
    return {"worlds": worlds, "errors": errors, "by_event": dict(by_event),
            "false_claims_refused": refused_right, "refusal_errors": refused_wrong}


def _git_ledger(rev):
    return subprocess.run(["git", "show", f"{rev}:MILESTONE_LEDGER.md"], cwd=REPO,
                          capture_output=True).stdout.decode("utf-8", "replace")


#: the logged instance, read by hand from its diff and its commit message:
#: the committer's own note under 626, a peer's under 627, and under 630 two
#: dated-correction notes plus the struck span they correct
LOGGED = {"commit": "1bf1784", "under": (626,),
          "mine": {626: (19, 0)}, "travelling": {627: (1, 0), 630: (2, 1)}}


def logged_instance():
    v = ls.prove_stageable(_git_ledger(LOGGED["commit"] + "^"),
                           _git_ledger(LOGGED["commit"]), notes_under=LOGGED["under"])
    mine, trav = _by_number(v.mine_notes), _by_number(v.travelling_notes)
    return {"ok": v.ok, "mine": mine, "travelling": trav,
            "heading_report": len(v.travelling),
            "exact": v.ok and mine == LOGGED["mine"] and trav == LOGGED["travelling"]}


def real_leg(commits):
    shas = subprocess.run(["git", "log", f"-{commits}", "--format=%H", "--",
                           "MILESTONE_LEDGER.md"], cwd=REPO, text=True,
                          capture_output=True).stdout.split()
    blobs, rows = {}, []
    get = lambda s: blobs.setdefault(s, _git_ledger(s))
    hidden = 0
    for child, parent in zip(shas, shas[1:]):
        a, b = get(parent), get(child)
        f36 = {k: sum(v) for k, v in _by_number(ls.notes_in_existing_blocks(a, b)).items()}
        v = ls.prove_stageable(a, b)
        if f36 and not v.travelling:
            hidden += 1
        aln = read_alignment(a, b)
        if f36 != aln:
            rows.append({"commit": child[:7], "f36": f36, "histogram": aln})
    return {"pairs": max(0, len(shas) - 1),
            "pairs_with_in_block_text_and_no_new_heading": hidden,
            "disagreements_with_histogram": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261008)
    ap.add_argument("--worlds", type=int, default=1500)
    ap.add_argument("--real-commits", type=int, default=0,
                    help="replay the last N ledger commits (0 = every one)")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p.replace('_', '-')}", action="store_true")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    plant = next((p for p in PLANTS if getattr(args, f"plant_{p}")), None)
    leg = planted_leg(args.seed, args.worlds, plant)
    logged = logged_instance()
    green = leg["errors"] == 0 and (plant is not None or logged["exact"])
    verdict = "GREEN" if green else "RED"
    record = {"seed": args.seed, "planted": plant, "verdict": verdict,
              "planted_leg": leg, "logged_instance": logged}
    if not plant:
        n = args.real_commits or 100000
        record["real_leg"] = real_leg(n)
    print(json.dumps({"verdict": verdict, "plant": plant,
                      "plants_run": 1 if plant else 0,
                      "worlds": leg["worlds"], "errors": leg["errors"],
                      "by_event": leg["by_event"],
                      "logged_instance_exact": logged["exact"],
                      "real_leg": {k: v for k, v in record.get("real_leg", {}).items()
                                   if k != "disagreements_with_histogram"},
                      "real_disagreements": [r["commit"] for r in
                                             record.get("real_leg", {}).get(
                                                 "disagreements_with_histogram", [])]},
                     indent=1, default=str))
    if not plant:
        from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
        gate_report.write_record(json.dumps(record, indent=1, sort_keys=True, default=str),
                                 os.path.join(REPO, OUT))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
