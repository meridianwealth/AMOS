r"""MC gate for `G05 CP-FEE-ADAPTERS`: the lift provably changes no number.

    python scripts/mc_venue_fee_adapters.py [--worlds 4000] [--seed 20260926]
    python scripts/mc_venue_fee_adapters.py --plant-reorder-minimum
    python scripts/mc_venue_fee_adapters.py --plant-drop-venue-leg
    python scripts/mc_venue_fee_adapters.py --plant-approx

WHY AN MC GATE AND NOT ONLY THE UNIT TESTS
============================================
The row's pin is *"identical output to the current registry"*. The registry has
**twelve schedules, eight of one form and four of the other, and all four of the
per-share rows carry the same rates** — so a test over the registered rows sweeps
almost none of the input space. The terms that can disagree are the ones that
only appear at particular sizes: the per-order MINIMUM binds at small notional,
the MAXIMUM binds when the minimum overshoots it, the FINRA cap binds at large
share counts, and a flat fee amortised over size dominates at small notional.
**A pass over twelve rows is an uncounted-trials pass.** This draws sizes and
prices across nine orders of magnitude and asserts bit-identity.

THE REFERENCE IS FROZEN HERE, ON PURPOSE
==========================================
`_legacy_price_commission_and_tax` below is a **verbatim copy of
`CostSchedule.price()`'s commission and transaction-tax arithmetic as it stood
at commit 569e195**, before the adapters. It is not imported from the module
under test, because a reference that moves with the thing it checks proves
nothing. If a future change to the real `price()` is intended to move a number,
this gate goes RED and that is correct: the number moving is the finding, and it
belongs in a dated addendum, not in an edit to this file.

INVARIANTS
============
  I1  commission bps is BIT-IDENTICAL to the legacy arithmetic, every world
  I2  transaction_tax bps is BIT-IDENTICAL, both sides
  I3  a per-share schedule with no share price raises, and the legacy raised too
  I4  the resolved form's `consumes` covers every non-zero fee field on the row
  I5  the trace names the term that BOUND the cost, and it agrees with the
      arithmetic (minimum_applied iff the minimum exceeded the raw commission)

PLANTS — each must go RED, or this gate's zero is worth nothing
================================================================
  --plant-reorder-minimum   applies the MAXIMUM before the MINIMUM. Both are
                            present on all four US-equity rows; reordering is
                            invisible except at the sizes where they cross.
  --plant-drop-venue-leg    drops `venue_per_share_usd` from the per-share
                            form's `consumes`, i.e. the exact silent-omission
                            363 step 1's pin exists for.
  --plant-tidy-flat         computes the flat fee as `flat * 10_000 / size`
                            rather than `(flat / size) * 10_000`. Algebraically
                            the same, bit-different in the last places, and
                            exactly the "tidy" a future session would make.

`--plant-approx` IS NOT A PLANT. IT IS A WEAKENER, AND THE FIRST DRAFT HAD IT
==============================================================================
It compares to 1e-9 instead of exactly, and it was written as a plant that must
go RED. **It cannot: the adapter path is bit-identical, so there is no
difference for a loose comparison to hide, and the gate correctly reported that
the plant did not fire.** The claim it was meant to support — that exactness is
load-bearing — is a claim about a *combination*, so it is now stated as one:

      --plant-tidy-flat                  must go RED     (exact catches it)
      --plant-tidy-flat --plant-approx    goes GREEN      (1e-9 hides it)

That pair is the demonstration. A weakener that silently turned a RED green is
the failure mode `--plant-approx` exists to make visible, and it is asserted in
`tests/test_venue_fee_adapters.py` rather than left as a claim here.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution import venue_fee_adapter_base as base   # noqa: E402
from adaptive_apex.execution import venue_fee_per_share as vps       # noqa: E402
from adaptive_apex.execution.cost_registry import (                  # noqa: E402
    CostRegistryMisuse, CostSchedule, build_default_registry,
)
from adaptive_apex.execution.venue_fee_factory import adapter_for    # noqa: E402

SIDES = ("BUY", "SELL_TO_CLOSE")


# ----------------------------------------------------------------- the reference
def _legacy_price_commission_and_tax(s: CostSchedule, side: str, size_usd: float,
                                     share_price_usd=None) -> tuple:
    """VERBATIM from `CostSchedule.price()` at commit 569e195. Do not tidy."""
    if size_usd <= 0:
        raise CostRegistryMisuse("size must be positive")
    flat_bps = (s.commission_flat_usd / size_usd) * 10_000
    tax = s.transaction_tax_bps if side == "BUY" else 0.0
    per_share_bps = 0.0
    needs = (s.commission_per_share_usd > 0 or s.venue_per_share_usd > 0
             or s.sell_regulatory_per_share_usd > 0)
    if needs:
        if share_price_usd is None or share_price_usd <= 0:
            raise CostRegistryMisuse("per share: a positive share price is required")
        shares = size_usd / share_price_usd
        comm = s.commission_per_share_usd * shares
        if s.commission_min_usd > 0:
            comm = max(comm, s.commission_min_usd)
        if s.commission_max_frac > 0:
            comm = min(comm, s.commission_max_frac * size_usd)
        comm += s.venue_per_share_usd * shares
        per_share_bps = comm / size_usd * 1e4
        if side == "SELL_TO_CLOSE":
            taf = s.sell_regulatory_per_share_usd * shares
            if s.sell_regulatory_cap_usd > 0:
                taf = min(taf, s.sell_regulatory_cap_usd)
            tax += s.sell_regulatory_bps + taf / size_usd * 1e4
    return s.commission_bps + flat_bps + per_share_bps, tax


# ----------------------------------------------------------------- the candidate
def _adapter_commission_and_tax(s: CostSchedule, side: str, size_usd: float,
                                share_price_usd=None) -> tuple:
    """What the refactored path computes, via the adapters."""
    if size_usd <= 0:
        raise CostRegistryMisuse("size must be positive")
    quote = adapter_for(s).quote(s, side=side, size_usd=size_usd,
                                 share_price_usd=share_price_usd)
    tax = s.transaction_tax_bps if side == "BUY" else 0.0
    tax += quote.sell_regulatory_bps
    # **THE ADAPTER'S OWN NUMBER, AND NOTHING RECOMPUTED HERE.** The first
    # draft rebuilt the notional figure locally from the schedule and only used
    # the quote for the per-share form, so `--plant-tidy-flat` could not fire
    # and the gate reported the plant as not firing. A candidate function that
    # recomputes what it is checking is checking itself. Found by the plant, not
    # by reading the code.
    #
    # Bit-identity with the legacy `commission_bps + flat_bps + per_share_bps`
    # holds because the two forms are DISJOINT: on a notional row per_share_bps
    # is 0.0, on a per-share row both of the first two terms are 0.0, and
    # adding 0.0 is exact in IEEE-754.
    return quote.commission_bps, tax, quote


# ----------------------------------------------------------------- worlds
#: *Dated 2026-10-05 (`G37 CP-FEE-FLOOR`, addendum 573).* **Only the forms
#: the LIFT refactored.** This gate's whole claim is bit-identity against a
#: frozen copy of the pre-refactor arithmetic; `notional_bps_min_v1` did not
#: exist then, so there is no frozen expression for it and no identity to
#: assert. Its correctness is held against the MEASUREMENT instead
#: (`tests/test_cost_registry_isus_measured.py`), which is the stronger
#: claim. Scoped by FORM so any future row on a lifted form is still swept.
_LIFTED_FORMS = (base.NOTIONAL_FORM, base.PER_SHARE_FORM)
REGISTERED = [s for s in build_default_registry().schedules
              if base.resolve_form(s) in _LIFTED_FORMS]


def world(rng: random.Random) -> dict:
    """A schedule, a side, a size and a share price.

    Half the worlds are a REGISTERED row (what the estate actually prices) and
    half are a perturbation of one — the rates moved, the minimum and maximum
    moved — so the terms that only bind at particular sizes get exercised
    rather than assumed.
    """
    s = rng.choice(REGISTERED)
    if rng.random() < 0.5:
        s = CostSchedule(**{**s.__dict__})
        if base.resolve_form(s) == base.PER_SHARE_FORM:
            s.commission_per_share_usd = rng.choice([0.0001, 0.0035, 0.02, 0.5])
            s.commission_min_usd = rng.choice([0.0, 0.35, 1.0, 35.0])
            s.commission_max_frac = rng.choice([0.0, 0.0005, 0.01, 0.5])
            s.venue_per_share_usd = rng.choice([0.0, 0.0032, 0.1])
            s.sell_regulatory_cap_usd = rng.choice([0.0, 0.01, 9.79, 1e6])
        else:
            s.commission_bps = rng.choice([0.0, 0.2, 5.0, 80.0])
            s.commission_flat_usd = rng.choice([0.0, 1.3, 2.0, 50.0])
    return {
        "schedule": s,
        "side": rng.choice(SIDES),
        # nine orders of magnitude: the minimum binds at the bottom, the cap at
        # the top, and a flat fee is a rate only at one notional
        "size_usd": 10 ** rng.uniform(0.0, 9.0),
        "share_price_usd": 10 ** rng.uniform(-2.0, 4.0),
    }


def run(worlds: int, seed: int, *, plant_approx: bool) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    checked = {"per_share": 0, "notional": 0, "min_bound": 0, "max_bound": 0,
               "taf_capped": 0, "raised": 0}

    for n in range(worlds):
        w = world(rng)
        s, side, size, px = (w["schedule"], w["side"], w["size_usd"],
                             w["share_price_usd"])
        form = base.resolve_form(s)
        checked["per_share" if form == base.PER_SHARE_FORM else "notional"] += 1

        # I3 — the no-share-price refusal, both paths
        if form == base.PER_SHARE_FORM and n % 17 == 0:
            legacy_raised = candidate_raised = False
            try:
                _legacy_price_commission_and_tax(s, side, size, None)
            except CostRegistryMisuse:
                legacy_raised = True
            try:
                _adapter_commission_and_tax(s, side, size, None)
            except CostRegistryMisuse:
                candidate_raised = True
            except base.FeeComponentDropped as exc:
                # `check_consumes` runs BEFORE the share-price check, so a
                # dropped-leg plant reaches this branch first. Recorded as I4
                # rather than left to propagate: the first run of that plant
                # printed a traceback where it should have printed RED.
                fails["I4"].append((s.schedule_id, form, str(exc)[:90]))
                continue
            if not (legacy_raised and candidate_raised):
                fails["I3"].append((s.schedule_id, legacy_raised, candidate_raised))
            else:
                checked["raised"] += 1
            continue

        l_comm, l_tax = _legacy_price_commission_and_tax(s, side, size, px)
        try:
            c_comm, c_tax, quote = _adapter_commission_and_tax(s, side, size, px)
        except base.FeeComponentDropped as exc:
            # The strong form of 363's pin firing. Recorded as I4 rather than
            # allowed to propagate: a gate that dies on its own finding reports
            # a traceback where it should report RED, which the first run did.
            fails["I4"].append((s.schedule_id, form, str(exc)[:90]))
            continue

        same = ((lambda a, b: abs(a - b) <= 1e-9) if plant_approx
                else (lambda a, b: a == b or (math.isnan(a) and math.isnan(b))))
        if not same(l_comm, c_comm):
            fails["I1"].append((s.schedule_id, side, size, px, l_comm, c_comm))
        if not same(l_tax, c_tax):
            fails["I2"].append((s.schedule_id, side, size, px, l_tax, c_tax))

        # I4 — no non-zero fee field outside the form's consumes
        adapter = adapter_for(s)
        dropped = [f for f in base.FEE_BEARING_FIELDS
                   if f not in adapter.consumes and float(getattr(s, f)) != 0.0]
        if dropped:
            fails["I4"].append((s.schedule_id, form, dropped))

        # I5 — the trace names the binding term, and agrees with the arithmetic
        if form == base.PER_SHARE_FORM:
            shares = size / px
            raw = s.commission_per_share_usd * shares
            expect_min = s.commission_min_usd > 0 and s.commission_min_usd > raw
            if bool(quote.trace["minimum_applied"]) != bool(expect_min):
                fails["I5"].append((s.schedule_id, "minimum_applied",
                                    quote.trace["minimum_applied"], expect_min))
            checked["min_bound"] += bool(expect_min)
            checked["max_bound"] += bool(quote.trace["maximum_applied"])
            checked["taf_capped"] += bool(quote.trace["taf_capped"])

    return {"fails": fails, "checked": checked, "worlds": worlds}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20260926)
    ap.add_argument("--plant-reorder-minimum", action="store_true")
    ap.add_argument("--plant-drop-venue-leg", action="store_true")
    ap.add_argument("--plant-tidy-flat", action="store_true")
    ap.add_argument("--plant-approx", action="store_true",
                    help="a WEAKENER, not a plant: see the module docstring")
    a = ap.parse_args(argv)

    planted = []
    if a.plant_reorder_minimum:
        planted.append("reorder-minimum")
        original = vps.PerShareFeeAdapter.quote

        def reordered(self, schedule, *, side, size_usd, share_price_usd=None):
            """The maximum applied BEFORE the minimum."""
            self.check_consumes(schedule)
            if share_price_usd is None or share_price_usd <= 0:
                raise CostRegistryMisuse("per share: share price required")
            shares = size_usd / share_price_usd
            comm = schedule.commission_per_share_usd * shares
            if schedule.commission_max_frac > 0:
                comm = min(comm, schedule.commission_max_frac * size_usd)
            if schedule.commission_min_usd > 0:
                comm = max(comm, schedule.commission_min_usd)
            comm += schedule.venue_per_share_usd * shares
            q = original(self, schedule, side=side, size_usd=size_usd,
                         share_price_usd=share_price_usd)
            return base.FeeQuote(comm / size_usd * 1e4, q.sell_regulatory_bps,
                                 q.form, q.trace)
        vps.PerShareFeeAdapter.quote = reordered
    if a.plant_drop_venue_leg:
        planted.append("drop-venue-leg")
        vps.PerShareFeeAdapter.consumes = (
            vps.PerShareFeeAdapter.consumes - {"venue_per_share_usd"})
    if a.plant_tidy_flat:
        planted.append("tidy-flat")
        import adaptive_apex.execution.venue_fee_notional as vn

        def tidied(self, schedule, *, side, size_usd, share_price_usd=None):
            self.check_consumes(schedule)
            flat_bps = schedule.commission_flat_usd * 10_000 / size_usd
            return base.FeeQuote(schedule.commission_bps + flat_bps, 0.0,
                                 self.form, {"form": self.form})
        vn.NotionalBpsFeeAdapter.quote = tidied

    r = run(a.worlds, a.seed, plant_approx=a.plant_approx)
    fails = r["fails"]
    total = sum(len(v) for v in fails.values())

    print(f"MC venue fee adapters — {r['worlds']} worlds, seed {a.seed}")
    if planted:
        print(f"PLANTED: {', '.join(planted)}")
    c = r["checked"]
    print(f"  forms swept: notional {c['notional']}, per-share {c['per_share']}")
    print(f"  terms exercised: minimum bound {c['min_bound']}, maximum bound "
          f"{c['max_bound']}, TAF capped {c['taf_capped']}, "
          f"no-price refusals {c['raised']}")
    for k in sorted(fails):
        n = len(fails[k])
        print(f"  {k}: {'PASS' if n == 0 else f'FAIL ({n})'}")
        for row in fails[k][:3]:
            print(f"        {row}")

    # A gate that cannot see its own blind spot is not a gate: if a term never
    # bound in any world, say so rather than reporting a pass over it.
    unexercised = [k for k in ("min_bound", "max_bound", "taf_capped") if c[k] == 0]
    if unexercised:
        print(f"  WARNING: terms never exercised: {unexercised} — the pass says "
              "nothing about them")

    verdict = "RED" if total else "GREEN"
    if a.plant_approx:
        print("  NOTE: --plant-approx is a WEAKENER (1e-9, not exact). A GREEN "
              "here beside a RED without it is the point being demonstrated.")
    if planted and not total and not a.plant_approx:
        verdict = "RED (A PLANT DID NOT FIRE — this gate proves nothing)"
        print(f"\n{verdict}")
        return 1
    print(f"\n{verdict}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
