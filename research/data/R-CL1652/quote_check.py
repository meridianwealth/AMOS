"""Every step-2 quote of R-CL1652-1, checked verbatim (whitespace-normalised) against the full text
extracted locally with pypdf from the arXiv PDFs (kept out of git). Prints FOUND / MISSING and each
PDF's sha256 prefix. Usage: py -3.14 -I research/data/R-CL1652/quote_check.py <folder of <arxiv id>.pdf>"""
import hashlib, re, sys
from pathlib import Path
from pypdf import PdfReader
H = Path(sys.argv[1])
Q = {
 "S1 1003.5956": ["the logging policy chose each arm at each time step uniformly at random",
                  "each event is retained by this algorithm with probability exactly 1/K",
                  "are therefore unbiased estimates of the respective quantities of the algorithm"],
 "S2 1003.0120": ["may be deterministic",
                  "randomization in the algorithm for randomization in the world",
                  "adequate support under",
                  "This problem is only worse when action b occurs zero times"],
 "S3 2009.00148": ["do not depend on future treatments",
                   "will be biased for the causal estimand"],
 "S4 1512.04922": ["Type I error can easily increase fivefold",
                   "well in excess of the nominal",
                   "sacrifices some detection power"],
 "S5 1507.08025": ["have the best performance in terms of ENS",
                   "result in power values which are far below the required values",
                   "index-based rules induce a negative bias in the treatment effect estimates of each arm",
                   "one in every K patients is allocated to the control group",
                   "achieves more than 80% power"],
 "S6 1707.02038": ["can be quite wasteful even for the simple Bernoulli bandit problem",
                   "would allocate an equal number of experimental trials to each action",
                   "the agent should never stop exploring, since it needs to track changes as the system drifts"],
}
def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("ﬁ", "fi").replace("ﬀ", "ff")
    s = re.sub(r"-\s*\n\s*", "", s)
    return re.sub(r"\s+", " ", s).strip().lower()
def squash(s):
    return re.sub(r"[^a-z0-9]", "", norm(s))
bad = 0
for k, qs in Q.items():
    pdf = H / (k.split()[1] + ".pdf")
    t = "\n".join((p.extract_text() or "") for p in PdfReader(str(pdf)).pages)
    tn, ts = norm(t), squash(t)
    print(k, "sha256", hashlib.sha256(pdf.read_bytes()).hexdigest()[:16])
    for q in qs:
        if norm(q) in tn:
            tag = "FOUND  "
        elif squash(q) in ts:
            tag = "FOUND~ "   # found with spacing/punctuation removed (pypdf word joins)
        else:
            tag, bad = "MISSING", bad + 1
        print("  ", tag, q[:95])
sys.exit(1 if bad else 0)
