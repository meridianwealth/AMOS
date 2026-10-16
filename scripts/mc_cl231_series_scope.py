"""MC gate for CL-231 — does a RULINGS cue before a colon govern every "; "-separated item of its series?

THE GAP (R3). `adaptive_apex/alerts/rulings.py` split a RULINGS paragraph into clauses at ". " AND at "; ",
and read each clause for its own cue. So addendum 678's *"Raised for Hussain: whether ... TIME leg ...;
whether a replayed creation-time limit may stand in for the 8 strategies with none recorded."* read
OWED / SILENT: the second question had no cue of its own and reached no sitting (measured 2026-10-13 by
the F27 fold, re-measured 2026-10-15 at HEAD 5bd426d). The same paragraph's *"the units it made owed are
aligned here to a compounded fraction (engineering's, per that note)"* read OWED on the word "owed" and was
joined to the TIME-leg raise. research/R-CL231-series-scope.md is the reasoning.

THE CONVENTION the shipped reader implements (and this gate's L1 truth follows by construction):
  * an OWED cue BEFORE a sentence's first ": " governs every later clause of the SAME sentence split off
    at a "; " outside brackets and carrying no enumeration marker — each is one decision, s2, s3, ...;
    the head keeps the paragraph's own `ADD-N` id;
  * a "; " inside brackets is inside an item; an enumeration marker takes the enumeration path as before;
  * a DASH does not open a series (measured: an aside as often as a list on the live ledger);
  * a negated head never opens a series (the negation scope is removed before the cue is read);
  * a clause naming engineering as the owner — "(engineering's, per that note)" — is NOT_HIS.

TWO LEGS, each on the SHIPPED reader and, on the same path, on each plant:

  L1 GENERATED   a seeded grammar: colon series of 2-4 items (questions, imperatives, CL-ids), items
                 carrying bracketed "; ", enumerated series "(a) ...; (b) ...", dash-introduced series,
                 negated heads "none raised: ...; ...", an engineering-owned tail clause after a series,
                 provisionals, neutral prose and struck spans — shuffled, with markup, wrapped at random
                 widths. Truth is the expected (label, text) list by construction. THIS LEG IS CIRCULAR —
                 the grammar and the reader share an author — and proves only that the reader implements
                 its stated convention under order, wrapping and noise.
  L1 LIMIT       the one shape the convention gets WRONG by design (Jones 1994: "words : words ; words ."
                 is ambiguous): a trailing INDEPENDENT clause after a colon series is read as an item.
                 Reported, never gated — its prevalence on the live ledger is 0 of 5 series items.
  L2 REAL        every RULINGS paragraph of addenda 402-746, labelled BLIND per DECISION by readers that
                 never saw the parser: 500-673 the CL-196 development set, 402-499 the CL-196 held-out set
                 (artifacts/cl196_ledger_raises/truth_parse.json, paragraph-level quotes re-read per
                 decision), and 674-746 labelled for THIS fold before the reader was changed
                 (artifacts/cl231_series_scope/truth_eset.json — the CL-196 E row, out of sample for both
                 readers). Gates the row's own claim: 678's second raise is read as its own OWED item, and
                 on EVERY set the shipped reader finds at least as many labelled decisions as the
                 pre-CL-231 reader while producing no more items that match no labelled decision.

THE PLANTS, each MUST read RED: the pre-CL-231 reader (no series ever opens; L1, L2 claim); a dash
opens a series (L1, L2 false items); a bracketed "; " splits the item it is inside (L1); an enumeration
marker unseen, so the record's own elements come out as s-items (L1); the engineering-owned clause read
as owed (L1). A sixth plant was written and found GREEN: dropping a marker check from `_series_item`
changed nothing, because the enumeration branch precedes the series branch in `ledger_raises` — the
guard was dead code and is not in the shipped reader; the branch order is what the `_marker` plant pins.

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on, never the wall clock.
The record is written through `write_record`, never over an existing one (CL-205).

    py -3.14 scripts/mc_cl231_series_scope.py --run-on 2026-10-15 [--n 2000] [--out PATH]
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import json
import random
import re
import sys
import textwrap
from pathlib import Path
from typing import List, Tuple

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402

R24 = {
    "red": ["the pre-CL-231 reader: no cue ever reaches past a '; ', so 678's second question is SILENT (L1, L2 claim)",
            "a dash opens a series: an aside after a raise becomes a decision (L1; L2 false items at 481, 533)",
            "a '; ' inside brackets splits the item it is inside (L1)",
            "an enumeration marker unseen: the record's own (a)/(b) elements come out as s-items under the head (L1)",
            "the engineering-owned clause after a series is read as owed and joined to the raise (L1)"],
    "green": ["_clauses, _opens_series, _series_item, _ENGINEERING_OWNS, ruling_sentence and ledger_raises as "
              "shipped in adaptive_apex/alerts/rulings.py"],
    "same_path": ("every leg runs one scorer over rulings_paragraph -> ledger_raises; a plant swaps exactly one "
                  "module attribute for the duration of its pass and nothing else"),
    "seeds": {"fixed": [231, 678], "fresh": "the ordinal of --run-on"},
}
OUT_DIR = REPO / "artifacts" / "cl231_series_scope"
TRUTH_CL196 = REPO / "artifacts" / "cl196_ledger_raises" / "truth_parse.json"
TRUTH_ESET = OUT_DIR / "truth_eset.json"
LEDGER = REPO / "MILESTONE_LEDGER.md"
SETS = {"dev": (TRUTH_CL196, 500, 673), "heldout": (TRUTH_CL196, 402, 499), "eset": (TRUTH_ESET, 674, 746)}
ROW_ADDENDUM, ROW_TEXT = 678, "whether a replayed creation-time limit may stand in for the 8 strategies"

# ------------------------------------------------------------------ L1 grammar --

HEADS = ["Raised for Hussain", "ONE raised and NOT taken", "Two asked", "OPEN and Hussain's",
         "New rulings asked, both engineering-prepared and his to give", "Asked"]
ITEMS = ["whether the TIME leg is dropped, re-scaled or kept as a shadow",
         "whether a replayed creation-time limit may stand in for the strategies with none recorded",
         "set the canary share (5)", "any door move under I50", "approve (1)-(4) for the build order",
         "CL-143's two family mechanisms", "which object is pre-registered", "the ack-SLO of 7 days (a priori)",
         "may the bot stage DRAFT records for a session to apply", "the daily budget (USD 10)"]
BRACKET_ITEMS = ["the ratchet bars (0.5 down on 10 rated; 0.9 up over two windows on 20)",
                 "whether the floor binds [at 25 bps; at 40 bps] before the first fill",
                 "the window (seven days; two windows up)"]
ENG_TAILS = ["the units it made owed are aligned here to a compounded fraction (engineering's, per that note)",
             "the wiring is engineering's and is built here", "the owed figures are engineering's to derive"]
INDEPENDENT = ["the build proceeds on the stated default", "the gate stays GREEN meanwhile",
               "nothing else changes in this act"]
NEGATED_HEADS = ["none raised", "neither raised", "none asked and none owed to Hussain by this act"]
DASHES = ["—", "–"]
PROVISIONAL = ["One SELF-RESOLVED under the delegation, PROVISIONAL until his confirm: R-F53-1.",
               "This changes behaviour, so it is raised for his confirm."]
NEUTRAL = ["The route was already ruled; this read it.", "R-15 applied.", "No blank bracket was encountered.",
           "~~Raised for Hussain: struck A; struck B.~~ Withdrawn.", "Every constant carries its provenance."]


def _wrap_markup(rng, s: str) -> str:
    if rng.random() < 0.3:
        s = s.replace("Raised", "**Raised**", 1)
    return s


def _series(rng, items: List[str]) -> Tuple[str, List[Tuple[str, str]]]:
    """A colon series sentence and its expected (label, text) list."""
    head = rng.choice(HEADS)
    s = f"{head}: " + "; ".join(items) + "."
    # the head raise is the sentence's FIRST clause only (the reader's unlabelled item); each later item
    # is one decision under the head's words, the last keeping the sentence's full stop
    exp = [("", f"{head}: {items[0]}" + ("." if len(items) == 1 else ""))]
    for i, it in enumerate(items[1:], start=2):
        exp.append((f"s{i}", f"{head}: {it}" + ("." if i == len(items) else "")))
    return s, exp


def world(rng) -> Tuple[str, List[Tuple[str, str]], bool]:
    """(raw paragraph, expected OWED (label, text) list, carries the known limit)."""
    sentences: List[Tuple[str, List[Tuple[str, str]]]] = []
    limit = False
    kind = rng.choice(["series", "series", "bracket", "enum", "dash", "negated", "eng_tail", "limit"])
    if kind == "series":
        k = rng.randint(2, 4)
        sentences.append(_series(rng, rng.sample(ITEMS, k)))
    elif kind == "bracket":
        items = [rng.choice(BRACKET_ITEMS), rng.choice(ITEMS)]
        rng.shuffle(items)
        sentences.append(_series(rng, items))
    elif kind == "enum":
        k = rng.randint(2, 4)
        items = rng.sample(ITEMS, k)
        marks = [f"({chr(ord('a') + i)})" for i in range(k)]
        head = "Raised, none resolved"
        s = f"{head}: " + "; ".join(f"{m} {it}" for m, it in zip(marks, items)) + "."
        exp = [(chr(ord("a") + i), (f"{head}: " if i == 0 else "") + f"{m} {it}" + ("." if i == k - 1 else ""))
               for i, (m, it) in enumerate(zip(marks, items))]
        sentences.append((s, exp))
    elif kind == "dash":
        k = rng.randint(2, 3)
        items = rng.sample(ITEMS, k)
        s = f"three prepared for Hussain, none resolved by this act {rng.choice(DASHES)} " + "; ".join(items) + "."
        sentences.append((s, [("", f"three prepared for Hussain, none resolved by this act {s.split(' ', 9)[9].split(' ', 1)[0]} {items[0]}")]))
    elif kind == "negated":
        s = f"{rng.choice(NEGATED_HEADS)}: " + "; ".join(rng.sample(ITEMS, 2)) + "."
        sentences.append((s, []))
    elif kind == "eng_tail":
        items = rng.sample(ITEMS, rng.randint(1, 2))
        head = rng.choice(HEADS)
        s = f"{head}: " + "; ".join(items) + "; " + rng.choice(ENG_TAILS) + "."
        exp = [("", f"{head}: {items[0]}")] + [(f"s{i}", f"{head}: {it}") for i, it in enumerate(items[1:], start=2)]
        sentences.append((s, exp))
    else:                                                       # the known limit, reported only
        limit = True
        items = rng.sample(ITEMS, rng.randint(1, 2))
        head = rng.choice(HEADS)
        s = f"{head}: " + "; ".join(items) + "; " + rng.choice(INDEPENDENT) + "."
        sentences.append((s, [("", f"{head}: {items[0]}")] + [(f"s{i}", f"{head}: {it}") for i, it in enumerate(items[1:], start=2)]))
    for _ in range(rng.randint(0, 2)):
        sentences.append((rng.choice(NEUTRAL), []))
    if rng.random() < 0.4:
        sentences.append((rng.choice(PROVISIONAL), []))
    rng.shuffle(sentences)
    raw = " ".join(_wrap_markup(rng, s) for s, _ in sentences)
    exp = [e for _, es in sentences for e in es]
    width = rng.choice([60, 80, 100, 10_000])
    raw = "\n".join(textwrap.wrap(raw, width, break_on_hyphens=False)) if width < 10_000 else raw
    return raw, exp, limit


def _owed(reader, raw: str) -> List[Tuple[str, str]]:
    return [(r.label, re.sub(r"[*`_]+", "", r.text)) for r in reader(RL.rulings_paragraph(f"RULINGS: {raw}\n"))
            if r.kind == "OWED"]


def _loose_first(owed):
    """Compare loose raises by their joined text, elements by (label, text), order-free for loose."""
    return sorted(owed)


def parse_score(reader, worlds) -> Tuple[int, int, int, int]:
    """(misroutes, n, limit worlds read with a false item, limit worlds)."""
    bad = lim_bad = lim_n = 0
    for raw, exp, limit in worlds:
        got = _owed(reader, raw)
        if limit:
            lim_n += 1
            if len(got) > len(exp):
                lim_bad += 1
            exp = exp + [(f"s{len(exp) + 1}", None)]     # the convention reads the trailing clause too
            if len(got) == len(exp) and _loose_first([g for g in got if g[1] is not None][:-1]) == \
                    _loose_first([e for e in exp if e[1] is not None]):
                continue
            bad += 1
            continue
        if _loose_first(got) != _loose_first(exp):
            bad += 1
    return bad, len(worlds), lim_bad, lim_n


# ------------------------------------------------------------------ L2 real --

def _norm(s: str) -> str:
    return " ".join(re.sub(r"[*`_]+", "", s).split()).lower()


def _hit(q: str, t: str) -> bool:
    body = t.split(": ", 1)[1] if ": " in t else t
    body = body.rstrip(". ")
    return q[:30] in t or (len(body) >= 15 and body in q)


def _bodies() -> dict:
    text = LEDGER.read_text(encoding="utf-8", errors="replace")
    parts = re.split(r"^## Addendum (\d+)", text, flags=re.M)
    out = {}
    for i in range(1, len(parts) - 1, 2):
        out.setdefault(int(parts[i]), RL.rulings_paragraph(parts[i + 1]))
    return out


def real_score(reader, truth, bodies, lo, hi) -> dict:
    tot = found = items = false_items = 0
    row = None
    for r in truth:
        n = r["addendum"]
        if not (lo <= n <= hi):
            continue
        texts = [_norm(x.text) for x in reader(bodies.get(n, "")) if x.kind == "OWED"]
        qs = [_norm(q["quote"]) for q in r["owed"]]
        for q in qs:
            tot += 1
            found += any(_hit(q, t) for t in texts)
        for t in texts:
            items += 1
            false_items += not any(_hit(q, t) for q in qs)
        if n == ROW_ADDENDUM:
            row = any(_norm(ROW_TEXT) in t and t.startswith(_norm("Raised for Hussain: whether a replayed")) for t in texts)
    return {"decisions": tot, "found": found, "items": items, "items_with_no_labelled_decision": false_items,
            "row_claim_678_second_raise_is_its_own_item": row}


# ------------------------------------------------------------------ plants --

@contextlib.contextmanager
def _swap(name, value):
    old = getattr(RL, name)
    setattr(RL, name, value)
    try:
        yield
    finally:
        setattr(RL, name, old)


_SHIPPED_OPENS = RL._opens_series


def _clauses_bracket_blind(paragraph: str):
    """The split at EVERY "; ", brackets or not — the pre-CL-231 pieces, with the continuation flag."""
    out = []
    for sent in RL._SENTENCE_END.split(paragraph or ""):
        for j, piece in enumerate(RL._SEMI.split(sent)):
            piece = piece.strip()
            if piece:
                if out and RL._ABBREV.search(out[-1][0]):
                    out[-1] = (f"{out[-1][0]} {piece}", out[-1][1])
                else:
                    out.append((piece, j > 0))
    return out


def _opens_with_dash(sentence: str) -> bool:
    if _SHIPPED_OPENS(sentence):
        return True
    flat = re.sub(r"[*`_]+", "", sentence)
    m = re.search(r"\s[—–]\s", flat)
    return bool(m) and bool(RL._AFFIRM.search(RL._POST_NEGATED.sub(" ", RL._NEGATED_RAISE.sub(" ", flat[:m.start()]))))


PLANTS = {
    "pre_cl231_no_series": ("_opens_series", lambda s: False),
    "dash_opens_series": ("_opens_series", _opens_with_dash),
    "bracketed_semicolon_splits": ("_clauses", _clauses_bracket_blind),
    "enumeration_marker_unseen": ("_marker", lambda t: ""),
    "engineering_clause_owed": ("_ENGINEERING_OWNS", re.compile(r"(?!x)x")),
}


def _run(worlds, truths, bodies, swap=None) -> dict:
    ctx = _swap(*swap) if swap else contextlib.nullcontext()
    with ctx:
        bad, n, lim_bad, lim_n = parse_score(RL.ledger_raises, worlds)
        out = {"L1_misroutes": bad, "L1_worlds": n, "L1_limit_false_items": lim_bad, "L1_limit_worlds": lim_n}
        for name, (truth, lo, hi) in truths.items():
            out[f"L2_{name}"] = real_score(RL.ledger_raises, truth, bodies, lo, hi)
    return out


def _claim_holds(r: dict, old: dict) -> bool:
    for name in SETS:
        g, o = r.get(f"L2_{name}"), old.get(f"L2_{name}")
        if g is None or o is None:
            continue
        if g["found"] < o["found"] or g["items_with_no_labelled_decision"] > o["items_with_no_labelled_decision"]:
            return False
    e = r.get("L2_eset")
    return e is None or bool(e["row_claim_678_second_raise_is_its_own_item"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    fresh = _dt.date.fromisoformat(a.run_on).toordinal()
    seeds = R24["seeds"]["fixed"] + [fresh]
    worlds = []
    for s in seeds:
        rng = random.Random(s)
        worlds += [world(rng) for _ in range(a.n)]
    truths = {}
    if LEDGER.exists():
        for name, (path, lo, hi) in SETS.items():
            if path.exists():
                truths[name] = (json.loads(path.read_text(encoding="utf-8")), lo, hi)
    bodies = _bodies() if truths else {}
    out = {"run_on": a.run_on, "seeds": seeds, "n_per_seed": a.n,
           "l2_truth": {k: str(SETS[k][0].relative_to(REPO)) for k in truths}}
    green = _run(worlds, truths, bodies)
    old = _run(worlds, truths, bodies, swap=PLANTS["pre_cl231_no_series"])
    out["green"] = green
    out["pre_cl231_reader"] = old
    green_ok = green["L1_misroutes"] == 0 and _claim_holds(green, old)
    out["plants"] = {}
    for name, swap in PLANTS.items():
        r = _run(worlds, truths, bodies, swap=swap)
        red = r["L1_misroutes"] > 0 or not _claim_holds(r, old)
        out["plants"][name] = {"result": "RED" if red else "GREEN", **r}
    ran = len(out["plants"])
    reds = sum(1 for p in out["plants"].values() if p["result"] == "RED")
    out["verdict"] = ("GREEN" if green_ok and reds == ran else "RED") + \
        f" - {reds} of {ran} plants RED; shipped reader misroutes {green['L1_misroutes']} of {green['L1_worlds']} " \
        f"generated paragraphs; the known limit reads a false item on {green['L1_limit_false_items']} of " \
        f"{green['L1_limit_worlds']} limit worlds (reported, not gated)" + \
        ("" if not truths else "; row claim " + ("HOLDS" if _claim_holds(green, old) else "FAILS"))
    text = json.dumps(out, indent=1, sort_keys=True)
    from adaptive_apex.governance.gate_report import write_record
    write_record(text, Path(a.out).resolve() if a.out else OUT_DIR / f"mc_cl231_{a.run_on}.json")
    print(out["verdict"])
    for name in truths:
        g, o = green[f"L2_{name}"], old[f"L2_{name}"]
        print(f"  L2 {name}: shipped found {g['found']}/{g['decisions']} items {g['items']} unlabelled "
              f"{g['items_with_no_labelled_decision']} | pre-CL-231 found {o['found']}/{o['decisions']} items "
              f"{o['items']} unlabelled {o['items_with_no_labelled_decision']}")
    for name, p in out["plants"].items():
        print(f"  plant {name}: {p['result']}  L1 {p['L1_misroutes']}/{p['L1_worlds']}")
    return 0 if out["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
