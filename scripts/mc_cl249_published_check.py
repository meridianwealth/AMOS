r"""CL-249 — the UU finder's published-effect check, gated on the SHIPPED module.

    py -3.14 scripts/mc_cl249_published_check.py [--seed 20261014] [--reps 3] [--plant NAME] [--write]

Every invariant runs `adaptive_apex/research/uu_finder.py` as shipped. The ruling (addendum 704) was MEASURED by
`scripts/mc_uu_improvements.py`'s CONFIRMED arm; this gate holds the module to that arm, decision by decision, and
to the parts of the ruling the simulation did not exercise (dates, VOL, the route).

  I1  DECISION TABLE: `uu_finder._file` equals the simulation's `file_lead` (arm IMPROVED-A-CONFIRMED) on every
      (top cluster x residual fired x partner x volume) cell, and equals the CURRENT arm when no catalogue entry
      applies — the pre-CL-249 finder is reproduced where the ruling does not reach.
  I2  DATES (ruling (5)): a PARTNER-led confirmed lead is PUBLISHED on 1990-04-30 and not the day before; a
      VOLUME-led one from 2002-11-30; the citations listed are only those published by `as_of`.
  I3  VOL (ruling (4)): a VOL-led lead is never PUBLISHED, on any date.
  I4  ROUTE (ruling (3)): every PUBLISHED lead routes to the known tiers, is never proposer-eligible and names
      the known families; no other lane routes there.
  I5  END TO END: `find()` on the harness's planted LEADLAG world (a published effect) and CYCLE-11 (novel), at
      the harness's 199 draws: every fired LEADLAG lead whose top cluster is PARTNER is PUBLISHED or NONE-WEAK, never a
      NONE-STRONG new shape, and the residual stripped PARTNER; no CYCLE-11 lead is filed PUBLISHED unless its
      top cluster is a catalogue cluster.
  I6  DETERMINISM: two runs, one digest.

Writes one JSON record under `artifacts/cl249_published_check_2026-10-14/` and refuses to overwrite one.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import sys
from datetime import date, timedelta

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
os.chdir(REPO)

from adaptive_apex.research import uu_finder as U  # noqa: E402

OUT = os.path.join(REPO, "artifacts", "cl249_published_check_2026-10-14")

R24 = {
    "red": ["--plant top-match-only: PUBLISHED on the top cluster alone, without the confirming residual — I1 "
            "must go RED (the arm the ruling rejected, 12% of a novel cycle mis-routed)",
            "--plant no-dates: the catalogue read with every paper known always — I2 must go RED",
            "--plant vol-on: VOL put on the catalogue — I3 must go RED"],
    "green": ["the unplanted run over the same decision table, dates and worlds"],
    "same_path": "the shipped uu_finder._file / find, monkeypatched only on the planted line",
    "seeds": {"fixed": [20261014], "fresh": "--seed 7"},
}

CLUSTERS = tuple(U.CLUSTERS)


def _sim():
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    import scripts.mc_uu_improvements as SIM
    return SIM


def plant(name):
    if name == "top-match-only":
        orig = U._file

        def _file(instrument, pb, pr, imp, top, *a, **k):
            if top in a[3]:                                  # cat
                pr = 1.0                                     # ignore the residual
            return orig(instrument, pb, pr, imp, top, *a, **k)
        U._file = _file
    elif name == "no-dates":
        U.PublishedEffect.known_by = lambda self, as_of: self.citations
    elif name == "vol-on":
        U.PUBLISHED_EFFECTS["VOL"] = U.PublishedEffect(
            "VOL", "planted", (U.Citation("Plant", 1900, "none", "1900-12-31"),), ())


def _lead(top, pr, has_p, has_v, as_of="2026-09-30"):
    present = U.clusters_for(has_partner=has_p, has_volume=has_v)
    vocab = tuple(c for c in U.VOCABULARY if c in present)
    cat = U.catalogue_on(as_of, tuple(present))
    imp = {c: (1.0 if c == top else 0.0) for c in present}
    return U._file("X", 0.01, pr, imp, top, vocab[0], "tree", vocab, cat, U.PUBLISHED_EFFECTS,
                   as_of, (), {})


def i1(SIM):
    bad, n = [], 0
    for top, pr, has_p, has_v in itertools.product(CLUSTERS, (0.01, 0.20), (True, False), (True, False)):
        present = U.clusters_for(has_partner=has_p, has_volume=has_v)
        if top not in present:
            continue
        n += 1
        lead = _lead(top, pr, has_p, has_v)
        # the simulation always carried both inputs; where one is absent its catalogue entry cannot apply
        arm = "IMPROVED-A-CONFIRMED" if (has_p and has_v) else None
        if arm:
            want, _ = SIM.file_lead(True, top, pr, arm)
        else:
            cat = tuple(c for c in ("PARTNER", "VOLUME") if c in present)
            want = ("PUBLISHED" if top in cat and pr > 0.05 else "NONE-WEAK" if top in cat else None)
            if want is None:
                a, b = pr <= 0.05, top not in tuple(U.VOCABULARY) + cat
                want = "NONE-STRONG" if a and b else "NONE-WEAK" if (a or b) else "SHAPE"
        if lead.lane != want:
            bad.append((top, pr, has_p, has_v, lead.lane, want))
    # the pre-CL-249 finder where no entry is known: as_of before 1990
    old_bad = []
    for top, pr in itertools.product(CLUSTERS, (0.01, 0.20)):
        lead = _lead(top, pr, True, True, as_of="1980-01-01")
        want, _ = SIM.file_lead(True, top, pr, "CURRENT")
        if lead.lane != want:
            old_bad.append((top, pr, lead.lane, want))
    return not bad and not old_bad and n > 0, {"cells": n, "disagree": bad, "pre_cl249_disagree": old_bad}


def i2():
    out = {}
    for cl, day in (("PARTNER", "1990-04-30"), ("VOLUME", "2002-11-30")):
        before = (date.fromisoformat(day) - timedelta(days=1)).isoformat()
        on, pre = _lead(cl, 0.20, True, True, day), _lead(cl, 0.20, True, True, before)
        out[cl] = {"on": on.lane, "before": pre.lane, "citations_on": list(on.citations)}
    late = _lead("PARTNER", 0.20, True, True, "2026-09-30")
    ok = (out["PARTNER"]["on"] == U.PUBLISHED and out["PARTNER"]["before"] != U.PUBLISHED
          and out["VOLUME"]["on"] == U.PUBLISHED and out["VOLUME"]["before"] != U.PUBLISHED
          and len(out["PARTNER"]["citations_on"]) == 1 and len(late.citations) == 2
          and late.published_on == "1990-04-30")
    out["late_citations"] = list(late.citations)
    return ok, out


def i3():
    lanes = {d: _lead("VOL", pr, True, True, d).lane
             for d in ("1950-01-01", "2026-09-30") for pr in (0.01, 0.2)}
    return U.PUBLISHED not in lanes.values() and "VOL" not in U.PUBLISHED_EFFECTS, {"vol_lanes": lanes}


def i4():
    bad = []
    for top, pr, has_p, has_v in itertools.product(CLUSTERS, (0.01, 0.20), (True, False), (True, False)):
        if top not in U.clusters_for(has_partner=has_p, has_volume=has_v):
            continue
        lead = _lead(top, pr, has_p, has_v)
        if lead.lane == U.PUBLISHED:
            if (lead.route != U.PUBLISHED_ROUTE or lead.proposer_eligible or not lead.known_families
                    or not lead.citations):
                bad.append((top, pr, "published lead misrouted"))
        elif lead.route == U.PUBLISHED_ROUTE:
            bad.append((top, pr, lead.lane, "routed to known tiers without being PUBLISHED"))
    return not bad, {"bad": bad}


def i5(seed, reps):
    SIM = _sim()
    NP = SIM.NP
    bases = NP._bases()
    d0 = date(2026, 9, 30)
    dates = []
    d = d0
    while len(dates) < NP.F.N:
        if d.weekday() < 5:
            dates.append(d)
        d -= timedelta(days=1)
    dates = dates[::-1]
    rows, bad = [], []
    for name in ("LEADLAG", "CYCLE-11"):
        for k in range(reps):
            # the ruled simulation's own seeding, so these are its cells (44 of 60 LEADLAG cells fired there)
            rng = np.random.default_rng([seed, SIM.WORLDS.index(name), k])
            r, partner, vol = NP.world(rng, bases, name)
            lead = U.find(name, r, dates, rng, partner=partner, vol=vol,
                          battery_draws=NP.K, residual_draws=NP.K)
            rows.append({"world": name, "rep": k, "fired": lead.fired, "lane": lead.lane,
                         "top": lead.top_cluster, "p_resid": lead.p_residual,
                         "stripped": list(lead.catalogue_stripped)})
            if lead.fired and name == "LEADLAG" and lead.top_cluster == "PARTNER":
                if lead.lane not in (U.PUBLISHED, U.NONE_WEAK) or "PARTNER" not in lead.catalogue_stripped:
                    bad.append(rows[-1])
            if lead.lane == U.PUBLISHED and lead.top_cluster not in U.PUBLISHED_EFFECTS:
                bad.append(rows[-1])
    fired_leadlag = sum(1 for x in rows if x["world"] == "LEADLAG" and x["fired"])
    return not bad and fired_leadlag > 0, {"rows": rows, "bad": bad, "leadlag_fired": fired_leadlag}


def run(seed, reps, plant_name):
    if plant_name:
        plant(plant_name)
    SIM = _sim()
    res = {}
    for name, fn in (("I1", lambda: i1(SIM)), ("I2", i2), ("I3", i3), ("I4", i4),
                     ("I5", lambda: i5(seed, reps))):
        ok, detail = fn()
        res[name] = {"ok": bool(ok), "detail": detail}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261014)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--plant", choices=("top-match-only", "no-dates", "vol-on"))
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    res = run(a.seed, a.reps, a.plant)
    digest = hashlib.sha256(json.dumps(res, sort_keys=True, default=str).encode()).hexdigest()
    if not a.plant:
        res2 = run(a.seed, a.reps, None)
        d2 = hashlib.sha256(json.dumps(res2, sort_keys=True, default=str).encode()).hexdigest()
        res["I6"] = {"ok": d2 == digest, "detail": {"digest": digest, "rerun": d2}}
    for k, v in res.items():
        print(k, "GREEN" if v["ok"] else "RED", json.dumps(v["detail"], default=str)[:400])
    red = [k for k, v in res.items() if not v["ok"]]
    print(f"VERDICT: {'RED ' + ','.join(red) if red else 'GREEN'} ({len(res)} invariants run"
          f"{', plant ' + a.plant if a.plant else ''})")
    if a.write:
        from adaptive_apex.governance import gate_report as GR
        path = os.path.join(OUT, f"gate_seed{a.seed}{'_' + a.plant if a.plant else ''}.json")
        # F66: a record is never overwritten with other text; a differing run goes to scratch
        print("wrote", GR.write_record(json.dumps(
            {"seed": a.seed, "reps": a.reps, "plant": a.plant, "results": res},
            indent=1, default=str), path))
    if a.plant:
        return 0 if red else 1          # a plant that does not go RED is a broken gate
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
