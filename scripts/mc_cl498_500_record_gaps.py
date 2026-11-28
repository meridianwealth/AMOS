"""MC gate for CL-498, CL-499 and CL-500: does the sitting SEE the three record shapes it was blind to?

THE GAPS (R3), found by CL-460's blind label set LS2 (research/R-CL460-gate-label-drift.md section 4):
  CL-498  a RULINGS sentence says a row's question STANDS as ruled (no fresh quote of his), and its stale
          `**YES**` cell is asked again: an R2 re-ask nobody lists (CL-62, addendum 768)
  CL-499  the intake door tells a writer to phrase a conditional ruling without the word yes, and the reader
          watched a `no` cell's conditional only when its clause carried yes: the watch was empty by
          construction (CL-423)
  CL-500  a RULINGS line rules a row while deferring part of the decision back to him, the writer records it
          RULED whole, and the deferred ruling is on no list (CL-246, addendum 1006)
research/R-CL498-500-ruling-record-gaps.md is the reasoning.

TWO LEGS, on the SHIPPED readers (`alerts/rulings.py` `ruling_cell`, `conditional_watch`, `record_gaps`;
`governance/ruling_record.py` `standing_rulings`, `deferred_rulings`, `is_partial`) and, on the same path,
on each plant:
  L1 GENERATED  a seeded grammar: `no` cells with a ruling under a condition, negated ("no ruling is needed
                if", "not a ruling"), or plain; `**YES**` cells carrying a RULED note citing an addendum whose
                RULINGS sentence is whole, defers to him, or names another addendum; bare `**YES**` cells
                whose ledger sentence says the question stands ruled, negates that, or is absent. CIRCULAR on
                its own: grammar and readers share an author.
  L2 REAL       the fault log PINNED at vault a4c5979 (LS2's commit) and the ledger cut at addendum 1031,
                against the MEANING the blind labeller recorded there, never against these readers' output:
                CL-62 stands ruled (asked wrongly), CL-246 defers its bars to him (retired wrongly),
                CL-423 is a conditional ruling (unwatched). Every other OPEN row must list nothing.

THE PLANTS, each MUST read RED: the CL-499 rule removed; its negation guard removed; the deferral lexicon
removed; the standing lexicon removed; negation ignored in the ledger reader; the cited-addendum check
dropped (a RULED cell from another addendum listed as deferred).

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on.

    py -3.14 scripts/mc_cl498_500_record_gaps.py --run-on 2026-11-03 [--n 2000]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import ruling_record as RR  # noqa: E402

R24 = {
    "red": ["the CL-499 rule removed: a ruling under a condition in a `no` cell reads NOT_OWED (L1, L2: CL-423)",
            "the negation guard removed: 'no ruling is needed if ...' is watched (L1)",
            "the deferral lexicon removed: a ruling deferring the bars to him is not listed (L1, L2: CL-246)",
            "the standing lexicon removed: a question that stands ruled is not listed (L1, L2: CL-62)",
            "negation ignored in the ledger reader: 'is not already ruled' lists the row (L1)",
            "the cited-addendum check dropped: a RULED cell from another addendum is listed as deferred (L1)"],
    "green": ["ruling_cell, conditional_watch, record_gaps, standing_rulings and deferred_rulings as shipped"],
    "same_path": ("both legs score conditional_watch and record_gaps on a vault file and a ledger file; a plant "
                  "replaces exactly one shipped name and nothing else"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT = REPO / "artifacts" / "mc_cl498_500_record_gaps.json"
HEADER = ("| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | "
          "Needs a ruling | Register row | Status |\n|---|---|---|---|---|---|---|---|---|---|\n")
PIN_VAULT = "a4c59794d183389cdc2088d899b330e9d2731369"
PIN_LEDGER_MAX = 1031
#: the blind labeller's MEANING at PIN_VAULT (research/R-CL460-gate-label-drift.md section 4), never these
#: readers' output: which OPEN rows each list must hold, and every other OPEN row must be in none
REAL_STANDING = {"CL-62"}
REAL_DEFERRED = {"CL-246"}
REAL_WATCHED = {"CL-423"}

CONDS = ["the fix is a different budget", "the repair moves a verdict", "a stored metric is made a gate",
         "someone proposes it"]


def gen(rng: random.Random, i: int) -> tuple:
    """(row line, ledger block or "", truth: {watch, standing, deferred})."""
    cid = f"CL-{i}"
    kind = rng.choice(["cond", "cond2", "neg", "neg2", "plain", "defer", "whole", "other_add",
                       "stand", "stand_neg", "bare"])
    add = 2000 + i
    t = {"watch": False, "standing": False, "deferred": False}
    block = ""
    if kind == "cond":
        needs, t["watch"] = f"no — the build is engineering's; a ruling only if {rng.choice(CONDS)}", True
    elif kind == "cond2":
        needs, t["watch"] = f"no — recording only; if {rng.choice(CONDS)}, that is a ruling", True
    elif kind == "neg":
        needs = f"no — no ruling is needed if {rng.choice(CONDS)}"
    elif kind == "neg2":
        needs = rng.choice(["no — running a built loop is operations, not a ruling",
                            # the guard's own case: a ruling named, a condition, and the clause negates it
                            f"no — this is not a ruling, even if {rng.choice(CONDS)}"])
    elif kind == "plain":
        needs = "no — the reader is right and the label is stale"
    elif kind in ("defer", "whole", "other_add"):
        cited = add + 1 if kind == "other_add" else add
        needs = (f"**YES** — the bar *Dated note 2026-10-30 (Hussain, via amos-assistant):* RULED (ledger addendum "
                 f"{cited}): \"yes\".")
        tail = rng.choice(["the fake and catch bars set by him after reading it",
                           "the value is his to set once the run lands"]) if kind != "whole" else \
            "taking your recommendation on all"
        block = f"RULINGS: {cid} RULED by Hussain, *\"yes\"* (measure first; {tail}); none self-resolved."
        t["deferred"] = kind == "defer"
    else:
        needs = "**YES** — which clock closes a bar"
        if kind == "stand":
            block = f"RULINGS: none asked. {cid}'s clock question stands as ruled on 2026-08-14."
            t["standing"] = True
        elif kind == "stand_neg":
            block = f"RULINGS: none asked. {cid}'s clock question is not already ruled."
    line = f"| **{cid}** | fault | `x.py` | today | measured 2026-11-03 | why | eng | {needs} | — | OPEN |\n"
    return line, (add, block) if block else None, t


def fixture_write(path: Path, text: str) -> None:
    """A fixture file under the run's temporary directory, never a record: through the census's own writer
    (`write_record` writes a path outside the artifacts folder as text), as `mc_cl307_ruling_record` does."""
    from adaptive_apex.governance import gate_report
    gate_report.write_record(text, path)


def write_world(d: Path, lines, blocks) -> tuple:
    v = d / "vault" / "05-build"
    v.mkdir(parents=True, exist_ok=True)
    fixture_write(v / "open-items.md", HEADER + "".join(lines))
    r = d / "repo"
    r.mkdir(parents=True, exist_ok=True)
    fixture_write(r / "MILESTONE_LEDGER.md", "".join(f"## Addendum {n} — x\n\nbody\n\n{b}\n\n" for n, b in blocks))
    return str(d / "vault"), str(r)


def score(vault: str, repo: str, truth: dict) -> dict:
    watched = {r["id"] for r in RL.conditional_watch(vault)}
    gaps = RL.record_gaps(repo, vault)
    standing = {g["id"] for g in gaps if g["kind"] == RL.STANDING_RULED}
    deferred = {g["id"] for g in gaps if g["kind"] == RL.DEFERRED_RECORDED_WHOLE}
    bad = {"watch_missed": sorted(k for k, t in truth.items() if t["watch"] and k not in watched),
           "watch_extra": sorted(k for k, t in truth.items() if not t["watch"] and k in watched),
           "standing_missed": sorted(k for k, t in truth.items() if t["standing"] and k not in standing),
           "standing_extra": sorted(k for k, t in truth.items() if not t["standing"] and k in standing),
           "deferred_missed": sorted(k for k, t in truth.items() if t["deferred"] and k not in deferred),
           "deferred_extra": sorted(k for k, t in truth.items() if not t["deferred"] and k in deferred)}
    return {"n": len(truth), **{k: len(v) for k, v in bad.items()},
            "examples": [x for v in bad.values() for x in v][:6]}


def l1(seed: int, n: int, tmp: Path) -> dict:
    rng = random.Random(seed)
    lines, blocks, truth = [], [], {}
    for i in range(1000, 1000 + n):
        line, block, t = gen(rng, i)
        lines.append(line)
        truth[f"CL-{i}"] = t
        if block:
            blocks.append(block)
    return score(*write_world(tmp / f"l1_{seed}", lines, blocks), truth)


def l2(vault_root: str, tmp: Path) -> dict:
    r = subprocess.run(["git", "-C", vault_root, "show", f"{PIN_VAULT}:05-build/open-items.md"],
                       capture_output=True, env=git_env.scrubbed())
    if r.returncode != 0:
        return {"unmeasured": r.stderr.decode("utf-8", "replace").strip()[:160]}
    lines = [ln for ln in r.stdout.decode("utf-8").splitlines(keepends=True) if ln.startswith("| **CL-")]
    led = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
    blocks = [(int(m.group(1)), m.group(0)) for m in RR._ADDENDUM.finditer(led) if int(m.group(1)) <= PIN_LEDGER_MAX]
    d = tmp / "l2"
    v = d / "vault" / "05-build"
    v.mkdir(parents=True, exist_ok=True)
    fixture_write(v / "open-items.md", HEADER + "".join(lines))
    rp = d / "repo"
    rp.mkdir(parents=True, exist_ok=True)
    fixture_write(rp / "MILESTONE_LEDGER.md", "".join(b for _, b in blocks))
    truth = {}
    for row in RL.routing(str(d / "vault")):
        if row["open"]:
            k = row["id"]
            truth[k] = {"watch": k in REAL_WATCHED, "standing": k in REAL_STANDING, "deferred": k in REAL_DEFERRED}
    return score(str(d / "vault"), str(rp), truth)


_NEVER = re.compile(r"(?!x)x")
_SHIPPED_GAPS = RL.record_gaps


def _gaps_without_cite_check(repo, vault=None):
    """`record_gaps` with the cited-addendum check dropped: every RULED cell a deferral names is listed."""
    out = [g for g in _SHIPPED_GAPS(repo, vault) if g["kind"] != RL.DEFERRED_RECORDED_WHOLE]
    led = open(Path(repo) / "MILESTONE_LEDGER.md", encoding="utf-8").read()
    deferred = RR.deferred_rulings(led)
    for r in RL.routing(vault):
        if r["open"] and r["class"] == RL.RULED and r["id"] in deferred:
            out.append({"id": r["id"], "kind": RL.DEFERRED_RECORDED_WHOLE, "cell": r["class"],
                        "addendum": deferred[r["id"]][0], "sentence": ""})
    return out


PLANTS = {
    "cl499_rule_removed":    (RL, {"_RULING_MENTION": _NEVER}),
    "negation_guard_removed": (RL, {"_RULING_NEGATED": _NEVER}),
    "deferral_removed":      (RR, {"_DEFERRED": _NEVER}),
    "standing_removed":      (RR, {"_STANDING": _NEVER}),
    "ledger_negation_ignored": (RR, {"verb_negated": lambda text, start: False}),
    "cite_check_dropped":    (RL, {"record_gaps": _gaps_without_cite_check}),
}


class _With:
    def __init__(self, mod, patch):
        self.mod, self.patch, self.saved = mod, patch, {}

    def __enter__(self):
        for k, v in self.patch.items():
            self.saved[k] = getattr(self.mod, k)
            setattr(self.mod, k, v)

    def __exit__(self, *a):
        for k, v in self.saved.items():
            setattr(self.mod, k, v)


def _bad(r: dict) -> bool:
    return "unmeasured" in r or any(r[k] for k in r if k.endswith(("_missed", "_extra")))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--vault", default=RL.DEFAULT_VAULT)
    ap.add_argument("--artifact", default=str(OUT))
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [_dt.date.fromisoformat(a.run_on).toordinal()]
    tmp = Path(tempfile.mkdtemp(prefix="mc_cl498_"))
    out = {"run_on": a.run_on, "seeds": seeds, "n_per_seed": a.n, "green": {}, "plants": {}}
    out["green"]["L1"] = {str(s): l1(s, a.n, tmp / "green") for s in seeds}
    out["green"]["L2"] = l2(a.vault, tmp / "green")
    green_ok = not any(_bad(r) for r in out["green"]["L1"].values()) and not _bad(out["green"]["L2"])
    ran = 0
    for name, (mod, patch) in PLANTS.items():
        with _With(mod, patch):
            r1 = {str(s): l1(s, a.n, tmp / name) for s in seeds}
            r2 = l2(a.vault, tmp / name)
        out["plants"][name] = {"result": "RED" if any(_bad(r) for r in r1.values()) or _bad(r2) else "GREEN",
                               "L1": r1, "L2": r2}
        ran += 1
    reds = sum(1 for p in out["plants"].values() if p["result"] == "RED")
    unmeasured = "unmeasured" in out["green"]["L2"]
    out["verdict"] = ("UNMEASURED" if unmeasured else "GREEN" if green_ok and reds == ran else "RED") + \
        f" — {reds} of {ran} plants RED; shipped readers " + ("clean on both legs" if green_ok else "MISROUTE")
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(out, indent=1, sort_keys=True), Path(a.artifact).resolve())
    print(f"L2 real (pinned at {PIN_VAULT[:7]}, ledger to {PIN_LEDGER_MAX}), shipped: {out['green']['L2']}")
    for s, r in out["green"]["L1"].items():
        print(f"L1 seed {s}, shipped: {r}")
    for name, p in out["plants"].items():
        print(f"PLANT {name:24s} -> {p['result']:5s} L1[{seeds[0]}] {p['L1'][str(seeds[0])]['examples']} | "
              f"L2 {p['L2'].get('examples', p['L2'])}")
    print(out["verdict"])
    return 0 if out["verdict"].startswith("GREEN") else 2 if unmeasured else 1


if __name__ == "__main__":
    sys.exit(main())
