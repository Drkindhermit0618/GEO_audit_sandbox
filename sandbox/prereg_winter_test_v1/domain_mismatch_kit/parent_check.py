"""SYNTHETIC | run unchanged parent suite with local scratch space."""
import sys
sys.dont_write_bytecode=True
import guard
import os
import runpy
import tempfile
from unittest.mock import patch

original=tempfile.TemporaryDirectory
sys.path.insert(0,str(guard.PARENT))
os.chdir(guard.PARENT)
with original(dir=guard.ROOT,prefix=".parent-") as root:
    def isolated(*args,**kw):
        kw["dir"]=root
        return original(*args,**kw)
    with patch.object(tempfile,"tempdir",root),patch.object(tempfile,"TemporaryDirectory",isolated):
        try:
            runpy.run_path("verify_p1.py",run_name="__main__")
        finally:
            print("SYNTHETIC parent socket_events="+str(len(guard.events))+" api_calls="+str(len(guard.api_events))+" 费用=¥0.00")
