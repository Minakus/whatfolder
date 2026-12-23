# Author: Minakus
"""python -m whatfolder <folder> | --scan"""
import argparse
import json
import os
import sys

from . import __version__, kb, report
from .match import VARIABLE, lookup
from .measure import human, is_link, measure
from .scan import scan, system_name


def explain(path, entries, as_json):
    local = os.path.expanduser(os.path.expandvars(path.strip().strip("\"'")))
    there = os.path.isdir(local)
    if there:
        local = os.path.abspath(local)
        shown = local
    else:
        shown = path
    # "%LOCALAPPDATA%\\x" means that place even where the folder has been redirected.
    named = VARIABLE.match(path) or path.startswith("~")
    kind, found = lookup(path if named else shown, entries)
    linked = there and is_link(local)
    stats = measure(local) if there and not linked else None
    if as_json:
        print(json.dumps({"path": shown, "match": kind, "records": found, "stats": stats}, indent=2))
        return
    print(f"\n  {shown}\n")
    print(report.answer(shown, kind, found, system_name()))
    if linked:
        print("\n  This is a link to another place; it was not followed.")
    elif stats:
        print("\n" + report.facts(stats))
    else:
        print("\n  (No folder at this path on this computer; answer is based on the path.)")


def show_scan(entries, as_json):
    rows, links = [], []
    for entry, path, stats in scan(entries):
        if stats is None:
            links.append(path)
        else:
            rows.append((stats["bytes"], stats["errors"], entry, path))
    rows.sort(key=lambda row: row[0], reverse=True)
    if as_json:
        print(json.dumps([{"id": e["id"], "verdict": e["verdict"], "path": p, "bytes": b,
                           "errors": n} for b, n, e, p in rows], indent=2))
        return
    if not rows:
        print("No known folder found on this computer.")
    for size, errors, entry, path in rows:
        partial = "+" if errors else " "
        print(f"{human(size):>10}{partial} {entry['verdict']:<18} {entry['title']}\n{'':31}{path}")
    errors = sum(row[1] for row in rows)
    if errors:
        print(f"\n+ some items could not be read ({errors} errors); real size is larger.")
    for path in links:
        print(f"link, not followed: {path}")
    print("\nNothing was changed. Folders can sit inside one another, so do not add the sizes up.")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(
        prog="whatfolder",
        description="Explain a mysterious folder. Read-only: it never deletes anything.")
    parser.add_argument("folder", nargs="?", help="folder to explain (need not exist here)")
    parser.add_argument("--scan", action="store_true", help="list known folders on this computer by size")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    if args.scan == bool(args.folder and args.folder.strip()):
        parser.error("give one folder, or --scan")
    try:
        entries = kb.load()
        if args.scan:
            show_scan(entries, args.json)
        else:
            explain(args.folder, entries, args.json)
    except KeyboardInterrupt:
        return 130
    except ValueError as error:
        print(f"whatfolder: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
