"""F338 break test #1 (session A10, 2026-12-23): attack the claim that
`seeded_and_declared` changes no number the allocator reads, over world
sizes 1..60 patches and five classes (one outside ASSET_CLASSES).
Seeded worlds (fixed seeds 0..4). Prints one line per world and a total."""
import json, random, sys, tempfile
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from adaptive_apex.prospecting.attention_index import PatchEvidence
from adaptive_apex.prospecting.budget_governor import BudgetGovernor, Envelope
from adaptive_apex.prospecting.cold_start import seeded, seeded_and_declared, seed_note
from adaptive_apex.prospecting.fabric_ledger import BUDGET_TYPES, FabricLedger
from adaptive_apex.prospecting.focus_allocator import allocate_attention

CLASSES = ("crypto", "equity", "forex", "commodity", "bond")
SIZES = (1, 4, 12, 60)

def world(n, rng):
    return [PatchEvidence(patch_id=f"{rng.choice(CLASSES)}/v{i}/p{i}",
                          looks=(l := rng.randint(0, 40)),
                          finds=float(rng.randint(0, l)), spend=float(l),
                          trials_in_cluster=rng.randint(0, 5))
            for i in range(n)]

def run(ev, d):
    gov = BudgetGovernor(Envelope.load(REPO / "data/prospecting/envelope_phase1.json"))
    led = FabricLedger(Path(d) / "f.jsonl")
    r = allocate_attention(evidence=ev, governor=gov,
                           spend_so_far={k: 0.0 for k in BUDGET_TYPES},
                           ledger=led, on="2026-12-23", tick_id="t1",
                           top_k=min(3, len(ev)), rotation_seed=7)
    rows = [json.loads(x) for x in (Path(d) / "f.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    return r, rows

bad = 0; worlds = 0
for seed in range(5):
    for n in SIZES:
        rng = random.Random(1000 * seed + n)
        raw = world(n, rng)
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            r0, _ = run(seeded(raw), a)
            r1, rows = run(seeded_and_declared(raw), b)
        same = (r0.index_values == r1.index_values and r0.focus == r1.focus
                and r0.shadow == r1.shadow and r0.promoted == r1.promoted)
        idx = [r for r in rows if r["event"] in ("INDEX_VALUE", "FOCUS_DECISION")]
        marked = sum("cold_start: class " in r["ev_basis"] for r in idx)
        bond_ok = all(("bond NOT SEEDED" in r["ev_basis"]) == ("-idx-bond/" in r["entry_id"])
                      for r in idx if r["event"] == "INDEX_VALUE")
        worlds += 1
        ok = same and marked == len(idx) and bond_ok
        bad += not ok
        print(f"seed {seed} n {n:>2}: numbers identical {same}; rows marked {marked}/{len(idx)}; outside-class trace exact {bond_ok}")
# the obvious fix: one seed_note() line per tick (the helper that had no caller)
note = seed_note()
print("obvious fix, seed_note():", note)
print("  names a class? ", any(c in note for c in CLASSES), "| names per-patch additions? ", "+" in note)
print(f"TOTAL {worlds} worlds, {bad} failing")
