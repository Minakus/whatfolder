// Author: Minakus
// Same logic as whatfolder/match.py; tests/test_page.py keeps the two equal.
const VARIABLES = {
  localappdata: "~/AppData/Local", appdata: "~/AppData/Roaming", userprofile: "~", home: "~",
  temp: "~/AppData/Local/Temp", programdata: "C:/ProgramData",
  "programfiles(x86)": "C:/Program Files (x86)", programfiles: "C:/Program Files",
  windir: "C:/Windows", systemroot: "C:/Windows", xdg_cache_home: "~/.cache",
  xdg_config_home: "~/.config", xdg_data_home: "~/.local/share",
};
const VARIABLE = /^(?:%([^%/]+)%|\$env:(\w+)|\$\{(\w+)\}|\$(\w+))(?=\/|$)/i;
const HOME = /^(?:[a-z]:\/users\/[^/]+|\/users\/[^/]+|(?:\/var)?\/home\/[^/]+|\/root)(?=\/|$)/i;

// Heavier verdicts win ties.
const WEIGHT = { "rebuilds itself": 1, "you lose settings": 2, "you lose data": 3, "do not touch": 4 };

// Resolve "." and ".." without touching the disk.
function collapse(path) {
  const kept = [];
  for (const part of path.split("/")) {
    if (part === ".." && kept.length > 1 && !["..", "~"].includes(kept[kept.length - 1])) kept.pop();
    else if (part !== ".") kept.push(part);
  }
  return kept.join("/");
}

function normalize(path) {
  path = path.trim().replace(/^["']+|["']+$/g, "").trim().replace(/\\/g, "/");
  path = path.replace(/^\/\/[?.]\//, "").replace(/\/{2,}/g, "/");
  const found = path.match(VARIABLE);
  if (found) {
    const name = found.slice(1).find(Boolean).toLowerCase();
    if (Object.hasOwn(VARIABLES, name)) path = VARIABLES[name] + path.slice(found[0].length);
  }
  path = collapse(path.replace(HOME, "~").replace(/^[a-z]:/i, "C:"));
  return path.replace(/\/+$/, "") || "/";
}

// The system a path belongs to, or own (the reader's) when the path does not tell.
function systemOf(path, own) {
  const typed = path.trim().replace(/^["']+|["']+$/g, "").trim();
  const usual = normalize(path);
  if (/^(?:[a-z]:|%|\$env:|[^/]*\\)/i.test(typed) || /^(?:C:|~\/AppData(?:\/|$))/i.test(usual)) return "windows";
  if (/^(?:(?:\/var)?\/home\/|\/root(?:\/|$)|\$\{?XDG_)/i.test(typed)) return "linux";
  if (/^\/(?:Users|Library|Applications|System|Volumes|private|opt\/homebrew)(?:\/|$)/.test(typed)
    || /^~\/Library(?:\/|$)/.test(usual)) return "macos";
  return typed.startsWith("/") && own === "windows" ? "linux" : own;
}

function same(part, pattern, fold) {
  if (fold) { part = part.toLowerCase(); pattern = pattern.toLowerCase(); }
  const escaped = pattern.split("*").map((p) => p.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  return new RegExp("^" + escaped.join(".*") + "$", "s").test(part);
}

function compare(parts, pattern, fold) {
  const anywhere = pattern[0] === "**";
  if (anywhere) pattern = pattern.slice(1);
  const size = pattern.length;
  const starts = anywhere ? parts.length : 1;
  for (let start = 0; start < starts; start++) {
    const window = parts.slice(start, start + size);
    if (window.length === size && window.every((p, i) => same(p, pattern[i], fold))) {
      const literal = pattern.filter((p) => !p.includes("*")).length;
      return [start + size === parts.length ? "exact" : "inside", [anywhere ? 0 : 1, size, literal]];
    }
  }
  if (!anywhere && parts.length < size && parts.every((p, i) => same(p, pattern[i], fold))) {
    return ["contains", [1, size, 0]];
  }
  return null;
}

const weight = (entry) => WEIGHT[entry.verdict] || 0;
const higher = ([a, x], [b, y]) => (a[0] - b[0] || a[1] - b[1] || a[2] - b[2] || weight(x) - weight(y)) > 0;

function lookup(path, entries) {
  const parts = normalize(path).split("/");
  const found = { exact: [], inside: [], contains: [] };
  for (const entry of entries) {
    for (const [system, patterns] of Object.entries(entry.paths)) {
      for (const pattern of patterns) {
        const result = compare(parts, normalize(pattern).split("/"), system !== "linux");
        if (result) found[result[0]].push([result[1], entry]);
      }
    }
  }
  const best = (matches) => matches.reduce((top, item) => (higher(item, top) ? item : top));
  if (found.exact.length) {
    const [score, entry] = best(found.exact);
    // A generic "**/" pattern must not speak over a specific or untouchable folder around it.
    const outer = found.inside.filter(([s, e]) => s[0] || e.verdict === "do not touch");
    if (score[0] || !outer.length) return ["exact", [entry]];
    return ["inside", [best(outer)[1]]];
  }
  if (found.inside.length) return ["inside", [best(found.inside)[1]]];
  const unique = [...new Map(found.contains.map(([, e]) => [e.id, e])).values()];
  return unique.length ? ["contains", unique] : ["unknown", []];
}

if (typeof module !== "undefined") module.exports = { normalize, lookup, systemOf };
