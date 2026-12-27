"""Offline runtime contract."""
import os
import sys

events = []
def guard(name, args):
    if name.startswith(('socket.', 'urllib.', 'http.client.')):
        events.append(name)
        raise RuntimeError(name)

sys.addaudithook(guard)
if (sys.implementation.name != 'cpython' or sys.version_info[:2] != (3, 12)
        or sys.flags.optimize or not sys.flags.utf8_mode or not sys.dont_write_bytecode
        or os.getenv('PYTHONHASHSEED') != '0'):
    raise SystemExit('require CPython 3.12 -B -X utf8 PYTHONHASHSEED=0 without -O')
