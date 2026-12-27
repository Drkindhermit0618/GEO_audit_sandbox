"""Run from this directory with python -B -X utf8 verify_p1.py."""
import sys

events = []
def offline(event, args):
    if event.startswith('socket.'):
        events.append(event)
        raise AssertionError(event)

sys.addaudithook(offline)
import unittest
suite = unittest.defaultTestLoader.discover('.')
result = unittest.TextTestRunner(verbosity=2).run(suite)
print('suite socket.events:', len(events), 'API=0 CNY=0.00')
sys.exit(int(bool(events) or not result.wasSuccessful() or bool(result.skipped)))
