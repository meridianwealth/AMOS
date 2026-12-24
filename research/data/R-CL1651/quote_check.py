"""Every step-2 quote of R-CL1651-1, checked verbatim (whitespace-normalised) against the locally
extracted full text (pypdf). S1 is R-CL1137-1's s1.txt. Prints FOUND / MISSING and each PDF's sha256."""
import hashlib, re, sys
from pathlib import Path
H = Path(sys.argv[1])  # the folder holding s1/s5/s6 .pdf and .txt (kept out of git: copyrighted texts)
S1 = H  # copied from R-CL1137-1's extraction (same sha256 prefix 7a756315dc645e34 expected)
Q = {
 "S1": (S1 / "s1.txt", S1 / "s1.pdf", [
   "it allows us to establish the track record length needed for rejecting the hypothesis that a measured Sharpe ratio is below a certain threshold with a given confidence level",
   "The moments inputted in Eq. (13) must be computed on longer series for CLT to hold."]),
 "S5": (H / "s5.txt", H / "s5.pdf", [
   "The problem is to predict each player's batting average over the remainder of the season using only the data of Column (1) of Table 1.",
   "The efficiency of Stein's rule is 3.50 (=17.56/5.01) in this example.",
   "Stein's estimators achieve uniformly lower aggregate risk than the MLE but permit considerably increased risk to individual components of the vector",
   "but it avoids the possible gross errors of the Bayes estimator if",
   "requires equal variances"]),
 "S6": (H / "s6.txt", H / "s6.pdf", [
   "can be overstated by as much as 65 percent because of the presence of serial correlation in monthly returns",
   "the rankings of hedge funds based on Sharpe ratios can change dramatically",
   "conditions that allow for serial correlation, conditional heteroskedasticity, and other forms of dependence and heterogeneity in returns"]),
}
def norm(s):
    s = s.replace("’", "'").replace("‘", "'")
    s = re.sub(r"-\s*\n\s*", "", s)
    return re.sub(r"\s+", " ", s).strip().lower()
bad = 0
for k, (txt, pdf, qs) in Q.items():
    t = norm(txt.read_text(encoding="utf-8"))
    print(k, pdf.name, "sha256", hashlib.sha256(pdf.read_bytes()).hexdigest()[:16])
    for q in qs:
        ok = norm(q) in t
        bad += not ok
        print("  ", "FOUND  " if ok else "MISSING", q[:90])
sys.exit(1 if bad else 0)
