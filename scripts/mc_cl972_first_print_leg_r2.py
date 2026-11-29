"""R-CL972-1 step-4 gate (F199 / CL-972, session A1): does (a′)'s first-print classification and
kept-vintage rebuild do what step 3 claims, on planted vintage histories?

Pre-registered in research/R-CL972-1-strict-asof-ask.md section 4 (commit 38bd5f90, amended at
acf15c67 to re-issue the gate as this file with its R24 literal) BEFORE this file existed. R24: plants RED (their wrong reading caught), twins GREEN, a fixed seed (9721) and a
fresh one (20261129), 20 worlds each; every clause must hold in 20 of 20 worlds on both seeds.

Each world publishes a synthetic daily CSV through the estate's own `series.fingerprint`
(`fingerprint_text`, `locate_text`) and `series.kept_blocks.keep` into a temporary folder,
composing the vintage rows as `market_data._record_vintage` does. The classifier and the rebuild
below are the REFERENCE a build of (a′) must reproduce. No live store is read or written.

    py -3.14 scripts/mc_cl972_first_print_leg_r2.py --seed 9721 [--write]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.series import fingerprint as fp  # noqa: E402
from adaptive_apex.series import kept_blocks as kb  # noqa: E402

R24 = {
    "red": [
        "P1 a file published with its last 60 bars, then extended backwards 30+ days later: "
        "every backfilled bar SEEN_LATE, none FIRST_PRINT",
        "P2 a year's closes corrected with keeping off: RESTATED_LOST and the as-of figure UNKNOWN",
        "P3 the same correction with keeping on: RESTATED_KEPT and the rebuilt body byte-exact",
        "P5 the whole file republished scaled (a field flip): every bar restated, none FIRST_PRINT",
    ],
    "green": [
        "T1 the full span at the first row, then one bar a day: the window all FIRST_PRINT",
        "T2 an identical republish: the window stays FIRST_PRINT",
        "T3 the rebuild of a never-restated file equals the body as published",
        "P4 a never-restated window: the as-of figure equals today's",
    ],
    "same_path": "the same classify and rebuild over vintage rows composed as "
                 "market_data._record_vintage composes them, through fingerprint and kept_blocks",
    "seeds": {"fixed": [9721], "fresh": [20261129]},
}
WORLDS = 20
LAG_DAYS = 7                     # chosen a priori (note section 1), recorded with every figure
SPAN_DAYS = 3 * 365
APPEND = 90                      # the last 90 bars are published one a day
WINDOW = 60                      # the judged window: the last 60 bars
RESTATING = ("CORRECTED", "BACK_ADJUSTED", "RESPANNED")
HEADER = "date,close"


# ---- a world ------------------------------------------------------------------------------

def _bdays(rng):
    start = dt.date(2023, 1, 2) + dt.timedelta(days=rng.randrange(0, 200))
    out, d = [], start
    while d < start + dt.timedelta(days=SPAN_DAYS):
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def _closes(rng, n):
    x, out = 100.0, []
    for _ in range(n):
        x *= math.exp(rng.gauss(0.0003, 0.015))
        out.append(x)
    return out


def _text(dates, closes, scale=1.0):
    return HEADER + "\n" + "\n".join(f"{d.isoformat()},{c * scale:.4f}" for d, c in zip(dates, closes)) + "\n"


def _next_bday(d):
    d += dt.timedelta(days=1)
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d


class Ledger:
    """Publishes texts as `market_data._record_vintage` composes a vintage row."""

    def __init__(self, folder: Path, stem: str, keep: bool):
        self.folder, self.stem, self.keep = folder, stem, keep
        self.rows, self.texts, self.prev, self.prev_text = [], [], None, None

    def publish(self, text: str, observed: dt.date):
        new = fp.fingerprint_text(text)
        change, kept = None, None
        if self.prev is not None:
            loc = fp.locate_text(self.prev, text)
            change = loc.as_record()
            if self.keep and loc.history_differs:
                kept = kb.keep(self.folder, self.stem, self.prev_text, self.prev, loc)
        row = {"first": new.first, "last": new.last, "observed_at": observed.isoformat(),
               "digest": new.digest, "change": change}
        if kept is not None:
            row["kept"] = kept
        self.rows.append(row)
        self.texts.append(text)
        self.prev, self.prev_text = new, text


# ---- the reference (a′) mechanisms ----------------------------------------------------------

def classify(window_dates, rows, lag_days=LAG_DAYS):
    out = []
    for d in window_dates:
        i = next((k for k, r in enumerate(rows) if r["first"] <= d <= r["last"]), None)
        if i is None:
            out.append("SEEN_LATE")
            continue
        lag = (dt.date.fromisoformat(rows[i]["observed_at"]) - dt.date.fromisoformat(d)).days
        if lag > lag_days:
            out.append("PRE_LEDGER" if i == 0 else "SEEN_LATE")
            continue
        y, cls = d[:4], "FIRST_PRINT"
        for r in rows[i + 1:]:
            ch = r.get("change") or {}
            if ch.get("kind") not in RESTATING:
                continue
            if ch.get("kind") == "RESPANNED" or y in (ch.get("changed_years") or []):
                if y in ((r.get("kept") or {}).get("years") or []):
                    cls = "RESTATED_KEPT"
                else:
                    cls = "RESTATED_LOST"
                    break
        out.append(cls)
    return out


def rebuild(current_text: str, rows, k: int, folder: Path):
    """The body as published at row `k`, from today's text: walking back over each later row,
    truncate to that row's old last bar and put back the years it kept. None where a restating
    row kept nothing (the vintage cannot be rebuilt)."""
    body = fp.csv_body_lines(current_text)
    for r in reversed(rows[k + 1:]):
        ch = r.get("change") or {}
        old_last = ch.get("old_last")
        old_first = ch.get("old_first")
        if ch.get("kind") in RESTATING:
            kept = r.get("kept") or {}
            if not kept.get("file"):
                return None
            years = set(kept.get("years") or [])
            lines = fp.csv_body_lines((folder / kept["file"]).read_text(encoding="utf-8"))
            body = [ln for ln in body if ln[:4] not in years] + lines
            body.sort(key=lambda ln: ln[:10])
        body = [ln for ln in body if (old_last is None or ln[:10] <= old_last)
                and (old_first is None or ln[:10] >= old_first)]
    return body


def window_figure(body, window_dates):
    """A stand-in for the replayed figure: the window's summed log return on that body."""
    m = {ln[:10]: float(ln.split(",")[1]) for ln in body}
    xs = [m.get(d) for d in window_dates]
    if any(x is None for x in xs):
        return None
    return round(sum(math.log(b / a) for a, b in zip(xs, xs[1:])), 12)


def as_of_figure(current_text, rows, window_dates, classes, folder):
    if any(c not in ("FIRST_PRINT", "RESTATED_KEPT") for c in classes):
        return None                                  # UNKNOWN: never a number
    last_d = window_dates[-1]
    k = next(i for i, r in enumerate(rows) if r["last"] >= last_d)
    body = rebuild(current_text, rows, k, folder)
    return None if body is None else window_figure(body, window_dates)


def _digest(lines):
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:16]


# ---- one world per plant ------------------------------------------------------------------

def _daily(led, dates, closes, start_i, scale=1.0):
    for i in range(start_i, len(dates)):
        led.publish(_text(dates[:i + 1], closes[:i + 1], scale), _next_bday(dates[i]))


def world(seed: int, w: int):
    rng = random.Random(seed * 1000 + w)
    dates = _bdays(rng)
    closes = _closes(rng, len(dates))
    n = len(dates)
    a0 = n - APPEND
    win = [d.isoformat() for d in dates[n - WINDOW:]]
    res = {}
    with tempfile.TemporaryDirectory(prefix="mc972_") as td:
        def fresh(name, keep):
            f = Path(td) / name
            f.mkdir()
            return Ledger(f, "X_daily", keep), f

        # T1 / P4: full span at row 0, then one bar a day
        led, f = fresh("t1", True)
        led.publish(_text(dates[:a0], closes[:a0]), _next_bday(dates[a0 - 1]))
        _daily(led, dates, closes, a0)
        c = classify(win, led.rows)
        cur = led.texts[-1]
        res["T1_window_all_first_print"] = all(x == "FIRST_PRINT" for x in c)
        today = window_figure(fp.csv_body_lines(cur), win)
        res["P4_as_of_equals_today"] = as_of_figure(cur, led.rows, win, c, f) == today and today is not None
        k_mid = len(led.rows) // 2
        res["T3_rebuild_unrestated_equals_published"] = (
            _digest(rebuild(cur, led.rows, k_mid, f) or []) == _digest(fp.csv_body_lines(led.texts[k_mid])))

        # P1: last 60 bars first, then extended backwards 30+ days later, then daily
        led, f = fresh("p1", True)
        b0 = a0 - 60
        led.publish(_text(dates[b0:a0], closes[b0:a0]), _next_bday(dates[a0 - 1]))
        late = dates[a0 - 1] + dt.timedelta(days=30 + rng.randrange(0, 20))
        led.publish(_text(dates[:a0], closes[:a0]), late)
        back = [d.isoformat() for d in dates[:b0]]
        cb = classify(back[-WINDOW:], led.rows)
        res["P1_backfilled_never_first_print"] = ("FIRST_PRINT" not in cb) and all(x == "SEEN_LATE" for x in cb)

        # T2 / P2 / P3: daily, then one year's closes change (with one more bar), keeping off/on
        target_year = win[0][:4]
        for name, keep, change in (("t2", False, False), ("p2", False, True), ("p3", True, True)):
            led, f = fresh(name, keep)
            led.publish(_text(dates[:a0], closes[:a0]), _next_bday(dates[a0 - 1]))
            _daily(led, dates[:-1], closes[:-1], a0)
            mod = [c2 * (1.003 if (change and d.isoformat()[:4] == target_year) else 1.0)
                   for d, c2 in zip(dates, closes)]
            led.publish(_text(dates, mod), _next_bday(dates[-1]))
            c = classify(win[:-1], led.rows)
            cur = led.texts[-1]
            if name == "t2":
                res["T2_same_republish_stays_first_print"] = all(x == "FIRST_PRINT" for x in c)
            elif name == "p2":
                in_year = [x for d, x in zip(win[:-1], c) if d[:4] == target_year]
                res["P2_lost_and_unknown"] = (bool(in_year) and all(x == "RESTATED_LOST" for x in in_year)
                                              and as_of_figure(cur, led.rows, win[:-1], c, f) is None)
            else:
                in_year = [x for d, x in zip(win[:-1], c) if d[:4] == target_year]
                k = len(led.rows) - 2
                rebuilt = rebuild(cur, led.rows, k, f)
                res["P3_kept_and_byte_exact"] = (bool(in_year) and all(x == "RESTATED_KEPT" for x in in_year)
                                                 and rebuilt is not None
                                                 and _digest(rebuilt) == _digest(fp.csv_body_lines(led.texts[k])))

        # P5: daily, then the whole file republished scaled (a field flip), keeping on and off
        ok = True
        for name, keep in (("p5k", True), ("p5l", False)):
            led, f = fresh(name, keep)
            led.publish(_text(dates[:a0], closes[:a0]), _next_bday(dates[a0 - 1]))
            _daily(led, dates, closes, a0)
            led.publish(_text(dates, closes, scale=0.97), _next_bday(dates[-1]))
            c = classify(win, led.rows)
            want = "RESTATED_KEPT" if keep else "RESTATED_LOST"
            ok = ok and ("FIRST_PRINT" not in c) and all(x == want for x in c)
        res["P5_flip_all_restated"] = ok
    return res


def run(seed: int) -> dict:
    per = [world(seed, w) for w in range(WORLDS)]
    keys = sorted(per[0])
    tally = {k: sum(1 for p in per if p[k]) for k in keys}
    green = all(v == WORLDS for v in tally.values())
    blob = hashlib.sha1(b"blob %d\0" % len(Path(__file__).read_bytes()) + Path(__file__).read_bytes()).hexdigest()
    return {"gate": "scripts/mc_cl972_first_print_leg_r2.py", "blob": blob, "prereg": "38bd5f90 amended acf15c67",
            "seed": seed, "worlds": WORLDS, "lag_days": LAG_DAYS, "r24": "dict literal, see R24",
            "tally": tally, "verdict": "GREEN" if green else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    out = run(a.seed)
    text = json.dumps(out, indent=1, sort_keys=True) + "\n"
    print(text)
    if a.write:
        from adaptive_apex.governance.gate_report import write_record
        p = REPO / "artifacts" / "mc_cl972_first_print_leg_r2" / f"seed{a.seed}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        write_record(text, p)
    return 0 if out["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
