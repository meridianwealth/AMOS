"""Break test F115-BASKET-PAPER-ROUTE#1 (session A12, 2026-12-23): the re-close of CL-401.

Attacks the claim that A1's build (8301cb28, 4d1862cc; addendum 1598) still
implements R-CL401-1 as ruled (addendum 1588) at this tree's HEAD. Read-only:
writes nothing but its own stdout. Run from the tree root:

    py -3.14 research/data/R-F115/breaktest_reclose_a12.py
"""
from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from adaptive_apex.research import basket_hold as bh  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f" :: {detail}" if detail else ""))
    if not ok:
        FAILS.append(name)


KR = {c: {"ordermin": 0.0, "costmin": 0.0}
      for c in ("BTC", "ETH", "XRP", "SOL", "DOGE", "ZZZ")}
REQ = bh.Requirements(kraken=KR, source="synthetic (break test)")

# 1. attack the claim: (3'') strict, (7) largest tradeable group, MIN 3
n = bh.nominate(["BTC-USD.CC", "ETH-USD.CC", "XRP-USD.CC", "DOGE-USD.CC",
                 "ZZZ-USD.CC"], "crypto", REQ)
check("(3'') group B member excluded", n.excluded.get("DOGE-USD.CC") == bh.SECTION8_OUT,
      str(n.excluded.get("DOGE-USD.CC")))
check("(3'') coin in neither group excluded, never defaulted in",
      n.excluded.get("ZZZ-USD.CC") == bh.SECTION8_OUT, str(n.excluded.get("ZZZ-USD.CC")))
check("(7) the three group-A Kraken members kept",
      n.kept == ("BTC-USD.CC", "ETH-USD.CC", "XRP-USD.CC"), str(n.kept))
n2 = bh.nominate(["BTC-USD.CC", "ETH-USD.CC", "ADA-USD.CC"], "crypto", REQ)
check("(7) ADA off Kraken leaves 2 < MIN 3: no basket",
      n2.kept == () and "below 3" in n2.reason, n2.reason)
check("(b-M21) EVERY=21 PHASE=0, daily only, MIN_MEMBERS=3",
      (bh.EVERY, bh.PHASE, bh.BAR, bh.MIN_MEMBERS) == (21, 0, "1d", 3))

# 3. vary the world size
for size in (0, 1, 2, 3, 4, 50, 400):
    syms = [f"T{i:03d}.US" for i in range(size)]
    k = bh.nominate(syms, "equity", REQ)
    want = size if size >= 3 else 0
    check(f"world size {size}: kept {len(k.kept)} (want {want})", len(k.kept) == want, k.reason)
mixed = [f"U{i}.US" for i in range(4)] + [f"L{i}.LSE" for i in range(5)]
k = bh.nominate(mixed, "equity", REQ)
check("mixed US 4 / LSE 5: the larger group is the basket, the other recorded",
      len(k.kept) == 5 and all(s.endswith(".LSE") for s in k.kept)
      and all("largest" in v for s, v in k.excluded.items() if s.endswith(".US")),
      f"kept {k.kept}")

# 7. walk it on the AST: the wiring sits inside loop_background.main, and
#    premium_stage takes MIN_BUCKET_MEMBERS from basket_hold (one number, one owner)
lb = ast.parse((ROOT / "scripts/loop_background.py").read_text(encoding="utf-8"))
main = [f for f in lb.body if isinstance(f, ast.FunctionDef) and f.name == "main"]
names = {n.id for f in main for n in ast.walk(f) if isinstance(n, ast.Name)}
attrs = {(n.value.id, n.attr) for f in main for n in ast.walk(f)
         if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
check("loop_background.main reaches basket_hold.Requirements.from_cache",
      ("_basket_hold", "Requirements") in attrs and "_basket_hold" in names)
ps = ast.parse((ROOT / "adaptive_apex/research/premium_stage.py").read_text(encoding="utf-8"))
assigns = [n for n in ast.walk(ps) if isinstance(n, ast.Assign)
           and any(isinstance(t, ast.Name) and t.id == "MIN_BUCKET_MEMBERS" for t in n.targets)]
lit = [a for a in assigns if isinstance(a.value, ast.Constant)]
check("premium_stage.MIN_BUCKET_MEMBERS is not a second literal",
      bool(assigns) and not lit, ast.dump(assigns[0].value) if assigns else "absent")

# 5./6. where the tests were not written, and the unchanged code
BUILD = ["adaptive_apex/research/basket_hold.py", "adaptive_apex/research/premium_stage.py",
         "scripts/t1_paper_run.py", "adaptive_apex/testing/multi_slots.py"]
for ref in ("0ba5bb7e",):
    d = subprocess.run(["git", "diff", "--stat", ref, "HEAD", "--", *BUILD],
                       cwd=ROOT, capture_output=True, text=True).stdout.strip()
    print(f"INFO build files, release commit {ref} vs HEAD: {d or 'identical'}")
r = subprocess.run(["git", "cat-file", "-e", "b3917f88:adaptive_apex/research/basket_hold.py"],
                   cwd=ROOT, capture_output=True, text=True)
check("unchanged code b3917f88 carries no basket_hold (the fault reproduces there)",
      r.returncode != 0)

print(f"\n{len(FAILS)} FAIL")
sys.exit(1 if FAILS else 0)
