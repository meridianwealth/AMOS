"""CL-1089 measurement (session A2): on mc_cl406's frozen ledger (PRE_FOLD), is every CL row token the shipped
adopt index gained by CL-1047 (934635d0) a ruling of that row the sitting's own reader (`ruling_record.ruled_rows`)
also reads, at the same addendum? Reads git and the ledger; writes nothing.

    py -3.14 research/measure_cl1089_tokens.py
"""
import re
import subprocess
import sys
sys.path.insert(0, ".")
sys.path.insert(0, "scripts")
import mc_cl406_adopt_negation as G
from adaptive_apex.governance import adopt_authority as AA
from adaptive_apex.governance import ruling_record as RR

led = subprocess.run(["git", "show", f"{G.PRE_FOLD}:MILESTONE_LEDGER.md"], capture_output=True).stdout.decode("utf-8")
_b, by_id, _a = AA.ruled_index(led)
toks = sorted(k for k in by_id if re.fullmatch(r"CL-\d+", k))
rr = RR.ruled_rows(led)
agree = [t for t in toks if t in rr and rr[t].addendum == by_id[t].addendum]
differ = [(t, by_id[t].addendum, rr[t].addendum if t in rr else None) for t in toks if t not in agree]
print("CL tokens in the shipped adopt index:", len(toks))
print("same addendum in ruled_rows:", len(agree))
print("differ:", differ)
