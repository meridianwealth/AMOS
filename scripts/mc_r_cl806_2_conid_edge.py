"""R-CL806-2 gate (F207 / CL-806, session A12, 2026-12-10).

Pre-registered in research/R-CL806-2-ibkr-conid-edge-four-steps.md section 4
(commit 0c1cacf3), BEFORE this file existed. Prints to stdout only; writes no
file; reaches no network.

THE PATH, the same in both arms: the shipped `LiveIBKRAdapter.submit_order`,
built by `__new__` with a fake market whose `place_order` records the payload.
RED is the method as built (K). GREEN is C-prime: a guard here applies step 3's
rules 1 to 3, then calls the same shipped method.

    py -3.14 scripts/mc_r_cl806_2_conid_edge.py --seed N [--root LIVE_TREE]
"""
from __future__ import annotations

import argparse
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from adaptive_apex.config import load_yaml  # noqa: E402
from adaptive_apex.connectors.ibkr_state_provider import IBKRStateConfig  # noqa: E402
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter  # noqa: E402

LIVE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"

R24 = {
    "red": [
        "K (the shipped submit_order) sends HAZARDOUS requests that carry a conid "
        "(M3: at least half, every seed)",
    ],
    "green": [
        "C-prime sends 0 HAZARDOUS requests (M1) and every SAFE request with RED's "
        "payload (M2), and the production replay is unchanged (M4)",
    ],
    "same_path": "both arms call the shipped LiveIBKRAdapter.submit_order on the same "
                 "drawn request; GREEN only adds the C-prime guard in front",
    "seeds": {"fixed": [806, 20261210], "fresh": "--seed N, not a fixed seed"},
}

N_REQUESTS = 2000
CELLS = [("MAPPED", "ABSENT"), ("MAPPED", "OWN"), ("MAPPED", "OTHER"), ("MAPPED", "OFF"),
         ("UNMAPPED", "ABSENT"), ("UNMAPPED", "OTHER"), ("UNMAPPED", "OFF"),
         ("NONE", "OTHER"), ("NONE", "OFF")]
SAFE = {("MAPPED", "ABSENT"), ("MAPPED", "OWN")}


class _Market:
    def __init__(self):
        self.orders = []

    def place_order(self, account_id, order):
        self.orders.append(order)
        return [{"order_id": "1", "order_status": "Submitted"}]


class _State:
    def __init__(self):
        self.cfg = IBKRStateConfig(gateway_url="https://127.0.0.1:5000", account_id="DU0")


def _adapter(mapping):
    a = LiveIBKRAdapter.__new__(LiveIBKRAdapter)
    a.market = _Market()
    a.state = _State()
    a.symbol_to_conid = dict(mapping)
    return a


def c_prime_guard(adapter, req):
    """Step 3's C-prime, rules 1 to 3. Returns the request to send, or raises."""
    sym = req.get("symbol")
    mapped = adapter.symbol_to_conid.get(str(sym)) if sym is not None else None
    if not mapped:
        raise ValueError(f"C-prime: symbol {sym!r} is not in symbol_to_conid")
    given = req.get("conid")
    if given is not None and str(given) != str(mapped):
        raise ValueError(f"C-prime: caller conid {given} is not {sym}'s mapped {mapped}")
    out = dict(req)
    out.pop("conid", None)
    return out


def send(mapping, req, arm):
    """(sent, payload) for one request on one arm; a fresh adapter each call."""
    a = _adapter(mapping)
    try:
        r = c_prime_guard(a, req) if arm == "GREEN" else dict(req)
        a.submit_order(r)
    except ValueError:
        return False, None
    return (True, a.market.orders[-1]) if a.market.orders else (False, None)


def unmapped_t2(root, mapping):
    """The non-crypto T2 instruments the map does not resolve (measure M4's read)."""
    import json
    p = os.path.join(root, "data", "tester", "t2_status.json")
    if not os.path.exists(p):
        raise SystemExit(f"STOP: {p} absent (pre-registration: the gate stops)")
    status = json.load(open(p, encoding="utf-8")).get("status") or {}
    out = []
    for sid in status:
        m = re.match(r"HOLD-(.+)-1d$", sid) or re.match(r"BH-([A-Z]+)-\d+$", sid)
        if not m or m.group(1).endswith(".CC"):
            continue
        if m.group(1).split(".")[0] not in mapping:
            out.append(m.group(1))
    return sorted(out)


def draw(rng, mapping, unmapped):
    mapped = sorted(mapping)
    values = set(str(v) for v in mapping.values())
    cls, mode = CELLS[rng.randrange(len(CELLS))]
    req = {"side": rng.choice(["BUY", "SELL"]), "quantity": 1,
           "order_type": "MKT", "tif": "DAY"}
    sym = None
    if cls == "MAPPED":
        sym = rng.choice(mapped)
    elif cls == "UNMAPPED":
        sym = rng.choice(unmapped)
    if sym is not None:
        req["symbol"] = sym
    if mode == "OWN":
        req["conid"] = str(mapping[sym])
    elif mode == "OTHER":
        others = [s for s in mapped if s != sym]
        req["conid"] = str(mapping[rng.choice(others)])
    elif mode == "OFF":
        while True:
            c = str(rng.randint(100000000, 999999999))
            if c not in values:
                break
        req["conid"] = c
    return (cls, mode), req


def run_seed(seed, mapping, unmapped):
    rng = random.Random(seed)
    m1_sent = m2_bad = m2_n = haz_c = red_haz_c = 0
    for _ in range(N_REQUESTS):
        cell, req = draw(rng, mapping, unmapped)
        r_sent, r_pay = send(mapping, req, "RED")
        g_sent, g_pay = send(mapping, req, "GREEN")
        if cell in SAFE:
            m2_n += 1
            if not g_sent or g_pay != r_pay:
                m2_bad += 1
        else:
            if g_sent:
                m1_sent += 1
            if "conid" in req:
                haz_c += 1
                red_haz_c += int(r_sent)
    share = red_haz_c / haz_c if haz_c else 0.0
    return {"seed": seed, "M1_green_hazardous_sent": m1_sent,
            "M2_safe": m2_n, "M2_failures": m2_bad,
            "M3_red_share": round(share, 4), "M3_n": haz_c,
            "pass": m1_sent == 0 and m2_bad == 0 and m2_n > 0 and share >= 0.5}


def replay(mapping, unmapped):
    reds, greens = {}, {}
    for sym in sorted(mapping) + unmapped:
        req = {"symbol": sym, "side": "BUY", "quantity": 1, "order_type": "MKT"}
        s, p = send(mapping, req, "RED")
        if s:
            reds[sym] = p
        s, p = send(mapping, req, "GREEN")
        if s:
            greens[sym] = p
    return {"n": len(mapping) + len(unmapped), "red_sent": sorted(reds),
            "green_sent": sorted(greens), "pass": reds == greens}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--root", default=LIVE)
    a = ap.parse_args(argv)
    if a.seed in R24["seeds"]["fixed"]:
        raise SystemExit(f"--seed {a.seed} is a fixed seed; the fresh seed must not be")
    cfg = load_yaml(os.path.join(HERE, "config", "system.yaml"))
    mapping = {str(k): str(v) for k, v in
               ((cfg.get("ibkr") or {}).get("symbol_to_conid") or {}).items()}
    unmapped = unmapped_t2(a.root, mapping)
    print(f"map {sorted(mapping)}; unmapped T2 instruments {len(unmapped)}")
    ok = True
    for seed in list(R24["seeds"]["fixed"]) + [a.seed]:
        r = run_seed(seed, mapping, unmapped)
        ok &= r["pass"]
        print(r)
    rp = replay(mapping, unmapped)
    ok &= rp["pass"]
    print({"M4_replay": rp})
    print("GATE", "GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
