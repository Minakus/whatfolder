// Author: Minakus
// Renders answers. Record text is community-contributed: only textContent, never innerHTML.
const DATA = JSON.parse(document.getElementById("data").textContent);
const input = document.getElementById("path");
const answer = document.getElementById("answer");
const list = document.getElementById("list");
const TYPICAL = [["%LOCALAPPDATA%", "~/AppData/Local"], ["%APPDATA%", "~/AppData/Roaming"],
  ["%PROGRAMDATA%", "C:/ProgramData"], ["%WINDIR%", "C:/Windows"]];
const ICON = { "rebuilds itself": "↻", "you lose settings": "⚙", "you lose data": "!",
  "do not touch": "✕", "not verified": "?" };

function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function band(verdict, text) {
  const node = el("p", "", "band v-" + verdict.replace(/ /g, "-"));
  node.append(el("span", ICON[verdict] || "?", "icon"), el("strong", text || verdict));
  return node;
}

function row(label, text, cls) {
  const node = el("div", "", "row " + (cls || ""));
  node.append(el("h3", label), el("p", text));
  return node;
}

function record(entry, label) {
  label.append(el("h2", entry.title), el("p", "Made by " + entry.program, "by"));
  label.append(band(entry.verdict), row("What is in it", entry.holds));
  if (entry.verdict === "not verified") {
    label.append(row("If you delete it", "Nobody has checked an official source yet, so there is no answer here."));
    return;
  }
  label.append(row("If you delete it", entry.if_deleted));
  if (entry.clean) label.append(row("Clean it the supported way", entry.clean, "clean"));
  const source = row("Source, checked " + entry.checked, "“" + entry.quote + "”", "source");
  const link = el("a", entry.source.replace("https://", ""));
  link.href = entry.source;
  link.rel = "noreferrer";
  source.append(link);
  label.append(source);
}

function unknown(path, label) {
  let portable = normalize(path);
  for (const [variable, prefix] of TYPICAL) {
    if (portable === prefix || portable.startsWith(prefix + "/")) {
      portable = (variable + portable.slice(prefix.length)).replace(/\//g, "\\");
      break;
    }
  }
  const own = /Windows|Mac/.exec(navigator.userAgent);
  const system = systemOf(path, own ? { Windows: "windows", Mac: "macos" }[own[0]] : "linux");
  const skeleton = { id: "program-thing", program: "", title: "", paths: { [system]: [portable] },
    holds: "", verdict: "not verified", checked: new Date().toISOString().slice(0, 10) };
  label.append(el("h2", "I don’t know this one"), band("not verified", "no answer"));
  label.append(row("What you can do", "Do not delete it on a guess. Check the newest file dates and file types. If you find out what it is, add it: one file, one pull request. First check the system below and remove private names."));
  label.append(el("pre", JSON.stringify(skeleton, null, 2)));
}

function show() {
  const text = input.value.trim();
  const isPath = /[\\/]|^[~%$]/.test(text);
  answer.replaceChildren();
  render(isPath ? "" : text.toLowerCase());
  if (!isPath) return;
  const [kind, found] = lookup(text, DATA);
  const label = el("article", "", "label");
  if (kind === "exact") record(found[0], label);
  else if (kind === "inside") {
    label.append(el("h2", "Part of: " + found[0].title), el("p", "Made by " + found[0].program, "by"));
    label.append(band("not verified", "no verdict for this part"));
    label.append(row("What the whole folder holds", found[0].holds));
    label.append(row("Why no verdict", "The known answer is about the whole folder, not this part of it."));
    const whole = found[0].verdict;
    if (whole === "do not touch" || whole === "you lose data") label.append(band(whole, "whole folder: " + whole));
  } else if (kind === "contains") {
    label.append(el("h2", "Several different things"), band("not verified", "do not treat it as one"));
    for (const entry of found) label.append(choice(entry, text));
  } else unknown(text, label);
  answer.append(label);
}

// "under": show the path that lies inside the folder the user asked about.
function choice(entry, under) {
  const button = el("button", "", "choice");
  button.type = "button";
  const paths = Object.values(entry.paths).flat();
  const prefix = under ? normalize(under).toLowerCase() + "/" : "";
  const where = paths.find((p) => normalize(p).toLowerCase().startsWith(prefix)) || paths[0];
  button.append(el("span", entry.verdict, "chip v-" + entry.verdict.replace(/ /g, "-")),
    el("span", entry.title, "name"), el("code", where));
  button.onclick = () => pick(where);
  return button;
}

function pick(path) {
  input.value = path;
  location.hash = "p=" + encodeURIComponent(path);
  show();
  window.scrollTo({ top: 0 });
}

function render(query) {
  const shown = DATA.filter((e) => (e.title + " " + e.program + " " + JSON.stringify(e.paths)).toLowerCase().includes(query));
  list.replaceChildren(...shown.map((e) => choice(e)));
  document.getElementById("count").textContent = shown.length + " of " + DATA.length + " folders";
}

for (const button of document.querySelectorAll("[data-try]")) button.onclick = () => pick(button.dataset.try);
input.addEventListener("input", show);

function fromHash() {
  const match = location.hash.match(/^#p=(.*)$/);
  if (match) { try { input.value = decodeURIComponent(match[1]); } catch { input.value = match[1]; } }
  show();
}
window.addEventListener("hashchange", fromHash);
fromHash();
