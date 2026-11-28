"""F14 / R-F14L-1, PROVISIONAL (Hussain's direction, ledger 0766b79b): when a fetch
restates a daily or OHLCV file's history, the year blocks it replaced are kept
beside the vintage row that records the change, so the replaced vintage can be
rebuilt. Every publish goes through the shipped `market_data._publish` into a
temporary cache folder (the ledger is beside the file, CL-483).

PLANT: a correction inside 2021. TWIN: an extension changes no history and
keeps nothing. Intraday files are excluded by the ruling's scope.
"""

import json
import pathlib

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.series import fingerprint as fp


def _csv(rows):
    return "date,adjusted_close\n" + "".join(f"{d},{v}\n" for d, v in rows)


BASE = [(f"{y}-0{m}-15", float(y - 2000 + m)) for y in (2020, 2021, 2022) for m in (1, 2, 3)]


def _pub(path, rows, day):
    md._publish(path, _csv(rows), {"vendor": "EODHD", "fetched_on": day,
                                    "observed_at": f"{day}T12:00:00+00:00"})


def _rows(path):
    return md.read_vintages(path, as_recorded=True)


def _rebuild(new_text: str, kept_text: str) -> str:
    """The replaced vintage's body: the new body with the kept years put back."""
    kept = fp.csv_body_lines(kept_text)
    years = {ln[:4] for ln in kept}
    body = [ln for ln in fp.csv_body_lines(new_text) if ln[:4] not in years] + kept
    return "\n".join(sorted(body))


def test_plant_a_correction_keeps_the_replaced_year_and_rebuilds_the_old_vintage(tmp_path):
    path = tmp_path / "AAA_US_daily.csv"
    _pub(path, BASE, "2026-11-18")
    old_text = path.read_text(encoding="utf-8")
    changed = [(d, (v + 0.5 if d == "2021-02-15" else v)) for d, v in BASE]
    _pub(path, changed, "2026-11-19")
    row = _rows(path)[-1]
    assert row["change"]["kind"] == "CORRECTED"
    assert row["kept"]["years"] == ["2021"] and row["kept"]["lines"] == 3
    kept_file = md.vintage_path(path).parent / row["kept"]["file"]
    kept_text = kept_file.read_text(encoding="utf-8")
    rebuilt = _rebuild(path.read_text(encoding="utf-8"), kept_text)
    assert rebuilt == "\n".join(sorted(fp.csv_body_lines(old_text)))
    assert fp.fingerprint_text("date,adjusted_close\n" + rebuilt + "\n").digest == row["previous_digest"]


def test_twin_an_extension_keeps_nothing(tmp_path):
    path = tmp_path / "AAA_US_daily.csv"
    _pub(path, BASE, "2026-11-18")
    _pub(path, BASE + [("2022-04-15", 99.0)], "2026-11-19")
    row = _rows(path)[-1]
    assert row["change"]["kind"] == "EXTENDED" and "kept" not in row
    assert not (md.vintage_path(path).parent / "kept").exists()


def test_a_back_adjustment_keeps_every_year_it_restated(tmp_path):
    path = tmp_path / "BBB_US_ohlcv.csv"
    _pub(path, BASE, "2026-11-18")
    _pub(path, [(d, (v * 0.99 if d < "2022" else v)) for d, v in BASE], "2026-11-19")
    row = _rows(path)[-1]
    assert row["change"]["kind"] == "BACK_ADJUSTED"
    assert row["kept"]["years"] == ["2020", "2021"] and row["kept"]["lines"] == 6


def test_intraday_files_are_excluded_by_the_ruling(tmp_path):
    path = tmp_path / "AAA_US_1h.csv"
    _pub(path, BASE, "2026-11-18")
    _pub(path, [(d, (v + 0.5 if d == "2021-02-15" else v)) for d, v in BASE], "2026-11-19")
    row = _rows(path)[-1]
    assert row["change"]["kind"] == "CORRECTED" and "kept" not in row


def test_a_kept_file_is_written_once_and_never_over_another(tmp_path):
    path = tmp_path / "AAA_US_daily.csv"
    _pub(path, BASE, "2026-11-18")
    changed = [(d, (v + 0.5 if d == "2021-02-15" else v)) for d, v in BASE]
    _pub(path, changed, "2026-11-19")
    first = _rows(path)[-1]["kept"]
    target = md.vintage_path(path).parent / first["file"]
    before = target.read_bytes()
    _pub(path, BASE, "2026-11-20")            # restated back: a different previous digest
    second = _rows(path)[-1]["kept"]
    assert second["file"] != first["file"] and target.read_bytes() == before


def test_a_replaced_file_that_is_not_the_previous_vintage_keeps_nothing(tmp_path):
    path = tmp_path / "AAA_US_daily.csv"
    _pub(path, BASE, "2026-11-18")
    path.write_text(_csv([(d, v + 7) for d, v in BASE]), encoding="utf-8")   # a hand edit
    _pub(path, [(d, (v + 0.5 if d == "2021-02-15" else v)) for d, v in BASE], "2026-11-19")
    kept = _rows(path)[-1]["kept"]
    assert kept["refused"] == "the replaced file is not the previous vintage"
