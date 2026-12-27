"""Remove only unchanged inventory entries."""
import sys
sys.dont_write_bytecode = True
from checkpoint_cli import main

if __name__ == "__main__":
    sys.exit(main(["rollback", *sys.argv[1:]]))
