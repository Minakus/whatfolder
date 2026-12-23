# Author: Minakus
"""Proof of the read-only promise, plus command line behaviour on synthetic folders."""
import json
import os
import subprocess
import sys

import pytest

from whatfolder import __main__ as cli
from whatfolder import kb
from whatfolder.measure import measure

WRITES = ("os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.truncate", "os.chmod", "os.utime",
          "os.link", "os.symlink", "shutil.", "subprocess.", "os.system", "winreg.Set")
watching = {"on": False, "seen": []}


def hook(event, args):
    if not watching["on"]:
        return
    writing = event == "open" and isinstance(args[1], str) and set(args[1]) & set("wax+")
    flags = event == "open" and isinstance(args[2], int) and args[2] & (os.O_WRONLY | os.O_RDWR)
    if writing or flags or event.startswith(WRITES):
        watching["seen"].append((event, args[0] if args else None))


sys.addaudithook(hook)


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A made-up home folder with a space and non-ASCII names."""
    root = tmp_path / "home of Zoë"
    for name, size in ((".npm/_cacache/a.bin", 3000), (".npm/_logs/l.log", 10),
                       ("AppData/Local/npm-cache/a.bin", 3000), ("stuff ✓/ñ.dat", 5)):
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"x" * size)
    monkeypatch.setenv("HOME", str(root))
    monkeypatch.setenv("USERPROFILE", str(root))
    monkeypatch.setenv("LOCALAPPDATA", str(root / "AppData" / "Local"))
    monkeypatch.setenv("APPDATA", str(root / "AppData" / "Roaming"))
    for name in ("WINDIR", "PROGRAMDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "TEMP"):
        monkeypatch.setenv(name, str(root / "system" / name))
    return root


def snapshot(root):
    return sorted((str(p), p.stat().st_size, p.stat().st_mtime_ns) for p in root.rglob("*"))


def run(args):
    watching.update(on=True, seen=[])
    try:
        return cli.main(args)
    finally:
        watching["on"] = False


def test_nothing_is_written_or_removed(home, capsys):
    before = snapshot(home)
    for args in (["--scan"], ["--scan", "--json"], [str(home / "stuff ✓")], [str(home), "--json"]):
        assert run(args) == 0
        assert watching["seen"] == []
    assert snapshot(home) == before


def test_hook_does_catch_writes(tmp_path):
    watching.update(on=True, seen=[])
    (tmp_path / "w").write_text("x")
    os.remove(tmp_path / "w")
    watching["on"] = False
    assert {event for event, _ in watching["seen"]} == {"open", "os.remove"}


def test_scan_finds_synthetic_cache(home, capsys):
    assert cli.main(["--scan", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert any(row["id"] == "npm-cache" and row["bytes"] >= 3000 for row in rows)


def test_unknown_folder_gets_hints_and_template(home, capsys, monkeypatch):
    # pytest's folders live in %TEMP% on Windows, which the knowledge base knows about.
    entries = [entry for entry in kb.load() if entry["id"] != "windows-temp"]
    monkeypatch.setattr(kb, "load", lambda: entries)
    assert cli.main([str(home / "stuff ✓")]) == 0
    out = capsys.readouterr().out
    assert "I don't know this one" in out and ".dat" in out and '"verdict": "not verified"' in out


def test_links_are_not_followed(tmp_path):
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / "big").write_bytes(b"x" * 9000)
    (tmp_path / "inside").mkdir()
    try:
        os.symlink(tmp_path / "outside", tmp_path / "inside" / "link", target_is_directory=True)
    except OSError:
        if os.name != "nt":
            raise
        import _winapi  # junctions need no special rights on Windows
        _winapi.CreateJunction(str(tmp_path / "outside"), str(tmp_path / "inside" / "link"))
    stats = measure(tmp_path / "inside")
    assert (stats["bytes"], stats["files"], stats["links"]) == (0, 0, 1)


def test_missing_folder_is_counted_as_error(tmp_path):
    assert measure(tmp_path / "nope")["errors"] == 1


@pytest.mark.parametrize("args", [[], [""], ["   "], ["x", "--scan"]])
def test_usage_errors(args):
    with pytest.raises(SystemExit):
        cli.main(args)


def test_runs_as_module_on_a_legacy_console(tmp_path):
    folder = tmp_path / "日本 folder"
    folder.mkdir()
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    done = subprocess.run([sys.executable, "-m", "whatfolder", str(folder)], capture_output=True, env=env)
    assert done.returncode == 0, done.stderr
