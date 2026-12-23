# Author: Minakus
"""Every record: schema, source, wording, unique paths, and each path finds its own record."""
import json
from collections import Counter

import pytest

from whatfolder import kb
from whatfolder.match import lookup, normalize

ENTRIES = kb.load()
GOOD = {"id": "a", "program": "A", "title": "A cache", "paths": {"linux": ["~/.a"]}, "holds": "x",
        "if_deleted": "y", "verdict": "rebuilds itself", "source": "https://example.org",
        "quote": "words", "checked": "2026-01-01"}


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda e: e["id"])
def test_own_paths_resolve_to_record(entry):
    for patterns in entry["paths"].values():
        for pattern in patterns:
            path = pattern.replace("**", "~/project").replace("*", "x")
            kind, found = lookup(path, ENTRIES)
            assert (kind, found[0]["id"]) == ("exact", entry["id"]), path


def test_no_path_belongs_to_two_records():
    seen = Counter()
    for entry in ENTRIES:
        for system, patterns in entry["paths"].items():
            for pattern in patterns:
                seen[system, normalize(pattern).lower()] += 1
    assert [key for key, count in seen.items() if count > 1] == []


def test_no_folder_is_lighter_than_something_inside_it():
    weight = {"rebuilds itself": 1, "you lose settings": 2, "you lose data": 3, "do not touch": 3}
    paths = [(system, normalize(pattern).lower(), entry) for entry in ENTRIES
             for system, patterns in entry["paths"].items() for pattern in patterns]
    wrong = [(outer["id"], inner["id"]) for system, parent, outer in paths
             for other, child, inner in paths
             if system == other and child.startswith(parent + "/")
             and 0 < weight.get(outer["verdict"], 0) < weight.get(inner["verdict"], 0)]
    assert wrong == []


def test_good_record_passes():
    assert kb.problems(GOOD, "a") == []


@pytest.mark.parametrize("change", [
    {"source": "http://example.org"}, {"source": ""}, {"quote": ""}, {"verdict": "safe"},
    {"checked": "yesterday"}, {"paths": {"bsd": ["~/x"]}}, {"paths": {"linux": []}},
    {"if_deleted": "It is safe to delete."}, {"holds": "Safely removed files"},
    {"quote": "word " * 16}, {"surprise": 1}, {"verdict": "not verified"},
    {"source": 7}, {"paths": ["~/a"]}, {"paths": {"linux": [1]}}, {"holds": ["x"]},
])
def test_bad_record_is_rejected(change):
    assert kb.problems({**GOOD, **change}, "a")


@pytest.mark.parametrize("content", ["{", "[]", '{"id": "x"}', "\xff"])
def test_broken_file_names_itself(tmp_path, content):
    (tmp_path / "broken.json").write_bytes(content.encode("latin-1"))
    with pytest.raises(ValueError, match="broken.json"):
        kb.load(tmp_path)


def test_files_are_utf8_json():
    for file in kb.DATA.glob("*.json"):
        json.loads(file.read_bytes().decode("utf-8"))
