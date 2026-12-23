# Good first issues

Each of these fits in about an hour.

1. **Add one folder you know.** Any program not yet in `whatfolder/data/`. See `CONTRIBUTING.md`.
2. **Add the missing operating system** to a record that lists only one or two, with a vendor page that names the path.
3. **Honour relocation variables.** `--scan` looks only at default places. Let a record list variables such as
   `HF_HOME`, `CARGO_HOME` or `GRADLE_USER_HOME` and check them in `whatfolder/scan.py`.
4. **Turn a `not verified` record into a sourced one**, if any are left.
5. **Weekly source check.** A scheduled GitHub Actions job that runs `tools/check_sources.py` and reports dead links.
6. **`--scan --min 1GB`**: hide small folders.
7. **Show sizes of the parts.** For a folder with several known children, list each child's size.
8. **Keyboard access in the page:** arrow keys through the folder list, `Esc` to clear the box.
