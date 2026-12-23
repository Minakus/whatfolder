# Author: Minakus
"""The web page is current, and its matcher agrees with the Python one."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from test_match import CASES, ENTRIES

from whatfolder import kb
from whatfolder.match import lookup

ROOT = Path(__file__).resolve().parents[1]


def test_committed_page_is_current():
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "build_page.py"), "--check"],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def javascript(paths, entries):
    script = ("const m=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d);"
              "process.stdin.on('end',()=>{const [p,e]=JSON.parse(s);console.log(JSON.stringify("
              "p.map(x=>{const [k,f]=m.lookup(x,e);return [k,f.map(i=>i.id)]})))})")
    done = subprocess.run(["node", "-e", script, str(ROOT / "tools" / "page" / "match.js")],
                          input=json.dumps([paths, entries]), capture_output=True, text=True,
                          encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return done.stdout and json.loads(done.stdout)


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_javascript_matches_python():
    real = kb.load()
    paths = [path for path, _, _ in CASES]
    for entries, extra in ((ENTRIES, []), (real, ["~/Library", "~/Library/Caches", "C:\\Windows"])):
        every = paths + extra + [p.replace("**", "/a").replace("*", "z") + tail
                                 for e in real for ps in e["paths"].values() for p in ps
                                 for tail in ("", "/sub")]
        expected = [[k, [i["id"] for i in f]] for k, f in (lookup(p, entries) for p in every)]
        assert javascript(every, entries) == expected
