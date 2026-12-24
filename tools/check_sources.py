# Author: Minakus
"""Re-open every record's source and confirm the quoted words are still on the page.

    python tools/check_sources.py [id ...]

Needs the network; only reads. A record that says FAIL must be fixed or set to "not verified".
NOT REACHED (no network, too many requests, server trouble) says nothing about the record: run it again.
Exit code: 0 all confirmed, 1 a source failed or an id cannot be checked, 2 only unreached pages.
"""
import html
import http.client
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from whatfolder import kb  # noqa: E402

AGENT = "Mozilla/5.0 (compatible; whatfolder-source-check)"
BLOCK = r"</?(?:p|div|li|ul|ol|br|tr|td|th|h\d|section|pre|table)\b[^>]*>"


def squash(text):
    """Compare words only: ignore case, spacing, markup and punctuation style."""
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def page_text(raw):
    raw = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", raw)
    raw = re.sub(BLOCK, " ", raw, flags=re.I)
    raw = re.sub(r"<[a-zA-Z/!][^<>]*>", "", raw)
    return html.unescape(raw)


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept-Language": "en"})
    with urllib.request.urlopen(request, timeout=40) as response:
        return response.read().decode("utf-8", errors="replace")


def check(entry):
    """("ok" | "FAIL" | "NOT REACHED", why)."""
    try:
        raw = fetch(entry["source"])
    except (OSError, http.client.HTTPException) as error:
        gone = isinstance(error, urllib.error.HTTPError) and error.code in (404, 410)
        return "FAIL" if gone else "NOT REACHED", f"cannot open source: {error}"
    # Markdown sources keep <placeholders>, so try the raw text too.
    wanted = squash(entry["quote"])
    if wanted in squash(page_text(raw)) or wanted in squash(raw):
        return "ok", ""
    return "FAIL", "quote not found on the page"


def main(ids):
    records = [entry for entry in kb.load() if not ids or entry["id"] in ids]
    entries = [entry for entry in records if entry["verdict"] != "not verified"]
    unknown = sorted(set(ids) - {entry["id"] for entry in entries})
    for name in unknown:
        known = any(entry["id"] == name for entry in records)
        print(f"{name}: {'not verified, so it has no source to check' if known else 'no such record'}")
    results, waiting = {}, entries
    for pause in (0, 5, 20):
        if not waiting:
            break
        if pause:
            print(f"{len(waiting)} pages not reached, trying again in {pause} s", file=sys.stderr, flush=True)
            time.sleep(pause)
        with ThreadPoolExecutor(8) as pool:
            results.update(zip([entry["id"] for entry in waiting], pool.map(check, waiting)))
        waiting = [entry for entry in waiting if results[entry["id"]][0] == "NOT REACHED"]
    for name, (state, why) in results.items():
        if state != "ok":
            print(f"{state} {name}: {why}")
    states = [state for state, _ in results.values()]
    print(f"{states.count('ok')}/{len(entries)} sources confirmed")
    return 1 if unknown or "FAIL" in states else 2 if waiting else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
