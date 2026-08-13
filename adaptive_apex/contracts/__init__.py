"""Spec-level contracts read by BOTH production and the scenario oracles.

**A neutral home, and the neutrality is the point.** Nothing in here imports
from `runtime/`, `scenarios/` or anywhere else in the package, and nothing
here is imported by only one side. A constant that lives on the production
side and is read by an oracle makes the oracle a mirror of the thing it
judges; a constant that lives in the harness and is read by production
inverts the same fault. Oracle/system-under-test independence is mandated in
every safety standard the estate is measured against — DO-178C, ISO 26262,
FDA software guidance, IEEE 1012 — and this package is where the shared
definitions sit so that neither side owns them.

Created 2026-08-13 for R-OM-2. Kept deliberately small: a contract module
that grows behaviour stops being a contract.
"""
