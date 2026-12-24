# Author: Minakus
"""Find the known folders that exist on this computer and size them."""
import glob
import os
import re
import sys

from .measure import is_link, measure


def system_name():
    return {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")


def expand(pattern, env=None):
    """Turn a record pattern into a local glob, or None if it cannot be located."""
    env = {key.upper(): value for key, value in (env or os.environ).items()}
    if pattern.startswith("**"):
        return None
    missing = []

    def value(found):
        name = found.group(1).upper()
        if name not in env:
            missing.append(name)
        return glob.escape(env.get(name, ""))

    pattern = re.sub(r"%([^%]+)%", value, pattern)
    if pattern.startswith("~"):
        pattern = glob.escape(os.path.expanduser("~")) + pattern[1:]
    if missing:
        return None
    return os.path.normpath(pattern)


def linked(path):
    """True if the folder, or a folder above it up to the home folder, is a link."""
    home = os.path.normcase(os.path.expanduser("~"))
    while os.path.normcase(path) != home and os.path.dirname(path) != path:
        if is_link(path):
            return True
        path = os.path.dirname(path)
    return False


def scan(entries, system=None, tell=lambda entry: None):
    """Yield (record, path, stats or None when the folder is reached through a link).

    tell(record) is called before each folder is measured, which can take a minute.
    """
    system = system or system_name()
    seen = set()
    for entry in entries:
        for pattern in entry["paths"].get(system, []):
            local = expand(pattern)
            if not local:
                continue
            for path in sorted(glob.glob(local)):
                if path in seen or not os.path.isdir(path):
                    continue
                seen.add(path)
                if linked(path):
                    yield entry, path, None
                else:
                    tell(entry)
                    yield entry, path, measure(path)
