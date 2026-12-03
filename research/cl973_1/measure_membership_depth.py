"""R-CL973-1 step 1 again (session A3, 2026-12-03): how deep the HELD S&P 500 change log is, year by year, read
through index_membership's own parser and horizon rule. Read-only; reads the held page, never the network."""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors import index_membership as IM

LIVE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
HELD = LIVE / "artifacts/breadth_pit_cache/_wikitext"
page = {IM.CHANGES_PAGE: HELD / "Historical_components_of_the_SandP_500.wikitext",
        IM.CURRENT_PAGE: HELD / "List_of_SandP_500_companies.wikitext"}

def opener(name):
    """index_membership's own opener contract: page name -> wikitext."""
    return page[name].read_text(encoding="utf-8")

changes = IM.fetch_changes(opener)
years = collections.Counter(c.effective[:4] for c in changes)
m = IM.SP500Membership(IM.fetch_current(opener), changes)
out = {"held_pages": {k: str(v) for k, v in page.items()}, "changes": len(changes),
       "oldest": changes[0].effective, "newest": changes[-1].effective,
       "min_changes_per_covered_year": IM.MIN_CHANGES_PER_COVERED_YEAR, "horizon": m.horizon,
       "per_year": dict(sorted(years.items()))}
(Path(__file__).with_suffix(".out.json")).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
print(json.dumps(out, indent=1))
