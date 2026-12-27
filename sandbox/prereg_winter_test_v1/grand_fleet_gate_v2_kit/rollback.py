"""Remove only five byte-verified outputs."""
import sys
import cli

if __name__=='__main__':
    sys.exit(cli.main(sys.argv[1:],rollback=True))
