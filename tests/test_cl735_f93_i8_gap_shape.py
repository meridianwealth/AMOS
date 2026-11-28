"""F118 / CL-735: mc_f93's I8 reads a gap's TEXT, so a re-split of the same text is not a change.

CL-399's fix split ISUS's 1,025-character gap string into six sentences that join back byte for byte, and
I8, which re-joined only one-character runs, read RED with no gap content changed. A self-resolved section
46.3 gate repair under R-F118-1 (addendum 939), PROVISIONAL; prediction committed first (af1ff659).

RED plant: one character of a gap's text changed reads as a change. GREEN twin: the same text split into
sentences, or into one-character runs, reads as unchanged.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "scripts"))

import mc_f93_fx_conversion as gate  # noqa: E402

SENTENCES = ("commission is MEASURED at grade A.", "(1) the SELL side is UNMEASURED.", "(2) a band sits above it.")
TEXT = " ".join(SENTENCES)


def test_one_changed_character_in_a_gap_reads_as_a_change():
    """RED plant: the text differs by one character."""
    planted = SENTENCES[:2] + ("(2) a band sits below it.",)
    assert gate.gap_text(planted) != gate.gap_text(SENTENCES)


def test_the_same_text_split_into_sentences_or_characters_reads_unchanged():
    """GREEN twin: the CL-399 shape (sentences) and the pre-fold shape (one-character runs)."""
    assert gate.gap_text(SENTENCES) == gate.gap_text(tuple(TEXT)) == TEXT


def test_i8_holds_on_the_shipped_registry_against_the_pre_fold_one():
    assert gate.i8() is True
