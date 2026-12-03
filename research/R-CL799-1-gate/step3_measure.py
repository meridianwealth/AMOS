"""R-CL799-1 step 3: the score-weighted book's breadth, B_w = (sum u)^2 / u'Ru with u_i = w_i * sigma_i.

Read-only; prints to stdout. Session A10, 2026-12-03. With equal per-stream Sharpes s, a book holding w_i
of stream i has Sharpe s * sum(u) / sqrt(u'Ru), so B_w is exactly M0's B for the book AS WEIGHTED; u = 1 is
the equal-risk n^2/1'R1 of step 1. The realised check uses the members' in-sample replay Sharpes (a check
of the scaling, never evidence of edge).
"""
import math
import pathlib
import statistics as stt
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.research import family_collinearity as fc  # noqa: E402
from adaptive_apex.research.held_book import load_held_book  # noqa: E402

LIVE = r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
ANN = math.sqrt(252)


def main():
    book, rep = load_held_book(LIVE)
    series = {sid: r for sid, r, w in book}
    weight = {sid: w for sid, r, w in book}
    ids = sorted(series)
    common = sorted(set.intersection(*[set(series[s]) for s in ids]))
    half = len(common) // 2
    for lab, win in (("common_all", common), ("last_756", common[-756:]),
                     ("first_half", common[:half]), ("second_half", common[half:])):
        X = {s: [series[s][d] for d in win] for s in ids}
        names, C, T = fc.correlation_matrix(X)
        sd = {s: stt.pstdev(X[s]) for s in names}
        u = [weight[s] * sd[s] for s in names]
        uRu = sum(u[i] * C[i][j] * u[j] for i in range(len(u)) for j in range(len(u)))
        b_w = sum(u) ** 2 / uRu
        hhi = 1.0 / sum((x / sum(u)) ** 2 for x in u)
        book_r = [sum(weight[s] * X[s][t] for s in names) for t in range(T)]
        s_book = stt.mean(book_r) / stt.pstdev(book_r) * ANN
        sh = [stt.mean(X[s]) / sd[s] * ANN for s in names]
        s_uw = sum(ui * si for ui, si in zip(u, sh)) / sum(u)
        print(f"{lab}: T={T} B_w={b_w:.3f} risk-weight count (1/HHI of u)={hhi:.3f} "
              f"book Sharpe={s_book:.3f} risk-weighted mean single={s_uw:.3f} "
              f"realised (S_book/s_uw)^2={(s_book / s_uw) ** 2:.3f}")


if __name__ == "__main__":
    main()
