"""Builds the GitHub wiki pages from the documentation in the repository, so the wiki is never edited by hand.
usage: python3 -I tools/build_wiki.py <repository folder> <wiki folder>"""
import os, re, sys

repo, out = sys.argv[1], sys.argv[2]
BLOB = "https://github.com/silitho/BenchLab/blob/main/"


def read(name):
    with open(os.path.join(repo, name), encoding="utf-8") as f:
        return f.read()


def anchor(title):
    return re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")


def sections(text):
    """{heading: whole section} for the '## ' headings."""
    parts = re.split(r"(?m)^(?=## )", text)[1:]
    return {p.split("\n", 1)[0][3:].strip(): p.rstrip() + "\n" for p in parts}


LANG = {
    "en": dict(help="help.md", install="INSTALL.md",
               req="Requirements", inst="Installation", req_head="1. Requirements",
               pages=[("What-the-tests-are-for", ["What the tests are for", "Self-tests of BenchLab", "Abbreviations"]),
                      ("SPRT-matches", ["The test folder", "SPRT matches"]),
                      ("Engine-check", ["Engine check"]),
                      ("Test-positions", ["Test positions"]),
                      ("Spectator-page", ["Spectator page", "Dashboards", "The token", "Queue file"]),
                      ("Tournaments", ["Tournament page"]),
                      ("Go-matches", ["Go matches (SiGo)", "Win rates of Go games", "Chess or Go"]),
                      ("Parameter-tuning", ["Parameter tuning"]),
                      ("Versions", ["Versions"]),
                      ("AI-assistants", ["AI assistants (MCP)"]),
                      ("Speed-measurement", ["Speed measurement"]),
                      ("Settings", ["Settings file benchlab.ini"]),
                      ("Troubleshooting", ["Troubleshooting"])]),
    "de": dict(help="help_de.md", install="INSTALL_de.md",
               req="Voraussetzungen", inst="Installationsanleitung", req_head="1. Voraussetzungen",
               pages=[("Wofür-die-Tests-sind", ["Wofür die Tests sind", "Selbsttests von BenchLab", "Abkürzungen"]),
                      ("SPRT-Partien", ["Der Testordner", "SPRT-Matches"]),
                      ("Engine-Prüflauf", ["Engine-Prüflauf"]),
                      ("Teststellungen", ["Teststellungen"]),
                      ("Zuschauerseite", ["Zuschauerseite", "Dashboards", "Das Token", "Warteschlangendatei"]),
                      ("Turniere", ["Turnierseite"]),
                      ("Go-Läufe", ["Go-Läufe (SiGo)", "Gewinnwahrscheinlichkeit bei Go-Partien", "Schach oder Go"]),
                      ("Abstimmung", ["Parameter-Abstimmung"]),
                      ("Versionen", ["Versionen"]),
                      ("KI-Assistenten", ["KI-Assistenten (MCP)"]),
                      ("Tempo-messen", ["Tempomessung"]),
                      ("Einstellungen", ["Einstellungsdatei benchlab.ini"]),
                      ("Fehlersuche", ["Fehlersuche"])]),
}

pages, anchors, whole = {}, {}, {}
for lang, d in LANG.items():
    help_, install = sections(read(d["help"])), sections(read(d["install"]))
    used = [h for _, hs in d["pages"] for h in hs]
    assert sorted(used) == sorted(help_), (lang, set(help_) ^ set(used))
    pages[d["req"]] = (lang, d["help"], install.pop(d["req_head"]).replace("## 1. ", "## "))
    pages[d["inst"]] = (lang, d["install"], ("Step 1: [Requirements](Requirements)\n\n" if lang == "en" else
                                             "Schritt 1: [Voraussetzungen](Voraussetzungen)\n\n") + "\n".join(install.values()))
    # A link to the section that has a page of its own leads to that page.
    whole[(d["install"], anchor(d["req_head"]))] = d["req"]
    for name, heads in d["pages"]:
        pages[name] = (lang, d["help"], "\n".join(help_[h] for h in heads))
pages["Specification"] = ("en", "docs/SPEC.md", read("docs/SPEC.md").split("\n", 1)[1].lstrip())
pages["Changelog"] = ("en", "docs/CHANGELOG.md", read("docs/CHANGELOG.md").split("\n", 1)[1].lstrip())

for name, (lang, source, text) in pages.items():
    for h in re.findall(r"(?m)^#{2,4} (.+)$", text):
        anchors[(source, anchor(h.strip()))] = name

FILES = {"INSTALL.md": "Installation", "INSTALL_de.md": "Installationsanleitung",
         "help.md": "What-the-tests-are-for", "help_de.md": "Wofür-die-Tests-sind",
         "docs/SPEC.md": "Specification", "docs/CHANGELOG.md": "Changelog"}


def links(name, source, text):
    def fix(m):
        target = m.group(1)
        if target.startswith("http") or target in pages:
            return m.group(0)
        file, _, frag = target.partition("#")
        file = file or source
        if (file, frag) in whole:
            return "](%s)" % whole[(file, frag)]
        if frag:
            page = anchors[(file, frag)]
            return "](%s#%s)" % ("" if page == name else page, frag)
        if file in FILES:
            return "](%s)" % FILES[file]
        assert os.path.exists(os.path.join(repo, file)), (name, target)
        return "](%s%s)" % (BLOB, file)
    return re.sub(r"\]\(([^)\s]+)\)", fix, text)


os.makedirs(out, exist_ok=True)
for name, (lang, source, text) in pages.items():
    pages[name] = (lang, source, links(name, source, text))

readme = sections(read("README.md"))
home = """Tools to test UCI chess engines: SPRT matches, a spectator page, parameter tuning and speed
measurement. macOS and Linux. [Deutsch](Startseite)

""" + links("Home", "README.md", "".join(readme[k] + "\n" for k in ("What it is for", "Quick start", "Setting up a tournament", "Functions", "Limits")))
readme_de = sections(read("README_de.md"))
start = read("README_de.md").split("\n## ")[0].split("\n", 1)[1]
start = "\n".join(l for l in start.split("\n") if not l.startswith("[")).strip()
start = links("Startseite", "README_de.md", start)
start += "\n\n[English](Home)\n\n" + links("Startseite", "README_de.md", "\n".join(readme_de.values()))

side = """**[Home](Home)**

**English**
""" + "".join("- [%s](%s)\n" % (n.replace("-", " "), n) for n, p in pages.items() if p[0] == "en") + """
**Deutsch**
- [Startseite](Startseite)
""" + "".join("- [%s](%s)\n" % (n.replace("-", " "), n) for n, p in pages.items() if p[0] == "de")

for name, text in [("Home", home), ("Startseite", start), ("_Sidebar", side)] + [(n, p[2]) for n, p in pages.items()]:
    with open(os.path.join(out, name + ".md"), "w", encoding="utf-8") as f:
        f.write(text.rstrip() + "\n")
print(len(os.listdir(out)), "files")
