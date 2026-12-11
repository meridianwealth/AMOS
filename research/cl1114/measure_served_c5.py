"""R-CL1114-1 section 22: section 21's served-series test in place of C5, read on a candidate.
On gate 1's W1b, W4 and W5 worlds, every record the candidate applies by `witness_step` is compared
BY DATE with the true adjusted series (W5: every bar before the post-split print scaled; else every
bar before D's first bar): wrong = a served bar off the truth by > 1e-6; gap = a bar not served.
Design only, SEEN seed. argv: candidate path, seed, out json."""
import importlib.util, json, math, pathlib, random, sys
here = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(here)); sys.path.insert(0, str(here / "scripts"))
import mc_r_cl1114_1_located_witness as G1
G1.load_shipped()
spec = importlib.util.spec_from_file_location("cand", sys.argv[1])
C = importlib.util.module_from_spec(spec); sys.modules["cand"] = C; spec.loader.exec_module(C)
seed = int(sys.argv[2])
res = {}
for ratio in G1.RATIOS:
    for s_q in G1.Q_NOISE:
        rng = random.Random(f"{seed}|{ratio}|{s_q}|served")
        f = 1.0 / ratio
        for kind in ("W1b", "W4", "W5"):
            c = res.setdefault(kind, {"n": 0, "step_applied": 0, "wrong": 0, "gap_only": 0})
            for _ in range(50):
                bars, wit, recs, ev_bar, ev_day = G1.world(rng, kind, ratio, s_q)
                dates = [t for t, _ in bars]; px = [v for _, v in bars]
                cut = (dates.index(f"{G1.weekdays(G1.DAYS)[G1.EVENT - 1]} 20:00") if kind == "W5"
                       else dates.index(ev_bar))
                truth = {d: (v * f if k < cut else v) for k, (d, v) in enumerate(zip(dates, px))}
                a = C.adjust("PLANT.XX", bars, recs, witness=wit)
                r = [x for x in a.readings if x.effective_date == recs[0].effective_date][0]
                c["n"] += 1
                if not (r.by == C.BY_WITNESS_STEP and r.verdict == C.APPLIED):
                    continue
                c["step_applied"] += 1
                served = dict(a.series)
                wrong = [d for d, v in served.items() if abs(math.log(v / truth[d])) > 1e-6]
                gaps = [d for d in dates[:len(a.series)] if d not in served]
                c["wrong"] += bool(wrong)
                c["gap_only"] += bool(gaps) and not wrong
print(json.dumps(res))
from adaptive_apex.governance.gate_report import write_record
write_record(json.dumps({"seed": seed, "candidate": sys.argv[1], "res": res}, indent=1) + "\n", sys.argv[3])
