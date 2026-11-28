"""MC gate for CL-703: is a ruling that holds a row's question to a named later occasion read as such, kept off
the sitting, and kept out of the dispatcher's hands?

THE GAP (R3): the record had no state for "ruled, and the question held to occasion X". Addendum 1060 ruled CL-221
"yes" with "the futures eligibility question raised again by the assistant once the first strategies are promoted
to T2 and Stage 1 is exited, prod-7a's futures research hand stood down"; `_DEFERRED` did not know the form, the
cell read RULED whole, and on 2026-11-13 the dispatcher handed F71 to A9 from batch B-1.
research/R-CL703-deferred-to-occasion.md is the reasoning.

TWO LEGS, on the SHIPPED readers (`governance/ruling_record.py` `deferred_rulings`, `build_cell`;
`alerts/rulings.py` `ruling_cell`, `deferred_watch`; `governance/dispatcher.py` `deferred_clusters`, `pick_next`),
and on the same path on each plant:
  L1 GENERATED  a seeded grammar of RULINGS sentences (an occasion deferral in each of six verbs and four
                temporal words; the same negated; "again" with no occasion; an occasion with no "again"; a plain
                whole ruling), of cells (RULED whole, DEFERRED, DEFERRED with a part still open, DEFERRED whose
                occasion text says "owed"), and of clusters (every open row deferred, mixed, none). CIRCULAR on
                its own: grammar and readers share an author.
  L2 REAL       the ledger at this tree, against the MEANING read by hand from each sentence, never against the
                readers' output: 1060 defers CL-221 to an occasion and 1006 defers CL-246's bars to him; the three
                sentences the looser form matched (836, 843, 1052) defer no row's question. And the register as
                it is: CL-221 recorded by the writer with its occasion reads DEFERRED, and of the real clusters
                only F71-PERMISSION-OWNERS-DISAGREE is held.

THE PLANTS, each MUST read RED: the occasion form removed from `_DEFERRED`; the still-open precedence removed (a
part owed NOW hidden by a deferral); the dispatcher's DEFERRED skip removed; a mixed cluster held (any, not all);
negation ignored in the ledger reader.

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on.

    py -3.14 scripts/mc_cl703_deferred_to_occasion.py --run-on 2026-11-13 [--n 2000]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import random
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402
from adaptive_apex.governance import dispatcher as D  # noqa: E402
from adaptive_apex.governance import ruling_record as RR  # noqa: E402

R24 = {
    "red": ["the occasion form removed from _DEFERRED: 'raised again ... once X' is not a deferral (L1, L2: CL-221)",
            "the still-open precedence removed: a part owed now reads DEFERRED and leaves his queue (L1)",
            "the dispatcher's DEFERRED skip removed: an all-deferred cluster is handed (L1, L2: F71)",
            "a mixed cluster held: one deferred row holds the unrelated rows beside it (L1)",
            "negation ignored in the ledger reader: 'not raised again once X' is a deferral (L1)"],
    "green": ["deferred_rulings, ruling_cell, deferred_watch, deferred_clusters and pick_next as shipped"],
    "same_path": ("both legs score the shipped names on a vault file, a ledger text and a batch; a plant replaces "
                  "exactly one shipped name and nothing else"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT = REPO / "artifacts" / "mc_cl703_deferred_to_occasion"
HEADER = ("| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | "
          "Needs a ruling | Register row | Status |\n|---|---|---|---|---|---|---|---|---|---|\n")
#: the MEANING, read by hand from each sentence on 2026-11-13 (research note section 4)
REAL_DEFERRED = {"CL-221": 1060, "CL-246": 1006}
REAL_NOT_DEFERRED_ADDENDA = (836, 843, 1052)
REAL_HELD_CLUSTER = "F71-PERMISSION-OWNERS-DISAGREE"

VERBS = ["raised", "asked", "put to him", "brought", "handed", "taken up"]
WHENS = ["once", "when", "after", "until"]
OCCS = ["the first strategies reach T2", "Stage 1 is exited", "the replay is solved", "a second venue is live"]
OLD_DEFERRED = re.compile(
    r"\b(?:set|decided|chosen|ruled|fixed|named)\s+by\s+(?:him|hussain)\s+(?:only\s+)?(?:after|once|when|later)\b"
    r"|\b(?:his|hussain's)\s+to\s+(?:set|decide|rule|choose)\s+(?:after|once|when|later)\b", re.I)


def _sentence(rng, kind, cid):
    v, w, o = rng.choice(VERBS), rng.choice(WHENS), rng.choice(OCCS)
    body = {"defer": f"the question {v} again by the assistant {w} {o}",
            "negated": f"the question is not {v} again {w} {o}",
            "again_only": f"the check {v} again on the next build",
            "occasion_only": f"the gate applies {w} {o}",
            "whole": "option B, the wire and the check"}[kind]
    return f"RULINGS: {cid} RULED by Hussain, *\"yes\"* ({body}); none self-resolved."


def _ledger(sentences):
    return "".join(f"## Addendum {n} — x\n\nbody\n\n{s}\n\n" for n, s in sentences)


def _cell(rng, kind):
    base = "**YES** — which owner governs *Dated note 2026-11-04 (Hussain, via x):* RULED (ledger addendum 9): \"yes\""
    occ = rng.choice(OCCS)
    return {"whole": base + ".",
            "deferred": base + f"; {RL.DEFERRED_WORDS} {occ}.",
            "deferred_open": base + f"; link 2 still open; {RL.DEFERRED_WORDS} {occ}.",
            "deferred_owed_text": base + f"; {RL.DEFERRED_WORDS} whatever is owed once {occ}."}[kind]


CELL_TRUTH = {"whole": RL.RULED, "deferred": RL.DEFERRED, "deferred_open": RL.OWED,
              "deferred_owed_text": RL.DEFERRED}
SENT_TRUTH = {"defer": True, "negated": False, "again_only": False, "occasion_only": False, "whole": False}


class _C:
    def __init__(self, key, rows):
        self.key, self.rows = key, rows


def leg_l1(seed, n, names):
    rng = random.Random(seed)
    miss = []
    for i in range(n):
        kind = rng.choice(list(SENT_TRUTH))
        cid = f"CL-{100 + i}"
        got = cid in names["deferred_rulings"](_ledger([(500 + i, _sentence(rng, kind, cid))]))
        if got != SENT_TRUTH[kind]:
            miss.append(("sentence", kind))
        ck = rng.choice(list(CELL_TRUTH))
        if names["ruling_cell"](_cell(rng, ck))[0] != CELL_TRUTH[ck]:
            miss.append(("cell", ck))
        shape = rng.choice(["all", "mixed", "none"])
        rows = {"all": ("1", "2"), "mixed": ("1", "3"), "none": ("3", "4")}[shape]
        held = names["deferred_clusters"]([_C("K", rows)], live={"1", "2", "3", "4"}, deferred_ids={"CL-1", "CL-2"},
                                          open_in=lambda c, live: [r for r in c.rows if r in live])
        if ("K" in held) != (shape == "all"):
            miss.append(("cluster", shape))
        batch = D.Batch(batch_id="B", on="2026-11-13", clusters=("K",), quote="q", by="x")
        pick = names["pick_next"](batch, [["K"]], blocked={}, finished=(), held={}, known={"K"}, deferred=held)
        if (pick.cluster == "K") != (shape != "all"):
            miss.append(("dispatch", shape))
    return {"n": n, "misses": len(miss), "kinds": sorted({f"{a}:{b}" for a, b in miss})}


def real_world():
    """The real inputs, read ONCE (a done-index rebuild costs minutes; every plant scores the same world)."""
    text = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    blocks = {n: RR.addendum_block(text, n) or "" for n in (*REAL_DEFERRED.values(), *REAL_NOT_DEFERRED_ADDENDA)}
    from adaptive_apex.governance.vault_path import vault_root
    reg = (Path(vault_root()) / RL.OPEN_ITEMS_REL).read_text(encoding="utf-8")
    line = next(l for l in reg.split("\n") if l.startswith("| **CL-221**"))
    sys.path.insert(0, str(REPO / "tools"))
    import fold_clusters as FC  # noqa: E402
    with FC.one_read():
        live = FC.open_rows()
        clusters = [c for c in FC.CLUSTERS if c.key not in FC.done_keys()]
    # F74 / CL-855 (session A6, 2026-11-19): L2's held cluster is read with its FOUNDING row only. aa9e1f0f
    # (2026-11-17, CL-784..816 door lines) filed CL-789 into F71; it is OPEN and not a deferral, so the real
    # F71 is now a MIXED cluster, which the shipped dispatcher rightly hands (dispatcher.deferred_clusters:
    # "A cluster with any other open row is still handed") and the plant `mixed_cluster_held` already scores.
    # L2 read RED on that live move, not on a defect. Every other cluster is read as it stands.
    import dataclasses
    clusters = [dataclasses.replace(c, rows=("221",)) if c.key == REAL_HELD_CLUSTER else c for c in clusters]
    return {"blocks": blocks, "reg": reg, "line": line, "live": live, "clusters": clusters, "open_in": FC.open_in}


def leg_l2(names, w):
    out = {"wrong": []}
    for cid, n in REAL_DEFERRED.items():
        if cid not in names["deferred_rulings"](w["blocks"][n]):
            out["wrong"].append(f"{cid} not read as deferred in addendum {n}")
    for n in REAL_NOT_DEFERRED_ADDENDA:
        got = names["deferred_rulings"](w["blocks"][n])
        if got:
            out["wrong"].append(f"addendum {n} read as a deferral: {sorted(got)}")
    line = w["line"]
    cell = RR.row_cells(line)[RR.NEEDS_COL]
    after = RR.build_cell(cell, addendum=1060, quote="yes", on="2026-11-04", by="gate",
                          deferred_to="the futures eligibility question, once Stage 1 is exited")
    if names["ruling_cell"](after)[0] != RL.DEFERRED:
        out["wrong"].append(f"CL-221 recorded with its occasion reads {names['ruling_cell'](after)[0]}")
    # the real register with CL-221 recorded, classified in memory as `rulings.routing` splits it (OPEN rows,
    # the Needs-a-ruling cell); nothing is written, so the gate holds no write site but its record
    ids = set()
    for row in w["reg"].split("\n"):
        if not row.startswith("| **CL-"):
            continue
        c = [x.strip() for x in (RR.set_cell(row, after) if row == line else row).split(" | ")]
        if len(c) >= 10 and c[9].strip(" |").upper().startswith("OPEN") \
                and names["ruling_cell"](c[7])[0] == RL.DEFERRED:
            ids.add(c[0].strip("| *"))
    held = names["deferred_clusters"](w["clusters"], w["live"], ids, w["open_in"])
    if set(held) != {REAL_HELD_CLUSTER}:
        out["wrong"].append(f"held clusters {sorted(held)}, want only {REAL_HELD_CLUSTER}")
    batch = D.Batch(batch_id="B", on="2026-11-13", clusters=(REAL_HELD_CLUSTER,), quote="q", by="x")
    pick = names["pick_next"](batch, [[REAL_HELD_CLUSTER]], blocked={}, finished=(), held={},
                              known={REAL_HELD_CLUSTER}, deferred=held)
    if pick.cluster is not None:
        out["wrong"].append(f"the dispatcher handed {pick.cluster}")
    out["deferred_ids"] = sorted(ids)
    return out


def shipped():
    return {"deferred_rulings": RR.deferred_rulings, "ruling_cell": RL.ruling_cell,
            "deferred_clusters": D.deferred_clusters, "pick_next": D.pick_next}


def plants():
    def no_occasion(text):
        return RR._named_by(OLD_DEFERRED, text)

    shipped_cell = RL.ruling_cell                     # bound now: L2 swaps RL.ruling_cell for the plant

    def no_precedence(cell):
        cls, why = shipped_cell(cell)
        return (RL.DEFERRED, why) if cls == RL.OWED and RL.DEFERRED_WORDS in cell else (cls, why)

    def no_skip(*a, **k):
        k["deferred"] = {}
        return D.pick_next(*a, **k)

    def any_held(clusters, live, deferred_ids, open_in):
        return {c.key: [f"CL-{r}" for r in open_in(c, live)] for c in clusters
                if any(f"CL-{r}" in deferred_ids for r in open_in(c, live))}

    def negation_ignored(text):
        out = {}
        for n, sent in RR._rulings_sentences(text):
            if RR._DEFERRED.search(sent):
                for cid in RR._CL_ID.finditer(sent):
                    out[f"CL-{cid.group(1)}"] = (n, sent)
        return out

    return {"occasion_form_removed": {"deferred_rulings": no_occasion},
            "still_open_precedence_removed": {"ruling_cell": no_precedence},
            "dispatcher_skip_removed": {"pick_next": no_skip},
            "mixed_cluster_held": {"deferred_clusters": any_held},
            "negation_ignored": {"deferred_rulings": negation_ignored}}


def red(r1, r2):
    return bool(r1["misses"] or r2["wrong"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True, help="YYYY-MM-DD; the fresh seed is its ordinal (never a clock)")
    ap.add_argument("--n", type=int, default=2000)
    a = ap.parse_args(argv)
    fresh = _dt.date.fromisoformat(a.run_on).toordinal()
    seeds = [*R24["seeds"]["fixed"], fresh]
    res = {"R24": R24, "run_on": a.run_on, "seeds": seeds, "n": a.n, "green": {}, "plants": {}}
    ok = True
    world = real_world()
    for s in seeds:
        r1, r2 = leg_l1(s, a.n, shipped()), leg_l2(shipped(), world)
        res["green"][str(s)] = {"L1": r1, "L2": r2}
        ok &= not red(r1, r2)
    for name, swap in plants().items():
        names = dict(shipped(), **swap)
        verdicts = {}
        for s in seeds:
            r1, r2 = leg_l1(s, a.n, names), leg_l2(names, world)
            verdicts[str(s)] = {"red": red(r1, r2), "L1": r1["kinds"], "L2": r2["wrong"]}
        res["plants"][name] = verdicts
        ok &= all(v["red"] for v in verdicts.values())
    res["verdict"] = "GREEN" if ok else "RED"
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"mc_cl703_{a.run_on}.json"
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(res, indent=1, ensure_ascii=False), str(path))
    print(f"{res['verdict']}: shipped green on seeds {seeds}; plants red: "
          + ", ".join(f"{k}={all(v['red'] for v in vv.values())}" for k, vv in res["plants"].items()))
    print(f"record: {path.relative_to(REPO)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
