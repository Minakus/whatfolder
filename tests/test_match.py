# Author: Minakus
"""Pattern matching for Windows, macOS and Linux paths."""
import pytest

from whatfolder.match import lookup, normalize, system_of


def entry(name, verdict="rebuilds itself", **paths):
    return {"id": name, "verdict": verdict, "paths": paths}


ENTRIES = [
    entry("npm", windows=[r"%LOCALAPPDATA%\npm-cache"], macos=["~/.npm"], linux=["~/.npm"]),
    entry("pip", windows=[r"%LOCALAPPDATA%\pip\Cache"], macos=["~/Library/Caches/pip"], linux=["~/.cache/pip"]),
    entry("hf-home", linux=["~/.cache/huggingface"]),
    entry("hf-hub", linux=["~/.cache/huggingface/hub"]),
    entry("modules", linux=["**/node_modules"]),
    entry("profile", windows=[r"%APPDATA%\Mozilla\Firefox\Profiles\*"]),
    entry("installer", windows=[r"%WINDIR%\Installer"]),
    entry("global", "do not touch", linux=["**/lib/node_modules"]),
]

# (pasted path, kind, ids). tests/test_page.py runs the same table through the web page.
CASES = [
    (r"C:\Users\Sam Doe\AppData\Local\npm-cache", "exact", ["npm"]),
    (r'"d:\users\zoë\appdata\local\NPM-CACHE\\"', "exact", ["npm"]),
    (r"%localappdata%\npm-cache", "exact", ["npm"]),
    (r"$env:LOCALAPPDATA\pip\Cache", "exact", ["pip"]),
    ("/Users/sam/Library/Caches/pip/", "exact", ["pip"]),
    ("/home/sam/.cache/pip", "exact", ["pip"]),
    ("$HOME/.cache/pip", "exact", ["pip"]),
    ("$XDG_CACHE_HOME/pip", "exact", ["pip"]),
    ("/root/.npm", "exact", ["npm"]),
    ("~/.cache/PIP", "unknown", []),  # Linux is case sensitive
    ("~/.cache/huggingface/hub", "exact", ["hf-hub"]),
    ("~/.cache/huggingface", "exact", ["hf-home"]),
    ("~/.cache/huggingface/hub/models--a--b", "inside", ["hf-hub"]),
    ("~/code/app/node_modules", "exact", ["modules"]),
    # generic patterns never speak over an enclosing specific or untouchable folder
    ("/usr/lib/node_modules/npm/node_modules", "inside", ["global"]),
    ("~/.npm/x/node_modules", "inside", ["npm"]),
    ("/srv/app/node_modules/left-pad", "inside", ["modules"]),
    (r"C:\Users\a\AppData\Roaming\Mozilla\Firefox\Profiles\x1.default", "exact", ["profile"]),
    (r"c:\windows\installer", "exact", ["installer"]),
    ("\\\\?\\C:\\Windows\\Installer", "exact", ["installer"]),
    (r"C:\Windows\System32\..\.\Installer", "exact", ["installer"]),
    ("~/.npm/../x", "unknown", []),
    ("~/a\u2028b/node_modules", "exact", ["modules"]),
    ("~/.cache", "contains", ["pip", "hf-home", "hf-hub"]),
    ("~/.cache/pip-tools", "unknown", []),
    ("/home/sam/Projects", "unknown", []),
    ("npm-cache", "unknown", []),
    ("", "unknown", []),
    ("/", "unknown", []),
    ("%NOPE%/npm-cache", "unknown", []),
    ("$constructor/x", "unknown", []),
]


@pytest.mark.parametrize("path,kind,ids", CASES)
def test_lookup(path, kind, ids):
    found_kind, found = lookup(path, ENTRIES)
    assert (found_kind, [item["id"] for item in found]) == (kind, ids)


def test_heavier_verdict_wins_a_tie():
    records = [entry("light", windows=["C:/App/*"]), entry("heavy", "you lose data", windows=["C:/App/P*"])]
    assert lookup("C:/App/P1", records)[1][0]["id"] == "heavy"


# (path, system the path belongs to; "own" when only the reader's computer can tell).
SYSTEMS = [
    (r"C:\Users\Sam\Mystery\folder", "windows"), ("d:/games/x", "windows"), (r"~\Mystery", "windows"),
    (r"%NOPE%\x", "windows"), ("%LOCALAPPDATA%/x", "windows"), (r"$env:APPDATA\x", "windows"),
    (r"\\server\share\x", "windows"), ("~/AppData/Local/x", "windows"), ("/home/a/AppData/Local/x", "windows"),
    ("/Users/anna/Library/Thing", "macos"), ("/Users/anna/code", "macos"), ("~/Library/Thing", "macos"),
    ("$HOME/Library/Thing", "macos"), ("/Applications/X.app", "macos"), ("/opt/homebrew/x", "macos"),
    ("/home/sam/Library/x", "linux"), ("/home/sam/a\\ b", "linux"), ("/root/x", "linux"),
    ("${XDG_DATA_HOME}/x", "linux"), ('"$XDG_CACHE_HOME/x"', "linux"),
    ("~/.thing", "own"), ("$HOME/.thing", "own"), ("~/Libraryx", "own"), ("thing", "own"), ("", "own"),
    ("/usr/lib/x", "own posix"), ("/", "own posix"),
]


def expected_system(answer, own):
    if answer == "own posix":  # never a Windows path, whatever the reader uses
        return "linux" if own == "windows" else own
    return own if answer == "own" else answer


@pytest.mark.parametrize("own", ["windows", "macos", "linux"])
@pytest.mark.parametrize("path,answer", SYSTEMS)
def test_system_of(path, answer, own):
    assert system_of(path, own) == expected_system(answer, own)


def test_user_name_is_removed():
    assert normalize(r"C:\Users\Sam Doe\AppData\Local\x") == "~/AppData/Local/x"
