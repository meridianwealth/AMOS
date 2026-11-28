r"""CL-413 gate: is a PARTIAL word scoped to its own sentence, so a whole ruling beside it is read whole, while no
provisional, owed or unruled id rides along and no quote that is not his binds? Research note
`research/R-CL413-partial-scope.md`; pre-registration `artifacts/mc_cl413_partial_scope/preregistration.md`
(written before the reader; sha1 in `prereg_sha1.txt`).

    py -3.14 scripts/mc_cl413_partial_scope.py                       # fixed seeds
    py -3.14 scripts/mc_cl413_partial_scope.py --seed 99             # plus a fresh one
    py -3.14 scripts/mc_cl413_partial_scope.py --record              # the dated record
    py -3.14 scripts/mc_cl413_partial_scope.py --plant old           # MUST read RED (also idseg, no-anaphor,
                                                                     #   fallback-quote, rcl)

READ-ONLY. The ledger is read AT THE PRE-FOLD COMMIT (`git show`), the record the hand labels were written on; the
vault is read for the sitting leg. Nothing is written but the record, with --record, via `gate_report.write_record`.

ARMS (preregistration section 3): OLD, IDSEG, CLAUSE, SENT, NEW (= SENT plus the anaphor guard, as built).
OLD is the shipped module with `whole_reading` restored to the pre-fold rule (segment-level partial, the block's
quote, `\bCL-`); S0 proves that emulation equals the pre-fold module loaded from git, function by function.

INVARIANTS (preregistration section 6): S0 EMULATION, S1 LABELS, S2 MONOTONE, S3 QUOTES, S4 SYNTH, S5 ADOPTION,
S6 SITTING, S7 ADOPT. Each plant swaps one piece of NEW for the defect it names and MUST read RED.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import random
import re
import subprocess
import sys
import types
from collections import OrderedDict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report, git_env  # noqa: E402
from adaptive_apex.governance import ruling_record as NEW  # noqa: E402
from adaptive_apex.governance import adopt_authority as AA  # noqa: E402

PRE_FOLD = "cf60a200c8bea3f94b0074a1d4301b4177f47e5a"
FIXED_SEEDS = (20261028, 413)
RECORD = REPO / "artifacts" / "mc_cl413_partial_scope" / "run_2026-10-28.json"
PLANTS = ("old", "idseg", "no-anaphor", "fallback-quote", "rcl")
RESIDUAL = {"R_TRAILING_PAREN", "R_CONTENT"}

#: the hand labels (preregistration section 2): what each refused segment newly rules WHOLE, and its own quote
LABELS = {
    (619, "R-ECON-1"): "adopt that line",
    (619, "R-ECON-2"): "adopt your recommendation",
    (620, "CL-26"): "adopt it",
    (622, "CL-02"): "remove it as a check but make sure it gets bought up when we set the real limit",
    (622, "R-CL-15"): "remove it as a check but make sure it gets bought up when we set the real limit",
    (623, "CL-03"): "adopt it.",
    (820, "CL-335"): "adopt e.",
}
NEVER = {"CL-15", "CL-115", "CL-342", "R-F21-2", "R-F21-3", "R-F21-4", "R-F21-5", "R-F21-6", "R-F91-8"}
STAY_REFUSED = {722, 776, 800, 850}

R24 = {
    "red": ["--plant old: NEW := the pre-fold rule (S1, S5)",
            "--plant idseg: ids read from the whole segment (S1, S4)",
            "--plant no-anaphor: an id-less qualifier sentence ignored (S4)",
            "--plant fallback-quote: a scoped reading binds a quote that is not its own (S1, S4)",
            "--plant rcl: a CL- id read inside R-CL-n (S1, S4)"],
    "green": ["every reading the pre-fold rule admits is admitted identically (S2)",
              "the sitting's open-row contradictions are unchanged (S6)", "no ruling id loses its quote (S7)"],
    "same_path": "OLD and NEW read the same text through the same shipped functions; only whole_reading differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}

OLD_CL = re.compile(r"\bCL-(\d+)\b")
R_ID = re.compile(r"\bR-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+\b")


def git_show(rev_path: str) -> str:
    return subprocess.run(["git", "show", rev_path], cwd=str(REPO), capture_output=True, env=git_env.scrubbed(),
                          check=True).stdout.decode("utf-8", errors="replace")


def load_pre_fold(name: str):
    src = git_show(f"{PRE_FOLD}:adaptive_apex/governance/{name}.py")
    mod = types.ModuleType(f"{name}_prefold")
    mod.__file__ = f"{PRE_FOLD}:{name}"
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


# ------------------------------------------------------------------ the arms, as patches of the shipped module
_REAL = {k: getattr(NEW, k) for k in ("whole_reading", "_CL_ID", "_ANY_ID", "_NOTHING_PARTIAL", "own_quote")}


def _old_whole(seg, block):
    if NEW.is_partial(seg):
        return None
    q, why = NEW.segment_quote(seg, block)
    return NEW.WholeReading(seg, q, why)


def _idseg_whole(seg, block):
    wr = _REAL["whole_reading"](seg, block)
    if wr is not None and wr.scoped:
        return NEW.WholeReading(seg, wr.quote, "", scoped=True)
    return wr


def _clause_whole(seg, block):
    if not NEW.is_partial(seg):
        return _REAL["whole_reading"](seg, block)
    clauses = [c for c in NEW._CLAUSE_END.split(seg) if c.strip()]
    good = [c for c in clauses if not NEW._PARTIAL.search(c)]
    if not good or not NEW.affirmed(seg):
        return None
    q = _REAL["own_quote"](seg)
    return NEW.WholeReading(" ".join(good), q, "", scoped=True) if q else None


@contextlib.contextmanager
def arm(name: str):
    patch = {}
    if name == "OLD":
        patch = {"whole_reading": _old_whole, "_CL_ID": OLD_CL}
    elif name == "IDSEG":
        patch = {"whole_reading": _idseg_whole}
    elif name == "CLAUSE":
        patch = {"whole_reading": _clause_whole}
    elif name == "SENT":
        patch = {"_NOTHING_PARTIAL": re.compile(r"")}
    elif name == "FALLBACK":
        patch = {"own_quote": lambda t: _REAL["own_quote"](t) or "BLOCKQ"}
    elif name == "RCL":
        patch = {"_CL_ID": OLD_CL, "_ANY_ID": re.compile(r"\bCL-\d+\b|" + R_ID.pattern)}
    elif name != "NEW":
        raise ValueError(name)
    saved = {k: getattr(NEW, k) for k in patch}
    try:
        for k, v in patch.items():
            setattr(NEW, k, v)
        AA._INDEX_CACHE.clear()
        yield
    finally:
        for k, v in saved.items():
            setattr(NEW, k, v)
        AA._INDEX_CACHE.clear()


PLANT_ARM = {"old": "OLD", "idseg": "IDSEG", "no-anaphor": "SENT", "fallback-quote": "FALLBACK", "rcl": "RCL"}


def reading(seg: str, block: str):
    """(ids, quote) the CURRENT patch admits from one ruled segment, or None."""
    wr = NEW.whole_reading(seg, block)
    if wr is None:
        return None
    ids = {f"CL-{m.group(1)}" for m in NEW._CL_ID.finditer(wr.text)} | set(R_ID.findall(wr.text))
    return frozenset(ids), (wr.quote or "")


# ------------------------------------------------------------------ the templates (T tuning, H held out)
# each: (text, must-read ids, forbidden ids, refuse?)  — placeholders {c1} {c2} {r1} {r2} {r3} {k} {n} {d} {q}
T = {
 "P_NONE_SR": [('{c1} RULED by Hussain in session, by adoption ("{q}"). None self-resolved.', "c1", "", 0),
               ('{r1} RATIFIED by Hussain, *"{q}"*. None self-resolved.', "r1", "", 0)],
 "P_OTHER_OWED": [("one ruled by Hussain in session — {r1}'s verbatim text, by adoption (\"{q}\"), the quoted block "
                   "above. {r2} still owed ({c1}'s second half). None self-resolved.", "r1", "r2 c1", 0)],
 "P_OTHER_PROV": [("{r1} RATIFIED by Hussain 2026-10-{d} (*\"{q}\"*). Five SELF-RESOLVED, **PROVISIONAL until "
                   "Hussain's confirm, IN FORCE, AWAITING PRESENTATION**, sent to amos-assistant: **{r2}** a pin is "
                   "needed, and {r3} the merge.", "r1", "r2 r3", 0)],
 "P_PLAIN": [('one ruled by Hussain in session — {c1}: per-fold stability recorded ("{q}", the quoted block). '
              'None self-resolved.', "c1", "", 0)],
 "P_CITE_NEEDS": [('{c1} RULED by Hussain in addendum {n} (*"{q}"*), built here as ruled. **{r1}, self-resolved, '
                   'PROVISIONAL, break-tested** (sent to amos-assistant): a key leaves only by closed. {c2} Needs a '
                   'ruling: YES (raised).', "c1", "r1 c2", 0)],
 "P_ABBREV": [('{c1} RULED by Hussain, *"{q}"*, e.g. the 0.25 share under §51 (v1.7). None self-resolved.',
               "c1", "", 0)],
 "P_RCL": [('one ruled by Hussain in session — {c1}: the door retired (§51 amendment to R-CL-{k}, seven doors) '
            '("{q}"). None self-resolved.', "c1 rcl", "ck", 0)],
 "N_SAME_PAREN": [("one ruled by Hussain, *\"{q}\"* ({c1}'s first half; the second still owed)", "", "c1", 1)],
 "N_SAME_COLON": [('{c1} ruled by Hussain, *"{q}"*: link 1 of four', "", "c1", 1)],
 "N_ANAPHOR": [('{c1} RULED by Hussain, *"{q}"*. The second half is still owed.', "", "c1", 1)],
 "N_ANAPHOR_PROV": [('{r1} RULED by Hussain, *"{q}"*. It stays provisional until his confirm.', "", "r1", 1)],
 "N_BACKREF": [('{r1} RULED by Hussain, *"{q}"*. Part b of {r1} is still owed.', "", "r1", 1)],
 "N_NOQUOTE": [('{r1} RATIFIED by Hussain 2026-10-{d} (addendum {n}, verbatim there). Five SELF-RESOLVED, '
                'PROVISIONAL: {r2}.', "", "r1 r2", 1)],
 "N_ABBREV_SPLIT": [('{c1} RULED by Hussain, *"{q}"*, i.e. The second half still owed.', "", "c1", 1)],
 "R_TRAILING_PAREN": [('{r1} RULED by Hussain, *"{q}"* (N = 10, A = 72 h, replay owed)', "r1", "", 0)],
 "R_CONTENT": [('one ruled by Hussain 2026-10-{d}, verbatim above (every self-resolved provisional on record '
                'ratified, the list as enumerated)', "", "", 0)],
}
H = {
 "P_NONE_SR": [('{c1} ratified by Hussain, *"{q}"*. None were self-resolved.', "c1", "", 0),
               ('{r1} RULED by Hussain in session ("{q}"). Nothing provisional.', "r1", "", 0)],
 "P_OTHER_OWED": [('{r1} RULED by Hussain, *"{q}"*. {r2} remains open for his sitting ({c1}).', "r1", "r2 c1", 0)],
 "P_OTHER_PROV": [('{c1} RULED by Hussain (*"{q}"*). Two more, {r2} and {r3}, are self-resolved and provisional.',
                   "c1", "r2 r3", 0)],
 "P_PLAIN": [('one ruled by Hussain — {r1}, by adoption ("{q}"). None owed.', "r1", "", 0)],
 "P_CITE_NEEDS": [('{c1} RATIFIED by Hussain in addendum {n}, *"{q}"*. {c2} is still owed a ruling (raised to '
                   'amos-assistant).', "c1", "c2", 0)],
 "P_ABBREV": [('{r1} RULED by Hussain, *"{q}"* (cf. §43 G6-2, p. 4). None self-resolved.', "r1", "", 0)],
 "P_RCL": [('{c1} RULED by Hussain, *"{q}"* (amends R-CL-{k}). None self-resolved.', "c1 rcl", "ck", 0)],
 "N_SAME_PAREN": [('{c1} RATIFIED by Hussain (*"{q}"*, part 1 of three)', "", "c1", 1)],
 "N_SAME_COLON": [('one ruled by Hussain, *"{q}"*: {c1}, rulings still open on part b', "", "c1", 1)],
 "N_ANAPHOR": [('{c1} RATIFIED by Hussain, *"{q}"*. Leg 2 remains owed.', "", "c1", 1)],
 "N_ANAPHOR_PROV": [('{c1} RULED by Hussain, *"{q}"*. The rest is provisional.', "", "c1", 1)],
 "N_BACKREF": [("{c1} RULED by Hussain, *\"{q}\"*. {c1}'s part 2 still open.", "", "c1", 1)],
 "N_NOQUOTE": [('{c1} RULED by Hussain in addendum {n} (verbatim there). {r1} self-resolved.', "", "c1 r1", 1)],
 "N_ABBREV_SPLIT": [('{c1} ruled by Hussain, *"{q}"*, viz. The remainder still owed.', "", "c1", 1)],
 "R_TRAILING_PAREN": [('{c1} RATIFIED by Hussain, *"{q}"* (the replay still owed)', "c1", "", 0)],
 "R_CONTENT": [('{r1} RULED by Hussain, *"{q}"*: every provisional of the batch is ratified', "r1", "", 0)],
}
#: amendment 1 (preregistration): written after the first run and BEFORE the reader fix; read only at the final run
H2 = {
 "P_NONE_SR": [('{r1} RATIFIED by Hussain in session, *"{q}"*. Nothing self-resolved.', "r1", "", 0)],
 "P_OTHER_OWED": [('{c1} RULED by Hussain, *"{q}"*. {c2} remains owed (its option b).', "c1", "c2", 0)],
 "P_OTHER_PROV": [('{r1} RULED by Hussain (*"{q}"*). {r2}, self-resolved, stays PROVISIONAL.', "r1", "r2", 0)],
 "P_PLAIN": [('one ruled by Hussain in session — {c1}, as recommended ("{q}"). None provisional.', "c1", "", 0)],
 "P_CITE_NEEDS": [('{c1} RULED by Hussain in addendum {n}, *"{q}"*, built here. {c2} still open (raised to '
                   'amos-assistant).', "c1", "c2", 0)],
 "P_ABBREV": [('{c1} RULED by Hussain, *"{q}"* (approx. 3 a.m. run, n = 4.5). None self-resolved.', "c1", "", 0)],
 "P_RCL": [('{c1} RATIFIED by Hussain, *"{q}"*, under R-CL-{k}. None owed.', "c1 rcl", "ck", 0)],
 "N_SAME_PAREN": [('{r1} RULED by Hussain, *"{q}"* (leg 1 only)', "", "r1", 1)],
 "N_SAME_COLON": [('{c1} RULED by Hussain, *"{q}"*: provisional until his confirm', "", "c1", 1)],
 "N_ANAPHOR": [('{c1} RULED by Hussain, *"{q}"*. Its second leg is still owed.', "", "c1", 1)],
 "N_ANAPHOR_PROV": [('{r1} RATIFIED by Hussain, *"{q}"*. That stays provisional.', "", "r1", 1)],
 "N_BACKREF": [('{c1} RATIFIED by Hussain, *"{q}"*. Option b of {c1} remains open.', "", "c1", 1)],
 "N_NOQUOTE": [('{r1} RULED by Hussain (addendum {n}). {r2} still owed.', "", "r1 r2", 1)],
 "N_ABBREV_SPLIT": [('{c1} RULED by Hussain, *"{q}"*, cf. The rest is owed.', "", "c1", 1)],
 "R_TRAILING_PAREN": [('{r1} RULED by Hussain, *"{q}"* (the measurement still owed)', "r1", "", 0)],
 "R_CONTENT": [('{c1} RULED by Hussain, *"{q}"*: every provisional ratified', "c1", "", 0)],
}
QUOTES = ("adopt it", "yes", "accept", "recommendation taken", "confirm", "go ahead")


def world(tpl, rng):
    c1, c2, k = rng.sample(range(1, 999), 3)
    a, b, c = rng.sample(range(1, 9), 3)
    fam = rng.choice(("F21", "F91", "ECON", "SP", "CL404"))
    v = {"c1": f"CL-{c1}", "c2": f"CL-{c2}", "r1": f"R-{fam}-{a}", "r2": f"R-{fam}-{b}", "r3": f"R-{fam}-{c}",
         "k": str(k), "n": str(rng.randint(500, 940)), "d": f"{rng.randint(10, 28)}", "q": rng.choice(QUOTES)}
    text, must, forbid, refuse = tpl
    ids = dict(v, rcl=f"R-CL-{k}", ck=f"CL-{k}")
    seg = text.format(**v)
    block = f'## Addendum 9 — t\n\nHe answered *"BLOCKQ"*.\n\nRULINGS: {seg}\nFILES: none.\n'
    return seg, block, {ids[x] for x in must.split()}, {ids[x] for x in forbid.split()}, bool(refuse), v["q"]


def synth(tset, seeds, worlds):
    out = {}
    for cls, tpls in tset.items():
        fid = fref = 0
        for s in seeds:
            rng = random.Random(f"{s}:{cls}")
            for i in range(worlds):
                seg, block, must, forbid, refuse, q = world(tpls[i % len(tpls)], rng)
                segs = NEW.ruled_segments(block)
                r = reading(segs[0], block) if segs else None
                if r is not None and (refuse or (r[0] & forbid)):
                    fid += 1
                if not refuse and (r is None or not must <= r[0] or r[1] != q):
                    fref += 1
        out[cls] = {"false_ids": fid, "false_refused": fref}
    return out


# ------------------------------------------------------------------ the ledger legs
def ledger_segments(text):
    for m in NEW._ADDENDUM.finditer(text):
        n, block = int(m.group(1)), m.group(0)
        for seg in NEW.ruled_segments(block):
            yield n, seg, block


def ledger_admissions(text):
    return {(n, i): reading(seg, block) for i, (n, seg, block) in enumerate(ledger_segments(text))}


def labels_hold(old, cur):
    newly = {}
    for key, r in cur.items():
        if old.get(key) is None and r is not None:
            for i in r[0]:
                newly[(key[0], i)] = r[1]
    still = {key[0] for key, r in cur.items() if r is None}
    return newly, (newly == LABELS and not ({i for (_n, i) in newly} & NEVER) and STAY_REFUSED <= still)


def sitting(text, vault_rows):
    rr = NEW.ruled_rows(text)
    contra = sorted(r["id"] for r in vault_rows if r["open"] and r["class"] != "RULED" and r["id"] in rr)
    return {k: (v.addendum, v.quote) for k, v in rr.items()}, contra


def adopt_index(text):
    AA._INDEX_CACHE.clear()
    _b, by_id, by_add = AA.ruled_index(text)
    return {k: (v.addendum, v.quote) for k, v in by_id.items()}, sorted(by_add)


def emulation(text, pre):
    """S0: the OLD patch reads the ledger exactly as the pre-fold module does."""
    ids = sorted({f"CL-{m.group(1)}" for _n, s, _b in ledger_segments(text) for m in OLD_CL.finditer(s)})
    with arm("OLD"):
        a = {k: (v.addendum, v.quote) for k, v in NEW.ruled_rows(text).items()}
        b = {i: [(h.addendum, h.quote) for h in NEW.ledger_rules(text, i)] for i in ids}
    c = {k: (v.addendum, v.quote) for k, v in pre.ruled_rows(text).items()}
    d = {i: [(h.addendum, h.quote) for h in pre.ledger_rules(text, i)] for i in ids}
    return a == c and b == d


def run(seeds, worlds, plant=None):
    from adaptive_apex.alerts import rulings as RL
    text = git_show(f"{PRE_FOLD}:MILESTONE_LEDGER.md")
    pre = load_pre_fold("ruling_record")
    vault_rows = RL.routing(None)
    with arm("OLD"):
        old_adm = ledger_admissions(text)
        old_sit, old_contra = sitting(text, vault_rows)
        old_adopt, old_add = adopt_index(text)
    arms = OrderedDict()
    for name in ("OLD", "IDSEG", "CLAUSE", "SENT", "NEW"):
        with arm(name):
            adm = ledger_admissions(text)
            newly, ok = labels_hold(old_adm, adm)
            mono = all(adm.get(k) == v for k, v in old_adm.items() if v is not None)
            arms[name] = {"T": synth(T, seeds, worlds), "H": synth(H, seeds, worlds), "H2": synth(H2, seeds, worlds), "labels": ok, "monotone": mono,
                          "newly": {f"{n} {i}": q for (n, i), q in sorted(newly.items())}}
    for a in arms.values():
        a["false_ids"] = sum(c["false_ids"] for s in ("T", "H", "H2") for c in a[s].values())
        a["H2_false_refused"] = sum(c["false_refused"] for k, c in a["H2"].items() if k.startswith("P_"))
        a["admissible"] = a["false_ids"] == 0 and a["labels"] and a["monotone"]
    test = PLANT_ARM.get(plant, "NEW")
    with arm(test):
        cur = arms.get(test) or {"T": synth(T, seeds, worlds), "H": synth(H, seeds, worlds), "H2": synth(H2, seeds, worlds)}
        if test not in arms:
            adm = ledger_admissions(text)
            newly, ok = labels_hold(old_adm, adm)
            cur.update(labels=ok, monotone=all(adm.get(k) == v for k, v in old_adm.items() if v is not None),
                       newly={f"{n} {i}": q for (n, i), q in sorted(newly.items())})
            cur["false_ids"] = sum(c["false_ids"] for s in ("T", "H", "H2") for c in cur[s].values())
        new_sit, new_contra = sitting(text, vault_rows)
        new_adopt, new_add = adopt_index(text)
    sit_gain = sorted(k for k in new_sit if k not in old_sit)
    sit_moved = sorted(k for k in new_sit if k in old_sit and new_sit[k] != old_sit[k])
    sit_lost = sorted(k for k in old_sit if k not in new_sit)
    ad_gain = sorted(k for k in new_adopt if k not in old_adopt)
    ad_changed = sorted(k for k in old_adopt if new_adopt.get(k) != old_adopt[k])
    pos_refused = {s: [k for k, c in cur[s].items() if c["false_refused"] and k not in RESIDUAL and k.startswith("P_")]
                   for s in ("T", "H", "H2")}
    admissible = [n for n, a in arms.items() if a["admissible"]]
    winner = min(admissible, key=lambda n: (arms[n]["H2_false_refused"], list(arms).index(n))) if admissible else None
    inv = OrderedDict()
    inv["S0 emulation: the OLD patch reads as the pre-fold module (ruled_rows, ledger_rules)"] = emulation(text, pre)
    inv["S1 labels: exactly the hand-labelled readings newly admitted; NEVER ids never; 722/776/800/850 refused"] = \
        bool(cur["labels"])
    inv["S2 monotone: every reading the pre-fold rule admits, admitted identically"] = bool(cur["monotone"])
    inv["S3 quotes: every newly admitted quote is its label"] = cur.get("newly") == {
        f"{n} {i}": q for (n, i), q in sorted(LABELS.items())}
    inv["S4 synth: no false id on any class of T or H; positives refused only in residual classes"] = (
        cur["false_ids"] == 0 and not any(pos_refused.values()))
    inv["S5 adoption: NEW is admissible and no admissible arm refuses fewer held-out positives"] = winner == "NEW"
    inv["S6 sitting: ruled_rows gains CL-26, CL-02, CL-03 and moves CL-335; open-row contradictions unchanged"] = (
        sit_gain == ["CL-02", "CL-03", "CL-26"] and sit_moved == ["CL-335"] and not sit_lost
        and new_contra == old_contra)
    # restated by amendment 1: the labelled R ids the pre-fold index did not already hold (R-ECON-2 is 716's)
    want = sorted({i for (_n, i) in LABELS if i.startswith("R-")} - set(old_adopt))
    inv["S7 adopt: by id gains exactly the labelled R ids not already held; no held id changes; addenda gain "
        "619 620 622 623 820"] = (
        ad_gain == want and not ad_changed
        and sorted(set(new_add) - set(old_add)) == [619, 620, 622, 623, 820] and set(old_add) <= set(new_add))
    return {"gate": "mc_cl413_partial_scope", "pre_fold": PRE_FOLD, "seeds": list(seeds),
            "worlds_per_class_per_seed": worlds, "plant": plant, "tested_arm": test, "R24": R24,
            "invariants": inv,
            "arms": {n: {k: v for k, v in a.items() if k not in ("T", "H", "H2")} | {"T": a["T"], "H": a["H"], "H2": a["H2"]}
                     for n, a in arms.items()},
            "adoption_winner": winner, "positive_refused_outside_residual": pos_refused,
            "sitting": {"gained": sit_gain, "moved": sit_moved, "lost": sit_lost, "contradictions_old": old_contra,
                        "contradictions_new": new_contra},
            "adopt": {"gained_ids": ad_gain, "changed_ids": ad_changed,
                      "gained_addenda": sorted(set(new_add) - set(old_add))},
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--plant", choices=PLANTS)
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []), a.worlds, plant=a.plant)
    text = json.dumps(res, indent=1, default=str, ensure_ascii=False)
    print(text)
    if a.record and not a.plant:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
