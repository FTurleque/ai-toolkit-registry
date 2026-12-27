#!/usr/bin/env python3
"""Réunit les feuilles de route de plusieurs applications dans une page HTML dépliable.

Chaque application a un onglet ; ses étapes livrées sont repliées et s'ouvrent d'un clic. La page se
calcule depuis les fichiers `docs/project/governance/ROADMAP.md`, qui restent la référence.

    python build_page.py --diagrams minos=../minos jarvis=../jarvis@develop

La page est écrite dans `feuilles-de-route.html`, dans le répertoire de travail.

`@branche` désigne la branche distante vers laquelle pointent les liens (`main` par défaut).
Prérequis : `pip install markdown` ; pour les schémas, Node.js et `npm install mermaid playwright`.
Sans `--diagrams`, la page est produite sans schéma, et le script le signale.
"""
import argparse
import html
import os
import posixpath
import re
import subprocess
import sys
import tempfile

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = "docs/project/governance"
OUTPUT = "feuilles-de-route.html"
DELIVERED = "Livré"
DETAILS = re.compile(r"<details>\n<summary><strong>(.*?)</strong></summary>")
LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)")
MERMAID = re.compile(r"```mermaid\n(.*?)```", re.S)
# Couleurs du thème Mermaid remplacées par les variables de la page, pour suivre le thème clair ou sombre.
COLORS = {"#f1f2f3": "--panel", "#0a5cfe": "--blue", "#212223": "--ink", "#515253": "--ink"}


class RoadmapError(Exception):
    """Une feuille de route ne suit pas le format attendu."""


class Application:
    """Une application : son onglet, son dépôt local et la branche visée par les liens."""

    def __init__(self, spec):
        match = re.match(r"([a-z0-9-]+)=(.+?)(?:@([^@/\\]+))?$", spec)
        if not match:
            raise RoadmapError("application attendue sous la forme nom=chemin[@branche] : " + spec)
        self.name, self.root, branch = match.groups()
        self.branch = branch or "main"

    def git(self, *args):
        return subprocess.run(["git", "-C", self.root, *args], capture_output=True, text=True, check=False)

    def slug(self):
        remote = self.git("remote", "get-url", "origin").stdout.strip()
        parts = remote.rstrip("/").replace(":", "/").split("/")
        if len(parts) < 2:
            raise RoadmapError("%s : dépôt distant illisible" % self.name)
        owner, name = parts[-2:]
        return "%s/%s" % (owner, name[:-4] if name.endswith(".git") else name)

    def has(self, path):
        return self.git("cat-file", "-e", "origin/%s:%s" % (self.branch, path)).returncode == 0

    def roadmap(self):
        with open(os.path.join(self.root, *FOLDER.split("/"), "ROADMAP.md"), encoding="utf-8") as source:
            return source.read()


def absolute_links(text, slug, branch, exists):
    """Pointe chaque lien relatif vers GitHub ; un fichier absent de la branche devient un simple texte."""
    def replace(match):
        label, target = match.groups()
        if re.match(r"https?:|#", target):
            return match[0]
        path, _, anchor = target.partition("#")
        path = posixpath.normpath(posixpath.join(FOLDER, path))
        if not exists(path):
            return label
        return "[%s](https://github.com/%s/blob/%s/%s%s)" % (label, slug, branch, path, "#" + anchor if anchor else "")
    return LINK.sub(replace, text)


def to_html(text):
    text = re.sub(r"(?m)^(\s*)- \[ \] ", r"\1- ☐ ", text)
    text = re.sub(r"(?m)^(\s*)- \[x\] ", r"\1- ☑ ", text)
    out = markdown.markdown(text, extensions=["tables", "sane_lists"])
    out = out.replace("<table>", '<table class="stack">')
    out = re.sub(r"<li>\s*☐ ", '<li class="todo">', out)
    return re.sub(r"<li>\s*☑ ", '<li class="todo ok">', out)


def steps_html(body, app):
    """Une étape livrée (bloc `details`) est fermée ; une étape ouverte (titre `###`) est dépliée."""
    body = DETAILS.sub(r"### \1", body).replace("</details>\n", "")
    out = ['<p class="btns"><button data-o="1">Tout déplier</button><button data-o="">Tout replier</button></p>']
    for index, part in enumerate(re.split(r"(?m)^### ", body)[1:], 1):
        title, content = part.split("\n", 1)
        if " — " not in title:
            raise RoadmapError("%s : étape sans état : %s" % (app, title))
        name, state = title.rsplit(" — ", 1)
        out.append(
            '<details class="step" data-s="%s" id="%s-e%d"%s><summary><b>%s</b><i>%s</i></summary><div>%s</div></details>'
            % (html.escape(state), app, index, "" if state == DELIVERED else " open",
               html.escape(name), html.escape(state), to_html(content)))
    return "".join(out)


def progress(state, count):
    """Part réalisée, en pourcentage ; zéro quand l'avancement n'est pas compté."""
    if state == DELIVERED:
        return 100
    match = re.match(r"(\d+) / (\d+)", count)
    return round(100 * int(match[1]) / int(match[2])) if match and int(match[2]) else 0


def overview_html(body, app, diagram):
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in body.splitlines() if line.startswith("|")]
    items = []
    for index, row in enumerate(rows[2:], 1):
        if len(row) != 4:
            raise RoadmapError("%s : la vue d'ensemble attend quatre colonnes : %s" % (app, row))
        name, gain, state, count = row
        label = state + (" · " + count if count and state != DELIVERED else "")
        items.append(
            '<li data-s="%s"><a href="#%s-e%d"><b>%s</b><span>%s</span><em>%s</em><u><s style="width:%d%%"></s></u></a></li>'
            % (html.escape(state), app, index, html.escape(name), html.escape(gain), html.escape(label), progress(state, count)))
    note = " ".join(line for line in body.split("```")[0].splitlines() if line and not line.startswith("|"))
    out = '<ol class="line">%s</ol><div class="note">%s</div>' % ("".join(items), to_html(note))
    if diagram:
        out += '<h3>Ce qui dépend de quoi</h3><div class="scroll dia">%s</div>' % diagram
    return out


def application_html(app, text, diagram):
    """Titre de l'onglet et contenu d'une application."""
    head, *parts = re.split(r"(?m)^## ", text)
    title = head.lstrip().split("\n", 1)[0].partition(" — ")[2]
    if not title or not parts:
        raise RoadmapError("%s : titre « Feuille de route — … » ou parties absents" % app)
    out = ['<p class="date">%s</p>' % html.escape(head.strip().splitlines()[-1])]
    for part in parts:
        name, body = part.split("\n", 1)
        if name == "Vue d'ensemble":
            inner = overview_html(body, app, diagram)
        elif name == "Étapes en détail":
            inner = steps_html(body, app)
        else:
            inner = to_html(body)
        out.append('<section data-n="%s"><h2>%s</h2>%s</section>' % (html.escape(name), html.escape(name), inner))
    return title, '<main id="%s">%s</main>' % (app, "".join(out))


def render_diagrams(texts):
    """SVG de la vue d'ensemble de chaque application, par nom d'application."""
    with tempfile.TemporaryDirectory() as folder:
        for app, text in texts.items():
            match = MERMAID.search(text)
            if match:
                with open(os.path.join(folder, app + ".mmd"), "w", encoding="utf-8") as target:
                    target.write(match[1])
        subprocess.run(["node", os.path.join(HERE, "render_diagrams.mjs"), folder], check=True)
        diagrams = {}
        for file in os.listdir(folder):
            if file.endswith(".svg"):
                with open(os.path.join(folder, file), encoding="utf-8") as source:
                    diagrams[file[:-4]] = themed(source.read())
    return diagrams


def themed(svg):
    for color, variable in COLORS.items():
        svg = re.sub(color, "var(%s)" % variable, svg, flags=re.I)
    return svg


def page_html(built):
    with open(os.path.join(HERE, "template.html"), encoding="utf-8") as source:
        page = source.read()
    tabs = "".join('<a href="#%s">%s</a>' % (app, html.escape(title)) for app, title, _ in built)
    return page.replace("{{TABS}}", tabs).replace("{{APPS}}", "".join(content for _, _, content in built))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("apps", nargs="+", metavar="nom=chemin[@branche]", help="application à afficher, dans l'ordre des onglets")
    parser.add_argument("--diagrams", action="store_true", help="ajoute les schémas (Node.js, mermaid et playwright)")
    args = parser.parse_args(argv)
    try:
        apps = [Application(spec) for spec in args.apps]
        texts = {app.name: absolute_links(app.roadmap(), app.slug(), app.branch, app.has) for app in apps}
        if args.diagrams:
            diagrams = render_diagrams(texts)
        else:
            diagrams = {}
            print("Schémas absents : --diagrams n'est pas demandé.", file=sys.stderr)
        built = [(name, *application_html(name, text, diagrams.get(name))) for name, text in texts.items()]
    except (RoadmapError, OSError, subprocess.CalledProcessError) as error:
        print("ERREUR  %s" % error, file=sys.stderr)
        return 1
    with open(OUTPUT, "w", encoding="utf-8") as target:
        target.write(page_html(built))
    print("%s : %d application(s)" % (OUTPUT, len(built)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
