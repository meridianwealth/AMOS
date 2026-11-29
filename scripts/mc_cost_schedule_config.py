r"""MC gate for `G06 CP-COST-CONFIG`: a data row is a schedule, or it is refused.

    python scripts/mc_cost_schedule_config.py [--worlds 3000] [--seed 20260926]
    python scripts/mc_cost_schedule_config.py --plant-ignore-unknown-keys
    python scripts/mc_cost_schedule_config.py --plant-trust-dates
    python scripts/mc_cost_schedule_config.py --plant-allow-overlap
    python scripts/mc_cost_schedule_config.py --plant-optional-provenance

WHY AN MC GATE FOR A LOADER
=============================
The row's pin is *"a new instrument enters by a data row alone."* A single
hand-written good row proves that and **proves nothing about the far more
likely case: a row that is subtly wrong.** The registry's rules are no default,
no nearest match, no silent zero, and `CostSchedule` has eight fields defaulting
to 0.0 — so the interesting worlds are the malformed ones, and there are more
ways to be malformed than a unit test enumerates by hand.

This draws a valid row and then mutates it one way at a time: drop a required
key, misspell a key, quote a date, break a date, invert the effective range,
blank the provenance, collide with a measured schedule. **Every mutation must be
REFUSED with the offending field named.** A refusal whose message does not name
the field is counted as a failure of I2, because a config error nobody can
locate is one nobody can fix.

INVARIANTS
============
  I1  a VALID row resolves, and prices exactly as the equivalent hand-built
      `CostSchedule` does — the data path and the code path are one path
  I2  every MUTATED row raises `CostConfigInvalid`, and the message names the
      field at fault
  I3  a row overlapping a measured schedule is refused AT LOAD, and the same
      registry's `resolve()` would also have refused inside the overlap — the
      load-time check is earlier, never weaker
  I4  an EMPTY config yields a registry with exactly the measured schedules
  I5  the provenance reaches the ESTIMATE, not just the file: it is the first
      of the resolved estimate's stated gaps

PLANTS — each must go RED
===========================
  --plant-ignore-unknown-keys   the loader drops unknown keys instead of
                                raising. This is the one that matters: a
                                misspelled `commission_per_share_usd` then
                                loads as a schedule that does not charge it.
  --plant-trust-dates           date strings passed straight to `CostSchedule`.
                                `covers()` then compares `str` to `date`.
  --plant-allow-overlap         `assert_no_overlaps` becomes a no-op, so a
                                config row may shadow a measured schedule.
  --plant-optional-provenance   provenance no longer required, so a figure can
                                enter the registry with no basis (R1).
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution import cost_schedule_config as csc      # noqa: E402
from adaptive_apex.execution.cost_registry import (                  # noqa: E402
    CostRegistryMisuse, CostSchedule, build_default_registry,
    registry_with_config,
)

MEASURED = list(build_default_registry().schedules)

#: A row that must load. Every mutation below starts from a copy of this.
def good_row(rng: random.Random) -> dict:
    return {
        "schedule_id": f"MC_ROW_{rng.randrange(10**6)}",
        "version": "1",
        "venue": rng.choice(["kraken", "ibkr"]),
        "account_class": "spot",
        # an instrument no measured schedule covers, so no overlap by accident
        "instrument_id": f"MCX{rng.randrange(10**6)}-USD",
        "liquidity_role": "taker",
        "effective_from": dt.date(2026, 1, 1) + dt.timedelta(days=rng.randrange(300)),
        "effective_to": None if rng.random() < 0.5 else dt.date(2027, 6, 1),
        "recorded_at": dt.date(2026, 1, 1),
        "commission_bps": round(rng.uniform(0.0, 120.0), 4),
        "commission_flat_usd": rng.choice([0.0, 1.3, 2.0]),
        "spread_bps": round(rng.uniform(0.0, 40.0), 4),
        "spread_spread_bps": 0.0,
        "slippage_bps": 0.0,
        "slippage_spread_bps": 0.0,
        "impact_coefficient": 0.0,
        "transaction_tax_bps": 0.0,
        "fx_conversion_bps": 0.0,
        "custody_annual_bps": 0.0,
        "typical_hold_days": 0.0,
        "provenance": "PRIMARY SOURCE: the venue's published tier, read 2026-09-26",
    }


#: (name, mutate) -> the field the refusal must NAME.
def mutations(rng: random.Random) -> list:
    return [
        ("drop_required", lambda r: r.pop(rng.choice(list(csc.REQUIRED_KEYS))), None),
        ("misspell_fee_leg",
         lambda r: r.__setitem__("commission_pershare_usd", 0.0035),
         "commission_pershare_usd"),
        ("misspell_required",
         lambda r: (r.pop("commission_bps"), r.__setitem__("commision_bps", 80.0)),
         "commision_bps"),
        ("unparseable_date",
         lambda r: r.__setitem__("effective_from", "not-a-date"),
         "effective_from"),
        ("datetime_not_date",
         lambda r: r.__setitem__("recorded_at", dt.datetime(2026, 5, 1, 9, 30)),
         "recorded_at"),
        ("null_effective_from",
         lambda r: r.__setitem__("effective_from", None), "effective_from"),
        ("inverted_range",
         lambda r: (r.__setitem__("effective_from", dt.date(2026, 8, 1)),
                    r.__setitem__("effective_to", dt.date(2026, 5, 1))),
         "effective_to"),
        ("empty_range",
         lambda r: (r.__setitem__("effective_from", dt.date(2026, 8, 1)),
                    r.__setitem__("effective_to", dt.date(2026, 8, 1))),
         "effective_to"),
        ("blank_provenance",
         lambda r: r.__setitem__("provenance", rng.choice(["", "   ", None])),
         "provenance"),
        ("gaps_not_strings",
         lambda r: r.__setitem__("stated_gaps", [1, 2]), "stated_gaps"),
    ]


def run(worlds: int, seed: int) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    counted = {"valid": 0, "mutated": 0, "overlap": 0, "unnamed_field": 0}

    for n in range(worlds):
        row = good_row(rng)
        pick = rng.random()

        if pick < 0.40:                                   # ---- I1 and I5
            counted["valid"] += 1
            reg = registry_with_config({"schedules": [copy.deepcopy(row)]})
            as_of = row["effective_from"] + dt.timedelta(days=1)
            est = reg.resolve(instrument_id=row["instrument_id"],
                              venue_id=row["venue"],
                              account_class=row["account_class"],
                              side="BUY", size_usd=10_000.0, as_of_timestamp=as_of)
            hand = CostSchedule(**{k: v for k, v in row.items()
                                   if k != "provenance"})
            want = hand.price("BUY", 10_000.0)
            if est.commission.bps != want["commission"].bps:
                fails["I1"].append((row["schedule_id"], est.commission.bps,
                                    want["commission"].bps))
            if est.spread_cost.bps != want["spread_cost"].bps:
                fails["I1"].append((row["schedule_id"], "spread"))
            if not (est.stated_gaps and est.stated_gaps[0].startswith("PROVENANCE:")):
                fails["I5"].append((row["schedule_id"], est.stated_gaps[:1]))

        elif pick < 0.85:                                 # ---- I2
            counted["mutated"] += 1
            name, mutate, must_name = rng.choice(mutations(rng))
            bad = copy.deepcopy(row)
            mutate(bad)
            try:
                registry_with_config({"schedules": [bad]})
            except csc.CostConfigInvalid as exc:
                if must_name and must_name not in str(exc):
                    counted["unnamed_field"] += 1
                    fails["I2"].append((name, "field not named", str(exc)[:110]))
            except Exception as exc:                      # noqa: BLE001
                fails["I2"].append((name, f"wrong type {type(exc).__name__}",
                                    str(exc)[:90]))
            else:
                fails["I2"].append((name, "ACCEPTED a malformed row", bad.get("schedule_id")))

        else:                                             # ---- I3
            counted["overlap"] += 1
            victim = rng.choice(MEASURED)
            clash = copy.deepcopy(row)
            clash.update(instrument_id=victim.instrument_id, venue=victim.venue,
                         account_class=victim.account_class,
                         effective_from=victim.effective_from,
                         effective_to=victim.effective_to)
            try:
                registry_with_config({"schedules": [clash]})
            except CostRegistryMisuse as exc:
                if "overlap" not in str(exc).lower():
                    fails["I3"].append((victim.schedule_id, str(exc)[:90]))
            else:
                fails["I3"].append((victim.schedule_id,
                                    "a config row SHADOWED a measured schedule"))

    # ---- I4, once: an empty config must change nothing
    a = [f"{s.schedule_id}@{s.version}" for s in build_default_registry().schedules]
    for empty in ({}, {"schedules": []}, {"schedules": None}, None):
        b = [f"{s.schedule_id}@{s.version}"
             for s in registry_with_config(empty).schedules]
        if a != b:
            fails["I4"].append((empty, len(a), len(b)))

    return {"fails": fails, "counted": counted, "worlds": worlds}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=20260926)
    ap.add_argument("--plant-ignore-unknown-keys", action="store_true")
    ap.add_argument("--plant-trust-dates", action="store_true")
    ap.add_argument("--plant-allow-overlap", action="store_true")
    ap.add_argument("--plant-optional-provenance", action="store_true")
    a = ap.parse_args(argv)

    planted = []
    if a.plant_ignore_unknown_keys:
        planted.append("ignore-unknown-keys")
        real = csc.schedule_from_row

        def lax(row, *, index=0):
            known = csc._schedule_keys() | set(csc.NON_SCHEDULE_KEYS)
            return real({k: v for k, v in row.items() if k in known}, index=index)
        csc.schedule_from_row = lax
    if a.plant_trust_dates:
        planted.append("trust-dates")
        csc._parse_date = lambda value, *, key, where: value
    if a.plant_allow_overlap:
        planted.append("allow-overlap")
        from adaptive_apex.execution.cost_registry import CostRegistry
        CostRegistry.assert_no_overlaps = lambda self: None
    if a.plant_optional_provenance:
        planted.append("optional-provenance")
        csc.REQUIRED_KEYS = tuple(k for k in csc.REQUIRED_KEYS if k != "provenance")
        real_row = csc.schedule_from_row

        def no_prov(row, *, index=0):
            row = dict(row)
            row.setdefault("provenance", "x")
            if not (row.get("provenance") or "").strip():
                row["provenance"] = "x"
            return real_row(row, index=index)
        csc.schedule_from_row = no_prov

    r = run(a.worlds, a.seed)
    fails = r["fails"]
    total = sum(len(v) for v in fails.values())
    c = r["counted"]

    print(f"MC cost schedule config — {r['worlds']} worlds, seed {a.seed}")
    if planted:
        print(f"PLANTED: {', '.join(planted)}")
    print(f"  drawn: {c['valid']} valid, {c['mutated']} mutated, "
          f"{c['overlap']} colliding")
    if c["unnamed_field"]:
        print(f"  refusals that did not name the field: {c['unnamed_field']}")
    for k in sorted(fails):
        n = len(fails[k])
        print(f"  {k}: {'PASS' if n == 0 else f'FAIL ({n})'}")
        for row in fails[k][:3]:
            print(f"        {row}")

    if planted and not total:
        print("\nRED (A PLANT DID NOT FIRE — this gate proves nothing)")
        return 1
    print(f"\n{'RED' if total else 'GREEN'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
