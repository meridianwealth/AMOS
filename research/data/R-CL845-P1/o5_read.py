"""E1 arm B (O5'): the shipped measurer's calls, taken in THREE PASSES over the targets.

Research only (R-CL845-P1 step 4, pre-registered at 226a6213). It reuses the shipped
module's functions unchanged and differs from `run_once` in ONE respect: sample s of every
pair is taken in pass s, so a pair's three samples lie a full pass apart rather than
`interval_s` apart. Writes to --out only (a scratch path); never the live store.

    py -3.14 research/data/R-CL845-P1/o5_read.py --on 2026-11-18 --out C:/t/x.jsonl
(run from the live tree, as the shipped script is, for TARGETS and the read-only key)
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import scripts.measure_per_instrument_cost as m


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--on", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--samples", type=int, default=3)
    p.add_argument("--interval-s", type=float, default=1.2)
    a = p.parse_args(argv)
    if os.path.abspath(a.out).startswith(os.path.abspath("data")):
        raise SystemExit("refused: --out must be a scratch path, never the live store")
    majors = [r["instrument"] for r in m.TRADED_MAJOR_ROWS]
    targets = json.load(open(m.TARGETS, encoding="utf-8"))["rows"]
    crypto = majors + [r["instrument"] for r in targets
                       if r["asset_class"] == "crypto" and r["instrument"] not in majors]
    tiers = m.read_tiers(crypto, a.on)
    pairs = m.kraken_usd_pairs()
    todo = []
    for inst in crypto:
        pair = m.vfm.KRAKEN_PAIRS.get(inst) or pairs.get(inst.replace("-USD", "").upper())
        if pair and inst in tiers:
            todo.append((inst, pair))
    samples = {inst: [] for inst, _ in todo}
    t0 = time.time()
    for s in range(a.samples):                     # O5': one sample per pair per pass
        for inst, pair in todo:
            try:
                b = m.kraken_depth(pair)
                rec = m.measure_instrument(instrument=inst, venue_pair=pair, bids=b["bids"],
                                           asks=b["asks"], tier=tiers[inst], run_on=a.on)
                rec["tick_size_bps"] = m.tick_size_bps(m.TICKS.get(pair), b["bids"], b["asks"])
                samples[inst].append(rec)
            except Exception:                      # noqa: BLE001 - a failed sample is absent
                pass
            time.sleep(a.interval_s)
    pass_s = (time.time() - t0) / max(1, a.samples)
    n = 0
    with open(a.out, "w", encoding="utf-8") as f:
        for inst, _ in todo:
            if samples[inst]:
                row = m.fold_samples(samples[inst], interval_s=pass_s)
                row["arm"] = "B-O5-three-passes"
                f.write(json.dumps(row) + "\n")
                n += 1
    print(f"O5' read: {n} instruments, pass {pass_s:.0f} s -> {a.out}")


if __name__ == "__main__":
    main()
