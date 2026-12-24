# Changelog

## 0.1.0 (unreleased)

- `whatfolder <folder>`: what it is, what happens if deleted, the supported clean command and the source.
- `--scan`: known folders on this computer by size. `--json` output.
- One offline web page built from the same records.
- Junctions are not followed on Python 3.10 and 3.11 either, and `--scan` does not reach through a linked parent folder.
- Heavier verdicts for the Go build cache (fuzzing inputs), `node_modules` and the Poetry cache.
- `docker system prune` is described as removing dangling images only.
- `tools/check_sources.py` re-checks that each quoted sentence is still on the vendor page. Pages that do not answer
  are tried again and reported apart from failed sources; ids that cannot be checked are named.
- `--scan` names the folder it is measuring, and a single folder's answer is printed before its size is measured.
- An unquoted path with spaces gets a hint about quotes.
- `%LOCALAPPDATA%\x` and `%LOCALAPPDATA%/x` give the same answer when the folder has been redirected.
- `--json` lists linked folders too, with `"link": true` and no size.
- The template for an unknown folder names the system the path belongs to, in the command line and on the page.
- On Windows, redirected output is UTF-8, so letters missing from the old code page are no longer replaced by `?`.
