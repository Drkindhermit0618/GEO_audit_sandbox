import sys
sys.dont_write_bytecode = True
from fleet_cli import main
if __name__=='__main__':
    sys.exit(main(cleanup=True))
