# Contributing

The most useful contribution is one folder: **one file, one pull request**.

## Add a folder

Create `whatfolder/data/<id>.json`:

```json
{
  "id": "example-cache",
  "program": "Example",
  "title": "Example download cache",
  "paths": {
    "windows": ["%LOCALAPPDATA%\\example\\cache"],
    "macos": ["~/Library/Caches/example"],
    "linux": ["~/.cache/example"]
  },
  "holds": "Downloaded archives.",
  "if_deleted": "Example downloads them again when it needs them.",
  "verdict": "rebuilds itself",
  "clean": "example cache clean",
  "source": "https://example.org/docs/cache",
  "quote": "at most fifteen words copied from that page",
  "checked": "2026-12-23"
}
```

Then run:

```
python tools/check_sources.py example-cache
python tools/build_page.py
python -m pytest -q
```

`FAIL` from the first command means the page or the quoted words are gone. `NOT REACHED` means the page did not
answer: run it again later.

## Rules

- **The source is the vendor's own documentation or source code.** No blogs, forums or cleaning-tool databases.
  Do not copy from Winapp2 or similar lists; their licences differ from this project's.
- **The verdict is the worst thing that can happen to anything inside.**

  | verdict | meaning |
  |---|---|
  | `rebuilds itself` | recreated or downloaded again; nothing unique is lost |
  | `you lose settings` | preferences, logins or installed add-ons must be set up again |
  | `you lose data` | something that may exist nowhere else is gone |
  | `do not touch` | deleting by hand breaks the system or the program |
  | `not verified` | no official source checked: no consequence, command or source allowed |

- Never write "safe to delete". Say what happens.
- Keep paths narrow: the cache, not the whole program folder that also holds settings.
- `paths` may use `%LOCALAPPDATA%`, `%APPDATA%`, `%USERPROFILE%`, `%PROGRAMDATA%`, `%PROGRAMFILES%`,
  `%WINDIR%`, `%TEMP%` and `~`. `*` matches within one folder name; a leading `**/` matches anywhere.
- Remove user names and private folder names from paths.

## Found a wrong answer?

That matters more than a new record. Open an issue with the record's id and the page that says otherwise.
If in doubt, the verdict gets heavier until it is settled.

## Code changes

Standard library only. The package must never write, rename or delete anything
(`tests/test_readonly.py` enforces it). `whatfolder/match.py` and `tools/page/match.js` must stay equal.
Keep files under 150 lines.
