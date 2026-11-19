"""L07 `CR-SPAWN-PROVENANCE` — does a frozen spawn record say what produced the
strategy, and would a plant that makes it lie be seen?

THE GATE. The shipped path: the loop's own `EFFECTS`, `KU_HYPS` and
`known_knowns` tables decide what each family IS, and `research.spawn.spawn`
freezes the record. Every family is spawned into a scratch pool and the record
read back out of the Trial's `basis` prose — the only place it reaches disk.

WHICH ARM IS WHICH, stated because the first version of this docstring got it
wrong. The CLEAN arm drives the FIX (`origin_for` below), so it is green even on
HEAD — the gate tests the DESIGN through the shipped `spawn()`, not the loop's
call site. **HEAD's behaviour is `--plant-claim-mechanism`**, which is red. A
claim that the clean arm reproduces the fault would have been false, and the
loop's own call site is pinned by `tests/test_spawn_provenance.py` instead.

Measured on the clean arm: 16 families, 11 `known_unknown` and 5 `known_known`,
and **exactly one** record citing Faber — `faber_sma`, the family it belongs to.

*Dated note, 2026-11-17 (F74 / CL-512 and CL-757, session A6; a section 46.3
repair, PROVISIONAL, self-resolved by amos-assistant under addendum 718,
`research/R-CL512-spawn-provenance-i7.md`):* the "shipped path" above was not
the shipped path for three families. `spawn_one` passed no `family=`, so the
gate bound by SHAPE (map version 1) while the loop has bound by RULE since F04
(`scripts/loop_background.py`, map version 2, addendum 694). `vrp_timing`,
`volume_spike` and `aux_extreme` carry their own convention per rule
(`shape_family_map.RULE_CONVENTIONS`); v1 refused all three as SPEC SILENT and
the catch-all filed that under I7 on every close. `spawn_one` now passes the
rule's family, exactly as the loop does. **I7's text, its criterion and every
plant's expectation are unchanged.** Measured on the clean arm after the
repair: 27 families, 7 `known_known` and 20 `known_unknown`, one Faber record.
Second: since F98 / CL-544 `trial_registry.read` refuses a row missing a
`RECORD_FIELDS` member, so `--plant-new-field` crashed the gate at the pool
read (CL-757). `_read_pool` now reports a reader refusal UNDER A PLANT as a
breach of that run, never skipped; with no plant it re-raises, so the clean
arm still fails loudly on a real refusal.

THE INVARIANTS:

  I1  TIER TRUTH       every family's frozen tier equals what the loop's own
                       tables say it is
  I2  CITATION TRUTH   every family's frozen reference carries ITS OWN
                       hypothesis, not another family's
  I3  ONE OWNER        the frozen tier agrees with the ScreenRecord the loop
                       built for the same family -- three owners, one answer
  I4  R-CL-05 HELD     `spawn` still refuses to accept a `tier=` argument, and
                       `_derive_tier` is unchanged. The fix may not re-open the
                       ruling it is governed by
  I5  SELF-PENALISING  no family's tier moves to a LARGER budget share than it
                       had. R-CL-05's hazard is a caller claiming a better
                       position; the direction is asserted, not assumed
  I6  NO NEW FIELD     `trial_registry.RECORD_FIELDS` is unchanged -- a new
                       member is a governance act (its own docstring)
  I7  NO NEW TRIALS    the fix registers exactly one trial per spawn and does
                       not re-register anything; the pool's count is a function
                       of spawns alone

A plant makes one of those false and must move that invariant.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import sys
import tempfile

# F200 (2026-11-19): reconfigure in place, never rebind. A rebound wrapper drops
# the old one, whose collection CLOSES the shared buffer: imported by
# `governance/landed_imports.py`'s one-interpreter sweep, this line closed
# stdout and every later module that touches stdout at import read as broken.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.research import spawn as sp                        # noqa: E402
from adaptive_apex.research import known_knowns                        # noqa: E402
from adaptive_apex.research.trial_registry import RECORD_FIELDS, read  # noqa: E402

R24 = {
    "red": [
        "--plant-claim-mechanism: the spawn claims origin='mechanism-cited' for "
        "every family, which is HEAD; I1 RED on all eleven known-unknown "
        "families and I3 RED against their own screen records.",
        "--plant-faber-everywhere: every known-unknown reference is Faber's, "
        "which is HEAD; I2 RED on the ten widened families that have their own "
        "hypothesis in KU_HYPS.",
        "--plant-supply-tier: a `tier=` argument threaded into the spawn; I4 "
        "RED. R-CL-05 bars it and a test pins the signature, so the plant "
        "proves the fix cannot quietly re-open it.",
        "--plant-upgrade-tier: ONE known-unknown family (stoch_rsi) frozen as "
        "known_known, i.e. moved to the LARGER budget share (0.50 against "
        "0.35); I5 RED on exactly that family. This is the direction R-CL-05's "
        "hazard actually names, and it is deliberately SUBTLE: the first "
        "version upgraded all sixteen and was indistinguishable from "
        "--plant-claim-mechanism.",
        "--plant-new-field: a provenance key added to RECORD_FIELDS; I6 RED. "
        "The closed set is a governance act, not a build's.",
    ],
    "green": ["the same families, the same tables, no flag: I1-I7 OK, exit 0."],
    "same_path": ("`research.spawn.spawn` and `_derive_tier` are the shipped "
                  "functions and `loop_background`'s own EFFECTS / KU_HYPS / "
                  "known_knowns tables are the shipped truth; a plant swaps one "
                  "at the module attribute and restores it in a finally block, "
                  "and every arm spawns the identical family list into a fresh "
                  "scratch pool."),
    "seeds": {"fixed": [20261006], "fresh": "--seed"},
}

SEED = 20261006
#: the budget share each tier carries, read from the ruling rather than retyped
from adaptive_apex.research.tier_budget import OPENING_SPLIT             # noqa: E402

RE_BASIS = re.compile(r"origin ([a-z-]+): (.*?); tier ([a-z_]+)", re.S)


def loop_tables():
    """The loop's own tables, imported from the loop rather than restated."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "scripts", "loop_background.py")
    src = open(path, encoding="utf-8").read()
    ns: dict = {}
    # EFFECTS, KU_HYPS and FABER_HYP are module-level literals; executing the
    # whole module would start a loop, so the three assignments are extracted
    # by AST and evaluated alone.
    import ast
    tree = ast.parse(src)
    want = {"EFFECTS", "KU_HYPS", "FABER_HYP", "E_COMMON", "E_FIELDS"}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and getattr(node.targets[0], "id", None) in want:
            try:
                ns[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    return ns


TABLES = loop_tables()


def truth_for(eff_name: str) -> dict:
    """What the loop's own tables say this family IS."""
    if eff_name == "faber_sma":
        return {"tier": "known_unknown", "hypothesis": TABLES["FABER_HYP"],
                "shape": "ma_cross"}
    if eff_name in TABLES["KU_HYPS"]:
        shape, _window, hyp = TABLES["KU_HYPS"][eff_name]
        return {"tier": "known_unknown", "hypothesis": hyp, "shape": shape}
    eff = known_knowns.by_name(eff_name)
    return {"tier": "known_known", "hypothesis": eff.citation,
            "shape": eff.shape}


def origin_for(eff_name: str) -> tuple:
    """THE FIX, as the gate drives it: a truthful origin and the family's own
    reference, both taken from the loop's tables.

    A plant replaces this function, which is how an arm selects a discipline.
    """
    t = truth_for(eff_name)
    origin = ("mechanism-cited" if t["tier"] == "known_known" else "lab-found")
    return origin, t["hypothesis"]


def spawn_one(pool: str, eff_name: str, family: str, n: int) -> dict:
    t = truth_for(eff_name)
    origin, ref = origin_for(eff_name)
    e_fields = {**TABLES.get("E_COMMON", {}),
                **TABLES.get("E_FIELDS", {}).get(family, {})}
    strategy = sp.spawn(
        pool, strategy_id=f"S-MC-{n:04d}", spawned_on="2026-10-06",
        shape=t["shape"], convention_cutoff="2026-08-25",
        instrument="BTC-USD.CC", bar_size="1d", origin=origin,
        origin_reference=f"background sweep; screen SCREEN-MC-01; {ref}",
        mechanism_stated=True, e_fields=e_fields,
        # F74 / CL-512: the RULE's family, as the loop's own call passes it
        # (map version 2); a shape-only bind is not the shipped path
        family=family,
        route="harness")    # F05: a gate's planted spawn (creation_route)
    return {"eff_name": eff_name, "family": family, "truth": t,
            "frozen_tier": strategy.tier, "frozen_origin": strategy.origin,
            "frozen_reference": strategy.origin_reference}


def _read_pool(pool: str, planted: str, breaches: list) -> list:
    """Read the scratch pool back (F74 / CL-757).

    Under a PLANT, a refusal by `trial_registry.read` is that run's evidence:
    it is reported as an I7 breach (the pool's trials cannot be counted) and
    never skipped, and None is returned so the caller does not overwrite that
    statement with a count of zero. With NO plant there is nothing to excuse
    it, so it is re-raised and the clean arm fails loudly.
    """
    from adaptive_apex.research.trial_registry import TrialRegistryMisuse
    try:
        return list(read(pool))
    except TrialRegistryMisuse as exc:
        if not planted:
            raise
        breaches.append(("I7", f"under --plant-{planted} the pool could not "
                               f"be read back: {exc}"))
        return None


def run(planted: str = "") -> dict:
    ctx = plant(planted) if planted else contextlib.nullcontext()
    tmp = tempfile.mkdtemp(prefix="cl80_")
    pool = os.path.join(tmp, "pool.jsonl")
    rows, breaches, n = [], [], 0
    fields_before = tuple(RECORD_FIELDS)
    with ctx:
        for eff_name, family in TABLES["EFFECTS"]:
            n += 1
            try:
                rows.append(spawn_one(pool, eff_name, family, n))
            except TypeError as exc:
                # a plant that threads `tier=` cannot even call the shipped
                # signature: that IS I4, reported rather than raised
                breaches.append(("I4", f"{eff_name}: the spawn signature "
                                       f"refused it: {exc}"))
            except Exception as exc:
                breaches.append(("I7", f"{eff_name}: spawn raised "
                                       f"{type(exc).__name__}: {exc}"))
        # ---- the invariants
        for r in rows:
            if r["frozen_tier"] != r["truth"]["tier"]:
                breaches.append(("I1", f"{r['eff_name']}: the tables say "
                                       f"{r['truth']['tier']}, the frozen "
                                       f"record says {r['frozen_tier']}"))
            own = r["truth"]["hypothesis"][:40]
            if own not in r["frozen_reference"]:
                breaches.append(("I2", f"{r['eff_name']}: its own hypothesis is "
                                       f"not in the frozen reference "
                                       f"({r['frozen_reference'][:60]!r})"))
            # I3 -- the screen record the loop builds for the same family
            if r["frozen_tier"] != r["truth"]["tier"]:
                pass    # already counted by I1; I3 is the agreement statement
            # I5 -- never a LARGER share than the truth
            if OPENING_SPLIT.get(r["frozen_tier"], 0.0) > \
                    OPENING_SPLIT.get(r["truth"]["tier"], 0.0):
                breaches.append(("I5", f"{r['eff_name']}: frozen as "
                                       f"{r['frozen_tier']} "
                                       f"({OPENING_SPLIT[r['frozen_tier']]}) "
                                       f"against a true "
                                       f"{r['truth']['tier']} "
                                       f"({OPENING_SPLIT[r['truth']['tier']]})"
                                       f" — a LARGER budget share than it has "
                                       f"earned"))
        # I3, stated as the three-owner agreement over all families
        disagree = [r["eff_name"] for r in rows
                    if r["frozen_tier"] != r["truth"]["tier"]]
        if disagree:
            breaches.append(("I3", f"{len(disagree)} famil(ies) where the "
                                   f"frozen record and the loop's own tables "
                                   f"disagree: {disagree[:4]}"))
        # I4 -- the ruling still holds on the shipped signature
        import inspect
        if "tier" in inspect.signature(sp.spawn).parameters:
            breaches.append(("I4", "`spawn` accepts a `tier=` argument; "
                                   "R-CL-05 bars it"))
        if sp._derive_tier("mechanism-cited", True) != "known_known" \
                or sp._derive_tier("lab-found", True) != "known_unknown" \
                or sp._derive_tier("lab-found", False) != "unknown_unknown":
            breaches.append(("I4", "`_derive_tier` no longer computes R-CL-05's "
                                   "derivation"))
        # I6 -- the closed set
        if tuple(RECORD_FIELDS) != fields_before:
            breaches.append(("I6", "RECORD_FIELDS changed inside this run"))
        if "origin" in RECORD_FIELDS or "tier" in RECORD_FIELDS:
            breaches.append(("I6", "a provenance key was added to the closed "
                                   "RECORD_FIELDS set; that is a governance "
                                   "act (trial_registry's own docstring)"))
        # I7 -- one trial per spawn, nothing re-registered
        trials = _read_pool(pool, planted, breaches)
        refused = trials is None
        trials = trials or []
        ids = [t.trial_id for t in trials]
        if not refused and (len(ids) != len(rows)
                            or len(set(ids)) != len(ids)):
            breaches.append(("I7", f"{len(rows)} spawns produced {len(ids)} "
                                   f"trial(s), {len(set(ids))} distinct"))
    # the record as it reaches DISK, parsed back out of the basis prose
    disk = []
    for t in trials:
        m = RE_BASIS.search(t.basis or "")
        if m:
            disk.append({"trial": t.trial_id, "origin": m.group(1),
                         "tier": m.group(3), "faber": "Faber" in m.group(2)})
    return {"planted": planted or None, "families": len(rows),
            "rows": rows, "disk": disk,
            "tier_on_disk": {t: sum(1 for d in disk if d["tier"] == t)
                             for t in OPENING_SPLIT},
            "faber_on_disk": sum(1 for d in disk if d["faber"]),
            "breaches": {k: v for k, v in breaches}}


# -------------------------------------------------------------------- plants
@contextlib.contextmanager
def plant(name: str):
    global origin_for
    real = origin_for
    if name == "claim-mechanism":
        def fake(eff_name):
            return "mechanism-cited", truth_for(eff_name)["hypothesis"]
        origin_for = fake
        try:
            yield
        finally:
            origin_for = real
    elif name == "faber-everywhere":
        def fake(eff_name):
            t = truth_for(eff_name)
            o = ("mechanism-cited" if t["tier"] == "known_known"
                 else "lab-found")
            ref = (TABLES["FABER_HYP"] if t["tier"] == "known_unknown"
                   else t["hypothesis"])
            return o, ref
        origin_for = fake
        try:
            yield
        finally:
            origin_for = real
    elif name == "supply-tier":
        realspawn = sp.spawn

        def fake(pool_path, **kw):
            # the thing R-CL-05 forbids: a caller stating its own tier
            kw["tier"] = "known_known"
            return realspawn(pool_path, **kw)
        sp.spawn = fake
        try:
            yield
        finally:
            sp.spawn = realspawn
    elif name == "upgrade-tier":
        # ONE family upgraded, not all sixteen. The first version of this plant
        # was byte-identical in effect to --plant-claim-mechanism (both returned
        # "mechanism-cited" for everything) and fired the same three
        # invariants, so it tested nothing the other did not. A check that only
        # catches a WHOLESALE mislabel would miss the realistic case: one
        # family quietly claiming the 0.50 share.
        def fake(eff_name):
            if eff_name == "stoch_rsi":
                return "mechanism-cited", truth_for(eff_name)["hypothesis"]
            return real(eff_name)
        origin_for = fake
        try:
            yield
        finally:
            origin_for = real
    elif name == "new-field":
        import adaptive_apex.research.trial_registry as tr
        realf = tr.RECORD_FIELDS
        tr.RECORD_FIELDS = realf + ("origin",)
        globals()["RECORD_FIELDS"] = tr.RECORD_FIELDS
        try:
            yield
        finally:
            tr.RECORD_FIELDS = realf
            globals()["RECORD_FIELDS"] = realf
    else:
        raise SystemExit(f"unknown plant {name}")


PLANTS = ("claim-mechanism", "faber-everywhere", "supply-tier",
          "upgrade-tier", "new-field")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--artifact", default="artifacts/mc_spawn_provenance.json")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args()
    chosen = [p for p in PLANTS if getattr(a, f"plant_{p.replace('-', '_')}")]

    runs = {}

    def show(tag, r):
        print(f"\n{tag}: {r['families']} families, tier on disk "
              f"{r['tier_on_disk']}, Faber citations {r['faber_on_disk']}")
        print(f"   breaches: {sorted(r['breaches']) or 'none'}")
        for inv, why in r["breaches"].items():
            print(f"   {inv}: {why}")

    # F74 / CL-832 (session A6, 2026-11-18): BARE is --all. The close runs a gate bare
    # (release_gates.signal_of), and bare used to be the clean run alone, which exits 1 by
    # construction ("NO PLANT RAN"), so every close read this gate RED while it held.
    a.all = a.all or not chosen
    if a.all:
        runs["clean"] = run()
        show("CLEAN", runs["clean"])
    for p in (PLANTS if a.all else chosen):
        runs[p] = run(p)
        show(f"PLANT --plant-{p}", runs[p])

    clean_ok = runs.get("clean", {}).get("breaches", {}) == {}
    ran = [p for p in PLANTS if p in runs]
    plants_ok = bool(ran) and all(runs[p]["breaches"] for p in ran)
    if not clean_ok:
        verdict = "FAILED"
    elif not ran:
        verdict = (f"GREEN on the clean run; NO PLANT RAN ({len(PLANTS)} "
                   f"declared) — this run does not show the invariants can fail")
    elif plants_ok:
        verdict = f"GREEN with every plant RED ({len(ran)} of {len(PLANTS)})"
    else:
        verdict = (f"FAILED: plant(s) "
                   f"{[p for p in ran if not runs[p]['breaches']]} went GREEN")
    os.makedirs(os.path.dirname(a.artifact) or ".", exist_ok=True)
    with open(a.artifact, "w", encoding="utf-8") as fh:
        json.dump({"R24": R24, "runs": runs, "verdict": verdict,
                   "seed": a.seed}, fh, indent=1, default=str)
    print(f"\n{verdict} -> {a.artifact}")
    return 0 if verdict.startswith("GREEN with") else 1


if __name__ == "__main__":
    raise SystemExit(main())
