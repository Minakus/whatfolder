# Author: Minakus
"""Load and validate the knowledge base: one JSON file per folder."""
import json
import re
from pathlib import Path

DATA = Path(__file__).parent / "data"
VERDICTS = ("rebuilds itself", "you lose settings", "you lose data", "do not touch", "not verified")
SYSTEMS = ("windows", "macos", "linux")
SOURCED = ("if_deleted", "clean", "source", "quote")
BANNED = re.compile(r"safe(ly)?\s+(to\s+)?(delete|remove)", re.I)


def problems(entry, stem):
    """Return every schema violation of one record."""
    bad = []
    need = ["id", "program", "title", "paths", "holds", "verdict", "checked"]
    unverified = entry.get("verdict") == "not verified"
    if not unverified:
        need += ["if_deleted", "source", "quote"]
    bad += [f"missing {key}" for key in need if not entry.get(key)]
    bad += [f"unknown key {key}" for key in entry if key not in need + list(SOURCED)]
    if bad:
        return bad
    if not all(isinstance(value, str) for key, value in entry.items() if key != "paths"):
        return ["every value except paths must be text"]
    paths = entry["paths"]
    if not isinstance(paths, dict) or not all(
            isinstance(group, list) and all(isinstance(path, str) for path in group)
            for group in paths.values()):
        return ["paths must map a system to a list of texts"]
    if entry["id"] != stem:
        bad.append("id must equal the file name")
    if entry["verdict"] not in VERDICTS:
        bad.append(f"verdict must be one of {VERDICTS}")
    if unverified and any(entry.get(key) for key in SOURCED):
        bad.append("a 'not verified' record cannot claim consequences or a source")
    if not unverified and not entry["source"].startswith("https://"):
        bad.append("source must be an https URL")
    if len(entry.get("quote", "").split()) > 15:
        bad.append("quote must be 15 words or fewer")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", entry["checked"]):
        bad.append("checked must be YYYY-MM-DD")
    if set(entry["paths"]) - set(SYSTEMS) or not all(entry["paths"].values()):
        bad.append(f"paths keys must be among {SYSTEMS}, each with at least one path")
    if BANNED.search(json.dumps(entry)):
        bad.append("say what happens; never say it is safe to delete")
    return bad


def load(folder=DATA):
    entries = []
    for file in sorted(Path(folder).glob("*.json")):
        try:
            entry = json.loads(file.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as error:
            raise ValueError(f"{file.name}: not valid JSON ({error})") from None
        if not isinstance(entry, dict):
            raise ValueError(f"{file.name}: must be a JSON object")
        bad = problems(entry, file.stem)
        if bad:
            raise ValueError(f"{file.name}: {'; '.join(bad)}")
        entries.append(entry)
    return entries
