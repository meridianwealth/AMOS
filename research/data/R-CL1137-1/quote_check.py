import sys, re
sys_ = __import__("sys"); sys_.stdout.reconfigure(encoding="utf-8")
def norm(s): return re.sub(r"\s+", " ", s.replace("‐","-").replace("ﬁ","fi").replace("ﬀ","ff")).strip().lower()
Q = {
 "s1": ["track record length needed for rejecting the hypothesis that a measured Sharpe ratio is below a certain threshold",
        "We do not explicitly address the case of serially-conditioned processes",
        "valid under the more general assumption of stationary and ergodic returns",
        "must be computed on longer series for CLT to hold"],
 "s2": ["it takes three times longer to recover from the maximum quantile-loss than the time it took to produce it",
        "it takes three time longer to recover",
        "taken as sufficient evidence",
        "we will assume that"],
 "s3": ["Standard soft-max and UCB policies are not appropriate for abruptly changing environments",
        "relies on a local empirical average of the observed rewards",
        "relies on a discount factor"],
 "s4": ["Portfolio returns are 26% lower out-of-sample and 58% lower post-publication",
        "The decay in portfolio returns is larger for predictor portfolios with higher in-sample returns",
        "We are unaware of theories on how long the decay should take or on the functional form of the decay"],
}
for k, qs in Q.items():
    t = norm(open(f"{sys.argv[1]}/{k}.txt", encoding="utf-8").read())
    for q in qs:
        i = t.find(norm(q))
        print(k, "FOUND" if i >= 0 else "MISSING", "|", q[:70], "|", t[max(0,i-60):i+len(q)+40] if i>=0 else "")
