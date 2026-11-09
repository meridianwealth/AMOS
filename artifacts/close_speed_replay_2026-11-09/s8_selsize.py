"""How many gates would a WIDE-closure selection pick versus today's closure, on each queue close's
base..head diff (an over-estimate of the fold, which excludes set-aside commits)."""
import json, subprocess, sys
from pathlib import Path
REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
S = Path(sys.argv[1])
CL = json.load(open(S / "closures.json")); full = json.load(open(S / "commits.json"))
def rev(c): return subprocess.run(["git", "rev-parse", c], cwd=REPO, capture_output=True, text=True).stdout.strip()
pairs = [("F140", "1535185e", "4f17c77d"), ("F04#2", "a7c5b7ef", "42cb5bba"), ("F89#3", "294aa4ab", "97a8c3f1"),
         ("F102", "694423ee", "73dd934b"), ("F103", "694423ee", "decf8787"), ("F89#6", "1bfefe2c", "97a8c3f1"),
         ("F04#7", "1bfefe2c", "42cb5bba"), ("F142", "b2c1a7e3", "294aa4ab")]
for name, h, b in pairs:
    H, Bs = rev(h), rev(b)
    ch = set(subprocess.run(["git", "diff", "--name-only", Bs, H], cwd=REPO, capture_output=True, text=True).stdout.split())
    cl = CL.get(H) or {}
    rg = [g for g, v in cl.items() if v and (g in ch or set(v["rg"]) & ch)]
    wd = [g for g, v in cl.items() if v and (g in ch or set(v["wide"]) & ch)]
    print(name, "changed", len(ch), "today-closure gates", len(rg), "wide-closure gates", len(wd), "(of", sum(1 for v in cl.values() if v), "recorded gates)")
