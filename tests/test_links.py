# Author: Minakus
"""Links and junctions are counted, never entered, on every supported Python."""
import os

import pytest

from whatfolder.measure import is_link, measure
from whatfolder.scan import scan, system_name


def symlink(target, link):
    try:
        os.symlink(target, link, target_is_directory=target.is_dir())
    except OSError:
        if os.name != "nt":
            raise
        pytest.skip("this account may not create symlinks")


def junction(target, link):
    if os.name != "nt":
        pytest.skip("junctions exist only on Windows")
    import _winapi  # junctions need no special rights
    _winapi.CreateJunction(str(target), str(link))


@pytest.fixture(params=["3.12+", "3.10 and 3.11"])
def python_version(request, monkeypatch):
    if request.param != "3.12+":  # these two names do not exist before 3.12
        monkeypatch.delattr(os.path, "isjunction", raising=False)


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "outside" / "deep").mkdir(parents=True)
    (tmp_path / "outside" / "deep" / "big").write_bytes(b"x" * 9000)
    (tmp_path / "inside" / "sub").mkdir(parents=True)
    (tmp_path / "inside" / "own").write_bytes(b"x" * 1000)
    return tmp_path


def summary(folder):
    stats = measure(folder)
    return stats["bytes"], stats["files"], stats["links"], stats["errors"]


@pytest.mark.parametrize("make", [symlink, junction])
@pytest.mark.parametrize("where,target", [
    ("inside/link", "outside"),      # to another folder
    ("inside/sub/link", "outside"),  # nested
    ("inside/sub/link", "inside"),   # loop back to a parent
    ("inside/link", "gone"),         # target removed afterwards
])
def test_not_followed(tree, python_version, make, where, target):
    goal = tree / target
    goal.mkdir(exist_ok=True)
    make(goal, tree / where)
    if target == "gone":
        goal.rmdir()
    assert is_link(tree / where)
    assert summary(tree / "inside") == (1000, 1, 1, 0)


def test_plain_folders_and_files_are_not_links(tree, python_version):
    assert not is_link(tree / "inside") and not is_link(tree / "inside" / "own")
    assert not is_link(tree / "nothing here")


@pytest.mark.parametrize("make", [symlink, junction])
@pytest.mark.parametrize("linked", ["cache", "cache/tool", "cache/tool/v1"])
def test_scan_does_not_reach_through_a_linked_parent(tmp_path, monkeypatch, python_version, make, linked):
    home, away = tmp_path / "home", tmp_path / "away"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    link = home / linked
    rest = "cache/tool/v1"[len(linked):].strip("/")
    (away / rest).mkdir(parents=True)
    (away / rest / "big").write_bytes(b"x" * 9000)
    link.parent.mkdir(parents=True)
    make(away, link)
    for pattern in ("~/cache/tool/v1", "~/cache/tool/v*"):
        entry = {"id": "t", "paths": {system_name(): [pattern]}}
        assert [stats for _, _, stats in scan([entry])] == [None]
