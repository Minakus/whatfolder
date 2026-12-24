# Author: Minakus
"""Match a pasted path against record patterns. Pure string work, any OS's paths.

tools/page/match.js is the same logic for the web page; tests keep them equal.
"""
import re

# Every spelling of a well-known location becomes one canonical prefix.
VARIABLES = {
    "localappdata": "~/AppData/Local",
    "appdata": "~/AppData/Roaming",
    "userprofile": "~",
    "home": "~",
    "temp": "~/AppData/Local/Temp",
    "programdata": "C:/ProgramData",
    "programfiles(x86)": "C:/Program Files (x86)",
    "programfiles": "C:/Program Files",
    "windir": "C:/Windows",
    "systemroot": "C:/Windows",
    "xdg_cache_home": "~/.cache",
    "xdg_config_home": "~/.config",
    "xdg_data_home": "~/.local/share",
}
VARIABLE = re.compile(r"^(?:%([^%/]+)%|\$env:(\w+)|\$\{(\w+)\}|\$(\w+))(?=/|$)", re.I)
HOME = re.compile(r"^(?:[a-z]:/users/[^/]+|/users/[^/]+|(?:/var)?/home/[^/]+|/root)(?=/|$)", re.I)


# Heavier verdicts win ties.
WEIGHT = {"rebuilds itself": 1, "you lose settings": 2, "you lose data": 3, "do not touch": 4}


def _collapse(path):
    """Resolve "." and ".." without touching the disk."""
    kept = []
    for part in path.split("/"):
        if part == ".." and len(kept) > 1 and kept[-1] not in ("..", "~"):
            kept.pop()
        elif part != ".":
            kept.append(part)
    return "/".join(kept)


def _clean(path):
    """Without quotes and long-path prefix, and with single forward slashes."""
    path = path.strip().strip("\"'").strip().replace("\\", "/")
    path = re.sub(r"^//[?.]/", "", path)  # \\?\C:\ long-path prefix
    return re.sub(r"/{2,}", "/", path)


def _place(path):
    """(usual place, end of the variable) if a cleaned path starts with a known variable."""
    found = VARIABLE.match(path)
    name = found and next(group for group in found.groups() if group).lower()
    return (VARIABLES[name], found.end()) if name in VARIABLES else None


def names_a_place(path):
    """True if the path is spelled with ~ or a variable that stands for a well-known place."""
    path = _clean(path)
    return path == "~" or path.startswith("~/") or _place(path) is not None


def normalize(path):
    path = _clean(path)
    place = _place(path)
    if place:
        path = place[0] + path[place[1]:]
    path = HOME.sub("~", path)
    path = _collapse(re.sub(r"^[a-z]:", "C:", path, flags=re.I))  # any drive letter
    return path.rstrip("/") or "/"


def system_of(path, own):
    """The system a path belongs to, or `own` (the reader's) when the path does not tell."""
    typed, usual = path.strip().strip("\"'").strip(), normalize(path)
    if re.match(r"[a-z]:|%|\$env:|[^/]*\\", typed, re.I) or re.match(r"C:|~/AppData(/|$)", usual, re.I):
        return "windows"
    if re.match(r"(/var)?/home/|/root(/|$)|\$\{?XDG_", typed, re.I):
        return "linux"
    if (re.match(r"/(Users|Library|Applications|System|Volumes|private|opt/homebrew)(/|$)", typed)
            or re.match(r"~/Library(/|$)", usual)):
        return "macos"
    return "linux" if typed.startswith("/") and own == "windows" else own


def _same(part, pattern, fold):
    if fold:
        part, pattern = part.lower(), pattern.lower()
    regex = ".*".join(re.escape(piece) for piece in pattern.split("*"))
    return re.fullmatch(regex, part, re.S) is not None


def _compare(parts, pattern, fold):
    """('exact'|'inside'|'contains', score) or None."""
    anywhere = pattern[0] == "**"
    if anywhere:
        pattern = pattern[1:]
    size = len(pattern)
    for start in range(len(parts)) if anywhere else (0,):
        window = parts[start:start + size]
        if len(window) == size and all(map(_same, window, pattern, [fold] * size)):
            literal = sum("*" not in piece for piece in pattern)
            kind = "exact" if start + size == len(parts) else "inside"
            return kind, (not anywhere, size, literal)
    if not anywhere and len(parts) < size and all(map(_same, parts, pattern, [fold] * size)):
        return "contains", (True, size, 0)
    return None


def lookup(path, entries):
    """Return (kind, records). kind: exact, inside, contains or unknown."""
    parts = normalize(path).split("/")
    found = {"exact": [], "inside": [], "contains": []}
    for entry in entries:
        for system, patterns in entry["paths"].items():
            for pattern in patterns:
                result = _compare(parts, normalize(pattern).split("/"), system != "linux")
                if result:
                    found[result[0]].append((result[1], entry))

    def best(matches):
        return max(matches, key=lambda item: (item[0], WEIGHT.get(item[1].get("verdict"), 0)))

    if found["exact"]:
        score, entry = best(found["exact"])
        # A generic "**/" pattern must not speak over a specific or untouchable folder around it.
        outer = [item for item in found["inside"]
                 if item[0][0] or item[1].get("verdict") == "do not touch"]
        if score[0] or not outer:
            return "exact", [entry]
        return "inside", [best(outer)[1]]
    if found["inside"]:
        return "inside", [best(found["inside"])[1]]
    unique = {entry["id"]: entry for _, entry in found["contains"]}
    if unique:
        return "contains", list(unique.values())
    return "unknown", []
