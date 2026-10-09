"""MC gate for CL-196 — does the rulings sitting read a ledger RULINGS paragraph clause by clause?

THE GAP (R3). `adaptive_apex/alerts/rulings.py` `_ledger_items` read the FIRST PHYSICAL LINE of a RULINGS
paragraph, asked for the word "raised" anywhere in it, and dropped the line when it LED with "none". A
negation cue was read as scoping over the whole paragraph. Measured 2026-10-09 on the live ledger: it HID
addenda 584, 589, 591 and 629 (each leads "none ..." and then puts a decision to Hussain), ASKED 528, 531,
534 and 574 (each says the word only negated: "not raised", "neither raised", "None raised"), never read a
raise wrapped onto a later line, and made 672's nine rulings ONE item that one ticket would settle.
research/R-CL196-ledger-raises.md is the reasoning.

TWO LEGS, each on the SHIPPED reader and, on the same path, on each plant:

  L1 GENERATED   a seeded grammar of RULINGS paragraphs: negated raises (a leading count of what was not
                 done, "neither raised", "rather than raised", "raised none", "without ... raised"), owed
                 raises (raised / surfaced for Hussain / remains his / left to him / OWED / asked), a negated
                 clause and an owed clause in ONE sentence across a terminator, enumerations marked (a)-(e)
                 or L03.b with an optional "and" before the last, provisionals (self-resolved, self-ruled, for
                 his confirm), engineering readings, debts owed BY a session, neutral prose and struck spans
                 that carry the word — in random order, with markup, wrapped at random widths. A second world
                 writes dated notes naming one item RULED / CARRIED BY, or carrying only the waiting noun.
                 Truth follows the convention stated in the module. THIS LEG IS CIRCULAR — the grammar and
                 the reader share an author — and proves only that the reader implements its stated
                 convention under order, wrapping and noise.
  L2 REAL        every RULINGS paragraph of addenda 402-673, labelled BLIND by an independent reader that
                 never saw the parser (artifacts/cl196_ledger_raises/truth_parse.json). 500-673 is the
                 DEVELOPMENT set (the reader's cues were revised against its errors, recorded in the note);
                 402-499 is HELD OUT and was never tuned on (Wu et al. 2014: rules fitted in-domain must be
                 measured on held-out in-domain text). Scored at the paragraph level: does it put an owed
                 decision to Hussain. REPORTED with the old reader beside it; L2 gates only the row's own
                 measured claim — the four hidden addenda are read as owed and the four asked wrongly are not.

THE PLANTS, each MUST read RED: the old reader verbatim (L1, L2); a leading "none" scoping over the whole
paragraph (L1, L2); the first physical line only (L1, L2); one item per paragraph (L1); the negation cue
ignored (L1, L2); a negation scope that ignores its terminator (L1); a provisional read as owed — CL-105
decided by fiat (L1); the waiting noun "awaiting his confirm" read as a disposition (L1 retirement world).

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on, never the wall clock.

    py -3.14 scripts/mc_cl196_ledger_raises.py --run-on 2026-10-09 [--n 3000]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import random
import re
import sys
import tempfile
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402

R24 = {
    "red": ["the old reader verbatim from 0087b0a: first line, the word raised, a leading none drops it (L1, L2)",
            "a leading none scopes over the whole paragraph (L1, L2)",
            "the first physical line only: a wrapped raise is never read (L1, L2)",
            "one item per paragraph: an enumeration is one decision and one ticket settles all (L1)",
            "the negation cue ignored: neither raised / not raised is asked (L1, L2)",
            "the negation scope ignores its terminator: none taken, ONE raised is hidden (L1)",
            "a provisional read as owed: CL-105 decided by fiat (L1)",
            "the waiting noun read as a disposition: awaiting his confirm retires an item (L1 retirement)"],
    "green": ["rulings_paragraph, ruling_sentence, ledger_raises and _ledger_items as shipped in "
              "adaptive_apex/alerts/rulings.py"],
    "same_path": ("every leg runs one scorer over rulings_paragraph -> ledger_raises (L1 parse, L2) or over "
                  "_ledger_items on a temporary ledger (L1 retirement); a plant replaces exactly one shipped "
                  "function and nothing else"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT_DIR = REPO / "artifacts" / "cl196_ledger_raises"
TRUTH = OUT_DIR / "truth_parse.json"
LEDGER = REPO / "MILESTONE_LEDGER.md"
#: the row's own measured claim (CL-196, and the four the old reader asked wrongly, found by this fold)
HIDDEN = (584, 589, 591, 629)
ASKED_WRONGLY = (528, 531, 534, 574)

# ------------------------------------------------------------------ L1 grammar --

NEGATED = ["none raised.", "none resolved, none newly raised.", "**two resolved by research, neither raised.**",
           "resolved by research, not raised.", "None raised; the shape was his instruction.",
           "Addendum 9 raises none and 8 raised none.", "a value is recorded as a contradiction rather than raised.",
           "none asked and none owed to Hussain by this act.", "what re-opens it: a trigger without the ruling being raised.",
           "none taken and none self-resolved."]
OWED = ["ONE RAISED for Hussain: the haircut is UNAPPLIED.", "ONE item is surfaced for Hussain and deliberately NOT taken: "
        "the calendar bound.", "The precision-scaling of the weight remains his and untaken.",
        "Q1 (row split) left to Hussain, not built.", "R-ECON-2 still owed.", "one asked — approve the banner text.",
        "Two decisions surfaced on the row: whether the arm splits, and whether the span governs.",
        "three prepared for Hussain, none resolved by this act — retire the door.",
        "OPEN and Hussain's: which object is pre-registered."]
CROSS = ["none taken, ONE raised for Hussain: the boundary.",           # a negated clause, then the raise, ONE sentence
         "none resolved and two decisions surfaced for him: the floor."]
PROVISIONAL = ["One SELF-RESOLVED under the delegation, PROVISIONAL until his confirm: R-F53-1.",
               "one self-ruled under the standing instruction — marked for Hussain's confirm.",
               "This changes behaviour, so it is raised for his confirm.",
               "R-24 raised and provisionally applied as formulated above."]
NOT_HIS = ["One engineering reading surfaced, not a ruling: the commit is the unit.",
           "four probe admissions surfaced as findings for the register.",
           "The figures are owed by a dedicated session and come back to him.",
           "One item is surfaced and NOT taken, as 599 §8 records: the rows' own words."]
NEUTRAL = ["The route was already ruled; this read it.", "R-15 applied.", "No blank bracket was encountered.",
           "Every constant carries its provenance at its definition.", "~~ONE RAISED for Hussain: struck.~~ Withdrawn."]
ENUM_HEADS = ["Raised, none resolved:", "Raised for Hussain, {k} owed, none resolved here:",
              "Two items are surfaced as the operator's and are NOT resolved here:"]


def _enumeration(rng):
    k = rng.randint(2, 5)
    if rng.random() < 0.5:
        labels = [chr(ord("a") + i) for i in range(k)]
        marks = [f"({x})" for x in labels]
    else:
        labels = [f"L{rng.randint(10, 60):02d}.{rng.choice('abcd')}" for _ in range(k)]
        labels = list(dict.fromkeys(labels))
        marks = list(labels)
    elems = [f"{m} the {rng.choice(['floor', 'basis', 'bound', 'owner', 'window'])} {i}" for i, m in enumerate(marks)]
    if rng.random() < 0.5 and len(elems) > 1:
        elems[-1] = "and " + elems[-1]
    head = rng.choice(ENUM_HEADS).format(k=len(elems))
    return f"{head} " + "; ".join(elems) + ".", labels


def world(rng):
    """(paragraph, truth) — truth = {"owed_labels": sorted labels, "" for the unlabelled raise}."""
    sents, labels = [], []
    if rng.random() < 0.7:
        sents.append(rng.choice(NEGATED))              # the ledger's ordinary lead: a count of what was NOT done
    pools = [(NEGATED, None), (OWED, ""), (CROSS, ""), (PROVISIONAL, None), (NOT_HIS, None), (NEUTRAL, None)]
    for _ in range(rng.randint(0, 3)):
        pool, lab = rng.choice(pools)
        sents.append(rng.choice(pool))
        if lab is not None:
            labels.append(lab)
    if rng.random() < 0.3:
        e, labs = _enumeration(rng)
        sents.append(e); labels += labs
    rng.shuffle(sents)
    para = " ".join(sents)
    para = "\n".join(textwrap.wrap(para, rng.randint(30, 110)))    # the ledger wraps; the raise may be on line 3
    truth = sorted(set(labels))
    return para, truth


def parse_score(raises_fn, para_fn, paras):
    """Exact owed-label agreement over generated worlds: (misroutes, worlds)."""
    bad = 0
    for para, truth in paras:
        body = f"intro\nRULINGS: {para}\nFILES: none.\n"
        got = sorted({r.label for r in raises_fn(para_fn(body)) if r.kind == "OWED"})
        bad += got != truth
    return bad, len(paras)


def retirement_world(rng, i):
    """A ledger with one enumerated raise and a later note per item: RULED / CARRIED BY (retire) or the
    waiting noun / no note (stay). Returns (ledger text, the item ids that must stay)."""
    n = 600 + i
    labs = [chr(ord("a") + j) for j in range(rng.randint(2, 4))]
    raise_ = "Raised, none resolved: " + "; ".join(f"({x}) the thing {x}" for x in labs) + "."
    notes, stay = [], []
    for x in labs:
        kind = rng.choice(["ruled", "carried", "waiting", "none"])
        if kind == "ruled":
            notes.append(f"*Dated note — ADD-{n}.{x} RULED by Hussain: \"yes\".*")
        elif kind == "carried":
            notes.append(f"*Dated note — ADD-{n}.{x} CARRIED BY ADD-{n + 50}.b, the same decision.*")
        elif kind == "waiting":
            notes.append(f"*Dated note — ADD-{n}.{x} awaiting his confirm.*")
            stay.append(f"ADD-{n}.{x}")
        else:
            stay.append(f"ADD-{n}.{x}")
    text = (f"# ledger\n\n## Addendum {n} — t\nbody\nRULINGS: {raise_}\nFILES: none.\n\n"
            f"## Addendum {n + 1} — later\nbody\nRULINGS: none raised.\nFILES: none.\n" + "\n".join(notes) + "\n")
    return text, sorted(stay)


def retirement_score(worlds, tmp):
    vault = Path(tmp) / "vault"; (vault / "05-build").mkdir(parents=True, exist_ok=True)
    (vault / "05-build" / "open-items.md").write_text("# empty\n", encoding="utf-8")
    bad = 0
    for k, (text, stay) in enumerate(worlds):
        repo = Path(tmp) / f"r{k}"; repo.mkdir(exist_ok=True)
        (repo / "MILESTONE_LEDGER.md").write_text(text, encoding="utf-8")
        got = sorted(it.id for it in RL._ledger_items(str(repo), str(vault)))
        bad += got != stay
    return bad, len(worlds)


# ------------------------------------------------------------------ L2 real --

def _bodies():
    text = LEDGER.read_text(encoding="utf-8", errors="replace")
    parts = re.split(r"^## Addendum (\d+)", text, flags=re.M)
    out = {}
    for i in range(1, len(parts) - 1, 2):
        out.setdefault(int(parts[i]), parts[i + 1])
    return out


def real_score(raises_fn, para_fn, truth, bodies, lo, hi):
    tp = fp = fn = tn = 0
    fps, fns = [], []
    for row in truth:
        n = row["addendum"]
        if not (lo <= n <= hi) or n not in bodies:
            continue
        y = bool(row["owed"])
        p = any(r.kind == "OWED" for r in raises_fn(para_fn(bodies[n])))
        if y and p: tp += 1
        elif p: fp += 1; fps.append(n)
        elif y: fn += 1; fns.append(n)
        else: tn += 1
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "recall": round(tp / max(1, tp + fn), 3),
            "precision": round(tp / max(1, tp + fp), 3), "false_asks": fps, "missed": fns}


def row_claim(raises_fn, para_fn, bodies):
    owed = lambda n: any(r.kind == "OWED" for r in raises_fn(para_fn(bodies[n])))   # noqa: E731
    return {"hidden_now_read": [n for n in HIDDEN if owed(n)], "asked_wrongly_now_read": [n for n in ASKED_WRONGLY if owed(n)]}


# ------------------------------------------------------------------ plants --

def _old_line_first(body):
    m = RL.RULINGS_LINE.search(body or "")
    return m.group(1).strip() if m else ""


def _plant_old_reader():
    """Verbatim: the first line; owed iff the legacy test routes it; one unlabelled raise."""
    para = _old_line_first
    raises = lambda line: [RL.Raise("OWED", line)] if line and RL._legacy_routes(line) else []   # noqa: E731
    return raises, para


def _plant_lead_none():
    def raises(p):
        return [] if re.match(r"\s*\W*(none|no ruling|nothing)\b", p, re.I) else RL.ledger_raises(p)
    return raises, RL.rulings_paragraph


def _plant_first_line():
    def para(body):
        m = RL.RULINGS_LINE.search(body or "")
        return RL.rulings_paragraph(f"RULINGS: {m.group(1)}\n") if m else ""
    return RL.ledger_raises, para


def _plant_one_item():
    def raises(p):
        rs = RL.ledger_raises(p)
        out = [r for r in rs if not r.label]
        owed = [r for r in rs if r.kind == "OWED"]
        if owed and not any(r.kind == "OWED" and not r.label for r in out):
            out.append(RL.Raise("OWED", " ".join(r.text for r in owed)))
        return out
    return raises, RL.rulings_paragraph


def _swap(name, fn):
    """Replace one shipped module function for the duration of a scorer call."""
    class _Ctx:
        def __enter__(self):
            self.old = getattr(RL, name); setattr(RL, name, fn)
        def __exit__(self, *a):
            setattr(RL, name, self.old)
    return _Ctx()


def _no_negation_cue(sentence):
    flat = re.sub(r"[*`_]+", "", sentence)
    if not RL._AFFIRM.search(flat):
        return RL._LEDGER_SILENT
    if RL._LEDGER_PROVISIONAL_CUE.search(flat):
        return RL._LEDGER_PROVISIONAL
    return RL._LEDGER_NOT_HIS if RL._NOT_HIS.search(flat) else RL._LEDGER_OWED


_UNTERMINATED = re.compile(r"\b(?:none|neither|nor|no|not|never|nothing|without|rather than|instead of)\b.*?\b(?:raised|surfaced|owed|asked)\b", re.I)


def _unterminated_scope(sentence):
    flat = re.sub(r"[*`_]+", "", sentence)
    rest = RL._POST_NEGATED.sub(" ", _UNTERMINATED.sub(" ", flat))
    if not RL._AFFIRM.search(rest):
        return RL._LEDGER_NEGATED if _UNTERMINATED.search(flat) else RL._LEDGER_SILENT
    if RL._LEDGER_PROVISIONAL_CUE.search(flat):
        return RL._LEDGER_PROVISIONAL
    return RL._LEDGER_NOT_HIS if RL._NOT_HIS.search(flat) else RL._LEDGER_OWED


def _provisional_as_owed(sentence):
    k = _SHIPPED_SENTENCE(sentence)
    return RL._LEDGER_OWED if k == RL._LEDGER_PROVISIONAL else k


_SHIPPED_SENTENCE = RL.ruling_sentence
_SHIPPED_RETIRED = RL._item_retired


def _waiting_noun_retires(text, n, label):
    if _SHIPPED_RETIRED(text, n, label):
        return True
    ident = rf"\bADD-{n}(?:\.{re.escape(label)})?(?![.\w])" if label else rf"\bADD-{n}(?![.\w])"
    return bool(re.search(rf"\bnote\b[^\n]{{0,200}}{ident}[^\n]{{0,600}}\bconfirm\w*", text, re.I))


PLANTS = {
    "old_reader": ("parse", _plant_old_reader),
    "lead_none_scopes_paragraph": ("parse", _plant_lead_none),
    "first_line_only": ("parse", _plant_first_line),
    "one_item_per_paragraph": ("parse", _plant_one_item),
    "negation_cue_ignored": ("sentence", _no_negation_cue),
    "scope_ignores_terminator": ("sentence", _unterminated_scope),
    "provisional_read_as_owed": ("sentence", _provisional_as_owed),
    "waiting_noun_retires": ("retire", _waiting_noun_retires),
}


def _run(kind, plant, paras, ret_worlds, truth, bodies, tmp):
    """One pass of every leg with at most one function replaced. Returns the leg results."""
    raises, para = RL.ledger_raises, RL.rulings_paragraph
    ctx = None
    if kind == "parse":
        raises, para = plant()
    elif kind == "sentence":
        ctx = _swap("ruling_sentence", plant)
    elif kind == "retire":
        ctx = _swap("_item_retired", plant)
    if ctx:
        ctx.__enter__()
    try:
        out = {"L1_parse": parse_score(lambda p: raises(p), para, paras),
               "L1_retire": retirement_score(ret_worlds, tmp)}
        if truth is not None:
            out["L2_dev"] = real_score(lambda p: raises(p), para, truth, bodies, 500, 673)
            out["L2_heldout"] = real_score(lambda p: raises(p), para, truth, bodies, 402, 499)
            out["L2_row_claim"] = row_claim(lambda p: raises(p), para, bodies)
    finally:
        if ctx:
            ctx.__exit__()
    return out


def _row_claim_holds(r):
    c = r.get("L2_row_claim")
    return c is None or (len(c["hidden_now_read"]) == len(HIDDEN) and not c["asked_wrongly_now_read"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--n", type=int, default=3000)
    a = ap.parse_args(argv)
    fresh = _dt.date.fromisoformat(a.run_on).toordinal()
    seeds = R24["seeds"]["fixed"] + [fresh]
    paras, ret_worlds = [], []
    for s in seeds:
        rng = random.Random(s)
        paras += [world(rng) for _ in range(a.n)]
        ret_worlds += [retirement_world(rng, i) for i in range(max(20, a.n // 30))]
    truth = json.loads(TRUTH.read_text(encoding="utf-8")) if TRUTH.exists() and LEDGER.exists() else None
    bodies = _bodies() if truth is not None else {}
    out = {"run_on": a.run_on, "seeds": seeds, "n_per_seed": a.n, "l2_truth": str(TRUTH.relative_to(REPO)) if truth else None}
    with tempfile.TemporaryDirectory() as tmp:
        green = _run(None, None, paras, ret_worlds, truth, bodies, tmp)
        out["green"] = green
        green_ok = green["L1_parse"][0] == 0 and green["L1_retire"][0] == 0 and _row_claim_holds(green)
        out["plants"] = {}
        for name, (kind, plant) in PLANTS.items():
            r = _run(kind, plant, paras, ret_worlds, truth, bodies, tmp)
            red = r["L1_parse"][0] > 0 or r["L1_retire"][0] > 0 or not _row_claim_holds(r)
            out["plants"][name] = {"result": "RED" if red else "GREEN", **r}
    ran = len(out["plants"])
    reds = sum(1 for p in out["plants"].values() if p["result"] == "RED")
    out["verdict"] = ("GREEN" if green_ok and reds == ran else "RED") + \
        f" — {reds} of {ran} plants RED; shipped reader misroutes {green['L1_parse'][0]} of {green['L1_parse'][1]} " \
        f"generated paragraphs and {green['L1_retire'][0]} of {green['L1_retire'][1]} retirement worlds" + \
        ("" if truth is None else "; row claim " + ("HOLDS" if _row_claim_holds(green) else "FAILS"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"mc_cl196_{a.run_on}.json").write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    print(out["verdict"])
    if truth is not None:
        for k in ("L2_dev", "L2_heldout"):
            g = green[k]; o = out["plants"]["old_reader"][k]
            print(f"  {k}: shipped recall {g['recall']} precision {g['precision']} (false asks {g['false_asks']}, "
                  f"missed {g['missed']}) | old reader recall {o['recall']} precision {o['precision']}")
    for name, p in out["plants"].items():
        print(f"  plant {name}: {p['result']}  L1 {p['L1_parse'][0]}/{p['L1_parse'][1]}  retire {p['L1_retire'][0]}/{p['L1_retire'][1]}"
              + (f"  row-claim {p['L2_row_claim']}" if "L2_row_claim" in p else ""))
    return 0 if out["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    raise SystemExit(main())
