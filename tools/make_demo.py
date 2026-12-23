# Author: Minakus
"""Record docs/demo.gif: a path is pasted into the page and its story appears.

Needs Chrome or Edge and Pillow (only for this script). Uses made-up paths only.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SIZE = (820, 960)
GROUND = (28, 58, 138)  # --ground in style.css
# shortcut: fixed cut heights for the reveal; re-check by eye if the page layout changes.
CUTS = (350, 530)
STORY = [r"%LOCALAPPDATA%\npm-cache", "~/Library/Application Support/MobileSync/Backup",
         r"C:\Windows\WinSxS"]


def browser():
    places = [os.environ.get("CHROME"), shutil.which("google-chrome"), shutil.which("chromium"),
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
    for place in places:
        if place and Path(place).exists():
            return place
    sys.exit("Set CHROME to a Chrome or Edge executable.")


def shot(exe, work, fragment):
    target = Path(work) / "shot.png"
    target.unlink(missing_ok=True)
    url = (ROOT / "docs" / "index.html").as_uri() + fragment
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    f"--user-data-dir={work}/profile", f"--window-size={SIZE[0]},{SIZE[1]}",
                    f"--screenshot={target}", url], check=True, capture_output=True, timeout=60)
    return Image.open(target).convert("RGB")


def main():
    exe = browser()
    frames, times = [], []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        frames.append(shot(exe, work, ""))
        times.append(1200)
        for path in STORY:
            # Reveal the pasted path, then the verdict, then the rest of the label.
            full = shot(exe, work, "#p=" + quote(path, safe=""))
            for cut, pause in zip(CUTS, (500, 900)):
                partial = full.copy()
                partial.paste(GROUND, (0, cut, *SIZE))
                frames.append(partial)
                times.append(pause)
            frames.append(full)
            times.append(3200)
    palette = [frame.quantize(colors=64, dither=Image.Dither.NONE) for frame in frames]
    palette[0].save(ROOT / "docs" / "demo.gif", save_all=True, append_images=palette[1:],
                    duration=times, loop=0, optimize=True)
    for index, frame in enumerate(frames):
        if "--frames" in sys.argv:
            frame.save(Path(sys.argv[sys.argv.index("--frames") + 1]) / f"frame{index}.png")
    print(f"docs/demo.gif: {(ROOT / 'docs' / 'demo.gif').stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
