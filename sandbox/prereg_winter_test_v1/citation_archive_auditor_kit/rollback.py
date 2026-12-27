"""仅撤回校验通过的五件套；--dry-run 只检查。"""
import cli

if __name__ == '__main__':
    raise SystemExit(cli.main(rollback=True))
