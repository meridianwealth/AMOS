# F274 / CL-1049: every process that imports the package owns what it makes as its user, not as
# BUILTIN\Administrators (the S4U tasks' default owner), so any session of the user can read and remove it.
# Never raises; the result is TOKEN_OWNER. adaptive_apex/token_owner.py.
from adaptive_apex import token_owner as _token_owner

TOKEN_OWNER = _token_owner.own_as_user()
