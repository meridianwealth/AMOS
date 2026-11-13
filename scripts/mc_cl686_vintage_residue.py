r"""CL-686 break test (F169, station 5): which append-only remedy clears the
residue CL-483 left in the live vintage ledgers?

R24: seeded planted worlds, two seed blocks (0-199 and 1000-1199), each world
driven through the REAL `market_data._publish` and `_record_vintage` and the
REAL `holder_restatement.anchor_for`, in a temporary cache. Nothing outside
the temporary folder is read or written.

A WORLD. One root series is published N times (re-publishes, one-bar
extensions, and genuine vendor restatements of an early year). Residue is
injected the way the old shared-folder key wrote it: fx-candle store rows
(another vendor), presample block rows (an earlier first bar), and planted
test rows (a future observed date, another vendor). Its CLEAN TWIN is the
same real publishes with no residue: the twin's ledger is the truth.

THE ARMS (applied at a cut, then K more publishes follow):
  none     nothing done (the control: must read RED)
  a        filter in the reader, classifying from live state each read
           (sidecar vendor, the presample sibling's first bar, the run day)
  a_prime  filter in the reader keyed on a MANIFEST written once at the cut:
           the classified rows' (line, digest) pairs, frozen; a row is
           restored by a later manifest row, never by editing it
  b        an appended VOID row per classified row; the reader and the writer
           skip voided rows; a later REINSTATE row restores one
  c        freeze: the ledger is left as it is and a new file is started;
           the reader reads the new file only (c) or frozen-then-new through
           the manifest filter (c_hist)

PERTURBATIONS, each in half the worlds, independently:
  recut    the presample sibling is re-cut after the cut (its first bar moves)
  vendor   one TRUE row carries another vendor (a genuine vendor change), so
           a vendor rule misclassifies it
  old      half of the K publishes after the cut are made by a writer that
           runs the OLD code (a release not yet adopted)

MEASURES, per arm, against the twin:
  leak     residue rows the arm's reader still returns
  lost     true rows the arm's reader no longer returns
  misread  rows written after the cut whose stored change differs from the
           twin's row for the same publish
  anchor   `anchor_for` (EARLIEST_RECORDED, and VINTAGE_AT_JUDGEMENT on a
           mid-world day) differs from the twin's
  prefix   the pre-cut ledger bytes are not a prefix of the post-cut ledger
           (an append-only breach)
  restore  a misclassified true row can be restored by an append

Exit 0 when the control reads RED and the healthy (residue-free) world with no
remedy reads zero; a remedy's healthy-world figures are its false-positive cost; the arms' figures are the finding, not a gate.

Usage:  py -3.14 scripts/mc_cl686_vintage_residue.py [--worlds 200]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import random
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from adaptive_apex.data_vendors import market_data as md            # noqa: E402
from adaptive_apex.governance.locked_append import append_line      # noqa: E402
from adaptive_apex.testing import holder_restatement as hr          # noqa: E402

ARMS = ("none", "a", "a_prime", "b", "c", "c_hist")
VENDOR = "EODHD"
CUT_DAY = "2026-06-01"
RUN_DAY = "2026-11-13"
#: The stores whose rows the old shared key wrote into a root series ledger.
#: The first rule tried here, "a row whose vendor differs from the file's
#: sidecar", classified EVERY earlier true row as residue in a world whose
#: last publish before the cut was a genuine vendor change (seed 1003): the
#: sidecar is current state, not the row's identity. Recorded, not used.
FOREIGN_VENDORS = frozenset({"eodhd-intraday-1m", "plant"})


# ------------------------------------------------------------------ texts

def text(first: str, n: int, bump=None) -> str:
    """A daily CSV of `n` bars from `first`; `bump` restates one year."""
    d0 = dt.date.fromisoformat(first)
    out = ["date,value"]
    for i in range(n):
        d = d0 + dt.timedelta(days=i)
        v = 1 + i / 100 + (0.5 if bump and d.year == bump else 0)
        out.append(f"{d},{v:.4f}")
    return "\n".join(out) + "\n"


def day(i: int) -> str:
    return (dt.date(2026, 1, 1) + dt.timedelta(days=i)).isoformat()


# ------------------------------------------------------------------ ledgers

def rows_of(path) -> list:
    p = md.vintage_path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def ident(r) -> tuple:
    return (r.get("digest"), r.get("observed_at"), r.get("vendor"))


# ------------------------------------------------------------------ the arms' readers

def classify_live(path, rows, cache, run_on) -> set:
    """Line indexes the live-state rule calls residue (arm a, and the
    manifest's one-time classification)."""
    sib = cache / "presample" / path.name
    sf = None
    if sib.exists():
        sf = sib.read_text(encoding="utf-8").splitlines()[1].split(",")[0]
    out = set()
    for i, r in enumerate(rows):
        if r.get("void") or r.get("reinstate"):
            continue
        if r.get("vendor") in FOREIGN_VENDORS:       # the residue's own signature (A3's signal)
            out.add(i)
        elif str(r.get("observed_at") or "")[:10] > run_on:
            out.add(i)
        elif sf and r.get("first") == sf:
            out.add(i)
    return out


def effective(arm, path, cache, run_on, manifest, frozen_len):
    """The rows the arm's READER returns, oldest first."""
    rows = rows_of(path)
    if arm == "none":
        return [r for r in rows if not (r.get("void") or r.get("reinstate"))]
    if arm == "a":
        bad = classify_live(path, rows, cache, run_on)
        return [r for i, r in enumerate(rows) if i not in bad]
    if arm in ("a_prime", "c_hist"):
        return [r for i, r in enumerate(rows) if i not in manifest
                and not (r.get("void") or r.get("reinstate"))]
    if arm == "b":
        voided, back = set(), set()
        for r in rows:
            if r.get("void"):
                voided.add(r["void"])
            if r.get("reinstate"):
                back.add(r["reinstate"])
        dead = voided - back
        return [r for i, r in enumerate(rows)
                if not (r.get("void") or r.get("reinstate")) and str(i) not in dead]
    if arm == "c":
        return rows[frozen_len:]
    raise ValueError(arm)


# ------------------------------------------------------------------ one world

def world(seed: int, arm: str, *, healthy: bool = False) -> Counter:
    rnd = random.Random(seed)
    perturb = {"recut": rnd.random() < 0.5, "vendor": rnd.random() < 0.5,
               "old": rnd.random() < 0.5}
    plan = []                                       # the real publishes
    n = 400
    for k in range(rnd.randint(6, 20)):
        kind = rnd.choice(("same", "extend", "extend", "restate"))
        n += kind == "extend"
        plan.append((kind, n, rnd.choice((2016, 2018, 2020)) if kind == "restate" else None))
    cut = rnd.randint(2, len(plan) - 2)
    vend_row = rnd.randrange(cut) if perturb["vendor"] else None
    res_at = sorted(rnd.sample(range(cut + 1), k=min(cut + 1, rnd.randint(1, 4))))
    res_at.append(cut)                              # residue LAST before the cut: the writer's case
    out = Counter()
    twin_changes, live_changes, twin_rows = [], [], None
    for twin in (True, False):
        with tempfile.TemporaryDirectory() as d:
            cache = pathlib.Path(d)
            (cache / "presample").mkdir()
            md.CACHE = cache
            series = cache / "X_daily.csv"
            pre = cache / "presample" / "X_daily.csv"
            pre.write_text(text("1998-01-01", 30), encoding="utf-8")
            manifest, frozen_len = set(), 0
            changes = []
            for idx, (kind, nb, bump) in enumerate(plan):
                if not twin and not healthy and idx in res_at:
                    for _ in range(rnd.randint(1, 3)) if twin is False else ():
                        pick = rnd.choice(("fx", "pre", "plant"))
                        if pick == "fx":
                            md._record_vintage(series, text("2026-07-01", 3),
                                               {"vendor": "eodhd-intraday-1m",
                                                "observed_at": day(idx) + "T00:00:00+00:00",
                                                "fetched_on": day(idx)})
                        elif pick == "pre":
                            md._record_vintage(series, text("1998-01-01", 30),
                                               {"vendor": VENDOR,
                                                "observed_at": day(idx) + "T00:00:00+00:00",
                                                "fetched_on": day(idx)})
                        else:
                            md._record_vintage(series, text("2000-01-03", 9),
                                               {"vendor": "plant",
                                                "observed_at": "2026-12-01T00:00:00+00:00",
                                                "fetched_on": "2026-12-01"})
                if idx == cut and not twin:     # the twin is the truth: never remedied
                    before = md.vintage_path(series).read_bytes() if md.vintage_path(series).exists() else b""
                    rows = rows_of(series)
                    cls = classify_live(series, rows, cache, CUT_DAY)
                    manifest = set(cls)
                    if arm == "b":
                        for i in sorted(cls):
                            append_line(md.vintage_path(series),
                                        json.dumps({"void": str(i), "reason": "CL-686"}))
                    if arm in ("c", "c_hist"):
                        frozen_len = len(rows_of(series))
                    if perturb["recut"]:
                        pre.write_text(text("1997-06-01", 40), encoding="utf-8")
                old_writer = perturb["old"] and idx >= cut and (idx - cut) % 2 == 0   # an old release may publish FIRST after the cut
                sc = {"vendor": ("EODHD-alt" if idx == vend_row else VENDOR),
                      "observed_at": day(idx) + "T12:00:00+00:00", "fetched_on": day(idx)}
                t = text("2000-01-03", nb, bump)
                if arm == "none" or old_writer or twin:
                    md._publish(series, t, sc)
                else:
                    real = md.read_vintages
                    md.read_vintages = lambda p, _a=arm: effective(_a, pathlib.Path(p), cache, RUN_DAY, manifest, frozen_len)
                    try:
                        md._publish(series, t, sc)
                    finally:
                        md.read_vintages = real
                last = [r for r in rows_of(series) if r.get("digest")][-1]
                changes.append((last.get("change") or {}).get("kind"))
            if twin:
                twin_changes, twin_rows = changes, rows_of(series)
                tw_anchor = [hr.anchor_for(None, twin_rows, vendor=VENDOR, file="X_daily.csv",
                                           judged_on=j, run_on=RUN_DAY) for j in (None, day(cut))]
                continue
            live_changes = changes
            eff = effective(arm, series, cache, RUN_DAY, manifest, frozen_len)
            truth = {ident(r) for r in twin_rows}
            got = {ident(r) for r in eff}
            out["leak"] += len(got - truth)
            out["lost"] += len(truth - got)
            out["misread"] += sum(1 for i in range(cut, len(plan))
                                  if live_changes[i] != twin_changes[i])
            for j, ta in zip((None, day(cut)), tw_anchor):
                a = hr.anchor_for(None, eff, vendor=VENDOR, file="X_daily.csv",
                                  judged_on=j, run_on=RUN_DAY)
                out["anchor"] += (None if a is None else a["digest"]) != (None if ta is None else ta["digest"])
            after = md.vintage_path(series).read_bytes()
            out["prefix"] += not after.startswith(before)
            if vend_row is not None and arm == "b":
                rows = rows_of(series)
                hit = [i for i in manifest if ident(rows[i]) in truth]   # every misclassified TRUE row
                for i in hit:
                    append_line(md.vintage_path(series), json.dumps({"reinstate": str(i)}))
                got2 = {ident(r) for r in effective(arm, series, cache, RUN_DAY, manifest, frozen_len)}
                out["restore_fail"] += len(truth - got2)
    out["worlds_bad"] += any(out[k] for k in ("leak", "lost", "misread", "anchor", "prefix"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=200)
    a = ap.parse_args()
    keep = (md.CACHE, md.read_vintages)
    result, ok = {}, True
    try:
        for block in (0, 1000):
            seeds = range(block, block + a.worlds)
            for arm in ARMS:
                tot = Counter()
                for s in seeds:
                    tot.update(world(s, arm))
                result[f"{arm}@{block}"] = dict(tot)
            for arm in ARMS:
                healthy = Counter()
                for s in seeds:
                    healthy.update(world(s, arm, healthy=True))
                result[f"healthy-{arm}@{block}"] = dict(healthy)
            ok &= result[f"none@{block}"].get("worlds_bad", 0) > 0
            ok &= not any(result[f"healthy-none@{block}"].get(k)
                          for k in ("leak", "lost", "misread", "anchor", "prefix"))
    finally:
        md.CACHE, md.read_vintages = keep
    json.dump(result, sys.stdout, indent=1, sort_keys=True)
    sys.stdout.write(f"\nR24 {'GREEN' if ok else 'RED'}: control RED and healthy worlds clean\n")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
