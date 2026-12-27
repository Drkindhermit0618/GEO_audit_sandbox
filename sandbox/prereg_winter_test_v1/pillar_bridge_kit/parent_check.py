"""Run unchanged parent discovery with all temporary directories redirected."""
import guard
from contextlib import chdir
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch


def run():
    original = tempfile.TemporaryDirectory
    runner = unittest.TextTestRunner.run
    results = []

    def record(self, suite):
        result = runner(self, suite)
        results.append(result)
        return result

    with original(dir=guard.ROOT) as local:
        def redirected(suffix=None, prefix=None, dir=None, **kwargs):
            return original(suffix, prefix, local, **kwargs)

        with (patch.object(tempfile,'tempdir',local),
              patch.object(tempfile,'TemporaryDirectory',redirected),
              patch.object(unittest.TextTestRunner,'run',record),
              patch.object(sys,'path',[str(guard.PARENT),*sys.path]),
              chdir(guard.PARENT)):
            try:
                runpy.run_path('verify_p1.py',run_name='__main__')
            except SystemExit as exc:
                if exc.code != 0:
                    raise RuntimeError('parent regression failed') from exc
    result = results[-1]
    if result.testsRun != 33 or result.skipped or not result.wasSuccessful() or guard.events:
        raise RuntimeError('parent acceptance mismatch')
    print('parent 33/33 skipped=0')


if __name__ == '__main__':
    run()
