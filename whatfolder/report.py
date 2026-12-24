# Author: Minakus
"""Plain-text answers."""
import json
import textwrap
import time

from .match import normalize, system_of
from .measure import human

HEADLINE = {
    "rebuilds itself": "REBUILDS ITSELF",
    "you lose settings": "YOU LOSE SETTINGS",
    "you lose data": "YOU LOSE DATA",
    "do not touch": "DO NOT TOUCH",
    "not verified": "NOT VERIFIED",
}
TYPICAL = (("%LOCALAPPDATA%", "~/AppData/Local"), ("%APPDATA%", "~/AppData/Roaming"),
           ("%PROGRAMDATA%", "C:/ProgramData"), ("%WINDIR%", "C:/Windows"))


def field(label, text):
    body = textwrap.fill(text, 72, initial_indent="    ", subsequent_indent="    ",
                         break_long_words=False, break_on_hyphens=False)
    return f"  {label}\n{body}"


def record(entry):
    lines = [f"  {entry['title']}  ({entry['program']})", "",
             f"  >> {HEADLINE[entry['verdict']]}", "", field("What is in it", entry["holds"])]
    if entry["verdict"] == "not verified":
        lines.append(field("If you delete it", "Nobody has checked an official source yet, "
                           "so whatfolder will not guess."))
        return "\n".join(lines)
    lines.append(field("If you delete it", entry["if_deleted"]))
    if entry.get("clean"):
        lines.append(field("Clean it the supported way", entry["clean"]))
    lines.append(f"  Source (checked {entry['checked']})\n    {entry['source']}")
    return "\n".join(lines)


def facts(stats):
    newest = time.strftime("%Y-%m-%d", time.localtime(stats["newest"])) if stats["files"] else "-"
    text = f"  On disk: {human(stats['bytes'])} in {stats['files']} files, newest change {newest}"
    if stats["types"]:
        text += "\n  Mostly: " + ", ".join(f"{name} {human(size)}" for name, size in stats["types"])
    if stats["links"]:
        text += f"\n  Links not followed: {stats['links']}"
    if stats["errors"]:
        text += f"\n  Could not read: {stats['errors']} (size is a lower bound)"
    return text


def portable(path):
    """The path without a user name, ready to paste into a new record."""
    path = normalize(path)
    for variable, prefix in TYPICAL:
        if path == prefix or path.startswith(prefix + "/"):
            return (variable + path[len(prefix):]).replace("/", "\\")
    return path


def template(path, system):
    skeleton = {"id": "program-thing", "program": "", "title": "",
                "paths": {system_of(path, system): [portable(path)]},
                "holds": "", "verdict": "not verified", "checked": time.strftime("%Y-%m-%d")}
    return ("  Know what it is? Add one file, whatfolder/data/program-thing.json\n"
            "  (first check the system below, and the path for private names):\n\n"
            + textwrap.indent(json.dumps(skeleton, indent=2), "    "))


def answer(path, kind, entries, system):
    if kind == "exact":
        return record(entries[0])
    if kind == "inside":
        entry = entries[0]
        note = (f"This is a part of \"{entry['title']}\". "
                "whatfolder makes no claim about this part on its own.")
        if entry["verdict"] in ("do not touch", "you lose data"):
            whole = [field("Careful: the folder around it is marked", HEADLINE[entry["verdict"]]),
                     record(entry)]
        else:
            whole = [field("The whole folder", entry["holds"])]
        return "\n".join([field("No verdict for this folder", note), *whole])
    if kind == "contains":
        lines = [field("No verdict", "This folder holds several different things. "
                       "Do not treat it as one. Known parts:")]
        lines += [f"    {HEADLINE[item['verdict']]:<18} {item['title']}" for item in entries]
        return "\n".join(lines)
    return "  I don't know this one.\n\n" + template(path, system)
