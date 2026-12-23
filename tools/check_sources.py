# Author: Minakus
"""Re-open every record's source and confirm the quoted words are still on the page.

    python tools/check_sources.py [id ...]

Needs the network; only reads. A record that fails must be fixed or set to "not verified".
"""
import html
import re
import sys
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
    try:
        raw = fetch(entry["source"])
    except OSError as error:
        return f"cannot open source: {error}"
    # Markdown sources keep <placeholders>, so try the raw text too.
    wanted = squash(entry["quote"])
    if wanted in squash(page_text(raw)) or wanted in squash(raw):
        return ""
    return "quote not found on the page"


def main(ids):
    entries = [e for e in kb.load() if e["verdict"] != "not verified" and (not ids or e["id"] in ids)]
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(check, entries))
    failed = [(e["id"], why) for e, why in zip(entries, results) if why]
    for name, why in failed:
        print(f"FAIL {name}: {why}")
    print(f"{len(entries) - len(failed)}/{len(entries)} sources confirmed")
    return 1 if failed or (ids and len(entries) != len(ids)) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
