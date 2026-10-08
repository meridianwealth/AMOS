import adaptive_apex.testing.grey_writer as gw
def _noop(*a, **k):
    return {}
gw.write_grey = _noop
