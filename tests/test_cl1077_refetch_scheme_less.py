"""F149 / CL-1077: the re-fetch obligation (R1, D2-g) must not pass VACUOUSLY on a step 2 whose sources are
written without "https://".

The RED plant is the gap as measured on research/R-F268-live-order-path-four-steps.md: a step-2 table of
graded sources written as `docs.kraken.com/...`, with no re-fetch record, reads READY because
`refetch_record.source_rows` matched http(s) URLs only and found no rows. Its GREEN twin is the same path
written with `https://` and a current, clean record: READY before and after the fix. Research note:
research/R-CL1077-refetch-scheme-less.md.
"""
from __future__ import annotations

from adaptive_apex.governance import ask_readiness as AR
from adaptive_apex.governance import refetch_record as RR

# Two rows carried VERBATIM in shape from research/R-F268-live-order-path-four-steps.md section 2.1.
K1 = ('| K1 | Kraken REST `CancelAllOrdersAfter`, docs.kraken.com/api/docs/rest-api/cancel-all-orders-after | '
      'B (Kraken sells exchange services) | *"which will cancel \\*all\\* client orders when the timer expires"* '
      '| E2 |')
K5 = ('| K5 | Kraken Support, "Stop loss orders", support.kraken.com/articles/7699391647892 | B (Kraken) | '
      '*"will execute immediately as a market order and will incur taker fees upon execution"* | E3 |')
D1 = ('| D1 | Donier & Bouchaud, arXiv 1503.06704 (ar5iv) | C (preprint) | *"what caused the crash was not the '
      'selling pressure per se, but rather the dearth of buyers"* | E2 tail |')
X1 = ('| X1 | Cboe CFE FIX specification, "Automatic Cancel on Disconnect" | B (Cboe sells exchange access) | '
      'GTC and GTD are included only when *"the Cancel On Disconnect port setting is configured to include GTC '
      'and GTD orders"* | contrast |')
HEAD = "| # | Source | Grade | Quote (full text) | Bears on |\n|---|---|---|---|---|\n"

S1 = "## 1. Step 1: break every option alone\nO1 breaks at X; O2 breaks at Y.\n"
S3 = "## 3. Step 3: refine\nThe recommendation is O2, because O1 breaks at X.\n"
P = "## 4. Step 4: pre-registration\nGate: `scripts/mc_demo.py`. Seeds 1, 2.\n"
GATE = "scripts/mc_demo.py"
PSHA = "5000000a"
# getattr so each plant RUNS on the code before CL-1077, where WIDEN_FROM does not exist yet
AFTER = getattr(RR, "WIDEN_FROM", "2026-12-05") + "T10:00:00+00:00"          # a note begun under the CL-1077 reader
IN_FLIGHT = RR.OBLIGATION_FROM + "T10:00:00+00:00"  # a note begun before it


def _s2(*rows: str, prose: str = "") -> str:
    return "## 2. Step 2: sources, graded\n" + prose + (HEAD + "\n".join(rows) + "\n" if rows else "")


def _judge(s2: str, record, date: str = AFTER):
    res = f"## 5. Step 4 results, against the pre-registration at {PSHA}\nGate `scripts/mc_demo.py`: GREEN.\n"
    steps = [("1000000a", S1), ("2000000a", s2), ("3000000a", S3), (PSHA, P), ("7000000a", res)]
    commits, text = [], "# R-DEMO\n"
    for sha, add in steps:
        text += add
        commits.append(AR.Commit(sha=sha, message=f"commit {sha}", text=text, date=date))
    order = ["1000000a", "2000000a", "3000000a", PSHA, "6000000a", "7000000a"]
    pos = {s: i for i, s in enumerate(order)}

    def gates(path):
        return AR.GateCommit(path=path, commits=(("6000000a", (GATE,)),) if path == GATE else ())

    return AR.judge("research/R-DEMO.md", commits, gates, lambda a, b: pos[a] < pos[b], refetch=lambda: record)


def _r1(v) -> list:
    """R1's findings alone: a note begun on WIDEN_FROM also owes V1 (verify_record), which is not this test's."""
    return [f for f in v.findings if f.startswith("R1")]


def _clean_record(s2: str) -> dict:
    rows = RR.source_rows(s2)
    v = {f"S{i:02d}": ("VERIFIED", "on page") for i in range(1, len(rows) + 1)}
    return RR.build_record("research/R-DEMO.md", rows, v, {"session_id": "s-1"})


# --- the plant and its twin -------------------------------------------------------------------------------

def test_red_plant_scheme_less_sources_without_a_record_are_not_ready():
    v = _judge(_s2(K1, K5), None)
    assert not v.ready, v.facts
    assert any(f.startswith("R1: no re-fetch record for the 2 external source row(s)") for f in v.findings), \
        v.findings


def test_green_twin_the_same_sources_with_a_scheme_and_a_clean_record_are_ready():
    s2 = _s2(K1.replace("docs.kraken.com", "https://docs.kraken.com"),
             K5.replace("support.kraken.com", "https://support.kraken.com"))
    v = _judge(s2, _clean_record(s2))
    assert _r1(v) == [], v.findings
    assert v.facts["refetch"] == "2/2 rows checked"


def test_scheme_less_sources_with_a_current_clean_record_are_ready():
    s2 = _s2(K1, K5)
    v = _judge(s2, _clean_record(s2))
    assert _r1(v) == [], v.findings
    assert v.facts["refetch"] == "2/2 rows checked"


# --- what the reader recognises ---------------------------------------------------------------------------

def test_a_scheme_less_locator_is_read_as_an_https_url():
    urls = [u for _, u, _ in RR.source_rows(_s2(K1, K5))]
    assert urls == ["https://docs.kraken.com/api/docs/rest-api/cancel-all-orders-after",
                    "https://support.kraken.com/articles/7699391647892"]


def test_an_arxiv_id_and_a_doi_are_read_as_fetchable_urls():
    doi = ('| P1 | Jergas & Baethge 2015, PeerJ, doi:10.7717/peerj.1364 | A | *"one fourth of all references is '
           'wrong or problematic"* | errors |')
    urls = [u for _, u, _ in RR.source_rows(_s2(D1, doi))]
    assert urls == ["https://arxiv.org/abs/1503.06704", "https://doi.org/10.7717/peerj.1364"]


def test_an_http_url_in_a_row_still_wins_over_any_other_locator():
    row = ('| S1 | Howard et al., arXiv 1810.08240, https://ar5iv.org/abs/1810.08240 | A | *"less than doubling '
           'the fixed-sample width"* | S |')
    assert [u for _, u, _ in RR.source_rows(_s2(row))] == ["https://ar5iv.org/abs/1810.08240"]


def test_repository_paths_and_file_names_are_not_read_as_sources():
    row = ('| M1 | measured on this tree, `research/R-F23-testing-engine-log.md`:128 and '
           'adaptive_apex/governance/refetch_record.py, data/governance/coordinator_checks.jsonl | D | 0 of 49 | x |')
    assert RR.source_rows(_s2(row)) == []


def test_the_row_key_is_unchanged_so_records_written_before_the_fix_stay_valid():
    line = "| A | Jergas, [PeerJ](https://example.org/peerj-1364) | A | x |"
    ((key, url, _),) = RR.source_rows(_s2(line))
    assert key == RR.row_key(line) and url == "https://example.org/peerj-1364"


# --- a cited source that no checker can find --------------------------------------------------------------

def test_a_graded_source_row_with_no_locator_holds_the_ask():
    s2 = _s2(K1, X1)
    v = _judge(s2, _clean_record(s2))
    assert not v.ready
    assert any(f.startswith("R1: 1 source row(s) of step 2 name no locator a checker can fetch") and "X1" in f
               for f in v.findings), v.findings


def test_a_located_row_marked_not_used_and_a_bare_one_marked_not_used_are_not_owed():
    s2 = _s2(K1, X1.replace("| contrast |", "| NOT USED (no full text) |"))
    v = _judge(s2, _clean_record(s2))
    assert _r1(v) == [], v.findings


def test_a_step_2_that_quotes_sources_but_yields_no_row_is_not_ready():
    prose = ('Kraken says its dead-man switch *"will cancel all client orders when the timer expires"*, and the '
             'support page adds *"will incur taker fees upon execution"*.\n')
    v = _judge(_s2(prose=prose), None)
    assert not v.ready
    assert any(f.startswith("R1: step 2 quotes") for f in v.findings), v.findings


def test_a_step_2_with_no_quotes_and_no_sources_owes_nothing():
    prose = "No external source bears on this; the evidence is our own measurement in step 1.\n"
    found, facts = RR.owed(_s2(prose=prose), None)
    assert found == [] and facts == {"refetch": "no external source rows"}


def test_the_checker_prompt_carries_the_scheme_less_rows():
    rows = RR.source_rows(_s2(K1, K5))
    prompt = RR.checker_prompt(rows)
    assert "S01 | " + K1 in prompt and "S02 | " + K5 in prompt


# --- notes in flight, and a second leg -------------------------------------------------------------------

def test_a_note_begun_before_widen_from_keeps_its_verdict_and_shows_what_is_unread():
    v = _judge(_s2(K1, K5), None, date=IN_FLIGHT)
    assert v.ready, v.findings                       # the verdict it was begun under: no peer close turns red
    assert "the CL-1077 reader holds" in v.facts["refetch_not_held"]
    assert "no re-fetch record for the 2 external source row(s)" in v.facts["refetch_not_held"]


def test_a_note_begun_before_widen_from_still_owes_its_http_rows_as_before():
    s2 = _s2(K1.replace("docs.kraken.com", "https://docs.kraken.com"))
    v = _judge(s2, None, date=IN_FLIGHT)
    assert not v.ready and any(f.startswith("R1: no re-fetch record for the 1") for f in v.findings)


def test_the_rows_of_an_earlier_step_2_are_owed_beside_a_second_leg():
    first = _s2(K1)
    second = ("## 12. Step 2, second leg - more sources\n" + HEAD +
              K5.replace("support.kraken.com", "https://support.kraken.com") + "\n")
    rec = _clean_record(second)                       # only the second leg was ever re-read
    res = f"## 5. Step 4 results, against the pre-registration at {PSHA}\nGate `scripts/mc_demo.py`: GREEN.\n"
    steps = [("1000000a", S1), ("2000000a", first), ("3000000a", S3), (PSHA, P), ("7000000a", res),
             ("8000000a", second)]
    commits, text = [], "# R-DEMO\n"
    for sha, add in steps:
        text += add
        commits.append(AR.Commit(sha=sha, message=f"commit {sha}", text=text, date=AFTER))
    order = ["1000000a", "2000000a", "3000000a", PSHA, "6000000a", "7000000a", "8000000a"]
    pos = {s: i for i, s in enumerate(order)}

    def gates(path):
        return AR.GateCommit(path=path, commits=(("6000000a", (GATE,)),) if path == GATE else ())

    v = AR.judge("research/R-DEMO.md", commits, gates, lambda a, b: pos[a] < pos[b], refetch=lambda: rec)
    assert any("1 of 2 external source row(s) have no re-fetch verdict" in f for f in v.findings), v.findings


def test_a_row_whose_grade_cell_is_a_label_or_d_is_not_a_source():
    s2 = ("## 2. Step 2: sources\n| Break | Grade | Note |\n|---|---|---|\n"
          "| x | B4 (i) false alarms on calendar spacings | S8 |\n| y | O0: unwatched | none |\n"
          "| z | D (own measurement) | 0 of 49 |\n| w | **A** | Croushore and Stark 2001 |\n")
    assert RR.unlocated_rows(s2) == ["| w | **A** | Croushore and Stark 2001 |"]
