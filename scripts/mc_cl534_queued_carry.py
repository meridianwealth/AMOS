r"""MC gate for CL-534 (F134): the carried-decision READER grades a QUEUED carry.

    py -3.14 scripts/mc_cl534_queued_carry.py [--worlds 300] [--seed N] [--record]
    py -3.14 scripts/mc_cl534_queued_carry.py --plant-no-guard
    py -3.14 scripts/mc_cl534_queued_carry.py --plant-expire-always
    py -3.14 scripts/mc_cl534_queued_carry.py --plant-late
    py -3.14 scripts/mc_cl534_queued_carry.py --plant-early
    py -3.14 scripts/mc_cl534_queued_carry.py --plant-vanish
    py -3.14 scripts/mc_cl534_queued_carry.py --plant-blind-reader

WHAT IS UNDER TEST. `adaptive_apex/testing/pending_carry.py` — `carry_events`
and `judge` — on state ledgers and trade rows the REAL delayed twin writes
(`t1_paper.step_paper` and `step_paper_averaged`, each handed a `FillDelay`)
over seeded 15-minute worlds: a continuous venue and a session venue whose
closures make entries unfillable and carry exits overnight, the 0/1 and the
averaged engine, and worlds that switch from the next-close rule to the
delayed rule mid-life. The pre-registration
(`artifacts/mc_cl534_queued_carry/preregistration.md`, sha1 of its LF bytes in
`PREREG_SHA1`) was committed before this code (91c0a6a0).

THE ARMS. healthy; four ENGINE plants (`no_guard`, `expire_always`, `late`,
`early`), each patched into the engine and judged by I2 on worlds where it
changed a carried token's outcome; one STORE plant (`vanish`); and the READER
plant `blind_reader`, the reader as it stood at 8dc7cfa0, which grades no
queued token and must read RED on the healthy engine by I3 — CL-534's own
finding, reproduced.

A plant's AFFECTED world is found WITHOUT a second copy of the token rule: the
healthy and the planted engine run the same world, and a world is affected
where some carried token (boundary, decision bar) present in both ends in a
different place (dropped, still queued, or filled on another bar). The healthy
engine is the reference because I1 holds on it.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.testing import averaged_position as AP  # noqa: E402
from adaptive_apex.testing import pending_carry as PC  # noqa: E402
from adaptive_apex.testing import t1_paper as tp  # noqa: E402

PREREG = REPO / "artifacts" / "mc_cl534_queued_carry" / "preregistration.md"
PREREG_SHA1 = "eedd6f9de426eaed4b59b416b6b1479b2ad78226"
RECORD = REPO / "artifacts" / "mc_cl534_queued_carry" / "run_2026-11-11.json"
FIXED_SEEDS = (20261111, 534, 134)
MIN_AFFECTED = 20
MIN_ARM = 20
PLANTS = ("no_guard", "expire_always", "late", "early", "vanish", "blind_reader")
PLANT_KINDS = {"no_guard": (PC.MISSED_STALE,), "expire_always": (PC.WRONG_EXPIRY,),
               "late": (PC.MISTIMED, PC.STUCK), "early": (PC.MISTIMED,)}
BAR = dt.timedelta(minutes=15)

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["--plant-no-guard: a stale carried queue is not dropped; MISSED_STALE",
            "--plant-expire-always: a fresh carried queue is dropped; WRONG_EXPIRY",
            "--plant-late: every due instant read one bar late; MISTIMED or STUCK",
            "--plant-early: every due instant read as the decision close; MISTIMED",
            "--plant-vanish: a carried fill is removed from the trade rows; VANISHED",
            "--plant-blind-reader: the 8dc7cfa0 reader grades no queued token; I3 coverage"],
    "green": ["the healthy delayed twin on the same worlds: zero violations, zero UNVERIFIABLE (I1)"],
    "same_path": "plant and twin run the same seeded worlds through the same step functions and the same judge; only the patched engine helper, the post-processed store or the swapped reader differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}

_ORIG = {"stale": tp._carried_is_stale, "from_iso": tp._from_iso,
         "signals": tp._rule_signals, "path": AP.position_path}


def prereg_ok() -> bool:
    b = PREREG.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b).hexdigest() == PREREG_SHA1


# ------------------------------------------------------------------ worlds
def _stamp(t: dt.datetime) -> str:
    return t.strftime("%Y-%m-%d %H:%M:%S")


def world(seed: int, i: int) -> dict:
    rng = random.Random(seed * 1_000_003 + i)
    session = rng.random() < 0.35
    averaged = rng.random() < 0.3
    convert = rng.random() < 0.4
    n = rng.randint(120, 240)
    t = dt.datetime(2026, 1, 5, 14, 30, tzinfo=dt.timezone.utc)
    stamps, close_at, closure = [], {}, {}
    sessions = []                                     # (open, close) for session worlds
    if session:
        day = t.date()
        while len(stamps) < n:
            if day.weekday() < 5:
                op = dt.datetime.combine(day, dt.time(14, 30), dt.timezone.utc)
                cl = dt.datetime.combine(day, dt.time(21, 0), dt.timezone.utc)
                sessions.append((op, cl))
                b = op
                while b < cl and len(stamps) < n:
                    s = _stamp(b)
                    stamps.append(s)
                    close_at[s] = min(b + BAR, cl)
                    b += BAR
            day += dt.timedelta(days=1)
        nxt_open = {}
        for k, (op, cl) in enumerate(sessions):
            nxt_open[cl] = sessions[k + 1][0] if k + 1 < len(sessions) else None
        for s in stamps:
            st = dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)
            for op, cl in sessions:
                if op <= st < cl:
                    closure[s] = (cl, nxt_open[cl])
                    break
    else:
        while len(stamps) < n:
            s = _stamp(t)
            stamps.append(s)
            close_at[s] = t + BAR
            t += BAR
    persist = rng.uniform(0.6, 0.95)
    sig, cur = {}, rng.random() < 0.5
    tgt, cur_t = {}, rng.choice((0.0, 0.5, 1.0))
    for s in stamps:
        if rng.random() > persist:
            cur = rng.random() < 0.5
        if rng.random() > persist:
            cur_t = rng.choice((0.0, 0.5, 1.0))
        sig[s], tgt[s] = cur, cur_t
    p = rng.uniform(0.05, 0.35)
    calls, k = [], 2
    while k < n:
        calls.append((k, rng.choice((5, 15, n))))
        k += rng.randint(2, 10) if rng.random() < p else 1
    px = [100.0]
    for _ in stamps[1:]:
        px.append(px[-1] * (1 + rng.gauss(0, 0.004)))
    return {"dates": stamps, "series": list(zip(stamps, px)), "signals": sig,
            "targets": tgt, "calls": calls, "close_at": close_at,
            "closure": closure, "averaged": averaged, "convert": convert,
            "delay_s": rng.choice((600.0, 1800.0, 3600.0, 3660.0, 7200.0))}


def _delay(w: dict, window: list, on: bool) -> tp.FillDelay:
    ca = {d: w["close_at"][d] for d, _ in window}
    cz = {d: w["closure"][d] for d, _ in window if d in w["closure"]}
    return tp.FillDelay(seconds=(w["delay_s"] if on else None), basis="mc-cl534",
                        bounded=True, close_at=ca, closure=cz)


def _patch(w: dict, plant: str) -> None:
    tp._rule_signals = lambda family, params, series: {d: w["signals"][d] for d, _ in series}
    AP.position_path = lambda family, params, series: {d: w["targets"][d] for d, _ in series}
    tp._carried_is_stale = {"no_guard": lambda *a: False,
                            "expire_always": lambda *a: True}.get(plant, _ORIG["stale"])
    if plant == "late":
        tp._from_iso = lambda s: _ORIG["from_iso"](s) + BAR
    elif plant == "early":
        tp._from_iso = lambda s: _ORIG["from_iso"](s) - dt.timedelta(seconds=w["delay_s"])
    else:
        tp._from_iso = _ORIG["from_iso"]


def _unpatch() -> None:
    tp._carried_is_stale, tp._from_iso = _ORIG["stale"], _ORIG["from_iso"]
    tp._rule_signals, AP.position_path = _ORIG["signals"], _ORIG["path"]


def run_engine(w: dict, plant: str = "") -> tuple:
    """The real engine over the world's call schedule: (state rows, trade rows,
    conversion switches that carried a pending decision)."""
    step = tp.step_paper_averaged if w["averaged"] else tp.step_paper
    _patch(w, plant)
    switches = 0
    try:
        with tempfile.TemporaryDirectory() as td:
            st, te = os.path.join(td, "s.jsonl"), os.path.join(td, "t.jsonl")
            on = not w["convert"]
            third = len(w["calls"]) // 3
            for j, (k, win) in enumerate(w["calls"]):
                if not on and j >= third:
                    last = tp._read_state(st, "S-MC")
                    if last is not None and last.get("pending") is not None:
                        on, switches = True, 1
                lo = max(0, k + 1 - win)
                window = w["series"][lo:k + 1]
                step(st, te, strategy_id="S-MC", family="mc", instrument="MC.CC",
                     params={}, series=window, cost_side=0.001,
                     start_after=w["dates"][0], delay=_delay(w, window, on))
            rows = _jsonl(st)
            trades = [r for r in _jsonl(te) if r.get("shape") == "trade"]
    finally:
        _unpatch()
    return rows, trades, switches


def _jsonl(p: str) -> list:
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def fills_of(trades: list) -> dict:
    out: dict = {}
    for r in trades:
        if r.get("decision_bar"):
            out.setdefault((r["strategy_id"], r["decision_bar"]), []).append(r["decided_on"])
    return out


def judge_all(rows, trades, w, *, telemetry=True, reader=None):
    ev = (reader or PC.carry_events)(rows)
    f = fills_of(trades) if telemetry else None
    return ev, [PC.judge(e, w["dates"], close_at=w["close_at"], fills=f) for e in ev]


# ------------------------------------------------------------------ plants
def _vanish(rows: list, trades: list, w: dict) -> tuple:
    """Store plant: every carried token that filled and owed a fill loses its
    trade row, and its resuming row's trade count falls to match."""
    f = fills_of(trades)
    drop, lower = set(), {}
    for e in PC.carry_events(rows):
        if e.order is None or e.expired or e.still_queued or not e.owes_fill:
            continue
        key = (e.strategy_id, e.order.get("decision_bar"))
        if f.get(key):
            drop.add(key)
            lower[e.resumed_last] = lower.get(e.resumed_last, 0) + 1
    t2 = [r for r in trades if (r["strategy_id"], r.get("decision_bar")) not in drop]
    r2 = []
    for r in rows:
        r = dict(r)
        if r["last_date"] in lower and r.get("bar_equity"):
            r["trades_this_step"] = max(0, (r.get("trades_this_step") or 0) - lower[r["last_date"]])
        r2.append(r)
    return r2, t2, len(drop)


def blind_reader(rows):
    """The reader as committed at 8dc7cfa0: an event only from `pending`."""
    adv: dict = {}
    for r in rows:
        seq = adv.setdefault(r.get("strategy_id"), [])
        if seq and r.get("last_date") == seq[-1].get("last_date"):
            if r.get("pending_expired") and not seq[-1].get("pending_expired"):
                seq[-1] = r
            continue
        seq.append(r)
    out = []
    for sid, seq in adv.items():
        for a, b in zip(seq, seq[1:]):
            if a.get("pending") is None:
                continue
            be = b.get("bar_equity")
            out.append(PC.CarryEvent(
                strategy_id=sid, decided_after=a["last_date"], pending=a["pending"],
                held_before=bool(a.get("held")), resumed_first=(be[0][0] if be else None),
                resumed_last=b["last_date"], resumed_bars=b.get("bars_this_step"),
                trades=b.get("trades_this_step"), expired=b.get("pending_expired")))
    return out


def token_count(rows: list) -> int:
    """I3: carried tokens counted from the rows, without the reader."""
    seq = []
    for r in rows:
        if seq and r["last_date"] == seq[-1]["last_date"]:
            if r.get("pending_expired") and not seq[-1].get("pending_expired"):
                seq[-1] = r
            continue
        seq.append(r)
    n = 0
    for a, b in zip(seq, seq[1:]):
        if a.get("pending_orders"):
            n += len(a["pending_orders"])
        elif a.get("pending") is not None and "pending_orders" in b:
            n += 1
    return n


def outcomes(rows: list, trades: list) -> dict:
    """(boundary, decision bar) -> where the token ended, from the rows and the
    trade rows only."""
    f = fills_of(trades)
    out = {}
    for e in PC.carry_events(rows):
        if e.order is None:
            continue
        key = (e.decided_after, e.order.get("decision_bar"))
        if e.expired:
            out[key] = ("expired", e.expired.get("decided_after"),
                        e.expired.get("would_execute_on"))
        elif e.still_queued:
            out[key] = ("queued",)
        else:
            got = f.get((e.strategy_id, e.order.get("decision_bar")))
            out[key] = ("filled", got[0] if got else None)
    return out


def series_fresh(o: tuple, dates: list) -> bool:
    """An expiry the SERIES grades as fresh: the decision bar is in the series
    and its successor is the bar the queue would have filled on."""
    d, would = o[1], o[2]
    if d not in dates:
        return False
    i = dates.index(d)
    return i + 1 < len(dates) and dates[i + 1] == would


def affected(plant: str, healthy: dict, planted: dict, dates: list) -> bool:
    """The pre-registration's I2: a changed expiry counts only where the
    SERIES can grade it — a window-only expiry whose successor is the true
    next bar is invisible to a store-only reader (CL-412 Amendment 1).
    [First written as "every expiry whose window lacked the decision bar",
    which is wider than the registered text and read zero affected worlds for
    no_guard on all three seeds; corrected to the text, 2026-11-11.]"""
    for k in set(healthy) & set(planted):
        h, p = healthy[k], planted[k]
        if h == p:
            continue
        if plant == "no_guard" and h[0] == "expired" and series_fresh(h, dates):
            continue
        if plant == "expire_always" and p[0] == "expired" and not series_fresh(p, dates):
            continue
        return True
    return False


# ------------------------------------------------------------------ the gate
def run_seed(seed: int, worlds: int, plant: str = "") -> dict:
    inv = {k: True for k in ("I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8")}
    tot = {v: 0 for v in PC.VERDICTS}
    queued_fresh = queued_expired = 0
    aff = det = van_need = van_hit = fb_need = fb_hit = switches = 0
    first25 = []
    for i in range(worlds):
        w = world(seed, i)
        rows, trades, sw = run_engine(w)
        switches += sw
        reader = blind_reader if plant == "blind_reader" else None
        ev, vs = judge_all(rows, trades, w, reader=reader)
        if len(vs) != len(ev) or any(v not in PC.VERDICTS for v in vs):
            inv["I4"] = False
        for e, v in zip(ev, vs):
            tot[v] += 1
            if e.order is not None and v == PC.FRESH_CONSUMED:
                queued_fresh += 1
            if e.order is not None and v == PC.EXPIRED_STALE:
                queued_expired += 1
        if any(v in PC.VIOLATIONS or v == PC.UNVERIFIABLE for v in vs):
            inv["I1"] = False
            if sw:
                inv["I8"] = False
        if sum(1 for e in ev if e.order is not None) != token_count(rows):
            inv["I3"] = False
        if i < 25:
            first25.append(vs)
        if plant in PLANT_KINDS:
            prow, ptr, _ = run_engine(w, plant)
            _, pv = judge_all(prow, ptr, w)
            if any(x in PC.VIOLATIONS for x in pv):
                inv["I1"] = False
            if affected(plant, outcomes(rows, trades), outcomes(prow, ptr), w["dates"]):
                aff += 1
                if any(x in PLANT_KINDS[plant] for x in pv):
                    det += 1
                else:
                    inv["I2"] = False
        if plant == "vanish":
            vrows, vtr, dropped = _vanish(rows, trades, w)
            if dropped:
                van_need += 1
                _, pv = judge_all(vrows, vtr, w)
                if PC.VANISHED in pv:
                    van_hit += 1
                    inv["I1"] = False
                else:
                    inv["I7"] = False
                fev, fv = judge_all(vrows, vtr, w, telemetry=False)
                short = any(e.order is not None and e.owes_fill and not e.expired
                            and (e.trades or 0) < (e.fills_owed or 0) for e in fev)
                if short:
                    fb_need += 1
                    if PC.VANISHED in fv:
                        fb_hit += 1
                    else:
                        inv["I7"] = False
    if plant in PLANT_KINDS and aff < MIN_AFFECTED:
        inv["I2"] = False
    if tot[PC.CARRIED_ON] < MIN_ARM or queued_fresh < MIN_ARM or queued_expired < MIN_ARM:
        inv["I5"] = False
    if switches < MIN_ARM:
        inv["I8"] = False
    again = []
    for i in range(min(25, worlds)):
        w = world(seed, i)
        r, t, _ = run_engine(w)
        again.append(judge_all(r, t, w, reader=(blind_reader if plant == "blind_reader" else None))[1])
    inv["I6"] = again == first25
    return {"seed": seed, "worlds": worlds, "invariants": inv, "verdicts": tot,
            "queued_fresh_consumed": queued_fresh, "queued_expired_stale": queued_expired,
            "conversion_switches_with_pending": switches, "plant": plant or None,
            "affected_worlds": aff, "detected_worlds": det,
            "vanish_worlds": van_need, "vanish_detected": van_hit,
            "fallback_short_worlds": fb_need, "fallback_detected": fb_hit}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p.replace('_', '-')}", action="store_true")
    a = ap.parse_args(argv)
    if not prereg_ok():
        print("REFUSED: the pre-registration does not hash to PREREG_SHA1")
        return 2
    plants = [p for p in PLANTS if getattr(a, f"plant_{p}")]
    plant = plants[0] if plants else ""
    seeds = [a.seed] if a.seed is not None else list(FIXED_SEEDS)
    results = [run_seed(s, a.worlds, plant) for s in seeds]
    green = all(all(r["invariants"].values()) for r in results)
    n_inv = sum(len(r["invariants"]) for r in results)
    n_ok = sum(sum(r["invariants"].values()) for r in results)
    verdict = "GREEN" if green else "RED"
    head = (f"{verdict} — {n_ok} of {n_inv} invariant checks over {len(seeds)} seed(s), "
            f"{a.worlds} worlds each, plant={plant or 'none (healthy twin)'}")
    print(head)
    for r in results:
        print(json.dumps(r, sort_keys=True))
    if a.record and not plant:
        text = json.dumps({"verdict": head, "prereg_sha1": PREREG_SHA1, "results": results},
                          indent=1, sort_keys=True)
        print(gate_report.write_record(text, RECORD))
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
