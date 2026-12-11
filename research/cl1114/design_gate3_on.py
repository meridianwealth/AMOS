"""Design run (nothing scored) of gate 3 (scripts/mc_r_cl1114_1c_located_witness.py) with a WORKING
candidate file in place of the pre-registered o3 candidate, and SEEN seeds only.
argv: candidate path, seed, c6 seeds (comma list), out json."""
import importlib.util, pathlib, sys
here = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(here))
spec = importlib.util.spec_from_file_location("gate3", here / "scripts/mc_r_cl1114_1c_located_witness.py")
g3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(g3)
_orig = g3._show
cand_src = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
g3._show = lambda c, p: cand_src if p == "research/cl1114/o3_candidate_split_adjust.py" else _orig(c, p)
g3.C6_SEEDS = tuple(int(s) for s in sys.argv[3].split(","))
raise SystemExit(g3.main(["--seed", sys.argv[2], "--out", sys.argv[4]]))
