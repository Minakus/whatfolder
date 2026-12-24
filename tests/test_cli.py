# Author: Minakus
"""What the command line prints, when, and where. Synthetic folders only."""
import json
import os
import subprocess
import sys

import pytest
from test_links import junction, symlink
from test_readonly import home  # noqa: F401  (fixture)

from whatfolder import __main__ as cli
from whatfolder import kb
from whatfolder.report import answer


@pytest.fixture
def screen(monkeypatch, capsys):
    """What had reached the screen each time a folder started being measured."""
    seen, real = [], cli.measure

    def spy(path):
        seen.append((str(path), capsys.readouterr()))
        return real(path)

    monkeypatch.setattr(cli, "measure", spy)
    monkeypatch.setattr("whatfolder.scan.measure", spy)
    return seen


@pytest.mark.parametrize("args", [["--scan"], ["--scan", "--json"]])
def test_scan_names_each_folder_before_measuring_it(home, screen, capsys, args):  # noqa: F811
    assert cli.main(args) == 0
    titles = {entry["title"] for entry in kb.load()}
    assert screen
    for path, shown in screen:
        assert shown.out == "" and any(title in shown.err for title in titles), path


def test_answer_is_printed_before_the_folder_is_measured(home, screen):  # noqa: F811
    assert cli.main(["~/.npm"]) == 0
    (_, shown), = screen
    assert "REBUILDS ITSELF" in shown.out and "measuring" in shown.err


def test_stopping_the_measuring_keeps_the_answer(home, monkeypatch, capsys):  # noqa: F811
    def stop(path):
        raise KeyboardInterrupt
    monkeypatch.setattr(cli, "measure", stop)
    assert cli.main(["~/.npm"]) == 130
    assert "REBUILDS ITSELF" in capsys.readouterr().out


def test_status_line_leaves_no_trace_on_a_terminal(home, monkeypatch, capsys):  # noqa: F811
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True, raising=False)
    assert cli.main(["--scan"]) == 0
    err = capsys.readouterr().err
    assert "measuring" in err and "\n" not in err
    line = ""
    for part in err.split("\r"):
        line = part + line[len(part):]
    assert line.strip() == ""


@pytest.mark.parametrize("args", [
    [r"C:\Nope", r"Files\nodejs"], [r"C:\OneDrive", "-", r"Sam\x"], ["/a/My", "-old", "files"],
    ["~/Library/Application", "Support/Code", "--json"], ["C:\\a", "b", "c"],
])
def test_unquoted_path_gets_a_hint_about_quotes(args, capsys):
    with pytest.raises(SystemExit) as stop:
        cli.main(args)
    err = capsys.readouterr().err
    assert stop.value.code == 2 and "put it in quotes" in err


def test_mistyped_option_gets_no_hint_about_quotes(capsys):
    with pytest.raises(SystemExit):
        cli.main(["--scna"])
    err = capsys.readouterr().err
    assert "unrecognized arguments: --scna" in err and "quotes" not in err


@pytest.mark.parametrize("spelling", [
    r"%LOCALAPPDATA%\npm-cache", "%LOCALAPPDATA%/npm-cache", r'"%LocalAppData%\npm-cache"',
    r"  %LOCALAPPDATA%\npm-cache\ ", "'%LOCALAPPDATA%/npm-cache'",
])
def test_every_spelling_of_a_redirected_variable_agrees(tmp_path, monkeypatch, capsys, spelling):
    (tmp_path / "moved" / "npm-cache").mkdir(parents=True)
    # Percent signs are expanded on Windows only; elsewhere the path is just not found.
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "moved"))
    assert cli.main([spelling, "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert (result["match"], result["records"][0]["id"]) == ("exact", "npm-cache")


@pytest.mark.skipif(os.name != "nt", reason="percent signs are expanded on Windows only")
def test_variable_without_a_usual_place_is_looked_up_where_it_points(tmp_path, monkeypatch, capsys):
    (tmp_path / "node_modules").mkdir()
    entries = [entry for entry in kb.load() if entry["id"] == "node-modules"]
    monkeypatch.setattr(kb, "load", lambda: entries)
    monkeypatch.setenv("MY_CODE", str(tmp_path / "node_modules"))
    for spelling in ("%MY_CODE%", "%MY_CODE%\\", "%MY_CODE%/"):
        assert cli.main([spelling, "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["match"] == "exact"


@pytest.mark.parametrize("make", [symlink, junction])
def test_json_reports_linked_folders(home, tmp_path, capsys, make):  # noqa: F811
    (tmp_path / "away").mkdir()
    places = [home / "AppData/Local/pip/Cache", home / ".cache/pip", home / "Library/Caches/pip"]
    for place in places:
        place.parent.mkdir(parents=True)
        make(tmp_path / "away", place)
    assert cli.main(["--scan", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [(row["link"], row["bytes"], row["errors"]) for row in rows
            if row["id"] == "pip-cache"] == [(True, None, None)]
    assert [row["link"] for row in rows if row["id"] == "npm-cache"] == [False]
    assert cli.main([str(places[0]), "--json"]) == 0
    one = json.loads(capsys.readouterr().out)
    assert one["link"] is True and one["stats"] is None


def test_template_names_the_system_of_the_path():
    for own in ("windows", "macos", "linux"):
        assert '"macos": [' in answer("/Users/anna/Library/Thing", "unknown", [], own)
        assert '"windows": [' in answer(r"C:\Users\anna\Mystery\folder", "unknown", [], own)


def test_redirected_output_keeps_every_letter(tmp_path):
    folder = tmp_path / "Ayşe 😀 مريم שרה 日本"
    folder.mkdir()
    env = {key: value for key, value in os.environ.items() if key not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    done = subprocess.run([sys.executable, "-m", "whatfolder", str(folder)], capture_output=True, env=env)
    assert done.returncode == 0 and str(folder) in done.stdout.decode("utf-8")
