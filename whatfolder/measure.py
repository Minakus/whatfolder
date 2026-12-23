# Author: Minakus
"""Measure a folder without following links or opening any file."""
import os
from collections import Counter


# Read from stat results: os.path.isjunction only exists from Python 3.12.
JUNCTION = 0xA0000003  # IO_REPARSE_TAG_MOUNT_POINT


def _junction(info):
    return getattr(info, "st_reparse_tag", 0) == JUNCTION


def is_link(path):
    """Symlink or Windows junction."""
    try:
        return os.path.islink(path) or _junction(os.lstat(path))
    except OSError:
        return False


def measure(folder):
    """Sizes are file lengths; hard-linked files are counted once per name."""
    stats = {"bytes": 0, "files": 0, "errors": 0, "links": 0, "newest": 0.0}
    types = Counter()
    pending = [os.fspath(folder)]
    while pending:
        try:
            with os.scandir(pending.pop()) as listing:
                for item in listing:
                    try:
                        info = item.stat(follow_symlinks=False)
                        if item.is_symlink() or _junction(info):
                            stats["links"] += 1
                        elif item.is_dir(follow_symlinks=False):
                            pending.append(item.path)
                        else:
                            stats["files"] += 1
                            stats["bytes"] += info.st_size
                            stats["newest"] = max(stats["newest"], info.st_mtime)
                            extension = os.path.splitext(item.name)[1].lower()
                            types[extension or "(no extension)"] += info.st_size
                    except OSError:
                        stats["errors"] += 1
        except OSError:
            stats["errors"] += 1
    stats["types"] = types.most_common(5)
    return stats


def human(size):
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"
