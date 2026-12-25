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
PARTIES = {
    "1": "Patrimoine génétique",
    "2": "Dynamique interne de la Terre",
    "3": "Écosystèmes",
    "4": "Variation génétique et santé",
    "5": "Système immunitaire",
}
# chapitres publiés : fichier du cours (et de la page) -> nom court
CHAPITRES = {
    "1-1-divisions-cellulaires": "Divisions cellulaires",
    "1-2-replication": "Réplication de l'ADN",
    "1-3-mutations": "Mutations",
    "1-4-histoire-humaine-genome": "Histoire humaine et génome",
    "1-5-expression-genetique": "Expression génétique",
    "1-6-enzymes": "Les enzymes",
    "2-1-continents-oceans": "Continents et océans",
    "2-2-sismologie-thermique": "Sismologie et chaleur",
    "2-3-mobilite-horizontale": "Mobilité des plaques",
    "2-4-divergence": "Zones de divergence",
    "2-5-convergence": "Zones de convergence",
    "3-1-ecosystemes": "Les écosystèmes",
    "3-2-services-ecosystemiques": "Humanité et écosystèmes",
}
# fragment d'URL -> (sigle affiché, nom complet)
SOURCES = {
    "cache.media.education.gouv.fr": ("BO", "Programme officiel (Bulletin officiel)"),
    "eduscol.education.gouv.fr": ("É", "Fiche Éduscol"),
    "svtlyceedevienne.com": ("V", "Cours de Mme Marquet et M. Viora, lycée de Vienne (CC BY-NC-SA 4.0)"),
    "jimcontent.com": ("G", "Cours de L. Guérin"),
    "evoluscope.fr": ("C", "Fascicule du lycée Jeanne d'Arc, Clermont-Ferrand"),
    "planet-vie.ens.fr": ("ENS", "Planet-Vie et Planet-Terre, ENS"),
    "planet-terre.ens-lyon.fr": ("ENS", "Planet-Vie et Planet-Terre, ENS"),
    "wikipedia.org": ("W", "Wikipédia (CC BY-SA)"),
    "ac-bordeaux.fr": ("Ac", "Académie de Bordeaux"),
}
NOTE = re.compile(r"^\[\^(\d+)\]: \[.*?\]\((\S+?)\) « .* »$", re.M)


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
    texte = re.sub(r"(?<![\w*])\*([^*\n]+?)\*(?![\w*])", r"<em>\1</em>", texte)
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

    lignes = texte.split("\n")
    for i, ligne in enumerate(lignes):
        if ligne.startswith("|") and not code:
            fermer()
            if ligne.startswith("|---"):
                continue
            # un renvoi contient un « | » avant conversion : les notes sont déjà en [^n]
            cellules = [c.strip() for c in ligne.strip("|").split("|")]
            entete = i + 1 < len(lignes) and lignes[i + 1].startswith("|---")
            if entete:
                corps.append('<div class="tablewrap"><table>')
            balise = "th" if entete else "td"
            corps.append("<tr>" + "".join(f"<{balise}>{en_ligne(c, notes)}</{balise}>" for c in cellules) + "</tr>")
            if i + 1 >= len(lignes) or not lignes[i + 1].startswith("|"):
                corps.append("</table></div>")
            continue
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


def menu_chapitres(courant, sections):
    """Barre latérale : les chapitres par partie, et les sections du chapitre ouvert."""
    blocs = []
    for numero, partie in PARTIES.items():
        chapitres = [(f, c) for f, c in CHAPITRES.items() if f.startswith(numero + "-")]
        if not chapitres:
            continue
        blocs.append(f'<div class="side-label">{numero}. {html.escape(partie)}</div>')
        for fichier, court in chapitres:
            actif = ' class="on"' if fichier == courant else ""
            blocs.append(f'<a{actif} href="{fichier}.html">{numero}.{fichier[2]} {html.escape(court)}</a>')
            if fichier == courant:
                blocs += [f'<a class="section" href="#{a}">{html.escape(n)}</a>' for a, n in sections]
    return "\n".join(blocs)


def gabarit(titre_onglet, menu, contenu, sommaire=False):
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{html.escape(titre_onglet)}, 1re spé SVT</title>
<link rel="stylesheet" href="style.css">
<script src="theme.js"></script>
</head>
<body>
<nav class="nav">
  <a class="brand" href="index.html">Prépa SVT 1re spé</a>
  <ul>
    <li><a class="item{" on" if sommaire else ""}" href="index.html">Sommaire</a></li>
    <li><a class="item" href="../edustar/index.html">EduStar</a></li>
  </ul>
</nav>
<div class="layout">
<aside class="side">
{menu}
</aside>
<main>
{contenu}
<footer>D'après, notamment, le cours de Mme Marquet et M. Viora, lycée de Vienne. Contenu sous licence <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/deed.fr">CC BY-NC-SA 4.0</a>. Les sources citées gardent leurs droits.</footer>
</main>
</div>
</body>
</html>
"""


def page(fichier, court):
    markdown = (RACINE / "cours" / f"{fichier}.md").read_text(encoding="utf-8")
    titre, sections, corps = convertir(markdown)
    utilisees = dict.fromkeys(source(url) for url in dict(NOTE.findall(markdown)).values())
    legende = "".join(f"<li><strong>{s}</strong> : {html.escape(n)}</li>" for s, n in utilisees)
    contenu = f"""<h1>{html.escape(titre)}</h1>
{corps}
<section class="card">
<h2>Références</h2>
<p><label><input type="checkbox" id="avec-ref" autocomplete="off"> Afficher les références dans le cours</label></p>
<div class="legende">
<p>Les petites lettres après une phrase ouvrent la source correspondante.</p>
<ul>{legende}</ul>
</div>
</section>"""
    return gabarit(court, menu_chapitres(fichier, sections), contenu)


def sommaire():
    blocs = ["<h1>SVT, spécialité première</h1>"]
    for numero, partie in PARTIES.items():
        liens = "".join(f'<li><a href="{f}.html">{numero}.{f[2]} {html.escape(c)}</a></li>'
                        for f, c in CHAPITRES.items() if f.startswith(numero + "-"))
        blocs.append(f'<section class="card"><h2>{numero}. {html.escape(partie)}</h2>'
                     + (f"<ul>{liens}</ul>" if liens else "<p>En préparation.</p>") + "</section>")
    return gabarit("Sommaire", menu_chapitres(None, []), "\n".join(blocs), sommaire=True)


def main():
    for fichier, court in CHAPITRES.items():
        (RACINE / f"{fichier}.html").write_text(page(fichier, court), encoding="utf-8")
    (RACINE / "index.html").write_text(sommaire(), encoding="utf-8")
    print(len(CHAPITRES), "chapitres")


if __name__ == "__main__":
    main()
