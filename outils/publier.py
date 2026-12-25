#!/usr/bin/env python3
"""Génère la page publiée d'un chapitre à partir de son cours en Markdown.

Les passages recopiés des sources ne sont pas publiés : chaque renvoi est un lien
vers la source (à la page près pour un PDF). Seul le cours du lycée de Vienne,
sous licence libre, garde le lien qui surligne le passage.

Usage : python3 -I outils/publier.py
"""

import html
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
# fichier du cours -> (page produite, nom court)
CHAPITRES = {"1-6-enzymes": ("index.html", "Les enzymes")}
# fragment d'URL -> (sigle affiché, nom complet)
SOURCES = {
    "cache.media.education.gouv.fr": ("BO", "Programme officiel (Bulletin officiel)"),
    "eduscol.education.gouv.fr": ("É", "Fiche Éduscol"),
    "svtlyceedevienne.com": ("V", "Cours de Mme Marquet et M. Viora, lycée de Vienne (CC BY-NC-SA 4.0)"),
    "jimcontent.com": ("G", "Cours de L. Guérin"),
    "evoluscope.fr": ("C", "Fascicule du lycée Jeanne d'Arc, Clermont-Ferrand"),
}
NOTE = re.compile(r"^\[\^(\d+)\]: \[.*?\]\((\S+?)\) « .* »$", re.M)
QUESTIONS = [
    "Le niveau est-il celui de ton cours : trop détaillé, juste, pas assez ?",
    "Qu'est-ce qui manque par rapport à ce que ton professeur a fait ?",
    "Quelles parties t'aident le plus : le cours, les savoir-faire, les pièges, l'auto-test ?",
    "Un passage pas clair, ou qui contredit ton cours ?",
]


def source(url):
    return next(v for k, v in SOURCES.items() if k in url)


def adresse(url):
    return url if "svtlyceedevienne.com" in url else re.sub(r"#:~:.*", "", url)


def en_ligne(texte, notes):
    """Gras et renvois d'une ligne ; les renvois identiques n'apparaissent qu'une fois."""
    vus = set()

    def renvoi(m):
        url = adresse(notes[m[1]])
        sigle, nom = source(url)
        page = re.search(r"#page=(\d+)", url)
        cle = (sigle, page[1] if page else None)
        if cle in vus:
            return ""
        vus.add(cle)
        titre = nom + (f", page {page[1]}" if page else "")
        return (f'<a class="ref" href="{html.escape(url)}" title="{html.escape(titre)}" '
                f'target="_blank" rel="noopener">{sigle}</a>')

    texte = html.escape(texte, quote=False)
    texte = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", texte)
    texte = re.sub(r"\[([^\]^]+)\]\((\S+?)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', texte)
    return re.sub(r" ?\[\^(\d+)\]", renvoi, texte)


def convertir(markdown):
    """Rend (titre, [(ancre, nom de section)], corps HTML)."""
    notes = dict(NOTE.findall(markdown))
    texte = NOTE.sub("", markdown)
    titre, sections, corps, liste, code = "", [], [], None, False

    def fermer():
        nonlocal liste
        if liste:
            corps.append(f"</{liste}>")
            liste = None

    for ligne in texte.split("\n"):
        if ligne.startswith("```"):
            fermer()
            corps.append("</pre>" if code else "<pre>")
            code = not code
        elif code:
            corps.append(html.escape(ligne))
        elif ligne.startswith("# "):
            titre = ligne[2:]
        elif ligne.startswith("## "):
            fermer()
            ancre = f"s{len(sections) + 1}"
            sections.append((ancre, ligne[3:]))
            corps.append(("</section>" if len(sections) > 1 else "")
                         + f'<section class="card" id="{ancre}"><h2>{html.escape(ligne[3:])}</h2>')
        elif ligne.startswith("### "):
            fermer()
            corps.append(f"<h3>{html.escape(ligne[4:])}</h3>")
        elif m := re.match(r"(-|\d+\.) (.*)", ligne):
            balise = "ul" if m[1] == "-" else "ol"
            if liste != balise:
                fermer()
                corps.append(f"<{balise}>")
                liste = balise
            corps.append(f"<li>{en_ligne(m[2], notes)}</li>")
        elif ligne.startswith("Réponses :"):
            fermer()
            corps.append(f"<details><summary>Voir les réponses</summary><p>{en_ligne(ligne[11:], notes)}</p></details>")
        elif ligne.strip():
            fermer()
            corps.append(f"<p>{en_ligne(ligne, notes)}</p>")
    fermer()
    return titre, sections, "\n".join(corps) + "\n</section>"


def page(fichier, court):
    titre, sections, corps = convertir((RACINE / "cours" / f"{fichier}.md").read_text(encoding="utf-8"))
    menu = "\n".join(f'<a href="#{a}">{html.escape(n)}</a>' for a, n in sections)
    legende = "".join(f"<li><strong>{s}</strong> : {html.escape(n)}</li>" for s, n in SOURCES.values())
    questions = "".join(f"<li>{html.escape(q)}</li>" for q in QUESTIONS)
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{court}, 1re spé SVT</title>
<link rel="stylesheet" href="style.css">
<script src="theme.js"></script>
</head>
<body>
<nav class="nav">
  <a class="brand" href="index.html">Prépa SVT 1re spé</a>
  <ul>
    <li><a class="item on" href="index.html">{court}</a></li>
    <li><a class="item" href="../edustar/index.html">EduStar</a></li>
  </ul>
</nav>
<div class="layout">
<aside class="side">
<div class="side-label">Ce chapitre</div>
{menu}
</aside>
<main>
<h1>{html.escape(titre)}</h1>
<p class="lead">Première version d'un cours de révision, pour avis. Rédigé par une IA à partir du programme et de cours de professeurs, sans relecture par un professeur : en cas de désaccord, le cours de ta classe prime.</p>
{corps}
<section class="card">
<h2>Ton avis</h2>
<ul>{questions}</ul>
</section>
<section class="card">
<h2>Références</h2>
<p><label><input type="checkbox" id="avec-ref" autocomplete="off"> Afficher les références dans le cours</label></p>
<div class="legende">
<p>Les petites lettres après une phrase ouvrent la source correspondante.</p>
<ul>{legende}</ul>
</div>
</section>
<footer>D'après, notamment, le cours de Mme Marquet et M. Viora, lycée de Vienne. Contenu sous licence <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/deed.fr">CC BY-NC-SA 4.0</a>. Les sources citées gardent leurs droits.</footer>
</main>
</div>
</body>
</html>
"""


def main():
    for fichier, (sortie, court) in CHAPITRES.items():
        (RACINE / sortie).write_text(page(fichier, court), encoding="utf-8")
        print(sortie)


if __name__ == "__main__":
    main()
