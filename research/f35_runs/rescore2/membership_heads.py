"""CL-1391/1422 build check (session A2): _ledger_items ids with the build vs with own_words/option_segments at HEAD behaviour."""
import sys
sys.path.insert(0, ".")
from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import ruling_record as RR
built = [i.id for i in RL._ledger_items(".", vault=None)]
ow, og = RR.own_words, RR.option_segments
RR.own_words = lambda t: t
RR.option_segments = lambda b: []
head_like = [i.id for i in RL._ledger_items(".", vault=None)]
RR.own_words, RR.option_segments = ow, og
print("ledger items built", len(built), "head-like", len(head_like), "identical", built == head_like,
      "gained", sorted(set(built) - set(head_like)), "lost", sorted(set(head_like) - set(built)))
