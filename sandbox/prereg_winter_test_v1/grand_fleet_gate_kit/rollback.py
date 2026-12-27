"""Validate the entire bundle before removing any file."""
import grand_gate


def main(argv=None):
    return grand_gate.main(argv,rollback=True)


if __name__=='__main__':
    raise SystemExit(main())

