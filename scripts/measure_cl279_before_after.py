"""CL-279's before/after, recorded BEFORE the switch (ruled by Hussain
2026-10-16, ledger addendum 751: *"switch to option a"*, on condition the
before/after on g4's held book and on `data/tester/strategy_metrics.json` is
on the record before any consumer reads a switched number).

WHAT IT MEASURES. Every consumer of the two money-path readers, read through
the OLD reader and through the NEW one side by side, on the same stores and
the same day:

  * T2's published metrics — every registry row through
    `scripts/measure_strategy_metrics.measure`, the old `_series` against
    `adjusted_source.resolve`; and the PUBLISHED store as it stands, cited
    by its evidence@ token, so the store's own drift since it was measured is
    separated from the switch's effect;
  * g4's held book — `held_book.load_held_book` with `load_adjusted_series`
    as it was and as ruled: members, weights, exclusions, the series each
    member stands on, its replayed returns, and the g4 reading each member
    would get against the rest of the book (`judge.g4_correlation_to_book`,
    leave-one-out — the statistic g4 computes for a candidate);
  * T-R14's forward edge check — `forward_edge_check.edge_check_from_stores`
    for every registry row, which reads `load_research_series` too;
  * the creation loop's forward-regime weights (C4) —
    `creation_feedback.forward_regime_weights`, the loop's own label function;
  * the cache census — every stem the resolver reads, with the stems it
    leaves on the `_ohlcv` file NAMED with their reason (addendum 751
    requires the nine to be named).

THE OLD READERS are carried here VERBATIM from HEAD 49e7983's
`held_book.load_adjusted_series` and `measure_strategy_metrics._series`,
and the script REFUSES to write unless, at run time, the live functions
still return exactly what the copies return on every stem it reads — so the
"before" is the code that was running, proven, not a reconstruction.

DETERMINISM: no clock inside the measurement; `--on` is the reading day,
threaded in. Pure over the stores; the record is written once through
`gate_report.write_record`.

Usage: python scripts/measure_cl279_before_after.py --on 2026-10-17
           --evidence evidence@<commit>   (the token for strategy_metrics.json)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report            # noqa: E402
from adaptive_apex.research import held_book as hb          # noqa: E402
from adaptive_apex.research import judge                    # noqa: E402
from adaptive_apex.series import adjusted_source as asrc    # noqa: E402

CACHE = REPO / "data" / "cache"
METRICS = REPO / "data" / "tester" / "strategy_metrics.json"
REG = REPO / "data" / "tester" / "registry.jsonl"
FIELDS = ("net", "cagr", "pf", "maxdd", "retdd", "trades", "win", "stab", "cc")


# ----------------------------------------------------------------- the OLD readers, verbatim
def old_load_adjusted_series(instrument, cache_dir):
    """HEAD 49e7983 `held_book.load_adjusted_series`, verbatim."""
    safe = instrument.replace("/", "-").replace(".", "_")
    cache = pathlib.Path(cache_dir)
    ohlcv = cache / f"{safe}_ohlcv.csv"
    out = []
    if ohlcv.exists():
        with ohlcv.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                v = r.get("adjusted_close") or r.get("close")
                try:
                    out.append((r["date"], float(v)))
                except (KeyError, TypeError, ValueError):
                    continue
        if out:
            return sorted(out)
    daily = cache / f"{safe}_daily.csv"
    if daily.exists():
        with daily.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try:
                    out.append((r["date"], float(r["value"])))
                except (KeyError, TypeError, ValueError):
                    continue
    return sorted(out)


def old_series(instrument, cache=CACHE):
    """HEAD 49e7983 `measure_strategy_metrics._series`, verbatim but for the
    declaration's read, which goes through `t0_parity.research_symbol` (the
    same value: `SERIES_SPEC[inst]["symbol"]` where declared, else `inst`;
    F47's ratchet forbids a new hand reader of the declaration)."""
    from adaptive_apex.testing.t0_parity import research_symbol
    symbol = research_symbol(instrument)[0]
    safe = symbol.replace("/", "-").replace(".", "_")
    ohlcv = cache / f"{safe}_ohlcv.csv"
    if ohlcv.exists():
        rows = []
        for r in csv.DictReader(open(ohlcv, encoding="utf-8")):
            v = r.get("adjusted_close") or r.get("close")
            if v not in (None, "", "None"):
                rows.append((r["date"], float(v)))
        if rows:
            return rows
    path = cache / f"{safe}_daily.csv"
    rows = []
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r.get("value"):
            rows.append((r["date"], float(r["value"])))
    return rows


def stem_of(symbol):
    return symbol.replace("/", "-").replace(".", "_")


def new_rows(symbol, cache=CACHE):
    return asrc.resolve(stem_of(symbol), cache).rows


# ----------------------------------------------------------------- helpers
def digest(rows):
    h = hashlib.sha1()
    for d, v in rows:
        h.update(f"{d},{v!r}\n".encode())
    return h.hexdigest()[:12]


def span(rows):
    return {"bars": len(rows), "first": rows[0][0] if rows else None,
            "last": rows[-1][0] if rows else None, "digest": digest(rows)}


def rnd(x, k=6):
    if isinstance(x, float):
        return None if math.isnan(x) else round(x, k)
    return x


def jsonl(path):
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


class Patched:
    """`held_book.load_adjusted_series` replaced for the block's duration —
    the one global every downstream reader (load_research_series, the held
    book, T-R14, the forward-regime weights) goes through."""
    def __init__(self, fn):
        self.fn = fn

    def __enter__(self):
        self.saved = hb.load_adjusted_series
        hb.load_adjusted_series = self.fn

    def __exit__(self, *exc):
        hb.load_adjusted_series = self.saved


def new_load_adjusted_series(instrument, cache_dir):
    return asrc.resolve(stem_of(instrument), cache_dir).rows


# ----------------------------------------------------------------- the four consumers
def metrics_table():
    import scripts.measure_strategy_metrics as msm
    from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS, asset_class_of
    import scripts.run_specifications as rs
    from adaptive_apex.testing.t0_parity import research_symbol
    rows = {}
    for s in jsonl(REG):
        sid, family, inst = s["strategy_id"], s["family"], s["instrument"]
        cls = asset_class_of(inst) or "equity"
        cost = SIDE_COST_BY_CLASS.get(cls, SIDE_COST_BY_CLASS["equity"])
        params = {} if family == "buy_and_hold" else rs.GRIDS[family][1]
        bars_year = 365 if cls == "crypto" else 252
        symbol = research_symbol(inst)[0]
        try:
            before = old_series(inst)
        except OSError:
            before = None
        src = asrc.resolve(stem_of(symbol), CACHE)
        after = src.rows
        entry = {"instrument": inst, "series_symbol": symbol, "family": family,
                 "source_after": src.as_record()}
        for label, series in (("before", before), ("after", after)):
            if not series:
                entry[label] = {"skipped": "no cache"}
                continue
            m = msm.measure(family, params, series, cost, bars_year)
            entry[label] = {"series": span(series),
                            **{k: rnd(m.get(k)) for k in FIELDS},
                            "net_reliable": m.get("net_reliable"),
                            "net_basis": m.get("net_basis")}
        if "net" in entry.get("before", {}) and "net" in entry.get("after", {}):
            entry["delta"] = {k: rnd(entry["after"][k] - entry["before"][k])
                              for k in FIELDS
                              if isinstance(entry["after"][k], (int, float))
                              and isinstance(entry["before"][k], (int, float))}
            entry["reliability_moved"] = (entry["after"]["net_reliable"]
                                          != entry["before"]["net_reliable"])
        rows[sid] = entry
    return rows


def published_store():
    if not METRICS.exists():
        return None
    d = json.loads(METRICS.read_text(encoding="utf-8"))
    return {"measured_on": d.get("measured_on"),
            "sha1": hashlib.sha1(METRICS.read_bytes()).hexdigest()[:12],
            "metrics": {sid: {k: m.get(k) for k in FIELDS + ("net_reliable",)}
                        for sid, m in (d.get("metrics") or {}).items()}}


def book_reading(load_fn):
    with Patched(load_fn):
        book, report = hb.load_held_book(REPO)
    members = {}
    for sid, rets, w in book:
        dates = sorted(rets)
        eq = 1.0
        for d in dates:
            eq *= 1.0 + rets[d]
        others = [(n, r, ww) for n, r, ww in book if n != sid]
        g4 = None
        if others and sum(ww for _, _, ww in others) > 0:
            rec = judge.g4_correlation_to_book(rets, held_book=others)
            g4 = {"correlation_to_book": rnd(rec.correlation_to_book),
                  "book_size": rec.book_size,
                  "trivially_passed": rec.trivially_passed}
        members[sid] = {"weight": rnd(w), "returns": len(rets),
                        "first": dates[0] if dates else None,
                        "last": dates[-1] if dates else None,
                        "final_equity": rnd(eq),
                        "series": report["series"].get(sid),
                        "g4_leave_one_out": g4}
    return {"members": members, "excluded": report["excluded"],
            "admitted": report["admitted"]}, {sid: rets for sid, rets, _ in book}


def book_delta(before, after, rets_b, rets_a):
    out = {}
    for sid in sorted(set(before["members"]) | set(after["members"])):
        b, a = before["members"].get(sid), after["members"].get(sid)
        if b is None or a is None:
            out[sid] = {"membership_moved": True}
            continue
        common = sorted(set(rets_b[sid]) & set(rets_a[sid]))
        diffs = [abs(rets_a[sid][d] - rets_b[sid][d]) for d in common]
        gb = (b["g4_leave_one_out"] or {}).get("correlation_to_book")
        ga = (a["g4_leave_one_out"] or {}).get("correlation_to_book")
        out[sid] = {
            "weight_moved": b["weight"] != a["weight"],
            "returns_added": a["returns"] - b["returns"],
            "last_before": b["last"], "last_after": a["last"],
            "overlap_bars": len(common),
            "overlap_max_abs_return_diff": rnd(max(diffs) if diffs else 0.0, 9),
            "overlap_bars_differing_1e-9": sum(1 for x in diffs if x > 1e-9),
            "final_equity_ratio": rnd(a["final_equity"] / b["final_equity"])
            if b["final_equity"] else None,
            "g4_before": gb, "g4_after": ga,
            "g4_delta": rnd(ga - gb) if isinstance(ga, float) and isinstance(gb, float) else None,
        }
    return out


def edge_checks(load_fn, on):
    from adaptive_apex.research import forward_edge_check as fec
    out = {}
    with Patched(load_fn):
        check = fec.edge_check_from_stores(REPO, on=on)
        for row in jsonl(REG):
            try:
                r = check(row)
            except Exception as exc:                  # a reading, recorded
                r = {"state": "RAISED", "basis": f"{type(exc).__name__}: {exc}"[:200]}
            out[row["strategy_id"]] = {k: (rnd(v) if isinstance(v, float) else v)
                                       for k, v in r.items()
                                       if isinstance(v, (str, int, float, bool, type(None)))}
    return out


def regime_weights(load_fn):
    from adaptive_apex.research import creation_feedback as cf
    from adaptive_apex.runtime.regime_estimator import filtered_labels
    with Patched(load_fn):
        w = cf.forward_regime_weights(
            REPO,
            label_fn=lambda series: filtered_labels(
                [{"ts": d, "close": px} for d, px in series]),
            series_fn=lambda inst: hb.load_research_series(inst, CACHE).rows)
    return json.loads(json.dumps(w, default=str))


def census(cache=None):
    """Every stem in the cache by the state the resolver gives it, and the
    stems it keeps on their `_ohlcv` file. `cache` defaults to this tree's
    `CACHE`, read at call time; CL-631's real leg passes the gate's own."""
    root = pathlib.Path(cache) if cache is not None else CACHE
    stems = sorted({p.name[: -len(s)] for s in asrc.CANDIDATE_SUFFIXES
                    for p in root.glob(f"*{s}")})
    by_state, on_ohlcv, moved = {}, [], 0
    for stem in stems:
        r = asrc.resolve(stem, root)
        key = f"{r.state}:{r.chosen.suffix if r.chosen else None}"
        by_state[key] = by_state.get(key, 0) + 1
        has_ohlcv = (root / f"{stem}_ohlcv.csv").exists()
        if has_ohlcv and r.chosen is not None and r.chosen.suffix == "_ohlcv.csv":
            daily = root / f"{stem}_daily.csv"
            if not daily.exists():
                why = "no _daily file: the _ohlcv file is the only candidate"
            elif r.ineligible:
                why = "the _daily file is not eligible: " + "; ".join(
                    c.adjusted_basis for c in r.ineligible)
            else:
                why = ("TIE: both files end " + str(r.data_through)
                       + "; the tie-break keeps the _ohlcv file, byte-identical to the old order")
            on_ohlcv.append({"stem": stem, "data_through": r.data_through,
                             "why": why, "record": r.as_record()})
        elif has_ohlcv and r.chosen is not None:
            moved += 1
    return {"stems": len(stems), "by_state": by_state,
            "with_ohlcv_moved_to_daily": moved,
            "with_ohlcv_kept_on_ohlcv": len(on_ohlcv),
            "kept_on_ohlcv": on_ohlcv}


# ----------------------------------------------------------------- the proof the "before" is HEAD's
def prove_before_is_live():
    """Refuse unless the live readers are still the old ones, on every
    symbol the record reads. Run BEFORE the switch; after it, the record
    already exists and this script is not re-run against it."""
    import scripts.measure_strategy_metrics as msm
    from adaptive_apex.testing.t0_parity import research_symbol
    bad = []
    for s in jsonl(REG):
        inst = s["instrument"]
        sym, _ = research_symbol(inst)
        if hb.load_adjusted_series(sym, CACHE) != old_load_adjusted_series(sym, CACHE):
            bad.append(("held_book", sym))
        try:
            live = msm._series(inst)
        except OSError:
            live = None
        try:
            mine = old_series(inst)
        except OSError:
            mine = None
        if live != mine:
            bad.append(("metrics", inst))
    return bad


def main():
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", required=True, help="the reading day (ISO)")
    ap.add_argument("--evidence", required=True,
                    help="the evidence@<commit> token for strategy_metrics.json")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    bad = prove_before_is_live()
    if bad:
        sys.exit(f"REFUSED: the live readers are not HEAD's old ones on {bad[:5]} "
                 "— a 'before' read now would not be the code that ran")
    book_b, rets_b = book_reading(old_load_adjusted_series)
    book_a, rets_a = book_reading(new_load_adjusted_series)
    edge_b = edge_checks(old_load_adjusted_series, args.on)
    edge_a = edge_checks(new_load_adjusted_series, args.on)
    reg_b = regime_weights(old_load_adjusted_series)
    reg_a = regime_weights(new_load_adjusted_series)
    metrics = metrics_table()
    pub = published_store()
    edge_moved = sorted(s for s in edge_a if edge_a[s] != edge_b.get(s))
    regime_moved = sorted(s for s in reg_a if reg_a[s] != reg_b.get(s))
    out = {
        "record": "CL-279 before/after, recorded before the switch (addendum 751)",
        "on": args.on,
        "readers": {
            "before": "HEAD 49e7983 held_book.load_adjusted_series and "
                      "measure_strategy_metrics._series (verbatim copies, proven "
                      "equal to the live functions at run time)",
            "after": "adaptive_apex/series/adjusted_source.py resolve (CL-259's rule)"},
        "published_store": {"path": "data/tester/strategy_metrics.json",
                            "evidence": args.evidence, **(pub or {"absent": True})},
        "strategy_metrics": metrics,
        "held_book": {"before": book_b, "after": book_a,
                      "delta": book_delta(book_b, book_a, rets_b, rets_a)},
        "forward_edge_check_T_R14": {"before": edge_b, "after": edge_a,
                                     "moved": edge_moved},
        "forward_regime_weights_C4": {"before": reg_b, "after": reg_a,
                                      "moved": regime_moved},
        "cache_census": census(),
    }
    text = json.dumps(out, indent=1, sort_keys=True)
    path = args.out or (REPO / "artifacts" / f"cl279_money_path_source_{args.on}"
                        / "before_after.json")
    written = gate_report.write_record(text, path)
    print(f"written: {written}  sha1 {hashlib.sha1(text.encode()).hexdigest()[:12]}")


if __name__ == "__main__":
    main()
