"""Command-line entry point: organize, backup, verify and clean."""

import argparse
import os
import sys

import backup as backup_module
import clean as clean_module
import organize as organize_module


def is_filesystem_root(path):
    path = os.path.abspath(path)
    return os.path.dirname(path) == path


def require_folder(path):
    if not os.path.isdir(path):
        raise SystemExit(f"error: '{path}' is not a folder")
    if is_filesystem_root(path):
        raise SystemExit("error: refusing to run on a filesystem root")


def cmd_organize(args):
    require_folder(args.folder)
    moves = organize_module.plan_organize(args.folder)

    for source, destination in moves:
        print(f"{'move' if args.apply else 'would move'}: {os.path.relpath(source, args.folder)}"
              f" -> {os.path.relpath(destination, args.folder)}")

    if args.apply:
        organize_module.apply_moves(moves)
    print(f"\n{len(moves)} file(s) {'moved' if args.apply else 'would be moved (preview; use --apply to do it)'}.")
    return 0


def cmd_backup(args):
    require_folder(args.source)
    try:
        result = backup_module.backup(args.source, args.destination)
    except ValueError as error:
        raise SystemExit(f"error: {error}")

    print(f"Copied {len(result['copied'])}, unchanged {len(result['skipped'])}, "
          f"{result['total']} file(s) tracked in the backup.")
    return 0


def cmd_verify(args):
    report = backup_module.verify(args.destination)

    for rel in report["missing"]:
        print(f"MISSING:   {rel}")
    for rel in report["corrupted"]:
        print(f"CORRUPTED: {rel}")

    print(f"{len(report['ok'])} ok, {len(report['missing'])} missing, {len(report['corrupted'])} corrupted.")
    return 1 if report["missing"] or report["corrupted"] else 0


def cmd_clean(args):
    require_folder(args.folder)
    try:
        old = clean_module.find_old_files(args.folder, args.older_than, args.pattern)
    except ValueError as error:
        raise SystemExit(f"error: {error}")

    for path in old:
        print(f"{'delete' if args.apply else 'would delete'}: {path}")

    if args.apply:
        clean_module.delete_files(old)
    print(f"\n{len(old)} file(s) {'deleted' if args.apply else 'would be deleted (preview; use --apply to do it)'}.")
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="file-workflow", description="Small file automation tasks")
    sub = p.add_subparsers(dest="command", required=True)

    o = sub.add_parser("organize", help="sort files in a folder into sub-folders by type")
    o.add_argument("folder")
    o.add_argument("--apply", action="store_true", help="actually move the files (default is a preview)")
    o.set_defaults(func=cmd_organize)

    b = sub.add_parser("backup", help="copy new or changed files to a backup folder")
    b.add_argument("source")
    b.add_argument("destination")
    b.set_defaults(func=cmd_backup)

    v = sub.add_parser("verify", help="check that a backup is intact")
    v.add_argument("destination")
    v.set_defaults(func=cmd_verify)

    c = sub.add_parser("clean", help="delete files older than N days")
    c.add_argument("folder")
    c.add_argument("--older-than", type=int, required=True, metavar="DAYS")
    c.add_argument("--pattern", default="*", help="only files matching this name pattern, e.g. *.log")
    c.add_argument("--apply", action="store_true", help="actually delete the files (default is a preview)")
    c.set_defaults(func=cmd_clean)

    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
