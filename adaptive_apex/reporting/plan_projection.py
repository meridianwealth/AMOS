"""The signed plan, READ — what the emitter carries as `plan` (CR-033).

Charter build order B-036 (2026-09-19; research/R-B036-plan.md). THE GAP,
NAMED (R3): "Sign this plan" filed a free-text sentence; the deposit and
appetite lived only on one screen for one session; nothing read them
back. What this does that no check requires: a plan is a BOUNDED standing
authorisation (charter law 9) — expiry required, fails closed after it;
revocable by a reversal record citing its id (law 6); an out-of-bounds or
unbounded record is REFUSED in words and the previous valid plan stays in
force; the per-class "may use" arithmetic is done here, once, from the
emitted envelopes (CR-019's own rule), never by the page.

Reads the charter's append-only inputs ledger (object `appetite/envelope`,
payload a JSON string). Observer only: under reporting/, imports nothing
from the loops. `now` is threaded (expiry is a comparison; the caller owns
the clock).
"""

from __future__ import annotations

import json
import math
import os
from typing import Optional

from adaptive_apex.reporting.runs_projection import read_rows

OBJECT = "appetite/envelope"
KIND = "plan"
KIND_REVOKE = "plan_revoke"
VERSION = 1

#: Bounds — the page's own cap on the deposit dial (10,000) and the
#: appetite table's range; a priori, stated (R1). The READER owns them.
BOUNDS = {"deposit_gbp_month": (0, 10_000), "use_frac": (0.0, 1.0),
          "stop_dd": (0.0, 0.5), "slots": (1, 8)}


def inputs_ledger_path(charter_root: str) -> str:
    return os.path.join(charter_root, "state", "inputs.jsonl")


def _parse_iso(s) -> Optional[float]:
    if not isinstance(s, str) or not s:
        return None
    import datetime as _dt
    txt = s.strip()
    if txt.endswith("Z"):
        txt = txt[:-1] + "+00:00"
    try:
        d = _dt.datetime.fromisoformat(txt)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=_dt.timezone.utc)
    return d.timestamp()


def validate(record: dict) -> tuple:
    """(plan dict, None) or (None, reason). A reason is a sentence."""
    if not isinstance(record, dict) or record.get("object") != OBJECT:
        return None, "not an appetite/envelope record"
    raw = record.get("payload")
    try:
        p = json.loads(raw) if isinstance(raw, str) else None
    except json.JSONDecodeError:
        p = None
    if not isinstance(p, dict):
        return None, "payload is not a JSON plan (a free-text sentence?)"
    if p.get("kind") == KIND_REVOKE:
        if not isinstance(p.get("revokes"), str) or not p["revokes"]:
            return None, "plan_revoke names no plan id"
        return {"kind": KIND_REVOKE, "revokes": p["revokes"],
                "id": str(record.get("id"))}, None
    if p.get("kind") != KIND or p.get("v") != VERSION:
        return None, f"kind/v not plan/{VERSION}"
    out = {"kind": KIND, "id": str(record.get("id")),
           "signed_at": record.get("ts"), "requester": record.get("requester"),
           "sim": bool(record.get("sim")),
           "appetite": str(p.get("appetite") or ""),
           "basis": str(p.get("basis") or "")[:160],
           "supersedes": p.get("supersedes")}
    for k, (lo, hi) in BOUNDS.items():
        v = p.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return None, f"{k} missing or not a number"
        if not (lo <= v <= hi) or (k in ("use_frac", "stop_dd") and v <= 0):
            return None, f"{k}={v} outside [{lo}, {hi}]" + \
                (" (must be > 0)" if k in ("use_frac", "stop_dd") else "")
        out[k] = v
    exp = _parse_iso(p.get("valid_until"))
    if exp is None:
        return None, ("no parseable valid_until — an unbounded standing "
                      "authorisation is refused (charter law 9)")
    out["valid_until"] = p["valid_until"]
    out["expires"] = exp
    if not out["appetite"]:
        return None, "appetite unnamed"
    return out, None


def fold(rows: list, now: float) -> dict:
    """The effective plan from the ledger rows alone plus `now`.
    Deterministic. Returns {state, plan, refused, revoked_ids}."""
    plans, revokes, refused = [], set(), []
    for r in rows:
        if not isinstance(r, dict) or r.get("object") != OBJECT:
            continue
        v, why = validate(r)
        if v is None:
            refused.append({"id": str(r.get("id")), "why": why})
            continue
        if v["kind"] == KIND_REVOKE:
            revokes.add(v["revokes"])
        else:
            plans.append(v)
    state, plan = "none", None
    for p in reversed(plans):               # newest first
        if p["id"] in revokes:
            if state == "none":
                state, plan = "revoked", p
            continue
        if p["expires"] < now:
            if state in ("none", "revoked"):
                state, plan = "expired", p
            continue
        state, plan = "signed", p
        break
    return {"state": state, "plan": plan, "refused": refused[-5:],
            "revoked_ids": sorted(revokes)}


def caps_from(envelopes: Optional[list], use_frac: Optional[float]) -> list:
    """ceiling × use_frac where the T2 gate says open (C7), else 0 — the
    server's arithmetic, once."""
    out = []
    for e in envelopes or []:
        if not isinstance(e, dict):
            continue
        st = str(e.get("st") or "gated")
        ceiling = e.get("ceiling") if isinstance(e.get("ceiling"), (int, float)) else None
        may = (round(ceiling * use_frac, 2)
               if st == "open" and ceiling is not None and use_frac else 0)
        out.append({"cls": str(e.get("cls") or "class"), "st": st,
                    "ceiling": ceiling, "may_use": may})
    return out


def project(charter_root: str, *, now: float,
            envelopes: Optional[list] = None,
            money: Optional[dict] = None) -> dict:
    """What the emitter carries as `plan`."""
    rows, torn = read_rows(inputs_ledger_path(charter_root))
    f = fold(rows, now)
    p = f["plan"]
    out = {"state": f["state"], "id": p["id"] if p else None,
           "signed_at": p["signed_at"] if p else None,
           "valid_until": p["valid_until"] if p else None,
           "deposit_gbp_month": p["deposit_gbp_month"] if p else None,
           "appetite": p["appetite"] if p else None,
           "use_frac": p["use_frac"] if p else None,
           "stop_dd": p["stop_dd"] if p else None,
           "slots": p["slots"] if p else None,
           "basis": p["basis"] if p else None,
           "sim": bool(p["sim"]) if p else False,
           "refused": f["refused"],
           "caps": caps_from(envelopes, p["use_frac"] if (p and f["state"] == "signed") else None),
           "road_months_certain": None,
           "consumers": "read by the money page (road, caps) — no allocator "
                        "reads it yet: nothing is allocated (A4)"}
    if f["state"] == "signed":
        out["note"] = (f"plan {p['id']} in force until {p['valid_until']} — "
                       f"£{p['deposit_gbp_month']:,.0f}/month, "
                       f"{p['appetite']} ({p['use_frac']:.0%} of each earned cap)")
        goal = (money or {}).get("goal")
        total = (money or {}).get("total")
        if isinstance(goal, (int, float)) and isinstance(total, (int, float)) \
                and p["deposit_gbp_month"] > 0 and goal > total:
            out["road_months_certain"] = int(math.ceil((goal - total) /
                                                       p["deposit_gbp_month"]))
    elif f["state"] == "expired":
        out["note"] = (f"plan {p['id']} EXPIRED at {p['valid_until']} — "
                       "fail closed; sign a new one")
    elif f["state"] == "revoked":
        out["note"] = f"plan {p['id']} REVOKED — no plan in force"
    else:
        out["note"] = ("no plan signed — the dials on the money page are an "
                       "unsigned proposal until you sign one")
    if torn:
        out["note"] += " · inputs ledger has a torn line, reported"
    return out
