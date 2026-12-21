"""R-F349-1 step 4 gate: an exhaustive planted run of the sign-off contract (R-CL1169-1, K3') and
of a dated g1_ready (R-CL1170-1, G3').

Pre-registered at c03887f7, research/R-F349-1-rulings-1169-1170.md section 4, BEFORE this file
existed. Both readings under test (K3', G3') live HERE ONLY. Nothing in adaptive_apex/ changes,
because both rows are kept kinds and wait for Hussain's ruling.

Exhaustive and deterministic. There are no seeds. as_of = 2026-12-21 is fixed (S8). The live
sign-off is read from <live tree>/data/compliance/authority_signoff.json, read-only.
Run: py -3.14 scripts/mc_f349_signoff_contract.py <live tree> [--out artifacts/f349_signoff_contract/gate_run.txt]
Exit 0 = D1 to D4 hold.
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import itertools
import json
import pathlib
import sys
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.compliance import eligibility_registry as ER  # noqa: E402
from adaptive_apex.testing import t2_live_gate  # noqa: E402

R24 = {"AS_OF": "2026-12-21", "CLASSES": ("spot_equity", "spot_crypto", "physical_metal", "spot_forex"),
       "GRID": "4 authority x 5 signed_on x 5 classes_covered x 4 revoked x 5 expires_on"}
AS_OF = dt.date.fromisoformat(R24["AS_OF"])
MISSING = object()

AUTHORITY = {"valid": "Operator", "blank": "  ", "missing": MISSING, "number": 7}
SIGNED = {"valid": "2026-09-17", "future": "2027-06-01", "nonsense": "nonsense", "missing": MISSING, "number": 20260917}
COVERED = {"list_with": lambda c: [c, "sukuk_fund"], "list_without": lambda c: ["sukuk_fund"],
           "string_substring": lambda c: f"not_{c}_really", "string_equal": lambda c: c,
           "list_with_number": lambda c: [c, 3]}
REVOKED = {"absent": MISSING, "false": False, "true": True, "yes": "yes"}
EXPIRES = {"absent": MISSING, "future": "2027-06-01", "today": "2026-12-21", "past": "2026-01-01", "nonsense": "nonsense"}


def label(a, s, c, r, e):
    """VALID per 3.2's contract text, from the field STATES only."""
    return (a == "valid" and s == "valid" and c == "list_with" and r in ("absent", "false")
            and e in ("absent", "future"))


def record(a, s, c, r, e, cls):
    rec = {"authority": AUTHORITY[a], "signed_on": SIGNED[s], "classes_covered": COVERED[c](cls),
           "revoked": REVOKED[r], "expires_on": EXPIRES[e]}
    return {k: v for k, v in rec.items() if v is not MISSING}


def _date(v):
    if not isinstance(v, str):
        return None
    try:
        return dt.date.fromisoformat(v.strip())
    except ValueError:
        return None


def k3(rec, cls, as_of):
    """K3' as 3.2 states it. True = OPEN."""
    if not isinstance(rec.get("authority"), str) or not rec["authority"].strip():
        return False
    signed = _date(rec.get("signed_on"))
    if signed is None or signed > as_of:
        return False
    cc = rec.get("classes_covered")
    if not isinstance(cc, list) or not all(isinstance(x, str) for x in cc) or cls not in cc:
        return False
    if "revoked" in rec and rec["revoked"] is not False:
        return False
    if "expires_on" in rec:
        exp = _date(rec["expires_on"])
        if exp is None or as_of >= exp:
            return False
    return True


def k0(rec, cls):
    # The door reads its file; the read is replaced in-process (as R11 did), so nothing is written.
    text = json.dumps(rec)
    with mock.patch.object(pathlib.Path, "exists", lambda self: True),             mock.patch.object(pathlib.Path, "read_text", lambda self, *a, **k: text):
        try:
            t2_live_gate.require_authority(cls, signoff_path="signoff.json")
            return True
        except (t2_live_gate.LiveGateClosed, AttributeError, TypeError):
            return False


READERS = {
    "probe `in`": lambda rec, cls: cls in rec.get("classes_covered", []),
    "admission set()": lambda rec, cls: cls in set(rec.get("classes_covered", [])),
    "theme_coverage tuple()": lambda rec, cls: cls in tuple(rec.get("classes_covered") or ()),
}


def signoff(lines):
    wrong = {"K3'": 0, "K0": 0, **{k: 0 for k in READERS}}
    n = 0
    for (a, s, c, r, e), cls in itertools.product(
            itertools.product(AUTHORITY, SIGNED, COVERED, REVOKED, EXPIRES), R24["CLASSES"]):
        rec, want = record(a, s, c, r, e, cls), label(a, s, c, r, e)
        n += 1
        wrong["K3'"] += k3(rec, cls, AS_OF) != want
        wrong["K0"] += k0(rec, cls) != want
        for k, f in READERS.items():
            try:
                got = f(rec, cls)
            except TypeError:
                got = False
            wrong[k] += got != want
    lines.append(f"R-CL1169-1 grid: {n} judgements; disagreements with the contract label: "
                 + ", ".join(f"{k} {v}" for k, v in wrong.items()))
    return n, wrong


def g3(reg, as_of):
    """G3' as 3.2 states it: (ready, blockers), through the real resolve."""
    blockers = []
    for k in sorted(reg._records):
        if reg._traded_universe is not None and k[0] not in reg._traded_universe:
            continue
        try:
            ans = reg.resolve(asset_id=k[0], venue=k[1], as_of=as_of)
        except ER.EligibilityNotYetAssessed:
            blockers.append(f"{k[0]}/{k[1]}: not yet assessed on {as_of}")
            continue
        if ans.effective_status is ER.Status.EXPIRED:
            blockers.append(f"{k[0]}/{k[1]}: EXPIRED (expiry {ans.expires_on})")
    return not blockers, blockers


def registry_grid(lines):
    base = ER.build_default_registry()._records[("BTC-USD", "kraken")]
    wrong_g3 = wrong_g0 = raised = n = 0
    unregistrable = []
    for exp, assessed in itertools.product((-5, 0, 30), (-200, 3)):
        rec = dataclasses.replace(base, expires_on=AS_OF + dt.timedelta(days=exp),
                                  assessed_on=AS_OF + dt.timedelta(days=assessed))
        reg = ER.EligibilityRegistry(traded_universe=frozenset({"BTC-USD"}))
        try:
            reg.register(rec)
        except ER.RegistryMisuse as exc:
            # Correction after the first run (no cell scored): a pre-registered cell the
            # registry's own invariant refuses ("expiry must follow assessment") holds no
            # record to judge. Counted and reported, never scored.
            unregistrable.append(f"expires {exp:+d}d, assessed {assessed:+d}d: {exc}")
            continue
        want_block = exp <= 0 or assessed > 0
        n += 1
        try:
            ready, _ = g3(reg, AS_OF)
            wrong_g3 += ready == want_block
        except Exception:  # noqa: BLE001 - D3 counts any raise
            raised += 1
        ready0, _ = reg.g1_ready()
        wrong_g0 += ready0 == want_block
    lines.append(f"R-CL1170-1 grid: {n} records; G3' disagreements {wrong_g3}, raised {raised}; "
                 f"G0 disagreements {wrong_g0}; unregistrable cells {len(unregistrable)}: {unregistrable}")
    return wrong_g3, raised


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("live")
    ap.add_argument("--out", default=str(REPO / "artifacts" / "f349_signoff_contract" / "gate_run.txt"))
    a = ap.parse_args(argv)
    lines = ["R-F349-1 step 4 gate, pre-registration c03887f7", f"R24 = {R24!r}"]
    _, wrong = signoff(lines)
    d1 = wrong["K3'"] == 0
    live = json.loads((pathlib.Path(a.live) / "data" / "compliance" / "authority_signoff.json").read_text(encoding="utf-8"))
    live_open = {c: k3(live, c, AS_OF) for c in R24["CLASSES"]}
    d2 = all(live_open.values())
    lines.append(f"D2 live record under K3': {live_open}")
    wrong_g3, raised = registry_grid(lines)
    d3 = wrong_g3 == 0 and raised == 0
    real = ER.build_default_registry()
    _, blk = g3(real, AS_OF)
    expired = sorted(f"{k[0]}/{k[1]}" for k in real._records
                     if (real._traded_universe is None or k[0] in real._traded_universe)
                     and real.resolve(asset_id=k[0], venue=k[1], as_of=AS_OF).effective_status is ER.Status.EXPIRED)
    d4 = sorted(b.split(":")[0] for b in blk) == expired
    lines.append(f"D4 live registry: G3' blockers {blk}; resolve EXPIRED {expired}; G0 {real.g1_ready()}")
    lines.append(f"D1 {d1}  D2 {d2}  D3 {d3}  D4 {d4}")
    verdict = "READY: K3' and G3' hold" if (d1 and d2 and d3 and d4) else "NOT READY"
    lines.append(f"VERDICT: {verdict}")
    text = "\n".join(lines) + "\n"
    print(text, end="")
    from adaptive_apex.governance.gate_report import write_record
    write_record(text, a.out)
    return 0 if verdict.startswith("READY") else 1


if __name__ == "__main__":
    sys.exit(main())
