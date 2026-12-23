# Author: Minakus
"""Build docs/index.html (one offline file) from the knowledge base.

    python tools/build_page.py          write the page
    python tools/build_page.py --check  fail if the committed page is out of date
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from whatfolder import kb  # noqa: E402

PAGE = ROOT / "docs" / "index.html"


def build():
    parts = ROOT / "tools" / "page"

    def read(name):
        return (parts / name).read_text(encoding="utf-8")

    # "<" is escaped so no record text can close the script element.
    data = json.dumps(kb.load(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = read("template.html")
    for marker, content in (("CSS", read("style.css")), ("MATCH", read("match.js")),
                            ("APP", read("app.js")), ("DATA", data)):
        html = html.replace(f"/*{marker}*/", content.strip("\n"), 1)
    return html


if __name__ == "__main__":
    if "--check" in sys.argv:
        current = PAGE.read_text(encoding="utf-8") if PAGE.exists() else ""
        sys.exit(0 if current == build() else "docs/index.html is out of date: run tools/build_page.py")
    PAGE.write_text(build(), encoding="utf-8", newline="\n")
    print(f"wrote {PAGE.relative_to(ROOT)}")
