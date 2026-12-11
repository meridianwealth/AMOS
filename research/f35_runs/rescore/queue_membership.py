"""CL-1082 build check (session A2): queue() membership with and without the ANSWERED LATER report prefix."""
import sys
sys.path.insert(0, ".")
from adaptive_apex.alerts import rulings as RL
with_prefix = RL.queue(".")
orig = RL._report_answered_later
RL._report_answered_later = lambda text, items: None
without = RL.queue(".")
RL._report_answered_later = orig
a, b = [i.id for i in with_prefix], [i.id for i in without]
print("queue items with prefix", len(a), "without", len(b), "same membership and order", a == b)
print("reported on the queue:", sum(1 for i in with_prefix if i.waits_on.startswith(RL.ANSWERED_LATER)))
