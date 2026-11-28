"""MX-20's class-admission object — G-07 (Builder Track).

THE GAP, NAMED (R3): the admission MACHINERY exists in pieces — class-
scoped authority sign-off (data/compliance/authority_signoff.json),
dossiers on disk, Group A/B screening, the fail-closed access door,
delegated admissions (addendum 229) — but no TYPED OBJECT bundled
MX-20's five conditions per class, so "is class X admitted, and if not
which condition fails?" was answered by reading four files. This module
is that object: one call, five conditions, each with its basis, fail-
closed on anything unknown.

MX-20's conditions, verbatim from the design: per-class admission =
venue adapter + three witnesses + kill path + signed CR — AND, for any
derivative class, prior Sharia-screen approval of the class itself at
1x exposure. Constitutional floor: CA-001 (no leverage), CA-002 (no
shorting; unleveraged derivatives only on class-level approval).

WHAT ADMISSION IS NOT: a row here saying ADMITTED changes no order
path by itself — the order path's own gates (screen-on-touch, envelope,
access door) still run. This object answers, it does not authorise.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Condition:
    name: str
    met: bool
    basis: str


@dataclass(frozen=True)
class ClassAdmission:
    asset_class: str
    admitted: bool
    conditions: tuple

    def why(self) -> str:
        failing = [c for c in self.conditions if not c.met]
        if not failing:
            return "all five conditions met"
        return "; ".join(f"{c.name}: {c.basis}" for c in failing)


#: class -> the venue adapter module that would carry its orders.
#: Presence of the FILE is the condition checked — a venue adapter that
#: exists but is unexercised stays visible in the basis wording.
_VENUE_ADAPTERS = {
    "spot_crypto": "adaptive_apex/connectors/kraken_adapter.py",
    "spot_equity": "adaptive_apex/connectors/ibkr_adapter.py",
    "physical_metal": "adaptive_apex/connectors/ibkr_adapter.py",
    "screened_fund": "adaptive_apex/connectors/ibkr_adapter.py",
    "sukuk_fund": "adaptive_apex/connectors/ibkr_adapter.py",
}

_WITNESS_CLASS = {"spot_crypto": "crypto", "spot_equity": "equity",
                  "physical_metal": "commodity", "screened_fund": "equity",
                  "sukuk_fund": "equity"}


def admission(root: str, asset_class: str) -> ClassAdmission:
    """Fail-closed: an unknown class is NOT admitted, with that as the
    reason — never a KeyError, never a default yes."""
    from adaptive_apex.data_vendors.witnesses import (witness_count,
                                                      REQUIRED)

    conditions = []

    # 1 · Sharia sign-off of the class itself (R-CL-21 dossier + the
    #     authority's classes_covered).
    signoff = {}
    try:
        with open(os.path.join(root,
                               "data/compliance/authority_signoff.json"),
                  encoding="utf-8") as fh:
            signoff = json.load(fh)
    except (OSError, json.JSONDecodeError):
        pass
    covered = set(signoff.get("classes_covered", []))
    dossier = os.path.exists(os.path.join(
        root, "data/compliance/dossiers", f"{asset_class}.md"))
    conditions.append(Condition(
        "sharia_class_signoff", asset_class in covered and dossier,
        f"dossier {'on disk' if dossier else 'ABSENT'}; class "
        f"{'in' if asset_class in covered else 'NOT in'} "
        "classes_covered (authority_signoff.json)"))

    # 2 · Venue adapter for the class's route.
    adapter = _VENUE_ADAPTERS.get(asset_class)
    have = bool(adapter) and os.path.exists(os.path.join(root, adapter))
    conditions.append(Condition(
        "venue_adapter", have,
        f"{adapter or 'no adapter mapped for this class'}"
        + (" (exists; exercise state is the connector's own record)"
           if have else "")))

    # 3 · Three witnesses (MX-10) — counted from the registry, which
    #     declares availability, not cross-checks run.
    wc = _WITNESS_CLASS.get(asset_class)
    n = witness_count(wc) if wc else 0
    conditions.append(Condition(
        "three_witnesses", n >= REQUIRED,
        f"{n} of {REQUIRED} witnesses available for {wc or 'unknown'} "
        "(adaptive_apex/data_vendors/witnesses.py)"))

    # 4 · Kill path: the scoped switch + the conditions monitor, both
    #     of which the quarterly drill exercises (G-05).
    kill = (os.path.exists(os.path.join(
                root, "adaptive_apex/runtime/kill_conditions.py"))
            and os.path.exists(os.path.join(
                root, "adaptive_apex/runtime/kill_switch.py")))
    drilled = False
    try:
        with open(os.path.join(root,
                               "data/health/adversarial_runs.jsonl"),
                  encoding="utf-8") as fh:
            drilled = any(json.loads(l).get("outcome") == "PASS"
                          for l in fh if l.strip())
    except (OSError, json.JSONDecodeError):
        pass
    conditions.append(Condition(
        "kill_path", kill and drilled,
        f"mechanism {'present' if kill else 'ABSENT'}, drill "
        f"{'PASSED on record' if drilled else 'never run'} "
        "(data/health/adversarial_runs.jsonl)"))

    # 5 · Signed CR admitting the class — a design-side act; none exist
    #     yet, and this object never infers one.
    conditions.append(Condition(
        "signed_admission_cr", False,
        "no signed class-admission CR exists (MX-20: the CR is the "
        "fifth condition; signature is Hussain's)"))

    return ClassAdmission(asset_class=asset_class,
                          admitted=all(c.met for c in conditions),
                          conditions=tuple(conditions))
