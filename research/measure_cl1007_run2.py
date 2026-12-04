"""R-CL1007-1 run 2 measurement (session A2): the live sitting's ledger items under three cues: today's, the
negation-aware cue of run 1 (quotes respected for the negation only), and the quote-blind cue (the cue and the
negation read the record's OWN words, his quotations set aside entirely). Reads the ledger; writes nothing.

    py -3.14 research/measure_cl1007_run2.py
"""
import re
import sys
sys.path.insert(0, ".")
from adaptive_apex.alerts import rulings as RL

OLD = RL._LEDGER_PROVISIONAL_CUE
NEG = re.compile(r"\b(?:not|never|nor)\s+(?:been\s+|was\s+|were\s+)?self[- ](?:resolved|ruled)\b", re.I)
QUOTES = re.compile(r'\*"[^"]*"\*|"[^"]*"|“[^”]*”')


class QuoteBlind:
    def search(self, s):
        own = QUOTES.sub(" ", s)
        return OLD.search(NEG.sub(" ", own))


def items(cue):
    RL._LEDGER_PROVISIONAL_CUE = cue
    try:
        return {i.id for i in RL._ledger_items(".")}
    finally:
        RL._LEDGER_PROVISIONAL_CUE = OLD


T = items(OLD)
Q = items(QuoteBlind())
print("today", len(T), "quote-blind", len(Q))
print("added", sorted(Q - T))
print("removed", sorted(T - Q))
