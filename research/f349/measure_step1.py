"""F349 step 1 (R-F349-1: CL-1169, CL-1170): each option broken alone, measured.

CL-1169: the live sign-off record (argv[1]/data/compliance/authority_signoff.json, read only)
and constructed records, judged by today's `require_authority` (K0, patched to read a temp file,
nothing written in the live tree) and by the options K1 and K2 emulated here. Each reader of the
sign-off is also run on the substring record.

CL-1170: `build_default_registry()` read in process. g1_ready() today (G0) against the expiry
reading the options would apply on a stated as_of.

Deterministic, with the as_of date given as argv[3] (S8). Writes one JSON through
gate_report.write_record to argv[2].
Run: py -3.14 research/f349/measure_step1.py <live tree> <out.json> 2026-12-21
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import t2_live_gate  # noqa: E402
from adaptive_apex.compliance.eligibility_registry import build_default_registry  # noqa: E402

CLASSES = ("spot_equity", "spot_crypto", "physical_metal", "spot_forex")


def k0(rec, cls, as_of):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "s.json"
        p.write_text(json.dumps(rec), encoding="utf-8")
        try:
            t2_live_gate.require_authority(cls, signoff_path=p)
            return "OPEN"
        except t2_live_gate.LiveGateClosed as e:
            return "CLOSED: " + str(e)[:60]


def _date(v):
    if not isinstance(v, str):
        return None
    try:
        return dt.date.fromisoformat(v.strip())
    except ValueError:
        return None


def k1(rec, cls, as_of, *, need_expiry=False):
    """Strict reading: authority a non-blank str; signed_on an ISO date not after as_of;
    classes_covered a list of str, matched exactly; revoked must be absent or False;
    expires_on, if present, an ISO date after as_of (K2: expires_on required)."""
    if not isinstance(rec.get("authority"), str) or not rec["authority"].strip():
        return "CLOSED: authority"
    s = _date(rec.get("signed_on"))
    if s is None or s > as_of:
        return "CLOSED: signed_on"
    cc = rec.get("classes_covered")
    if not isinstance(cc, list) or not all(isinstance(c, str) for c in cc):
        return "CLOSED: classes_covered not a list of names"
    if cls not in cc:
        return "CLOSED: class not covered"
    if rec.get("revoked") not in (None, False):
        return "CLOSED: revoked"
    if "expires_on" in rec or need_expiry:
        e = _date(rec.get("expires_on"))
        if e is None or e <= as_of:
            return "CLOSED: expired or no expiry"
    return "OPEN"


def k2(rec, cls, as_of):
    return k1(rec, cls, as_of, need_expiry=True)


def readers(rec, cls):
    """How each reader of the sign-off treats `rec` for `cls`, by its own expression."""
    cc = rec.get("classes_covered") or []
    return {
        "t2_live_gate.require_authority (`in` on the raw value)": cls in cc,
        "scripts/crypto_probe_run.py:117 (`in` on the raw value)": cls in (rec.get("classes_covered", [])),
        "compliance/admission.py:84 (set())": cls in set(rec.get("classes_covered", [])),
        "reporting/l_emitter.py:2200 (set())": cls in set(cc),
        "research/theme_coverage.py:458 (tuple())": cls in tuple(cc),
    }


def cl1169(live, as_of):
    real = json.loads((live / "data" / "compliance" / "authority_signoff.json").read_text(encoding="utf-8"))
    base = {"authority": "X", "signed_on": "2026-09-17", "classes_covered": ["spot_crypto"]}
    cases = {
        "live record": (real, "spot_crypto"),
        "R11 a: signed_on 'nonsense'": ({**base, "signed_on": "nonsense", "classes_covered": ["spot_equity"]}, "spot_equity"),
        "R11 b: classes_covered a STRING": ({**base, "classes_covered": "not_spot_equity_really"}, "spot_equity"),
        "R11 c: revoked true, expires_on past": ({**base, "revoked": True, "expires_on": "2026-01-01"}, "spot_crypto"),
        "signed_on in the future": ({**base, "signed_on": "2027-06-01"}, "spot_crypto"),
        "expires_on future, not revoked": ({**base, "expires_on": "2027-06-01"}, "spot_crypto"),
        "well-formed, no expires_on": (base, "spot_crypto"),
    }
    out = {}
    for name, (rec, cls) in cases.items():
        out[name] = {"class": cls, "K0": k0(rec, cls, as_of), "K1": k1(rec, cls, as_of), "K2": k2(rec, cls, as_of)}
    out["_live_per_class"] = {c: {"K0": k0(real, c, as_of), "K1": k1(real, c, as_of), "K2": k2(real, c, as_of)} for c in CLASSES}
    out["_live_keys"] = sorted(real)
    out["_readers_on_substring"] = readers(cases["R11 b: classes_covered a STRING"][0], "spot_equity")
    return out


def cl1170(as_of):
    r = build_default_registry()
    ready, blockers = r.g1_ready()
    scoped = {k: v for k, v in r._records.items()
              if r._traded_universe is None or k[0] in r._traded_universe}
    rows = {}
    for k, rec in sorted(scoped.items()):
        ans = r.resolve(asset_id=k[0], venue=k[1], as_of=as_of)
        rows["/".join(k)] = {"stored_status": rec.status.name, "expires_on": str(rec.expires_on),
                             "resolve_effective": ans.effective_status.name,
                             "may_open_new": ans.may_open_new}
    expired = [k for k, v in rows.items() if v["resolve_effective"] == "EXPIRED"]
    return {"as_of": str(as_of), "traded_universe": sorted(r._traded_universe or []),
            "G0_g1_ready": [ready, blockers], "records": rows,
            "G1_or_G3_would_block_on": expired}


def main():
    live, out, as_of = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), dt.date.fromisoformat(sys.argv[3])
    data = {"cl1169": cl1169(live, as_of), "cl1170": cl1170(as_of)}
    text = json.dumps(data, indent=1, sort_keys=True, default=str)
    from adaptive_apex.governance.gate_report import write_record
    write_record(text, out)
    print(text)


if __name__ == "__main__":
    main()
