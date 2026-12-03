"""F14 / CL-984 (r2), RULED in ledger addendum 1542 item 19 (session A9, 2026-12-03).

(r2) re-checks the three R-CL814-2 HOLDs (S-BG-8878, S-BG-10385, S-BG-12567) on
adjusted_close. `scripts/run_convention_recheck.py --run` re-checks EVERY owed
pass, and each re-check is a COUNTED trial in the live KC4 pool, so a ruling
naming three passes could only be carried out by counting twelve.
`--only SID` (repeatable) restricts the run to the named passes. A named pass
that is not owed is reported NOT_OWED: never run, never recorded, never counted.

PLANT (RED on HEAD): `--only` is refused by the parser. TWIN: no `--only` hands
every owed pass to the run, as before.
"""

import scripts.run_convention_recheck as rcr

OWED = [{"strategy_id": s, "instrument": i, "family": "ma_cross", "interval": "1d",
         "venue": "x", "why": "SERIES_MOVED"}
        for s, i in (("S-BG-0238", "AMD.US"), ("S-BG-8878", "ABBN.SW"),
                     ("S-BG-10385", "009150.KO"), ("S-BG-12567", "DPLM.LSE"))]


def test_plant_only_restricts_the_run_to_the_named_passes(monkeypatch):
    seen = {}

    def fake_run(as_of, *, root=None, limit=0, only=None):
        seen["only"] = only
        return []
    monkeypatch.setattr(rcr, "run", fake_run)
    rcr.main(["--run", "--as-of", "2026-12-03", "--only", "S-BG-8878",
              "--only", "S-BG-10385", "--only", "S-BG-12567"])
    assert seen["only"] == ["S-BG-8878", "S-BG-10385", "S-BG-12567"]


def test_twin_without_only_the_run_gets_none(monkeypatch):
    seen = {}

    def fake_run(as_of, *, root=None, limit=0, only=None):
        seen["only"] = only
        return []
    monkeypatch.setattr(rcr, "run", fake_run)
    rcr.main(["--run", "--as-of", "2026-12-03"])
    assert seen["only"] is None


def test_select_keeps_only_named_owed_passes_and_names_the_rest():
    kept, not_owed = rcr.select_only(OWED, ["S-BG-8878", "S-BG-12567", "S-BG-9999"])
    assert [o["strategy_id"] for o in kept] == ["S-BG-8878", "S-BG-12567"]
    assert not_owed == ["S-BG-9999"]
    assert rcr.select_only(OWED, None) == (OWED, [])
