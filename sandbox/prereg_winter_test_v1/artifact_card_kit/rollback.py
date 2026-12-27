"""Conservative cleanup of unchanged generated files only."""
import sys
sys.dont_write_bytecode = True
import card_cli as cli
import card_engine as e


def main(argv=None):
    p = cli.argparse.ArgumentParser()
    p.add_argument("--output-dir",required=True)
    p.add_argument("--dry-run",action="store_true")
    a = p.parse_args(argv)
    try:
        out = cli.target(a.output_dir)
        files = cli.managed(out)
        clean = []
        for name,digest in files.items():
            f = e.safe(out/name)
            if f.is_file() and e.sha(f.read_bytes()) == digest:
                clean.append(f)
            elif f.exists():
                print("preserve",name)
        if len(clean) == len(files):
            clean.append(out/e.MAN)
        for f in clean:
            print("would remove" if a.dry_run else "remove",f.name)
            if not a.dry_run:
                f.unlink()
        return 0
    except (ValueError,OSError):
        return 2


if __name__ == "__main__":
    sys.exit(main())
