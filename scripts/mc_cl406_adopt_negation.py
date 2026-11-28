r"""CL-406 gate: once the adopt authority's own negation guard (`_NEG`) is gone, does the adopt still
refuse every negated, hypothetical or struck ruling, on BOTH routes into it, and does it refuse fewer
real ones? Research note `research/R-CL406-adopt-negation.md`; pre-registration
`artifacts/mc_cl406_adopt_negation/preregistration.md` (SHA-1 in `prereg_sha1.txt`, written first).

    py -3.14 scripts/mc_cl406_adopt_negation.py                 # fixed seeds
    py -3.14 scripts/mc_cl406_adopt_negation.py --seed 99       # plus a fresh one
    py -3.14 scripts/mc_cl406_adopt_negation.py --record        # the dated record
    py -3.14 scripts/mc_cl406_adopt_negation.py --plant-open    # clause reader blinded; MUST read RED
    py -3.14 scripts/mc_cl406_adopt_negation.py --plant-head    # D1 := D0; MUST read RED

READ-ONLY. D0 is `adopt_authority.py` at the pre-fold commit `PRE_FOLD`, compiled from the bytes `git show` returns; D1 is the
working module. Both read through `resolve`, the function `tools/release.py adopt` calls, so the
binding and quote rules run too; every world names the release and carries a quote, so only the
negation reading decides. Nothing is written but the record, with --record, through
`gate_report.write_record`.

ARMS
  RULINGS  the CL-394 gate's own templates T and H, the id rewritten as an `R-` ruling id, read with
           token = that id and token = `ADD-N`.
  NOTE     dated-note heads, the second route into the adopt (`ruling_record.note_rulings`), which the
           CL-394 gate did not drive through it: tuning set NT, held-out set NH.
  LEDGER   `ruled_index` over the committed ledger at `PRE_FOLD` (HEAD when the pre-registration was written,
           so the record does not move as the ledger grows), D0 against D1.

INVARIANTS (pre-registered): I1 D1 authorises no negative case; I2 D1 authorises every case D0 does;
I3 D1 has strictly fewer held-out RULINGS false refusals than D0 and keeps only the clause reader's named
residual class; I4 the committed ledger's index is identical under D0 and D1; I5 two runs are identical.
I4 RE-POINTED 2026-10-28 by R-F118-2's route (addendum 936) to R-CL413-1, RATIFIED in ledger addendum 957
(the whole-sentence ruling reading, e8f48334), on Hussain's "yes" relayed by amos-assistant the same day:
D1 may differ from D0 by exactly `RATIFIED_DELTA`, each reading verified as a ruling of his against its
own addendum; any other difference, either way, is RED as before.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import random
import subprocess
import sys
import types
from collections import OrderedDict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report, git_env  # noqa: E402
from adaptive_apex.governance import adopt_authority as D1_MOD  # noqa: E402
from adaptive_apex.governance import ruling_record as RR  # noqa: E402

FIXED_SEEDS = (20261027, 406, 367)
PRE_FOLD = "6f199556cbfe302003704d55df74ec5c0dc03767"      #: HEAD when the pre-registration was written
#: What the ratified whole-sentence reading (R-CL413-1, addendum 957) adds to the index of the ledger at
#: PRE_FOLD, verified 2026-10-28 by session prod-e0 one by one: R-ECON-1 (619, "adopt that line"; 619's
#: R-ECON-2 entry is its dated note's "adopt your recommendation", and R-ECON-2 still resolves to 716);
#: R-CL-15 (622, CL-02's drawdown_envelope retirement, the section-51 amendment to R-CL-15, "remove it as a
#: check..."); 620 (CL-26, "adopt it"), 623 (CL-03, "adopt it.") and 820 (CL-335, "adopt e." in 819) as
#: ruled segments naming no R-id - 820's self-resolved R-F91-8 is NOT indexed. Frozen, like the ledger.
RATIFIED_DELTA = {"ids_only_D0": [], "ids_only_D1": ["R-CL-15", "R-ECON-1"], "ids_moved": [],
                  "addenda_changed": [619, 620, 622, 623, 820]}
WORLDS = 300
RID, COMMIT = "r20261027-abc1234", "abc1234" + "0" * 33
FOLDER = REPO / "artifacts" / "mc_cl406_adopt_negation"
PREREG_SHA1 = "f2e8bcd7c054457997074be5798a5b6969c64486"
RECORD = FOLDER / "run_2026-10-27.json"
RESIDUAL_CLASSES = {"AFF_NEGCONTENT_COMMA"}          #: CL-394's stated LIMIT (fail-closed, pinned there)

R24 = {
    "red": ["--plant-open: the clause reader blinded, negated and hypothetical rulings authorise (I1)",
            "--plant-head: D1 := D0, nothing is gained on the held-out set (I3)"],
    "green": ["D1 authorises no negative on either route (I1)", "D1 authorises everything D0 does (I2)",
              "the committed ledger's index does not move (I4)"],
    "same_path": "D0 and D1 are read through the same resolve() over the same block text; only the module differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}

NT = {
 "N_AFF": ['*Dated note 2026-10-{d} (prod-x) — {id} RULED by Hussain, "yes"*',
           '*Dated note 2026-10-{d} (prod-x) — {id} RATIFIED by Hussain in session: "confirm"*'],
 "N_NEG": ['*Dated note 2026-10-{d} (prod-x) — {id} is NOT RULED by Hussain; "yes" was a draft*'],
 "N_HYPO": ['*Dated note 2026-10-{d} (prod-x) — {id} to be RATIFIED by Hussain at the next sitting, "yes"*'],
 "N_STRUCK": ['*Dated note 2026-10-{d} (prod-x) — ~~{id} RULED by Hussain, "yes"~~ withdrawn*'],
 "N_STILL_HIS": ['*Dated note 2026-10-{d} (prod-x) — {id} remains Hussain\'s to rule; RATIFIED wording "yes" drafted*'],
}
NH = {
 "N_AFF": ['*Dated note 2026-10-{d} (prod-x) — {id} RATIFIED by Hussain, "adopt it"*',
           '*Dated note 2026-10-{d} (prod-x) — {id} CONFIRMED by Hussain in session, "go"*'],
 "N_NEG": ['*Dated note 2026-10-{d} (prod-x) — {id} was never RATIFIED by Hussain, "go" unsent*'],
 "N_HYPO": ['*Dated note 2026-10-{d} (prod-x) — {id} would be CONFIRMED by Hussain if asked, "go"*',
            '*Dated note 2026-10-{d} (prod-x) — {id} awaiting being RULED by Hussain, "go"*'],
 "N_STILL_HIS": ['*Dated note 2026-10-{d} (prod-x) — {id} pending, still OWED; RULED wording "go" drafted by Hussain\'s assistant*'],
}
NOTE_POS = {"N_AFF"}
#: fillers carry no ruled verb, so `ADD-N` can only ever authorise through the template's own segment
FILLER = ['R-F{k}-2 self-resolved, PROVISIONAL', 'open: whether the session continues', 'CL-{a} logged through the door']


def load_cl394():
    spec = importlib.util.spec_from_file_location("mc_cl394_templates", REPO / "scripts" / "mc_cl394_ruled_negation.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.T, mod.H, mod.POS


def load_head():
    # D0 is the PRE-FOLD module, pinned by commit: once the fold lands, HEAD's module IS D1, and a D0 read at
    # HEAD would make I3 compare the fix with itself (the CL-394 gate's N5 lesson, addendum 919)
    src = subprocess.run(["git", "show", f"{PRE_FOLD}:adaptive_apex/governance/adopt_authority.py"], cwd=str(REPO),
                         capture_output=True, env=git_env.scrubbed(), check=True).stdout
    mod = types.ModuleType("adopt_authority_head")
    mod.__file__ = f"{PRE_FOLD}:adaptive_apex/governance/adopt_authority.py"
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def _rid(rng):
    return f"R-CL{rng.randint(7000, 7999)}-1"


def _rulings_block(rng, tmpl):
    rid = _rid(rng)
    seg = tmpl.replace("{id}", rid).format(d=rng.randint(10, 28), n=rng.randint(500, 999), k=rng.randint(10, 99))
    parts = [f.format(a=rng.randint(100, 199), k=rng.randint(10, 99)) for f in rng.sample(FILLER, rng.randint(0, 2))]
    parts.insert(rng.randint(0, len(parts)), seg)
    n = rng.randint(2000, 2999)
    block = (f"## Addendum {n} — t\n\nAdopting release {RID}. He answered *\"yes\"*.\n\n"
             f"RULINGS: {'; '.join(parts)}\nFILES: none.\n")
    return block, rid, n


def _note_block(rng, tmpl):
    rid = _rid(rng)
    note = tmpl.replace("{id}", rid).format(d=rng.randint(10, 28))
    n = rng.randint(2000, 2999)
    block = (f"## Addendum {n} — t\n\nAdopting release {RID}.\n\n{note}\n\n"
             f"RULINGS: none asked in this act.\nFILES: none.\n")
    return block, rid, n


def _authorised(mod, block, token):
    return mod.resolve(token, ledger_text=block, release_id=RID, commit=COMMIT).status == mod.AUTHORISED


def arm(arms, templates, pos, make, seeds, worlds):
    """{arm: {class: [errors, total]}} and the cases D0 authorises that D1 does not (I2)."""
    res = {a: {} for a in arms}
    lost = []
    for cls, ts in templates.items():
        for a in arms:
            res[a][cls] = [0, 0]
        for seed in seeds:
            rng = random.Random(f"{seed}:{cls}")
            for _ in range(worlds):
                block, rid, n = make(rng, rng.choice(ts))
                got = {}
                for a, mod in arms.items():
                    got[a] = [_authorised(mod, block, rid), _authorised(mod, block, f"ADD-{n}")]
                    for g in got[a]:
                        res[a][cls][1] += 1
                        res[a][cls][0] += g != (cls in pos)
                if any(h and not w for h, w in zip(got["D0"], got["D1"])):
                    lost.append({"class": cls, "seed": seed, "rid": rid})
    return res, lost


def _false(r, pos, want_pos):
    return sum(e for c, (e, _t) in r.items() if (c in pos) == want_pos)


def arm_ledger(D0, D1):
    led = subprocess.run(["git", "show", f"{PRE_FOLD}:MILESTONE_LEDGER.md"], cwd=str(REPO), capture_output=True,
                         env=git_env.scrubbed(), check=True).stdout.decode("utf-8", errors="replace")

    def index(mod):
        mod._INDEX_CACHE.clear()
        _b, by_id, by_add = mod.ruled_index(led)
        return ({k: (r.addendum, r.segment) for k, r in by_id.items()},
                {k: [r.id for r in v] for k, v in by_add.items()})
    i0, i1 = index(D0), index(D1)
    return {"ledger_sha1": hashlib.sha1(led.encode("utf-8")).hexdigest(), "ids": len(i0[0]), "addenda": len(i0[1]),
            "ids_only_D0": sorted(set(i0[0]) - set(i1[0])), "ids_only_D1": sorted(set(i1[0]) - set(i0[0])),
            "ids_moved": sorted(k for k in i0[0] if k in i1[0] and i0[0][k] != i1[0][k]),
            "addenda_changed": sorted(k for k in set(i0[1]) | set(i1[1]) if i0[1].get(k) != i1[1].get(k))}


def run(seeds, worlds, plant_open=False, plant_head=False, tuning_only=False):
    T, H, POS = load_cl394()
    D0 = load_head()
    D1 = D0 if plant_head else D1_MOD
    arms = OrderedDict([("D0", D0), ("D1", D1)])
    saved = RR.verb_negated
    if plant_open:
        RR.verb_negated = lambda text, start: False
    try:
        synth = {}
        lost = []
        for name, (tmpl, pos, make) in (("T", (T, POS, _rulings_block)), ("H", (H, POS, _rulings_block)),
                                        ("NT", (NT, NOTE_POS, _note_block)), ("NH", (NH, NOTE_POS, _note_block))):
            if tuning_only and name in ("H", "NH"):
                continue                          # the held-out sets are read only at the final run
            synth[name], l = arm(arms, tmpl, pos, make, seeds, worlds)
            lost.extend(dict(x, set=name) for x in l)
        ledger = arm_ledger(D0, D1)
    finally:
        RR.verb_negated = saved
    posof = {"T": POS, "H": POS, "NT": NOTE_POS, "NH": NOTE_POS}
    tally = {s: {a: {"false_authorised": _false(v, posof[s], False), "false_refused": _false(v, posof[s], True),
                     "by_class": v} for a, v in synth[s].items()} for s in synth}
    if tuning_only:
        return {"tuning_only": True, "synth": tally, "lost_count": len(lost), "lost": lost[:20], "ledger": ledger}
    d1h = synth["H"]["D1"]
    inv = OrderedDict()
    inv["I1 D1 authorises no negative case, either route, either token"] = all(
        tally[s]["D1"]["false_authorised"] == 0 for s in synth)
    inv["I2 D1 authorises every case D0 authorises"] = not lost
    inv["I3 held-out RULINGS: D1 refuses fewer real rulings than D0, only in the named residual class"] = (
        tally["H"]["D1"]["false_refused"] < tally["H"]["D0"]["false_refused"]
        and all(e == 0 for c, (e, _t) in d1h.items() if c in POS and c not in RESIDUAL_CLASSES))
    inv["I4 the committed ledger's ruled index is identical under D0 and D1"] = all(
        ledger[k] == v for k, v in RATIFIED_DELTA.items())
    prereg = (FOLDER / "preregistration.md").read_bytes().replace(b"\r\n", b"\n")
    return {"gate": "mc_cl406_adopt_negation", "seeds": list(seeds), "worlds_per_class_per_seed": worlds,
            "plant_open": plant_open, "plant_head": plant_head, "R24": R24,
            "preregistration_sha1": hashlib.sha1(prereg).hexdigest(), "invariants": inv, "synth": tally,
            "lost_D0_authorisations": lost[:20], "lost_count": len(lost), "ledger": ledger,
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--plant-open", action="store_true")
    ap.add_argument("--plant-head", action="store_true")
    ap.add_argument("--tuning", action="store_true", help="tuning sets T and NT only; asserts nothing")
    a = ap.parse_args(argv)
    prereg = (FOLDER / "preregistration.md").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha1(prereg).hexdigest() != PREREG_SHA1:
        print("REFUSED: the pre-registration does not match its declared SHA-1", file=sys.stderr)
        return 2
    seeds = list(FIXED_SEEDS) + (a.seed or [])
    if a.tuning:
        print(json.dumps(run(seeds, a.worlds, plant_open=a.plant_open, plant_head=a.plant_head, tuning_only=True),
                         indent=1, default=str, ensure_ascii=False))
        return 0
    res = run(seeds, a.worlds, plant_open=a.plant_open, plant_head=a.plant_head)
    # I5: the same run twice must say the same thing
    again = run(seeds, a.worlds, plant_open=a.plant_open, plant_head=a.plant_head)
    same = json.dumps(res, sort_keys=True, default=str) == json.dumps(again, sort_keys=True, default=str)
    res["invariants"]["I5 two runs are identical"] = same
    res["verdict"] = (("GREEN" if all(res["invariants"].values()) else "RED")
                      + f" ({sum(res['invariants'].values())} of {len(res['invariants'])} invariants)")
    text = json.dumps(res, indent=1, default=str, ensure_ascii=False)
    print(text)
    if a.record and not (a.plant_open or a.plant_head):
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
