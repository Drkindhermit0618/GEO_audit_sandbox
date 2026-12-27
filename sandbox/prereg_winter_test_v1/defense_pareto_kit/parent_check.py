"""Run the unmodified parent verifier in a dedicated process."""
import guard
import os
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch


def main():
    original = tempfile.TemporaryDirectory
    cwd = os.getcwd()
    old_path = sys.path[:]
    results = []
    run = unittest.TextTestRunner.run

    def capture(self, suite):
        result = run(self, suite)
        results.append(result)
        return result

    with original(dir=guard.ROOT) as isolated:
        def redirect(suffix=None, prefix=None, dir=None, **opts):
            return original(suffix, prefix, isolated, **opts)

        try:
            os.chdir(guard.PARENT)
            sys.path.insert(0, str(guard.PARENT))
            with (patch.object(tempfile, "tempdir", isolated),
                  patch.object(tempfile, "TemporaryDirectory", redirect),
                  patch.object(unittest.TextTestRunner, "run", capture)):
                try:
                    runpy.run_path("verify_p1.py", run_name="__main__")
                except SystemExit as e:
                    if e.code != 0:
                        raise
        finally:
            os.chdir(cwd)
            sys.path[:] = old_path
    result, = results
    if result.testsRun != 33 or result.skipped or not result.wasSuccessful():
        raise RuntimeError("父目录回归不满足 33/33")
    print("parent 33/33 skipped=0")


if __name__ == "__main__":
    main()
