r"""CL-382 gate — does the ruling writer bind each row to ITS OWN quote, refuse
rather than guess when it cannot, and leave the sitting's queue where it was?
Research note `research/R-CL382-ruling-quote-binding.md`; ruled option (2),
ledger addendum 870.

    py -3.14 scripts/mc_cl382_ruling_quote.py                 # fixed seeds
    py -3.14 scripts/mc_cl382_ruling_quote.py --seed 99       # plus a fresh one
    py -3.14 scripts/mc_cl382_ruling_quote.py --record        # the dated record

READ-ONLY. The real ledger is read; OLD is `ruling_record.py` as it stood at the
pre-fold commit (`git show`), loaded beside the working module (NEW). Nothing
is written but the record, with --record, through `gate_report.write_record`.

ARMS
  PLANTS   the real addenda: 863 and 864 for CL-368, 851 for CL-322.
  SYNTH    seeded addenda with known truth: one to four rulings on a RULINGS
           line, each segment carrying its own quote or not, decoy quotes
           (a question, another answer) in the prose before the answer.
  HISTORY  every (addendum, row) a RULINGS segment rules whole in the ledger.
  SITTING  `ruled_rows` over the whole ledger, OLD against NEW.

INVARIANTS (fixed before the first run):
  Q1 PLANTS: OLD binds the wrong quote on all three; NEW binds "yes", "yes"
     and "A' abd s1 approved".
  Q2 SYNTH: NEW binds the true quote for every segment that carries one;
     NEW refuses every quote-less segment among two or more distinct segment
     quotes; every other quote-less segment binds what OLD bound.
  Q3 HISTORY: every pair NEW changes now equals its segment's own quote; every
     other pair is unchanged.
  Q4 SITTING: the set of rows `ruled_rows` retires is IDENTICAL under OLD and
     NEW — the fix moves quotes, never the queue.
     RE-POINTED 2026-10-28 by R-F118-2's route (addendum 936) to the ruling
     that made "identical" stale: R-CL413-1, RATIFIED in ledger addendum 957
     (the whole-sentence ruling reading, built in e8f48334), and Hussain's
     "yes" relayed by amos-assistant the same day to "prod-e0 verifies the
     four unread ids and re-points the three gates". NEW may retire exactly
     `RATIFIED_ADDS` beyond OLD, each a ruling of his read one by one against
     its own addendum; anything else either way is RED, as before.
"""
from __future__ import annotations

import argparse
import types
import json
import random
import re
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report, git_env  # noqa: E402
from adaptive_apex.governance import ruling_record as NEW  # noqa: E402

FIXED_SEEDS = (20261023, 382)
PRE_FOLD = "93c9d827db7d010bda0670222d43582ef79f4783"
RECORD = REPO / "artifacts" / "mc_cl382_ruling_quote" / "run_2026-10-23.json"

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["OLD binds another ruling's quote on 863, 864 and 851 (Q1)",
            "a quote-less segment among two distinct segment quotes is refused (Q2)"],
    "green": ["NEW binds each row's own quote on the real addenda (Q1)",
              "a quote-less segment with one quote in sight binds as before (Q2)",
              "43 of 49 historical pairs are unchanged (Q3)",
              "the sitting retires exactly the same rows, plus the three R-CL413-1 admits (Q4)"],
    "same_path": "OLD and NEW read the same ledger text through the same functions; only the module differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


def load_old():
    full = subprocess.run(["git", "rev-parse", PRE_FOLD], cwd=str(REPO), capture_output=True, text=True,
                          env=git_env.scrubbed()).stdout.strip() or PRE_FOLD
    src = subprocess.run(["git", "show", f"{full}:adaptive_apex/governance/ruling_record.py"], cwd=str(REPO),
                         capture_output=True, env=git_env.scrubbed(), check=True).stdout
    # compiled from the bytes git returns: nothing is written to disk
    mod = types.ModuleType("ruling_record_old")
    mod.__file__ = f"{full}:adaptive_apex/governance/ruling_record.py"
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def _q(mod, led, row, n):
    hits = mod.ledger_rules(led, row, addendum=n)
    if not hits:
        return None
    return {"quote": hits[0].quote, "refused": getattr(hits[0], "quote_refused", "")}


def arm_plants(OLD, led):
    cases = [(863, "CL-368", "yes"), (864, "CL-368", "yes"), (851, "CL-322", "A' abd s1 approved")]
    out = OrderedDict()
    for n, row, truth in cases:
        o, w = _q(OLD, led, row, n), _q(NEW, led, row, n)
        out[f"{n} {row}"] = {"old": o and o["quote"], "new": w and w["quote"], "truth": truth,
                             "old_wrong": bool(o) and o["quote"] != truth, "new_right": bool(w) and w["quote"] == truth}
    return out


#: The rows the ratified whole-sentence reading (R-CL413-1, addendum 957)
#: retires that OLD did not, each verified against its addendum on 2026-10-28
#: by session prod-e0: CL-02 (622, "remove it as a check but make sure it gets
#: bought up when we set the real limit"), CL-03 (623, "adopt it."), CL-26
#: (620, "adopt it"). A frozen list: the next ruling that moves the queue
#: stales it again, and it is re-pointed the same way.
RATIFIED_ADDS = ("CL-02", "CL-03", "CL-26")


ANSWERS = ["yes", "no", "leave it", "adopt", "approved, both", "c", "A' and s1", "keep W", "accept"]
DECOYS = ["Do you rule (A)?", "which option?", "WRITTEN BEFORE ANY DATA WAS EXAMINED"]


def synth_block(rng, n):
    k = rng.randint(1, 4)
    rows = rng.sample(range(5000, 5999), k)
    truths = [rng.choice(ANSWERS) for _ in rows]
    own = [rng.random() < 0.6 for _ in rows]
    prose = []
    if rng.random() < 0.7:
        prose.append(f"Asked *\"{rng.choice(DECOYS)}\"*.")
    for t in truths:
        prose.append(f"He answered *\"{t}\"*.")
    segs = [f"CL-{r} RULED by Hussain, " + (f"*\"{t}\"*" if o else "verbatim above")
            for r, t, o in zip(rows, truths, own)]
    block = (f"## Addendum {n} — synthetic\n\n" + " ".join(prose) + "\n\n"
             + "RULINGS: " + "; ".join(segs) + "; none self-resolved.\nFILES: none.\n")
    return block, list(zip([f"CL-{r}" for r in rows], truths, own))


def arm_synth(OLD, seed, worlds=2000):
    rng = random.Random(seed)
    tally = {"own_right": 0, "own_total": 0, "refused_right": 0, "refused_total": 0,
             "fallback_same": 0, "fallback_total": 0, "old_wrong_on_own": 0, "bad": []}
    for i in range(worlds):
        block, rows = synth_block(rng, 90000 + i)
        seg_quotes = {t for _, t, o in rows if o}
        for row, truth, own in rows:
            w, o = _q(NEW, block, row, 90000 + i), _q(OLD, block, row, 90000 + i)
            if own:
                tally["own_total"] += 1
                tally["own_right"] += w["quote"] == truth
                tally["old_wrong_on_own"] += o["quote"] != truth
                if w["quote"] != truth and len(tally["bad"]) < 5:
                    tally["bad"].append((block[:200], row, w))
            elif len(seg_quotes) >= 2:
                tally["refused_total"] += 1
                tally["refused_right"] += (w["quote"] == "" and bool(w["refused"]))
            else:
                tally["fallback_total"] += 1
                tally["fallback_same"] += w["quote"] == o["quote"]
    return tally


def arm_history(OLD, led):
    pairs, same, changed, wrong = 0, 0, [], []
    for m in NEW._ADDENDUM.finditer(led):
        n, block = int(m.group(1)), m.group(0)
        if not NEW.verbatim_quote(block):
            continue
        for seg in NEW.ruled_segments(block):
            if NEW.is_partial(seg):
                continue
            for cid in sorted(set(NEW._CL_ID.findall(seg))):
                row = f"CL-{cid}"
                o, w = _q(OLD, led, row, n), _q(NEW, led, row, n)
                if not o or not w or o.get("quote") is None:
                    continue
                pairs += 1
                if o["quote"] == w["quote"]:
                    same += 1
                else:
                    own = NEW._QUOTE.search(seg)
                    ok = bool(own) and w["quote"] == re.sub(r"\s+", " ", own.group(1)).strip()
                    changed.append({"addendum": n, "row": row, "old": o["quote"][:60], "new": w["quote"][:60],
                                    "is_own_quote": ok})
                    if not ok:
                        wrong.append(changed[-1])
    return {"pairs": pairs, "same": same, "changed": changed, "changed_not_own": wrong}


def arm_sitting(OLD, led):
    a, b = OLD.ruled_rows(led), NEW.ruled_rows(led)
    return {"old_rows": len(a), "new_rows": len(b), "only_old": sorted(set(a) - set(b)),
            "only_new": sorted(set(b) - set(a)),
            "quote_changed": sorted(r for r in set(a) & set(b) if a[r].quote != b[r].quote)}


#: F118, a section 46.3 repair, the CL-460 shape: Q3 and Q4 judge the ledger at the gate's last re-point (R-CL413-1,
#: addendum 957), never the live one. Rulings transcribed since as dated notes are listed, never scored.
LEDGER_AT = "64080cf9709dc954fcd4eaf2700c4450f757d6f5"


def run(seeds, worlds):
    OLD = load_old()
    led = subprocess.run(["git", "show", f"{LEDGER_AT}:MILESTONE_LEDGER.md"], cwd=str(REPO), capture_output=True,
                         check=True, env=git_env.scrubbed()).stdout.decode("utf-8", "replace")
    live = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    plants = arm_plants(OLD, led)
    synth = {str(s): arm_synth(OLD, s, worlds) for s in seeds}
    hist = arm_history(OLD, led)
    sit = arm_sitting(OLD, led)
    inv = OrderedDict()
    inv["Q1 plants: OLD wrong, NEW right on 863, 864, 851"] = all(
        v["old_wrong"] and v["new_right"] for v in plants.values())
    inv["Q2 synth: own quote bound, ambiguity refused, fallback unchanged"] = all(
        t["own_right"] == t["own_total"] and t["refused_right"] == t["refused_total"]
        and t["fallback_same"] == t["fallback_total"] for t in synth.values())
    inv["Q3 history: every change is the segment's own quote"] = not hist["changed_not_own"]
    inv["Q4 sitting: the same rows retired"] = (
        not sit["only_old"] and tuple(sit["only_new"]) == RATIFIED_ADDS)
    return {"gate": "mc_cl382_ruling_quote", "seeds": list(seeds), "R24": R24, "invariants": inv,
            "plants": plants, "synth": synth, "history": hist, "sitting": sit,
            "live_not_own": arm_history(OLD, live)["changed_not_own"],
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=2000)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    res = run(list(FIXED_SEEDS) + (a.seed or []), a.worlds)
    text = json.dumps(res, indent=1, default=str, ensure_ascii=False)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
