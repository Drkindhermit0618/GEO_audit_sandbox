"""Run the original parent discovery without changing its sources."""
import guard as g
import contextlib, runpy, sys, tempfile, unittest
from unittest.mock import patch


def run():
    results = []
    original = unittest.TextTestRunner.run
    def record(self,suite):
        result = original(self,suite)
        results.append(result)
        return result
    script = g.check(g.HOME/'verify_p1.py',g.HOME)
    g.need(g.sha(script.read_bytes())==g.baseline()['parent'][script.relative_to(g.BOX).as_posix()])
    with (tempfile.TemporaryDirectory(dir=g.ROOT) as tmp,g.local(g.Path(tmp)),
          contextlib.chdir(g.HOME),patch.object(sys,'path',[str(g.HOME),*sys.path]),
          patch.object(unittest.TextTestRunner,'run',record)):
        try:
            runpy.run_path(str(script),run_name='__main__')
        except SystemExit as e:
            g.need(e.code==0,'parent failed')
    g.need(len(results)==1 and results[0].testsRun==33 and results[0].wasSuccessful()
           and not results[0].skipped and not g.events)
    print('parent 33/33 skipped=0')


if __name__=='__main__':
    run()

