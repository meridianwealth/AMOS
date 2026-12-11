"""CL-1391 build check (session A2): ruled_rows and adopt_authority.ruled_index, HEAD's ruling_record vs the build."""
import sys, os, importlib.util, subprocess
sys.path.insert(0, ".")
src = subprocess.run(["git", "show", "HEAD:adaptive_apex/governance/ruling_record.py"], capture_output=True, text=True,
                     encoding="utf-8").stdout
p = os.path.join(os.environ["TEMP"], "rr_head.py"); open(p, "w", encoding="utf-8").write(src)
spec = importlib.util.spec_from_file_location("rr_head", p)
OLD = importlib.util.module_from_spec(spec); sys.modules["rr_head"] = OLD; spec.loader.exec_module(OLD)
from adaptive_apex.governance import ruling_record as NEW
t = open("MILESTONE_LEDGER.md", encoding="utf-8").read()
a, b = OLD.ruled_rows(t), NEW.ruled_rows(t)
print("ruled_rows HEAD", len(a), "built", len(b), "gained", sorted(set(b) - set(a)), "lost", sorted(set(a) - set(b)),
      "changed", sorted(k for k in set(a) & set(b) if a[k].addendum != b[k].addendum))
from adaptive_apex.governance import adopt_authority as AA
_b, by_new, _ = AA.ruled_index(t)
AA._INDEX_CACHE.clear(); AA_RR = AA.__dict__.get("RR")
import adaptive_apex.governance.ruling_record as live
saved = live.option_segments; live.option_segments = lambda block: []
_b, by_old, _ = AA.ruled_index(t + " "); live.option_segments = saved
print("ruled_index without option segments", len(by_old), "with", len(by_new), "gained", sorted(set(by_new) - set(by_old)))
