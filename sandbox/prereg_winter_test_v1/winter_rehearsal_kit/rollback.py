"""仅清理本目录中带归属标记的四个运行汇总；不递归，不删除源码和验收证据。"""
import argparse
import json
from pathlib import Path
import stat
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).absolute().parent
    if root.name != "winter_rehearsal_kit":
        raise ValueError("非工具包目录")
    pending = []
    for stem in ("health_summary", "e2e_summary"):
        for ext in (".json", ".md"):
            p = root / (stem + ext)
            for part in (*reversed(p.parents), p):
                try:
                    s = part.lstat()
                except FileNotFoundError:
                    break
                if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 1024:
                    raise ValueError("拒绝链接 " + str(part))
            else:
                if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
                    raise ValueError("拒绝非常规文件")
                body = p.read_text("utf8")
                owned = (json.loads(body).get("kit") == root.name if ext == ".json"
                         else "<!-- winter_rehearsal_kit -->" in body.splitlines())
                if not owned:
                    raise ValueError("归属不明 " + str(p))
                pending.append(p)
    for p in pending:
        print("预演" if args.dry_run else "清理", p)
        if not args.dry_run:
            p.unlink()
    print("文件数", len(pending))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, AttributeError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(2)
