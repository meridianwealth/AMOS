r"""F43-TRUSTED-PREFIX-UNENFORCED (CL-62, CL-83, CL-142): what is still open, MEASURED.

Drill step 10 for the cluster as handed on 2026-11-18. The three rows' Status
cells (CL-770's re-cluster, session A2, ledger note f33d2db7) name the residue:

* CL-62  - "`.KO` and other suffixes stay UNDETERMINED (CL-182), and legacy
  caches without the record (134 of 146) exclude nothing (CL-183)";
* CL-83  - "Binance's close time is captured, but the OHLCV companion's
  sidecar carries no completeness fields";
* CL-142 - OPEN (R-TB-4's exclusion where the loop reaches).

This reads every cache CSV's sidecar the way the shipped reader does
(`series/provenance.py` `resolve_sidecar` + `provenance_from_text`) and
counts, per file family:

1. RECORD STATE - absent, ambiguous, malformed (the reader's
   `ProvenanceMalformed`), or declared;
2. BASIS - `completeness_basis` among the declared, and the UNDETERMINED ones
   split by symbol suffix;
3. TAIL - files whose `trusted_bars` < `bars` (a bar withheld);
4. AGE of the malformed records (`fetched_on`), because the disposable-cache
   ruling (addendum 132) makes a legacy record "a matter of time" only if
   something refetches it.

Reads only. Writes the JSON named by --out. No clock enters a count: the
run date is a parameter.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import Counter, defaultdict

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.series import provenance as pv  # noqa: E402


def family(path: pathlib.Path) -> str:
    if path.parent.name == "binance_ohlcv":
        return "companion"
    stem = path.stem
    for tag in ("_ohlcv", "_daily", "_15m", "_1h", "_1d"):
        if stem.endswith(tag):
            return tag.lstrip("_")
    return "other"


def suffix_of(symbol: str) -> str:
    if not symbol:
        return "?"
    if "." in symbol:
        return "." + symbol.rsplit(".", 1)[1]
    if "/" in symbol or symbol.endswith("USDT") or symbol.endswith("USD"):
        return "crypto-pair"
    return "bare"


def _stamp(s: str):
    import datetime as dt
    return dt.datetime.strptime(s[:16], "%Y-%m-%d %H:%M").replace(
        tzinfo=dt.timezone.utc)


def _iso(s: str):
    import datetime as dt
    t = dt.datetime.fromisoformat(s)
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def resample_leg(cache: pathlib.Path) -> dict:
    """THE 4h/8h TRANSLATION, on every 1h cache file with a declared record.

    `get_bars` cuts 4h and 8h from the 1h file BY THE CLOCK since CL-518
    (8f1a9e87, `series/clock_bars.cut_for`); `series/trusted_series.py`
    `_declared_and_trusted` still translates by position (`n // k`). For each
    file and each factor this counts:

    * OLD - what the shipped translation does: LENGTH_DISAGREES (nothing
      excluded) when `bars // k != len(cut)`, else `trusted // k` kept, and
      whether that keeps exactly the TRUE set;
    * TRUTH - the resampled bars whose closing 1h bar (the cut carries its
      stamp) lies inside the record's trusted prefix, read by INDEX in the
      file itself;
    * NEW - the stamp rule: keep a resampled bar iff its stamp is earlier
      than the record's `origin_close` (the newest trusted close), falling
      back to the record's `last` stamp when `origin_close` is null and
      exactly one bar is untrusted. NEW must equal TRUTH on every file.
    """
    import csv
    from adaptive_apex.series import clock_bars as CB
    from adaptive_apex.series import trusted_series as TS
    res = Counter()
    mism = []
    for f in sorted(cache.glob("*_1h.csv")):
        try:
            side, _ = pv.resolve_sidecar(f)
            text = side.read_text(encoding="utf-8-sig")
            prov = pv.provenance_from_text(text, side)
            raw = json.loads(text)
        except Exception:                                   # noqa: BLE001
            res["record_unanswerable"] += 1
            continue
        with open(f, newline="", encoding="utf-8") as fh:
            rows = [(r["date"], float(r["value"])) for r in csv.DictReader(fh)]
        if raw.get("bars") != len(rows):
            res["file_moved_since_record"] += 1
            continue
        sym = raw.get("symbol") or ""
        trusted = prov.trusted_bars
        index_of = {s: i for i, (s, _v) in enumerate(rows)}
        oc = raw.get("origin_close")
        if oc:
            limit = _iso(oc)
        elif len(rows) - trusted == 1:
            limit = _stamp(rows[-1][0])
        elif trusted == len(rows):
            limit = None
        else:
            limit = "UNANSWERABLE"
        for k in (4, 8):
            cut = CB.cut_for(sym, rows, span_minutes=60 * k, step_minutes=60)
            truth = sum(1 for s, _v in cut if index_of[s] < trusted)
            if len(rows) // k != len(cut):
                res[f"{k}h_old_LENGTH_DISAGREES"] += 1
            else:
                old = trusted // k
                res[f"{k}h_old_applied_{'right' if old == truth else 'WRONG'}"] += 1
            if limit == "UNANSWERABLE":
                res[f"{k}h_new_unanswerable"] += 1
                continue
            new = (len(cut) if limit is None
                   else sum(1 for s, _v in cut if _stamp(s) < limit))
            # THE SHIPPED READER on the same cut (after the CL-864 build;
            # before it, this is the `// k` translation): its state and kept
            # count, against the same truth.
            r = TS.trusted_reading(cut, sym, f"{k}h", cache_dir=cache)
            res[f"{k}h_shipped_{r.state}"] += 1
            res[f"{k}h_shipped_{'equals' if len(r.kept) == truth else 'DIFFERS'}_truth"] += 1
            res[f"{k}h_new_{'equals' if new == truth else 'DIFFERS'}_truth"] += 1
            res[f"{k}h_truth_excludes_{len(cut) - truth}"] += 1
            if new != truth and len(mism) < 10:
                mism.append({"file": f.name, "k": k, "new": new,
                             "truth": truth, "cut": len(cut)})
    return {"counts": dict(sorted(res.items())), "new_mismatches": mism,
            "shipped_translation": "TS._declared_and_trusted divides by "
            f"factor: {'// factor' in pathlib.Path(TS.__file__).read_text(encoding='utf-8')}"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    cache = pathlib.Path(a.cache)
    files = sorted(list(cache.glob("*.csv"))
                   + list((cache / "binance_ohlcv").glob("*.csv")))
    state = defaultdict(Counter)
    basis = defaultdict(Counter)
    und_suffix = defaultdict(Counter)
    withheld = Counter()
    malformed_age = defaultdict(Counter)
    malformed_why = defaultdict(Counter)
    examples = defaultdict(list)
    for f in files:
        fam = family(f)
        try:
            side, _sp = pv.resolve_sidecar(f)
            text = side.read_text(encoding="utf-8-sig")
        except pv.ProvenanceAbsent:
            state[fam]["RECORD_ABSENT"] += 1
            continue
        except pv.ProvenanceAmbiguous:
            state[fam]["RECORD_AMBIGUOUS"] += 1
            continue
        except OSError:
            state[fam]["UNREADABLE"] += 1
            continue
        try:
            raw = json.loads(text)
        except ValueError:
            raw = {}
        try:
            prov = pv.provenance_from_text(text, side)
        except pv.ProvenanceMalformed as exc:
            state[fam]["RECORD_MALFORMED"] += 1
            malformed_age[fam][str(raw.get("fetched_on", "?"))[:7]] += 1
            malformed_why[fam][str(exc)[:90]] += 1
            if len(examples[fam]) < 3:
                examples[fam].append(f.name)
            continue
        state[fam]["DECLARED"] += 1
        b = raw.get("completeness_basis") or "NONE"
        basis[fam][b] += 1
        if b == "UNDETERMINED":
            und_suffix[fam][suffix_of(str(raw.get("symbol") or ""))] += 1
        bars = raw.get("bars")
        if isinstance(bars, int) and prov.trusted_bars < bars:
            withheld[fam] += 1
    out = {
        "run_on": a.run_on, "cache": str(cache), "files": len(files),
        "state": {k: dict(v) for k, v in state.items()},
        "basis": {k: dict(v) for k, v in basis.items()},
        "undetermined_by_suffix": {k: dict(v.most_common())
                                   for k, v in und_suffix.items()},
        "withheld_one_or_more": dict(withheld),
        "malformed_fetched_month": {k: dict(sorted(v.items()))
                                    for k, v in malformed_age.items()},
        "malformed_reason": {k: dict(v.most_common(5))
                             for k, v in malformed_why.items()},
        "malformed_examples": dict(examples),
    }
    out["resample"] = resample_leg(cache)
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1), a.out)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
