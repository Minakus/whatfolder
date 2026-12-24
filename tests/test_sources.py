# Author: Minakus
"""The source checker tells a page it could not reach from a page that changed. No network."""
import http.client
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import check_sources  # noqa: E402

ENTRIES = [{"id": name, "verdict": "rebuilds itself", "source": f"https://example.org/{name}",
            "quote": "the quoted words"} for name in ("one", "two")]
ENTRIES.append({"id": "unsure", "verdict": "not verified"})
GOOD = "<p>Here are the <b>quoted</b> words.</p>"


def http_error(code):
    return urllib.error.HTTPError("https://example.org", code, "reason", {}, None)


@pytest.fixture
def web(monkeypatch):
    """Page name -> list of answers, given one per request; the last one repeats."""
    pages = {"one": [GOOD], "two": [GOOD]}

    def fetch(url):
        answers = pages[url.rsplit("/", 1)[1]]
        reply = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(check_sources, "fetch", fetch)
    monkeypatch.setattr(check_sources.kb, "load", lambda: ENTRIES)
    monkeypatch.setattr(check_sources.time, "sleep", lambda seconds: None)
    return pages


TEMPORARY = [http_error(429), http_error(503), urllib.error.URLError("getaddrinfo failed"),
             TimeoutError("timed out"), http.client.IncompleteRead(b"")]


@pytest.mark.parametrize("error", TEMPORARY, ids=repr)
def test_temporary_trouble_is_tried_again(web, capsys, error):
    web["one"] = [error, GOOD]
    assert check_sources.main([]) == 0
    assert "2/2 sources confirmed" in capsys.readouterr().out


@pytest.mark.parametrize("error", TEMPORARY, ids=repr)
def test_unreached_page_is_not_called_a_failed_source(web, capsys, error):
    web["one"] = [error]
    assert check_sources.main([]) == 2
    out = capsys.readouterr().out
    assert "FAIL" not in out and "NOT REACHED one" in out and "1/2 sources confirmed" in out


@pytest.mark.parametrize("reply", ["<p>Something else</p>", http_error(404), http_error(410)], ids=repr)
def test_changed_or_missing_page_fails(web, capsys, reply):
    web["one"], web["two"] = [reply], [http_error(429)]
    assert check_sources.main([]) == 1
    out = capsys.readouterr().out
    assert "FAIL one" in out and "NOT REACHED two" in out


@pytest.mark.parametrize("ids,code,words", [
    (["nosuch-id"], 1, "nosuch-id: no such record"), (["one", "nosuch-id"], 1, "1/1 sources confirmed"),
    (["unsure"], 1, "unsure: not verified"), (["one", "one"], 0, "1/1 sources confirmed"),
])
def test_ids_that_cannot_be_checked_are_named(web, capsys, ids, code, words):
    assert check_sources.main(ids) == code
    assert words in capsys.readouterr().out
