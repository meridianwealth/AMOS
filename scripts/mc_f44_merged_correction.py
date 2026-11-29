"""Monte Carlo / break-test gate for F44-LEDGER-CORRECTION-MERGED, CL-144
(research/R-F44-ledger-correction-merged.md).

On 2026-10-08 a correction to addendum 640 came back LINE-MERGED — the
superseded line and its correction adjacent — and every append-only check
passed. `adaptive_apex/governance/merged_correction.py` reads an added line
that nearly duplicates the base line beside it, per run and against the base;
`ledger_stage.prove_stageable` refuses it and names a lost line that was in
fact REPLACED, so the refusal says strike rather than restore.

Planted leg: ledgers assembled from REAL addenda of the live ledger (so the
text has the estate's own tables, FILES lists and backticked spans), one
operation per world with its truth known by construction —

  merges     a run of 1-3 lines corrected (a share of words re-spelled or
             replaced) and BOTH forms kept: original above (the `bd78883`
             shape), original below, or a struck twin beside an unstruck
             original; swept over the share of words changed
  replace    the same correction applied IN PLACE with no strike — the state
             the stager saw before the restore: must be refused AND named
             as replaced
  legit      a dated note at the block's end; a LONG note one of whose lines
             recaps the block line it sits a run-length below (the shape the
             per-line rule false-flagged in history); a sanctioned strike in
             place; an exact repeat appended (block 43's shape); a new
             addendum appended. None may read as merged.

Real leg: `bd78883` over `346b10c` (must refuse, naming the twins), the
pre-restore state rebuilt from it (must name the three replaced lines the
stager's refusal that day counted as lost), and the newest ledger commit
pairs (none may read as merged).

Exit 0 iff, at a correction of at most MAX_GATED_SHARE of the words, every
MISSED merge is EXPLAINED (each planted pair is a different line under all
three twin readings, so the miss is the threshold's and not the alignment's,
the pairing's, the run rule's or the stager's) and recall clears
RECALL_FLOOR; every replace world names each replacement a twin reading
sees; no legit world reads as merged; the real leg holds; and every plant
reads RED. *(Dated note, 2026-10-29, F118 / CL-424, a section 46.3 repair by
session prod-07: the corpus and the real leg's recent ledger commits are read
at `CORPUS_COMMIT`, a FIXED commit, never at HEAD. Read at HEAD, every ledger
commit reshuffled the seeded worlds, so the verdict was a function of the
ledger at the commit it ran on: F119's close read it GREEN at a48667b and RED
at ab9a913c on unchanged code. `--corpus <rev>` reads another commit on
demand, like a fresh seed. The legit world `note_files` was added: a dated note
ending with its own FILES line, under a block ending with the addendum's FILES
line. The stager reads that shape as merged (fault CL-454), so this gate reads
RED on it until CL-454 is fixed. *(Corrected 2026-10-29, same day, session
prod-07: this note first named the fault CL-452, the id of the draft before it
went through the door; the door issued 452 and 453 to two other rows first and
this one as CL-454, commit 8054abe7.)*)* *(Dated note, 2026-10-29, same day,
session prod-2f: CL-454 is FIXED and this gate reads GREEN at seeds 20261008
and 271029 (`note_files` 0 of 200, it was 34 and 35). The legit world
`note_quote` is added with the fix: a dated note whose body quotes,
re-spelled, the block line its position pairs with. The old rule read it
merged in 64 and 68 of 200.)* Two LIMITS
are measured and printed, never gated: a twin restored more than a run away
from its original, and a run re-wrapped to a different line count — the
positional pairing cannot see either, and both are stated in the module.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import ledger_stage as ls              # noqa: E402
from adaptive_apex.governance import merged_correction as mc         # noqa: E402
from adaptive_apex.governance.citation_check import split_addenda    # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-no-guard: prove_stageable without the merged check -> RED (every merge passes, as bd78883 did)",
            "--plant-static: near-duplicate neighbours judged on the working tree alone, no base -> RED (legit tables and FILES lists read as merged)",
            "--plant-per-line: RUN_SHARE = 0, each added line judged alone -> RED (a long note recapping one line reads as merged)",
            "--plant-no-replaced: lost lines never named as replaced -> RED (the refusal invites the restore that made CL-144)"],
    "green": ["the unplanted run: every gated merge refused with its twins named, every replace named, no legit world merged, the real leg holds; exit 0"],
    "same_path": "every leg and plant runs the identical generated ledger pair through ledger_stage.prove_stageable",
    "seeds": {"fixed": [20261008], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_f44_merged_correction.json")
#: the share of a line's words a gated correction changes, at most. CHOSEN A
#: PRIORI from the instance: re-spelling one backticked span changes one to
#: three words of a 12-15 word line (0.07-0.25); a correction that rewrites
#: more than a fifth of a line is a new line, and its recall is reported.
MAX_GATED_SHARE = 0.2
#: RECALL_FLOOR — CHOSEN A PRIORI. A gated miss must ALSO be explained (every
#: planted pair scores 0 under all three readings), so the floor exists only
#: to stop the thresholds drifting until everything is "explained": the
#: generator replaces whole backticked identifiers as single words, and a
#: share of those corrections are genuinely new lines (about 0.5% at 200
#: worlds when it was set).
RECALL_FLOOR = 0.95
SHARES = (0.05, 0.1, 0.2, 0.3, 0.5)
MERGE_KINDS = ("restore_after", "restore_before", "struck_twin")
LEGIT_KINDS = ("note_end", "long_note_recap", "strike_in_place",
               "exact_repeat", "new_addendum", "note_files", "note_quote")
#: CL-424 (2026-10-29): the ledger commit the corpus and the real leg read.
#: CHOSEN A PRIORI: the gate's own landing commit (8b758efc, CL-144, addendum
#: 650), the ledger its recorded GREEN was measured on; bd78883 and 346b10c,
#: which the real leg reads, are both its ancestors.
CORPUS_COMMIT = "8b758efc78b1e700c5981ab957dd4b3ec82aa526"
#: the legit kinds a known fault makes read as merged, with the fault's id.
#: ~~{"note_files": "CL-454"}~~ empty from 2026-10-29: CL-454 is FIXED (the
#: note-body exclusion in `merged_correction.note_body`), and `note_quote`,
#: a note whose body quotes the line above, was added with the fix.
KNOWN_FAULTS = {}
SPAN = re.compile(r"`([^`\s]+)\.py`")


def corpus(rev=CORPUS_COMMIT):
    text = subprocess.run(["git", "show", f"{rev}:MILESTONE_LEDGER.md"], cwd=REPO,
                          capture_output=True, check=True).stdout.decode("utf-8")
    text = text.replace("\r\n", "\n")
    seen, out = set(), []
    for a in split_addenda(text):
        if a.number < ls.SEAMS_MANDATORY_FROM or a.number in seen or "~~" in a.title:
            continue
        seen.add(a.number)
        body = a.text.rstrip("\n").split("\n")
        if ls.RULINGS_SEAM.search(a.text) and ls.FILES_SEAM.search(a.text) and len(body) > 8:
            out.append((a.number, body))
    vocab = sorted({w for _n, b in out for l in b for w in l.split() if w.isalpha() and len(w) > 3})
    return out, vocab


def comparable(line):
    return mc._comparable(line)


def edit(line, share, rng, vocab):
    """A correction: re-spell a backticked span where there is one (the
    instance's shape), otherwise replace words; changes ~share of words."""
    words = line.split(" ")
    idx = [i for i, w in enumerate(words) if w.strip()]
    # the share is of REAL words: an indented wrapped line splits into many
    # empty strings, and counting them once made a "5%" edit rewrite 3 of 5
    k = max(1, round(share * len(idx)))
    for i in rng.sample(idx, min(k, len(idx))):
        w = words[i]
        m = SPAN.search(w)
        words[i] = SPAN.sub(lambda mm: mm.group(1) + " dot py", w) if m else rng.choice(vocab)
    new = " ".join(words)
    return new if new != line else line + " " + rng.choice(vocab)


def runs(body, r):
    """Start indices of r consecutive comparable lines strictly inside the
    block (never the heading, never the last line)."""
    return [i for i in range(1, len(body) - r)
            if all(comparable(body[i + m]) for m in range(r))]


def assemble(blocks):
    return "# ledger\n\n" + "\n\n".join("\n".join(b) for _n, b in blocks) + "\n"


def world(rng, kind, share, data, vocab):
    """(head, wt, truth) — truth: 'merged' (bool), 'replaced' (int)."""
    picks = rng.sample(range(len(data) - 1), 4)
    blocks = [data[i] for i in sorted(picks)]
    head = assemble(blocks)
    t = rng.randrange(len(blocks))
    n, body = blocks[t]
    body = list(body)
    truth = {"merged": False, "replaced": 0, "pairs": []}
    if kind in MERGE_KINDS or kind in ("replace", "far_twin", "rewrapped"):
        r = 1 if kind == "struck_twin" else rng.randint(1, 3)
        starts = runs(body, r)
        if not starts:
            return None
        i = rng.choice(starts)
        orig = body[i:i + r]
        fixed = [edit(l, share, rng, vocab) for l in orig]
        truth["pairs"] = list(zip(fixed, orig))
        if kind == "restore_after":
            body[i:i + r] = orig + fixed
            truth["merged"] = True
        elif kind == "restore_before":
            body[i:i + r] = fixed + orig
            truth["merged"] = True
        elif kind == "struck_twin":
            twin = "~~" + orig[0].replace("`", "") + "~~ " + fixed[0]
            body[i:i + 1] = [orig[0], twin]
            truth["pairs"] = [(twin, orig[0])]
            truth["merged"] = True
        elif kind == "replace":
            body[i:i + r] = fixed
            truth["replaced"] = r
        elif kind == "far_twin":                # LIMIT: twin a run+ away
            gap = r + rng.randint(2, 6)
            if i + r + gap >= len(body):
                return None
            body[i + r + gap:i + r + gap] = fixed
            truth["merged"] = True
        elif kind == "rewrapped":               # LIMIT: re-wrapped run
            words = " ".join(fixed).split(" ")  # r lines re-wrapped to r + 1
            step = -(-len(words) // (r + 1))
            body[i:i + r] = orig + [" ".join(words[p:p + step])
                                    for p in range(0, len(words), step)]
            truth["merged"] = True
    elif kind == "note_end":
        q = rng.choice([l for l in body if comparable(l)])
        body += ["", f"*Dated note 2026-10-08, same day — the line reading \"{q[:60]}\" stands.*",
                 rng.choice([l for _n, b in data for l in b if comparable(l)])]
    elif kind == "note_files":
        # CL-454's shape: the block ends with its addendum's FILES line, and a
        # dated note under it ends with the note's OWN FILES line
        if not body[-1].startswith("FILES:"):
            return None
        files = [b[-1] for _n, b in data if b[-1].startswith("FILES:") and b[-1] != body[-1]]
        body += ["", "*Dated note 2026-10-08, same day — the block above stands as written.*",
                 rng.choice(files)]
    elif kind == "note_quote":
        # CL-454, beyond the row: a note whose BODY quotes, re-spelled, the
        # block line its position pairs with, and ends with its own FILES line
        if not body[-1].startswith("FILES:") or not comparable(body[-2]):
            return None
        files = [b[-1] for _n, b in data if b[-1].startswith("FILES:") and b[-1] != body[-1]]
        body += ["", "*Dated note 2026-10-08, same day — one line above is corrected:*",
                 edit(body[-2], 0.1, rng, vocab), rng.choice(files)]
    elif kind == "long_note_recap":
        k = rng.randint(6, 20)
        note = [rng.choice([l for _n, b in data for l in b if comparable(l)]) for _ in range(k)]
        m = rng.randrange(k)
        src = len(body) - k + m          # the block line the recap sits k below
        if src < 1 or not comparable(body[src]):
            return None
        note[m] = edit(body[src], 0.1, rng, vocab)
        body += note
    elif kind == "strike_in_place":
        starts = runs(body, 1)
        if not starts:
            return None
        i = rng.choice(starts)
        body[i] = "~~" + body[i].replace("`", "") + "~~ " + edit(body[i], 0.1, rng, vocab)
    elif kind == "exact_repeat":
        body.append(rng.choice([l for l in body if comparable(l)]))
    elif kind == "new_addendum":
        blocks = blocks + [data[-1]]
        return head, assemble(blocks), truth
    blocks = list(blocks)
    blocks[t] = (n, body)
    return head, assemble(blocks), truth


def static_merged(wt):
    """The refuted rule, for the plant: adjacent near-duplicates, no base."""
    lines = wt.split("\n")
    return [i for i in range(len(lines) - 1)
            if comparable(lines[i]) and comparable(lines[i + 1])
            and lines[i] != lines[i + 1]
            and mc.similarity(lines[i], lines[i + 1]) >= mc.TWIN_MIN]


def judge(head, wt, plant):
    if plant == "static":
        return bool(static_merged(wt)), 0
    v = ls.prove_stageable(head, wt)
    return bool(v.merged), len(v.replaced)


def planted_leg(seed, worlds, plant, rev=CORPUS_COMMIT):
    rng = random.Random(seed)
    data, vocab = corpus(rev)
    res = {}
    kinds = [(k, s) for k in MERGE_KINDS + ("replace", "far_twin", "rewrapped") for s in SHARES]
    kinds += [(k, 0.0) for k in LEGIT_KINDS]
    for kind, share in kinds:
        got = {"n": 0, "hit": 0, "replaced_named": 0, "replaced_due": 0,
               "explained_miss": 0, "unexplained_miss": 0, "unexplained_unnamed": 0}
        while got["n"] < worlds:
            w = world(rng, kind, share, data, vocab)
            if w is None:
                continue
            head, wt, truth = w
            merged, named = judge(head, wt, plant)
            got["n"] += 1
            got["hit"] += int(merged)
            got["replaced_due"] += truth["replaced"]
            got["replaced_named"] += min(named, truth["replaced"])
            # a miss is EXPLAINED only when every planted pair is a different
            # line under all three readings; anything else is plumbing
            if truth["merged"] and not merged:
                twin_pairs = sum(1 for a, k in truth["pairs"] if mc.twin_score(a, k))
                got["explained_miss" if not twin_pairs else "unexplained_miss"] += 1
            if kind == "replace":
                due = sum(1 for new, old in truth["pairs"] if mc.twin_score(old, new))
                got["unexplained_unnamed"] += max(0, due - named)
        res[f"{kind}@{share}"] = got
    return res


def real_leg(plant, recent, rev=CORPUS_COMMIT):
    def show(r):
        return subprocess.run(["git", "show", f"{r}:MILESTONE_LEDGER.md"], cwd=REPO,
                              capture_output=True, check=True).stdout.decode("utf-8")
    head, merged_wt = show("346b10c"), show("bd78883")
    m_hit, _ = judge(head, merged_wt, plant)
    v = ls.prove_stageable(head, merged_wt)
    originals = {m.kept for m in v.merged}
    pre = "\n".join(l for l in merged_wt.split("\n") if l not in originals)
    _, pre_named = judge(head, pre, plant)
    revs = subprocess.run(["git", "rev-list", f"-{recent + 1}", rev, "--",
                           "MILESTONE_LEDGER.md"], cwd=REPO, capture_output=True,
                          text=True, check=True).stdout.split()[::-1]
    false = []
    for a, b in zip(revs, revs[1:]):
        if b.startswith("bd78883"):
            continue
        hit, _ = judge(show(a), show(b), plant)
        if hit:
            false.append(b[:7])
    return {"bd78883_refused": m_hit, "bd78883_twins": len(v.merged),
            "pre_restore_replaced_named": pre_named,
            "recent_pairs": len(revs) - 1, "recent_false_merged": false}


def verdict_of(leg, real):
    fails = []
    for key, g in leg.items():
        kind, share = key.split("@")
        share = float(share)
        gated = share <= MAX_GATED_SHARE
        if kind in MERGE_KINDS and gated and g["unexplained_miss"]:
            fails.append(f"{key}: {g['unexplained_miss']} miss(es) NOT explained by the thresholds")
        if kind in MERGE_KINDS and gated and g["hit"] < RECALL_FLOOR * g["n"]:
            fails.append(f"{key}: caught {g['hit']}/{g['n']}, under the {RECALL_FLOOR} floor")
        if kind == "replace" and gated and g["unexplained_unnamed"]:
            fails.append(f"{key}: {g['unexplained_unnamed']} replaced line(s) a twin reading sees, unnamed")
        if kind == "replace" and gated and g["replaced_named"] < RECALL_FLOOR * g["replaced_due"]:
            fails.append(f"{key}: named {g['replaced_named']}/{g['replaced_due']}, under the floor")
        if kind in LEGIT_KINDS and g["hit"]:
            fid = KNOWN_FAULTS.get(kind)
            fails.append(f"{key}: {g['hit']}/{g['n']} legit worlds read as merged"
                         + (f" (fault {fid})" if fid else ""))
    if not real["bd78883_refused"]:
        fails.append("real: bd78883 not refused")
    if real["pre_restore_replaced_named"] != 3:
        fails.append(f"real: pre-restore named {real['pre_restore_replaced_named']} replaced, not 3")
    if real["recent_false_merged"]:
        fails.append(f"real: recent commits read as merged {real['recent_false_merged']}")
    return fails


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):                       # pragma: no cover
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--recent", type=int, default=40)
    ap.add_argument("--corpus", default=CORPUS_COMMIT,
                    help="the ledger commit the worlds and the real leg read (CL-424: fixed by default)")
    ap.add_argument("--plant-no-guard", action="store_true")
    ap.add_argument("--plant-static", action="store_true")
    ap.add_argument("--plant-per-line", action="store_true")
    ap.add_argument("--plant-no-replaced", action="store_true")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args(argv)

    plant = None
    if args.plant_no_guard:
        plant, ls.merged_corrections = "no_guard", (lambda h, w: ())
    elif args.plant_static:
        plant = "static"
    elif args.plant_per_line:
        plant, mc.RUN_SHARE = "per_line", 0.0
    elif args.plant_no_replaced:
        plant, ls.replaced_in_place = "no_replaced", (lambda h, w, l: ())

    leg = planted_leg(args.seed, args.worlds, plant, args.corpus)
    real = real_leg(plant, args.recent, args.corpus)
    fails = verdict_of(leg, real)
    limits = {k: f"{g['hit']}/{g['n']}" for k, g in leg.items()
              if k.split("@")[0] in ("far_twin", "rewrapped")}
    recall = {k: f"{g['hit']}/{g['n']}" for k, g in leg.items()
              if k.split("@")[0] in MERGE_KINDS}
    verdict = "GREEN" if not fails else "RED"
    record = {"seed": args.seed, "worlds_per_cell": args.worlds, "plant": plant, "corpus": args.corpus,
              "verdict": verdict, "cells_run": len(leg), "fails": fails,
              "recall": recall, "limits_not_gated": limits, "real": real,
              "planted_leg": leg}
    print(json.dumps({k: record[k] for k in ("seed", "plant", "verdict", "cells_run",
                                              "fails", "recall", "limits_not_gated",
                                              "real")}, indent=1))
    print(f"{verdict}: {len(leg)} cells x {args.worlds} worlds, plant={plant or 'none'}, "
          f"{len(fails)} failing condition(s)")
    if not args.no_write and plant is None:
        with open(os.path.join(REPO, OUT), "w", encoding="utf-8") as fh:
            json.dump(record, fh, indent=1, sort_keys=True)
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
