"""CL-1523: for every provisional this build moves from waiting to settled, print per R-id the newest addendum that
rules it, the newest that holds it open, and the ruling sentence, so each settle is read by hand. The dangerous
direction is a waiting ruling read settled."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.health import governance_interval as G
led = Path(sys.argv[1]).read_bytes().decode("utf-8", "replace")
provs = {p.id: p for p in G.ledger_provisionals(led)}
adds = dict(G._addenda(led)); hits = G._rid_confirm_hits(led)
for pid in [x for x in sys.argv[2].split(",") if x]:
    p = provs[pid]; n = int(pid.split("-")[1])
    print(f"== {pid} rids {p.rids}")
    for rid in p.rids:
        r = max([k for k, ids, h in hits if k > n and rid in ids] or [0])
        o = max([k for k, ids, h in hits if k > n and rid in h] or [0])
        s = next((x.strip() for x in re.split(r"(?<=[.;])\s+|\n", adds.get(r, "")) if rid in G._ruled_in(x)), "")
        print(f"   {rid}: ruled @ {r}, open @ {o or '-'} | {s[:220]}")
