"""Run unchanged parent suite with temporary writes confined to ROOT."""
import guard
import os
import runpy
import sys
import tempfile
import unittest


def run():
    cwd, paths = os.getcwd(), sys.path[:]
    old, temp = tempfile.TemporaryDirectory, tempfile.tempdir
    runner = unittest.TextTestRunner.run
    results = []

    def capture(self,suite):
        result = runner(self,suite)
        results.append(result)
        return result

    try:
        with old(dir=guard.ROOT) as work:
            def local(suffix=None,prefix=None,dir=None,**kwargs):
                return old(suffix,prefix,work,**kwargs)
            tempfile.tempdir = work
            tempfile.TemporaryDirectory = local
            unittest.TextTestRunner.run = capture
            os.chdir(guard.PARENT)
            sys.path.insert(0,str(guard.PARENT))
            try:
                runpy.run_path('verify_p1.py',run_name='__main__')
            except SystemExit as e:
                if e.code!=0:
                    raise RuntimeError('parent failed') from e
            result = results[-1]
            assert result.testsRun==33 and result.wasSuccessful() and not result.skipped
    finally:
        os.chdir(cwd)
        sys.path[:] = paths
        tempfile.TemporaryDirectory,tempfile.tempdir = old,temp
        unittest.TextTestRunner.run = runner
    assert not guard.events


if __name__=='__main__':
    run()
