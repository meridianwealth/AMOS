"""CL-996: run THIS tree's scripts/mc_cl577_rule_programme.py main() on the live stores' world, read only (the world
the promotion's estate copy carries: daily bars and the US listing record). argv after LIVE goes to main()."""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE)
LIVE = sys.argv[1]
import scripts.run_rule_bench as b
import adaptive_apex.data_vendors.market_data as md
b.REPO = LIVE
md.CACHE = __import__("pathlib").Path(LIVE) / "data" / "cache"
import scripts.mc_cl577_rule_programme as g
sys.exit(g.main(sys.argv[2:]))
