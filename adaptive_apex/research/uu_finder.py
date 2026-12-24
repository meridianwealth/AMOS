"""The UNKNOWN-UNKNOWN finder — the hypothesis-free tier, as a library module.

**THE GAP, NAMED BEFORE THE BUILD (R3).** CL-21: *"The unknown-unknown tier is
unbuilt, and its zero deadlocks the tier re-ruling ... no search module
exists."* The finder was DESIGNED, researched and break-tested (addendum 529:
a model-free battery on shared residual-shuffle resamples, Westfall-Young
min-p, a two-learner clustered MDA for attribution) and the NONE path was
measured by session 7d (`research/R-CL34-uu-new-shapes.md`, 2026-10-07) — but
both live only in scripts (`scripts/mc_uu_finder.py`,
`scripts/mc_uu_none_path.py`). `capability_inventory --check "unknown
unknown"` names those scripts and no module. What the estate does in the
finder's absence: the only edge it can see is the edge its eleven shapes
already NAME; `bg_progress.jsonl` has carried 0 cells at `unknown_unknown`.

THE TIER'S QUESTION AND ITS OUTPUT (the spec's words govern)
=============================================================
One model-free question — is this instrument's MEAN predictable beyond its own
null? — and one attribution: which shape cluster, or NONE. *"feature-
importance / clustering / anomaly search; output is a lead, never a
strategy."* A `Lead` therefore has NO path to `spawn()`: `edge_screen` makes a
UU record `spawnable=False`, and a lead becomes a strategy only by re-entering
as a known_unknown with a mechanism stated BEFORE a fresh screen (CL-34).

PORT FIDELITY, AND THE THREE PLACES IT DELIBERATELY DEPARTS
=============================================================
Every statistic, the null and the Westfall-Young combination are lifted line
for line from `mc_uu_finder.py`, and `tests/test_uu_finder.py` drives both
over the harness's own inputs and asserts identical numbers. Departures:

1. **The calendar is the series' REAL dates**, passed in. The harness read a
   synthetic calendar (`DATES`), which 7d's real-data leg names as a limit
   ("the CAL cluster reads a synthetic calendar on real series").
2. **A cluster whose input is absent is DROPPED and NAMED** — no partner
   series, no PARTNER cluster; no volume, no VOLUME cluster. The harness
   always had both; a real cell often has neither, and zero-filled features
   would be an invented input the learners can still split on.
3. **A series too short for the walk-forward is REFUSED**, not computed:
   the harness's tests sit on the last 1,500 bars after a 260-bar warm-up.

THE NONE PATH — two lanes, from 7d's measurement (grade D)
==========================================================
Rule A (RESIDUAL): project r_{t+1} on the in-vocabulary clusters only,
walk-forward out of sample, and run the model-free battery on what is left.
Rule B (TOP-CLUSTER): NONE when the attribution's top cluster is outside the
vocabulary. Measured: A alone files 29% of known-shape detections as new, B
8%, **A AND B 1%** at 17% recall. Hence the lanes: **NONE-STRONG = A and B;
NONE-WEAK = exactly one**, held for a second look on a later window, never a
map bump on one look. *That a NONE lead needs two independent looks before it
reaches the sitting is part of CL-34's formulation, RULED by Hussain on
2026-10-13 ("yes"; note under addendum 665) — before that, PROVISIONAL.*

THE MICROSTRUCTURE FLAG (from 7d's real-data leg, grade D)
==========================================================
On 32 real daily series, 7 of the 10 battery discoveries had PARTNER as top
cluster and 6 of those were foreign ADRs — the nonsynchronous-trading
signature (Lo & MacKinlay 1990). A PARTNER-led lead is still flagged
`microstructure_suspect`; since CL-249 the hold is the published-effect
catalogue's FIRST ENTRY (ruling (3), addendum 704), below.

THE PUBLISHED-EFFECT CHECK (CL-249, RULED by Hussain 2026-10-14, addendum 704)
=============================================================================
**THE GAP (R3).** A lead driven by an effect the literature already names
(lead-lag on a partner, volume with returns) was filed NONE — a NEW shape —
and would reach the sitting as a candidate for the shape map: 8 of the 10
real-data leads were exactly that. The ruling, as built:

1. Before the residual test the finder strips, besides the five
   in-vocabulary clusters, the clusters a replicated published effect names
   (`PUBLISHED_EFFECTS`: PARTNER, VOLUME).
2. A fired lead whose top cluster is one of them is filed `PUBLISHED`, with
   its citations and publication date, ONLY when the residual with that
   effect stripped no longer fires; otherwise it is `NONE-WEAK` and waits for
   its second look. (`scripts/mc_uu_improvements.py`'s CONFIRMED arm: 81% ->
   30% of published effects filed as new shapes, 82% -> 79% of novel
   structure still filed new.)
3. A `PUBLISHED` lead routes to the known tiers (`Lead.route`), never to the
   sitting as a new shape and never on UU's proposer budget.
4. VOL stays OFF the catalogue until a grade-A citation is found
   (`EXCLUDED_EFFECTS` says so by name).
5. When the finder is run on past data a paper counts only from its
   publication date: `find(as_of=...)`, defaulting to the series' own last
   date — dates are data, never the clock. The date is the journal's COVER
   month (McLean & Pontiff 2016: *"The publication date is determined by the
   year and month on the cover of the journal"*), taken at the month's LAST
   day: a later date can only file a lead NONE that hindsight would have
   called published, never the reverse.
6. Unchanged: strongest-first proposer order (CL-34).

With no catalogue entry known by `as_of`, or no partner and no volume input,
every number is the pre-CL-249 finder's, which is what keeps the port-
fidelity tests meaningful.

DEPENDENCIES
=============
numpy for the battery. The learners (ridge, random forest) are sklearn,
imported lazily as `research/trial_clustering.py` already does; sklearn is
AMBIENT, not declared (`requirements-dev.txt` records that gap and does not
close it — neither does this module). Absent, `attribute` refuses by name.

DETERMINISM
===========
Every random draw comes from a `numpy.random.Generator` the caller seeds. No
clock: dates are data.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

#: Warm-up bars before any statistic reads — the harness's `WARM`.
WARM = 260
#: The walk-forward test span — the harness's last-1,500-bars design.
TEST_LEN = 1500
#: The fewest bars a cell may have: warm-up, the test span and 100 bars of
#: first-block training. R1 — chosen a priori from the harness's own design.
MIN_BARS = WARM + TEST_LEN + 100
#: Resamples for the battery — the harness's `K_NULL` (299).
BATTERY_DRAWS = 299
#: Resamples for the residual battery — the NONE-path harness's `K` (199).
RESIDUAL_DRAWS = 199
#: The level the battery and the residual battery fire at (529, 7d).
LEVEL = 0.05

CLUSTERS = {"TREND": ["lag1", "lag2", "lag3", "lag5", "mom60"], "MA": ["dma20", "dma100"],
            "OSC": ["rsi14"], "BRK": ["rng20", "rng100"], "VOL": ["vol20", "abslag1"],
            "CAL": ["dom", "dow"], "PARTNER": ["plag1", "plag2"],
            "VOLUME": ["volz", "volz_lag1"], "INTERACT": ["lag12"]}
#: The clusters the eleven shapes already name (7d, a priori from the map's
#: own comments). VOL is sizing, not a mean predictor; PARTNER, VOLUME and
#: INTERACT have no shape.
VOCABULARY = ("TREND", "MA", "OSC", "BRK", "CAL")
#: Where an in-vocabulary lead goes: the shape(s) the proposer may name.
CLUSTER_SHAPES = {"TREND": ("trend",), "MA": ("ma_cross", "stretch"),
                  "OSC": ("oscillator_extreme",), "BRK": ("breakout",),
                  "CAL": ("calendar",)}


@dataclass(frozen=True)
class Citation:
    """One paper behind a published effect. `published_on` is the LAST day
    of the journal's cover month (see the module note, ruling (5))."""

    authors: str
    year: int
    venue: str
    published_on: str
    note: str = ""
    #: F01 / CL-1673: the paper's OWN sample, as read in its full text, and the market it
    #: sampled ("crypto"). McLean & Pontiff's out-of-sample plateau runs from `sample_end`
    #: to `published_on`. Empty means NOT READ in full (never guessed from an abstract,
    #: addendum 1833), and the plateaus stay a stated absence for that paper.
    sample_start: str = ""
    sample_end: str = ""
    sample_market: str = ""

    def label(self) -> str:
        return f"{self.authors} ({self.year}), {self.venue}, published {self.published_on}"


@dataclass(frozen=True)
class PublishedEffect:
    """A cluster the literature names, with its papers in date order."""

    cluster: str
    effect: str
    citations: Tuple[Citation, ...]
    #: Families of the KNOWN tiers that hunt an effect of this cluster — where a
    #: PUBLISHED lead points. R1 — chosen a priori from each family's own
    #: declared mechanism (`family_scope`: lead_lag follows a leader's move;
    #: volume_spike reads the instrument's own volume). A pointer, never a spawn.
    known_families: Tuple[str, ...] = ()

    def known_by(self, as_of: str) -> Tuple[Citation, ...]:
        return tuple(c for c in self.citations if c.published_on <= as_of)


#: CL-249 ruling (1): only effects with a replicated, peer-reviewed citation.
#: R1 — BASIS: primary sources, dates verified 2026-10-14 against each journal
#: record (Crossref / publisher; research/R-F08-cross-rule-and-published.md §2).
PUBLISHED_EFFECTS: Dict[str, PublishedEffect] = {
    "PARTNER": PublishedEffect(
        "PARTNER", "cross-security lead-lag; nonsynchronous (stale) prices",
        (Citation("Lo & MacKinlay", 1990, "Review of Financial Studies 3(2) 175-205",
                  "1990-04-30", "cover April 1990; NBER w2977, May 1989"),
         Citation("Hou", 2007, "Review of Financial Studies 20(4) 1113-1138",
                  "2007-07-31", "cover July 2007; online 22 Jan 2007")),
        ("lead_lag",)),
    "VOLUME": PublishedEffect(
        "VOLUME", "volume decides whether a return continues or reverses",
        (Citation("Llorente, Michaely, Saar & Wang", 2002,
                  "Review of Financial Studies 15(4) 1005-1047", "2002-11-30",
                  "cover 'Autumn 2002' (JSTOR) vs July 2002 (Crossref): the later "
                  "reading taken"),
         Citation("Bianchi, Babiak & Dickerson", 2022,
                  "Journal of Banking & Finance 142, 106547", "2022-09-30",
                  "cover September 2022; a single study in crypto, not yet replicated",
                  # F01 / CL-1673: R1 primary source, read in full 2026-12-24 (Riksbank
                  # WP 413, May 2022, s2.1: "sampled daily from March 1, 2017 to March 1,
                  # 2022"); research/cl1673/sample_periods_2026-12-24.md
                  sample_start="2017-03-01", sample_end="2022-03-01",
                  sample_market="crypto")),
        ("volume_spike",)),
}
#: CL-249 ruling (4): considered and kept OFF, by name.
EXCLUDED_EFFECTS = {
    "VOL": ("a volatility-conditioned mean: no grade-A citation found; on the "
            "catalogue it cut novel recall from 79% to 61% (addendum 704)"),
}
PUBLISHED_ROUTE = "KNOWN TIERS"


def catalogue_on(as_of: str, present: Sequence[str],
                 catalogue: Optional[Mapping[str, PublishedEffect]] = None) -> Tuple[str, ...]:
    """The catalogue clusters known by `as_of` AND carried by this cell."""
    catalogue = PUBLISHED_EFFECTS if catalogue is None else catalogue
    return tuple(c for c in catalogue
                 if c in present and catalogue[c].known_by(as_of))


def _iso(d) -> str:
    return d.isoformat()[:10] if hasattr(d, "isoformat") else str(d)[:10]


class FinderRefused(Exception):
    """The finder declined a cell rather than compute something it cannot."""


class FinderUnavailable(FinderRefused):
    """A required learner library is not importable here."""


# ---------------------------------------------------------------- statistics
# Lifted from scripts/mc_uu_finder.py; identical arithmetic.

def bicorr_stat(x, windows=10):
    n = len(x); L_w = n // windows; best = 0.0
    for k in range(windows):
        z = x[k * L_w:(k + 1) * L_w]; z = (z - z.mean()) / z.std(); n_w = len(z)
        L = int(n_w ** 0.4); H = 0.0; df = 0
        for r_ in range(1, L):
            for s_ in range(r_ + 1, L + 1):
                c = float((z[:n_w - s_] * z[r_:n_w - s_ + r_] * z[s_:]).mean())
                H += (n_w - s_) * c * c; df += 1
        best = max(best, (H - df) / math.sqrt(2 * df))
    return best


def vr_z(r, q):
    n = len(r); mu = r.mean(); d = r - mu
    s2 = float(d @ d) / n
    rq = np.convolve(r, np.ones(q), "valid"); vq = float(((rq - q * mu) ** 2).mean()) / q
    vr = vq / s2
    theta = 0.0
    for j in range(1, q):
        dj = float((d[j:] ** 2 * d[:-j] ** 2).sum()) / (float(d @ d) ** 2)
        theta += (2 * (q - j) / q) ** 2 * dj
    return (vr - 1) / math.sqrt(max(theta, 1e-12))


def mvr_stat(r):
    return max(abs(vr_z(r, q)) for q in (2, 5, 10, 20))


def fisher_g_stat(r):
    x = r - r.mean(); I = np.abs(np.fft.rfft(x)[1:]) ** 2; I = I[: (len(x) - 1) // 2]
    return float(I.max() / I.sum())


def perm_entropy(x, D=4):
    idx = np.argsort(np.lib.stride_tricks.sliding_window_view(x, D), axis=1)
    keys = (idx * (D ** np.arange(D))).sum(1)
    _, cnt = np.unique(keys, return_counts=True); p = cnt / cnt.sum()
    return float(-(p * np.log(p)).sum() / math.log(math.factorial(D)))


def neg_pe_stat(x):
    return -perm_entropy(x)


def vol_path(r):
    n = len(r); v = np.sqrt(np.convolve(r ** 2, np.ones(20) / 20, "full")[:n])
    v = np.concatenate([[v[0]], v[:-1]])
    return np.maximum(v, 0.2 * float(r.std()) + 1e-12)


def residual_shuffle(r, rng, v=None):
    """THE NULL: r / lagged vol, permuted, re-scaled by the ORIGINAL vol path."""
    v = vol_path(r) if v is None else v
    a = v * rng.permutation(r / v)
    sd = float(r.std()); a = np.clip(a, -10 * sd, 10 * sd); return a - a.mean() + r.mean()


def closes_from(r):
    """A price path from log returns, starting at 100 (the harness's helper)."""
    return 100.0 * np.exp(np.cumsum(r))


# ---------------------------------------------------------------- features

def _calendar(dates: Sequence) -> Tuple[np.ndarray, np.ndarray]:
    """Day-of-month ordinal (trading-day count within the month) and weekday."""
    dom = np.zeros(len(dates)); k = 0; last = None
    for i, dt in enumerate(dates):
        if (dt.year, dt.month) != last:
            last = (dt.year, dt.month); k = 0
        k += 1; dom[i] = k
    return dom, np.array([dt.weekday() for dt in dates], dtype=float)


def clusters_for(*, has_partner: bool, has_volume: bool) -> Dict[str, List[str]]:
    """The clusters a cell can carry; absent inputs drop their cluster."""
    out = dict(CLUSTERS)
    if not has_partner:
        out.pop("PARTNER")
    if not has_volume:
        out.pop("VOLUME")
    return out


def features(r, partner, vol, dates, *, clusters=None):
    """Causal features at t; the target is r_{t+1}. Partner / volume may be None."""
    clusters = clusters or clusters_for(has_partner=partner is not None,
                                        has_volume=vol is not None)
    px = closes_from(r); n = len(r)

    def lag(a, k):
        return np.concatenate([np.zeros(k), a[:-k]])
    c = np.concatenate([[0.0], np.cumsum(px)])

    def sma(k):
        out = np.full(n, np.nan); out[k - 1:] = (c[k:] - c[:-k]) / k; return out

    def roll_max(k):
        pad = np.concatenate([np.full(k - 1, px[0]), px])
        return np.lib.stride_tricks.sliding_window_view(pad, k).max(1)

    def roll_min(k):
        pad = np.concatenate([np.full(k - 1, px[0]), px])
        return np.lib.stride_tricks.sliding_window_view(pad, k).min(1)
    d = np.diff(px, prepend=px[0]); g = np.maximum(d, 0); l = np.maximum(-d, 0)
    ag = np.convolve(g, np.ones(14) / 14, "full")[:n]; al = np.convolve(l, np.ones(14) / 14, "full")[:n]
    rsi = np.where(al == 0, 100.0, 100.0 - 100.0 / (1.0 + ag / np.where(al == 0, 1.0, al)))
    vol20 = np.sqrt(np.convolve(r ** 2, np.ones(20) / 20, "full")[:n])
    mom60 = np.log(px / np.concatenate([np.full(60, px[0]), px[:-60]]))
    dom, dow = _calendar(dates)
    F = {"lag1": r, "lag2": lag(r, 1), "lag3": lag(r, 2), "lag5": lag(r, 4), "mom60": mom60,
         "dma20": np.log(px / np.where(np.isnan(sma(20)), px, sma(20))),
         "dma100": np.log(px / np.where(np.isnan(sma(100)), px, sma(100))),
         "rsi14": rsi, "rng20": (px - roll_min(20)) / np.maximum(roll_max(20) - roll_min(20), 1e-9),
         "rng100": (px - roll_min(100)) / np.maximum(roll_max(100) - roll_min(100), 1e-9),
         "vol20": vol20, "abslag1": np.abs(r), "dom": dom, "dow": dow, "lag12": r * lag(r, 1)}
    if partner is not None:
        F["plag1"] = partner; F["plag2"] = lag(partner, 1)
    if vol is not None:
        lv = np.log(vol); volz = (lv - np.convolve(lv, np.ones(60) / 60, "full")[:n]) / 0.3
        F["volz"] = volz; F["volz_lag1"] = volz * r
    names = [f for cl in clusters.values() for f in cl]
    X = np.nan_to_num(np.column_stack([F[k] for k in names]), nan=0.0, posinf=0.0, neginf=0.0)
    return X, names


def assert_causal(feature_fn, r, partner, vol, dates, checks=None):
    """A feature at t must equal its value when the series is truncated at t."""
    n = len(r)
    checks = checks or (n // 2, (3 * n) // 4, n - 2)
    X_full, names = feature_fn(r, partner, vol, dates)
    for t in checks:
        X_t, _ = feature_fn(r[: t + 1], None if partner is None else partner[: t + 1],
                            None if vol is None else vol[: t + 1], dates[: t + 1])
        bad = [names[j] for j in range(len(names))
               if not np.isclose(X_full[t, j], X_t[t, j], atol=1e-9, rtol=1e-7)]
        if bad:
            raise FinderRefused(f"NON-CAUSAL feature(s) refused: {bad} (value at t={t} "
                                "changes when the future is removed)")
    return True


def _sklearn():
    try:
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.linear_model import Ridge
    except ImportError as exc:     # pragma: no cover — environment-dependent
        raise FinderUnavailable(
            "sklearn is not importable here; the finder's learners need it. It is "
            "ambient in this estate, not declared (requirements-dev.txt).") from exc
    return Ridge, RandomForestRegressor


def ridge_r2_stat(r, X):
    Ridge, _ = _sklearn()
    y = np.concatenate([r[1:], [0.0]]); X = X[:-1]; y = y[:-1]; n = len(y)
    edges = np.linspace(n - TEST_LEN, n, 4).astype(int); preds = np.full(n, np.nan)
    for b in range(3):
        tr = slice(WARM, edges[b]); te = slice(edges[b], edges[b + 1])
        mu = X[tr].mean(0); sd = X[tr].std(0) + 1e-12
        preds[te] = Ridge(alpha=10.0).fit((X[tr] - mu) / sd, y[tr]).predict((X[te] - mu) / sd)
    m = ~np.isnan(preds); yt = y[m]; pt = preds[m]
    return 1 - float(((yt - pt) ** 2).sum() / ((yt - yt.mean()) ** 2).sum())


def _check_cell(r, partner, vol, dates):
    n = len(r)
    if n < MIN_BARS:
        raise FinderRefused(f"{n} bars < {MIN_BARS} (warm-up {WARM} + test {TEST_LEN} + 100): "
                            "the walk-forward has nothing to train on — refused, not computed")
    if len(dates) != n:
        raise FinderRefused(f"{len(dates)} dates for {n} returns")
    for name, s in (("partner", partner), ("volume", vol)):
        if s is not None and len(s) != n:
            raise FinderRefused(f"{name} has {len(s)} bars for {n} returns")
    if not np.all(np.isfinite(r)):
        raise FinderRefused("a non-finite return; the null cannot permute it")


def battery_p(r, partner, vol, dates, rng, draws=BATTERY_DRAWS):
    """Five statistics on ONE set of residual-shuffle resamples; Westfall-Young min-p."""
    rw = r[WARM:]; v = vol_path(rw)
    clusters = clusters_for(has_partner=partner is not None, has_volume=vol is not None)

    def stats(a, full):
        x = (a - a.mean()) / vol_path(a)
        X, _ = features(full, partner, vol, dates, clusters=clusters)
        return np.array([bicorr_stat(x), mvr_stat(a), fisher_g_stat(a), neg_pe_stat(a),
                         ridge_r2_stat(full, X)])
    obs = stats(rw, r)
    null = np.empty((draws, 5))
    for i in range(draws):
        a = residual_shuffle(rw, rng, v); full = np.concatenate([r[:WARM], a])
        null[i] = stats(a, full)
    p_obs = (1 + (null >= obs).sum(0)) / (draws + 1)
    ranks = (null[None, :, :] >= null[:, None, :]).sum(1)
    p_null = ranks / draws
    p_batt = (1 + (p_null.min(1) <= p_obs.min()).sum()) / (draws + 1)
    return dict(zip(("bicorr", "mvr", "fisher_g", "perm_ent", "ridge"), p_obs.tolist())), float(p_batt)


def walk_forward_r2(X, y, rng, n_blocks=3, test_len=TEST_LEN):
    Ridge, RandomForestRegressor = _sklearn()
    n = len(y); edges = np.linspace(n - test_len, n, n_blocks + 1).astype(int)
    out = {}
    for kind in ("linear", "tree"):
        preds = np.full(n, np.nan); models = []
        for b in range(n_blocks):
            tr = slice(WARM, edges[b]); te = slice(edges[b], edges[b + 1])
            if kind == "linear":
                mu = X[tr].mean(0); sd = X[tr].std(0) + 1e-12
                m = Ridge(alpha=10.0).fit((X[tr] - mu) / sd, y[tr]); pred = m.predict((X[te] - mu) / sd)
                models.append((m, te, tr, mu, sd))
            else:
                m = RandomForestRegressor(n_estimators=80, max_depth=4, min_samples_leaf=30,
                                          max_features=0.5, random_state=int(rng.integers(0, 2 ** 31)),
                                          n_jobs=1).fit(X[tr], y[tr])
                pred = m.predict(X[te]); models.append((m, te, tr, None, None))
            preds[te] = pred
        mask = ~np.isnan(preds); yt = y[mask]; pt = preds[mask]
        out[kind] = (1 - float(((yt - pt) ** 2).sum() / ((yt - yt.mean()) ** 2).sum()), models)
    best = max(out, key=lambda k: out[k][0])
    return out[best][0], out[best][1], best


def _predict(mt, Xb):
    m, te, tr, mu, sd = mt
    return m.predict((Xb - mu) / sd) if mu is not None else m.predict(Xb)


def clustered_mda(X, y, models, names, rng, clusters):
    imp = {}
    base = np.full(len(y), np.nan)
    for mt in models:
        base[mt[1]] = _predict(mt, X[mt[1]])
    mask = ~np.isnan(base); ss = ((y[mask] - y[mask].mean()) ** 2).sum()
    r2_base = 1 - ((y[mask] - base[mask]) ** 2).sum() / ss
    for cl, feats in clusters.items():
        cols = [names.index(f) for f in feats]; preds = np.full(len(y), np.nan)
        for mt in models:
            te = mt[1]; Xp = X[te].copy()
            perm = rng.permutation(Xp.shape[0]); Xp[:, cols] = Xp[perm][:, cols]
            preds[te] = _predict(mt, Xp)
        imp[cl] = float(r2_base - (1 - ((y[mask] - preds[mask]) ** 2).sum() / ss))
    return imp


def attribute(r, partner, vol, dates, rng):
    """The two learners' clustered MDA; DESCRIPTIVE, read only where the battery fired."""
    clusters = clusters_for(has_partner=partner is not None, has_volume=vol is not None)
    X, names = features(r, partner, vol, dates, clusters=clusters)
    y = np.concatenate([r[1:], [0.0]]); X = X[:-1]; y = y[:-1]
    r2, models, learner = walk_forward_r2(X, y, rng)
    imp = clustered_mda(X, y, models, names, rng, clusters)
    top = max(imp, key=imp.get)
    return r2, imp, top, learner


def project_residual(r, partner, vol, dates, vocab, seed, blocks=6, start=800):
    """Rule A's projection: r_{t+1} on the in-vocabulary clusters only, OOS."""
    Ridge, RandomForestRegressor = _sklearn()
    clusters = clusters_for(has_partner=partner is not None, has_volume=vol is not None)
    X, names = features(r, partner, vol, dates, clusters=clusters)
    y = np.concatenate([r[1:], [0.0]])[:-1]; X = X[:-1]
    cols = [names.index(f) for cl in vocab for f in clusters[cl]]
    n = len(y); edges = np.linspace(start, n, blocks + 1).astype(int)
    if not cols:
        e = y[start:]; return e - e.mean()
    Xv = X[:, cols]; pred = np.full(n, np.nan)
    for b in range(blocks):
        tr = slice(WARM, edges[b]); te = slice(edges[b], edges[b + 1])
        mu = Xv[tr].mean(0); sd = Xv[tr].std(0) + 1e-12
        p1 = Ridge(alpha=10.0).fit((Xv[tr] - mu) / sd, y[tr]).predict((Xv[te] - mu) / sd)
        p2 = RandomForestRegressor(n_estimators=60, max_depth=4, min_samples_leaf=40, max_features=0.6,
                                   random_state=seed + b, n_jobs=1).fit(Xv[tr], y[tr]).predict(Xv[te])
        pred[te] = 0.5 * (p1 + p2)
    e = y[start:] - pred[start:]
    return e - e.mean()


def residual_battery_p(e, rng, draws=RESIDUAL_DRAWS):
    v = vol_path(e)

    def stats(a):
        x = (a - a.mean()) / vol_path(a)
        return np.array([bicorr_stat(x), mvr_stat(a), fisher_g_stat(a), neg_pe_stat(a)])
    obs = stats(e); null = np.empty((draws, 4))
    for i in range(draws):
        null[i] = stats(residual_shuffle(e, rng, v))
    p_obs = (1 + (null >= obs).sum(0)) / (draws + 1)
    ranks = (null[None, :, :] >= null[:, None, :]).sum(1); p_null = ranks / draws
    return float((1 + (p_null.min(1) <= p_obs.min()).sum()) / (draws + 1))


# ---------------------------------------------------------------- the lead

NO_LEAD = "NO LEAD"
SHAPE_LEAD = "SHAPE"
NONE_STRONG = "NONE-STRONG"
NONE_WEAK = "NONE-WEAK"
#: CL-249: a fired lead a dated, replicated published effect explains.
PUBLISHED = "PUBLISHED"


@dataclass(frozen=True)
class Lead:
    """What the finder hands on. Never a strategy: there is no spawn path."""

    instrument: str
    p_battery: float
    fired: bool
    lane: str
    top_cluster: Optional[str]
    top_vocab_cluster: Optional[str]
    rule_a_none: Optional[bool]
    rule_b_none: Optional[bool]
    p_residual: Optional[float]
    learner: Optional[str]
    importances: Dict[str, float] = field(default_factory=dict)
    clusters_dropped: Tuple[str, ...] = ()
    microstructure_suspect: bool = False
    p_each: Dict[str, float] = field(default_factory=dict)
    #: CL-249 — set only on a PUBLISHED lead.
    published_effect: Optional[str] = None
    citations: Tuple[str, ...] = ()
    published_on: Optional[str] = None
    known_families: Tuple[str, ...] = ()
    #: The date the catalogue was read at, and the clusters it stripped.
    catalogue_as_of: Optional[str] = None
    catalogue_stripped: Tuple[str, ...] = ()

    @property
    def spawnable(self) -> bool:
        return False

    @property
    def candidate_shapes(self) -> Tuple[str, ...]:
        """In-vocabulary leads name the shapes the proposer may state."""
        if self.lane == SHAPE_LEAD and self.top_vocab_cluster:
            return CLUSTER_SHAPES.get(self.top_vocab_cluster, ())
        return ()

    @property
    def proposer_eligible(self) -> bool:
        """A NONE-WEAK lead waits for a second look (CL-34, RULED 2026-10-13); a
        PARTNER-led lead waits for a stale-price check (still PROVISIONAL: the
        ruling's text does not name it)."""
        return (self.fired and not self.microstructure_suspect
                and self.lane in (SHAPE_LEAD, NONE_STRONG))

    @property
    def route(self) -> Optional[str]:
        """Where the lead goes. A PUBLISHED lead goes to the known tiers and
        never spends UU's proposer budget (CL-249 ruling (3))."""
        if not self.fired:
            return None
        if self.lane == PUBLISHED:
            return PUBLISHED_ROUTE
        if self.proposer_eligible:
            return "PROPOSER"
        return "SECOND LOOK" if self.lane == NONE_WEAK else "HELD"


def find(instrument: str, r, dates, rng, *, partner=None, vol=None,
         vocab: Sequence[str] = VOCABULARY,
         battery_draws: int = BATTERY_DRAWS,
         residual_draws: int = RESIDUAL_DRAWS,
         as_of=None,
         catalogue: Optional[Mapping[str, PublishedEffect]] = None) -> Lead:
    """Run the battery; where it fires, attribute and file the lane.

    `as_of` is the date the literature is read at (ruling (5)); `None` means
    the series' own last date. `catalogue={}` is the pre-CL-249 finder.
    """
    r = np.asarray(r, dtype=float)
    partner = None if partner is None else np.asarray(partner, dtype=float)
    vol = None if vol is None else np.asarray(vol, dtype=float)
    _check_cell(r, partner, vol, dates)
    dropped = tuple(c for c in CLUSTERS
                    if c not in clusters_for(has_partner=partner is not None,
                                             has_volume=vol is not None))
    p_each, pb = battery_p(r, partner, vol, dates, rng, draws=battery_draws)
    fired = pb <= LEVEL
    if not fired:
        return Lead(instrument, pb, False, NO_LEAD, None, None, None, None, None, None,
                    clusters_dropped=dropped, p_each=p_each)
    present = clusters_for(has_partner=partner is not None, has_volume=vol is not None)
    vocab = tuple(c for c in vocab if c in present)
    as_of = _iso(dates[-1] if as_of is None else as_of)
    cat_map = PUBLISHED_EFFECTS if catalogue is None else catalogue
    cat = catalogue_on(as_of, tuple(present), cat_map)
    known = vocab + cat
    # ruling (1): the residual strips the published clusters too.
    e = project_residual(r, partner, vol, dates, known, seed=int(rng.integers(0, 2 ** 31)))
    pr = residual_battery_p(e, rng, draws=residual_draws)
    r2, imp, top, learner = attribute(r, partner, vol, dates, rng)
    top_vocab = max(vocab, key=lambda c: imp[c]) if vocab else None
    return _file(instrument, pb, pr, imp, top, top_vocab, learner, vocab, cat, cat_map,
                 as_of, dropped, p_each)


def _file(instrument, pb, pr, imp, top, top_vocab, learner, vocab, cat, cat_map,
          as_of, dropped, p_each) -> Lead:
    """The FILING of a fired lead, separated from the computation so the
    ruled decision table can be driven directly (tests, `scripts/
    mc_cl249_published_check.py`) without a battery."""
    known = tuple(vocab) + tuple(cat)
    a_none = pr <= LEVEL
    b_none = top not in known
    pub = {}
    if top in cat and not a_none:
        # ruling (2): PUBLISHED only when the effect EXPLAINS the structure.
        lane = PUBLISHED
        cites = cat_map[top].known_by(as_of)
        pub = dict(published_effect=top, citations=tuple(c.label() for c in cites),
                   published_on=cites[0].published_on,
                   known_families=cat_map[top].known_families)
    elif top in cat:
        lane = NONE_WEAK        # something beyond the published effect remains
    elif a_none and b_none:
        lane = NONE_STRONG
    elif a_none or b_none:
        lane = NONE_WEAK
    else:
        lane = SHAPE_LEAD
    return Lead(instrument, pb, True, lane, top, top_vocab, a_none, b_none, pr, learner,
                importances=imp, clusters_dropped=dropped,
                microstructure_suspect=(top == "PARTNER"), p_each=p_each,
                catalogue_as_of=as_of, catalogue_stripped=tuple(cat), **pub)
