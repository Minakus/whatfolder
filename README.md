# whatfolder

**Point it at a mysterious folder: which program made it, what is inside, and what happens if you delete it. With the source. It never deletes anything.**

![A folder path is pasted and its label appears: rebuilds itself, you lose data, do not touch](docs/demo.gif)

Download or clone this repository, open a terminal in its folder and run:

```
python -m whatfolder --scan
```

Python 3.10 or newer, nothing else to install. Windows, macOS and Linux.
No Python? Open `docs/index.html` in a browser and paste a path: the page is one offline file.

## Examples

```
$ python -m whatfolder "~/Library/Application Support/MobileSync/Backup"

  iPhone and iPad backups  (iTunes / Finder / Apple Devices)

  >> YOU LOSE DATA

  What is in it
    Backups of iPhones and iPads made on this computer. A backup may be
    the only copy of old photos, messages or app data.
  If you delete it
    Deleted backups cannot be recovered. You can no longer restore a
    device from them.
  Clean it the supported way
    Apple Devices app or Finder: General tab > Manage Backups >
    right-click a backup > Delete
  Source (checked 2026-12-23)
    https://support.apple.com/en-us/108809
```

```
python -m whatfolder "%LOCALAPPDATA%\npm-cache"   # any system's path works, even if it is not on this computer
python -m whatfolder ~/.cache                     # several things in one folder: lists them, no single verdict
python -m whatfolder --scan --json                # for scripts
```

Put a path in quotes, above all when it contains spaces. In JSON, a folder reached through a link has
`"link": true` and no size (`"bytes": null` in a scan, `"stats": null` for one folder).

## The answers

| verdict | meaning |
|---|---|
| `rebuilds itself` | recreated or downloaded again; nothing unique is lost |
| `you lose settings` | preferences, logins or installed add-ons must be set up again |
| `you lose data` | something that may exist nowhere else is gone |
| `do not touch` | do not delete by hand; if there is a clean command, use that |
| `not verified` | known folder, but no official source checked, so no promise |

There is deliberately no "safe to delete". Some things that look like caches are not: the JetBrains cache folder
also holds Local History, `~/.cache/huggingface` also holds your login token, and uv warns against removing
files from its cache by hand.

## How it works

- **One folder, one file** in `whatfolder/data/`: paths, what it holds, consequence, clean command, the vendor's
  page, a quote of up to 15 words from it, and the date it was checked.
- `python tools/check_sources.py` opens every source again and fails if the page or the quoted words are gone. A page
  that does not answer is tried again, then reported as `NOT REACHED`, not as a failed source. The quote shows
  that the page is real and says what was quoted; the plain-English summary is still a human reading of it.
- A path is matched as text, so user names, `%LOCALAPPDATA%`, `~` and `/home/...` all work.
- A part of a known folder gets **no verdict**. An unknown folder gets "I don't know this one", its newest file
  date and file types, and a ready template for adding it. The template's system is read from the path; when the path
  does not tell (`~/.thing`), it is the system you are on, so check it.
- Reading only: names, sizes and dates. No file in your folders is opened, links and junctions found inside
  them are not followed, `--scan` does not measure a folder it could only reach through a link, and a test watches Python's audit events to prove that nothing is written, renamed or
  removed. (Python itself may cache its compiled code next to whatfolder's own sources.)

## Limits

- 79 folders, 4 of them `not verified`. Most folders on a disk will still be unknown.
- `--scan` looks only at default locations. If you moved a cache (`HF_HOME`, `CARGO_HOME`, custom settings),
  it will not find it.
- Sizes are file lengths. Hard links (uv, pnpm, WinSxS) are counted more than once, so the space you get back
  can be much smaller.
- Large folders take time: a scan of a well-used disk can take half a minute, and several minutes the first time.
  The folder being measured is named meanwhile (on stderr), and the table comes at the end. For a single folder the
  answer comes first and its size later; Ctrl+C stops the measuring. `--json` prints only when everything is measured.
- On Windows, output sent to a file or a pipe is UTF-8. Windows PowerShell 5.1 can still garble non-English letters
  when it reads that output with an older console code page; `--json` is plain ASCII and survives.
- Some consequences are inferred from the vendor page rather than stated there word for word. If you find one
  that is wrong, please open an issue; it is the most important kind.
- Keep a backup. This explains folders; it does not guarantee your particular setup.

## Similar tools

| tool | what it does | difference |
|---|---|---|
| [Roomy](https://github.com/krezio/roomy) | explains items in plain English and cleans them, with a UI | Windows only. If you use Windows and want one-click cleaning, try it. whatfolder covers three systems, shows a source per folder and cannot delete |
| [Mole](https://github.com/tw93/Mole), [BleachBit](https://github.com/bleachbit/bleachbit) | find and clean junk | they act; whatfolder explains |
| [npkill](https://github.com/voidcosmos/npkill), [kondo](https://github.com/tbillington/kondo) | delete project build folders | narrower and destructive by design |
| [SquirrelDisk](https://github.com/adileo/squirreldisk) | shows where the space went | size, not meaning. Use it first, then paste the big paths here |
| [xdg-ninja](https://github.com/b3nj5m1n/xdg-ninja) | tidies dotfiles in `$HOME` | about location, not consequences |

The data is plain JSON under the MIT licence, so other tools can import it.

## Contributing

One folder is one file and one pull request: see [CONTRIBUTING.md](CONTRIBUTING.md) and
[good first issues](docs/good-first-issues.md).

`pip install pytest && python -m pytest -q` runs the tests (Node is needed for the web matcher test).

## Licence

MIT. Author: Minakus. Product names belong to their owners; this project is not affiliated with any of them.
