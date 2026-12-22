r"""THE MACHINE'S PROCESS COUNT AND COMMIT CHARGE, WATCHED — F182 / CL-1467 (2026-12-22).

THE GAP, NAMED BEFORE THE BUILD (R3). Nothing in the estate counted processes or
read commit charge against the commit limit. From the 2026-12-10 boot a leak of
processes ran for about 95 h until system commit was exhausted (5,447 processes at
the first Resource-Exhaustion-Detector event, 8,737 at the unclean reboot of
2026-12-17), and the only witness was the Windows event log, which no session or
rule reads. The disk was watched (`health/disk_watch.py`, CL-717); this machine
resource was not.

WHAT THIS DOES.
  * `observe(root, now)` takes one sample at most every `SAMPLE_EVERY_S`: one
    `GetPerformanceInfo` call (commit, the commit LIMIT read at every sample
    because Windows' limit is soft and moves with the page file, processes,
    threads, handles) and one per-image process count (the top `TOP_IMAGES`).
    A failed read writes a row carrying the error, so an absent reading is on
    the record; off Windows nothing is sampled.
  * `assess(rows, now)` reads two series over a trailing `WINDOW_S`, each by a
    Theil-Sen slope (the median of pairwise slopes) in each of `PARTS` equal
    parts. A median, not a least-squares line, because the real series carries
    an impossible reading (Processes = 1 between 6,978 and 7,239). A rise counts
    only when EVERY part rises (persistence: a session wave or a held job rises
    in one part and stops).
      PROCESSES (R2, trial 2): a LEAK is one of the top `CONC_TOP` grown images
              rising ON ITS OWN in every part faster than `PROC_MIN_RISE_PER_H`, by
              at least `IMG_MIN_RISE`, while the top `CONC_TOP` images hold at
              least `CONC_MIN` of the window's growth (a session wave grows a mix
              of images; trial 1 found a total-count slope pages on waves). P1 on
              a leak; P0 when the total is also >= `PROC_P0_MULT` x the baseline
              (the `BASELINE_Q` quantile of the last `BASELINE_S`).
      COMMIT: P0 at `COMMIT_P0_PCT` of the limit, P1 at `COMMIT_P1_PCT`; its
              sustained rise pages ONLY beside a process leak (P0 when it
              reaches the limit within `P0_HORIZON_S`, P1 within `P1_HORIZON_S`):
              alone, trial 1 found it pages on overlapping held jobs.
    Every assessment names the images whose count grew most over the window
    (the median of the first part against the last); the leaking image found is
    the name on the page.
  * `alerts/rules.py` `machine_resources` turns a tier into a candidate; the
    daily digest carries `describe`'s line, paging or not.
  * SHADOW (2026-12-22, amos-assistant's word on R-CL1467-1, option (a)): while
    `LEAK_SHADOW` is True only the two commit FLOORS page (`page`). The leak rule
    and the commit trend are computed, recorded and shown in the digest marked
    "shadow, not paged", because neither passed its gate (trials 1 and 2 NOT
    ADOPTED). `tier` stays the full rule's verdict, so the gate and a trial 3
    read what they always read; only the page is narrowed.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The row asks that a leak be told
early with the leaking image named. This also: watches commit independently of
the count (a leak of few, heavy processes) and the count independently of commit
(a leak of many light ones, which commit cannot see); keeps a dated record a
later diagnosis can read (the record the 12-10 leak lacked); reads the limit at
each sample rather than assuming one; and refuses a trend from too few samples,
which is a diagnostic, never "nothing is wrong".

THRESHOLDS, WITH THEIR PROVENANCE (R1; research/R-CL1467-process-commit-watch.md
step 2 carries the sources, sections 5-8 the two trials). PROVISIONAL R-CL1467-1.
  * `COMMIT_P1_PCT` 75 — PRIMARY SOURCE, graded B: Microsoft's PerfGuide "Out of
    System Committed Memory" ("over 75%, then the system is close to running out
    of memory"); no measurement behind it. Healthy peak measured 31.6 % (derived
    from data, 2026-12-17..22).
  * `COMMIT_P0_PCT` 90 — CHOSEN A PRIORI, alone: a round second line well
    under the vendor's own detector, which waits for 99.99 %. The monitoring
    products' 90s are physical-memory figures, so they are context and not
    provenance (research note, addendum-1833 notes).
  * `P1_HORIZON_S` 7 days, `P0_HORIZON_S` 24 h — the disk watch's horizons, for
    its reasons (one responder by Telegram).
  * `WINDOW_S` 12 h, `PARTS` 3 — CHOSEN A PRIORI; persistence is CL-742's B3 fix
    carried over, because healthy commit swung 61 GB in five days (measured).
  * `PROC_MIN_RISE_PER_H` 5, `IMG_MIN_RISE` 50, `CONC_TOP` 2, `CONC_MIN` 0.7,
    `PROC_P0_MULT` 3 — CHOSEN A PRIORI on the gate's development seeds (trial 2,
    research note section 6): no source gives a process threshold (Russinovich:
    "most resources in Windows have no fixed upper bound"). The measured leak
    averaged 51 /h; healthy is about 560. The mixed-wave assumption behind
    `CONC_MIN` is a model, checked against this module's own record.
  * `COMMIT_MIN_RISE_PER_H` 0.5 GB — CHOSEN A PRIORI, a rise a held job's
    plateau does not reach; the measured leak rose about 4.6 GB/h.
  * `BASELINE_S` 7 days, `BASELINE_Q` 0.10 — CHOSEN A PRIORI: a week's rhythm,
    its quiet hours.
  * `SAMPLE_EVERY_S` 15 min, `MIN_SAMPLES` 8, `STALE_S` 2 h — the disk watch's
    cadence and staleness; eight samples (2 h) before any slope.
"""
from __future__ import annotations

import collections
import json
import os
import sys
from typing import Callable, Dict, List, Mapping, Optional, Sequence

STORE_REL = "data/health/machine_resources.jsonl"

SAMPLE_EVERY_S = 15 * 60
WINDOW_S = 12 * 3600
PARTS = 3
MIN_SAMPLES = 8
STALE_S = 2 * 3600
TOP_IMAGES = 25
NAME_IMAGES = 4

COMMIT_P1_PCT = 75.0
COMMIT_P0_PCT = 90.0
P1_HORIZON_S = 7 * 86400
P0_HORIZON_S = 24 * 3600
COMMIT_MIN_RISE_PER_H = 0.5e9

PROC_MIN_RISE_PER_H = 5.0
IMG_MIN_RISE = 50.0
# R2 (trial 2): a leak grows one or two images, a session wave grows a mix
CONC_TOP = 2
CONC_MIN = 0.7
PROC_P0_MULT = 3.0
BASELINE_S = 7 * 86400
BASELINE_Q = 0.10

#: CHOSEN A PRIORI (2026-12-22): the leak rule did not pass its gate, so it is
#: shown and never paged until a trial 3 on this module's own recorded days.
LEAK_SHADOW = True

GB = 1e9


def read_performance() -> dict:
    """One `GetPerformanceInfo` call: commit and its limit in bytes, and the counts."""
    import ctypes

    class _PI(ctypes.Structure):
        _fields_ = ([("cb", ctypes.c_ulong)]
                    + [(n, ctypes.c_size_t) for n in (
                        "CommitTotal", "CommitLimit", "CommitPeak", "PhysicalTotal",
                        "PhysicalAvailable", "SystemCache", "KernelTotal", "KernelPaged",
                        "KernelNonpaged", "PageSize")]
                    + [("HandleCount", ctypes.c_ulong), ("ProcessCount", ctypes.c_ulong),
                       ("ThreadCount", ctypes.c_ulong)])
    pi = _PI()
    pi.cb = ctypes.sizeof(pi)
    if not ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(pi), pi.cb):   # type: ignore[attr-defined]
        raise OSError(f"GetPerformanceInfo failed: {ctypes.GetLastError()}")   # type: ignore[attr-defined]
    return {"commit": int(pi.CommitTotal * pi.PageSize), "commit_limit": int(pi.CommitLimit * pi.PageSize),
            "processes": int(pi.ProcessCount), "threads": int(pi.ThreadCount),
            "handles": int(pi.HandleCount)}


def count_images() -> Dict[str, int]:
    """{image name, lower case: count} for every process visible to this user."""
    import psutil
    c: collections.Counter = collections.Counter()
    for p in psutil.process_iter(["name"]):
        c[(p.info.get("name") or "?").lower()] += 1
    return dict(c)


def read(root: str) -> List[dict]:
    from adaptive_apex.governance import jsonl_rows
    p = os.path.join(root, STORE_REL)
    if not os.path.exists(p):
        return []
    return jsonl_rows.rows(p, strict=False)


def observe(root: str, *, now: float, rows: Optional[Sequence[Mapping]] = None,
            perf: Optional[Callable[[], dict]] = None, images: Optional[Callable[[], Dict[str, int]]] = None,
            write: bool = True) -> List[dict]:
    """Take the due sample and append it; return the rows written (none if not due
    or off Windows with no reader given)."""
    from adaptive_apex.governance.locked_append import append_line
    if perf is None:
        if not sys.platform.startswith("win"):
            return []
        perf = read_performance
    images = count_images if images is None else images
    rows = read(root) if rows is None else rows
    last = max((float(r["at"]) for r in rows if isinstance(r.get("at"), (int, float))), default=float("-inf"))
    if now - last < SAMPLE_EVERY_S:
        return []
    row: dict = {"at": now}
    try:
        row.update(perf())
    except (OSError, AttributeError, ValueError) as e:
        row["error"] = repr(e)[:200]
    try:
        top = sorted(images().items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_IMAGES]
        row["images"] = dict(top)
    except Exception as e:                                  # noqa: BLE001
        row["images_error"] = repr(e)[:200]
    if write:
        append_line(os.path.join(root, STORE_REL), json.dumps(row, sort_keys=True))
    return [row]


def theil_sen(pts: Sequence[tuple]) -> Optional[float]:
    """The median of the pairwise slopes (per second); None under two points."""
    slopes = [(f2 - f1) / (t2 - t1) for i, (t1, f1) in enumerate(pts)
              for (t2, f2) in pts[i + 1:] if t2 != t1]
    if not slopes:
        return None
    slopes.sort()
    n = len(slopes)
    return slopes[n // 2] if n % 2 else 0.5 * (slopes[n // 2 - 1] + slopes[n // 2])


def _median(xs: Sequence[float]) -> float:
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def _quantile(xs: Sequence[float], q: float) -> float:
    s = sorted(xs)
    return s[min(len(s) - 1, max(0, int(q * (len(s) - 1))))]


def _parts(pts: Sequence[tuple], *, now: float, parts: int) -> List[List[tuple]]:
    lo = now - WINDOW_S
    out = []
    for j in range(parts):
        a, b = lo + j * WINDOW_S / parts, lo + (j + 1) * WINDOW_S / parts
        out.append([p for p in pts if (a <= p[0] < b) or (j == parts - 1 and p[0] == b)])
    return out


def sustained_rise(pts: Sequence[tuple], *, now: float, min_per_s: float, parts: int = PARTS) -> tuple:
    """(rising parts, parts, slope over the window per second): a part rises when its
    Theil-Sen slope exceeds `min_per_s`."""
    k = max(1, int(parts))
    n = 0
    for seg in _parts(pts, now=now, parts=k):
        b = theil_sen(seg) if len(seg) >= 2 else None
        if b is not None and b > min_per_s:
            n += 1
    return n, k, theil_sen(pts) or 0.0


def grown_images(rows: Sequence[Mapping], *, now: float, parts: int = PARTS) -> List[tuple]:
    """[(image, growth)] over the window, largest first: the median count of each image in
    the last part less its median in the first (an image absent from a row counts 0)."""
    segs = _parts([(float(r["at"]), r) for r in rows if isinstance(r.get("images"), dict)],
                  now=now, parts=max(1, parts))
    first, last = segs[0], segs[-1]
    if not first or not last:
        return []
    names = set()
    for _, r in first + last:
        names.update(r["images"])
    out = []
    for nm in names:
        g = _median([r["images"].get(nm, 0) for _, r in last]) - _median([r["images"].get(nm, 0) for _, r in first])
        if g > 0:
            out.append((nm, g))
    out.sort(key=lambda x: (-x[1], x[0]))
    return out


def assess(rows: Sequence[Mapping], *, now: float, parts: int = PARTS,
           use_commit: bool = True, use_processes: bool = True, use_slopes: bool = True,
           use_concentration: bool = True) -> dict:
    """The machine's state: levels, slopes, the tier (or None), the reason and the grown
    images. `parts`, `use_*` exist for the gate's plants; the shipped path passes none."""
    good = sorted((r for r in rows if isinstance(r.get("at"), (int, float)) and r["at"] <= now
                   and isinstance(r.get("processes"), int) and isinstance(r.get("commit"), int)
                   and r.get("commit_limit")), key=lambda r: r["at"])
    res: dict = {"tier": None, "reason": None, "diag": None, "grown": []}
    if not good:
        bad = [r for r in rows if r.get("error")]
        res["diag"] = f"machine: no readable sample ({bad[-1]['error'] if bad else 'none yet'})"
        return res
    newest = good[-1]
    if now - newest["at"] > STALE_S:
        res["diag"] = f"machine: newest sample {(now - newest['at']) / 3600:.1f} h old (stale; the alerts loop writes it)"
        return res
    win = [r for r in good if now - r["at"] <= WINDOW_S]
    tail = win[-3:]
    procs = _median([r["processes"] for r in tail])
    commit = _median([r["commit"] for r in tail])
    limit = float(newest["commit_limit"])
    base_rows = [r["processes"] for r in good if now - r["at"] <= BASELINE_S]
    baseline = _quantile(base_rows, BASELINE_Q)
    res.update(at=newest["at"], processes=procs, commit=commit, commit_limit=limit,
               commit_pct=100.0 * commit / limit, baseline=baseline,
               threads=newest.get("threads"), handles=newest.get("handles"),
               proc_rate_per_h=None, commit_rate_per_h=None, commit_full_in_s=None)
    grown = grown_images(win, now=now, parts=parts)
    res["grown"] = grown[:NAME_IMAGES]
    total = sum(g for _, g in grown)
    res["concentration"] = (sum(g for _, g in grown[:CONC_TOP]) / total) if total > 0 else None
    reasons: List[tuple] = []
    pct = res["commit_pct"]
    if use_commit and pct >= COMMIT_P0_PCT:
        reasons.append(("P0", f"commit {pct:.1f}% of the limit >= {COMMIT_P0_PCT:g}%"))
    elif use_commit and pct >= COMMIT_P1_PCT:
        reasons.append(("P1", f"commit {pct:.1f}% of the limit >= {COMMIT_P1_PCT:g}%"))
    floors = list(reasons)
    enough = len(win) >= MIN_SAMPLES and win[-1]["at"] - win[0]["at"] >= WINDOW_S * (parts - 1) / parts
    if not enough:
        res["diag"] = f"machine: {len(win)} sample(s) in the window; no trend yet (needs {MIN_SAMPLES} over {WINDOW_S * (PARTS - 1) / PARTS / 3600:.0f} h)"
    elif use_slopes:
        ppts = [(float(r["at"]), float(r["processes"])) for r in win]
        res["proc_rate_per_h"] = (theil_sen(ppts) or 0.0) * 3600.0
        first = _parts(ppts, now=now, parts=parts)[0]
        res["proc_rise"] = procs - (_median([f for _, f in first]) if first else procs)
        # R2 (trial 2): a LEAK is one of the top grown images rising on its own in every part,
        # with the top images holding most of the window's growth (a session wave grows a mix)
        conc = res["concentration"]
        concentrated = (not use_concentration) or (conc is not None and conc >= CONC_MIN)
        leaking = None
        if concentrated:
            for nm, g in grown[:CONC_TOP]:
                ipts = [(float(r["at"]), float((r.get("images") or {}).get(nm, 0))) for r in win
                        if isinstance(r.get("images"), dict)]
                n_i, k_i, b_i = sustained_rise(ipts, now=now, min_per_s=PROC_MIN_RISE_PER_H / 3600.0, parts=parts)
                if n_i == k_i and g >= IMG_MIN_RISE:
                    leaking = (nm, g, b_i * 3600.0)
                    break
        leak = leaking is not None
        res["process_leak"] = leak
        res["leaking_image"] = leaking[0] if leaking else None
        if use_processes and leak:
            nm, g, rate = leaking
            share = f", {100 * conc:.0f}% of the window's growth in its top {CONC_TOP} images" if conc is not None else ""
            if procs >= PROC_P0_MULT * baseline:
                reasons.append(("P0", f"processes {procs:,.0f} >= {PROC_P0_MULT:g} x the baseline {baseline:,.0f}; "
                                      f"{nm} rising {rate:,.0f}/h in every part of {WINDOW_S // 3600} h{share}"))
            else:
                reasons.append(("P1", f"{nm} rising {rate:,.0f}/h in every part of {WINDOW_S // 3600} h, "
                                      f"up {g:,.0f}{share}"))
        cpts = [(float(r["at"]), float(r["commit"])) for r in win]
        cn, ck, cb = sustained_rise(cpts, now=now, min_per_s=COMMIT_MIN_RISE_PER_H / 3600.0, parts=parts)
        res["commit_rate_per_h"] = cb * 3600.0
        res["commit_parts_rising"] = f"{cn}/{ck}"
        if cn == ck and cb > 0:
            eta = max(0.0, (limit - commit) / cb)
            res["commit_full_in_s"] = eta
            # R2: the commit trend pages only beside a process leak; alone it is a held job (trial 1)
            if use_commit and (leak or not use_processes):
                if eta <= P0_HORIZON_S:
                    reasons.append(("P0", f"commit reaches the limit in {eta / 3600:.1f} h at its sustained rise"))
                elif eta <= P1_HORIZON_S:
                    reasons.append(("P1", f"commit reaches the limit in {eta / 86400:.1f} days at its sustained rise"))
    if reasons:
        tier = "P0" if any(t == "P0" for t, _ in reasons) else "P1"
        res["tier"] = tier
        res["reason"] = "; ".join(m for t, m in reasons if t == tier)
    res["floor_tier"] = res["floor_reason"] = None
    if floors:
        ft = "P0" if any(t == "P0" for t, _ in floors) else "P1"
        res["floor_tier"] = ft
        res["floor_reason"] = "; ".join(m for t, m in floors if t == ft)
    return res


def page(res: Mapping, *, shadow: Optional[bool] = None) -> tuple:
    """(tier, reason) that PAGES: the commit floors alone while `shadow` (default
    `LEAK_SHADOW`), the full rule's otherwise; (None, None) when nothing pages."""
    if LEAK_SHADOW if shadow is None else shadow:
        return res.get("floor_tier"), res.get("floor_reason")
    return res.get("tier"), res.get("reason")


def describe(res: Mapping) -> str:
    """One line for a page or the digest."""
    if res.get("processes") is None:
        return res.get("diag") or "machine: unread"
    s = (f"machine: {res['processes']:,.0f} processes (baseline {res['baseline']:,.0f}), commit "
         f"{res['commit'] / GB:,.0f} of {res['commit_limit'] / GB:,.0f} GB ({res['commit_pct']:.1f}%)")
    if res.get("proc_rate_per_h") is not None:
        s += f", processes {res['proc_rate_per_h']:+,.0f}/h"
        if res.get("leaking_image"):
            s += f" (leak rule: {res['leaking_image']})"
    if res.get("commit_rate_per_h") is not None:
        s += f", commit {res['commit_rate_per_h'] / GB:+,.1f} GB/h"
    if res.get("commit_full_in_s") is not None:
        s += f", commit full in {res['commit_full_in_s'] / 86400:.1f} days at that rate"
    if res.get("grown"):
        s += ", grown: " + ", ".join(f"{n} +{g:,.0f}" for n, g in res["grown"])
    if LEAK_SHADOW and res.get("tier") and res.get("tier") != res.get("floor_tier"):
        s += f"; shadow, not paged: {res['tier']} because {res['reason']}"
    return s
