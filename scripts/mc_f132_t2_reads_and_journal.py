"""MC gate for F132 (CL-522, CL-524), 2026-11-04: the T2 station parses each
store ONCE while it is unchanged, and its order path writes the one order-event
journal the delay measurement reads.

    py -3.14 scripts/mc_f132_t2_reads_and_journal.py                # the gate, fixed seeds
    py -3.14 scripts/mc_f132_t2_reads_and_journal.py --seed N       # plus a fresh seed
    py -3.14 scripts/mc_f132_t2_reads_and_journal.py --plant-NAME   # a plant; RED is success
    py -3.14 scripts/mc_f132_t2_reads_and_journal.py --record       # the dated record

THE GAPS (R3).
  CL-522: every per-strategy reader in `scripts/t2_live_run.py` re-read and
  re-parsed the whole telemetry store; profiled on 2026-11-04 that was about
  68 of the 77 s a T2 run took, and it grows with the store.
  CL-524: the T2 order path wrote only its own `live_orders.jsonl` row, with no
  decision price, no bar close and no client id, and never the order-event
  journal that `runtime/execution_delay` reads, so no fill it produced could
  ever count toward the measured delay R-CL517-2 (iv) waits on.

PRE-REGISTERED, before the first run (research/R-F132-t2-reads-and-journal.md
section "Simulation"). Two kinds of world, each seeded.

READ WORLDS: a telemetry store of S ~ U{3..40} strategies (a fifth multi-leg,
keyed `sid|leg`), R ~ U{50..3000} rows of shapes trade / period / exposure /
bucket_fields, a trade's fills with and without `qty`, blank lines, and a
`since` drawn per strategy. The REAL readers run against an ORACLE: the
pre-F132 per-call parse, copied verbatim below.
  R1 EQUAL   every reader returns exactly what the oracle returns, every strategy
  R2 FRESH   after rows are appended between two calls, the reader returns what
             the oracle returns on the grown file
  R3 ONCE    over a T2-shaped run (every strategy's fills and quantities, then
             a budget's state and exposure reads) an unchanged store is read
             from disk ONCE

ORDER WORLDS: the REAL `_live_order_held` (the CL-479 session resolver, the
router, the journal) on a 24/7 crypto leg, with a fake venue whose answer is
drawn from: ack with the fill in the submit result; ack and the fill on a later
status read; ack and no fill until settlement, which then FILLS or ends
unfilled; a PERMANENT, TRANSIENT or AMBIGUOUS refusal raised by the submit;
and, with probability 0.1, a journal that cannot write. Venue fill times are
given or withheld at random.
  J1 WRITE-AHEAD  at every submit, the journal already holds that order's
                  SUBMIT_INTENT (the fake venue reads the file when called)
  J2 NO INTENT, NO ORDER  a journal that cannot write means no submit, REFUSED
  J3 ANSWERED     each intent is answered by exactly the kind its outcome is:
                  ACK, REFUSED (permanent, transient) or UNKNOWN (ambiguous)
  J4 MEASURABLE   every filled order is a `runtime/execution_delay` leg with
                  its bar close, its decision price and its venue fill time
                  (or UNTIMED where the venue gave none), and bar close to fill
                  is that fill minus that close
  J5 CENSORED     an order ended unfilled is a leg that never filled
  J7 NO DOUBLE    after a submit whose answer was lost, the same strategy's next
                  order is not sent; another strategy's is (added 2026-11-04,
                  with the hold, before the first GREEN was recorded)
  J6 COST ROW     the `live_orders.jsonl` row equals what the code before F132
                  wrote in the same world, but for the order's client id and
                  the fill block's venue time

DECISION RULE: adopt as built iff R1-R3 and J1-J6 hold on every world of the
fixed seeds (and the fresh seed when given), and each plant turns its
invariant RED: stale-memo (R2), per-call (R3), send-before-intent (J1),
no-bar (J4), drop-fill (J4), forming-bar (J4), and, added 2026-11-04 so that no
clause stands unplanted: drop-tail (R1), silent-journal (J2), unknown-as-refused
(J3), miss-as-fill (J5), cost-row (J6), double-send (J7).

AMENDED 2026-11-04, after the first run and BEFORE any adoption (recorded in
the research note): the first run read J4 RED on 95 worlds, a defect of the
BUILD, not the gate: the decision bar was the newest row dated on or before
the day, which on a 24/7 leg is today's bar, still forming, whose close comes
AFTER the send. The build now takes the newest bar CLOSED by the send time;
J4's oracle computes that bar independently (`oracle_bar`), the fake venue's
fill times follow the send, sends range over three days, and the defect is
kept as the plant forming-bar.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile
import types

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import t2_live_run as t2  # noqa: E402
from adaptive_apex.execution import venue_errors  # noqa: E402
from adaptive_apex.runtime import execution_delay as ed  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402

OUT = REPO / "artifacts" / "mc_f132_t2_reads_and_journal"
FIXED_SEEDS = (132, 522, 524)
N_READ, N_ORDER = 60, 120
PLANTS = ("stale-memo", "per-call", "send-before-intent", "no-bar", "drop-fill",
          "forming-bar", "drop-tail", "silent-journal", "unknown-as-refused",
          "miss-as-fill", "cost-row", "double-send")
INSTRUMENT = "BTC-USD.CC"       # a 24/7 leg: the session resolver never refuses it
VENUE = "kraken"

# CL-595 (2026-11-11, F132's second fold): the gate's two inputs from outside
# its commit are FROZEN beside it, so it runs in either lane of the sealed
# suite. Before, the order world and the oracle read the live cache file
# `data/cache/BTC-USD_CC_daily.csv` (absent from the hermetic lane) and J6
# read the pre-F132 runner with `git show 87d58a96:` (unanswerable in the live
# lane's export, which carries no history, so the head module compiled empty).
# The BTC slice is the live cache's rows 2026-10-20..2026-11-06 as they stood
# on 2026-11-11 (the order world sends on 2026-11-02..04 and the decision bar
# looks back five rows); the head source is that commit's file byte for byte,
# pinned by the sha256 of its text with line endings normalised (the checkout
# converts them: core.autocrlf), and checked against git where history exists.
FIXTURES = REPO / "scripts" / "fixtures" / "mc_f132"
#: a read-only repository root holding only the slice, so the shipped
#: `_decision_bar` reads it in place and the gate writes nothing to stage it
CACHE_ROOT = FIXTURES / "root"
CACHE_SLICE = CACHE_ROOT / "data" / "cache" / "BTC-USD_CC_daily.csv"
HEAD_SOURCE = FIXTURES / "t2_live_run_87d58a96.py.txt"
HEAD_COMMIT = "87d58a96"
HEAD_SHA256 = "fc4aeaf0391a755ad7a672f13d09c1dafef218be3abd202b92774c34473f012a"


# ------------------------------------------------------------------ the oracle
# The readers as they stood before F132 (scripts/t2_live_run.py at 87d58a96),
# copied verbatim but for the path argument.

def oracle_fills(path, sid, since=None):
    out = []
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("strategy_id") != sid or row.get("shape") != "trade":
            continue
        if since and str(row.get("decided_on") or "")[:10] < since:
            continue
        sf = row.get("shortfall") or {}
        parts = 0.0
        for name in ("explicit", "implicit"):
            v = sf.get(name)
            if isinstance(v, (int, float)):
                parts += float(v)
        if row.get("fills"):
            out.append(parts)
    return out


def oracle_qtys(path, sid, since=None):
    out = []
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("strategy_id") != sid or row.get("shape") != "trade":
            continue
        if since and str(row.get("decided_on") or "")[:10] < since:
            continue
        if row.get("fills"):
            out.append(float(sum(float(f.get("qty", 1.0)) for f in row["fills"])))
    return out


def oracle_fee_dates(path, keys):
    fills = []
    for _line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if '"trade"' not in _line:
            continue
        _r = json.loads(_line)
        if (_r.get("shape") == "trade" and _r.get("stage") == "T1"
                and _r.get("strategy_id") in keys and _r.get("fills")):
            fills.append(str(_r.get("decided_on") or "")[:10])
    return fills


def oracle_all(path):
    return [json.loads(l) for l in
            pathlib.Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def oracle_bar(instrument, on, send_epoch):
    """The decision bar, independently: of every cached daily bar dated on or
    before `on`, the one with the LATEST ruled close at or before the send."""
    import csv
    import datetime as dt
    from adaptive_apex.series.series_clock import anchor_close_utc
    safe = instrument.replace("/", "-").replace(".", "_")
    best = (None, None, None)
    assert safe == "BTC-USD_CC", f"the frozen slice is BTC-USD.CC's, not {instrument}"
    with open(CACHE_SLICE, encoding="utf-8") as fh:
        rows = list(csv.reader(fh))[1:]
    for r in rows:
        if r and r[0][:10] <= on:
            c = anchor_close_utc(instrument, dt.date.fromisoformat(r[0][:10])).timestamp()
            if c <= send_epoch and (best[2] is None or c > best[2]):
                best = (r[0][:10], float(r[1]), c)
    return best


def new_fee_dates(path, keys):
    """The budget's fixed-fee read as F132 runs it, over `_jsonl_rows`."""
    return [str(r.get("decided_on") or "")[:10] for r in t2._jsonl_rows(path)
            if r.get("shape") == "trade" and r.get("stage") == "T1"
            and r.get("strategy_id") in keys and r.get("fills")]


# ----------------------------------------------------------------- read worlds

def _row(rng, sids):
    sid = rng.choice(sids)
    shape = rng.choices(["trade", "period", "exposure", "bucket_fields"], [3, 4, 1, 1])[0]
    day = f"2026-{rng.randint(9, 11):02d}-{rng.randint(1, 28):02d}"
    r = {"shape": shape, "strategy_id": sid, "decided_on": day, "stage": rng.choice(["T1", "T2"])}
    if shape == "trade":
        r["shortfall"] = {"delay": rng.uniform(-20, 20), "explicit": rng.uniform(0, 90),
                          "implicit": rng.choice([{"not_applicable": "x"}, rng.uniform(0, 5)])}
        if rng.random() < 0.85:
            r["fills"] = [({"px": 1.0, "qty": rng.choice([0.25, 0.5, 1.0])}
                           if rng.random() < 0.3 else {"px": 1.0})
                          for _ in range(rng.randint(1, 2))]
    elif shape in ("period", "exposure"):
        r["exposure"] = {"status": rng.choice(["ACTIVE", "QUIET", "STALE", "BLOCKED"])}
    return r


def _write(path, rows, rng, mode="w"):
    with open(path, mode, encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
            if rng.random() < 0.02:
                fh.write("\n")


@contextlib.contextmanager
def _read_plant(plant):
    """Install a read plant on the shipped module for the block."""
    orig = t2._jsonl_rows
    if plant == "stale-memo":
        memo = {}

        def stale(path):                         # keyed on the path alone
            k = str(path)
            if k not in memo:
                memo[k] = orig.__wrapped__(path) if hasattr(orig, "__wrapped__") else \
                    oracle_all(path)
            return memo[k]
        t2._jsonl_rows = stale
    elif plant == "per-call":
        t2._jsonl_rows = lambda path: (oracle_all(path)
                                       if pathlib.Path(path).exists() else [])
    elif plant == "drop-tail":
        t2._jsonl_rows = lambda path: orig(path)[:-1]
    try:
        yield
    finally:
        t2._jsonl_rows = orig


def read_world(rng, tmp, plant):
    t2._ROWS.clear()
    s = rng.randint(3, 40)
    base = [f"S-BG-{rng.randint(1000, 9999)}" for _ in range(s)]
    sids = base + [f"{b}|LEG{j}" for b in base[: max(1, s // 5)] for j in (1, 2)]
    tel = pathlib.Path(tmp) / "telemetry.jsonl"
    _write(tel, [_row(rng, sids) for _ in range(rng.randint(50, 3000))], rng)
    old_tel = t2.TELEMETRY
    t2.TELEMETRY = tel
    reads = {"n": 0}
    real_read = pathlib.Path.read_text

    def counting(self, *a, **k):
        if os.path.normcase(str(self)) == os.path.normcase(str(tel)):
            reads["n"] += 1
        return real_read(self, *a, **k)
    ok = {"R1": True, "R2": True, "R3": True}
    try:
        with _read_plant(plant):
            pathlib.Path.read_text = counting
            try:
                sinces = {sid: (f"2026-10-{rng.randint(1, 28):02d}" if rng.random() < 0.3 else None)
                          for sid in base}
                got = {sid: (t2._paper_fills_bps(sid, since=sinces[sid]),
                             t2._paper_fill_qtys(sid, since=sinces[sid])) for sid in base}
                keys = {k for k in sids if k.startswith(base[0])}
                fee = new_fee_dates(tel, keys)
                rows = t2._jsonl_rows(tel)
            finally:
                pathlib.Path.read_text = real_read
            if reads["n"] != 1:
                ok["R3"] = False
            for sid in base:
                want = (oracle_fills(tel, sid, sinces[sid]), oracle_qtys(tel, sid, sinces[sid]))
                if got[sid] != want:
                    ok["R1"] = False
            if fee != oracle_fee_dates(tel, keys) or rows != oracle_all(tel):
                ok["R1"] = False
            # R2: grow the file, then read again
            _write(tel, [_row(rng, sids) for _ in range(rng.randint(1, 200))], rng, mode="a")
            for sid in base[:5]:
                if (t2._paper_fills_bps(sid) != oracle_fills(tel, sid)
                        or t2._paper_fill_qtys(sid) != oracle_qtys(tel, sid)):
                    ok["R2"] = False
    finally:
        t2.TELEMETRY = old_tel
        t2._ROWS.clear()
    return ok


# ---------------------------------------------------------------- order worlds

class _Ambiguous(Exception):
    pass


class FakeVenue:
    """A venue whose answer is drawn per world. It reads the journal file the
    moment it is asked to submit, so J1 is checked at the real instant."""

    def __init__(self, rng, journal_path, outcome, send_epoch=1793750000.0):
        self.rng, self.jp, self.outcome = rng, journal_path, outcome
        self.submitted = []
        self.intent_on_disk_at_submit = None
        self.fill_time = (send_epoch + rng.randint(1, 600)) if rng.random() < 0.7 else None
        self.price = 70000.0 * (1 + rng.uniform(-0.01, 0.01))
        self.settle_as = rng.choice(["FILLED", "MISS"])

    def connect(self):
        return {"ok": True}

    def get_latest_market_event(self, instrument):
        return {"last": self.price, "bid": self.price * 0.9999, "ask": self.price * 1.0001}

    # Dated note, 2026-12-22 (F268 / CL-1501, session A3,
    # research/R-F268-account-cash.md): the senders now read the account's
    # cash and holdings before an entry (T-R9), and an account that cannot be
    # read refuses. This venue had no account; it is given one that covers
    # every order it is sent, in both venues' shapes. A world, not a criterion.
    def get_account_snapshot(self):
        return {"balances": {"ZUSD": 1e12, "ZGBP": 1e12}, "held": {}, "basis": "BalanceEx",
                "cash": 1e12, "currency": "GBP"}

    def get_open_positions(self):
        return []

    def submit_order(self, order):
        rows = oel.read(str(self.jp)).rows
        self.intent_on_disk_at_submit = any(
            r.get("kind") == "SUBMIT_INTENT"
            and r.get("client_order_id") == order.get("client_order_id") for r in rows)
        self.submitted.append(order)
        from adaptive_apex.execution.venue_errors import kraken_error
        if self.outcome == "permanent":
            raise kraken_error(["EOrder:Insufficient funds"], "submit")
        if self.outcome == "transient":
            raise kraken_error(["EAPI:Rate limit exceeded"], "submit")
        if self.outcome == "ambiguous":
            raise TimeoutError("the submit's answer was lost")
        res = {"order_id": f"O{self.rng.randint(10**6, 10**7)}", "status": "OPEN"}
        if self.outcome == "fill-in-submit":
            res.update(self._fill())
        return res

    def _fill(self):
        f = {"filled": True, "filled_quantity": 0.0003, "avg_fill_price": self.price,
             "fee": 0.01, "status": "CLOSED"}
        if self.fill_time is not None:
            f["close_time"] = self.fill_time
        return f

    def get_order_status(self, oid):
        if self.outcome == "fill-on-status":
            return self._fill()
        if self.outcome == "settle-later" and getattr(self, "settling", False):
            if self.settle_as == "FILLED":
                return self._fill()
            return {"status": "CANCELED", "lifecycle": "terminal"}
        return {"status": "OPEN"}


class _BrokenJournal:
    def append(self, *a, **k):
        raise OSError("disk refused the write")


class _SilentJournal:
    """Plant silent-journal: a write that fails and says nothing."""

    def append(self, *a, **k):
        return {}


class _LateJournal:
    """Plant send-before-intent: the intent lands only with the NEXT row."""

    def __init__(self, inner):
        self.inner, self.held = inner, None

    def append(self, kind, **f):
        if kind == "SUBMIT_INTENT":
            self.held = f
            return {}
        if self.held is not None:
            h, self.held = self.held, None
            self.inner.append("SUBMIT_INTENT", **h)
        return self.inner.append(kind, **f)


def head_source() -> str:
    """The pre-F132 runner's text, from the frozen copy, refused unless it
    matches its pin (CL-595: never an empty compile)."""
    import hashlib
    # `read_text` opens in universal-newline mode, so a CRLF checkout reads as LF
    src = HEAD_SOURCE.read_text(encoding="utf-8")
    got = hashlib.sha256(src.encode("utf-8")).hexdigest()
    if got != HEAD_SHA256:
        raise RuntimeError(f"{HEAD_SOURCE.name}: sha256 {got} is not the pin {HEAD_SHA256}")
    return src


def _head_module():
    """`scripts/t2_live_run.py` as committed BEFORE F132, for J6."""
    src = head_source()
    m = types.ModuleType("t2_head")
    m.__file__ = str(REPO / "scripts" / "t2_live_run.py")
    exec(compile(src, m.__file__, "exec"), m.__dict__)
    return m


def order_world(rng, tmp, plant, head):
    import datetime as dt
    from adaptive_apex.execution.live_order_router import LiveOrderRouter
    outcome = rng.choice(["fill-in-submit", "fill-on-status", "settle-later",
                          "permanent", "transient", "ambiguous"])
    broken = rng.random() < 0.1
    tmp = pathlib.Path(tmp)
    jp = tmp / "order_events.jsonl"
    for p in (jp, tmp / "live_orders.jsonl", tmp / "live_orders_head.jsonl"):
        if p.exists():
            p.unlink()
    send = dt.datetime(2026, 11, rng.randint(2, 4), rng.randint(0, 23), rng.randint(0, 59),
                       tzinfo=dt.timezone.utc)
    as_of = send.date().isoformat()
    venue = FakeVenue(rng, jp, outcome, send.timestamp())
    # Dated note, 2026-12-22 (F268 / CL-1372, session A3,
    # research/R-F268-quote-grade-and-collar.md): the world's venue quoted
    # 70,000 +/- 1% while every decision bar of the frozen slice reads 75,700
    # to 80,400, so every order world planted a quote about 10% BELOW its
    # decision price, CL-1372's defect, and J6 compared the row with code that
    # sized from that quote. The quote is now drawn from the same +/- 1% at or
    # ABOVE the world's own decision bar (no extra draw, so every world's
    # other draws are unchanged); with no bar it stays as drawn. A world, not
    # a criterion: J1-J7 and every plant are unchanged.
    _wb = oracle_bar(INSTRUMENT, as_of, send.timestamp())[1]
    if _wb:
        venue.price = float(_wb) * (1 + abs(venue.price / 70000.0 - 1))
    journal = _BrokenJournal() if broken else oel.OrderEventLog(str(jp), clock=lambda: 1793750000.0,
                                                               run_id="mc")
    if plant == "send-before-intent" and not broken:
        journal = _LateJournal(journal)
    if plant == "silent-journal" and broken:
        journal = _SilentJournal()
    saved = (t2.LIVE_ORDERS, t2._await_fill, t2._decision_bar, t2._journal_fill)
    saved_repo = t2.REPO
    # CL-595: `_decision_bar` reads REPO/data/cache; inside the order world it
    # reads the frozen slice in place under CACHE_ROOT, which the held order
    # path never writes: `LIVE_ORDERS`, its one REPO-derived write, is
    # redirected to the world's temp folder below.
    t2.REPO = CACHE_ROOT
    saved2 = (t2._fill_block, t2._reference_quote, venue_errors.refusal_of)
    if plant == "unknown-as-refused":
        _rf = venue_errors.refusal_of

        def _all_permanent(exc):
            got = _rf(exc)
            return venue_errors.Refusal(venue_errors.RejectionClass.PERMANENT, got.codes,
                                        False, got.detail)
        venue_errors.refusal_of = _all_permanent
    if plant == "miss-as-fill":
        _fb = t2._fill_block
        t2._fill_block = lambda st: ({"filled": True, "avg_fill_price": 1.0, "filled_quantity": 1.0,
                                      "fee": 0.0, "status": "X"}
                                     if st.get("lifecycle") == "terminal" else _fb(st))
    if plant == "cost-row":
        t2._reference_quote = lambda event: (1.0, "planted")
    orig_wait = t2._await_fill
    t2.LIVE_ORDERS = tmp / "live_orders.jsonl"
    # Dated note, 2026-12-24 (F268 / CL-1118, session A3, research/R-F268-pilot-quantity.md):
    # a live pilot is now sized at the cached GBP cross on or before the decision day and
    # refused by name where none is cached; the frozen slice carries none. The world is given
    # GBPUSD AT PARITY, so every quantity, and J6's row against the code before F132, is
    # unchanged. A world, not a criterion: J1-J7 and every plant are unchanged. The cross
    # reader is answered in memory (no file is written), dated the decision day itself.
    from adaptive_apex.testing import budget_estimator as _be
    from adaptive_apex.runtime.sizing import FxRate as _Fx
    saved_fx = _be.cached_gbp_rate
    _be.cached_gbp_rate = lambda ccy, *, on, cache_dir: (
        _Fx(pair=f"{ccy}/GBP", rate=1.0, as_of=str(on)[:10]), "the order world's parity cross")
    t2._await_fill = lambda a, r: orig_wait(a, r, wait_s=0.0, sleep=lambda s: None)
    if plant == "no-bar":
        t2._decision_bar = lambda i, on, at_epoch=None: (None, None, None)
    if plant == "forming-bar":
        _db = saved[2]
        t2._decision_bar = lambda i, on, at_epoch=None: _db(i, on)
    if plant == "drop-fill":
        t2._journal_fill = lambda *a, **k: None
    try:
        st = t2._live_order_held(lambda v, c: venue, LiveOrderRouter, VENUE, INSTRUMENT,
                                 25.0, "S-BG-0001", as_of, send_time=send,
                                 journal=journal)
        if outcome == "settle-later" and venue.submitted:
            venue.settling = True
            rows = [json.loads(l) for l in t2.LIVE_ORDERS.read_text(encoding="utf-8").splitlines()]
            t2._settle_held(venue, rows, "2026-11-05",
                            journal=None if broken else oel.OrderEventLog(str(jp), clock=lambda: 1793760000.0))
        bar = oracle_bar(INSTRUMENT, as_of, send.timestamp())
        # J7: the next decision, same strategy, after a submit whose answer was
        # lost. Another strategy on the same journal is never held by it.
        again, other = None, None
        if outcome == "ambiguous" and not broken:
            real = oel.unanswered_intents
            from adaptive_apex.runtime import pilot_book as _pb
            real_book = _pb.refusal
            if plant == "double-send":
                oel.unanswered_intents = lambda rows: []
                # Dated note, 2026-12-21 (F268 / CL-1187, session A3,
                # research/R-F268-pilot-book.md): the live pilot book also counts an
                # unanswered order as WORKING, so J7 now has two guards; the plant
                # removes both, or it plants nothing. J7's criterion is unchanged.
                _pb.refusal = lambda *a, **k: None
            try:
                v3, v4 = (FakeVenue(rng, jp, "fill-in-submit", send.timestamp()) for _ in "ab")
                again = (t2._live_order_held(lambda v, c: v3, LiveOrderRouter, VENUE, INSTRUMENT,
                                             25.0, "S-BG-0001", as_of, send_time=send,
                                             journal=journal), v3)
                other = (t2._live_order_held(lambda v, c: v4, LiveOrderRouter, VENUE, INSTRUMENT,
                                             25.0, "S-BG-0002", as_of, send_time=send,
                                             journal=journal), v4)
            finally:
                oel.unanswered_intents = real
                _pb.refusal = real_book
    finally:
        t2.LIVE_ORDERS, t2._await_fill, t2._decision_bar, t2._journal_fill = saved
        t2.REPO = saved_repo
        _be.cached_gbp_rate = saved_fx
        t2._fill_block, t2._reference_quote, venue_errors.refusal_of = saved2
    ok = {k: True for k in ("J1", "J2", "J3", "J4", "J5", "J6", "J7")}
    rows = oel.read(str(jp)).rows
    if broken:
        ok["J2"] = (not venue.submitted) and st.get("state") == "REFUSED"
        return ok, outcome
    if venue.submitted and not venue.intent_on_disk_at_submit:
        ok["J1"] = False
    if again is not None and (again[1].submitted or not other[1].submitted):
        ok["J7"] = False
    # J1 to J6 read the world's FIRST order; J7's later orders are its own.
    first = rows[0].get("client_order_id") if rows else None
    rows = [r for r in rows if r.get("client_order_id") == first]
    answers = [r["kind"] for r in rows if r["kind"] in
               ("SUBMIT_ACK", "SUBMIT_REFUSED", "SUBMIT_UNKNOWN")]
    want = {"permanent": "SUBMIT_REFUSED", "transient": "SUBMIT_REFUSED",
            "ambiguous": "SUBMIT_UNKNOWN"}.get(outcome, "SUBMIT_ACK")
    if answers != [want]:
        ok["J3"] = False
    if outcome == "ambiguous" and "MAY exist" not in str(st.get("why")):
        ok["J3"] = False
    legs = ed.legs_from_journal(rows)
    filled = outcome in ("fill-in-submit", "fill-on-status") or (
        outcome == "settle-later" and venue.settle_as == "FILLED")
    if filled:
        if len(legs) != 1 or not legs[0].filled:
            ok["J4"] = False
        else:
            lg = legs[0]
            if lg.bar_close_s is None or lg.bar_close_s != bar[2] or lg.decision_price != bar[1]:
                ok["J4"] = False
            if venue.fill_time is None:
                if not lg.fill_untimed:
                    ok["J4"] = False
            elif lg.fill_s != venue.fill_time or lg.bar_close_to_fill_s() != venue.fill_time - bar[2]:
                ok["J4"] = False
    if outcome == "settle-later" and venue.settle_as == "MISS":
        if len(legs) != 1 or legs[0].filled:
            ok["J5"] = False
    # J6: the cost row against the code before F132, same world, same venue draws
    if venue.submitted and outcome in ("fill-in-submit", "fill-on-status", "settle-later"):
        rng2 = random.Random(0)
        v2 = FakeVenue(rng2, jp, outcome, send.timestamp())
        v2.fill_time, v2.price, v2.rng = venue.fill_time, venue.price, random.Random(0)
        hw = head._await_fill
        head.LIVE_ORDERS = tmp / "live_orders_head.jsonl"
        head._await_fill = lambda a, r: hw(a, r, wait_s=0.0, sleep=lambda s: None)
        venue.rng = random.Random(0)
        head._live_order_held(lambda v, c: v2, LiveOrderRouter, VENUE, INSTRUMENT, 25.0,
                              "S-BG-0001", as_of, send_time=send)
        head._await_fill = hw
        a = json.loads(t2_rows(tmp / "live_orders.jsonl")[0])
        b = json.loads(t2_rows(tmp / "live_orders_head.jsonl")[0])
        a["order"].pop("client_order_id", None)
        # Dated note, 2026-12-23 (F268 / CL-1331, session A3): `complete`
        # (whether the fill is the order's whole fill) is added by CL-1331,
        # after F132, so it is set aside here as the venue times are.
        for k in ("close_time", "fill_ts", "fill_time_basis", "complete"):
            (a.get("fill") or {}).pop(k, None)
        a["result"].pop("order_id", None)
        b["result"].pop("order_id", None)
        if a != b:
            ok["J6"] = False
    return ok, outcome


def t2_rows(p):
    return [l for l in pathlib.Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


# ------------------------------------------------------------------------- run

def run(seeds, plant, n_read=N_READ, n_order=N_ORDER):
    inv = {k: True for k in ("R1", "R2", "R3", "J1", "J2", "J3", "J4", "J5", "J6", "J7")}
    fails = {k: 0 for k in inv}
    outcomes = {}
    head = _head_module()
    tmp = tempfile.mkdtemp(prefix="mc_f132_")
    try:
        for seed in seeds:
            rng = random.Random(seed)
            for _ in range(n_read):
                for k, v in read_world(rng, tmp, plant).items():
                    if not v:
                        inv[k] = False
                        fails[k] += 1
            for _ in range(n_order):
                got, oc = order_world(rng, tmp, plant, head)
                outcomes[oc] = outcomes.get(oc, 0) + 1
                for k, v in got.items():
                    if not v:
                        inv[k] = False
                        fails[k] += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"gate": "mc_f132_t2_reads_and_journal", "seeds": list(seeds), "plant": plant,
            "worlds": {"read": n_read * len(seeds), "order": n_order * len(seeds)},
            "order_outcomes": dict(sorted(outcomes.items())),
            "invariants": inv, "failing_worlds": fails}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant)
    print(json.dumps(res, indent=1, default=str))
    inv = res["invariants"]
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {len(seeds)} seeds)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    target = {"stale-memo": "R2", "per-call": "R3", "send-before-intent": "J1",
              "no-bar": "J4", "drop-fill": "J4", "forming-bar": "J4",
              "drop-tail": "R1", "silent-journal": "J2", "unknown-as-refused": "J3",
              "miss-as-fill": "J5", "cost-row": "J6", "double-send": "J7"}[plant]
    fired = not inv[target]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {target}")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
