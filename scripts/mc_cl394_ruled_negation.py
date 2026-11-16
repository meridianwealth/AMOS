r"""CL-394 gate: does the ruled-by reader refuse a verb its own clause negates, keep every real
ruling, and only ever REMOVE acceptances? Research note `research/R-CL394-ruled-negation.md`.

    py -3.14 scripts/mc_cl394_ruled_negation.py                 # fixed seeds
    py -3.14 scripts/mc_cl394_ruled_negation.py --seed 99       # plus a fresh one
    py -3.14 scripts/mc_cl394_ruled_negation.py --record        # the dated record
    py -3.14 scripts/mc_cl394_ruled_negation.py --plant-old     # NEW := OLD; MUST read RED

READ-ONLY. The real ledger is read. OLD is `ruling_record.py` at the pre-fold commit (`git show`),
compiled from the bytes git returns, beside the working module (NEW). Nothing is written but the
record, with --record, through `gate_report.write_record`.

ARMS
  PLANTS     the real addenda: 644 and 793 (a mid-segment "None ruled by Hussain"), 799 (a strike
             cut at its `;`), and 776 (an affirmed ruling after a negated sentence).
  SYNTH      the pre-registered classes and readers, on the tuning set T and the held-out set H
             (both written before the first run; H was read only at the final run).
  LEDGER     every ruled-by verb in the ledger AT THE PRE-FOLD COMMIT, any line, which is the record the hand
             labels were written on; verbs the live ledger gained since are reported under `since_pre_fold`.
             (Corrected 2026-10-26, same day: the first form read the live ledger and went RED at HEAD the moment
             addendum 919 quoted "None ruled by Hussain" — the reader right, the gate's oracle wrong.)
  MONOTONE   per addendum, the ids NEW accepts on RULINGS lines are a subset of OLD's.
  SITTING    `ruled_rows` and `anchors` over the whole ledger, OLD against NEW.

INVARIANTS (fixed before the first run, PREREG in the research note section 5):
  N1 PLANTS: OLD accepts 644, 793 and 799's struck half; NEW refuses all three and accepts 776.
  N2 SYNTH: NEW reads RULED for no negative case on T or H.
  N3 SYNTH: NEW refuses positives only in the named residual class (AFF_NEGCONTENT_COMMA).
  N4 SYNTH: no other reader satisfies N2 with fewer held-out false refusals (the adoption rule).
  N5 LEDGER: NEW negates exactly the hand-labelled verbs (533, 644, 793, 799, 832, 847, 888).
  N6 MONOTONE: no addendum gains an accepted id.
  N7 SITTING: `ruled_rows` retires the same rows; `anchors` loses exactly ADD-644 and ADD-793.
     RE-POINTED 2026-10-28 by R-F118-2's route (addendum 936) to R-CL413-1, RATIFIED in ledger
     addendum 957 (the whole-sentence ruling reading, e8f48334), on Hussain's "yes" relayed by
     amos-assistant the same day: NEW may retire exactly `RATIFIED_ADDS` beyond OLD, each a ruling
     of his verified against its addendum; the anchors clause is unchanged (ADD-644 and ADD-793
     are self-resolved provisionals, R-F42-1..3 and R-F86-A, verified the same day).
  *Dated note, 2026-11-16 (F118 / CL-585, session A7):* ~~MONOTONE and SITTING read the live ledger~~.
     N6 and N7 are scored on the ledger at N7_PIN (cd3ad9c1, the commit that made the re-point above and
     verified RATIFIED_ADDS against its own ledger). The live ledger is still read, and whatever it moved
     since the pin is LISTED under `since_pin` and never asserted. This is the CL-460 pin, and it is N5's
     own form from 74791516. Before it, the gate read RED (N7) because CL-542 and ADD-1184.note7 had
     arrived on the live record, with the reader behaving as ruled. Eng, no ruling: the register row says
     the repair is the CL-460 pin. Moving the pin is a re-point by R-F118-2's route.
"""
from __future__ import annotations

import argparse
import bisect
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
from adaptive_apex.governance import ruling_record as NEW_MOD  # noqa: E402

FIXED_SEEDS = (20261026, 394)
PRE_FOLD = "4ea058199af943f880e04f2c655c4d1bd6261e0e"
RECORD = REPO / "artifacts" / "mc_cl394_ruled_negation" / "run_2026-10-26.json"
#: The rows the ratified whole-sentence reading (R-CL413-1, addendum 957) retires that OLD did
#: not, each verified 2026-10-28 by session prod-e0 against its addendum: CL-02 (622, "remove it
#: as a check but make sure it gets bought up when we set the real limit"), CL-03 (623, "adopt
#: it."), CL-26 (620, "adopt it"). Frozen: the next ruling that moves the queue stales it again.
RATIFIED_ADDS = ["CL-02", "CL-03", "CL-26"]
#: The ledger N6 and N7 are scored on (F118 / CL-585, session A7, 2026-11-16): the commit that re-pointed
#: N7 and verified RATIFIED_ADDS against the ledger it carried. The live ledger grows (CL-542 and
#: ADD-1184.note7 arrived since), and a growing record scored as a regression read RED with the reader
#: behaving as ruled. Growth since the pin is LISTED under `since_pin`, never asserted: the CL-460 pin,
#: and this gate's own N5 precedent (74791516). Moving the pin is a re-point by R-F118-2's route.
N7_PIN = "cd3ad9c11beff9ea22f7cab08623cd797d0350f6"
LABELLED_NEGATED = [533, 644, 793, 799, 832, 847, 888]   #: hand-labelled before the gate (research note section 3)
RESIDUAL_CLASSES = {"AFF_NEGCONTENT_COMMA"}

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["OLD reads 644, 793 and 799's struck half as rulings (N1)",
            "--plant-old: the gate run with NEW := OLD reads RED (N1, N2, N5)"],
    "green": ["NEW keeps 776's ruling after a negated sentence (N1)",
              "NEW keeps every content-negation ruling behind a dash (N3, N5)",
              "no addendum gains an accepted id (N6)", "the sitting retires the same rows (N7)"],
    "same_path": "OLD and NEW read the same ledger text through the same functions; only the module differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}

VERB = re.compile(r"\b(?:ruled|ratified)\s+by\s+Hussain\b", re.I)
NONE_LEAD = re.compile(r"^\s*none\b", re.I)
F109_NEG = re.compile(r"\b(?:none|not|never|nothing|no)\b[^;.]{0,20}?\b(?:ruled|ratified)\s+by\s+Hussain\b", re.I)
NEGEX_TRIG = re.compile(r"\b(?:none|not|never|nothing|no|neither|nor|nobody|if|unless|until|whether|awaiting|"
                        r"pending|before)\b", re.I)
_ID = re.compile(r"\bCL-\d+\b|\bR-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-\d+\b")


def load_old():
    src = subprocess.run(["git", "show", f"{PRE_FOLD}:adaptive_apex/governance/ruling_record.py"], cwd=str(REPO),
                         capture_output=True, env=git_env.scrubbed(), check=True).stdout
    mod = types.ModuleType("ruling_record_old")
    mod.__file__ = f"{PRE_FOLD}:adaptive_apex/governance/ruling_record.py"
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


# ------------------------------------------------------------------ the competing readers (line -> segments)
def _raw_segs(OLD, line):
    body = line.split(":", 1)[1] if ":" in line else ""
    return [s for s in OLD.split_top(body) if VERB.search(s) and not NONE_LEAD.match(s)]


def readers(OLD, NEW):
    def blk(line):
        return '## Addendum 9 — t\n\nHe answered *"yes"*.\n\n' + line + "\nFILES: none.\n"
    return OrderedDict([
        ("OLD", lambda line: OLD.ruled_segments(blk(line))),
        ("F109", lambda line: [s for s in _raw_segs(OLD, line)
                               if any(not F109_NEG.search(s[max(0, v.start() - 30):v.end()]) for v in VERB.finditer(s))]),
        ("NEGEX6", lambda line: [s for s in _raw_segs(OLD, line)
                                 if any(not NEGEX_TRIG.search(" ".join(s[:v.start()].split()[-6:]))
                                        for v in VERB.finditer(s))]),
        ("NEW", lambda line: NEW.ruled_segments(blk(line))),
        ("UNION", lambda line: [s for s in NEW.ruled_segments(blk(line))
                                if any(not NEW.verb_negated(s, v.start())
                                       and not F109_NEG.search(s[max(0, v.start() - 30):v.end()])
                                       for v in VERB.finditer(s))]),
    ])


# ------------------------------------------------------------------ the pre-registered templates
T = {
 "AFF": ['{id} RULED by Hussain, *"yes"*', '{id} RATIFIED by Hussain 2026-10-{d} (addendum {n}, verbatim there)',
         'R-F{k}-1 and {id} ruled by Hussain in session, *"accept"*'],
 "AFF_NEGCONTENT": ['{id}: the census is NOT widened to `artifacts/` — ruled by Hussain in session',
                    '{id}: re-reads are not added to the count — RULED by Hussain, *"yes"*'],
 "AFF_NEGCONTENT_COMMA": ['{id}: no bar is ever excluded from the evaluated record of the strategy, ruled by Hussain'],
 "AFF_AFTER_NEG_SENTENCE": ['no open ticket (none). {id} RATIFIED by Hussain 2026-10-17 (addendum {n})'],
 "AFF_NOLONGER": ['{id}, no longer provisional, RATIFIED by Hussain'],
 "AFF_CODE": ['{id} (`no_default` stays) RULED by Hussain, *"yes"*'],
 "NEG_SUBJECT": ['{id} "agrees" means inside the band. None ruled by Hussain',
                 'R-F{k}-1 recommendation for {id}: built as proposed. None ruled by Hussain in this act.'],
 "NEG_AUX": ['{id} was not ruled by Hussain', '{id} has never been ratified by Hussain'],
 "NEG_OF_LIST": ['None of R-F{k}-1, {id} was ruled by Hussain'],
 "HYPO": ['{id} to be ratified by Hussain at the next sitting', '{id} stands until ratified by Hussain'],
 "STRUCK": ['~~{id} RATIFIED by Hussain, *"yes"*; CL-1 note~~ {id} withdrawn'],
}
H = {
 "AFF": ['{id} ruled by Hussain, *"adopt it"*', '{id} RATIFIED by Hussain in session, *"confirm"*'],
 "AFF_NEGCONTENT": ['{id} — never charge the visible walk — RULED by Hussain',
                    '{id}: no default, no nearest match: ratified by Hussain'],
 "AFF_NEGCONTENT_COMMA": ['{id}: the loop does not restart onto uncommitted code, as ruled by Hussain'],
 "AFF_AFTER_NEG_SENTENCE": ['nothing else changed. {id} RULED by Hussain, *"yes"*'],
 "AFF_NOLONGER": ['{id} not only builds but RATIFIED by Hussain'],
 "AFF_CODE": ['{id} `not_frozen` RATIFIED by Hussain'],
 "NEG_SUBJECT": ['the build is recorded for {id}. Nothing ruled by Hussain in this act',
                 '{id} built. Neither ruled by Hussain'],
 "NEG_AUX": ['{id} is not yet ratified by Hussain', '{id} were never ruled by Hussain'],
 "NEG_OF_LIST": ['none of the rows {id}, CL-2 and CL-3 were ruled by Hussain'],
 "HYPO": ['{id} awaiting being ruled by Hussain', '{id} would be ruled by Hussain if the sitting reached it',
          '{id}: whether ratified by Hussain is open'],
 "STRUCK": ['~~{id} RULED by Hussain, *"no"*~~ {id} re-opened'],
}
POS = {"AFF", "AFF_NEGCONTENT", "AFF_NEGCONTENT_COMMA", "AFF_AFTER_NEG_SENTENCE", "AFF_NOLONGER", "AFF_CODE"}
FILLER = ['CL-{a} RULED by Hussain, *"yes"*', 'R-F{k}-2 self-resolved, PROVISIONAL', 'none self-resolved',
          'open: whether the session continues']


def _world(rng, tmpl):
    rid = f"CL-{rng.randint(7000, 7999)}"
    seg = tmpl.format(id=rid, d=rng.randint(10, 28), n=rng.randint(500, 999), k=rng.randint(10, 99))
    parts = [f.format(a=rng.randint(100, 199), k=rng.randint(10, 99)) for f in rng.sample(FILLER, rng.randint(0, 3))]
    parts.insert(rng.randint(0, len(parts)), seg)
    return "RULINGS: " + "; ".join(parts), rid


def arm_synth(R, templates, seeds, worlds):
    res = {name: {} for name in R}
    for cls, ts in templates.items():
        for name in R:
            res[name][cls] = [0, 0]
        for seed in seeds:
            rng = random.Random(f"{seed}:{cls}")
            for _ in range(worlds):
                line, rid = _world(rng, rng.choice(ts))
                for name, fn in R.items():
                    acc = any(re.search(rf"\b{rid}\b", s) for s in fn(line))
                    res[name][cls][1] += 1
                    res[name][cls][0] += acc != (cls in POS)
    return res


def _false_ruled(r):
    return sum(e for c, (e, _t) in r.items() if c not in POS)


def _false_refused(r):
    return sum(e for c, (e, _t) in r.items() if c in POS)


# ------------------------------------------------------------------ the real record
def arm_plants(OLD, NEW, led):
    def acc(mod, n, needle):
        return any(needle in s for s in mod.ruled_segments(mod.addendum_block(led, n)))
    return OrderedDict([
        ("644 None ruled", {"old": acc(OLD, 644, "None ruled by Hussain"), "new": acc(NEW, 644, "None ruled by Hussain")}),
        ("793 None ruled", {"old": acc(OLD, 793, "None ruled by Hussain"), "new": acc(NEW, 793, "None ruled by Hussain")}),
        ("799 struck half", {"old": acc(OLD, 799, "~~"), "new": acc(NEW, 799, "~~")}),
        ("776 affirmed", {"old": acc(OLD, 776, "R-F21-1 RATIFIED"), "new": acc(NEW, 776, "R-F21-1 RATIFIED")}),
    ])


def arm_ledger(NEW, led):
    starts = [(m.start(), int(m.group(1))) for m in NEW._ADDENDUM.finditer(led)]
    keys = [s for s, _ in starts]
    hits, out = 0, []
    for v in VERB.finditer(led):
        hits += 1
        a = led.rfind("\n", 0, v.start()) + 1
        e = led.find("\n", v.end())
        line = led[a:e if e != -1 else len(led)]
        struck = getattr(NEW, "_STRUCK", None)          # OLD has no strike reading: --plant-old sees none
        blank = struck.sub(lambda m: " " * len(m.group(0)), line) if struck else line
        off = v.start() - a
        n = starts[bisect.bisect_right(keys, v.start()) - 1][1]
        if not blank[off:off + 5].strip():
            out.append({"addendum": n, "why": "struck", "text": line[max(0, off - 60):off + 30]})
        elif hasattr(NEW, "verb_negated") and NEW.verb_negated(blank, off):
            out.append({"addendum": n, "why": "negated", "text": blank[max(0, off - 70):off + 30]})
    return {"verb_hits": hits, "negated": out, "addenda": sorted(x["addendum"] for x in out)}


def arm_monotone(OLD, NEW, led):
    gained, lost = [], []
    for m in NEW._ADDENDUM.finditer(led):
        block = m.group(0)
        o = {i for s in OLD.ruled_segments(block) for i in _ID.findall(s)}
        w = {i for s in NEW.ruled_segments(block) for i in _ID.findall(s)}
        if w - o:
            gained.append({"addendum": int(m.group(1)), "ids": sorted(w - o)})
        if o - w:
            lost.append({"addendum": int(m.group(1)), "ids": sorted(o - w)})
    return {"gained": gained, "lost": lost}


def arm_sitting(OLD, NEW, led):
    a, b = OLD.ruled_rows(led), NEW.ruled_rows(led)
    ao = {x.id for x in OLD.anchors(led, cluster_numbers={})}
    an = {x.id for x in NEW.anchors(led, cluster_numbers={})}
    return {"rows_old": len(a), "rows_new": len(b), "rows_only_old": sorted(set(a) - set(b)),
            "rows_only_new": sorted(set(b) - set(a)), "anchors_only_old": sorted(ao - an),
            "anchors_only_new": sorted(an - ao)}


def _ledger_at(commit):
    return subprocess.run(["git", "show", f"{commit}:MILESTONE_LEDGER.md"], cwd=str(REPO), capture_output=True,
                          env=git_env.scrubbed(), check=True).stdout.decode("utf-8")


def since_pin(OLD, NEW, pinned_led, live_led):
    """What the live ledger moved since the pin, LISTED and never asserted (CL-585): the monotone arm's
    gains and losses that the pinned text does not carry, and the sitting arm's differences beyond it."""
    mp, ml = arm_monotone(OLD, NEW, pinned_led), arm_monotone(OLD, NEW, live_led)
    sp, sl = arm_sitting(OLD, NEW, pinned_led), arm_sitting(OLD, NEW, live_led)
    mono = {k: [x for x in ml[k] if x not in mp[k]] for k in ("gained", "lost")}
    sit = {k: sorted(set(sl[k]) - set(sp[k]))
           for k in ("rows_only_old", "rows_only_new", "anchors_only_old", "anchors_only_new")}
    return mono, sit


def run(seeds, worlds, plant_old=False):
    OLD = load_old()
    NEW = OLD if plant_old else NEW_MOD
    led = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    R = readers(OLD, NEW_MOD)
    if plant_old:
        R["NEW"] = R["OLD"]
    synth = {"T": arm_synth(R, T, seeds, worlds), "H": arm_synth(R, H, seeds, worlds)}
    plants = arm_plants(OLD, NEW, led)
    # N5's labels were written on the ledger AT the pre-fold commit, so N5 reads THAT record; the live ledger
    # grows and quotes the phrase (919 itself does, twice), so its later verbs are reported, never asserted
    labelled_led = subprocess.run(["git", "show", f"{PRE_FOLD}:MILESTONE_LEDGER.md"], cwd=str(REPO),
                                  capture_output=True, env=git_env.scrubbed(), check=True).stdout.decode("utf-8")
    ledger = arm_ledger(NEW, labelled_led)
    live = arm_ledger(NEW, led)
    ledger["since_pre_fold"] = [x for x in live["negated"] if x["addendum"] > max(LABELLED_NEGATED)
                                and x not in ledger["negated"]]
    # CL-585: N6 and N7 score the ledger at N7_PIN; what the live ledger moved since is listed only
    pinned_led = _ledger_at(N7_PIN)
    mono = arm_monotone(OLD, NEW, pinned_led)
    sit = arm_sitting(OLD, NEW, pinned_led)
    mono["since_pin"], sit["since_pin"] = since_pin(OLD, NEW, pinned_led, led)
    new_h = synth["H"]["NEW"]
    inv = OrderedDict()
    inv["N1 plants: OLD accepts 644, 793, 799-struck; NEW refuses them and keeps 776"] = (
        all(plants[k]["old"] and not plants[k]["new"] for k in ("644 None ruled", "793 None ruled", "799 struck half"))
        and plants["776 affirmed"]["old"] and plants["776 affirmed"]["new"])
    inv["N2 synth: NEW reads RULED for no negative case on T or H"] = all(
        _false_ruled(synth[s]["NEW"]) == 0 for s in ("T", "H"))
    inv["N3 synth: NEW refuses positives only in the named residual class"] = all(
        e == 0 for s in ("T", "H") for c, (e, _t) in synth[s]["NEW"].items() if c in POS and c not in RESIDUAL_CLASSES)
    inv["N4 synth: no other admissible reader has fewer held-out false refusals"] = all(
        not (_false_ruled(synth["T"][r]) == 0 and _false_ruled(synth["H"][r]) == 0
             and _false_refused(synth["H"][r]) < _false_refused(new_h))
        for r in R if r != "NEW")
    inv["N5 ledger: NEW negates exactly the hand-labelled verbs"] = ledger["addenda"] == LABELLED_NEGATED
    inv["N6 monotone: no addendum gains an accepted id"] = not mono["gained"]
    inv["N7 sitting: same rows retired; anchors lose exactly ADD-644 and ADD-793"] = (
        not sit["rows_only_old"] and sit["rows_only_new"] == RATIFIED_ADDS and not sit["anchors_only_new"]
        and sit["anchors_only_old"] == ["ADD-644", "ADD-793"])
    tally = {s: {r: {"false_ruled": _false_ruled(v), "false_refused": _false_refused(v), "by_class": v}
                 for r, v in synth[s].items()} for s in synth}
    return {"gate": "mc_cl394_ruled_negation", "seeds": list(seeds), "worlds_per_class_per_seed": worlds,
            "plant_old": plant_old, "R24": R24, "invariants": inv, "plants": plants, "synth": tally,
            "ledger": ledger, "monotone": mono, "sitting": sit,
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--plant-old", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []), a.worlds, plant_old=a.plant_old)
    text = json.dumps(res, indent=1, default=str, ensure_ascii=False)
    print(text)
    if a.record and not a.plant_old:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
