# Author: Minakus
"""python -m whatfolder <folder> | --scan"""
import argparse
import json
import os
import sys

from . import __version__, kb, report
from .match import lookup, names_a_place
from .measure import human, is_link, measure
from .scan import scan, system_name


def progress(text=""):
    """Status on stderr. A terminal shows one line, rewritten in place; an empty text clears it."""
    if sys.stderr.isatty():
        print(f"{text:<79}", end="\r", file=sys.stderr, flush=True)
    elif text:
        print(text, file=sys.stderr, flush=True)


def explain(path, entries, as_json):
    local = os.path.expanduser(os.path.expandvars(path.strip().strip("\"'")))
    there = os.path.isdir(local)
    if there:
        local = os.path.abspath(local)
        shown = local
    else:
        shown = path
    # "%LOCALAPPDATA%\\x" means that place even where the folder has been redirected.
    kind, found = lookup(path if names_a_place(path) else shown, entries)
    linked = there and is_link(local)
    if not as_json:
        # The answer is known at once; measuring a whole drive can take minutes.
        print(f"\n  {shown}\n")
        print(report.answer(shown, kind, found, system_name()), flush=True)
    stats = None
    if there and not linked:
        progress("measuring what is inside (Ctrl+C stops)")
        stats = measure(local)
        progress()
    if as_json:
        print(json.dumps({"path": shown, "match": kind, "records": found, "stats": stats,
                          "link": linked}, indent=2))
    elif linked:
        print("\n  This is a link to another place; it was not followed.")
    elif stats:
        print("\n" + report.facts(stats))
    else:
        print("\n  (No folder at this path on this computer; answer is based on the path.)")


def show_scan(entries, as_json):
    rows, links = [], []
    for entry, path, stats in scan(entries, tell=lambda entry: progress(f"measuring {entry['title']}")):
        (rows if stats else links).append((entry, path, stats))
    progress()
    rows.sort(key=lambda row: row[2]["bytes"], reverse=True)
    if as_json:
        print(json.dumps([{"id": entry["id"], "verdict": entry["verdict"], "path": path,
                           "bytes": stats and stats["bytes"], "errors": stats and stats["errors"],
                           "link": stats is None} for entry, path, stats in rows + links], indent=2))
        return
    if not rows and not links:
        print("No known folder found on this computer.")
    for entry, path, stats in rows:
        partial = "+" if stats["errors"] else " "
        print(f"{human(stats['bytes']):>10}{partial} {entry['verdict']:<18} {entry['title']}\n{'':31}{path}")
    errors = sum(stats["errors"] for _, _, stats in rows)
    if errors:
        print(f"\n+ some items could not be read ({errors} errors); real size is larger.")
    for _, path, _ in links:
        print(f"link, not followed: {path}")
    print("\nNothing was changed. Folders can sit inside one another, so do not add the sizes up.")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            # Windows gives files and pipes a legacy code page, which has no room for every path.
            legacy = os.name == "nt" and not stream.isatty() and "PYTHONIOENCODING" not in os.environ
            stream.reconfigure(encoding="utf-8" if legacy else None, errors="replace")
    parser = argparse.ArgumentParser(
        prog="whatfolder",
        description="Explain a mysterious folder. Read-only: it never deletes anything.")
    parser.add_argument("folder", nargs="?", help="folder to explain (need not exist here)")
    parser.add_argument("--scan", action="store_true", help="list known folders on this computer by size")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--version", action="version", version=__version__)
    args, extra = parser.parse_known_args(argv)
    if extra:
        hint = ""
        if not all(word.startswith("-") for word in extra):
            whole = " ".join([args.folder or "", *extra]).strip()
            hint = f'\nIf this is one path with spaces, put it in quotes: "{whole}"'
        parser.error(f"unrecognized arguments: {' '.join(extra)}{hint}")
    if args.scan == bool(args.folder and args.folder.strip()):
        parser.error("give one folder, or --scan")
    try:
        entries = kb.load()
        if args.scan:
            show_scan(entries, args.json)
        else:
            explain(args.folder, entries, args.json)
    except KeyboardInterrupt:
        progress()
        return 130
    except ValueError as error:
        print(f"whatfolder: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
