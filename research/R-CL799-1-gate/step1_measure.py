"""R-CL799-1 step 1: break each reading of "the measured effective breadth" alone, on the live stores.

Read-only. Prints to stdout; the caller redirects it. Session A10, 2026-12-03.
Each candidate B is measured on today's held book (research/held_book.load_held_book at the LIVE root),
the traded pair (config traded_universe) and R5's yearly per-instrument record, and set against the
quantity M0's formula actually needs: years_to_evidence multiplies ONE stream's Sharpe by sqrt(B), so B
is (S_book / s)^2. Under M0's equal-Sharpe assumption that is n^2 / 1'R1 for an equal-risk book (the
section 18 count, exactly) and 1'R^-1 1 for the optimal book. The realised form uses the members' own
replay Sharpes, in-sample and selection-biased: a check of the SCALING, never evidence of edge.
"""
import json
import math
import pathlib
import statistics as stt
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.compliance.shortlist import effective_count, mean_pairwise_correlation  # noqa: E402
from adaptive_apex.research import breadth_admission as ba  # noqa: E402
from adaptive_apex.research import family_collinearity as fc  # noqa: E402
from adaptive_apex.research.held_book import load_held_book, load_research_series  # noqa: E402

LIVE = pathlib.Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
ANN = math.sqrt(252)


def inv(C):
    n = len(C)
    A = [list(r) + [1.0 if i == j else 0.0 for j in range(n)] for i, r in enumerate(C)]
    for i in range(n):
        p = max(range(i, n), key=lambda k: abs(A[k][i]))
        A[i], A[p] = A[p], A[i]
        d = A[i][i]
        A[i] = [x / d for x in A[i]]
        for k in range(n):
            if k != i and A[k][i]:
                f = A[k][i]
                A[k] = [a - f * b for a, b in zip(A[k], A[i])]
    return [r[n:] for r in A]


def forms(X):
    """Every candidate B on one aligned window X {sid: [returns]}."""
    names, C, T = fc.correlation_matrix(X)
    n = len(names)
    one_R_one = sum(sum(r) for r in C)
    Ci = inv(C)
    sh = {s: (stt.mean(X[s]) / stt.pstdev(X[s]) * ANN) for s in names}
    v = [sh[s] for s in names]
    eq = [sum(X[s][t] / stt.pstdev(X[s]) for s in names) / n for t in range(T)]
    s_eq = stt.mean(eq) / stt.pstdev(eq) * ANN
    s_bar = stt.mean(v)
    s_opt2 = sum(v[i] * Ci[i][j] * v[j] for i in range(n) for j in range(n))
    ev = fc.eigenvalues(C)
    return {
        "n": n, "T": T,
        "count18_matrix": n * n / one_R_one,
        "equal_sharpe_optimal_1Rinv1": sum(sum(r) for r in Ci),
        "erank": ba.effective_rank(X), "rep_rank": ba.representative_rank(X),
        "participation_ratio": fc.participation_ratio(ev),
        "realised_equal_risk": (s_eq / s_bar) ** 2 if s_bar > 0 else None,
        "realised_optimal": s_opt2 / s_bar ** 2 if s_bar > 0 else None,
        "s_bar": s_bar, "s_eq_book": s_eq, "s_min": min(v), "s_max": max(v),
    }


def main():
    book, rep = load_held_book(str(LIVE))
    print("HELD BOOK admitted", rep["admitted"], "members", len(book), "excluded", len(rep["excluded"]))
    series = {sid: r for sid, r, w in book}
    ids = sorted(series)
    for sid, r, w in book:
        print("  member", sid, rep["series"][sid]["instrument"], len(r), round(w, 3))
    rho = mean_pairwise_correlation(series)
    print("pairwise rho_bar (date-aligned pairs)", round(rho, 4), "count18", round(effective_count(len(ids), rho), 3))
    act = {s: {d: v for d, v in series[s].items() if v != 0.0} for s in ids}
    rho_a = mean_pairwise_correlation(act)
    print("co-active rho_bar", round(rho_a, 4), "count18", round(effective_count(len(ids), rho_a), 3))
    common = sorted(set.intersection(*[set(series[s]) for s in ids]))
    print("common dates", len(common), common[0], common[-1])
    out = {}
    for lab, k in (("common_all", len(common)), ("last_756", 756), ("first_half", None), ("second_half", None)):
        if lab == "first_half":
            win = common[: len(common) // 2]
        elif lab == "second_half":
            win = common[len(common) // 2:]
        else:
            win = common[-k:]
        X = {s: [series[s][d] for d in win] for s in ids}
        f = forms(X)
        out[lab] = f
        print("====", lab, json.dumps({a: (round(b, 3) if isinstance(b, float) else b) for a, b in f.items()}))
    # out-of-sample scaling: Sharpes from the first half, book from the second half
    print("==== traded pair (config traded_universe)")
    cache = LIVE / "data" / "cache"
    inst = {}
    for s in ("BTC-USD.CC", "XRP-USD.CC"):
        rs = load_research_series(s, cache)
        rows = rs.rows
        inst[s] = {rows[k][0]: math.log(rows[k][1] / rows[k - 1][1]) for k in range(1, len(rows))
                   if rows[k - 1][1] > 0 and rows[k][1] > 0}
    r2 = mean_pairwise_correlation(inst)
    last = sorted(set(inst["BTC-USD.CC"]) & set(inst["XRP-USD.CC"]))[-756:]
    r3 = mean_pairwise_correlation({k: {d: inst[k][d] for d in last} for k in inst})
    print("  pair rho full", round(r2, 3), "count18", round(effective_count(2, r2), 3),
          "| last 756", round(r3, 3), "count18", round(effective_count(2, r3), 3))
    print("==== R5 yearly record (per reference instrument)")
    recs = sorted((LIVE / "artifacts" / "breadth").glob("breadth_*.json"))
    print("  files", [p.name for p in recs])
    doc = json.loads(recs[-1].read_text(encoding="utf-8"))
    print("  top-level keys", sorted(doc)[:20])
    print("==== membership drift: the 11-19 restatement's five")
    for s in ("S-BG-0238", "S-BG-0239", "S-BG-7685", "S-BG-11265", "S-BG-14325"):
        print("  ", s, "IN" if s in series else "OUT: " + str(rep["excluded"].get(s, "absent"))[:80])


if __name__ == "__main__":
    main()
