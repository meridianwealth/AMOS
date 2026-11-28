"""CL-105 (F35-SITTING-RULING-ROUTE) gate: the route addendum 718 rules for self-resolved provisionals.

    py -3.14 scripts/mc_cl105_presentation_route.py --run-on YYYY-MM-DD [--n 300] [--out PATH]

WHAT IS SIMULATED. Seeded ledgers of 3-8 addenda (numbered from 600), each block one of the forms the live
ledger uses (research/R-CL105-presentation-route.md sections 7 and 11): a provisional that NAMES its break test
in one of five evidence forms; one that only CLAIMS "break-tested"; 663's "PROVISIONAL until his confirm"
form, which the old reader never asked; a provisional in 612's legacy "Raised for
Hussain" form, tested or not; a provisional after an unrelated "not" (1090's form); a line that only says no
provisional was made (910, 946, 1127, 1167, 1172 forms); an OWED raise; a blanket ratification in 1096's
("through addendum K") or 722's ("from A to K") form. The planted TRUTH is computed from the generator's own
labels, never from the code under test.

CHECKS, per world: (a) the enumeration is exactly the provisionals made; (b) a provisional at or before a
later blanket act's bound is settled, and no other; (c) each standing is the truth's; (d) the phone queue
never asks an IN_FORCE or settled provisional, never NEWLY asks one the old reader did not (CL-196's pin),
still asks an unsettled UNTESTED one in the legacy form, and always asks an OWED raise; (e) the presentation
list is exactly the unsettled provisionals; (f) I52, fed the list, finds none invisible and names exactly the
unsettled UNTESTED ones.

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on, never the wall clock.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import json
import random
import re
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402
from adaptive_apex.health import governance_interval as GI  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["the negation ignored: any making word reads as a provisional (a)",
            "a bare 'break-tested' claim admitted as a named break test (c, d)",
            "an IN_FORCE provisional dropped from the presentation list, so in no reader (e, f)",
            "a blanket ratification (722, 1096) not read, so ratified provisionals still wait (b, e)",
            "a provisional the old reader did not ask is NEWLY asked on the phone (d)",
            "the standing ignored by the queue, so an IN_FORCE provisional is still asked (c, d)"],
    "green": ["made_provisional, standing, blanket_bounds, ledger_provisionals and assess in "
              "adaptive_apex/health/governance_interval.py; _ledger_items, queue, provisionals and "
              "presentation_list in adaptive_apex/alerts/rulings.py, as shipped"],
    "same_path": ("one scorer over the shipped functions; a plant replaces exactly one module attribute for the "
                  "duration of its run and nothing else"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT_DIR = REPO / "artifacts" / "cl105_presentation_route"

EVIDENCE = ["\n\n**Break test** — `scripts/mc_w{k}_x.py`, GREEN, 4 of 4 plants RED.",
            "\n\n**Break-tested, and two breaks fixed before adopting.** (1) On the real store ...",
            "\n\nBreak test: 0 of 1,279 decision fields moved.",
            "\n\nIt is break-tested ({k}00 worlds; transitional cost measured at two rows).",
            "\n\nThe break test dropped a refusal as a duplicate of an existing module."]
NEGATED = ["none. Nothing was self-resolved: the rule rests on addendum 718.",
           "none — no ruling was needed or self-resolved; the rule was pre-registered.",
           "none asked. No provisional was self-resolved.",
           "none given in this act. CL-9 BUILT as ruled; no self-resolved ruling.",
           "the grader is raised to Hussain with options. No provisional was self-resolved."]


def _block(n, kind, rng, k):
    """(RULINGS text, extra body, truth) for one addendum of the given kind."""
    ev = rng.choice(EVIDENCE).format(k=k)
    if kind == "tested":
        return f"R-W{k}-1 self-resolved under Hussain's delegation, IN FORCE, AWAITING PRESENTATION.", ev, \
            {"prov": True, "standing": GI.IN_FORCE, "legacy": False}
    if kind == "bare":
        return f"R-W{k}-1 self-resolved under Hussain's delegation, break-tested, sent to amos-assistant.", "", \
            {"prov": True, "standing": GI.UNTESTED, "legacy": False}
    if kind in ("legacy_tested", "legacy_bare"):
        line = f"Raised for Hussain — (a) `R-W{k}-1` on CL-9 is SELF-RESOLVED PROVISIONALLY, awaiting his confirm."
        tested = kind == "legacy_tested"
        return line, ev if tested else "", {"prov": True, "standing": GI.IN_FORCE if tested else GI.UNTESTED,
                                           "legacy": True}
    if kind == "cue_bare":           # 663's form: a confirm cue the raise parser sees, no "raised"
        return ("none asked and none owed to Hussain by this act. Three decisions SELF-RESOLVED under the "
                "delegation, PROVISIONAL until his confirm."), "", \
            {"prov": True, "standing": GI.UNTESTED, "legacy": False}
    if kind == "not_near":
        tested = rng.random() < 0.5
        return (f"R-W{k}-1 (weekdays only, not holidays) and R-W{k}-2 (daily bars only) self-resolved, sent to "
                f"amos-assistant.", ev if tested else "",
                {"prov": True, "standing": GI.IN_FORCE if tested else GI.UNTESTED, "legacy": False})
    if kind == "negated":
        return rng.choice(NEGATED), "", {"prov": False}
    if kind == "owed":
        return f"one RAISED for Hussain: whether the venue cap W{k} moves to 2%.", "", {"prov": False, "owed": True}
    raise ValueError(kind)


KINDS = ["tested", "tested", "bare", "cue_bare", "legacy_tested", "legacy_bare", "not_near", "negated", "owed"]


def world(rng: random.Random):
    """A ledger text and its truth: {n: label} plus the blanket bound in force at each provisional."""
    count = rng.randint(3, 8)
    ns = sorted(rng.sample(range(600, 700), count))
    blanket_at = rng.choice([None, None] + ns[1:])         # sometimes no blanket act at all
    parts, truth, bounds = [], {}, []
    for i, n in enumerate(ns):
        if n == blanket_at:
            k = rng.choice([m for m in ns if m < n])
            if rng.random() < 0.5:
                head, line = "x", (f"every self-resolved provisional on the ledger through addendum {k} RATIFIED by "
                                   f"Hussain as built; none self-resolved.")
            else:
                head = (f"EVERY self-resolved provisional ruling on record RATIFIED by Hussain in one act: the "
                        f"self-resolved rulings of {i} addenda from 600 to {k}")
                line = "one ruled by Hussain (every self-resolved provisional on record ratified); none self-resolved."
            parts.append(f"## Addendum {n} — {head} (2026-11-0{1 + i % 9})\n\nbody\n\nRULINGS: {line}\n\n")
            truth[n] = {"prov": False, "blanket": k}
            bounds.append((n, k))
            continue
        line, extra, t = _block(n, rng.choice(KINDS), rng, n)
        parts.append(f"## Addendum {n} — y (2026-11-0{1 + i % 9})\n\nbody\n\nRULINGS: {line}{extra}\n\n")
        truth[n] = t
    for n, t in truth.items():
        if t.get("prov"):
            t["settled"] = any(n <= k < act for act, k in bounds)
    return "".join(parts), truth


HEADER = ("# register\n\n| Seq | id | What | Owner | Tier | Workstream | Milestone | Blocked on | Done when | Status |\n"
          "|---|---|---|---|---|---|---|---|---|---|\n| G01 | CP-ONE | a build | engineering | 2 | cost | M14 | — | "
          "tests pass | OPEN |\n\n"
          "| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | "
          "Needs a ruling | Register row | Status |\n|---|---|---|---|---|---|---|---|---|---|\n")


def _estate(tmp: Path, i: int, ledger: str):
    repo, vault = tmp / f"r{i}", tmp / f"v{i}"
    (repo / "data" / "health").mkdir(parents=True, exist_ok=True)
    (repo / "MILESTONE_LEDGER.md").write_text(ledger, encoding="utf-8")
    for f in ("work_orders.jsonl", "closure_chain.jsonl"):
        (repo / "data" / "health" / f).write_text("", encoding="utf-8")
    (vault / "05-build").mkdir(parents=True, exist_ok=True)
    (vault / "05-build" / "open-items.md").write_text(HEADER, encoding="utf-8")
    (vault / "05-build" / "health-checker-closure-build-order.md").write_text("# build order\n", encoding="utf-8")
    return str(repo), str(vault)


def score(worlds, tmp: Path, run_on: str):
    """Per check, the number of worlds it fails in."""
    fails = {c: 0 for c in "abcdef"}
    for i, (ledger, truth) in enumerate(worlds):
        repo, vault = _estate(tmp, i, ledger)
        made = {f"ADD-{n}" for n, t in truth.items() if t.get("prov")}
        unsettled = {f"ADD-{n}" for n, t in truth.items() if t.get("prov") and not t["settled"]}
        rows = {r["id"]: r for r in RL.provisionals(repo, vault, run_on=run_on)}
        if set(rows) != made:
            fails["a"] += 1
        if any(rows[p]["settled"] != truth[int(p[4:])]["settled"] for p in made & set(rows)):
            fails["b"] += 1
        if any(rows[p]["standing"] != truth[int(p[4:])]["standing"] for p in made & set(rows)):
            fails["c"] += 1
        asked = {it.id.split(".")[0] for it in RL.queue(repo, vault, exclude_ticketed=False)}
        bad_d = False
        for n, t in truth.items():
            aid = f"ADD-{n}"
            if t.get("owed") and aid not in asked:
                bad_d = True
            if t.get("prov"):
                should = t["legacy"] and not t["settled"] and t["standing"] == GI.UNTESTED
                if (aid in asked) != should:
                    bad_d = True
        fails["d"] += bad_d
        listed = {p["id"] for p in RL.presentation_list(repo, vault, run_on=run_on)}
        if listed != unsettled:
            fails["e"] += 1
        a = GI.assess(run_on, build_order_text="", ledger_text=ledger, queue_items=[], tickets=[],
                      presented=listed)
        want_un = {p for p in unsettled if truth[int(p[4:])]["standing"] == GI.UNTESTED}
        if a["invisible"] or {r["id"] for r in a["untested"]} != want_un:
            fails["f"] += 1
    return fails


def _swap(mod, name, value):
    @contextlib.contextmanager
    def cm():
        old = getattr(mod, name)
        setattr(mod, name, value)
        try:
            yield
        finally:
            setattr(mod, name, old)
    return cm()


def _drop_in_force(repo=".", vault=None, *, run_on):
    return [p for p in _SHIPPED_LIST(repo, vault, run_on=run_on) if p["standing"] != GI.IN_FORCE]


_SHIPPED_LIST = RL.presentation_list
_SHIPPED_ITEMS = RL._ledger_items


def _ask_every_untested(repo, vault=None):
    """The design this build's first form shipped and the break test refused (note section 12): every unsettled
    UNTESTED provisional asked on the phone from the enumeration, whether or not the old reader asked it."""
    out = _SHIPPED_ITEMS(repo, vault)
    have = {it.id.split(".")[0] for it in out}
    for r in RL.provisionals(repo, vault, run_on="2026-11-18"):
        if r["source"] == "ledger" and not r["settled"] and r["standing"] == GI.UNTESTED and r["id"] not in have:
            out.append(RL.Item(id=r["id"], source="ledger", title=r["id"], waits_on=r["text"], proposed="",
                               frees=0, tier=5, age_key=0, one_way=False))
    return out
PLANTS = {
    "negation_ignored": lambda: _swap(GI, "made_provisional", lambda line: bool(GI._MADE.search(line))),
    "bare_claim_admitted": lambda: _swap(GI, "_BREAK_TEST", re.compile(r"break[- ]test", re.I)),
    "in_force_dropped": lambda: _swap(RL, "presentation_list", _drop_in_force),
    "blanket_unread": lambda: _swap(GI, "blanket_bounds", lambda text: []),
    "newly_asked": lambda: _swap(RL, "_ledger_items", _ask_every_untested),
    "standing_ignored": lambda: _swap(GI, "standing", lambda block: GI.UNTESTED),
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--out", default=None, help="write here instead of the dated record (a trial run)")
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [_dt.date.fromisoformat(a.run_on).toordinal()]
    worlds = []
    for s in seeds:
        rng = random.Random(s)
        worlds += [world(rng) for _ in range(a.n)]
    out = {"run_on": a.run_on, "seeds": seeds, "n_per_seed": a.n, "worlds": len(worlds), "r24": R24}
    with tempfile.TemporaryDirectory() as tmp:
        green = score(worlds, Path(tmp) / "green", a.run_on)
        out["green"] = green
        out["plants"] = {}
        for name, plant in PLANTS.items():
            with plant():
                r = score(worlds, Path(tmp) / name, a.run_on)
            out["plants"][name] = {"result": "RED" if any(r.values()) else "GREEN", "fails": r}
    reds = sum(1 for p in out["plants"].values() if p["result"] == "RED")
    ran = len(out["plants"])
    out["verdict"] = ("GREEN" if not any(green.values()) and reds == ran else "RED") + \
        f" — {reds} of {ran} plants RED; shipped fails {green} over {len(worlds)} worlds"
    write_record(json.dumps(out, indent=1, sort_keys=True), a.out or OUT_DIR / f"mc_cl105_{a.run_on}.json")
    print(out["verdict"])
    for name, p in out["plants"].items():
        print(f"  plant {name}: {p['result']}  {p['fails']}")
    return 0 if out["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    raise SystemExit(main())
